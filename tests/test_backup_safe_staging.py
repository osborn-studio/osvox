import hashlib
import json

import pytest

from engine.backup_recovery import stage_backup
from tests.test_backup_restore_verifier import fixture


def stage(tmp_path, **overrides):
    archive = fixture(tmp_path)
    archive.chmod(0o600)
    args = dict(archive=archive, destination=tmp_path / 'candidate',
                expected_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                expected_databases={'snapshot/a.sqlite'})
    args.update(overrides)
    return stage_backup(**args)


def test_staging_private_verified_and_original_preserved(tmp_path):
    result = stage(tmp_path)
    root = tmp_path / 'candidate'
    assert result['state'] == 'STAGED'
    assert result['ingress_allowed'] is False
    assert (root / 'snapshot/a.sqlite').read_bytes() == (tmp_path / 'source.sqlite').read_bytes()
    for path in [root, *root.rglob('*')]:
        assert path.stat().st_mode & 0o077 == 0
    assert json.loads((root / 'recovery.json').read_text()) == result
    with pytest.raises(ValueError):
        stage_backup(archive=tmp_path / 'snapshot.tar', destination=root,
                     expected_sha256=result['archive_sha256'],
                     expected_databases={'snapshot/a.sqlite'})


@pytest.mark.parametrize('kind', ['hash', 'inventory', 'symlink', 'public_parent', 'public_archive'])
def test_stage_fail_closed(tmp_path, kind):
    archive = fixture(tmp_path)
    archive.chmod(0o600)
    args = dict(archive=archive, destination=tmp_path / 'candidate',
                expected_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                expected_databases={'snapshot/a.sqlite'})
    if kind == 'hash':
        args['expected_sha256'] = '0' * 64
    elif kind == 'inventory':
        args['expected_databases'] = {'snapshot/missing.sqlite'}
    elif kind == 'symlink':
        link = tmp_path / 'link.tar'
        link.symlink_to(archive)
        args['archive'] = link
    elif kind == 'public_archive':
        archive.chmod(0o644)
    else:
        tmp_path.chmod(0o755)
    with pytest.raises((ValueError, OSError)):
        stage_backup(**args)
    marker = tmp_path / 'candidate/recovery.json'
    if marker.exists():
        assert json.loads(marker.read_text())['state'] == 'INCOMPLETE'
    assert archive.exists()


def test_source_swap_after_spooling_uses_verified_copy(tmp_path, monkeypatch):
    import engine.backup_recovery as recovery
    original = recovery._verify

    def swap(archive, root, inventory):
        (tmp_path / 'snapshot.tar').write_bytes(b'replaced')
        return original(archive, root, inventory)

    monkeypatch.setattr(recovery, '_verify', swap)
    assert stage(tmp_path)['state'] == 'STAGED'
