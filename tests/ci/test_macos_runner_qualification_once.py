import importlib.util
from pathlib import Path
import sys

import pytest

pytest.importorskip('fcntl', reason='macOS controller needs POSIX locks')
# This test imports trusted controller siblings from the repository only.
sys.path.insert(0, str(Path(__file__).parents[2] / 'scripts/ci'))
spec = importlib.util.spec_from_file_location(
    'macos_runner_qualification_once', Path(__file__).parents[2] / 'scripts/ci/macos_runner_qualification_once.py'
)
controller = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controller)


def allowed_run():
    return {'event': 'push', 'head_branch': 'codex/osvox-macos-ci-pilot',
            'head_repository': {'full_name': controller.REPOSITORY},
            'path': '.github/workflows/macos-runner-qualification-failure.yml'}


def job():
    return {'id': 11, 'status': 'queued', 'labels': ['osvox-qualification', 'osvox-run-123']}


def test_only_exact_probe_lease_is_selected():
    assert controller.select_probe_job(allowed_run(), [job()], 123)['id'] == 11


@pytest.mark.parametrize('field,value', [('event','pull_request'),('head_branch','main'),
                                       ('head_repository',{'full_name':'another/repo'}),
                                       ('path','.github/workflows/test-engine.yml')])
def test_production_or_unrelated_runs_refused(field, value):
    run = allowed_run()
    run[field] = value
    with pytest.raises(ValueError, match='outside'):
        controller.select_probe_job(run, [job()], 123)


def test_other_run_label_cannot_consume_lease():
    with pytest.raises(ValueError, match='exactly one'):
        controller.select_probe_job(allowed_run(), [job()], 456)


def test_ambiguous_or_already_running_job_refused():
    with pytest.raises(ValueError, match='exactly one'):
        controller.select_probe_job(allowed_run(), [job(),job()], 123)
    current = job()
    current['status'] = 'in_progress'
    with pytest.raises(ValueError, match='exactly one'):
        controller.select_probe_job(allowed_run(), [current], 123)


def test_cleanup_deregisters_exact_lease_even_when_guest_stop_fails(monkeypatch):
    monkeypatch.setattr(controller.vm, 'stop_and_delete', lambda *args: (_ for _ in ()).throw(RuntimeError('private diagnostics')))
    monkeypatch.setattr(controller, 'api', lambda path: {'runners': [{'id': 42}, {'id': 99}]})
    calls = []
    monkeypatch.setattr(controller.subprocess, 'run', lambda args, **kwargs: calls.append(args))
    receipt = {'status': 'GITHUB_QUALIFICATION_CASE_PASSED'}
    with pytest.raises(RuntimeError, match='cleanup incomplete'):
        controller.cleanup_lease('osvox-probe-owned', None, None, 42, receipt)
    assert calls[0][2].endswith('/42')
    assert receipt['status'] == 'CLEANUP_FAILED'
    assert receipt['guest_destroyed'] is False
    assert receipt['runner_deregistered'] is True
    assert receipt['cleanup_errors'] == ['guest:RuntimeError']


def test_cleanup_records_real_success(monkeypatch):
    monkeypatch.setattr(controller.vm, 'stop_and_delete', lambda *args: None)
    monkeypatch.setattr(controller, 'api', lambda path: {'runners': []})
    receipt = {}
    controller.cleanup_lease('osvox-probe-owned', None, None, 42, receipt)
    assert receipt == {'guest_destroyed': True, 'runner_deregistered': True}
