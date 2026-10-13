#!/usr/bin/env python3
"""Observe a recent metadata-only team-status report; enqueue alerts locally.

No built-in network sender. Run on a separate observer host, supply fresh reports,
and configure a single authorized receiver before delivering the outbox.
"""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.backup_alerts import AlertOutbox, export_local_events  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--events-jsonl", type=Path, help="private local event log; fsync before acknowledgment")
    args = parser.parse_args()
    try:
        with args.report.open("rb") as source:
            raw = source.read(65_537)
        report = json.loads(raw) if len(raw) <= 65_536 else {}
    except (OSError, ValueError, RecursionError):
        report = {}
    if not isinstance(report, dict):
        report = {}
    store = AlertOutbox(args.state)
    try:
        now = time.time()
        store.observe(report, now=now)
        written = export_local_events(store, args.events_jsonl, now=now) if args.events_jsonl else 0
        # Printing remains a preview. Only a durable local append acknowledges.
        print(json.dumps({"pending": store.pending(now=now), "local_events_written": written,
                          "receiver_configured": False}, sort_keys=True))
    finally:
        store.close()


if __name__ == "__main__":
    main()
