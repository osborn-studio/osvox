"""Synthetic bytes exercise pre-boot disk verification; no actual image acceptance."""
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    'verify_macos_base', Path(__file__).parents[2] / 'scripts/ci/verify_macos_base.py'
)
verify_base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify_base)


def fixture(tmp_path):
    vm = tmp_path / 'vm'
    vm.mkdir()
    data = b'synthetic disk bytes'
    nvram = b'synthetic nvram'
    def digest(data):
        return 'sha256:' + hashlib.sha256(data).hexdigest()
    manifest = {'layers': [
        {'mediaType': 'application/vnd.cirruslabs.tart.disk.v2', 'annotations': {
            'org.cirruslabs.tart.uncompressed-size': str(len(data)),
            'org.cirruslabs.tart.uncompressed-content-digest': digest(data)}},
        {'mediaType': 'application/vnd.cirruslabs.tart.nvram.v1', 'size': len(nvram),
         'digest': digest(nvram)}]}
    raw = json.dumps(manifest).encode()
    path = tmp_path / 'manifest.json'
    path.write_bytes(raw)
    (vm / 'disk.img').write_bytes(data)
    (vm / 'nvram.bin').write_bytes(nvram)
    return path, vm, hashlib.sha256(raw).hexdigest()


def test_complete_bound_image_passes(tmp_path):
    path, vm, digest = fixture(tmp_path)
    assert verify_base.verify(path, vm, digest)['disk_layers_verified'] == 1


@pytest.mark.parametrize('target,content,message', [
    ('disk.img', b'bad disk', 'Truncated'),
    ('disk.img', b'x'*20, 'hash mismatch'),
    ('disk.img', b'synthetic disk bytes EXTRA', 'trailing disk'),
    ('nvram.bin', b'bad', 'Truncated'),
    ('nvram.bin', b'x'*15, 'NVRAM hash mismatch'),
    ('nvram.bin', b'synthetic nvram EXTRA', 'trailing NVRAM'),
])
def test_corruption_or_extra_data_refused(tmp_path, target, content, message):
    path, vm, digest = fixture(tmp_path)
    (vm / target).write_bytes(content)
    with pytest.raises(ValueError, match=message):
        verify_base.verify(path, vm, digest)


def test_manifest_tampering_refused(tmp_path):
    path, vm, digest = fixture(tmp_path)
    path.write_bytes(path.read_bytes()+b' ')
    with pytest.raises(ValueError, match='manifest hash'):
        verify_base.verify(path, vm, digest)
