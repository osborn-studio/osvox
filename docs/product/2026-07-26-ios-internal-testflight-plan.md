# Implementation Plan: Vox Agent Internal iOS TestFlight

- Program ID: `TFI`
- Status: Proposed; blocked until R41 exits `GO`
- Date: 2026-07-26
- Depends on: Vox Agent 4.1 Relaunch
- Exit unlocks: External TestFlight Pilot
- Suggested effort: 14–18 focused implementation/release sessions plus
  named-device qualification

## Overview

Ship the first production-shaped Vox Agent iPhone companion to a small group of
named internal testers. The build must provide real value without pretending
that the current shell is already an end-to-end product.

The internal beta owns these workflows:

1. connect securely to a private Vox Agent engine;
2. record audio, upload it, process it, and view the resulting memory;
3. run face-to-face or private-network two-person conversation with live
   interim text and final cited translation;
4. view a concise memory result and approve or deny a scoped Agent action;
5. recover after app backgrounding and ordinary network interruption.

The Mac remains Mission Control and the authoritative local execution surface.
Internal iOS is a companion, not a complete cockpit port.

## Release audience and topology

Initial audience:

- the owner;
- up to nine named internal testers;
- only devices and Apple Accounts listed in the evidence matrix;
- no public invitation link.

Recommended topology:

```text
iPhone TestFlight build
  │
  ├── private authenticated origin
  │     capture, process, memory, host create/end, Agent approvals
  │
  └── private conversation origin for internal testing
        claim, replay, publish, P3.3E live
                    │
                    ▼
        VPN/Tailscale or trusted private network
                    │
                    ▼
       Vox Agent engine + gateway on a named Mac
```

Internal TestFlight must not expose the development engine port directly to
the public Internet. Public ingress is a TFE concern.

## Product scope

### Included

- Converse: face-to-face and remote QR over the private beta network.
- Capture: phone mic to upload, processing, summary, decisions, and action
  items.
- Memory: recent real sessions/nodes and grounded search.
- Approvals: pending exact-scope requests with approve/deny.
- Connection onboarding and explicit offline/error state.
- TestFlight feedback and privacy-safe diagnostics.

### Excluded

- public external testers;
- subscription/paywall;
- organization SSO/SCIM;
- Android release claim;
- public conversation ingress;
- hardware recorder controls;
- full Mac Agent roster/settings parity;
- background continuous recording;
- raw audio in conversation-session events;
- mock success in release builds.

## Architecture decisions

- Use Expo/EAS for iOS build and submission unless an implementation spike
  proves a blocking native requirement.
- Keep one Expo project and one stable iOS bundle identifier.
- Add explicit `development`, `internal`, and later `production` build
  profiles; endpoints are build-time origin settings, never user-supplied URLs
  in release mode.
- Store tester credentials only with `expo-secure-store`.
- Internal private origins require TLS where the network solution supports it;
  arbitrary HTTP is allowed only in a development profile.
- P3.3E is a parallel live-draft contract. It does not modify final turn v1,
  replay sequence, or raw-audio boundaries.
- Release builds fail visibly when the engine is offline. Mock/seed fallbacks
  remain available only in an explicit demo/development mode.
- Mobile mirrors shared contracts through generated or verified artifacts; the
  current hand-maintained duplicate types receive a drift gate before beta.

## Task list

### Task TFI-01: Record the internal-beta product and network decision

**Description:** Convert the included/excluded scope and private connectivity
choice into a short decision record before adding dependencies or credentials.

**Acceptance criteria:**

- [ ] The decision names the VPN/private-network mechanism and owner.
- [ ] It identifies private engine and conversation origins.
- [ ] It states how testers receive and revoke credentials.
- [ ] It confirms no development port is public.
- [ ] It records the final bundle identifier and Apple Developer Team.

**Verification:**

- [ ] Security and release owners approve the decision.
- [ ] A DNS/TLS or private-network probe reaches `/health` only from an
      authorized device.

**Dependencies:** R41 exit.

**Files likely touched:**

- `docs/decisions/` new internal-mobile-topology ADR
- `docs/mobile/README.md`

**Estimated scope:** S.

### Task TFI-02: Create the EAS project and versioned build profiles

**Description:** Add the minimum EAS configuration required to produce
development and internal-distribution iOS builds without storing Apple or Expo
credentials in the repository.

**Acceptance criteria:**

- [ ] `eas.json` defines development and internal/production-shaped profiles.
- [ ] `app.json` or app config declares stable version, build number strategy,
      bundle identifier, icon, splash, microphone, and camera usage.
- [ ] EAS project ID is configuration, not an invented placeholder.
- [ ] Apple Team, App Store Connect key, and Expo token are stored outside Git.
- [ ] The generated iOS project contains the expected application identifier.

**Verification:**

- [ ] `npx expo config --type public`
- [ ] `npx expo-doctor`
- [ ] `eas build:configure`
- [ ] A development build installs on one named iPhone.

**Dependencies:** TFI-01.

**Files likely touched:**

- `mobile/voxagent-companion/eas.json`
- `mobile/voxagent-companion/app.json` or `app.config.ts`
- `mobile/voxagent-companion/package.json`
- mobile release documentation

**Estimated scope:** M plus account-owner operation.

### Task TFI-03: Add release-mode feature and mock boundaries

**Description:** Make it impossible for an internal TestFlight build to report
mock capture, memory, pairing, balance, or Agent results as live data.

**Acceptance criteria:**

- [ ] Build profile exposes an explicit `demoMode`/capability value.
- [ ] Internal and production profiles set demo mode off.
- [ ] Offline reads render an offline or unavailable state, not seed content.
- [ ] Writes never return a fake success.
- [ ] Every screen can indicate live, offline, reconnecting, or unavailable
      without relying on color alone.

**Verification:**

- [ ] Client tests cover demo-on and release-demo-off branches.
- [ ] With the engine stopped, an internal build shows no `mock_*` entity or
      fabricated Agent answer.
- [ ] `rg -n 'MOCK|mock_'` output is reviewed and every remaining use is gated.

**Dependencies:** TFI-02.

**Files likely touched:**

- `mobile/voxagent-companion/src/api/client.ts`
- `mobile/voxagent-companion/src/api/client.test.ts`
- `mobile/voxagent-companion/src/screens/*.tsx`
- `mobile/voxagent-companion/src/theme.ts`

**Estimated scope:** M.

### Task TFI-04: Implement secure connection onboarding

**Description:** Let an internal tester configure or receive a private engine
connection and scoped credential without putting secrets in bundle variables,
URLs, AsyncStorage, logs, screenshots, or QR payloads.

**Acceptance criteria:**

- [ ] Release origin comes from signed build configuration.
- [ ] The tester supplies or scans only a revocable scoped credential.
- [ ] The credential is stored in SecureStore and can be cleared.
- [ ] Connection test distinguishes DNS, TLS, authentication, authorization,
      and engine-health failures.
- [ ] Logout/revoke clears local capabilities and cached private state.

**Verification:**

- [ ] Unit tests verify header injection and token redaction.
- [ ] A revoked credential immediately fails protected requests.
- [ ] Device logs and crash output contain no token.
- [ ] App relaunch restores the credential only from SecureStore.

**Dependencies:** TFI-02.

**Files likely touched:**

- `mobile/voxagent-companion/package.json`
- `mobile/voxagent-companion/src/api/client.ts`
- new mobile connection/session module
- new onboarding screen
- engine/admin credential tests if a narrower credential type is added

**Estimated scope:** M.

### Checkpoint TFI-A: Installable, honest shell

- [ ] A named iPhone installs a signed development/internal build.
- [ ] Private connection and revocation work.
- [ ] Release mode contains no fake live data.
- [ ] Microphone and camera permission copy is accurate.
- [ ] No secret appears in config output, source, logs, or evidence.

### Task TFI-05: Add a shared-contract drift gate for mobile

**Description:** Prevent the self-contained mobile interfaces from silently
diverging from `packages/contracts`. Prefer generated JSON schema/fixtures or a
contract conformance test over importing the entire monorepo package into Expo.

**Acceptance criteria:**

- [ ] Capture, memory, speech, translation, conversation, token, and permission
      response fixtures are validated by both shared Zod contracts and mobile
      parsing tests.
- [ ] Unknown required fields and enum drift fail CI.
- [ ] Contract build runs before the drift test.
- [ ] Public wire changes remain additive or introduce a version.

**Verification:**

- [ ] `npm run build --workspace packages/contracts`
- [ ] Root contract-conformance test passes.
- [ ] Mobile typecheck and tests pass against the generated fixtures.

**Dependencies:** Checkpoint TFI-A.

**Files likely touched:**

- `packages/contracts/src/`
- `packages/contracts/test/` or existing contract tests
- `mobile/voxagent-companion/src/api/client.test.ts`
- a generated fixture script under `scripts/`
- `.github/workflows/test-engine.yml`

**Estimated scope:** M.

### Task TFI-06: Complete capture → process → memory

**Description:** Extend the existing real microphone upload flow so a tester
can initiate processing, observe progress, and open the resulting summary,
decisions, and action items without using the CLI.

**Acceptance criteria:**

- [ ] Upload success offers or automatically starts processing exactly once.
- [ ] Processing state survives ordinary screen navigation and retry.
- [ ] Duplicate taps do not create duplicate processing work.
- [ ] Ready state links to real memory nodes for the same capture session.
- [ ] Failed ASR/provider states preserve the uploaded recording and offer a
      bounded retry.

**Verification:**

- [ ] API/client tests cover process success, duplicate request, failure, and
      retry.
- [ ] Mobile component/state tests cover every lifecycle state.
- [ ] Named-device run records, uploads, processes, and opens memory.
- [ ] Evidence records session IDs/status only, never audio or transcript.

**Dependencies:** TFI-05.

**Files likely touched:**

- `engine/api/memory.py`
- `services/api-ts/src/routes/` relevant capture route
- `packages/contracts/src/` capture/session contracts
- `mobile/voxagent-companion/src/api/client.ts`
- `mobile/voxagent-companion/src/screens/CaptureScreen.tsx`
- `mobile/voxagent-companion/src/screens/MemoryScreen.tsx`
- focused Python, gateway, and mobile tests

**Estimated scope:** M per vertical slice; split process and result navigation
into separate PRs if more than five files change in one session.

### Task TFI-07: Provide real recent capture sessions

**Description:** Remove the current permanent mock session list from Memory by
adding or wiring a principal-scoped recent capture-session query.

**Acceptance criteria:**

- [ ] Recent sessions are scoped to the authenticated principal/workspace.
- [ ] Pagination or a hard bounded limit prevents unbounded history reads.
- [ ] Empty state is distinct from offline state.
- [ ] Selecting a session opens only its authorized memory/summary.

**Verification:**

- [ ] Cross-principal tests cannot list or open another user's session.
- [ ] Gateway response is validated by shared contracts.
- [ ] Internal release build shows newly created sessions after refresh.

**Dependencies:** TFI-05.

**Files likely touched:**

- `engine/api/memory.py`
- `engine/voice_memory.py` and/or `engine/voice_memory_sqlite.py`
- `packages/contracts/src/`
- `services/api-ts/src/routes/`
- `mobile/voxagent-companion/src/api/client.ts`
- `mobile/voxagent-companion/src/screens/MemoryScreen.tsx`

**Estimated scope:** M.

### Checkpoint TFI-B: Real capture value

- [ ] No mock session or memory appears in an internal build.
- [ ] Phone recording reaches a real engine.
- [ ] Processing produces real memory.
- [ ] The tester can find the result after app relaunch.
- [ ] Retention/delete behavior remains consistent with the engine policy.

### Task TFI-08: Implement P3.3E live-draft broker and engine routes

**Description:** Execute Tasks 1 and 2 from the existing P3.3E handoff:
in-memory live drafts, monotonic revision, one draft per role, final
convergence, and token-scoped HTTP routes.

**Acceptance criteria:**

- [ ] `transcript.partial` live drafts do not enter replay or final sequence.
- [ ] Drafts are bounded, in memory only, and cleared by matching final,
      session end, or expiry.
- [ ] Role/capability isolation prevents host/guest impersonation.
- [ ] Boolean revisions are rejected as non-integers.
- [ ] Audit contains actor/session/action metadata but no text.

**Verification:**

- [ ] `pytest tests/test_conversation_sessions.py -q`
- [ ] Route/adversarial tests cover wrong, expired, and cross-role tokens.
- [ ] Existing final-turn and QR tests remain green.

**Dependencies:** TFI-05.

**Files likely touched:**

- `engine/conversation_sessions.py`
- `engine/api/conversation_sessions.py`
- `tests/test_conversation_sessions.py`
- `tests/test_engine_admin_auth.py` or focused route tests

**Estimated scope:** M; broker and HTTP routes should be separate PRs.

### Task TFI-09: Version P3.3E contracts and gateway allowlist

**Description:** Add the parallel live schema and gateway forwarding while
keeping final turn v1 unchanged.

**Acceptance criteria:**

- [ ] `voxagent.conversation.live` v1 has strict request/response schemas.
- [ ] Gateway forwards only the approved conversation token header.
- [ ] Body size and text/revision bounds match the engine.
- [ ] Public/private route lists are documented for later TFE ingress.

**Verification:**

- [ ] `npm run build --workspace packages/contracts`
- [ ] `npm run check --workspace services/api-ts`
- [ ] `npm test --workspace services/api-ts`
- [ ] Contract tests reject unknown fields and invalid revisions.

**Dependencies:** TFI-08.

**Files likely touched:**

- `packages/contracts/src/conversation.ts`
- `services/api-ts/src/routes/conversation.ts`
- `services/api-ts/src/test/conversation.test.ts`
- `docs/security/p3.3-conversation-ingress.md`

**Estimated scope:** M.

### Task TFI-10: Render live drafts and final convergence

**Description:** Add best-effort live text to both conversation panes. Draft
text must be visually and semantically distinct from final text and disappear
when the matching final turn arrives.

**Acceptance criteria:**

- [ ] Each role shows at most one current draft.
- [ ] Draft and final are distinguishable by text/glyph, not color alone.
- [ ] Final replaces the matching draft without duplication.
- [ ] Reconnect may lose a draft but always recovers final turns.
- [ ] Drafts are never written to AsyncStorage, logs, crash reports, or replay.

**Verification:**

- [ ] Reducer and presentation tests cover revision, replacement, expiry, and
      reconnect.
- [ ] VoiceOver describes draft versus final.
- [ ] Reduce Motion produces no decorative animation.

**Dependencies:** TFI-09.

**Files likely touched:**

- `mobile/voxagent-companion/src/conversation/state.ts`
- `mobile/voxagent-companion/src/conversation/state.test.ts`
- `mobile/voxagent-companion/src/conversation/presentation.test.tsx`
- `mobile/voxagent-companion/src/screens/ConversationScreen.tsx`
- `mobile/voxagent-companion/src/api/client.ts`

**Estimated scope:** M.

### Task TFI-11A: Connect authenticated mobile speech transport

**Description:** Connect the conversation feature to the existing versioned
speech stream. This task owns microphone bytes and speech lifecycle only; it
does not publish conversation turns.

**Acceptance criteria:**

- [ ] A valid app principal can start, stream, stop, and cancel one speech
      request from the conversation feature.
- [ ] Raw audio uses only the authenticated speech transport and never enters
      the conversation broker, audit, analytics, or application logs.
- [ ] The client applies explicit duration, byte, and retry bounds.
- [ ] Authentication, transport, or provider failure closes the stream and
      leaves the conversation session usable.

**Verification:**

- [ ] Speech contract tests cover start, chunk, stop, cancel, auth failure, and
      provider failure.
- [ ] Mobile transport tests prove cancellation releases the microphone and
      network request.
- [ ] A named physical device receives partial and final speech events from a
      real engine.

**Dependencies:** TFI-10.

**Files likely touched:**

- `engine/api/speech.py`
- `packages/contracts/src/streaming-speech.ts`
- `mobile/voxagent-companion/src/api/client.ts`
- a new focused mobile speech-transport module
- focused engine, contract, and mobile tests

**Estimated scope:** M.

**Implementation note (2026-07-26):** TFI-11A is being delivered in three
reviewable slices. TFI-11A1 adds strict authenticated `pcm_s16le` chunk
transport and bounded process-local disposal. TFI-11A2 now adds the Expo
`AudioStream` producer with actual-rate forwarding, cancellation, retry, and
client bounds, covered by the shared Mobile drift fixture. TFI-11A3 now
connects bounded rolling/final PCM snapshots to the existing real ASR adapter,
publishes stable partial/final revisions, and terminates safely on sanitized
provider failure. Acceptance and named-device verification remain open until
all three slices land and a physical device supplies microphone-to-event
evidence; automation alone is not an end-to-end speech claim.

### Task TFI-11B: Publish live drafts and cited final turns

**Description:** Adapt authenticated speech and translation output into the
P3.3E conversation protocol. Partial transcripts update the live channel;
final transcript and its cited final translation converge into one idempotent
final turn.

**Acceptance criteria:**

- [ ] Every accepted partial increments a monotonic live revision for the
      participant role.
- [ ] A final transcript clears the matching draft.
- [ ] Final translation references the accepted final transcript event.
- [ ] Duplicate delivery cannot create duplicate final turns.
- [ ] Late partials cannot overwrite a newer draft or a matching final.

**Verification:**

- [ ] Contract tests cover partial ordering, final citation, duplicates, late
      delivery, and translation failure.
- [ ] Broker tests prove only final events enter replay.
- [ ] A named face-to-face device run produces ordered finals in both language
      panes.

**Dependencies:** TFI-11A.

**Files likely touched:**

- `engine/api/translation.py`
- `packages/contracts/src/streaming-speech.ts`
- `packages/contracts/src/translation.ts`
- `packages/contracts/src/conversation.ts`
- `mobile/voxagent-companion/src/api/client.ts`
- a new focused mobile conversation-event adapter

**Estimated scope:** M.

**Implementation note (2026-07-26):** The focused Mobile adapter now replays
strict `speechReplay` responses under the speech capability, publishes partials
under the participant capability, requests final translations by immutable
segment reference, and publishes stable `mobile-final:<speech-event-id>` turns.
It rejects stream/session/language drift and mismatched citations, skips
obsolete cold-replay partials, and keeps a failed final cursor available for a
bounded retry. Shared fixtures cover replay drift and event-ID bounds; Mobile
tests cover monotonic drafts, final citation, duplicate-safe IDs, late/cold
delivery, translation failure, capability serialization, and cross-session
rejection. The automation portion is implemented, but all checkboxes above
remain open until the prerequisite TFI-11A stack lands and a named physical
face-to-face run supplies end-to-end evidence.

### Task TFI-11C: Build the conversation voice-control lifecycle

**Description:** Add the tester-facing speaking controls and deterministic UI
state machine for idle, listening, processing, finalizing, failure, cancel,
and reconnect.

**Acceptance criteria:**

- [ ] A participant can start, stop, and cancel speaking from the conversation
      screen.
- [ ] Controls prevent overlapping captures and duplicate finalization.
- [ ] Provider failure offers a bounded retry without ending the session.
- [ ] VoiceOver announces every state transition and control purpose.
- [ ] Backgrounding releases capture safely; foregrounding reconciles final
      session state before allowing another recording.

**Verification:**

- [ ] Mobile reducer/component tests cover idle, listen, partial, stop,
      processing, final, failure, retry, cancel, background, and reconnect.
- [ ] A named physical device run verifies microphone indicators and cleanup.
- [ ] A named remote two-phone run produces the same final ordering on both
      devices.

**Dependencies:** TFI-11B.

**Files likely touched:**

- `mobile/voxagent-companion/src/screens/ConversationScreen.tsx`
- the focused mobile speech-transport module from TFI-11A
- the conversation-event adapter from TFI-11B
- focused mobile state and presentation tests

**Estimated scope:** M.

**Implementation note (2026-07-26):** The Mobile screen now drives the
TFI-11A transport and TFI-11B adapter through a deterministic voice controller.
It exposes explicit remote-translation consent plus start, stop-and-translate,
cancel, one bounded retry, and dismiss-without-ending controls. Overlapping
operations are rejected; background cancellation preempts an in-flight
microphone start; foreground replay waits behind cleanup and disables a new
recording until reconciliation completes. State symbols always have text,
accessibility labels, and live announcements. Automated state, controller,
transport, and presentation tests are implemented. The acceptance checkboxes
remain open until this stack lands and named iPhone/two-phone runs prove native
permission, microphone indicator cleanup, VoiceOver announcements, and final
ordering.

### Checkpoint TFI-C: Real conversation value

- [ ] Face-to-face speech updates live and converges to final translation.
- [ ] Remote QR works over the private beta network.
- [ ] Background/reconnect restores finals without persisting capabilities.
- [ ] Raw audio remains outside the conversation protocol.
- [ ] No simulator result is counted as physical qualification.

### Task TFI-12: Add scoped approval remote

**Description:** Surface pending Agent permission requests on iPhone and allow a
tester to approve or deny only after seeing the exact tool, resource, action,
duration, and request identity.

**Acceptance criteria:**

- [ ] Pending approvals are principal-scoped and reconcile after reconnect.
- [ ] No blind approve shortcut exists in a notification or tab bar.
- [ ] Approve/deny is idempotent and actor-bearing in audit.
- [ ] Expired/resolved approvals cannot be acted on.
- [ ] Notification content excludes transcript, prompt, token, and secret.

**Verification:**

- [ ] Engine/gateway tests cover wrong principal, duplicate resolution, and
      expiry.
- [ ] Mobile tests cover pending, resolving, approved, denied, expired, and
      offline.
- [ ] Named-device evidence includes one approval and one denial.

**Dependencies:** TFI-04, TFI-05.

**Files likely touched:**

- permission routes/contracts already used by macOS
- `services/api-ts/src/routes/`
- `mobile/voxagent-companion/src/api/client.ts`
- new mobile approval screen/component
- focused permission tests

**Estimated scope:** Split engine/gateway and mobile UI into separate M PRs.

**Implementation note (2026-07-26, TFI-12A):** The engine/gateway increment
now persists the verified task requester and workspace through SQLite,
scheduler dispatch, direct Agent execution, and permission creation. Pending
reads and decisions match that principal; wrong-principal, duplicate, unknown,
and expired decisions share the same `404` response. Personal edition keeps an
explicit compatibility path for unowned local requests, while Enterprise
fails those requests closed. Permission display scope now uses a bounded
allowlist and removes transcript/content, prompt, credential, token, password,
and secret fields; sensitive command or URL values are redacted. The
TypeScript gateway forwards the caller credential (never its service
credential) and validates decision input plus pending/decision output with the
shared contracts. Automated Python and gateway coverage is implemented. The
acceptance checkboxes remain open until the stack lands, the Mobile approval
screen/reconciliation state machine is implemented in TFI-12B, and a named
iPhone records one approval and one denial.

**Implementation note (2026-07-26, TFI-12B):** The Mobile companion now has
an `Approvals` tab whose tab-bar action only opens the review screen. It polls
and reconciles principal-authenticated pending requests while active, retries
after foreground/reconnect, deduplicates an in-flight decision, and retains
bounded text-labelled approved, denied, expired, and resolved-elsewhere rows
for the current in-memory session. Every card shows tool, action, resource,
request duration, request/task/agent identity, timestamps, and the complete
allowlisted display scope before its approve/deny buttons. Approval fails
closed for offline, expired, missing, unexpected, empty, truncated, redacted,
overlong, or sensitive scope; denial remains available for a live opaque
request. No notification action or permission-payload persistence was added.
Mobile fixtures, strict typecheck, and all 138 Mobile tests pass locally.
Acceptance remains open until the stacked PRs land and a named iPhone records
one approval plus one denial with audit evidence.

### Task TFI-13: Add privacy-safe diagnostics and TestFlight feedback

**Description:** Provide enough build and error context to support internal
testers without collecting private voice content.

**Acceptance criteria:**

- [ ] Diagnostics include app/build version, OS/device class, network state,
      endpoint class, bounded error code, and request correlation ID.
- [ ] Diagnostics exclude audio, transcript, translation, memory body, prompt,
      token, QR payload, session path, and user contact data.
- [ ] Crash reporting is either configured with redaction or explicitly
      omitted with a manual collection procedure.
- [ ] TestFlight feedback email and beta description are ready.

**Verification:**

- [ ] Redaction tests use representative error payloads.
- [ ] A generated diagnostic bundle passes a secret/content scan.
- [ ] Owner can connect a tester report to server metadata without viewing
      private content.

**Dependencies:** Checkpoint TFI-B, Checkpoint TFI-C, TFI-12.

**Files likely touched:**

- mobile diagnostics module
- engine request logging/redaction tests
- `docs/mobile/` support runbook
- App Store Connect metadata source document

**Estimated scope:** M.

**Implementation note (2026-07-26, TFI-13):** The Mobile client now attaches
a bounded correlation ID to each request and keeps at most 20 content-free
outcomes in process memory. A user-initiated Diagnostics action reports only
app/build, OS/device class, reachable/offline state, endpoint class, bounded
error code, and correlation ID; it runs a local schema/size/secret scan before
opening the native share sheet. Engine and gateway echo/propagate the ID and
log method, route template, status, and duration without query strings,
concrete path parameters, headers, bodies, response bodies, or exception
messages. Representative private error payloads and the independent
`scripts/verify_mobile_diagnostics.py` scanner are covered by automated tests.
No crash SDK is configured; the manual support runbook and beta description
are written. The owner approved `gilberthello@126.com` as the monitored
TestFlight feedback and incident contact, and the bilingual privacy policy is
publicly reachable at
[vox-agent-privacy.gilberthello.chatgpt.site](https://vox-agent-privacy.gilberthello.chatgpt.site).
The Apple Developer Program membership, China-mainland account region, and
bundle ID `com.voxagent.companion` are recorded in
`docs/mobile/TESTFLIGHT_METADATA.md`. Apple Team ID, a processed TestFlight
build, and named iPhone/iPad correlation evidence remain external release
gates. TFI-13 cannot close until a report from the processed build is
correlated to content-free server metadata.

### Task TFI-14: Add iOS privacy manifest and release metadata

**Description:** Generate and inspect the native release bundle for privacy
manifest, required-reason API declarations, permission strings, export
compliance, icons, and supported device/OS metadata.

**Acceptance criteria:**

- [ ] Generated app contains valid privacy manifests for app and required SDKs.
- [ ] App privacy answers match actual data handling.
- [ ] Microphone and camera purposes match the implemented flows.
- [ ] Minimum iOS version and device families match the test matrix.
- [ ] Beta description, feedback email, contact information, and export
      compliance answers have owners.

**Verification:**

- [ ] Xcode privacy report is reviewed.
- [ ] App Store Connect build processing reports no invalid privacy manifest.
- [ ] Permission prompts are checked on a clean device.

**Dependencies:** TFI-02, TFI-13.

**Files likely touched:**

- `mobile/voxagent-companion/app.json` or `app.config.ts`
- native config-plugin output
- `PrivacyInfo.xcprivacy` or Expo-generated equivalent
- TestFlight metadata documentation

**Estimated scope:** M plus App Store Connect operation.

### Task TFI-15: Upload the first internal TestFlight build

**Description:** Build the exact release candidate, upload it, process it in App
Store Connect, and assign it only to the internal tester group.

**Acceptance criteria:**

- [ ] Source commit, EAS build ID, bundle version, and build number are linked.
- [ ] Build uses internal/private origins and demo mode is off.
- [ ] App Store Connect processing completes without blocking warnings.
- [ ] Internal group contains only named testers.
- [ ] “What to Test” lists the exact workflows and known limitations.

**Verification:**

- [ ] `eas build --platform ios --profile production`
- [ ] `eas submit --platform ios --profile production` or documented manual
      upload.
- [ ] One owner device installs from TestFlight, not Expo Go.

**Dependencies:** TFI-14 and all product checkpoints.

**Files likely touched:**

- `mobile/voxagent-companion/eas.json`
- TestFlight metadata source document
- ignored build evidence

**Estimated scope:** S plus account-owner operation.

### Task TFI-16: Execute the named-device qualification matrix

**Description:** Run the exact TestFlight build on the declared iPhone/iPad
matrix using the existing runbooks, then attach only secret-free evidence.

**Acceptance criteria:**

- [ ] At least two physical Apple devices or two materially different supported
      OS/device combinations are tested.
- [ ] Capture permission, record/upload/process/memory, QR scan/deep link,
      foreground/background, adverse network, expiry, and approval flows run.
- [ ] Battery/thermal observations cover a 30-minute capture and conversation.
- [ ] Every row has device, OS, build, operator, timestamp, result, and defect
      link.

**Verification:**

- [ ] `scripts/verify_mobile_device.py` evidence is complete.
- [ ] `scripts/verify_conversation_session.py` deterministic checks pass.
- [ ] Conversation and real-device evidence templates contain no `PENDING`
      row required for internal release.

**Dependencies:** TFI-15.

**Files likely touched:**

- `docs/mobile/REAL_DEVICE_EVIDENCE_TEMPLATE.md`
- `docs/mobile/CONVERSATION_EVIDENCE_TEMPLATE.md`
- ignored `build/mobile-evidence/` outputs
- osstack defects

**Estimated scope:** Named-operator manual execution plus triage.

### Task TFI-17: Run a seven-day internal cohort

**Description:** Hold the build with the small cohort long enough to observe
repeat use, not only successful installation.

**Acceptance criteria:**

- [ ] At least five testers complete onboarding.
- [ ] Each core workflow has at least ten real attempts across the cohort.
- [ ] Crash-free, upload, processing, reconnect, and approval metrics meet the
      index thresholds.
- [ ] Feedback is classified into blocker, defect, usability, and future scope.
- [ ] No P0/P1 security, privacy, data-loss, or false-success defect remains.

**Verification:**

- [ ] Seven-day readout is aggregate and privacy-safe.
- [ ] Every failure bucket has count, rate, owner, and disposition.
- [ ] Owner signs `GO`, `HOLD`, or `ROLLBACK` for external preparation.

**Dependencies:** TFI-16.

**Files likely touched:**

- internal beta readout under `docs/product/` or a private evidence store
- osstack issues/tasks

**Estimated scope:** Seven calendar days plus triage.

## Full verification

```bash
# Engine and contracts
.venv/bin/ruff check .
.venv/bin/python -m pytest tests/test_conversation_sessions.py -q
.venv/bin/python -m pytest tests \
  --ignore=tests/test_engine_e2e_claude.py -q
npm run build --workspace packages/contracts
npm run check --workspace services/api-ts
npm test --workspace services/api-ts

# Mobile
cd mobile/voxagent-companion
npm audit --audit-level=high
npm run typecheck
npm test
npx expo-doctor
npx expo config --type public

# Secret-free deterministic evidence
cd ../..
uv run python scripts/verify_conversation_session.py \
  --evidence build/p3.3-evidence/internal-preflight.md
uv run python scripts/verify_mobile_device.py \
  --platform iOS \
  --evidence build/mobile-evidence/internal-ios.md
```

## Rollout and rollback

### Rollout

1. Owner device only for 24 hours.
2. Two additional internal testers for 24 hours.
3. Expand to at most ten named testers.
4. Hold one build for seven days; do not churn builds around unresolved data
   defects.

### Immediate rollback triggers

- secret or private text in telemetry/logs;
- wrong-user session, memory, or approval access;
- data loss or duplicate irreversible processing;
- false live success caused by mock data;
- crash rate more than twice baseline;
- capture or conversation failure above the red thresholds;
- inability to revoke a credential or expire a conversation capability.

### Rollback actions

1. Expire/disable the affected TestFlight build.
2. Revoke tester credentials and conversation capabilities.
3. Disable the affected feature flag or restore the prior build.
4. Preserve server data unless integrity is compromised.
5. Verify the Mac local workflow remains usable.
6. Publish a tester notice with workaround and next-build status.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Internal network works only on the owner's Wi-Fi | High | Decide and test private VPN/Tailscale topology first |
| Mock fallbacks hide backend failures | High | Release-mode demo flag off and tested |
| Live conversation scope becomes a new ASR stack | High | Reuse P3.1/P3.2 events; no provider fork |
| Mobile type copies drift from shared contracts | High | Shared fixtures/conformance gate |
| TestFlight build passes automation but not hardware | High | Named-device matrix is release-blocking |
| Credentials leak through config or diagnostics | High | SecureStore, redaction tests, secret scan |
| App becomes a miniature Mac cockpit | Medium | Enforce mobile included/excluded scope |

## Official release references

- Apple TestFlight overview:
  <https://developer.apple.com/help/app-store-connect/test-a-beta-version/testflight-overview>
- Apple build upload requirements:
  <https://developer.apple.com/help/app-store-connect/manage-builds/upload-builds/>
- Apple TestFlight information:
  <https://developer.apple.com/help/app-store-connect/test-a-beta-version/provide-test-information/>
- Expo iOS production builds:
  <https://docs.expo.dev/tutorial/eas/ios-production-build/>
- Expo iOS submission:
  <https://docs.expo.dev/submit/ios/>

## Exit criteria

TFI is complete when:

- a TestFlight build, not Expo Go, passes the named-device matrix;
- every included workflow uses real backend data;
- private authenticated connectivity is repeatable;
- capture reaches processed memory;
- conversation produces live drafts and final cited translations;
- approvals show exact scope and actor identity;
- seven-day internal metrics meet thresholds;
- no P0/P1 defect remains;
- the owner signs `GO` to begin external-pilot infrastructure and review work.
