# Scoped retained-original paging

T03 increment in PR82. No archive, deletion, resubmission, migration or production
operation is added. Retained records and receipt capacity remain unchanged.

Previously the native review rendered only the first20 rejected/blocked/unknown/
conflicting originals, and copy authorization also searched only those first20.
Receipt-less local unsent originals are now explicitly included as.local, with
no sending implied. The explicit review now reads20 at a time with Previous/Next controls, a displayed
range/total and a current-scope snapshot token. Only the current page is rendered.
Empty review displays0–0/0. No request is sent by reading or changing a page.

The local token HMACs the scope and sorted-key encoded complete review values:
eventID, original text, frozen project, state and record scope. Page indices are
nonnegative multiples of20 within the current range. A changed scoped queue or
actor invalidates the token rather than silently advancing a shifted offset.
The native failure path clears the page and asks for explicit fresh review.
An unchanged persisted queue can resume the same snapshot after restart.

Copy authorization checks the selected current scoped pending item and receipt
(or.local when receipt-less), not only page1, and
requires full equality of event/text/project/state/scope at the click. Delivered/
removed/changed records or another actor fail the guard. The scope still follows
existing verified/legacy rules; this does not widen old-target/unverified-user
migration or establish server permission proof. The underlying snapshot retains
current renderer semantics; it has no push revocation and OS copying/screenshots
cannot be revoked. Refused copy leaves the clipboard unchanged, clears the stale page and shows an
inline notice. Parent foreground loss and disappearance clear rendered snapshots;
actual lock/GUI behavior remains unverified. No plaintext enters a URL, log or new file.

Receipt lookup is indexed once per review rather than repeated per record;
records/receipts above5000, duplicate owned scope/event keys and invalid owned
event identifiers are rejected before token encoding, preserving existing files.
The receipt index uses separate scope/event dictionary keys; the existing receipt
loader already rejects duplicates. Copy also rejects ambiguous pending matches. Existing
queue read limits and the5000 receipt/500 pending enqueue limits remain; paging
is not archive-capacity recovery. Unknown/blocked/conflicting content stays put.

Actual regression constructs41 synthetic rejected originals, reads20+20+1 with
all41 unique IDs, checks range/next/last/previous replay and invalid indices,
allows exact later-page copy, rejects forged text and changed actors, rejects
changed queue snapshot, validates token continuity after restart, and asserts no
HTTP from any read/copy/page action. Only explicitly requested fixture flushes
invoke the in-memory transport. Existing receipt failure/replay/migration and
queue cases remain in the same production client harness.

osstack task_e09f3fc1 / run_e932dc05-c2c8-4fda-a02c-05f72da51934 passed the
production receipt client, private inbox/draft store and weekly source harnesses,
full SDK26.5 native compile, Ruff and diff. Native range text remains its automatic
accessible value rather than being replaced by a generic label; the final
accessibility-text-only repair is separately compiled. Static audit and remaining
limits are recorded in context-project-audits/retained-pages-disposition.md.

Not deployed/installed. GUI/VoiceOver/Cmd-Z and real clipboard/Keychain remain
unexecuted because this Mac is locked. T03 still IN_PROGRESS: archive/reclamation,
old scope migration, pending polling age policy, real canary and release gates
remain. Private unsaved input/unknown mutation persistence is separate unfinished
work; encrypted saved drafts do not close that ledger gap.

Final osstack task_99e6a764 / run_d2005213-1489-427b-9e30-78aadf3fe94b passed
all three native harnesses, complete native compile and Ruff/diff after repairs.
Extra executable cases include preflush receipt-less.local review with zeroHTTP,
stale local state denied after a receipt appears, same-event current/legacy
originals independently rendered/copyable, unanchored cursor refusal, corrupt
identifier/duplicate pending rejection and existing-receipt duplicate loader guard.
A synthetic5000-record two-page plus selected-copy run took about0.265 seconds
on this Mac before final corruption checks; this is not GUI responsiveness or
a latency guarantee. Copy now computes only the selected row digest.

The retainedInputs(limit:) first20 compatibility helper has no mounted UI callers
(rg macos); only regression-harness callers remain. Neither page retrieval nor
copy authorization uses it. Actual methods own state on MainActor and contain no
await in the check-to-copy path. System clipboard acceptance remains unexecuted.

Final duplicate-receipt hardening: osstack task_9c867fba /
run_e0fc1a5d-ea08-4b0f-8dbd-f7cc4019c10e passed actual production client
regressions, complete macOS build, Ruff/diff. Duplicate receipt fixture fails
closed and retains exact original bytes; no records were cleaned or discarded.
