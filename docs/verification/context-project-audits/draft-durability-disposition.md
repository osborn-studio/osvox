# Draft durability and streamed capacity review

Requested general static review `--model claude-sonnet-5-5` timed out at90s; its owned process group was terminated. No valid actual-model result or pass exists for that attempt.

Focused read/crypto-key/save review completed: `draft-stream-sonnet.json` preserves `is_error:false`, modelUsage and canonicalModel `claude-sonnet-5-5`, provider `firstParty`. This is code review only, not executed tests or full storage/UI/Keychain certification.

1. Orphan `.draft-*` files count toward the bounded directory-entry cap and block generating a replacement key. Intentional conservative policy: they can contain ciphertext under the missing original key. Automatically deleting or ignoring them for key regeneration would discard recoverable material; no user-data deletion or key-reset authorization exists. Explicit safe operator inventory/recovery/retention remains outstanding.
2. Foreign/hidden directory entries also count toward the256-entry scan bound. Intentional resource limit to stop enumeration early instead of allocating an unbounded listing; no automatic deletion. Capacity text reports a local limit rather than falsely reporting Feishu authentication. Foreign names do not count toward the64 recognized-snapshot or64MB snapshot cap. Preexisting above-cap material remains readable if individually safe; new allocation is refused, no migration/cleanup.
3. A hardlinked/nonregular/oversized recognized sibling snapshot blocks mutation globally. Intentional failclosed quota/safety policy; no automatic unlink or change to another scope. Generic storage-failure diagnostics and safe operator recovery remain debt.
4. Accepted minor cleanup: temporary source pathname is unlinked only before successful rename. After installation it is not touched again, including a failed parent flush. Regression still verifies failed replace cleans this operation's staging.
5. Failed F_FULLFSYNC remains fatal: silently falling back would contradict the requested durability guarantee. Unsupported external filesystems pause saving and require operator handling; no universal-filesystem support claim.

The review found no bug in immediate readdir-name copy, errno/end distinction,257th-entry rejection, fdopendir ownership/closedir, strict ASCII snapshot name matching or identical-snapshot parent reflush. Static ancestor/bootstrap logic was outside this focused excerpt; it is independently exercised in production Swift fault fixtures. No hostile same-user dynamic ancestor substitution defense, antirollback or memory zeroization claim.
