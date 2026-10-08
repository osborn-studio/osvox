import json
from pathlib import Path
import tomllib

import re

ROOT = Path(__file__).resolve().parents[1]
SHELL = ROOT / 'apps/desktop-tauri'


def test_version_alignment_in_source_and_lockfiles():
    expected = '4.2.8-preview.0'
    assert json.loads((SHELL / 'package.json').read_text(encoding='utf-8'))['version'] == expected
    assert json.loads((SHELL / 'src-tauri/tauri.conf.json').read_text(encoding='utf-8'))['version'] == expected
    assert tomllib.loads((SHELL / 'src-tauri/Cargo.toml').read_text(encoding='utf-8'))['package']['version'] == expected
    locked = tomllib.loads((SHELL / 'src-tauri/Cargo.lock').read_text(encoding='utf-8'))
    assert next(p for p in locked['package'] if p['name'] == 'vox-agent-desktop-tauri')['version'] == expected
    assert json.loads((ROOT / 'package-lock.json').read_text(encoding='utf-8'))['packages']['apps/desktop-tauri']['version'] == expected


def test_preview_tags_cannot_start_macos_release_workflow():
    # This is a configuration gate, not a Windows behavior/device test.
    source = (ROOT / '.github/workflows/release-dmg.yml').read_text(encoding='utf-8')
    assert source.count('\non:\n') == 1
    trigger_block = source.split('\non:\n')[1].split('\npermissions:')[0]
    events = re.findall(r'^  ([a-z_]+):$', trigger_block, flags=re.MULTILINE)
    assert events == ['workflow_dispatch']
    assert '        required: true' in trigger_block
    assert not re.search(r'push:|pull_request:|tags:', trigger_block)


def test_context_subset_matches_frozen_published_baseline():
    import hashlib
    import subprocess
    evidence = json.loads((ROOT / 'docs/verification/windows-v4.2.8-context-baseline.json').read_text(encoding='utf-8'))
    assert evidence['taskId'] == 'T01c'
    for path, binding in evidence['files'].items():
        # The recorded baseline was compared to 36212 at authoring time.
        # CI checks the current committed blob without requiring old shallow history.
        frozen = subprocess.check_output(['git', 'show', 'HEAD:' + path], cwd=ROOT)
        assert hashlib.sha256(frozen).hexdigest() == binding['sha256']
        # core.autocrlf checkout normalization is not a source-code difference.
        assert (ROOT / path).read_bytes().replace(b'\r\n', b'\n') == frozen
    assert any(entry['feature'] == 'F12' for entry in evidence['entries'])
    assert 'not full macOS inventory' in evidence['scope']
