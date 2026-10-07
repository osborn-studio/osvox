# Context project operator preflight and client repository hints

## Scope

This increment does not grant permissions, rewrite runtime configuration, restart
production or contact Feishu. Project attribution is independent of execution
permissions and destination authorization. A valid project does not grant access
to the team chat. Production activation and installed multi-user acceptance stay
separate release gates.

## Declare projects

Prepare a private JSON list with only explicitly authorized existing internal
user IDs (not Feishu chat IDs, names or email guesses):

```json
[
  {
    "id": "vox",
    "org_id": "REPLACE_EXISTING_ORG_ID",
    "name": "Vox Agent",
    "repository_id": "osborn-studio/osvox",
    "allowed_users": ["REPLACE_EXISTING_INTERNAL_USER_ID"]
  }
]
```

Do not commit real membership lists or credential-bearing remote URLs. The
repository field is an owner/repository slug. Multiple projects may map to a
monorepo, but each project ID is unique within its organization. Membership is
explicit, never inferred from employee duties. Renaming a repository or revoking
membership blocks queued old attributed records; saved attribution is not rewritten.

From the repository checkout using its Python environment:

```bash
python -m engine.context_project_admin \
  --catalog /private/operator/projects.json \
  --members-database /var/lib/vox-team/org.db
```

Paths above are operator-selected placeholders. The tool opens the database with
mode=ro and query_only, does not create/migrate a missing database, does not read
credentials, and prints only counts, project IDs and safe error codes. Exit0
means preflight passed;1 means membership validation failed;2 means catalog or
database unavailable/invalid. Members must be active in the exact project org.
Database locks/schema errors are failures, not permission to bypass validation.
Preflight is a point-in-time check; the server still authorizes every request
and queued delivery. The database may use SQLite's normal read-side WAL handling;
no application row or schema is mutated.

After a separate authorized deployment, the reviewed list belongs in the runtime
`projects` field. Preserve targets, conversation policy and secret references.
Validate the complete RuntimeSettings before replacing any live file, take a
private rollback snapshot, and verify authenticated catalog visibility on two
members. This preflight command deliberately has no automatic apply option.

## Client flow

Choose an authorized catalog project before typing or starting recording.
Recent choices are account/service scoped. The first input freezes attribution,
including the unknown choice. Clearing the draft permits another selection.
Changing catalog, account, destination or selected conversation cannot silently
rewrite that frozen snapshot. Unsupported/denied projects preserve the original
local text; a later operator reconciliation/resend workflow remains pending.

“Inspect local repository” opens the macOS directory chooser. Read-only Git
config/symbolic-ref inspection supports nested directories, linked/detached
worktrees and submodules; multiple remotes remain suggestions. It strips URL
credentials, rejects local/file/ext paths, disables config includes/global/system
settings and does not invoke hooks, checkout, fetch, repository scripts or IDE
plugins. Nothing is uploaded. Only matching authorized projects appear as hints;
the user still explicitly chooses from the project picker. Branch hints stay
local and are not submission fields. Remote IDE automatic discovery and multiple
IDE-root integration remain pending; manually inspect one intended root instead.

The Git runner caps output64KiB and applies a2second process timeout per command;
errors show a generic inline message without raw command output or local paths.
No assertion is made that inaccessible directories were tested with a real
non-admin account or that audible VoiceOver/microphone/two-Mac acceptance passed.

## Consolidated final human acceptance batch (pending, not PASS)

Run this batch only after dependency safety gates, signed packaging and operator prerequisites are satisfied. Reuse synthetic text; never infer that historical cloud deployment verifies a newer client.

| Gate | Required operator evidence |
|---|---|
| PR landing | Independent reviewer approval and protected-branch checks; no admin bypass. Current mobile security audit remains blocking. |
| Signed client / Keychain | Named installed build and device; real credential access/renewal/revocation, app identity continuity; retain encrypted originals on key failure. |
| GUI | Chinese and English installed view; assigned and unassigned first-input freeze/reset, tag-only freeze, account switch clears catalog/text, inline remap/revocation errors. Existing isolated English fixture is separate evidence. |
| Second member/device | Explicitly authorized member and target; login once/renew/logout/admin revoke across two named Macs. No unattended real tenant calls. |
| Real speech / translation | Synthetic authorized speech and configured Polish samples; microphone cancel/switch/logout and model cache offline. No employee speech corpus uploads. |
| Storage recovery | Operator safe directory/key setup, capacity/corrupt/key-loss handling, archive release/undo with originals preserved, encrypted restore isolation; no production replay/deletion. |
| Cloud operations | Independently authorized alert receiver/COS retention, fresh complete encrypted backup and isolated restore, external failure notification; observe deployed exact revision. |
| Release / update | Apple signing/notarization and update trust/rollback evidence before enabling auto-install or formal publication. |

VoiceOver specialist batch remains DEFERRED, not passed. Do not ask the user to repeat Go between assistant-completable development steps; request only exact missing operator prerequisites at this final batch boundary.


## Weekly review acceptance additions (pending installed GUI)

Use synthetic accepted inputs with one unknown attribution and two explicit repositories. Verify loaded-input counts remain separate from selected draft counts. Exclude a row, create draft, check selected/loaded disclaimer and quoted source ids, and verify excluded originals remain visible. Generated text is literal user-statement evidence, not proven outcomes. Clear only temporary draft, reselect, regenerate; this must neither reload nor post.

Exercise over-limit draft rejection and explicit smaller selection; original sources remain. Verify no draft with zero selected sources. Query exhaustion must not say complete work week; omitted records/page cap stay partial. Collapse, deactivate and minimize should clear temporary state and require explicit reload; unrelated app-window close may also clear it conservatively. Confirm late read/editor callbacks do not restore text. Record exact installed build; source tests or compilation do not pass this batch. VoiceOver DEFERRED remains.


Installed weekly output/cancellation acceptance additions: start read then immediately cancel, and cancel a slow read before restart; no late sources/error should appear from old requests. Verify explicit copy preserves the exact edited draft, displays success and does not add a chat record or trigger backup. Clipboard writer failure should retain the editor; actor/service switch must deny old-draft copy. Test Chinese/English labels and the separate checkbox accessibility control. Clipboard may outlive app/model state and be read by system/user apps; no secure clearing or live server-permission revalidation is promised. These actions are not executed by synthetic writer fixtures.
