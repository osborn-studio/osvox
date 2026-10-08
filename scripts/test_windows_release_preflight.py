import json
import tempfile
import unittest
from pathlib import Path

from verify_windows_release_preflight import qualify


class PreflightTests(unittest.TestCase):
    def fixture(self, root, version='4.2.8-preview.0', bundle=None):
        shell = root / 'apps/desktop-tauri'
        (shell / 'src-tauri').mkdir(parents=True)
        (shell / 'package.json').write_text(json.dumps({'version': version}))
        (shell / 'src-tauri/Cargo.toml').write_text(f'[package]\nversion = "{version}"\n')
        (shell / 'src-tauri/tauri.conf.json').write_text(json.dumps({
            'version': version,
            'bundle': {'active': True} if bundle is None else bundle,
        }))

    def test_macos_source_pass_is_not_windows_host_acceptance(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root)
            result = qualify(root, '4.2.8-preview.0', 'Darwin', phase='source', sku='preview')
            self.assertEqual(result['status'], 'PREBUILD_CHECKS_PASS')
            self.assertIn('windows_host_required', result['checks']['host']['blockers'])
            self.assertEqual(result['release_acceptance'], 'NOT_RUN')
            host = qualify(root, '4.2.8-preview.0', 'Darwin', phase='host', sku='preview')
            self.assertEqual(host['status'], 'BLOCKED')

    def test_all_three_versions_must_match(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root, '4.1.0')
            result = qualify(root, '4.2.8-preview.0', 'Windows', phase='source')
            self.assertEqual(set(result['blockers']), {
                'npm_version_mismatch', 'tauri_version_mismatch', 'cargo_version_mismatch'})

    def test_runtime_declaration_never_qualifies_full_sku(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root, bundle={'active': True, 'resources': ['missing.exe']})
            result = qualify(root, '4.2.8-preview.0', 'Windows')
            self.assertEqual(result['status'], 'BLOCKED')
            self.assertIn('full_runtime_artifact_qualification_required', result['blockers'])

    def test_preview_does_not_require_runtime_declaration(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root)
            result = qualify(root, '4.2.8-preview.0', 'Windows', sku='preview')
            self.assertEqual(result['status'], 'PREBUILD_CHECKS_PASS')
            self.assertEqual(result['installer_acceptance'], 'NOT_RUN')
            self.assertEqual(result['authenticode'], 'NOT_RUN')

    def test_missing_configuration_fails_closed_without_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            result = qualify(Path(temp), '4.2.8-preview.0', 'Windows')
            self.assertEqual(result['status'], 'BLOCKED')
            self.assertNotIn(temp, json.dumps(result))

    def test_prerelease_version_and_wrong_cargo_version_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root)
            shell = root / 'apps/desktop-tauri'
            (shell / 'src-tauri/Cargo.toml').write_text('[package]\nversion="4.1.0"\n')
            result = qualify(root, '4.2.8-preview.0', 'Darwin', phase='source')
            self.assertIn('cargo_version_mismatch', result['blockers'])
            self.assertIn('unsupported_development_version',
                          qualify(root, '4.2.8-preview.01', 'Darwin', phase='source')['blockers'])


if __name__ == '__main__':
    unittest.main()
