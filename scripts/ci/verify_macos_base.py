"""Verify downloaded Tart disk and NVRAM against the pinned OCI manifest before boot."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path('/Volumes/AIMATE_WORK/CI/osvox')
BASE = 'osvox-base-tahoe-87f3aa5'
MANIFEST_SHA256 = '87f3aa5ce21b5c876268f233bdfecf38b4c2a8116fe9bbb718e714cbae187377'


def hash_range(stream, length):
    digest = hashlib.sha256()
    remaining = length
    while remaining:
        block = stream.read(min(4 * 1024 * 1024, remaining))
        if not block:
            raise ValueError('Truncated disk or NVRAM')
        digest.update(block)
        remaining -= len(block)
    return 'sha256:' + digest.hexdigest()


def verify(manifest_path, vm_path, expected_manifest_hash=MANIFEST_SHA256):
    raw = manifest_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_manifest_hash:
        raise ValueError('Pinned manifest hash mismatch')
    manifest = json.loads(raw)
    layers = manifest['layers']
    disks = [x for x in layers if x['mediaType'] == 'application/vnd.cirruslabs.tart.disk.v2']
    nvrams = [x for x in layers if x['mediaType'] == 'application/vnd.cirruslabs.tart.nvram.v1']
    if not disks or len(nvrams) != 1:
        raise ValueError('Unexpected disk/NVRAM layer layout')
    total = 0
    with (vm_path / 'disk.img').open('rb') as stream:
        for index, layer in enumerate(disks):
            annotations = layer['annotations']
            length = int(annotations['org.cirruslabs.tart.uncompressed-size'])
            if not 0 < length <= 512 * 1024 * 1024:
                raise ValueError('Unexpected layer length')
            digest = hash_range(stream, length)
            if digest != annotations['org.cirruslabs.tart.uncompressed-content-digest']:
                raise ValueError(f'Disk layer {index + 1} hash mismatch')
            total += length
        if stream.read(1):
            raise ValueError('Unexpected trailing disk bytes')
    with (vm_path / 'nvram.bin').open('rb') as stream:
        if hash_range(stream, nvrams[0]['size']) != nvrams[0]['digest']:
            raise ValueError('NVRAM hash mismatch')
        if stream.read(1):
            raise ValueError('Unexpected trailing NVRAM bytes')
    return {'status': 'PINNED_IMAGE_BYTES_VERIFIED', 'manifest_sha256': expected_manifest_hash,
            'disk_layers_verified': len(disks), 'uncompressed_disk_bytes': total,
            'nvram_sha256': nvrams[0]['digest'].removeprefix('sha256:')}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', required=True, choices=[BASE])
    args = parser.parse_args()
    result = verify(ROOT / 'controller/base-image-manifest.json', ROOT / 'tart/vms' / args.base)
    result['base'] = args.base
    (ROOT / 'controller/base-image-byte-verification.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
