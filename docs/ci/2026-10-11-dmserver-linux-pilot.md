# dmserver isolated Linux runner pilot

Status: dedicated runtime isolation passed; Python matrix attempt 2 in progress. Production self-hosted routing remains disabled.

## Verified scope and dedicated storage

The operator authorized dedicated SSH access, read-only service/KVM inventory,
Linux VM isolation and failure/cancellation/fallback acceptance. Approval policy,
Windows verification, and release/deployment workflows are outside the migration.

Mac controller: `/Volumes/AIMATE_WORK/CI/osvox-dmserver`, directory mode 0700.
Server workspace: `/home/osborn/osvox-ci`, directory mode 0700, owned by osborn.
The dedicated Mac SSH key does not replace any existing key or global SSH config.
The server ED25519 key was checked against the operator's handoff fingerprint.
No private SSH key or GitHub Owner token was copied to a guest/server.

Live inventory: dmserver, Ubuntu 22.04 x86_64, 88 logical CPUs, approximately
249 GiB available RAM and 687 GiB available space on the mounted root filesystem.
The old report's 100 GiB root volume is obsolete: it has since been expanded.
The unused sdb volume remains untouched. Running system services include SSH and
Tailscale; no application/database TCP listener was observed during inventory.

KVM exists and osborn now belongs to kvm. The operator installed QEMU 6.2.0
(Ubuntu package 1:6.2+dfsg-2ubuntu6.31), qemu-utils and cloud-image-utils using the
hash-verified installer. No Ubuntu upgrade, reboot, disk formatting or sudoers
edit was performed. Package installation automatically enabled Ubuntu's
qemu-kvm preparation oneshot service; this is not a Runner daemon.

## Image and networking design

Ubuntu Jammy amd64 cloud image SHA-256:
`012d81fade7e8ff4428fc35dfeee711d66d1f47d5ea9c5c8ced96a85b959835c`.
Download approximately 696 MiB. Full bytes verified, and SHA256SUMS.gpg verified
with the installed Ubuntu cloud image keyring. Signer fingerprint:
`D2EB44626FDDC30B513D5BB71A5D6C4C7DB87C81`.

One bounded VM at a time, 8 vCPU, 16 GiB guest memory, owned QCOW2 overlay and
cloud-init seed. No shared home, host directory, Docker socket or USB device.
Networking uses QEMU user-mode restrict=on with IPv6 disabled. Host control SSH
is bound to a random loopback port. Guest egress is limited to a forwarded
CONNECT proxy backed by an owned UNIX socket. The proxy allows port 443 only,
resolves once, rejects any non-public answer and connects to the vetted numeric
address. It rejects private LAN, host, CGNAT/Tailscale, loopback and metadata
addresses; no guest firewall is relied upon for the boundary.

Actual tests must demonstrate positive public HTTPS, negative direct TCP/private
proxy destinations, absent host paths, a fresh second guest without the first
canary, exit 37 propagation, cancellation of an already running operation, and
owned VM/process/overlay destruction. Local results are distinct from GitHub
failure and running-job cancellation evidence.

The first attempts failed in the forwarded response channel and destroyed their
owned VMs. Failure receipts and serial logs were preserved. A retry uses an
absolute relay executable path; no isolation restriction was loosened. The
actual final receipt must be consulted before claiming isolation passed.

## Remaining acceptance and budget

GitHub Runner candidate v2.338.0 linux-x64 archive SHA-256:
`af4b794c1bc41d73d40535e3fe092a39f9679cd8d965954c2aca25a05ca41d32`.
Only a verified archive may enter a guest. Qualification registration and execution have occurred; production service
activation has not. GitHub qualification leases must
be single-use and scoped to exact branch/workflow/run labels. Administrative
GitHub credentials remain on Mac; only JIT material enters an ephemeral guest.

Corrected Actions billing readback (2026-10-11): $201.284 net, displayed as $201.28; organization budget is $250 with prevent_further_usage=true. The earlier $296.60 claim could not be reproduced and is invalidated. Actions SKU totals are Linux $28.292, macOS $113.212, Windows $59.78, storage $0. Advanced Security is a separate product and excluded. API evidence: /Volumes/AIMATE_WORK/CI/osvox-dmserver/evidence/billing-correction.json. The user authorized only one hosted Ubuntu fallback job lasting at most 2 minutes; no budget setting changes are authorized.
The single authorized hosted fallback completed in 4 seconds (details below).
Budgets/settings and approval policies have not changed. Qualification branches
were pushed; production routing remains unchanged on main.

Production activation also requires exact-source comparison with hosted Linux,
a persistent trusted controller with crash cleanup and resource limits, and
independent review of the workflow change. Python jobs currently on macOS must
be audited for platform requirements before any test partition/migration. Swift
and native macOS checks stay on macOS.


## GitHub acceptance results (2026-10-11)

- Intentional exit 37: run 38135746482, failed as expected on Runner 63.
- Running-step cancellation: run 38135746478, cancelled on Runner 64 after
  `Synthetic cancel probe` began; queued cancellation was not used as evidence.
- Authorized hosted Ubuntu fallback: run 38135746461, passed, 4 seconds between
  job started/completed timestamps; timeout remains 2 minutes. No second hosted
  fallback run is authorized or needed.
- Both owned VMs were destroyed. Runners 63 and 64 were automatically removed.
  Pre/post main branch protection JSON matches exactly. Windows and release
  workflow files and production routing have not changed.
- osstack Loop independently verified these receipts successfully. Evidence:
  `/Volumes/AIMATE_WORK/CI/osvox-dmserver/evidence/github-qualification.json`.
- Full Python 3.11/3.12 matrix qualification is in progress on run 38136054210.
  It preserves every existing Python job step, including the model-media/App
  boundary tests. It is separate from production routing.

## Multi-repository resource contract

The infrastructure is QEMU/KVM, not Docker. Repositories may share an immutable
verified base image, but not a running guest, writable overlay, runner
registration, SSH identity, checkout or job credentials. Use distinct groups,
system users and directory roots. Initially permit one VM across the server.
The production runtime staged for administrator installation uses the shared
lock `/var/lock/osborn-ci-vm-capacity.lock` (root:osbornci 0660). Every other
repository controller must adopt the same lock; repository-local locks alone
cannot enforce a server-wide limit. This contract has not yet been adopted by
osborn-wiki; do not claim coordinated activation.

The staged OSVOX production identity is `osvoxci`, root `/var/lib/osvox-ci`,
with a forced SSH dispatcher accepting only status, qualification and bounded
single-use leases. Root owns code, base images and authorized_keys. The
aggregate user slice caps memory at 20 GiB (includes the 16 GiB guest plus
controller overhead), CPU at 800%, and tasks at 512. The dispatcher fails closed
if PAM/cgroup placement or the limits are absent. Runtime creation requires a
local administrator; production remains disabled until dedicated-identity
qualification, controller recovery review, Python qualification and reviewed
workflow routing are complete. No sudoers modifications or existing service
restarts are required.

Cold pilot measurement: approximately 44.7 seconds from lease request/log
creation to first Python GitHub job start. Python download took 130 seconds;
dependency installation 82 seconds. These are cold-environment observations,
not a throughput guarantee or evidence of a 30% speed improvement.


### First complete Python trial and correction

Attempt 1, Python 3.11: the full tests/ step passed in 315 seconds on the cold
8-vCPU/16-GiB guest. The subsequent packaging boundary suite had 14 failures and
48 passes because Ubuntu's login umask 0002 produced group-writable fixture App
directories. The product security checks correctly rejected these directories.
The runner launch environment is corrected to umask 0022; the checks and tests
are retained. The same 62 packaging checks pass locally under 0022; Linux matrix
requalification is still required. Python 3.12 was cancelled while queued to
avoid knowingly repeating the same environment fault. Neither version is
claimed fully qualified yet. This cold measurement does not substantiate the
suggestion that Linux is 30% faster: CPU-bound pytest currently took longer than
the supplied macOS baseline.

The administrator installed the dedicated identity/resource slice. Its forced
SSH status verifies limits and the shared slot. First dedicated-identity VM
qualification failed before VM creation: the copied public SHA256SUMS.gpg had
root-only mode 0600. A checksum-guarded administrator repair adjusts only the
public manifest/signature read permissions and the runner launch umask. No
production routing has been enabled; preserve this failed attempt as evidence.

## Dedicated runtime repair and rollout (2026-10-11)

The operator applied two checksum-verified repairs: public Ubuntu signature
metadata is readable, guest runner startup sets umask 0022, and the mutable
qualification receipt belongs to osvoxci with mode 0600. Static controller code
and immutable image files remain root-owned. Two fresh guests under osvoxci
passed network isolation, exit-37, running-operation cancellation and destruction.
Evidence: dedicated-runtime-qualification.json in the private Mac evidence root.
The original failed attempts remain preserved.

The migration changes only python-test routing and adds a 20-minute job bound.
Job names, Python 3.11/3.12 matrix and every test step remain unchanged. The
default route is hosted Ubuntu. Setting OSVOX_LINUX_ISOLATED_RUNNERS=true selects
one-job Linux runners with the osvox-linux-python and exact osvox-run-ID labels.
Do not enable that variable until the trusted production dispatcher, restart
cleanup and shared-capacity coordination have passed acceptance. No persistent
production dispatcher is claimed by this PR.

Rollback: set the variable false (or delete it), cancel stranded queued jobs and
rerun on hosted Ubuntu. This changes future routing, not already queued jobs.
Retain the independent approval rule and all Windows, Swift and release jobs.
A workflow PR must be approved by another authorized reviewer; no auto-merge.
