# Wiki real Actions qualification — 2026-10-11

## Verified scope

- Dedicated `wikici` runtime installed under `/var/lib/osborn-wiki-ci`, separate from osvox. Group 5 `wiki-linux-isolated` restricted to osborn-studio/osborn-wiki.
- Two fresh KVM guests passed private-network denial, public HTTPS, no host shares, synthetic failure/cancellation, and destruction.
- Real backend-suite run https://github.com/osborn-studio/osborn-wiki/actions/runs/38148543726 used runner 69. Source main `01dfd8388f84597c73607400b0022ada5af0ce0c`; qualification commit `937c827d896e698291ded4397137d2016be9bf61`. All backend steps retained unchanged.
- While that real job occupied the shared slot, osvox VM admission exited with BlockingIOError before creating another VM. This is one real Actions job plus a competing VM request, not two complete repository workflows.
- Real job failed in `test:intake:formal` with JOURNAL_FILESYSTEM_UNVERIFIED. VM destruction and runner deregistration verified. No production routing enabled.
- Diagnostic-only followup run https://github.com/osborn-studio/osborn-wiki/actions/runs/38148867085 adds actual guest mount metadata inspection ahead of unchanged tests. Pending at this checkpoint.

## Remaining gates

Resolve actual guest filesystem rejection without weakening safety checks, pass full wiki backend suite, qualify persistent dispatch/restart/reconciliation against real jobs, then propose routing through normal approval. osvox Python 3.11/3.12 prior real isolated qualification remains valid; production currently uses hosted Ubuntu. Windows/release/approval/budget settings unchanged.

Evidence root: `/Volumes/AIMATE_WORK/CI/osvox-dmserver/evidence/` (wiki-isolation-qualification.json, wiki-real-qualification-state.json, cross-repo-live-slot-refusal.json). Local cross-repository journal test is not production recovery acceptance.
