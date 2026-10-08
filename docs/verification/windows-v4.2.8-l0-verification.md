# Windows v4.2.8 L0 verification — 2026-10-09

This record is execution evidence, not a change to the frozen design or the owner-approved 85-task overlay. Overlay SHA-256: `d4720c03a95917f72da281cb7141a90583705fca039661b0a41791ad908303f9`.

## Qualified progress

T00, T47q, T01c and T02 meet their required local verification level. 81 of 85 tasks remain incomplete at their required levels. T06a has tested local native credential implementation, but Windows CI and cross-process qualification remain NOT_RUN. T02c has split preflight phases but does not qualify full-SKU runtime artifacts. T03 remains incomplete; T03b has its ADR and seven synthetic restart/retention tests, but cannot complete before T03.

T47q only changes this candidate's release workflow; merge it before creating any preview tag. The existing main workflow is not changed by this local branch.

## Verification and audit

The final osstack Loop ran one aggregate verification task successfully. Its driver checked the exact 19-file source binding before execution: 202 Python tests passed, 72 Rust tests passed, 2 native credential tests were ignored, and 18 Node static contract tests passed. Formatting, Ruff and diff checks passed. Windows hardware results are not inferred from macOS execution. Raw command receipts, JUnit and logs are retained under `build/windows-v4.2.8/`.

Claude CLI explicitly requested `claude-opus-5-5`. The final complete supplied-source review returned APPROVE, with actual canonicalModel `claude-opus-5-5`, provider `firstParty`. It was a static review: Claude did not execute tests or recompute hashes. Earlier REQUEST_CHANGES and the conditional approval are retained rather than counted as final approval. After the final review input was captured, only one trailing blank line in the release workflow was removed; `audit-whitespace-delta.json` binds both exact versions and proves all other 18 reviewed files unchanged.

The Context baseline was read from published source 36212e0 at authoring time; the automated test now compares HEAD blobs as a shallow-checkout-compatible drift detector. Future Context implementation must explicitly record baseline drift, rather than weaken the test or overwrite the frozen inventory silently. The audit's malformed-root defensive-catch suggestion remains a nonblocking hardening note; approved overlay SHA validation precedes parsing.

## Delivery limits

No push, CI, tag, Windows installer, installation or release occurred. Fresh organization Actions spend plus reserved usage has not been reconciled; the existing USD 200 stop and Windows USD 185 cutoff remain in force. Windows device/operator qualification, cross-process credentials, native accessibility, production L5 and signing/release qualification are still pending. No real Feishu message or user-data mutation was performed. macOS 4.2.7 release assets remain unchanged.

The user deleted **Vox remaining delivery loop**; it remains deleted. This verification does not recreate recurring automation. See `windows-v4.2.8-execution-progress.json` for exact source hashes and task-level status.
