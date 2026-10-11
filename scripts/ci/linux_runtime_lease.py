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
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(1, signal.SIGTERM, 0, 0, 0) != 0:
        raise RuntimeError("Failed to enforce parent-death cleanup")
    if libc.prctl(38, 1, 0, 0, 0) != 0:
        raise RuntimeError("Failed to enforce no_new_privs")


ARCHIVE = ROOT / "images/runner/actions-runner-linux-x64-2.338.0.tar.gz"
RUNNER_PIN = "af4b794c1bc41d73d40535e3fe092a39f9679cd8d965954c2aca25a05ca41d32"


def main():
    import sys

    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(SystemExit(143)))
    signal.signal(signal.SIGHUP, lambda *_: (_ for _ in ()).throw(SystemExit(129)))
    run_id = sys.argv[1]
    job_timeout = int(sys.argv[2]) if len(sys.argv) == 3 else 420
    assert 60 <= job_timeout <= 1500
    assert run_id.isdigit()
    receipt_path = ROOT / ("evidence/github-lease-" + run_id + ".json")
    qualification = json.loads(RECEIPT.read_text())
    assert qualification["status"] == "LOCAL_LINUX_VM_ISOLATION_PASSED"
    assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() == RUNNER_PIN
    assert hashlib.sha256(BASE.read_bytes()).hexdigest() == PIN
    config = sys.stdin.read().strip()
    assert config and len(config) < 65536
    receipt = {"status": "FAILED", "run_id": run_id, "runner_sha256": RUNNER_PIN}
    with Path("/var/lock/osborn-ci-vm-capacity.lock").open("r+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        folder = ROOT / "work" / ("probe-" + uuid.uuid4().hex)
        folder.mkdir(mode=0o700)
        key = folder / "guest-key"
        vm = None
        proxy = None
        serial = None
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
                preexec_fn=forbid_new_privileges,
            )
            for _ in range(50):
                if proxy_path.exists():
                    break
                if proxy.poll() is not None:
                    raise RuntimeError("Proxy failed")
                time.sleep(0.1)
            assert proxy_path.exists()
            run(
                [
                    "genisoimage",
                    "-quiet",
                    "-o",
                    str(folder / "runner.iso"),
                    "-V",
                    "OSVOX_RUNNER",
                    "-r",
                    str(ARCHIVE),
                ]
            )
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
                    "-drive",
                    f"file={folder}/runner.iso,format=raw,if=virtio,readonly=on",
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
            setup = """set -eu
sudo mkdir -p /mnt/osvox-runner
sudo mount -o ro /dev/vdc /mnt/osvox-runner
mkdir -p /home/ubuntu/runner
cd /home/ubuntu/runner
tar -xzf /mnt/osvox-runner/actions-runner-linux-x64-2.338.0.tar.gz
./bin/Runner.Listener --version
"""
            version = ssh(port, key, setup, timeout=90).stdout.strip().splitlines()[-1]
            assert version == "2.338.0", version
            nnp = Path("/proc/" + str(vm.pid) + "/status").read_text()
            assert "NoNewPrivs:\t1" in nnp
            receipt["qemu_no_new_privs"] = True
            receipt.update(
                {"guest": folder.name, "runner_version": version, "status": "RUNNER_READY"}
            )
            receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
            runner_code = """import os,sys,subprocess
config=sys.stdin.read().strip()
os.umask(0o022)
os.chdir('/home/ubuntu/runner')
os.environ.update({'HTTPS_PROXY':'http://10.0.2.100:3128','HTTP_PROXY':'http://10.0.2.100:3128','NO_PROXY':'localhost,127.0.0.1'})
raise SystemExit(subprocess.call(['./run.sh','--jitconfig',config]))"""
            import shlex

            args = [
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
                "python3 -c " + shlex.quote(runner_code),
            ]
            client = subprocess.Popen(
                args, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            try:
                client.communicate(config.encode(), timeout=job_timeout)
                receipt["runner_exit"] = client.returncode
                receipt["final_runner_version"] = ssh(
                    port, key, "cd /home/ubuntu/runner && ./bin/Runner.Listener --version"
                ).stdout.strip()
                assert receipt["final_runner_version"] == "2.338.0"
                if client.returncode != 0:
                    raise RuntimeError("Runner exited unsuccessfully")
                receipt["status"] = "RUNNER_JOB_FINISHED"
            finally:
                config = None
                if client.poll() is None:
                    client.terminate()
                    try:
                        client.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        client.kill()
                        client.wait(timeout=10)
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
            assert (
                folder.parent == ROOT / "work"
                and folder.name.startswith("probe-")
                and len(folder.name) == 38
            )
            if (folder / "serial.log").exists():
                shutil.copyfile(
                    folder / "serial.log", ROOT / "logs" / ("serial-" + folder.name + ".log")
                )
            shutil.rmtree(folder)
            receipt["destroyed"] = not folder.exists()
            receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt), flush=True)


if __name__ == "__main__":
    main()
