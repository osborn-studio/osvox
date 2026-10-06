# Explicit encrypted unsubmitted-input recovery

Status: implementation mounted in the native private inbox, default-off private backend unchanged. Synthetic verification only; no installation, production activation, tenant calls or real user archive/delete.

## Behavior and boundaries

- Explicit offline save replaces this identity's previous **input snapshot**, not its submitted-request record. Dedicated `Inputs` directory, AES-GCM key and `vox-private-input/v1|scope` AAD. New input has an opaque local editor lineage ID, **no assigned server event**. Text/tag and frozen optional original source revision/project/repository are encrypted.
- Explicit offline staging keeps body out of the UI. Only actual `ENOENT` under checked ancestors is absence. Existing safe directory reads can create the private `.vault.lock`; they do not create an input/key or send HTTP. Busy locks, unsafe ancestors/files, malformed schema, wrong/missing keys and corruption are errors, never empty-state success.
- Explicit online restore uses **GET only**: metadata-only current-authorization for a new input, or exact original private source ID for an edit. Same actor/service scope, generation, input-value epoch, empty editor, no draft/recovery/pending and unchanged on-disk snapshot must still hold after awaiting. Original revision, event, timestamps and project/repository must match; newer/withdrawn/revoked sources cannot replace the frozen source. No automatic submit or overwrite of newly typed text.
- Submission first persists the immutable original request, then durably binds the snapshot's editor lineage to its event/nonce fingerprint, then sends. Retry/finalization rechecks the binding. An unknown original request blocks restoration even after explicit archive; this conservative hold avoids recreating an unbound snapshot after an interrupted binding. A confirmed request does not clear the input's submitted marker. Older bound input cannot be restored as a new event.
- Snapshots are limited to 64 scope files, 4 MB total and 256 directory entries. Strict basename comparisons allow replacement at the exact scope cap. Other unsafe quota files fail closed; no automatic cleanup. Existing records decode without dependence on current wall clock; new writes reject >300s future dates. Edit snapshot time includes the original server changed timestamp, subject to that write bound.
- Files are private owned single-link regular descriptors with no-follow/nonblocking/close-on-exec flags; directories and static intermediate ancestors are checked. File and actual-parent durability are required. Identical snapshots/bindings reflush before success. An installed-but-unconfirmed rename gets a separate inline notice; it does not promise the previous ciphertext still exists.

## Evidence

First consumer loop `task_691334a3`: production Swift private harness, 54 isolated Python API tests, full macOS SDK26.5 debug build, Ruff and diff checks passed. Later assertion fixture compile failure is retained in `PRIVATE-INPUT-CONSUMER-FINAL.log`; it is not reported as passing. Final repaired evidence and review disposition are recorded alongside this document after reading actual state and logs.

Actual first-party Sonnet5.5 static model metadata/results:
- `context-project-audits/private-input-store-sonnet.json` (foundation only)
- `context-project-audits/private-input-consumer-sonnet.json` (mounted consumer)

The initial 60-second foundation audit timed out and is not a valid review/model pass. The earlier orphan process was no longer running when checked; no unrelated Claude process was terminated.

## Remaining release / technical debt

Wrong-key/corrupt snapshot recovery has no non-destructive operator escape UI; it deliberately pauses submission rather than overwriting the only ciphertext. Archive browsing, retention/reclamation, asynchronous storage, private project selection and publication remain. File-based macOS Keychain properties do not prove data-protection semantics. Real signed Keychain ACL, installation GUI/VoiceOver/microphone and second-device acceptance remain unexecuted. No complete disk rollback protection, memory zeroization, or defense against a hostile same-OS-user dynamically replacing ancestors is claimed. Authorization is point-in-time, not a lease across later writes.

PR82 remains draft/unmergeable while the unchanged mobile security gate fails; seven other checks passed at pushed head `197ebcc`. That CI is not evidence for subsequent input changes.

Final osstack `task_895e708a / run_0724c053-e8dd-43dc-8eed-630f61a823aa`: STATE and full log read, production private Swift harness, **57 Python tests**, full SDK26.5 build, Ruff/diff passed. Tests include exact-cap replacement, injected clock rollback, successful frozen edit restore, revision mismatch, scope flip, typing during await, foreground suspension, corrupt/missing snapshots, durable request-before-binding-before-HTTP, binder failure zero HTTP, confirmed submission marker blocking duplicate restoration, unpaired configuration, and intermediate symlink rejection on save and optional lookup. Separate queue/transport harness passed in repaired run `task_22d16f2c / run_986f9820-d525-4ede-a561-fad51f042728`; the failed assertion fixture was repaired, and Loop requeued that task and executed a second identical verification, recorded in state.

Second consumer audit was bounded at120seconds and terminated its owned process group; it timed out without a valid model result and **is not a pass**. First consumer result and disposition are retained. Installed GUI and actual Keychain/VoiceOver acceptance remain unexecuted.

Wire-boundary follow-up `task_a0af9992 / run_8582c143-b4c7-43e6-8119-fbcb0f70bf85`: actual production InputBackupClient sends authorization only as bodyless GET; POST/PUT/DELETE and GET with private body are rejected before transport, zero backup queue. Production consumer rejects boolean version, numeric allowed, explicit denial and unexpected text fields without revealing input. Full private native synthetic harness/Ruff/diff passed; STATE/log read. Test-only increment does not change production behavior or satisfy GUI acceptance. Native app inventory still reports Mac locked; GUI/VoiceOver remain unexecuted.
