# Retained original paging audit disposition

Three bounded tools-disabled Claude CLI static snapshots use explicit
--model claude-sonnet-5-5. All three JSONs have actual sole modelUsage and
canonicalModel claude-sonnet-5-5, firstParty, is_error=false and substantive
results: retained-pages-sonnet.json, retained-pages-final-sonnet.json and
retained-pages-closed-sonnet.json. The final review finds no blocking findings
in its supplied excerpts; it did not execute tests or GUI and is not a full-tree
release approval. A final duplicate-receipt defensive repair has independent
regression coverage after that snapshot, rather than a fourth model review.

| Finding | Repair/evidence |
|---|---|
| Later-page originals fail first20 copy check | selected scoped pending+receipt lookup and full-value equality; actual page3 copyguard passes |
| Offset>0 without snapshot can drift | required token; regression throws conflict, including first-page stale token |
| Silent copy refusal risks pasting older clipboard | inline fixed notice; stale page cleared; clipboard untouched on refusal |
| Same event in current/legacy scope collides in ForEach | scoped reviewKey; actual two-scope same-event fixture retains both originals and accepts each exact copy |
| Every copy HMACs whole queue | only selected row digest computed; bounded snapshot still covers entire review |
| Composite receipt string keys can collide on corrupted legacy data | separate scope/event index; strict owned identifiers reject corrupt fixture |
| Duplicate pending original identity | review rejects ambiguity; copy requires exactly one current pending match; original files retained |
| Duplicate receipt first-vs-last mismatch | existing loader rejects duplicates; final snapshot rejects duplicate index entries and selected-copy rejects count>1; persisted duplicate fixture preserved |
| Receipt-less local originals invisible | explicit.local review/copy, preflush41-row fixture asserts0 requests; changed state rejects old local rendered row |
| Stale visible snapshot after deactivation | parent didResignActive/onDisappear clears rows/page/error/key; GUI/lock behavior remains unexecuted |
| Dead first20 API | rg confirms only regression harness uses retainedInputs; mounted UI and canReview never use it |

No network, persist, archive, deletion or migration occurs in paging/copy checks.
Scope is current configured local identity/origin/target, not proof of live server
membership. MainActor methods and check-to-pasteboard contain no await; this
rules out another task on that actor interleaving, not external same-user
Keychain/pasteboard mutation or clipboard-manager access. Stored memory and OS
copies cannot be erased by hiding the view. Entire scoped queue mutations
conservatively invalidate pagination; reload churn remains an intentional limit.

Reported model hypotheses were not accepted as evidence: its pasted duplicate
digest method was overlapping excerpts, not actual source; actual native build
passes. The supplied initial excerpt did not include loader/actor lifecycle;
those are independently inspected and the exact regressions are run. Optional
clipboards/Universal Clipboard behavior was not changed or tested.

Actual final whole affected native evidence: task_99e6a764 /
run_d2005213-1489-427b-9e30-78aadf3fe94b passes three production client/state
harnesses, complete native SDK26.5 build, Ruff/diff. Subsequent duplicate-receipt
repair reruns the queue/client harness and complete build; see
retained-context-pages.md for its final Loop identity. Only synthetic temporary
storage/credentials and injected transport were used; no real tenant/Keychain/
clipboard/user record or production change.

Capacity/archive, unknown private mutation ledger, old-scope/unverified actor
migration, installed GUI/VoiceOver and final release remain unfinished. No
receipt or unknown/blocked/conflicting original was deleted to bypass capacity.
