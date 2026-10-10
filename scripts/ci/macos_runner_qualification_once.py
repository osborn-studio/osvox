"""Lease exactly one qualified disposable VM to a dedicated GitHub probe run.

This is a bounded qualification controller, not an enabled Verify worker service.
Owner authentication stays in host gh; only the ephemeral JIT config enters a VM.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import uuid

import macos_vm_probe as vm

GH = '/opt/homebrew/bin/gh'
REPOSITORY = 'osborn-studio/osvox'
GROUP_ID = 3
PROBE_WORKFLOWS = {
    '.github/workflows/macos-runner-qualification-failure.yml',
    '.github/workflows/macos-runner-qualification-cancel.yml',
}


def api(path, payload=None):
    args = [GH, 'api', path]
    if payload is not None:
        args += ['--method', 'POST', '--input', '-']
    response = subprocess.run(args, input=json.dumps(payload) if payload is not None else None,
                              capture_output=True, text=True, timeout=30)
    if response.returncode:
        # JIT API response/diagnostics may contain credentials: never print them.
        raise RuntimeError('GitHub API request failed: ' + path)
    return json.loads(response.stdout)


def select_probe_job(run, jobs, run_id):
    if (run.get('event') != 'push' or run.get('head_branch') != 'codex/osvox-macos-ci-pilot'
            or run.get('head_repository', {}).get('full_name') != REPOSITORY
            or run.get('path') not in PROBE_WORKFLOWS):
        raise ValueError('Run is outside the explicitly allowed qualification workflows')
    eligible = [job for job in jobs if job.get('status') == 'queued'
                and {'osvox-qualification', f'osvox-run-{run_id}'}.issubset(job.get('labels', []))]
    if len(eligible) != 1:
        raise ValueError('Expected exactly one queued qualification job')
    return eligible[0]


def require_vm_evidence():
    receipt = json.loads((vm.ROOT / 'controller/vm-probe-receipt.json').read_text())
    if (receipt.get('status') != 'LOCAL_VM_LIFECYCLE_PASSED'
            or receipt.get('base') != vm.BASE_NAME
            or receipt.get('probe_script_sha256') != hashlib.sha256(Path(vm.__file__).read_bytes()).hexdigest()
            or receipt.get('base_image_verification', {}).get('status') != 'PINNED_IMAGE_BYTES_VERIFIED'):
        raise ValueError('Actual VM qualification evidence is missing or stale')
    return receipt


def run_probe(run_id, expected_runner_version, receipt):
    require_vm_evidence()
    group = api(f'orgs/osborn-studio/actions/runner-groups/{GROUP_ID}')
    repositories = api(f'orgs/osborn-studio/actions/runner-groups/{GROUP_ID}/repositories')['repositories']
    if (group.get('visibility') != 'selected' or group.get('allows_public_repositories')
            or [item['full_name'] for item in repositories] != [REPOSITORY]):
        raise ValueError('Runner group access changed; refusing registration')
    run = api(f'repos/{REPOSITORY}/actions/runs/{run_id}')
    job = select_probe_job(run, api(f'repos/{REPOSITORY}/actions/runs/{run_id}/jobs')['jobs'], run_id)
    name = 'osvox-probe-' + uuid.uuid4().hex
    process = None
    runner_id = None
    client = None
    try:
        # Recheck the pristine base bytes before this new clone; no guest starts on stale data.
        verifier = Path(__file__).with_name('verify_macos_base.py')
        subprocess.run(['/usr/bin/python3', str(verifier), '--base', vm.BASE_NAME],
                       check=True, capture_output=True, timeout=900, env=vm.environment())
        vm.call('clone', vm.BASE_NAME, name, timeout=180)
        vm.call('set', name, '--cpu', '4', '--memory', '6144')
        process = subprocess.Popen(
            [str(vm.TART), 'run', name, '--no-graphics', '--no-audio', '--no-clipboard',
             '--no-usb-accessories', '--net-softnet-block', vm.BLOCK], env=vm.environment(),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            try:
                ready = vm.guest(name, "print('READY')", check=False, timeout=10)
            except subprocess.TimeoutExpired:
                continue
            if ready.returncode == 0 and 'READY' in ready.stdout:
                break
            if process.poll() is not None:
                raise RuntimeError('VM exited before guest became ready')
            time.sleep(3)
        else:
            raise RuntimeError('Guest readiness timed out')
        # Public resolvers are configured in this guest only. Preinstalled runner bytes
        # are bound by the verified image, and its real version must match the operator pin.
        prep = """
import json, pathlib, subprocess
services=subprocess.check_output(['/usr/sbin/networksetup','-listallnetworkservices'],text=True).splitlines()[1:]
for service in services:
    if service and not service.startswith('*'):
        subprocess.run(['/usr/bin/sudo','-n','/usr/sbin/networksetup','-setdnsservers',service,'1.1.1.1','8.8.8.8'],check=True)
r=pathlib.Path('/Users/admin/actions-runner')
assert r.is_dir()
version=subprocess.check_output([str(r/'bin/Runner.Listener'),'--version'],text=True).strip()
print(json.dumps({'runner_version':version}))
"""
        version = json.loads(vm.guest(name, prep).stdout)['runner_version']
        if version != expected_runner_version:
            raise ValueError('Guest runner version differs from the pinned version')
        jit = api('orgs/osborn-studio/actions/runners/generate-jitconfig', {
            'name': 'osvox-q-' + uuid.uuid4().hex, 'runner_group_id': GROUP_ID,
            'labels': ['self-hosted', 'macOS', 'ARM64', 'osvox-qualification', f'osvox-run-{run_id}'],
            'work_folder': '_work'})
        runner_id = jit['runner']['id']
        receipt.update({'run_id': run_id, 'job_id': job['id'], 'runner_id': runner_id,
                        'runner_version': version, 'guest': name})
        code = """
import os, subprocess, sys
config=sys.stdin.read().strip()
os.chdir('/Users/admin/actions-runner')
# Avoid check=True: its exception would expose the short-lived config in argv.
raise SystemExit(subprocess.call(['./run.sh','--jitconfig',config]))
"""
        client = subprocess.Popen([str(vm.TART), 'exec', '-i', name, '/usr/bin/python3', '-c', code],
                                  env=vm.environment(), stdin=subprocess.PIPE,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        client.stdin.write(jit['encoded_jit_config'].encode())
        client.stdin.close()
        del jit
        deadline = time.monotonic() + 900
        while time.monotonic() < deadline:
            current = api(f'repos/{REPOSITORY}/actions/jobs/{job["id"]}')
            assigned = current.get('runner_id')
            if assigned and assigned != runner_id:
                raise RuntimeError('Qualification job assigned to an unexpected runner')
            if current.get('status') == 'completed':
                receipt['github_conclusion'] = current.get('conclusion')
                case = 'failure' if run['path'].endswith('-failure.yml') else 'cancel'
                step = next((item for item in current.get('steps', [])
                             if item.get('name') == f'Synthetic {case} probe'), None)
                expected = 'failure' if case == 'failure' else 'cancelled'
                if (assigned != runner_id or current.get('conclusion') != expected
                        or not step or not step.get('started_at')
                        or (case == 'failure' and step.get('conclusion') != 'failure')):
                    raise RuntimeError('Probe did not execute or reach its expected GitHub conclusion')
                receipt['probe_step'] = {key: step.get(key) for key in
                                         ('name', 'status', 'conclusion', 'started_at', 'completed_at')}
                post_version = vm.guest(name,
                    "import subprocess; print(subprocess.check_output(['/Users/admin/actions-runner/bin/Runner.Listener','--version'],text=True).strip())"
                ).stdout.strip()
                receipt['runner_version_after_job'] = post_version
                if post_version != expected_runner_version:
                    raise RuntimeError('Runner changed version during qualification; requalify new bytes')
                receipt['status'] = 'GITHUB_QUALIFICATION_CASE_PASSED'
                break
            if client.poll() is not None:
                raise RuntimeError('Guest runner exited before GitHub completed the job')
            time.sleep(5)
        else:
            raise RuntimeError('Qualification job exceeded 15 minute controller bound')
    finally:
        cleanup_lease(name, process, client, runner_id, receipt)


def cleanup_lease(name, process, client, runner_id, receipt):
    # Every cleanup action is attempted even if an earlier action fails.
    # Store only exception types, never subprocess diagnostics or JIT material.
    failures = []
    try:
        vm.stop_and_delete(name, process)
        receipt['guest_destroyed'] = True
    except Exception as exc:
        receipt['guest_destroyed'] = False
        failures.append('guest:' + type(exc).__name__)
    if client is not None:
        try:
            try:
                client.wait(timeout=20)
            except subprocess.TimeoutExpired:
                client.terminate()
                try:
                    client.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    client.kill()
                    client.wait(timeout=10)
        except Exception as exc:
            failures.append('client:' + type(exc).__name__)
    if runner_id is not None:
        try:
            leftovers = api(f'orgs/osborn-studio/actions/runner-groups/{GROUP_ID}/runners')['runners']
            if any(item['id'] == runner_id for item in leftovers):
                subprocess.run([GH, 'api', f'orgs/osborn-studio/actions/runners/{runner_id}',
                                '--method', 'DELETE'], check=True, capture_output=True, timeout=30)
            receipt['runner_deregistered'] = True
        except Exception as exc:
            failures.append('registration:' + type(exc).__name__)
    if failures:
        receipt['status'] = 'CLEANUP_FAILED'
        receipt['cleanup_errors'] = failures
        raise RuntimeError('Qualification cleanup incomplete')



def main():
    import fcntl
    import signal
    def terminate(signum, frame):
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, terminate)
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-id', required=True, type=int)
    parser.add_argument('--runner-version', required=True)
    args = parser.parse_args()
    receipt = {'status': 'FAILED', 'run_id': args.run_id}
    with (vm.ROOT / 'controller/probe.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            run_probe(args.run_id, args.runner_version, receipt)
        finally:
            (vm.ROOT / f'controller/github-probe-{args.run_id}.json').write_text(
                json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
