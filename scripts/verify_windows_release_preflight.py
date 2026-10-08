"""Read-only Windows release preflight; never claims device or parity acceptance."""
from __future__ import annotations

import argparse
import json
import platform
import tomllib
from pathlib import Path

DESKTOP_PACKAGE = 'vox-agent-desktop-tauri'


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def _read_toml(path: Path):
    try:
        return tomllib.loads(path.read_text(encoding='utf-8'))
    except (OSError, tomllib.TOMLDecodeError):
        return None


def cargo_toml_version(path: Path):
    """Literal [package].version; workspace-inherited versions are unsupported (None)."""
    package = (_read_toml(path) or {}).get('package')
    version = package.get('version') if isinstance(package, dict) else None
    return version if isinstance(version, str) else None


def cargo_lock_version(path: Path, name: str = DESKTOP_PACKAGE):
    """Version of the single lock entry named `name`; None if absent or duplicated."""
    packages = (_read_toml(path) or {}).get('package')
    if not isinstance(packages, list):
        return None
    entries = [p for p in packages if isinstance(p, dict) and p.get('name') == name]
    if len(entries) != 1 or not isinstance(entries[0].get('version'), str):
        return None
    return entries[0]['version']


def npm_lock_version(path: Path, package_path: str = ''):
    """Version recorded for `package_path`. For the package's own lock ('' path)
    the top-level version and packages[''] must agree, else None."""
    data = _read_json(path)
    if not isinstance(data, dict):
        return None
    packages = data.get('packages')
    nested = packages.get(package_path, {}).get('version') if isinstance(packages, dict) and isinstance(packages.get(package_path), dict) else None
    if package_path != '':
        return nested
    top = data.get('version')
    if nested is not None and top is not None and nested != top:
        return None
    return nested if nested is not None else top


def qualify(repo: Path, version: str, host: str) -> dict:
    shell = repo / 'apps/desktop-tauri'
    blockers = []
    try:
        package = json.loads((shell / 'package.json').read_text(encoding='utf-8'))
        config = json.loads((shell / 'src-tauri/tauri.conf.json').read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        return {'status': 'BLOCKED', 'blockers': ['configuration_unreadable'],
                'error_type': type(exc).__name__, 'release_acceptance': 'NOT_RUN'}
    versions = {
        'npm': package.get('version'), 'tauri': config.get('version'),
        'cargo': cargo_toml_version(shell / 'src-tauri/Cargo.toml'),
        'cargo_lock': cargo_lock_version(shell / 'src-tauri/Cargo.lock'),
        'npm_lock': npm_lock_version(shell / 'package-lock.json'),
        'root_npm_lock': npm_lock_version(repo / 'package-lock.json', 'apps/desktop-tauri'),
    }
    for component, current in versions.items():
        if current != version:
            blockers.append(f'{component}_version_mismatch')
    bundle = config.get('bundle', {})
    if not isinstance(bundle, dict):
        blockers.append('invalid_bundle_configuration')
        bundle = {}
    if bundle.get('active') is not True:
        blockers.append('bundling_not_enabled')
    declarations = bundle.get('externalBin') or bundle.get('resources')
    if not declarations:
        blockers.append('bundled_runtime_not_declared')
    if host != 'Windows':
        blockers.append('windows_host_required')
    return {
        'contract': 'windows-release-preflight-v2',
        'requested_version': version, 'source_versions': versions,
        'windows_host': host == 'Windows',
        'runtime_declaration_present': bool(declarations),
        'status': 'BLOCKED' if blockers else 'PREBUILD_CHECKS_PASS',
        'blockers': blockers,
        'limitations': ['Runtime declaration does not prove files exist or launch.',
                        'Preflight does not establish product feature parity.'],
        'installer_acceptance': 'NOT_RUN', 'authenticode': 'NOT_RUN',
        'microphone': 'NOT_RUN', 'upgrade_rollback': 'NOT_RUN',
        'release_acceptance': 'NOT_RUN',
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--version', required=True)
    args = parser.parse_args()
    result = qualify(args.repo, args.version, platform.system())
    print(json.dumps(result, indent=2))
    return 2 if result['status'] == 'BLOCKED' else 0


if __name__ == '__main__':
    raise SystemExit(main())
