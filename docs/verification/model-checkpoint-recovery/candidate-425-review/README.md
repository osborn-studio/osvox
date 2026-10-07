# 4.2.5 candidate review

The candidate is fixed to main 195c35c, whose complete eight-job CI passed. DMG hash/size are in provenance.json. It does not include later PR86/87 fixes and must not be published as if it did.

The App is ad-hoc signed, not notarized. Synthetic checks do not establish installed GUI, VoiceOver, real model or second-device acceptance. Model weights are absent; model import compatibility must be separately accepted. The cloud staged directory is a candidate only, current f492b2a remains active.

No install, publish, service restart, data migration or rollback was performed. Preserving the installed App/current cloud release is preparatory rollback planning, not proof of restoring user data. Build a new fixed candidate from the eventual reviewed merge, rerun asset/hash/signature/weight checks, and obtain outstanding signing/device evidence before release.
