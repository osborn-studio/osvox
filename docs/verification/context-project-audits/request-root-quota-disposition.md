# Active request root quota audit disposition — 2026-10-06

Two actual tool-less Sonnet5.5 reviews are preserved: `request-root-quota-sonnet.json` (initial supplied diff) and `request-root-final-sonnet.json` (complete RequestStore source, final quota/install/save/archive ordering). Both `is_error:false`, modelUsage/canonicalModel `claude-sonnet-5-5`, provider `firstParty`. Final verdict: no blocking ordering bug found, three remaining low/nit issues. This is STATIC review, not a test, UI, Keychain or production release pass.

Initial findings:

1. Weak catch: replaced with exact `.unavailable` assertion plus unchanged active ciphertext after copy-without-decision refusal.
2. Unsafe recognized siblings: added actual symlink/hardlink/public-mode/oversize/directory fixtures, direct typed refusal, zero model HTTP, retained editor and byte-identical original.
3. Missing success boundaries: accepted new scope at63 snapshots, new entry at255, exact64,000,000 encrypted bytes; next allocation rejected. Existing scope confirmation at cap and readable above-cap data exercised.
4. Server ack then capacity: real Inbox fake transport inserts quota-pressure fixtures before returning a valid ack; local confirmation refuses, original request remains unknown, subsequent GET reconciliation still refuses without POST. Liveness/retention operator recovery remains a real outstanding limitation, not a reason to falsely confirm.
5. Root inference: real test first failed because directory URL object equality differed by trailing slash. Final code uses explicit private `archive` flag and checked normalized target-parent path; root quota cannot silently disappear because URL directory hints differ. Static intermediate symlink checks remain. No hostile same-user dynamic ancestor race defense claimed.
6. Performance: descriptor-based `fileSize` validates owned/private/singlelink/regular/max2MB metadata; quotas no longer read whole sibling ciphertext. Own record authentication/actual archive copy comparison still read needed bytes.
7. Orphan temps: intentional bounded entry accounting, never auto cleanup.
8. Strict end anchor: ICU `\z` used for all three stores' recognized snapshot regexes; no trailing-newline alias accepted.
9. Archive capacity never authorizes release: exact decision refusal test leaves original active and copy retained, no decision/replacement.

Final three issues:

- Root decision allocation can refuse at byte/entry cap. Kept intentional failclosed; no exemption allowing beyond the bound and no destructive cleanup. Copy remains recoverable, original remains unknown. Explicit inventory/reclamation/key recovery and possible separately reviewed headroom policy remain debt. Exact64MB/entry-cap pressure is possible with recognized ciphertext as well; do not rely on the review's parenthetical that only foreign/orphans can cause it.
- Unrecognized archive files do not count in recognized-cipher byte budget, but all entries count in streamed256-entry limit. Deliberate store allocation budget, not a whole-filesystem disk usage claim; no arbitrary file reads/deletion.
- Comment clarified: encrypted decision permits later overwrite; archive does not delete a slot. Comment-only clarification after final verification does not alter executable code.

Final osstack task `task_666adcc1`, run `run_094646e3-025f-475b-b730-aa348f525876`, loop `loop_f1263b8c-868c-4d61-ab70-e5aa45af7313`: full STATE/log actually read, execute and diff verifier exit0. 2316 expect assertions, full macOS SDK26.5 build and Ruff passed. These are assertions, not2316 test cases. Initial scope-quota failure was a real implementation bug; later safety fixture compile failure was missing outer try; neither counted as pass. No live API/Feishu, real Keychain/user-history or backup writes.
