# Internal TestFlight Metadata Source

Status: beta copy ready; owner-controlled contact and App Store Connect entry
pending.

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
| Feedback email | `PENDING_OWNER_INPUT` | repository/App Store Connect owner | Must be a monitored address approved for tester contact before TFI-15 upload |
| Marketing URL | Not used for Internal TestFlight | release owner | None |
| Privacy policy URL | `PENDING_OWNER_INPUT` | privacy/release owner | Required before External TestFlight |
| Incident owner | `PENDING_OWNER_INPUT` | release owner | Required before inviting any tester |

Contact values are deliberately not inferred from local Git configuration or
embedded in diagnostic payloads. The owner must provide and approve them.

## Feedback instructions

Report the control used, expected state, observed state, approximate time, and
network class. Attach only the JSON produced by the in-app **Diagnostics**
action. Do not attach a recording, transcript, translation, memory body,
prompt, QR code, credential, token, contact list, or screenshot containing
private content.

## Release-owner checklist

- [ ] Replace `PENDING_OWNER_INPUT` with the approved monitored feedback email.
- [ ] Record the privacy-policy URL and incident owner.
- [ ] Copy the beta description and test instructions into App Store Connect.
- [ ] Verify the values against the processed build, not a local development
      bundle.
- [ ] Send a test feedback message and confirm the owner can respond.
- [ ] Link the App Store Connect metadata evidence without copying private
      tester content into the repository.
