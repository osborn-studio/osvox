# Sidebar agents and Open Context Flow

## Product contract

Open Context Flow is the default selected, primary entry. Optional Agents are collapsed by default; no discovery response may steal this selection.

Agents: osbornpa, ostag, hermes, openclaw, osbornalpha; flat, ordered, independent bot bindings through existing Settings > Agents. Preserve retained local bindings over workspace/engine metadata. Discovery cannot resurrect removed roster entries. No external OSBORN workspace files are deleted.

Groups: Open Context Flow is a distinct navigation case, backed by the existing authorized input-backup service at https://api.osbornvox.com with target oc_0c9ba5130567117bf48f995cfda00964. Keep the legacy `coding` history key; display name becomes Open Context Flow. No global execute-mode toggle can route a group submission into an Agent. Require signed-in team account and exact enabled backup destination; fail closed, preserving draft if settings differ. Do not silently change backup settings or send old history.

This release uses the working one-way delivery service. It does not enable full Feishu conversation discovery/history, imply that legacy Code Master messages were delivered to the group, or expose other members' messages. An inline label explicitly identifies local inputs/legacy history. Full Feishu conversations remain a separate gated route. No new tenant API calls are needed for this UI change.

Optional Agent inputs do not enqueue team backup. Only explicit group sends use that destination.

Both sections use the same row height, horizontal padding and selection outline. Group inspector shows destination and backup status, without task execution controls. Drafts are scoped to the selected local history key. Group navigation is not an agent ID.

## Bounded cleanup

`scripts/migrate_sidebar_roster.py` is dry-run by default. `--apply` requires Vox to be closed. Preserve five agents and `coding` history; snapshot JSON files and SQLite with private permissions before removing the other local histories/bindings/groups. Add record-ID tombstones to prevent old sync imports from restoring deleted history. Re-running is harmless to retained records. Never touch credentials, input-backup outbox, Feishu history, external `.osborn` agent definitions, Git/Notion sync repositories or engine task/approval audit data.

The host for this task is OsborNs-Mac-mini. Its local history inventory has three `coding` entries and no entries selected for deletion. The user's screenshot contains another/larger history dataset; do not claim it was deleted on an inaccessible Mac. The migration tool must be run against that device's local application data after closing Vox.

## Acceptance

- Retired engine/workspace rows cannot reappear after refresh.
- Local bindings win over engine snapshots; all five agents remain independently configurable.
- Backup-group selection has no agentID; group send requires exact destination and never executes an Agent.
- Legacy coding records remain local and cannot be automatically retransmitted.
- Different target, origin, logged-out or disabled backup blocks Send and retains draft.
- Migration dry-run has zero writes; private snapshot, tombstones, repeat execution and kept history verified with fixtures.
- Swift build and existing Feishu navigation/account harnesses; Claude CLI Opus 5.5 independent audit.

## Cleanup commands (on the target Mac)

```bash
python3 scripts/migrate_sidebar_roster.py
# Quit Vox Agent, then inspect the dry-run before the explicitly requested removal.
python3 scripts/migrate_sidebar_roster.py --apply
# Recovery, with Vox closed; replaces local changes made after the snapshot:
python3 scripts/migrate_sidebar_roster.py --restore '/absolute/path/from-the-snapshot-report'
```

[Verification and audit record](2026-10-04-sidebar-groups-verification.md).
[Remaining product and engineering program](2026-10-04-context-product-delivery-plan.md).
