"""Read-only Windows release preflight; never claims device or parity acceptance."""
from __future__ import annotations

import argparse
import json
import platform
from pathlib import Path


def qualify(repo: Path, version: str, host: str) -> dict:
    shell = repo / 'apps/desktop-tauri'
    blockers = []
    try:
        package = json.loads((shell / 'package.json').read_text(encoding='utf-8'))
        config = json.loads((shell / 'src-tauri/tauri.conf.json').read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        return {'status': 'BLOCKED', 'blockers': ['configuration_unreadable'],
                'error_type': type(exc).__name__, 'release_acceptance': 'NOT_RUN'}
    versions = {'npm': package.get('version'), 'tauri': config.get('version')}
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
        'contract': 'windows-release-preflight-v1',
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
