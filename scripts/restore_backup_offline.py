#!/usr/bin/env python3
"""Stage a verified backup or fence its private working copy. No service/network startup."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.backup_recovery import stage_backup, recover_offline  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    stage = actions.add_parser('stage', help='new private candidate; retain incomplete failures')
    stage.add_argument('--tar', type=Path, required=True)
    stage.add_argument('--destination', type=Path, required=True)
    stage.add_argument('--sha256', required=True)
    stage.add_argument('--expected-database', action='append', required=True)
    fence = actions.add_parser('fence', help='offline revocation/quarantine and reopen verification')
    fence.add_argument('--candidate', type=Path, required=True)
    fence.add_argument('--cutoff', type=float, required=True, help='UTC Unix timestamp; immutable on retries')
    args = parser.parse_args()
    try:
        if args.action == 'stage':
            result = stage_backup(archive=args.tar, destination=args.destination,
                                  expected_sha256=args.sha256,
                                  expected_databases=set(args.expected_database))
        else:
            result = recover_offline(args.candidate, cutoff=args.cutoff)
        print(json.dumps(result, sort_keys=True))
    except Exception:
        # No SQLite rows, config, paths or underlying exception messages in output.
        raise SystemExit('Offline backup recovery failed; keep candidate isolated and inspect its state') from None


if __name__ == '__main__':
    main()
