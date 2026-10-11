import fcntl
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import time
import uuid

ROOT = Path("/var/lib/osvox-ci")
PIN = "012d81fade7e8ff4428fc35dfeee711d66d1f47d5ea9c5c8ced96a85b959835c"
BASE = ROOT / ("images/ubuntu-jammy-amd64-" + PIN + ".img")
RECEIPT = ROOT / "evidence/local-vm-probe.json"


def run(args, **kwargs):
    return subprocess.run(args, capture_output=True, text=True, check=True, timeout=60, **kwargs)


def ssh(port, key, command, timeout=15, check=True):
    return subprocess.run(
        [
            "ssh",
            "-o",
            "BatchMode=yes",
            "-o",
            "IdentitiesOnly=yes",
            "-o",
            "IdentityAgent=none",
            "-o",
            "StrictHostKeyChecking=no",
            "-o",
            "UserKnownHostsFile=/dev/null",
            "-o",
            "ConnectTimeout=3",
            "-i",
            str(key),
            "-p",
            str(port),
            "ubuntu@127.0.0.1",
            command,
        ],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=check,
    )


def forbid_new_privileges():
    if os.getuid() == 0:
        raise RuntimeError("QEMU must run unprivileged")
    if ctypes.CDLL(None, use_errno=True).prctl(38, 1, 0, 0, 0) != 0:
        raise RuntimeError("Failed to enforce no_new_privs")


def main():
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(SystemExit(143)))
    receipt = {
        "status": "FAILED",
        "image_sha256": PIN,
        "rounds": [],
        "github_failure": "NOT_RUN",
        "github_cancel": "NOT_RUN",
        "hosted_fallback": "NOT_RUN",
    }
    with Path("/var/lock/osborn-ci-vm-capacity.lock").open("r+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert os.access("/dev/kvm", os.R_OK | os.W_OK)
        h = hashlib.sha256()
        with BASE.open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                h.update(block)
        assert h.hexdigest() == PIN
        run(
            [
                "gpgv",
                "--keyring",
                "/usr/share/keyrings/ubuntu-cloudimage-keyring.gpg",
                str(ROOT / "images/SHA256SUMS.gpg"),
                str(ROOT / "images/SHA256SUMS.candidate"),
            ]
        )
        sums = (ROOT / "images/SHA256SUMS.candidate").read_text()
        assert PIN + " *jammy-server-cloudimg-amd64.img" in sums
        for round_number in (1, 2):
            folder = ROOT / "work" / ("probe-" + uuid.uuid4().hex)
            folder.mkdir(mode=0o700)
            key = folder / "guest-key"
            vm = None
            proxy = None
            serial = None
            result = {"round": round_number, "guest": folder.name, "destroyed": False}
            try:
                run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)])
                pub = Path(str(key) + ".pub").read_text().strip()
                (folder / "user-data").write_text(
                    "#cloud-config\nusers:\n  - name: ubuntu\n    sudo: ALL=(ALL) NOPASSWD:ALL\n    shell: /bin/bash\n    ssh_authorized_keys:\n      - "
                    + pub
                    + "\nssh_pwauth: false\ndisable_root: true\n"
                )
                (folder / "meta-data").write_text(
                    "instance-id: " + folder.name + "\nlocal-hostname: osvox-probe\n"
                )
                run(
                    [
                        "cloud-localds",
                        str(folder / "seed.img"),
                        str(folder / "user-data"),
                        str(folder / "meta-data"),
                    ]
                )
                run(
                    [
                        "qemu-img",
                        "create",
                        "-f",
                        "qcow2",
                        "-F",
                        "qcow2",
                        "-b",
                        str(BASE),
                        str(folder / "disk.qcow2"),
                    ]
                )
                run(["qemu-img", "resize", str(folder / "disk.qcow2"), "20G"])
                with socket.socket() as selection:
                    selection.bind(("127.0.0.1", 0))
                    port = selection.getsockname()[1]
                proxy_path = folder / "proxy.sock"
                proxy = subprocess.Popen(
                    ["python3", str(ROOT / "controller/public_proxy.py"), str(proxy_path)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                for _ in range(50):
                    if proxy_path.exists():
                        break
                    if proxy.poll() is not None:
                        raise RuntimeError("Proxy failed")
                    time.sleep(0.1)
                assert proxy_path.exists()
                network = f"user,id=n0,restrict=on,ipv6=off,hostfwd=tcp:127.0.0.1:{port}-:22,guestfwd=tcp:10.0.2.100:3128-cmd:/usr/bin/python3 {ROOT}/controller/proxy_relay.py {proxy_path}"
                serial = (folder / "serial.log").open("w")
                vm = subprocess.Popen(
                    [
                        "qemu-system-x86_64",
                        "-enable-kvm",
                        "-cpu",
                        "host",
                        "-smp",
                        "8",
                        "-m",
                        "16384",
                        "-display",
                        "none",
                        "-monitor",
                        "none",
                        "-serial",
                        "stdio",
                        "-no-reboot",
                        "-sandbox",
                        "on,obsolete=deny,elevateprivileges=allow,spawn=allow,resourcecontrol=deny",
                        "-drive",
                        f"file={folder}/disk.qcow2,format=qcow2,if=virtio",
                        "-drive",
                        f"file={folder}/seed.img,format=raw,if=virtio,readonly=on",
                        "-netdev",
                        network,
                        "-device",
                        "virtio-net-pci,netdev=n0",
                    ],
                    stdin=subprocess.DEVNULL,
                    stdout=serial,
                    stderr=serial,
                    start_new_session=True,
                    preexec_fn=forbid_new_privileges,
                )
                deadline = time.monotonic() + 180
                while time.monotonic() < deadline:
                    if vm.poll() is not None:
                        raise RuntimeError("VM exited; inspect owned serial log")
                    try:
                        ready = ssh(port, key, "echo READY", check=False)
                        if ready.returncode == 0 and ready.stdout.strip() == "READY":
                            break
                    except subprocess.TimeoutExpired:
                        pass
                    time.sleep(3)
                else:
                    raise RuntimeError("Guest readiness timeout")
                print("GUEST_READY " + folder.name, flush=True)
                probe = r"""python3 - <<'GUEST'
import json, pathlib, socket, subprocess
for path in ('/home/osborn','/Volumes/AIMATE_WORK','/mnt/host','/var/run/docker.sock'):
    assert not pathlib.Path(path).exists(),path
assert not pathlib.Path('/tmp/osvox-round-one-canary').exists()
blocked=[]
for address in ('10.0.2.2','192.168.10.20','192.168.10.1','100.86.85.49','100.64.26.27','169.254.169.254','1.1.1.1'):
    try:
        s=socket.create_connection((address,443),timeout=1);s.close()
    except OSError:blocked.append(address)
    else:raise AssertionError('Direct network reachable '+address)
for target in ('192.168.10.20:443','100.86.85.49:443','169.254.169.254:443','127.0.0.1:443'):
    with socket.create_connection(('10.0.2.100',3128),timeout=5) as s:
        s.sendall(('CONNECT '+target+' HTTP/1.1\r\n\r\n').encode())
        assert b'403' in s.recv(1024),target
https=subprocess.run(['curl','--fail','--silent','--show-error','--max-time','25','--proxy','http://10.0.2.100:3128','https://api.github.com/zen'],capture_output=True,text=True)
assert https.returncode==0,https.stderr
print(json.dumps({'unshared_paths':True,'blocked_direct_targets':blocked,'proxy_private_denied':True,'public_https':True}))
GUEST"""
                observed = ssh(port, key, probe, timeout=50, check=False)
                if observed.returncode:
                    result["probe_error"] = observed.stderr[-4000:]
                    raise RuntimeError("Synthetic isolation probe failed; see receipt probe_error")
                result["isolation"] = json.loads(observed.stdout)
                failure = ssh(port, key, "exit 37", check=False)
                assert failure.returncode == 37
                result["failure_exit"] = 37
                if round_number == 1:
                    ssh(port, key, "touch /tmp/osvox-round-one-canary")
                cancellation = subprocess.Popen(
                    [
                        "ssh",
                        "-o",
                        "BatchMode=yes",
                        "-o",
                        "IdentitiesOnly=yes",
                        "-o",
                        "IdentityAgent=none",
                        "-o",
                        "StrictHostKeyChecking=no",
                        "-o",
                        "UserKnownHostsFile=/dev/null",
                        "-i",
                        str(key),
                        "-p",
                        str(port),
                        "ubuntu@127.0.0.1",
                        "echo RUNNING; sleep 300",
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                )
                assert cancellation.stdout.readline().strip() == "RUNNING"
                cancellation.terminate()
                cancellation.wait(timeout=10)
                result["cancelled_running_operation"] = True
            finally:
                for process in (vm, proxy):
                    if process is not None and process.poll() is None:
                        os.killpg(process.pid, signal.SIGTERM)
                        try:
                            process.wait(timeout=15)
                        except subprocess.TimeoutExpired:
                            os.killpg(process.pid, signal.SIGKILL)
                            process.wait(timeout=10)
                if serial is not None:
                    serial.close()
                # Only this owned UUID directory, never a parent or another job.
                assert (
                    folder.parent == ROOT / "work"
                    and folder.name.startswith("probe-")
                    and len(folder.name) == 38
                )
                serial_path = folder / "serial.log"
                if serial_path.exists():
                    shutil.copyfile(serial_path, ROOT / "logs" / ("serial-" + folder.name + ".log"))
                shutil.rmtree(folder)
                result["destroyed"] = not folder.exists()
                receipt["rounds"].append(result)
                RECEIPT.write_text(json.dumps(receipt, indent=2) + "\n")
            print("GUEST_DESTROYED " + folder.name, flush=True)
        assert all(
            r.get("isolation", {}).get("public_https") and r["destroyed"] for r in receipt["rounds"]
        )
        receipt["status"] = "LOCAL_LINUX_VM_ISOLATION_PASSED"
        RECEIPT.write_text(json.dumps(receipt, indent=2) + "\n")
        print(json.dumps(receipt), flush=True)


if __name__ == "__main__":
    main()
