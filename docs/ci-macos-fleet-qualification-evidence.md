# Mac fleet live qualification evidence

Recorded 2026-10-13 (Asia/Shanghai). This qualifies the isolated runtime and
persistent service on named physical Mac mini and M3 Ultra Mac Studio hosts;
it does not enable production routing or approve merging this PR.

All twelve runs used the same installed source manifest:
`db4679747a153367dfe22ee11110b72238abbc49eb637f450bd5ef62df928030`.
Every listed commit's fifteen runtime-source blobs were independently compared
to that manifest. The main Verify workflow is unchanged by this candidate.

| Case | Mac mini run | Mac Studio run | Expected conclusion |
| --- | --- | --- | --- |
| success | [38276506870](https://github.com/osborn-studio/osvox/actions/runs/38276506870) | [38285486837](https://github.com/osborn-studio/osvox/actions/runs/38285486837) | success |
| failure | [38278759229](https://github.com/osborn-studio/osvox/actions/runs/38278759229) | [38285843080](https://github.com/osborn-studio/osvox/actions/runs/38285843080) | failure |
| cancel | [38279248642](https://github.com/osborn-studio/osvox/actions/runs/38279248642) | [38286202518](https://github.com/osborn-studio/osvox/actions/runs/38286202518) | cancelled |
| crash | [38279772134](https://github.com/osborn-studio/osvox/actions/runs/38279772134) | [38286677780](https://github.com/osborn-studio/osvox/actions/runs/38286677780) | success |
| registration-loss | [38280819865](https://github.com/osborn-studio/osvox/actions/runs/38280819865) | [38287646866](https://github.com/osborn-studio/osvox/actions/runs/38287646866) | cancelled |
| api-outage | [38281258242](https://github.com/osborn-studio/osvox/actions/runs/38281258242) | [38287902203](https://github.com/osborn-studio/osvox/actions/runs/38287902203) | success |

Each run completed the exact lease/run/attempt/job/runner reconciliation,
independent runner direct 404 and inventory absence, durable VM absence, and
fresh host process/workspace absence. Failure means the deliberately failing
payload, rather than an unexpected infrastructure failure. Registration-loss
runs never launch; only their sole dedicated qualification run is cancelled
before the exact idle runner is removed. The production adapter cannot cancel
an entire Verify run.

For process-crash cases, SIGKILL targeted only the exact fleet PID. A new launchd
PID and the original running journal-bound orphan VM were independently observed;
one original lease/runner remained, and the unrelated Linux dispatcher PID was
preserved. The original Swift task succeeded before recovery cleared its lease.
API-outage cases inject an OSError after launch; quarantine was observed before
the next fresh-API turn resolved the original lease. These are injected API
failures, not claims of an actual GitHub outage.

On both hosts, privileged-guest local probes verified all 261 disk layers
(140,000,000,000 uncompressed bytes) and NVRAM against the pinned manifest,
public HTTPS, absent host shares, denied host/private/Tailscale/link-local
connections, and no guest marker at controlled IPv6/multicast receivers whose
host controls succeeded. Killing the test worker left an observed running VM;
only the bound instance was recovered, with unrelated VMs preserved.
A separate live Studio guest readback confirmed 4 vCPU and 6 GiB memory.

Local validation: 220 CI unit tests, Ruff, git diff check and osstack Loop pass.
The exact installed source received a completed Claude Opus 5.5 firstParty
APPROVE for code safety only. Raw receipts, manifests and bounded audit output
are retained in the operator's private evidence workspace. [Sanitized per-run reconciliation fields](ci-macos-fleet-qualification-evidence.json)
are included alongside this report.

Operational limitation: Studio's absent login keychain was created/unlocked
interactively over SSH by its operator. No password is stored by the dispatcher.
Reboot or keychain locking may require another interactive unlock; unattended
OS-reboot recovery is not qualified by process-SIGKILL tests. The mini controller
is a user LaunchAgent and requires its user session. See
[service operations](ci-macos-fleet-service.md).

At recording, qualification admission and fault injection are disabled,
production routing is disabled, and no lease or group-3 runner remains pending.
Production activation still requires human PR approval/merge, exact main
workflow/group/flag readback and the next natural full Verify Swift run.
