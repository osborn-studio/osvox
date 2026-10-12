# Isolated Mac fleet service candidate

This candidate adds a central single-slot dispatcher and fixed Studio/mini
runtimes. It is not enabled production routing. Studio is preferred only after
its local qualification; mini is the fallback before any lease is reserved.
An uncertain lease is never moved to another host or replayed.

The controller runs on mini. Identical hash-verified immutable source directories
are installed at the same absolute path under
`/Users/osborn/.local/share/osvox-macos-ci/service-<digest>` on both `osborn`
accounts. Tool/source directories may remain readable by `eva`; controller
state belongs in private `/Users/osborn/.local/state/osvox-macos-fleet` and
`osvox-macos-runtime-{mini,studio}` directories. No host credentials are placed
in the VM or the shared tools directory.

The central fleet lock remains held during a turn. A local/SSH RPC session holds
the host's existing capacity lock across prepare, registration, blocking launch,
VM cleanup, exact GitHub runner removal, and independent final proofs. Closing a
timed-out launch session does not kill its runtime; the lease stays quarantined
and recovery waits for the host lock. Children receive `/dev/null` stdin except
the ephemeral JIT client. That client receives JIT over stdin; inside the
disposable guest only, the runner's own CLI consumes it as a guest argument.

VM state advances `prepared -> clone_unknown -> owned -> vm_absent`. Prepare is
durable before GitHub registration; clone intent is durable before Tart clone.
An unknown clone cannot be restarted. Disk/NVRAM verification has a 600-second
subprocess bound. Controller launch timeout derives from all launcher bounds
plus margin. No host shares, extra disks, clipboard, audio or USB passthrough are
enabled; each guest uses 4 vCPU and 6 GiB. Any live Softnet helper blocks host
capacity reuse, even if its command line lacks the VM name.

Production admission is exact osvox main-push `swift-build`, workflow bytes,
run/attempt/job labels, group 3 scope, and the production repository flag.
Qualification admission is separately approved, exact
`codex/macos-fleet-qualification` branch and
`.github/workflows/macos-fleet-qualification.yml`, exact host tag and workflow
hash. It requires one explicit local-qualified host and cannot enable/read the
production flag. The dedicated qualification workflow has one self-contained
Swift SDK job; no Windows/release siblings and no repository checkout.

Recovery precedes admission even with broken/disabled config. It stops only
bound VMs, proves processes and VM directories absent, then reconciles exact
terminal Swift assignment and runner absence. It has no cancellation API.
Unknown registration with no discoverable runner and an unassigned launched job
remain operator quarantine; do not edit journals or manufacture receipts.

Multicast/reserved IPv4 joins the host/private/Tailscale/link-local deny rules.
The published [Softnet 0.24.1 VM filter](https://github.com/openai/softnet/blob/0.24.1/lib/proxy/vm.rs)
accepts ARP/IPv4 and rejects other Ethernet protocols. Actual privileged-guest
IPv6/multicast/private-network probes remain a separate live gate on each host.

Local controller tests and code audits do not qualify deployment. Real local VM
and service-owned GitHub success/failure/cancel/crash/registration-loss/API-fault
evidence, completed exact-source Opus 5.5 firstParty review, rollout and rollback
readback remain required before setting `OSVOX_MACOS_ISOLATED_RUNNERS=true`.
Windows, releases, approval protection and budgets retain their current policy.

Host login-keychain availability is also an operational requirement of macOS
Virtualization.framework. Studio initially failed to create its host key because
the dedicated osborn account had no login keychain. Creating and unlocking it
interactively over SSH, then setting the user login-keychain role, allowed a
fresh byte-verified VM to boot and pass privileged isolation/crash probes without
a GUI login. This is the [Tart headless workaround](https://tart.run/faq/#create-and-unlock-the-login-keychain-via-the-terminal):

```sh
ssh -t osborn@100.88.201.123
# Run the following inside that osborn SSH session.
if [ ! -f "$HOME/Library/Keychains/login.keychain-db" ]; then
  security create-keychain login.keychain
fi
security unlock-keychain login.keychain &&
security login-keychain -d user -s login.keychain
```

Enter a non-empty password only at the interactive prompts. The dispatcher never
stores or supplies that password. After reboot or a keychain lock, operator
unlock may be required again; unattended OS-reboot recovery has not been
qualified by the process-SIGKILL tests. Keep admission disabled while restoring
host availability and retain recovery for existing leases.
