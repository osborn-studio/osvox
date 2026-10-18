#!/usr/bin/env bash
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo 'Administrator execution required'; exit 1; }
[[ $(hostname -s) == dmserver && $(uname -m) == x86_64 ]] || { echo "Wrong host: stop"; exit 1; }
source_root=/home/osborn/osvox-ci
bundle="$source_root/controller/runtime-bundle"
runtime=/var/lib/osvox-ci
[[ ! -e "$runtime" ]] || { echo 'Runtime exists: preserve and inspect; no overwrite'; exit 1; }
! id osvoxci >/dev/null 2>&1 || { echo 'Identity exists: preserve and inspect'; exit 1; }
[[ -e /sys/fs/cgroup/cgroup.controllers ]] || { echo 'Unified cgroup v2 required'; exit 1; }
cd "$bundle"
sha256sum --check MANIFEST.sha256
image=ubuntu-jammy-amd64-012d81fade7e8ff4428fc35dfeee711d66d1f47d5ea9c5c8ced96a85b959835c.img
runner=actions-runner-linux-x64-2.338.0.tar.gz
printf '%s\n' "012d81fade7e8ff4428fc35dfeee711d66d1f47d5ea9c5c8ced96a85b959835c  $source_root/images/$image" "af4b794c1bc41d73d40535e3fe092a39f9679cd8d965954c2aca25a05ca41d32  $source_root/images/runner/$runner" | sha256sum -c -
/usr/sbin/useradd --system --user-group --home-dir "$runtime" --shell /bin/sh osvoxci
getent group osbornci >/dev/null || /usr/sbin/groupadd --system osbornci
/usr/sbin/usermod -a -G kvm,osbornci osvoxci
if [[ ! -e /var/lock/osborn-ci-vm-capacity.lock ]]; then
  install -m 660 -o root -g osbornci /dev/null /var/lock/osborn-ci-vm-capacity.lock
fi
[[ ! -L /var/lock/osborn-ci-vm-capacity.lock ]]
[[ $(stat -c %U:%G:%a /var/lock/osborn-ci-vm-capacity.lock) == root:osbornci:660 ]]
install -d -o root -g root -m 755 "$runtime" "$runtime/controller" "$runtime/images" "$runtime/images/runner"
install -m 644 -o root -g root "$bundle/dispatch.py" "$bundle/linux_jit_lease.py" "$bundle/public_proxy.py" "$bundle/proxy_relay.py" "$bundle/linux_vm_probe.py" "$runtime/controller/"
cp --reflink=auto "$source_root/images/$image" "$runtime/images/$image"
cp --reflink=auto "$source_root/images/runner/$runner" "$runtime/images/runner/$runner"
cp "$source_root/images/SHA256SUMS.candidate" "$source_root/images/SHA256SUMS.gpg" "$runtime/images/"
chmod 644 "$runtime/images/$image" "$runtime/images/runner/$runner" "$runtime/images/SHA256SUMS.candidate" "$runtime/images/SHA256SUMS.gpg"
install -d -o osvoxci -g osvoxci -m 700 "$runtime/work" "$runtime/evidence" "$runtime/logs"
install -m 600 -o osvoxci -g osvoxci "$source_root/evidence/local-vm-probe.json" "$runtime/evidence/local-vm-probe.json"
# Lock file must be writable by the controller but code/base images stay root-owned.
install -m 600 -o osvoxci -g osvoxci /dev/null "$runtime/controller/vm.lock"
install -d -o root -g root -m 755 "$runtime/.ssh"
install -m 644 -o root -g root "$bundle/authorized_keys" "$runtime/.ssh/authorized_keys"
uid=$(id -u osvoxci)
install -d -o root -g root -m 755 "/etc/systemd/system/user-${uid}.slice.d"
cat > "/etc/systemd/system/user-${uid}.slice.d/osvox-ci-limits.conf" <<'LIMITS'
[Slice]
MemoryMax=20G
CPUQuota=800%
TasksMax=512
LIMITS
systemctl daemon-reload
# Starts only the new dedicated slice; does not restart existing services.
systemctl start "user-${uid}.slice"
systemctl show "user-${uid}.slice" -p MemoryMax -p CPUQuotaPerSecUSec -p TasksMax
id osvoxci
echo ISOLATED_RUNTIME_INSTALLED_NOT_PRODUCTION_ENABLED
