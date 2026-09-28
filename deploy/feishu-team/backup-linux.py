#!/usr/bin/env python3
"""Take a consistent stopped-service snapshot, encrypt it, retain seven snapshots."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tarfile
import tempfile
from datetime import datetime, timezone

root = Path('/var/lib/vox-team/data')
destination = Path('/var/lib/vox-team-backups')
destination.mkdir(mode=0o700, exist_ok=True)
password = Path(os.environ['CREDENTIALS_DIRECTORY']) / 'backup-password'
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
output = destination / ('vox-' + stamp + '.tar.gpg')
partial = destination / (output.name + '.partial')
os.umask(0o077)
if shutil.disk_usage('/').free < 1024**3:
    raise SystemExit('Insufficient backup headroom')
with tempfile.TemporaryDirectory(dir='/run/vox-team-backup') as temp:
    temp = Path(temp)
    (temp / 'gnupg').mkdir(mode=0o700)
    os.environ['GNUPGHOME'] = str(temp / 'gnupg')
    snapshot = temp / 'snapshot'
    snapshot.mkdir()
    active = subprocess.run(['systemctl', 'is-active', '--quiet', 'vox-team']).returncode == 0
    try:
        if active:
            subprocess.run(['systemctl', 'stop', 'vox-team'], check=True)
        for source in root.rglob('*'):
            if not source.is_file() or source.is_symlink():
                continue
            relative = source.relative_to(root)
            if source.name.endswith(('-wal', '-shm')):
                continue
            with source.open('rb') as stream:
                is_sqlite = stream.read(16) == b'SQLite format 3\x00'
            if not is_sqlite:
                raise RuntimeError('Unexpected data file; snapshot aborted')
            target = snapshot / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with sqlite3.connect(f'file:{source}?mode=ro', uri=True) as src, sqlite3.connect(target) as dst:
                src.backup(dst)
                if dst.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                    raise RuntimeError('SQLite integrity check failed')
        shutil.copyfile('/etc/vox-team/runtime.json', snapshot / 'runtime.json')
        (snapshot / 'manifest.json').write_text(json.dumps({'createdAt':stamp, 'release':str(Path('/opt/vox-agent/current').resolve())}))
    finally:
        if active:
            subprocess.run(['systemctl', 'start', 'vox-team'], check=True)
    archive = temp / 'snapshot.tar'
    with tarfile.open(archive, 'w') as tar:
        tar.add(snapshot, arcname='snapshot')
    subprocess.run(['gpg', '--batch', '--yes', '--pinentry-mode', 'loopback',
                    '--passphrase-file', str(password), '--symmetric', '--cipher-algo', 'AES256',
                    '--output', str(partial), str(archive)], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Decrypt and compare before accepting the archive or retiring older backups.
    restored = temp / 'verify.tar'
    subprocess.run(['gpg', '--batch', '--yes', '--pinentry-mode', 'loopback',
                    '--passphrase-file', str(password), '--output', str(restored),
                    '--decrypt', str(partial)], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    import hashlib
    def digest(path):
        with path.open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').digest()
    if digest(archive) != digest(restored):
        raise RuntimeError('Backup restore verification failed')
    partial.rename(output)
for old in sorted(destination.glob('vox-????????T??????Z.tar.gpg'))[:-7]:
    old.unlink()
print('Encrypted SQLite backup and decrypt verification passed')
