# ASR stdout and startup guards — 2026-10-04

`ASRPortReader` now continuously drains helper stdout after discovering its port.
It assembles fragmented lines, bounds pending line memory to 4096 bytes, rejects
invalid ports and discards oversized lines through the next newline. No server
text is logged by this reader. EOF, cancellation and a timeout resolve a pending
waiter once; a discovery timeout cannot stop draining an already announced port.
Explicit cancellation removes the readability handler even after discovery.

The manager keeps the reader for the process lifetime, cancels it on stop, and
checks launch generation, process identity/liveness and task cancellation after
suspension. A failed older launch cannot clear a newer process. The port becomes
visible only after health succeeds. Health retries use two-second requests and a
30-second monotonic loop deadline (an in-flight request may finish up to its
request timeout beyond the loop deadline). Repeated start leaves the currently tracked process alone.

osstack `task_9a0b21d6`, run `run_f0b1134f-1109-490a-9a52-cfcc5d205bb3`, passed
subprocess checks, full macOS 26.5 compilation, Ruff and diff verification.
The stdout harness covers eight checks: fragmented announcement,
invalid ports/CRLF, no announcement, oversized line recovery, stdout exceeding
pipe capacity after discovery and after the discovery timer deadline, partial
EOF, task cancellation and a pending timeout. It runs synthetic shell processes,
not ASR or employee audio. CI now invokes it and the offline importer smoke test.

The ownership follow-up (`task_6ab6b8e7`, successful run
`run_c4084eb9-bbc0-4dfe-b5e8-e4541bcedfb5`) passed the expanded 11-check harness,
full compilation and diff verification after correcting a trailing blank line
caught by its first loop. `ASRProcessRegistry` holds actual Process objects;
shutdown only terminates those children, rejects late registration, and preserves
unregistered processes. Tests launch both managed and unrelated synthetic children.
The manager no longer reads, writes, deletes or kills from legacy PID files.
This deliberately leaves crash-orphan reclamation pending rather than trusting a
reusable numeric PID. No old PID file was modified on the user's machine.

Hotword settings now save without restarting Qwen: the local server's vocabulary
argument is explicitly ignored by its audio-only implementation, so restart had
no benefit and could interrupt a recording. Other providers' hotword paths are
unchanged.

Limitations: this is not the complete U05 state machine/lease implementation.
Actor-level start/stop schedule permutations, runtime process-death recovery,
verified crash-orphan identification and independent ASR session/read leases
remain pending. The installed App is unchanged; no real microphone or model
inference acceptance, new Claude audit, or production deployment is claimed.
