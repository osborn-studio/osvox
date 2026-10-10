"""Qualify disposable macOS guests; never register a runner on the host.

This probe deliberately has no GitHub credentials and does not enable routing.
Run after pulling the digest-pinned base image into the dedicated TART_HOME.
"""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import socket
import stat
import subprocess
import sys
import time
import uuid


ROOT = Path("/Volumes/AIMATE_WORK/CI/osvox")
TART = ROOT / "tools/tart.app/Contents/MacOS/tart"
SOFTNET = Path("/Library/OSVOX-CI/bin/softnet")
SOFTNET_SHA256 = "e5e35d61a6dd7e35a3134732e766c897b7cb6f097080ff00e1e75adeab0471c7"
BASE_NAME = "osvox-base-tahoe-87f3aa5"
# Guest control uses the local virtio channel, with no network exception.
# The guest cannot initiate connections to host, LAN, link-local or Tailscale.
ALLOW = ""
BLOCK = ",".join(
    "out " + target
    for target in (
        "@host", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
        "100.64.0.0/10", "169.254.0.0/16", "127.0.0.0/8",
    )
)


def environment():
    # Do not copy API keys, registry credentials or personal SSH variables.
    return {
        "PATH": "/Library/OSVOX-CI/bin:/usr/bin:/bin:/usr/sbin:/sbin",
        "TART_HOME": str(ROOT / "tart"),
        "TART_NO_AUTO_PRUNE": "1",
        "LANG": "en_US.UTF-8",
    }


def call(*args, timeout=60, check=True):
    return subprocess.run(
        [str(TART), *args], env=environment(), capture_output=True,
        text=True, timeout=timeout, check=check,
    )


def guest(name, code, timeout=60, check=True):
    return call("exec", name, "/usr/bin/python3", "-c", code,
                timeout=timeout, check=check)


def stop_and_delete(name, process):
    if not re.fullmatch(r"osvox-probe-[0-9a-f]{32}", name):
        raise ValueError("Refusing to delete a non-probe VM")
    call("stop", name, check=False)
    if process is not None:
        try:
            process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            process.wait(timeout=20)
    if (ROOT / "tart/vms" / name).exists():
        call("delete", name)
    if (ROOT / "tart/vms" / name).exists():
        raise RuntimeError("Disposable guest directory remains")


def qualify(base, receipt):
    if base != BASE_NAME:
        raise ValueError("Refusing to clone an unqualified or personal base VM")
    if hashlib.sha256(SOFTNET.read_bytes()).hexdigest() != SOFTNET_SHA256:
        raise RuntimeError("Network helper hash mismatch")
    helper_stat = SOFTNET.stat()
    if (helper_stat.st_uid != 0 or helper_stat.st_mode & 0o022
            or not helper_stat.st_mode & stat.S_ISUID or SOFTNET.is_symlink()):
        raise RuntimeError("Network helper must be root-owned, setuid and not writable")
    # Verify every uncompressed disk layer and NVRAM before executing image code.
    verification = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("verify_macos_base.py")),
         "--base", base], env=environment(), capture_output=True, text=True,
        check=True, timeout=900,
    )
    receipt["base_image_verification"] = json.loads(verification.stdout)
    receipt["probe_script_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    receipt["passes"] = []
    canary = "osvox-isolation-" + uuid.uuid4().hex
    listener = socket.socket()
    listener.bind(("0.0.0.0", 0))
    listener.listen()
    listener.settimeout(0.2)
    port = listener.getsockname()[1]
    try:
        for round_number in (1, 2):
            name = "osvox-probe-" + uuid.uuid4().hex
            process = None
            try:
                call("clone", base, name, timeout=180)
                call("set", name, "--cpu", "4", "--memory", "6144")
                log = (ROOT / "logs" / (name + ".log")).open("w")
                try:
                    process = subprocess.Popen(
                        [str(TART), "run", name, "--no-graphics", "--no-audio",
                         "--no-clipboard", "--no-usb-accessories",
                         "--net-softnet-block", BLOCK],
                        env=environment(), stdout=log, stderr=log,
                        start_new_session=True,
                    )
                finally:
                    log.close()
                deadline = time.monotonic() + 180
                while True:
                    try:
                        result = guest(name, "print('GUEST_READY')", check=False, timeout=10)
                    except subprocess.TimeoutExpired:
                        result = None
                    if result and result.returncode == 0 and "GUEST_READY" in result.stdout:
                        break
                    if process.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError("Guest did not become ready; inspect VM log")
                    time.sleep(3)
                code = f"""
import json, os, pathlib, socket, subprocess, urllib.request
assert not os.path.exists('/Volumes/AIMATE_WORK')
assert not os.path.exists('/Users/osborn')
shared=pathlib.Path('/Volumes/My Shared Files')
assert not shared.exists() or not list(shared.iterdir())
p=pathlib.Path('/tmp/{canary}')
assert not p.exists(), 'Previous guest canary leaked into fresh guest'
p.write_text('synthetic guest-only canary')
# DNS must use public resolvers; the shared-network gateway is deliberately blocked.
services=subprocess.check_output(['/usr/sbin/networksetup','-listallnetworkservices'],text=True).splitlines()[1:]
for service in services:
    if service and not service.startswith('*'):
        subprocess.run(['/usr/bin/sudo','-n','/usr/sbin/networksetup','-setdnsservers',service,'1.1.1.1','8.8.8.8'],check=True)
with urllib.request.urlopen('https://api.github.com/zen',timeout=15) as response:
    assert response.status == 200
    response.read(4096)
swift_version=subprocess.check_output(['/usr/bin/swift','--version'],text=True).strip()
sdk_version=subprocess.check_output(['/usr/bin/xcrun','--sdk','macosx','--show-sdk-version'],text=True).strip()
runner_version=subprocess.check_output(['/Users/admin/actions-runner/bin/Runner.Listener','--version'],text=True).strip()
gateway=subprocess.check_output(['/sbin/route','-n','get','default'],text=True)
gateway=[x.split(':',1)[1].strip() for x in gateway.splitlines() if 'gateway:' in x][0]
denied=[]
for target in [gateway, '192.168.31.1', '100.100.100.100', '169.254.169.254']:
    try:
        s=socket.create_connection((target,{port}),timeout=2);s.close()
    except OSError:
        denied.append(target)
    else:
        raise RuntimeError('Private egress was allowed: '+target)
v6=socket.socket(socket.AF_INET6,socket.SOCK_STREAM);v6.settimeout(2)
try:
    v6.connect(('2606:4700:4700::1111',443))
except OSError:
    pass
else:
    raise RuntimeError('IPv6 path bypasses IPv4 isolation policy')
finally:
    v6.close()
print(json.dumps({{'files_unshared':True,'denied_targets':denied,'ipv6_unavailable':True,'public_https_available':True,'swift_version':swift_version,'sdk_version':sdk_version,'runner_version':runner_version}}))
"""
                result = guest(name, code, timeout=30)
                if len(result.stdout) > 32768:
                    raise RuntimeError("Unexpectedly large probe output")
                observation = json.loads(result.stdout)
                try:
                    unexpected, _ = listener.accept()
                except socket.timeout:
                    pass
                else:
                    unexpected.close()
                    raise RuntimeError("Host canary received guest connection")
                failed = guest(name, "raise SystemExit(37)", check=False)
                if failed.returncode != 37:
                    raise RuntimeError("Guest failure did not propagate exact exit status")
                # Simulate cancellation of the controller's guest operation.
                cancelled = False
                try:
                    guest(name, "import time; time.sleep(300)", timeout=2)
                except subprocess.TimeoutExpired:
                    cancelled = True
                if not cancelled:
                    raise RuntimeError("Cancellation did not interrupt operation")
                receipt["passes"].append({"round": round_number, "isolation": observation,
                                          "failure_exit": 37, "operation_cancelled": True})
            finally:
                stop_and_delete(name, process)
            receipt["passes"][-1]["guest_destroyed"] = True
    finally:
        listener.close()
    receipt["status"] = "LOCAL_VM_LIFECYCLE_PASSED"
    receipt["github_failure_cancel_fallback"] = "NOT_RUN"
    receipt["python_swift_equivalence"] = "NOT_RUN"


def main():
    def terminate(signum, frame):
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, terminate)
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True, choices=[BASE_NAME])
    args = parser.parse_args()
    (ROOT / "logs").mkdir(parents=True, exist_ok=True)
    receipt = {"status": "FAILED", "base": args.base, "network_allow": ALLOW,
               "network_block": BLOCK}
    with (ROOT / "controller/probe.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            qualify(args.base, receipt)
        finally:
            (ROOT / "controller/vm-probe-receipt.json").write_text(
                json.dumps(receipt, indent=2) + "\n")
    print(receipt["status"])


if __name__ == "__main__":
    main()
