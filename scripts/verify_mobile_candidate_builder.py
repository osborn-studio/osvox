"""Exercise the real candidate builder from an owned copy, including input mutations."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument('--upstream-dir', required=True)
args = parser.parse_args()
repo = Path(__file__).resolve().parent.parent
upstream = Path(args.upstream_dir).resolve()
with tempfile.TemporaryDirectory(prefix='owned-builder-probes-', dir=repo / 'build') as tmp:
    root = Path(tmp)
    (root / 'scripts').mkdir()
    shutil.copyfile(repo / 'scripts/build_mobile_security_candidates.py', root / 'scripts/build_mobile_security_candidates.py')
    shutil.copytree(repo / 'security/mobile-candidate', root / 'security/mobile-candidate')
    def run(label, materials=upstream):
        return subprocess.run(['python3', str(root / 'scripts/build_mobile_security_candidates.py'), '--upstream-dir', str(materials), '--output-dir', str(root / label)], capture_output=True, text=True, timeout=90)
    baseline = run('baseline')
    assert baseline.returncode == 0, baseline.stderr
    records = json.loads((root / 'security/mobile-candidate/source-patches.json').read_text())
    archive = records[0]['upstreamFilename']
    shutil.copytree(upstream, root / 'mutated-upstream')
    target = root / 'mutated-upstream' / archive
    target.write_bytes(target.read_bytes() + b'mutation')
    invalid = run('bad-archive', root / 'mutated-upstream')
    assert invalid.returncode == 1 and 'Upstream SHA512 integrity mismatch' in invalid.stderr
    patch = root / 'security/mobile-candidate' / (records[0]['id'] + '.patch')
    original = patch.read_bytes()
    patch.write_bytes(original + b'changed display patch\n')
    invalid = run('bad-review-patch')
    assert invalid.returncode == 1 and 'Review patch differs from pinned source changes' in invalid.stderr
    patch.write_bytes(original)
    pins = root / 'security/mobile-candidate/expected-artifacts.json'
    expected = json.loads(pins.read_text())
    expected[records[0]['id']]['sha256'] = '0' * 64
    pins.write_text(json.dumps(expected))
    invalid = run('bad-artifact-pin')
    assert invalid.returncode == 1 and 'Frozen artifact identity mismatch' in invalid.stderr
    print('PASS real builder baseline and SHA512/review-patch/artifact-pin mutation rejection')
