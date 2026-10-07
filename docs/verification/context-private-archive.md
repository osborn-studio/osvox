# Explicit non-destructive private request archive

## Product contract

An unresolved request is never automatically abandoned or replayed. The user may
review an explicit archive decision, with a warning that the server may already
have accepted it and recreating its text can duplicate it. Scope and request
fingerprints identify the review without displaying archived original text.
Archiving is neither failed delivery, confirmation nor server withdrawal.

The request must authenticate/decrypt with its original key and match the exact
current scope, pending request and ciphertext snapshot. Wrong/missing keys,
corrupt active records and unsafe files still fail closed; there is no key reset.
Only the matching original is released. Current live edits different from the
original, derivative/volatile recovery, in-flight operations or stale generation
prevent confirmation. A scope flip after a successful durable operation clears
old-scope UI and does not expose its undo action in the new identity.

## Local transaction and boundaries

1. Read the authenticated original under the existing private process lock.
2. Preserve its exact encrypted bytes as `Archived/<scope>.<cipher-hash>.v1.aes`.
   File flush, rename and the actual archive parent flush precede the decision.
3. Atomically install a separately authenticated, encrypted content-free decision:
   version, original opaque scope, cipher hash, event/nonce hash and
   `archived-unknown`. The active original is not deleted.
4. A different request may replace the active slot only if this exact decision
   matches its current cipher and the preserved copy is byte-identical. The root
   directory is re-flushed before release, including an interrupted marker install.

Repeating the decision is idempotent. Resaving the same unknown request does not
re-encrypt/burn the decision; it flushes and preserves its bytes. Confirming the
server receipt still writes the confirmed state. A prior decision never releases
a later unknown cipher. Archive and marker validation refuse symlinks, hard links,
wrong owner/permissions, malformed hashes or incompatible schemas.

Undo changes only the decision to `held-unknown`; original and archive files
remain. It works only while the exact original is still active and does not
restore over a newer request. Restaging the original before undo is permitted:
its immutable request remains the same; it still requires explicit fresh online
verification or original retry, never automatic sending. Undo after replacement
fails safely. Full browsing/restoring older archived generations is not implemented.

Up to 64 strict-named snapshots and 64,000,000 bytes are accepted globally (thus
also bounding each scope); at most 256 archive entries may be enumerated. Foreign
files and crash temps are preserved and excluded from normal snapshot quota.
Overflow refuses the operation; there is no automatic cleanup. A matching snapshot
with unsafe file metadata still fails closed. Retention/reclamation remains open.

Initial directories and their parent entries are flushed individually. Every
write then re-flushes the bootstrap chain to its existing owned provisioned
boundary, including retries/new store instances after interrupted creation.
Production uses the existing Library boundary. Injected roots may name an explicit
boundary; the fallback assumes two levels beneath an existing provisioned root.
An invalid/non-ancestor/missing boundary refuses writes. Unsupported flushes are
not silently downgraded. Fault injection is not a physical power-loss test.

## Typed service failures

The actual private transport now exposes HTTP status and a bounded allowlist of
business codes. Raw response/error bodies are not stored/displayed. Malformed or
unknown codes produce only status. Actor changes before response acceptance deny
these diagnostics too. 400/413/409/502/422 response paths were exercised with
injected transport, as was the real model's 413 path and unchanged empty backup
queue. Unknown original state remains retained in every case. No status/code or
`not-observed` result is automatically classified as proof of historic non-commit.
An explicit reviewed archive is the escape path for an authenticated blocked
original; durable rejection classification is deliberately not claimed.

## Verification and audit

osstack task_8f79025c/run_96b9cf01-22c7-4e55-91d9-a0c6c61e0991 passed
both production Swift synthetic harnesses, complete SDK26.5 macOS build and
Ruff/diff. Last checksum/byte-quota checks: task_645bf6f6/run_62a22348-454d-4ede-a2ee-5aedfa02ae56 passed
those same affected checks; STATE and actual logs independently read. Unchanged
Python API tests were not recounted; the preceding API increment passed 53 cases.

Synthetic scenarios include copy and decision parent-flush interruptions, same
and cold-store bootstrap retry zero HTTP/key writes, exact-copy checksum failure,
idempotent archive/resave, stale marker/current cipher, malformed review, undo
and refusal over new active state, count/byte quota, wrong key, foreign/temp
preservation, actor/generation flips, actual private transport and unknown-state
preservation. All files/keys/HTTP are isolated injected test data, not real accounts.

Two actual first-party Claude Sonnet5.5 static results are retained. Initial review
found five issues; code/tests repaired scanning, review validation, same-pending
re-encryption, bootstrap durability and post-scope UI. The second limited store
review found no concrete invariant failure, with explicitly limited coverage;
end-to-end model/transport claims come from synthetic execution, not that review.
After the second review, an additional existing-owned/ancestor boundary guard was
implemented and independently compiled/tested. No whole-feature release pass.

No user archive decision, user file deletion, real Keychain mutation, Feishu call,
installation, backend enablement, merge or deployment occurred. GUI/VoiceOver,
real signed Keychain/ACL, storage latency, key loss/corruption operator recovery,
archive retention, unsubmitted-input persistence and full private release remain
unfinished. P01 stays IN_PROGRESS. File-based macOS Keychain assumptions from
context-private-requests.md still apply; main-actor I/O remains bounded but sync.

Preceding PR82 HEAD ae834ae CI independently read at completion: seven SUCCESS jobs, mobile-test FAILURE. This does not certify the archive increment. Remaining unpatched mobile roots still block S00; no security check was waived.
