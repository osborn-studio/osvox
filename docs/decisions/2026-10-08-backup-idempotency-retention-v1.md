# Backup idempotency retention contract v1

Status: accepted for Windows 4.2.8 implementation under owner decision D2.
Scope: `BackupStore` local server implementation and synthetic contract tests.
This ADR does not deploy or authorize production message delivery.

The identity is (authenticated organization, authenticated actor, eventId).
The canonical payload includes destination, text and project attribution. An
identical replay returns the retained receipt; a different canonical payload
raises BackupConflict / HTTP409. Changing targets is not a new identity and
must not silently reuse an eventId. Account boundaries remain independent.

Version1 has no automatic deletion/expiration of backup_records, fingerprints,
receipts or their outbox relations. A restart or a 3000-second worker retry
window expiring does not expire this identity. Any future cleanup/retention
policy must be a versioned incompatible change with an explicit migration and
client recovery policy before enablement. A source test locks restart replay,
conflict handling and retained record/outbox row counts; it does not prove a cloud
operator has never manually deleted a database or deployed another version.

Client retry is allowed only for a locally proven pre_dispatch record with the
same eventId and exact canonical payload, after recognizing contract v1. A body
sent or unknown write progress remains post_dispatch and is GET-only. A generic
network error is insufficient evidence that no body was sent. HTTP404 alone is
not authorization to create a new eventId or repost a post_dispatch record.

Delivered means historical delivery with messageId, not current permission.
blocked does not auto-requeue. unknown past 3000 seconds no longer auto-claims,
but its receipt and idempotency identity are retained. An authenticated and
audited operator recovery path is separate T03d; no such mutation is added here.

Remote contract advertisement/deployment is not established by these tests.
Windows automatic retry must remain disabled until T03/T09 bind a supported
server contract and the exact pre_dispatch evidence; this ADR alone is not a
runtime feature flag. No server wire fields are changed in this increment.
