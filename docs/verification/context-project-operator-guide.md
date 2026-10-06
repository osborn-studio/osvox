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
