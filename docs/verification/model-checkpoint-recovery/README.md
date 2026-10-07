# Corrupt checkpoint retry

Base main: 195c35cc6e8179bb84be05d42cc09309ab3d3c9c.

A hash/size-invalid checkpoint formerly blocked every retry. The download path now preserves the private ordinary single-link file using exclusive rename into a container quarantine, then downloads fresh catalog bytes. Admission and per-job leases protect cooperative writers. Unsafe metadata, read errors and cancellation refuse rather than enter quarantine. Repeated directory scans use new descriptions so capacity cannot be bypassed by a consumed readdir offset.

Synthetic tests cover hash and size recovery, preservation of quarantined bytes, skipping valid files, unsafe permission refusal, quarantine capacity refusal, interruption, independent-process exclusion and SIGKILL lease release. osstack validation, Ruff and native build pass. The initial capacity regression failure and wrong default SDK build failure are retained; corrected SDK build passes. The final added size regression is independently tested after final audit, with no production change. No runtime EIO injection was performed: read-error refusal was inspected in actual verifier source.

Actual final Claude Sonnet 5.5 firstParty review has no concrete blocker in this narrow cooperative-writer scope. All prior verdicts and initial design timeout remain visible. This is not whole-lifecycle acceptance. Four quarantines are retained without deletion; capacity exhaustion and unswept crash jobs still require operator recovery. No real model download, installed GUI, employee data mutation or production deployment occurred.
