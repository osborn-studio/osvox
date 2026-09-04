# Internal TestFlight Metadata Source

Status: owner-approved contact, public privacy policy, incident owner, beta
copy, App Store Connect app record, and EAS project are ready; signing,
processed-build, and device verification remain pending.

## Beta app description

Vox Agent is a private voice workspace companion for trusted internal testing.
It captures a consented note or meeting, turns it into searchable memory and
action items, supports live two-person multilingual conversation, and lets a
connected workspace member review exact Agent permission requests before
approving or denying them.

This build is not a replacement for emergency, medical, legal, or financial
advice. Do not record anyone without consent. Do not use production secrets or
regulated data during the internal pilot.

## What to test

1. Connect to the assigned private Vox Agent workspace.
2. Capture and process a short consented recording.
3. Open the resulting summary, action items, and memory.
4. Run one face-to-face and one remote QR conversation.
5. Background, reconnect, and confirm final turns return.
6. Review one Agent permission card, approve it, then review a separate request
   and deny it.
7. If anything fails, tap **Diagnostics** and follow the privacy-safe support
   procedure. Never attach audio, transcript, QR, prompt, memory, or secret
   content.

## Feedback contact

| Field | Source value | Owner | Gate |
| --- | --- | --- | --- |
| Feedback email | `gilberthello@126.com` | Apple Developer account holder / release owner | Owner-approved and monitored; confirm receipt with a test message before inviting testers |
| Marketing URL | Not used for Internal TestFlight | release owner | None |
| Privacy policy URL | [vox-agent-privacy.gilberthello.chatgpt.site](https://vox-agent-privacy.gilberthello.chatgpt.site) | privacy/release owner | Publicly reachable; copy exactly into App Store Connect |
| Incident owner | Apple Developer account holder / Vox Agent release owner (`gilberthello@126.com`) | release owner | Primary privacy, security-incident, and release contact for this beta |

These values were explicitly approved by the owner on 2026-07-26. They are not
embedded in diagnostic payloads.

## Apple release identity

| Field | Recorded value | Verification state |
| --- | --- | --- |
| Apple Developer Program | Active individual membership | Verified in Apple Developer Account on 2026-09-04 |
| Apple Account | `gilberthello@126.com` | Owner-provided |
| Account region | Mainland China | Owner-provided |
| iOS bundle identifier | `com.voxagent.companion` | Declared in `mobile/voxagent-companion/app.json` |
| Apple Developer Team ID | `649N58ZGKX` | Verified in Apple Developer Account on 2026-09-04 |
| App Store Connect app record | `6808531206` (`Vox Agent`, iOS, SKU `voxagent-companion-ios`) | Created and verified on 2026-09-04 |
| EAS project | `@osbornhello/voxagent-companion` (`fc02b99c-538c-42b6-862b-cf0b4c4b8a4a`) | Created and linked on 2026-09-04 |
| App Store signing | EAS-managed remote credentials configured for store distribution | Exact certificate and provisioning-profile record remain pending first-build approval |
| Local signing identity | Apple Development identity available; not used for App Store distribution | Verified locally on 2026-09-04 |
| Processed TestFlight build | `PENDING_TFI_15` | Must be linked after App Store Connect finishes processing the uploaded build |

Program membership and an app record do not prove that EAS has created the
App Store certificate and provisioning profile or that Apple has processed a
build. Do not replace the remaining pending values with assumptions.

## Feedback instructions

Report the control used, expected state, observed state, approximate time, and
network class. Attach only the JSON produced by the in-app **Diagnostics**
action. Do not attach a recording, transcript, translation, memory body,
prompt, QR code, credential, token, contact list, or screenshot containing
private content.

## Release-owner checklist

- [x] Record the approved monitored feedback email.
- [x] Record the public privacy-policy URL and incident owner.
- [ ] Copy the beta description and test instructions into App Store Connect.
- [ ] Verify the values against the processed build, not a local development
      bundle.
- [ ] Send a test feedback message and confirm the owner can respond.
- [ ] Link the App Store Connect metadata evidence without copying private
      tester content into the repository.
