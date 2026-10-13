"""Private backup staging and offline recovery. Never starts a runtime or transport."""
from __future__ import annotations

from contextlib import closing
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tarfile

MAX_BYTES = 512 * 1024 * 1024


def _private(path: Path, *, directory=False):
    info = path.lstat()
    if (info.st_uid != os.getuid() or info.st_mode & 0o077
            or not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))
            or path.absolute() != path.resolve()):
        raise ValueError('recovery path must be owned, private and without symlinks')


def _sync_directory(path: Path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write(path: Path, data: bytes):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())
    _sync_directory(path.parent)


def _marker(root: Path, value: dict):
    pending = root / 'recovery.next.json'
    _write(pending, json.dumps(value, sort_keys=True).encode())
    os.replace(pending, root / 'recovery.json')
    _sync_directory(root)


def _verify(archive, root, inventory):
    spec = importlib.util.spec_from_file_location(
        'backup_restore_verifier', Path(__file__).parents[1] / 'deploy/feishu-team/verify-restore.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.verify(archive, root, inventory)


def stage_backup(*, archive: Path, destination: Path, expected_sha256: str,
                 expected_databases: set[str]) -> dict:
    if not re.fullmatch('[0-9a-f]{64}', expected_sha256) or not expected_databases:
        raise ValueError('independent SHA256 and database inventory required')
    destination = destination.absolute()
    _private(destination.parent, directory=True)
    if destination.exists() or destination.is_symlink():
        raise ValueError('destination must be new')
    # Pin source to one descriptor. Never reopen the caller-controlled archive.
    fd = os.open(archive, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
            raise ValueError('invalid archive')
        destination.mkdir(mode=0o700)
        _sync_directory(destination.parent)
        marker = dict(schemaVersion=1, state='INCOMPLETE', archive_sha256=expected_sha256,
                      databases=sorted(expected_databases), ingress_allowed=False,
                      delivery_allowed=False)
        _marker(destination, marker)
        spool = destination / 'archive.tar'
        out_fd = os.open(spool, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        digest = hashlib.sha256()
        total = 0
        with os.fdopen(out_fd, 'wb') as output:
            while chunk := source.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_BYTES:
                    raise ValueError('archive size limit')
                digest.update(chunk)
                output.write(chunk)
            output.flush()
            os.fsync(output.fileno())
        if digest.hexdigest() != expected_sha256:
            raise ValueError('independent archive hash mismatch')
    _verify(spool, destination, expected_databases)
    with tarfile.open(spool, 'r:') as bundle:
        for member in bundle:
            path = PurePosixPath(member.name)
            target = destination.joinpath(*path.parts)
            # The pinned spool was verified; still never use extractall.
            if member.isdir():
                parent = destination
                for part in path.parts:
                    parent = parent / part
                    parent.mkdir(mode=0o700, exist_ok=True)
                continue
            parent = destination
            for part in path.parts[:-1]:
                parent = parent / part
                parent.mkdir(mode=0o700, exist_ok=True)
            with closing(bundle.extractfile(member)) as source:
                _write(target, source.read())
    for path in sorted(destination.rglob('*'), reverse=True):
        if path.is_dir():
            _sync_directory(path)
    marker['state'] = 'STAGED'
    _marker(destination, marker)
    return marker
