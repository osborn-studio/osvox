"""Rebuild private review candidates from hash-pinned, supplied upstream archives.
No network, dependency install, registry publish, or production manifest edits.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import tarfile
import tempfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def build():
    parser = argparse.ArgumentParser()
    parser.add_argument('--upstream-dir', required=True)
    parser.add_argument('--output-dir', required=True)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parent.parent
    records = json.loads((repo / 'security/mobile-candidate/source-patches.json').read_text())
    output = Path(args.output_dir).resolve()
    output.mkdir(parents=True, exist_ok=False)
    receipts = []
    for record in records:
        source = Path(args.upstream_dir) / record['upstreamFilename']
        if sha(source.read_bytes()) != record['upstreamSHA256']:
            raise ValueError('Upstream archive identity mismatch: ' + record['id'])
        with tempfile.TemporaryDirectory(prefix='vox-owned-candidate-') as temp:
            work = Path(temp)
            with tarfile.open(source) as archive:
                for member in archive:
                    parts = PurePosixPath(member.name).parts
                    if not parts or parts[0] != 'package' or '..' in parts or not (member.isfile() or member.isdir()):
                        raise ValueError('Unsafe archive member')
                archive.extractall(work, filter='data')
            package = work / 'package'
            for change in record['changes']:
                parts = PurePosixPath(change['path']).parts
                if '..' in parts or PurePosixPath(change['path']).is_absolute():
                    raise ValueError('Unsafe patch path')
                target = package / change['path']
                actual = sha(target.read_bytes()) if target.exists() else None
                if actual != change['beforeSHA256']:
                    raise ValueError('Patch input mismatch: ' + change['path'])
                if change['afterText'] is None:
                    target.unlink()
                else:
                    data = change['afterText'].encode()
                    if sha(data) != change['afterSHA256']:
                        raise ValueError('Patch output mismatch')
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
            run = subprocess.run(['npm', 'pack', str(package), '--ignore-scripts', '--json', '--pack-destination', str(output)], capture_output=True, text=True, timeout=60)
            if run.returncode:
                raise RuntimeError(run.stderr)
            packed = json.loads(run.stdout)[0]
            artifact = output / packed['filename']
            receipts.append({'id': record['id'], 'pack': packed, 'sha256': sha(artifact.read_bytes())})
    (output / 'build-receipts.json').write_text(json.dumps(receipts, indent=2) + '\n')
    print('Built', len(receipts), 'private candidates; production adoption NOT qualified')


if __name__ == '__main__':
    build()
