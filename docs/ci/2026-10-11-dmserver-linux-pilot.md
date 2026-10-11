# dmserver isolated Linux runner pilot

Status: SSH/bootstrap prepared; production CI routing is disabled.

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
Only a verified archive may enter a guest. Registration, execution and production
service activation have not occurred. Future GitHub qualification leases must
be single-use and scoped to exact branch/workflow/run labels. Administrative
GitHub credentials remain on Mac; only JIT material enters an ephemeral guest.

Corrected Actions billing readback (2026-10-11): $201.284 net, displayed as $201.28; organization budget is $250 with prevent_further_usage=true. The earlier $296.60 claim could not be reproduced and is invalidated. Actions SKU totals are Linux $28.292, macOS $113.212, Windows $59.78, storage $0. Advanced Security is a separate product and excluded. API evidence: /Volumes/AIMATE_WORK/CI/osvox-dmserver/evidence/billing-correction.json. The user authorized only one hosted Ubuntu fallback job lasting at most 2 minutes; no budget setting changes are authorized.
No paid hosted fallback job was started; the operator was asked about one bounded
Ubuntu fallback exception. Budgets/settings have not been changed. No PR,
workflow push, approval-policy edit, Windows or release job was started.

Production activation also requires exact-source comparison with hosted Linux,
a persistent trusted controller with crash cleanup and resource limits, and
independent review of the workflow change. Python jobs currently on macOS must
be audited for platform requirements before any test partition/migration. Swift
and native macOS checks stay on macOS.
