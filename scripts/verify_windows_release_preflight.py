"""Read-only source/host/SKU preflight. No installation, signature or parity claims."""
from __future__ import annotations

import argparse
import json
import platform
import re
import tomllib
from pathlib import Path


VERSION = re.compile(r'^4\.2\.8(?:-preview\.(?:0|[1-9][0-9]*))?$')


def qualify(repo: Path, version: str, host: str, *, phase: str = 'all', sku: str = 'full') -> dict:
    shell = repo / 'apps/desktop-tauri'
    blockers = []
    if phase not in {'source', 'host', 'sku', 'all'} or sku not in {'preview', 'full'}:
        raise ValueError('invalid preflight scope')
    try:
        package = json.loads((shell / 'package.json').read_text(encoding='utf-8'))
        config = json.loads((shell / 'src-tauri/tauri.conf.json').read_text(encoding='utf-8'))
        cargo = tomllib.loads((shell / 'src-tauri/Cargo.toml').read_text(encoding='utf-8'))
        if not all(isinstance(value, dict) for value in (package, config, cargo)):
            raise ValueError('configuration_root')
        versions = {'npm': package.get('version'), 'tauri': config.get('version'),
                    'cargo': cargo['package']['version']}
    except (OSError, ValueError, TypeError, KeyError):
        return {'status': 'BLOCKED', 'blockers': ['configuration_unreadable'],
                'release_acceptance': 'NOT_RUN'}
    if not VERSION.fullmatch(version):
        blockers.append('unsupported_development_version')
    for component, current in versions.items():
        if current != version:
            blockers.append(f'{component}_version_mismatch')
    bundle = config.get('bundle', {})
    if not isinstance(bundle, dict):
        blockers.append('invalid_bundle_configuration')
        bundle = {}
    if bundle.get('active') is not True:
        blockers.append('bundling_not_enabled')
    source_blockers = list(blockers)
    host_blockers = [] if host == 'Windows' else ['windows_host_required']
    declarations = bundle.get('externalBin') or bundle.get('resources')
    # Context Preview does not require an engine or ASR declaration. Full SKU
    # must later supply exact runtime bytes/PE/hash evidence from T29/T30.
    sku_blockers = [] if sku == 'preview' else ['full_runtime_artifact_qualification_required']
    if sku == 'full' and not declarations:
        sku_blockers.append('bundled_runtime_not_declared')
    if phase in {'host', 'sku', 'all'}:
        blockers += host_blockers
    if phase in {'sku', 'all'}:
        blockers += sku_blockers
    return {
        'contract': 'windows-release-preflight-v2', 'phase': phase, 'sku': sku,
        'requested_version': version, 'source_versions': versions,
        'windows_host': host == 'Windows', 'runtime_declaration_present': bool(declarations),
        'checks': {'source': {'blockers': source_blockers},
                   'host': {'blockers': host_blockers}, 'sku': {'blockers': sku_blockers}},
        'status': 'BLOCKED' if blockers else 'PREBUILD_CHECKS_PASS',
        'blockers': blockers,
        'limitations': ['Source pass is not Windows execution evidence.',
                        'Preview excludes private/weekly/ASR and needs native and L5 gates.',
                        'Full SKU runtime artifact qualification is a separate pending gate.',
                        'Preflight does not establish product feature parity.'],
        'installer_acceptance': 'NOT_RUN', 'authenticode': 'NOT_RUN',
        'microphone': 'NOT_RUN', 'upgrade_rollback': 'NOT_RUN', 'release_acceptance': 'NOT_RUN',
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--version', required=True)
    parser.add_argument('--phase', choices=['source', 'host', 'sku', 'all'], default='all')
    parser.add_argument('--sku', choices=['preview', 'full'], default='full')
    args = parser.parse_args()
    result = qualify(args.repo, args.version, platform.system(), phase=args.phase, sku=args.sku)
    print(json.dumps(result, indent=2))
    return 2 if result['status'] == 'BLOCKED' else 0


if __name__ == '__main__':
    raise SystemExit(main())
