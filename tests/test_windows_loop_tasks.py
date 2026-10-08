import copy
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('windows_loop', ROOT / 'scripts/windows_loop_tasks.py')
loop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loop)


def catalog():
    return json.loads((ROOT / 'docs/plans' / loop.OVERLAY).read_text(encoding='utf-8'))


def test_frozen_inputs_and_ready_root_tasks():
    tasks, hashes = loop.load_catalog(ROOT)
    assert len(tasks) == 85
    assert set(loop.ready_tasks(tasks, {})) == {'T00', 'T01', 'T01c', 'T02', 'T06a', 'T47q'}
    assert hashes[loop.OVERLAY] == loop.BINDINGS[loop.OVERLAY]
    assert 'T03' not in loop.ready_tasks(tasks, {})


@pytest.mark.parametrize('defect', ['duplicate', 'cycle', 'missing', 'level', 'completion', 'budget', 'decision', 'choice', 'completion_level', 'decision_type'])
def test_bad_task_graph_or_owner_record_refused(defect):
    data = copy.deepcopy(catalog())
    first = data['tasks'][0]
    if defect == 'duplicate':
        data['tasks'].append(copy.deepcopy(first))
    elif defect in {'cycle', 'missing'}:
        dep = first['id'] if defect == 'cycle' else 'absent'
        first['dependencies'] = [dep]
        first['dependency_requirements'] = [{'task_id': dep, 'required_level': 'local_verified'}]
    elif defect == 'level':
        first['dependencies'] = ['T06a']
        first['dependency_requirements'] = [{'task_id': 'T06a', 'required_level': 'vm_arm64_emulated'}]
    elif defect == 'completion':
        data['completion_claim'] = True
    elif defect == 'budget':
        data['ci_windows_budget_cutoff_usd'] = 186
    elif defect == 'decision_type':
        data['owner_decisions']['items']['D7'] = 'pending'
    elif defect == 'choice':
        data['owner_decisions']['items']['D7']['choice'] = 'pending'
    elif defect == 'completion_level':
        first['completion_level_required'] = 'vm_arm64_emulated'
    else:
        del data['owner_decisions']['items']['D7']
    expected = {'duplicate': 'task_count_or_duplicate', 'cycle': 'dependency_cycle',
                'missing': 'missing_dependency', 'level': 'unknown_evidence_level',
                'completion': 'catalog_completion_claim', 'budget': 'owner_decisions_or_budget',
                'decision': 'owner_decisions_or_budget', 'choice': 'owner_decision_not_accepted',
                'completion_level': 'unknown_evidence_level', 'decision_type': 'owner_decision_not_accepted'}
    with pytest.raises(ValueError, match=expected[defect]):
        loop.validate_catalog(data)


def test_tampered_overlay_refused(tmp_path):
    plans = tmp_path / 'docs/plans'
    plans.mkdir(parents=True)
    for name in loop.BINDINGS:
        (plans / name).write_bytes((ROOT / 'docs/plans' / name).read_bytes())
    with (plans / loop.OVERLAY).open('ab') as output:
        output.write(b' ')
    with pytest.raises(ValueError, match='hash'):
        loop.load_catalog(tmp_path)


def test_windows_ci_never_satisfies_named_device_dependency():
    tasks, _ = loop.load_catalog(ROOT)
    # Even all CI evidence cannot substitute for explicitly required native evidence.
    verified = {task: {'local_verified', 'ci_windows_verified'} for task in tasks}
    assert 'T41p' not in loop.ready_tasks(tasks, verified)
    assert 'T47pb' not in loop.ready_tasks(tasks, verified)


def test_frozen_planning_inputs_have_no_checkout_newline_conversion():
    attributes = (ROOT / '.gitattributes').read_text(encoding='utf-8')
    assert 'docs/plans/2026-10-08-windows-v4.2.8-* -text' in attributes
