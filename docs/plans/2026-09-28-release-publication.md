# v4.2.2 prerelease publication and workflow repair

## Published evidence

- PR #75 merged as `0fc1ea04ca54c49c54dc434925f35ff5d6504ecd`; all eight CI checks passed.
- v4.2.2 is a public prerelease, not the latest stable release. Stable remains v4.0.0.
- Verified cloud DMG SHA256: `3bf9a19524f69edb6756a5a812126e408595766d4d2a42d35817445be709fa42`.
- Verified offline Qwen DMG SHA256: `9b3aa05bf4310351d09ceb6761b1ebfd3f4b51605371e32da7b34f36a79fe6bc`.
- Final release has these two DMGs and `QWEN-SHA256SUMS.txt`; no updater manifest.
- Cloud `/healthz` returns `status=ok, enabled=false`; team service, local encrypted backup timer and health timer are active. Feishu delivery remains disabled pending acceptance.

## Incident and repair

Publishing the draft created the tag and triggered Release DMG run 36519024357.
The old workflow read version 4.1.0 from the source plist and omitted the team
login URL. It completed before cancellation and added a 4.1.0 DMG and updater
manifest. Both incorrect attachments were removed; the two verified 4.2.2 asset
digests remained unchanged.

The repaired workflow derives the app version from a validated tag (or explicit
manual input), embeds the team HTTPS origin, checks the finished app plist, and
skips any existing release, including drafts. GitHub lookup failures fail closed.
New tag builds create draft prereleases only; manual dispatch uploads workflow
artifacts only. It never updates existing release assets or promotes the updater.

Validation: 11 regression cases and Ruff passed through osstack Loop Engineering;
workflow YAML parsed; actual candidate app passed the embedded plist check;
wrong version and wrong origin were rejected; a read-only GitHub lookup of the
published v4.2.2 correctly returned `skip=true`. Claude Opus 5.5 final review
returned PASS with no concrete blockers. A subsequent hosted build, run `36528080700`, passed DMG creation, packaged
version/origin checks and artifact upload. Manual release creation was correctly
skipped. PR #77 is merged; its final eight CI checks and Sonnet 5.5 audit passed.

## Remaining rollout gates

- User-assisted cloud Feishu login, renewal, logout/revocation and second-Mac acceptance.
- COS remote retention and full restore rehearsal remain open. Dedicated credentials, first live upload/full read-back verification and daily timer activation passed on 2026-09-29; see the COS acceptance record.
- External alert recipient is still unspecified.
- Developer ID signing/notarization unavailable; candidates remain ad-hoc signed.
- Preserve and separately reconcile the six local queued records (two origin mismatches).
- Before stable promotion, generate and verify the updater manifest using the canonical repository URL and an appropriate build number; only then explicitly publish the stable update channel.
