# source-map-js compatible advisory fix — 2026-10-06

New PR82 run 37434912383, head eb412d23fca1334c2bde0e5eec92c1cf8427b3ba,
failed typescript-test at 2026-10-06T08:15:46Z on source-map-js 1.2.1,
GHSA-68fv-2mgg-jv7q (indexed source-map section offsets event-loop DoS).
This is a new actionable change from the prior zero-root-advisory baseline.

The published compatible patch 1.2.2 replaces only the root lockfile version,
resolved URL and registry integrity. No forced major upgrade, audit exception
or workflow gate removal is used. Mobile braces/node-forge remain a separate
blocking gate; fixing this root advisory does not imply all vulnerabilities gone.

osstack task_79a3af7d / run_12654c3d-82d8-4fdc-be50-c5c02d9b102b passed clean
npm ci, npm audit --audit-level=high (zero root advisories), contracts/gateway
checks, gateway tests, web typecheck/tests and diff check. Evidence is in ignored
build/input-backup-receipts/SECURITY-STATE.md. No production/client deployment.
This routine lockfile patch was verified independently; no additional Claude
content audit is claimed. Receipts were separately audited by actual Sonnet5.5.
