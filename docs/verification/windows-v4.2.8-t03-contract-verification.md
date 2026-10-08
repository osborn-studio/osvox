# T03 server-contract verification — 2026-10-09

This is an incremental qualification of synthetic server contracts. It does not complete T03 or authorize T04 completion: client 413 draft retention and Windows session integration are still unqualified. Completion remains 4/85. Frozen design/catalog/overlay bytes are unchanged.

The new default-collected test file has 11 cases covering exact BackupInput/PrivateInput JSON schemas; scoped project catalog and frozen repository attribution; private record readback/reference with no outbox entry; weekly source golden; actual HTTP session `/me` with fractional JSON expiry, no-store and a readback 401 after service logout; 404/409/413/503; every real server receipt state; worker-lock recovery and the exact 3000-second retry cutoff. Rust byte-boundary tests exercise existing validation with ASCII, Chinese and emoji. They do not prove UI draft retention.

Final osstack task `task_b7319f56` passed: 190 Python cases plus 2 subtests; 73 Rust tests; 2 native credential tests ignored; fmt, Ruff and diff checks passed. This aggregate overlaps the earlier L0 suite and must not be added to it as unique-test counts. The state retains the first verification task too; only the latest task binds the corrected final slice.

Claude CLI Opus review initially requested changes. The session fixture had integer/float equality ambiguity; tests were moved into the default tests directory; pending receipt verification and a transport-call assertion were added. The final complete incremental supplied-source review returned APPROVE, actual canonicalModel `claude-opus-5-5`, provider `firstParty`. Static review did not execute tests or calculate hashes. Final 14-file hashes match its supplied sources and the verifier input exactly. Raw first/final audits and verification outputs are retained in `build/windows-v4.2.8/t03-contract-slice/`; earlier failure evidence remains under `first-review/`.

The audit also identified existing T04 gaps: server `unknown` is rejected by client readback, and `blocked` can regress on delayed nonterminal polls. These remain open, disclosed in GAP, and are not fixed by adding fixtures. Rust production bytes were independently confirmed unchanged; only tests were added. The frozen source baseline remains intact.

No push, CI, tag, installer, native acceptance or publication occurred. No real external messages or user data were touched. The deleted recurring automation remains deleted. See execution-progress JSON for exact bindings and task-level limitations.
