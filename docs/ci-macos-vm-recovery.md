# Mac VM recovery prerequisite

This change provides durable VM ownership for the future persistent Mac dispatcher. It does **not** install or enable that dispatcher and does not change Actions routing, Windows jobs, release workflows, approvals or budgets.

The controller must hold the existing dedicated `controller/probe.lock` using an OS advisory lock for the entire clone/run/recovery lifecycle. The private SQLite journal commits an exact run-attempt-job key and a random VM name before cloning. After clone, the controller binds the directory's device and inode before boot. A present VM without that binding is quarantined. Every inventory read is checked, and cleanup rechecks instance identity before deletion. The expected OCI manifest digest is a policy constant; the deployment adapter must separately verify actual cloned bytes against it.

Only journal-owned VMs can be stopped/deleted. Unknown outcomes leave the slot occupied; a job key cannot be replayed even after VM cleanup. Recovery never claims a GitHub lease is resolved. The caller must independently bind and reconcile exact runner ID, run, attempt and job, handle API uncertainty, and bound any wait for terminal state before accepting more work.

Validation: focused tests cover malformed inventory on later reads, replacement/unbound instances, deletion failures, symlink rejection, shared-lock exclusion and replay refusal. A separate local real-VM crash probe is maintained in the dedicated controller directory; its outcome and exact module hash are recorded there. This test has no GitHub credentials or job, so it is not a GitHub scheduling/recovery acceptance result.

Remaining gates before `OSVOX_MACOS_ISOLATED_RUNNERS=true`: integrate this primitive with a durable GitHub lease journal and persistent launchd controller; validate image/helper identities and exact admission policy; qualify service-owned real-job success, cancellation and controller crash; verify runner deregistration and VM absence; restrict the group to the reviewed main workflow; demonstrate operator-visible quarantine and rollback. Keep the flag off until these pass.

A crash during clone before instance binding may leave a partial guest requiring manual inspection. Do not clear journal rows or delete matching-name directories in bulk to bypass that quarantine.

## Local evidence, 2026-10-12 UTC

The actual Mac mini probe passed: a 4-vCPU/6-GiB guest was running when its owning Python controller received SIGKILL (exit -9). A new process reacquired the shared lock, reopened the journal, checked the bound directory identity, stopped and deleted that guest, and observed no remaining ownership. The clone's 261 disk layers (140,000,000,000 uncompressed bytes) and NVRAM were verified against manifest `923c98d32e40ffadb6e6815a9722124b7a57bdf7d7763a708a2b28d1970831bd` before boot. No new image download or GitHub runner registration occurred.

Module SHA-256: `ec70278a15eedacc9a77eca16bb93d05579feaaf0ec2ea954971fe69bfbcfeb1`. All 110 `tests/ci` tests and focused Ruff checks passed. Claude CLI canonical `claude-opus-5-5`, provider `firstParty`, approved the revised local primitive/probe after remediation. osstack Loop `loop_12874972-6901-44f5-b558-59d760828554` verified the receipt/hash/audit binding. Local evidence remains under the dedicated Mac controller's `mac-recovery-qualification` and `mac-recovery-check` directories. None of these results claim persistent GitHub scheduler recovery, cancellation or production enablement.
