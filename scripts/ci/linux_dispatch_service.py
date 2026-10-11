"""Single-slot macOS controller service; routing stays disabled until approval.

Only osvox main Python jobs are admitted. Wiki admission remains separate until
its production workflow is approved. No paid fallback, Windows or release jobs.
"""

import base64
import fcntl
import json
import os
from pathlib import Path
import subprocess
import time
import uuid

from linux_dispatch_admission import REPOSITORY, WORKFLOW, admit
from linux_dispatch_journal import LeaseJournal
from linux_dispatch_reconcile import reconcile_pending
from linux_dispatch_observer import GH, atomic_write, snapshot, trusted_config


ROOT = Path.home() / ".local/share/osvox-ci/runtime"
SSH_CONFIG = Path("/Volumes/AIMATE_WORK/CI/osvox-dmserver/ssh/config")


def api(path, method="GET", body=None):
    command = [GH, "api", "--hostname", "github.com", path, "--method", method]
    if body is not None:
        command += ["--input", "-"]
    result = subprocess.run(
        command,
        input=json.dumps(body) if body is not None else None,
        capture_output=True,
        text=True,
        timeout=30,
        env={
            "HOME": str(Path.home()),
            "PATH": "/usr/bin:/bin",
            "GH_PROMPT_DISABLED": "1",
            "GH_PAGER": "cat",
        },
    )
    if result.returncode:
        raise RuntimeError("GitHub request failed")
    return json.loads(result.stdout) if result.stdout.strip() else {}


def remote(namespace, nonce):
    if namespace not in ("osvox", "wiki"):
        raise ValueError("Unknown namespace")
    result = subprocess.run(
        [
            "/usr/bin/ssh",
            "-F",
            str(SSH_CONFIG),
            namespace + "-dmserver-runtime-ci",
            "reconcile " + nonce,
        ],
        capture_output=True,
        text=True,
        timeout=45,
    )
    if result.returncode:
        raise RuntimeError("Remote runtime not quiescent")
    return json.loads(result.stdout)


def lease(run_id, config):
    # No repository strings become shell commands. JIT configuration is stdin-only.
    with (ROOT / "logs" / ("service-lease-" + str(run_id) + "-" + uuid.uuid4().hex + ".log")).open(
        "x"
    ) as log:
        process = subprocess.Popen(
            [
                "/usr/bin/ssh",
                "-F",
                str(SSH_CONFIG),
                "osvox-dmserver-runtime-ci",
                f"lease {run_id} 1500",
            ],
            stdin=subprocess.PIPE,
            stdout=log,
            stderr=log,
        )
        try:
            process.communicate(config.encode(), timeout=1800)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)
            raise
        if process.returncode:
            raise RuntimeError("Lease uncertain: preserve journal")


def cycle(
    config, journal, request=api, reconcile_remote=remote, discover=snapshot, start_lease=lease
):
    # Recover even when admission is disabled; never replay an uncertain lease.
    if journal.pending():
        reconcile_pending(journal, request, reconcile_remote)
        if journal.pending():
            return "QUARANTINED"
    if config.get("routing_approved") is not True:
        return "DISABLED"
    candidates = discover(config)["jobs"]
    for candidate in candidates:
        if candidate.get("admitted") is not True:
            continue
        run_id, attempt, job_id = map(int, candidate["key"].split("-"))
        run = request(f"repos/{REPOSITORY}/actions/runs/{run_id}")
        job = request(f"repos/{REPOSITORY}/actions/jobs/{job_id}")
        raw = request(f"repos/{REPOSITORY}/contents/{WORKFLOW}?ref={run['head_sha']}")
        accepted, _ = admit(
            run, job, base64.b64decode(raw["content"]), config.get("workflow_sha256"), True
        )
        if not accepted or run["run_attempt"] != attempt:
            continue
        name = "osvox-prod-" + uuid.uuid4().hex
        journal.reserve(candidate["key"], name)
        jit = request(
            "orgs/osborn-studio/actions/runners/generate-jitconfig",
            method="POST",
            body={
                "name": name,
                "runner_group_id": 4,
                "labels": job["labels"],
                "work_folder": "_work",
            },
        )
        journal.registered(candidate["key"], jit["runner"]["id"])
        start_lease(run_id, jit["encoded_jit_config"])
        del jit
        reconcile_pending(journal, request, reconcile_remote)
        return "LEASE_PROCESSED"
    return "IDLE"


def main():
    os.umask(0o077)
    for directory in (ROOT, ROOT / "controller", ROOT / "evidence", ROOT / "logs"):
        st = directory.stat()
        if (
            directory.resolve() != directory.absolute()
            or st.st_uid != os.getuid()
            or st.st_mode & 0o022
        ):
            raise RuntimeError("Untrusted controller directory")
    with (ROOT / "controller/service.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        journal = LeaseJournal(ROOT / "controller/service.sqlite")
        while True:
            try:
                config = trusted_config(ROOT / "controller/dispatch-admission.json")
                state = cycle(config, journal)
                result = {
                    "state": state,
                    "routing_approved": config.get("routing_approved") is True,
                }
            except Exception as error:
                # Do not log credentials, remote output or JIT configuration.
                result = {"state": "ERROR_FAIL_CLOSED", "error_type": type(error).__name__}
            atomic_write(
                ROOT / "evidence/dispatch-service.json",
                {
                    **result,
                    "observed_at": time.time(),
                    "pid": os.getpid(),
                    "pending_leases": len(journal.pending()),
                },
            )
            time.sleep(60)


if __name__ == "__main__":
    main()
