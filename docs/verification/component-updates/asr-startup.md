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

## Raw helper stderr policy

Helper stderr now goes directly to the null device instead of an unbounded
line-by-line debug log. Third-party exceptions can contain input-derived text
or local paths; the native client no longer persists this raw stream. Existing
launch/health failures remain, but Python tracebacks are deliberately unavailable
in normal App diagnostics. Future troubleshooting should use explicit, redacted
structured error categories; do not restore raw stderr capture by default.

The harness adds a 2 MiB synthetic stderr flood before a valid port announcement,
verifying helper output cannot block startup on a full unread pipe. All 12
subprocess checks and the macOS 26.5 build passed via osstack `task_6b50eb18`,
run `run_71b426a5-d7b3-4cb0-b7a4-1269eef00933`. No user transcript or real model
was loaded, and no installed App or production service was changed.

Actual Claude CLI model `claude-opus-5-5` completed a focused review. Its valid
findings were addressed by sharing `ASRProcessOutputPolicy` between the manager
and the subprocess harness, and reporting only numeric exit status/reason if
the child exits before announcing its port. Raw stdout is already discarded
by ASRPortReader after port parsing. The prior stderr handler drained data;
this change prevents raw persistence and avoids its unmanaged EOF handler,
not a claim that the prior pipe always deadlocked. Existing logs are untouched.
Structured, safe error categories remain follow-up work; discarded tracebacks
are an explicit diagnosability tradeoff. Final osstack task: `task_37d4d84c`.

## Unexpected child exit and retry

The manager installs a termination handler before running its child. An actor
callback removes that exact child from the registry, then clears the active
process, port and output reader only when both generation and Process identity
match. It advances the generation so pending startup work cannot publish a port
after exit. Stop/restart callbacks from an old child cannot clear a newer child.
This enables an explicit subsequent Start; it does not automatically restart or
replay work after a crash. Numeric exit diagnostics remain free of raw stderr.

`scripts/verify_asr_exit.py` compiles an unchanged production manager source plus
a same-file test extension, permitting private-state setup without shipping test
APIs. Non-target dependencies are stubs that trap if called. Two real `/usr/bin/true`
child objects supply exited process identities. 1,000 deterministic sequences /
5,000 assertions cover wrong-child, stale-generation, current-exit cleanup and
duplicate callback behavior. These are direct actor-handler tests, not 1,000
real subprocess crashes or full start/stop scheduler interleavings. The harness
is added to macOS CI. Full model loading, leases and system termination callback
timing remain separately unverified.

Loop tasks: `task_13df1f12` (12 subprocess checks and full build) and
`task_e4e33698` (actor harness, full build, Ruff, diff check).

Focused Claude Opus 5.5 audit was requested but exceeded the 45-second bound;
no reviewer pass is claimed. Local actor-harness verification is independent.

## Health checks track the current child

`isHealthy` now probes from actor-owned state and sets a two-second URLRequest
timeout. After awaiting the response, it verifies generation, Process identity,
liveness, port and cancellation before accepting HTTP 200. A stopped/replaced
child cannot become healthy due to an older in-flight response. This is the
URLSession request timeout, not a proven two-second wall-clock deadline against
a trickling peer. The production-handler harness verifies the URL/timeout,
missing service without probing, 200, 503, thrown timeout and stop-during-probe
(7 assertions). It uses injected status responses and an owned synthetic sleep
child, not a real network timeout or ASR model. Existing 1,000 exit sequences
also pass. Loop tasks `task_62c525ee` and `task_4928fcae` record verification.

Actual Claude CLI model `claude-opus-5-5` reviewed this change. Its fixture-gap
finding was addressed: final coverage is 12 health assertions, independently
changing generation, process identity, port, liveness and cancellation in addition
to the prior cases. The fixture resets its generation explicitly; production
stop only terminates the owned synthetic child and clears in-memory state.
Callsite review found settings reports failure without restart, and the WS client
retries health before failing locally; neither changes the provider. Startup has
its own health loop after assigning the process. A force-unwrapped shared port in
the client's success log was also replaced with a captured optional guard, since
the child can exit after a successful health response.
Final verification: osstack `task_f0bc9b34`; no real network latency or model-load
acceptance is claimed. Requests may still overlap, and URLSession's timeout
semantics are not an absolute deadline.
