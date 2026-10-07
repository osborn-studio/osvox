# Private input repository snapshot protocol

The optional v1 `expectedRepositoryId` binds a newly created private input to the repository shown by the native client project picker. It is a canonical `owner/repository` slug, never a filesystem path, and requires `projectId`. Unknown fields remain rejected. Omitted/null snapshots retain the exact old idempotency fingerprint, including legacy projectId null/default fields.

For a new event, the server checks current project membership first, then rejects a different repository with HTTP409 PRIVATE_CONTEXT_PROJECT_CHANGED before budget reservation or insertion. It never auto-selects the replacement repository. A same-event retry with the same frozen payload returns the original immutable record after catalog remap, subject to current project visibility; changing the frozen payload conflicts. The snapshot is attribution only, not permission to run an Agent or publish to a team group.

Existing clients remain supported without this guard. New guarded clients must not fall back to an unguarded POST when an old server rejects the field. The client must preserve scope, project/repository, event ID and exact request bytes through offline recovery. Pending uncertain requests remain status/reconciliation-only; a catalog change cannot silently create a second event.

This increment implements the Python and shared TypeScript contract only. Native picker, catalog loading, first-input freezing, encrypted unsubmitted snapshot validation and explicit restore remain pending. No production route enablement or live tenant operation was performed.

## Verification

Osstack task_private_project_snapshot / loop_1992e139-56ac-4a57-b3ea-5025827a0e03 / run_9257bd82-9069-43c0-a67d-13d4b29ce032: execute and diff verifier exit0. 86 isolated Python tests (66 private journal plus20 inventory), Ruff, rebuilt shared contracts, gateway type check,9 private protocol tests passed. Initial TypeScript run read stale built contracts and failed; rebuilding production contracts fixed the fixture path, and the final ordered run is the evidence. Full gateway suite subsequently passed104/104; log retained locally.

Tool-less Sonnet5.5 audit explicitly requested claude-sonnet-5-5 and was bounded at90seconds, but timed out with no completed JSON/modelUsage proof. Audit NOT_PASS; no silent fallback. Independent code review verified access-before-snapshot check, mutation-before-reserve refusal, immutable idempotent replay and backward-compatible fingerprint preservation. Native picker and actual frozen repository selection remain pending, not hidden behind this protocol result.

## Native implementation and isolated GUI acceptance — 2026-10-07 (Shanghai)

The earlier backend-only increment and 90-second audit timeout above remain historical evidence. The native component now loads a scope-pinned project catalog through GET, freezes assigned **and unassigned** attribution on the first text/tag, and resets selection only for an explicit new input. Production view bindings pin account scope; existing legacy internal unscoped setter entrypoints remain and are not a universal scope-safety claim.

Encrypted offline input/request snapshots preserve the exact project/repository pair, original event/request bytes and account scope. Restore requires authenticated GET authorization and matching catalog/source revision. Scope changes clear visible text/catalog; project remap/revocation refuses restore/submission without rebinding or an unguarded fallback. Fresh assigned creates preflight current authorization/catalog and the server independently checks the frozen repository before mutation. PRIVATE_CONTEXT_PROJECT_CHANGED is now in the strict native error allowlist and renders inline.

All unknown create/edit/withdraw outcomes now use GET-only reconciliation, including unassigned creates. Missing receipts are not absence proof and never authorize POST/PUT/DELETE replay. Immutable encrypted records remain; existing explicit archive/undo is non-destructive.

An isolated AppKit fixture runs the actual SwiftUI view and production consumer with synthetic GET-only transport and memory keys. Native AX/screenshot observation verified: assigned input freezes/disables the picker, explicit new input resets it, unassigned input also freezes, and a synthetic account switch clears text and the old catalog (the menu then contains only Unassigned). Some AX click calls returned errors although subsequent snapshots proved the action occurred; observations use subsequent state, not click return success. Launcher: scripts/launch_context_private_picker_gui.py. This is English synthetic GUI acceptance, not installed/signed app, real Keychain, Chinese UI, microphone, tenant or second-device acceptance. VoiceOver specialist acceptance remains DEFERRED.

Final grouped checks before the last reconciliation simplification passed 2350 native expect assertions, full macOS build, 87 affected Python tests and 104 gateway tests. Expect assertions are not independent test cases. Subsequent GET-only regression evidence is recorded in the central task acceptance document. Earlier failed harness runs caught a missing typed error code and fixture expectations and are not counted as passes.

Follow-up scope hardening supersedes the internal compatibility exception above: scope-less frozen new text cannot dispatch or save even when unassigned; explicit new input and scoped bindings are required. Original ciphertext is retained. Installed confirmation durability is preserved separately from contradictory receipt status. These changes remain local until the next batched PR push and are not production acceptance.
