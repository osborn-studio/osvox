# Independent-process checkpoint verification

2026-10-07 (Asia/Shanghai). Local-only PR84 verification; no production code changed.

The compiled production cache is exercised by independent child processes. One child retains a three-byte synthetic catalog file and holds the job lease. A second process must receive the typed busy failure. The parent kills only its owned holder using SIGKILL, waits for its exit, then a fresh process reacquires the lease and rehashes the retained file successfully. Readiness uses a bounded pipe/select handshake rather than a sleep. Children and fixtures are confined to a temporary private directory; no network or real model/user data is accessed.

The initial fixture failed reopening because its source had non-private file permissions. The fixture now explicitly sets mode 0600, matching the production download writer. Initial osstack failure evidence is preserved alongside successful finite-loop evidence. Both tasks passed the full synthetic HTTP/cache/progress harness, Ruff, and diff checks. Runs: run_610ba932-17b7-4013-a81d-feec18d2ecdc and run_c166e080-9145-4ded-a79b-7a383f6430fe.

This proves lease exclusion/release and complete-file rehash after a forced synthetic child-process exit. It does **not** prove URLSession daemon reconnection, partial-file byte resume, real App force-quit recovery, GUI or hardware behavior. U06 remains partial. Prior complete-source checkpoint audit timeout remains NOT_PASS; this verification-only addition has not received a new Claude audit. Existing scoped progress audit is unchanged. No push, CI, deployment, or new paid model request occurred.
