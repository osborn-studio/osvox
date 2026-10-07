# Corrupt checkpoint retry

Base main: 195c35cc6e8179bb84be05d42cc09309ab3d3c9c.

A hash/size-invalid checkpoint formerly blocked every retry. The download path now preserves the private ordinary single-link file using exclusive rename into a container quarantine, then downloads fresh catalog bytes. Admission and per-job leases protect cooperative writers. Unsafe metadata, read errors and cancellation refuse rather than enter quarantine. Repeated directory scans use new descriptions so capacity cannot be bypassed by a consumed readdir offset.

Synthetic tests cover hash and size recovery, preservation of quarantined bytes, skipping valid files, unsafe permission refusal, quarantine capacity refusal, interruption, independent-process exclusion and SIGKILL lease release. osstack validation, Ruff and native build pass. The initial capacity regression failure and wrong default SDK build failure are retained; corrected SDK build passes. The final added size regression is independently tested after final audit, with no production change. No runtime EIO injection was performed: read-error refusal was inspected in actual verifier source.

Actual final Claude Sonnet 5.5 firstParty review has no concrete blocker in this narrow cooperative-writer scope. All prior verdicts and initial design timeout remain visible. This is not whole-lifecycle acceptance. Four quarantines are retained without deletion; capacity exhaustion and unswept crash jobs still require operator recovery. No real model download, installed GUI, employee data mutation or production deployment occurred.

## Accepted-install crash leftovers

After successful installed-model verification, cleanup retries busy leases at most 20 times with 25ms cancellable sleeps. No lock is held while sleeping. Hash/size-invalid known files are retained, and an otherwise nonempty checkpoint job is renamed exclusively into a retained-job directory, with a separate four-archive cap. The old instance refuses further reuse. Installed-model retries can revisit unfinished cleanup without network download.

Synthetic tests preserve corrupt known and unknown partial bytes, verify retained capacity refusal, release/reopen ordering, bounded busy failure and retry after release. osstack/Ruff and corrected SDK native build pass. The final retained audit binds current production sources; earlier blockers and the initial lease-fixture failure are retained.

Remaining: other-mirror crash jobs, capacity exhaustion and physical disk reclamation require operator recovery; no archive is deleted. The installed-model cleanup may still report capacity if four foreign jobs fill the container, including a previously unused mirror. This operator dependency is explicit, not whole-lifecycle acceptance. No installed App or cloud switching occurred.

## Existing-only cleanup follow-up

The previously documented unused-mirror capacity failure is superseded by existing-only-cleanup: absent targets do not enter admission or create locks/directories, including full foreign-job and overflowing-container cases. Actual remaining checkpoint/archive capacity and old-lock reclamation are still operator dependencies. See the complete final2 audit and synthetic regression evidence in that subdirectory.
