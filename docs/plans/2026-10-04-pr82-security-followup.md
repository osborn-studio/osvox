# PR #82 JavaScript security follow-up

Date: 2026-10-04 (Asia/Shanghai).

## TypeScript: fixed

The failing job 111358874180 stopped at npm audit before tests. The root lockfile selected @fastify/busboy 3.2.0; the compatible patch 3.2.2 clears the two multipart denial-of-service advisories. No direct dependency, major version, or CI gate changed.

A clean root npm install and audit report zero vulnerabilities. Osstack finite loop run_ab1dde1b-0c57-4c96-a63a-031e668e1618 passed contracts build, API typecheck/tests, desktop contract tests, web typecheck/tests/build, and the unchanged high-severity audit gate. These are local results, not a claim of GitHub CI completion.

## Mobile: blocked by unpublished upstream fixes

Job 111358874282 also stopped at audit. Registry/advisory checks on this date confirm:

- braces latest 3.0.3; all published versions affected, no patched version: https://github.com/advisories/GHSA-vfj7-8cjw-p6xm
- node-forge latest 1.4.0; affected through 1.4.0, no patched version: https://github.com/advisories/GHSA-86w9-cpqp-85rv
- uuid is a separate moderate advisory inherited via xcode and does not alone fail the current high-severity threshold.

Expo 57 transitively requires these packages through Metro/micromatch and @expo/code-signing-certificates. npm's force suggestion is an Expo downgrade to 44.0.6, not an acceptable compatible repair. Do not turn off the audit, exclude production tooling, relabel a vulnerable dependency, or claim that app unit tests fix a cryptographic verification advisory.

S00 remains BLOCKED for mobile. Auto-fix should recheck patched package releases and Expo dependency ranges, apply compatible supported fixes when available, and rerun clean install, audit, fixtures, typecheck and tests. If no supported fix is available, replacing/forking the affected toolchain requires a separately reviewed implementation with upstream regression vectors; it must not be silently folded into this sidebar change.
