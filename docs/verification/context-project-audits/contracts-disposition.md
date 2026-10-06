# Shared source protocol static audit disposition

Baseline5700b2e. This increment is schema preparation, not a mounted consumer.

Completed initial Sonnet static review found no blocker but identified query
sub-millisecond precision mismatch and incomplete golden coverage. Fixed with
exact BigInt microseconds preserving Python six-digit truncation, negative epochs,
UTC/year overflow checks and expanded synthetic actual API fixture for manual
attribution/fractional timestamp/encoded cursor. Subsequent completed Sonnet
confirmed these repairs. Its short-offset residual is fail-closed: local Node
Date.parse rejects `2026-10-05T00:00:00.000001+08` (NaN), so the query refinement
also rejects it. SDK queries intentionally use canonical ISO parseable formats.

Final local defense-in-depth check rejects trailing LF/CRLF on event,
project, repository, cursor and canonical timestamps; explicit regressions added.
No trimming or text normalization occurs. Raw original statement remains data.

Golden fixture is actual synthetic Python TestClient output. Both languages
verify it; Python cursor timestamp checked while the random owner-scoped UUID
is not asserted as stable fixture identity. Authoritative BackupInput bounds
text8192/target80 match schemas. Middleware supplies nosniff/no-store/no-referrer.

Final osstack task_11ad4d4b / run_173110cf-68a2-4de6-b460-b564e66238b1 passed
contracts build, gateway check/full tests, web check/full tests, own-source Python
suite, touched Ruff and diff check. Actual state files were read, not inferred.
No dynamic test was executed by Claude. Source schema cannot authenticate owner,
replace project policy, prove actual code evidence or establish full history.

Remaining: native/gateway account-scoped consumer; cursor/query pinning, source
renderer, editable/report aggregation and freshness/withdrawal; no live rollout
or GUI/VoiceOver pass. P01/P02 remain IN_PROGRESS.

Effective final result in contracts-sonnet-verdict.json has a substantive no-confirmed-blockers verdict, actual firstParty claude-sonnet-5-5 canonicalModel/modelUsage; no model tools/tests were run. It corrected the host premise about JS `$`: local Node confirmed `/...$/` rejects final LF without `m`, while `/...$/m` accepts it. Thus whitespace guards are defense in depth, not a newly discovered vulnerability fix. Source comment and docs corrected; audit result preserved verbatim. The UTF-16 concern does not reject legitimate accepted inputs here: rendered backup UTF-8 bytes are capped8192, and UTF-16 units cannot exceed that byte count. Base64url is explicitly unpadded by the producer and the non-null actual cursor golden parses.
