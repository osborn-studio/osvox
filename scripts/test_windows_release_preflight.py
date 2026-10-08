import json
import tempfile
import unittest
from pathlib import Path

from verify_windows_release_preflight import qualify


class PreflightTests(unittest.TestCase):
    def fixture(self, root, version='4.2.7', bundle=None):
        shell = root / 'apps/desktop-tauri'
        (shell / 'src-tauri').mkdir(parents=True)
        (shell / 'package.json').write_text(json.dumps({'version': version}))
        (shell / 'src-tauri/tauri.conf.json').write_text(json.dumps({
            'version': version,
            'bundle': {'active': True, 'resources': ['bin/voxagent-engine.exe']}
            if bundle is None else bundle,
        }))

    def test_macos_never_qualifies_windows(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root)
            result = qualify(root, '4.2.7', 'Darwin')
            self.assertIn('windows_host_required', result['blockers'])
            self.assertEqual(result['release_acceptance'], 'NOT_RUN')

    def test_version_and_missing_runtime_block_clean_machine_delivery(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root, '4.1.0', {'active': True, 'targets': 'all'})
            result = qualify(root, '4.2.7', 'Windows')
            self.assertEqual(set(result['blockers']), {
                'npm_version_mismatch', 'tauri_version_mismatch',
                'bundled_runtime_not_declared',
            })

    def test_static_pass_still_has_no_installation_or_parity_claim(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root)
            result = qualify(root, '4.2.7', 'Windows')
            self.assertEqual(result['status'], 'PREBUILD_CHECKS_PASS')
            self.assertEqual(result['installer_acceptance'], 'NOT_RUN')
            self.assertEqual(result['authenticode'], 'NOT_RUN')

    def test_missing_configuration_fails_closed_without_leaking_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            result = qualify(Path(temp), '4.2.7', 'Windows')
            self.assertEqual(result['status'], 'BLOCKED')
            self.assertNotIn(temp, json.dumps(result))


if __name__ == '__main__':
    unittest.main()
