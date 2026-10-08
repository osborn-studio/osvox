"""Validate frozen Windows planning inputs and select eligible work, never self-complete tasks."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

PLAN = '2026-10-08-windows-v4.2.8-product-technical-design.md'
CATALOG = '2026-10-08-windows-v4.2.8-task-catalog.json'
OVERLAY = '2026-10-08-windows-v4.2.8-task-catalog.overlay-fable.json'
BINDINGS = {
    PLAN: '1e648512776d804d43ba0146c469c58a2deddf13bbf596a8830ad2e48374d401',
    CATALOG: '6d5746c22c77e7ccb299f695f42150a21c392228f7ad9566d8b02ea832a7925c',
    OVERLAY: 'd4720c03a95917f72da281cb7141a90583705fca039661b0a41791ad908303f9',
}
CHOICES = {'D1': 'yes', 'D2': 'yes', 'D3': 'yes', 'D4': 'bytes', 'D5': 'loopback',
           'D6': 'v4.2.8-preview.N', 'D7': 'A', 'D8': 'yes', 'D9': 'yes'}
PRIVATE_TASKS = {'T18a', 'T18b', 'T19', 'T20', 'T21', 'T22', 'T23b'}
LEVELS = {'local_verified', 'ci_windows_verified', 'native_verified', 'release_verified'}


def validate_catalog(data: dict) -> dict[str, dict]:
    if data.get('completion_claim') is not False:
        raise ValueError('catalog_completion_claim')
    decisions = data.get('owner_decisions', {}).get('items', {})
    if set(decisions) != {f'D{i}' for i in range(1, 10)} or data.get('ci_windows_budget_cutoff_usd') != 185:
        raise ValueError('owner_decisions_or_budget')
    if any(not isinstance(decisions[key], dict) or decisions[key].get('choice') != value
           for key, value in CHOICES.items()):
        raise ValueError('owner_decision_not_accepted')
    rows = data.get('tasks', [])
    tasks = {t['id']: t for t in rows}
    if 'T48pb' not in tasks:
        raise ValueError('missing_preview_gate')
    if len(tasks) != 85 or len(tasks) != len(rows):
        raise ValueError('task_count_or_duplicate')
    visiting, visited = set(), set()

    def visit(task_id):
        if task_id not in tasks:
            raise ValueError('missing_dependency')
        if task_id in visiting:
            raise ValueError('dependency_cycle')
        if task_id in visited:
            return
        visiting.add(task_id)
        task = tasks[task_id]
        dependencies = task['dependencies']
        requirements = task['dependency_requirements']
        if (task['completion_level_required'] not in LEVELS
                or any(level not in LEVELS for level in task['deliverable_levels'])):
            raise ValueError('unknown_evidence_level')
        if len(dependencies) != len(set(dependencies)) or len(requirements) != len(dependencies):
            raise ValueError('duplicate_dependency')
        if set(dependencies) != {r['task_id'] for r in requirements}:
            raise ValueError('dependency_requirements_mismatch')
        if any(r['required_level'] not in LEVELS for r in requirements):
            raise ValueError('unknown_evidence_level')
        for dependency in dependencies:
            visit(dependency)
        visiting.remove(task_id)
        visited.add(task_id)

    for task_id in tasks:
        visit(task_id)
    closure = {"T48pb"}

    def ancestors(task_id):
        for dep in tasks[task_id]['dependencies']:
            if dep not in closure:
                closure.add(dep)
                ancestors(dep)

    ancestors('T48pb')
    if closure & PRIVATE_TASKS or len(closure) != 36:
        raise ValueError('preview_scope_or_size')
    return tasks


def load_catalog(repo: Path) -> tuple[dict[str, dict], dict[str, str]]:
    hashes = {}
    for name, expected in BINDINGS.items():
        digest = hashlib.sha256((repo / 'docs/plans' / name).read_bytes()).hexdigest()
        if digest != expected:
            raise ValueError('planning_input_hash_mismatch')
        hashes[name] = digest
    return validate_catalog(json.loads((repo / 'docs/plans' / OVERLAY).read_text(encoding='utf-8'))), hashes


def ready_tasks(tasks: dict[str, dict], verified: dict[str, set[str]]) -> list[str]:
    """verified is verifier-owned state, never imported from catalog status/PASS strings."""
    return [task_id for task_id, task in tasks.items()
            if task['completion_level_required'] not in verified.get(task_id, set())
            and all(r['required_level'] in verified.get(r['task_id'], set())
                    for r in task['dependency_requirements'])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        tasks, hashes = load_catalog(args.repo)
        print(json.dumps({'task_count': len(tasks), 'planning_hashes': hashes,
                          'ready_with_no_evidence': ready_tasks(tasks, {}),
                          'completion_inferred': False}, indent=2))
    except (OSError, ValueError, KeyError, TypeError):
        print(json.dumps({'status': 'BLOCKED', 'reason': 'invalid_planning_inputs'}))
        raise SystemExit(2)


if __name__ == '__main__':
    main()
