# Private input audit disposition

Actual first-party model: `claude-sonnet-5-5`; successful JSONs preserve `is_error:false`, modelUsage and canonicalModel. These are static code reviews, not executed tests, GUI acceptance or release approval.

Foundation review repairs: decoding no longer expires old input with current clock skew; write-only future bound uses injected clock. Strict scope-basename equality supports exact-cap replacement. Both input/request stores inspect static intermediate ancestors (owned directory, no symlink/group-other write) before creating or treating absence as optional. Optional lookup returns nil/false only for genuine ENOENT under checked ancestors; existing directory can create `.vault.lock`.

Consumer first review:

1. Same-value save already calls `checkDirectory(create:true)` and reflushes the entire bootstrap chain before equality. To make retry guarantee explicit and regression-resistant it now additionally flushes the actual parent and reports `.installed` on failure. No HTTP follows failed binding.
2. Corrupt/missing/wrong keys and unsafe sibling quota files remain failclosed. This preserves the only cipher but can pause submissions; non-destructive operator recovery is outstanding, not declared solved.
3. Edit save uses max(local now, original source changed timestamp); write skew remains bounded to 300 seconds. Existing snapshot decode is clock-independent.
4. Archived unknown request intentionally blocks restoring an input until its original request is reconciled/replaced. In particular an interrupted bind must not turn an unbound original into a fresh event. UI now distinguishes this `pending` state from generic storage failure. Undo remains available for exact archived request.
5. Installed-but-not-flushed save has a dedicated durability status; UI says new ciphertext may be installed, not that the old one is certainly retained.
6. Input save/stage/restore and mutation now require paired request storage; production explicitly provides both stores. Synthetic unpaired configuration sends zero HTTP.

Limits: no disk anti-rollback guarantee, complete memory zeroization, hostile same-user dynamic ancestor protection, signed Keychain ACL or GUI/VoiceOver acceptance. Hidden staging retains plaintext in process memory; suspend/reset clears its references. Initial 60-second audit timeout is not a pass. The second bounded consumer review result is recorded independently, including timeout if it produces no valid result.

Second consumer review timed out at120seconds, no valid JSON/model result. No silent fallback or review-pass claim. Independent final synthetic regression and compilation passed as documented in context-private-inputs.md.
