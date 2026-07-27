# TFI-12 Principal-Scoped Remote Approvals

Status: TFI-12A engine/gateway and TFI-12B Mobile review surface implemented
locally; merge and physical-device evidence pending.

## Security objective

An authenticated Mobile client may reconcile and decide only a live permission
request initiated by the same verified user in the same workspace. A request
identity must not reveal whether another principal has a pending approval, and
approval payloads must not become a side channel for private voice or secret
content.

## Ownership path

For the primary `POST /v1/tasks` path, the server ignores client-supplied
identity and records the verified `Principal.user_id` and `Principal.org_id` on
the task. Schema version 4 adds `requester_user_id` and `workspace_id` with
empty defaults for legacy rows. The scheduler forwards both values to direct
Agent execution, and the permission manager retains the pair beside the live
approval future.

`GET /v1/permissions/pending` returns only requests whose retained pair exactly
matches the caller. `POST /v1/permissions/approve` checks the same pair before
resolution. Wrong-principal, unknown, duplicate, and expired decisions all
return `404 approval request not found or expired`; this prevents approval-ID
enumeration. A successful decision records the authenticated user, workspace,
auth method, decision, and remember-scope flag in the activity log. Remembered
file-scope rules are persisted with that exact user and workspace pair; they
never authorize another principal or workspace. Legacy unowned rules remain
usable only by unowned local execution paths.

The TypeScript gateway forwards the incoming `Authorization` header explicitly.
An absent header is forwarded as an explicit empty value so the engine client
cannot substitute its configured service credential.

## Personal and Enterprise behavior

| Edition | Owned request | Legacy/system request without owner | Other principal |
| --- | --- | --- | --- |
| Personal | visible and decidable by the local principal | visible and decidable through the explicit local compatibility path | not applicable; Personal has one local principal |
| Enterprise | visible and decidable by the exact requester/workspace | hidden and not remotely decidable | hidden and not decidable |

Enterprise system and integration tasks that do not yet carry a requester fail
closed. They require a local control-plane decision until their creation path
is explicitly principal-bound.

## Display-data boundary

Permission transport keeps the exact request ID, task ID, agent ID, tool,
timestamps, and a bounded display scope. Only these scope keys may cross the
remote boundary:

- `action`
- `command`
- `file_path`
- `path`
- `resource`
- `target`
- `url`
- `working_directory`

Every value is capped at 512 characters. Keys containing content, prompt,
credential, authorization, password, token, secret, text, or API-key markers
are omitted. Sensitive assignment, bearer, authorization, command, and URL
values are replaced with `[redacted: sensitive value]`.

The Mobile client must never offer approval when the displayed scope is empty
or redacted. Denial remains available so a tester can safely stop an opaque
request. Notifications may announce only that an approval exists; tool scope
is reviewed inside the approval card.

The Mobile review surface applies the same scope-key allowlist and an
independent sensitive-value guard before rendering. Unexpected keys are not
rendered and disable approval. Empty, overlong, truncated, redacted,
authorization-bearing, credential-bearing, and token-bearing values render
only a protected-value placeholder and disable approval. The app keeps request
state in memory only; it does not write permission payloads or participant
credentials to storage. The tab bar navigates to the review screen and has no
approve or deny action.

## Verified cases

Automated tests cover:

- same-user/same-workspace reconciliation;
- wrong-user and wrong-workspace isolation;
- duplicate and expired resolution;
- principal and workspace isolation for persisted remembered file scopes;
- explicit Personal compatibility for unowned requests;
- task database migration without row loss;
- task → scheduler → engine → permission ownership propagation;
- authenticated, actor-bearing REST decisions;
- sensitive display-scope omission/redaction;
- gateway credential forwarding, strict input validation, shared response
  validation, and upstream `404` preservation.
- Mobile authenticated reads/decisions with non-persistent scope;
- offline/reconnect reconciliation and duplicate-tap collapse;
- pending, resolving, approved, denied, expired, and resolved-elsewhere
  presentation;
- fail-closed approval with a still-available denial for opaque scope;
- Mobile suppression of unexpected and sensitive response fields.

Physical-device approval and denial evidence belongs in the Internal
TestFlight evidence pack and does not become complete from simulator or unit
tests.
