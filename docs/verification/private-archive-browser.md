# Current-account archive metadata browser

Date: 2026-10-07 Asia/Shanghai. Local development only, default-off private Context consumer; no installed client or production activation.

The archive disclosure provides an explicit read-only scan of filename labels and byte sizes for the current opaque account/org/service scope. It never decrypts/reads ciphertext, accesses the request-vault key, creates a lock/directory, restores pending state, sends any request, deletes a file or asserts delivery. A matching filename is not proof of encryption validity, ciphertext checksum, authorization at the server, archive decision completion or absence elsewhere. The heading and empty state explicitly qualify the scan.

The directory walk is bounded to256 direct entries and64 recognized snapshots across all scopes, matching global archive writer limits. Other-scope metadata/content is never stat'ed/read; their recognized filenames count toward capacity. Current-scope files must be owner-private, current-uid regular files with a single hardlink and0<size<=2MB; fstatat with AT_SYMLINK_NOFOLLOW avoids opening devices/FIFOs. Total current-scope bytes cap64MB. Directory descriptors carry CLOEXEC; root→Archived→entry access is descriptor-relative. The preexisting root path/ancestor check still has a same-uid replacement race and does not provide a fully descriptor-relative root chain. Masks follow existing store convention, accepting owner-read-only0400 and not claiming exact0600.

The native consumer pins scan scope before/after synchronous scanning, keeps a separate archive display scope and does not adopt it as the input/session identity. View rendering requires the current display scope. Production display credential lookup uses an LAContext with interactionNotAllowed=true and only the scalar Keychain item; missing/denied values return nil without interactive credential or legacy file fallback. It may still synchronously consult Keychain on render; no pure-memory performance claim. reset/suspend and existing account-change observer clear rows/status. No stale asynchronous callback or archive-to-intake permission adoption.

Original raw scoped Sonnet review and follow-up JSON are retained separately. Initial B1 assumed reset/suspend/account observer were absent; these paths already cleared rows and were observed in synthetic GUI. Additional render-time pin now makes the visibility boundary explicit. Remaining scope and helper limitations must not be called release approval.

## Verification

The production Swift consumer/store harness exercises missing directories without creation, key traps, no vault lock, current/other scope filtering, scope drift, reset/suspend, file/dir symlinks, hardlinks, unsafe0644/read-only0400, FIFO, zero/2MB/over2MB sizes, exact256/overflow directory bounds, exact64/overflow recognized snapshot bounds and sorted results. All temporary file operations are synthetic fixtures, not user data. A failed follow-up fixture incorrectly expected another authorized scope to contain zero files; corrected expectation proves it lists only that scope's one synthetic row, not the old scope.

Isolated actual production SwiftUI GUI with --archive-fixture showed the synthetic label and32bytes plus no-decryption/no-delivery disclaimer; switching to the synthetic second account immediately hid the old row and the explicit scan showed no matching row. This is English synthetic GUI observation, not installed/signed Chinese UI or second physical device acceptance. Final changed heading/render pin GUI recheck is PENDING: computer-use returned Mac locked; no final GUI PASS is claimed. No screenshot file is claimed: AX/screenshot observations are tool-returned state.

## Audit disposition

| Item | Disposition |
|---|---|
| B1 account switch context | Existing reset/suspend/onChange and observed GUI supplied; additional render-time scope pin implemented. Tests cover changed scope/reset/suspend. |
| N1 inherited scan fd | fcntl F_DUPFD_CLOEXEC replaces dup. |
| N2 opening special files | fstatat metadata only, no per-file descriptor open. FIFO rejected by type. |
| N3 root ancestor anchoring | OPEN documented same-uid ancestor replacement limit; no broad security claim. |
| N4 global caps | Intentional256entry/64snapshot global refusal; no other-scope stat or row exposure. |
| N5 mode mask | Existing owner-private convention retained;0400 metadata allowed,0644 rejected. Exact-mode global hardening remains separate. |
| N6 encryption/empty-state claim | Heading says content unverified; empty says no matching file in bounded scan. |
| N7 identity adoption | Removed; separate archive display scope only, no input/session identity write. |
| N8 accessibility/style | Short visible label and full accessibility label; native disclosure. VoiceOver specialistDEFERRED; no new status animations/colors. Enum refinement is optional later. |
| N9 main-thread scan | Bounded synchronous metadata scan under existing lock; slow/unresponsive volumes remain a liveness limit, not benchmarked. |
| N10 test matrix | Added meaningful privacy/type/size/directory/cap/sort regressions; detailed final STATE in central acceptance MD. |

Full archive browsing with verified decrypted source/revision recovery, retained-file reclamation, corrupt/key-loss operator recovery and explicit team publication remain incomplete P01 work. No deletion/replay control was added here.

## Noninteractive display follow-up

Actual first-party canonical model claude-sonnet-5-5 returned no confirmed blockers for the supplied scope (raw private-archive-noninteractive-sonnet.json). It reviewed the prior deprecated no-UI flag; the final implementation uses LAContext.interactionNotAllowed instead, checked by the full native build. The audit did not inspect the complete keychainQuery, store or init, and is not universal security/GUI approval. Existing init eagerly reads a preexisting32-byte salt; absent salt returns nil. Denied display credentials do not invoke the interactive getter, verified with injected traps.

Remaining UX/performance limits: synchronous Keychain reads during rendering; a transient unavailable identity clears volatile UI through the existing reset observer; unavailable loaded metadata may render no row; legacy file-backed credentials/scopes are not browsed. ACL-restricted real-Keychain prompt behavior and specialist VoiceOver remain untested. Production account validation and legacy migration are separate explicit actions. Existing action-time salt write/chmod hardening and same-uid ancestor anchoring remain technical debt. No installed-client/production completion claimed.

2026-10-07 local UX follow-up: loaded metadata with unavailable or changed account now shows a fail-closed explanation instead of silent blank content. Capacity/unavailable messages use caption styling. osstack task_a76c0d48/run_ee109081-13e4-41ff-abf8-fb144d74012e native build and diff exit0. GUI remains NOT_RUN (locked); this follow-up remains local while d111b56 CI runs, no duplicate push. Next P01 scope is read-only corruption/key-loss diagnosis, never auto restore/delete/replay; requires a separate bounded specification and synthetic fixture matrix.

## Final LAContext source audit and negative paths

Raw private-archive-final-lacontext-sonnet.json records the final modern LAContext implementation and complete supplied service/client/inbox/View/ChatWindow source. Sole modelUsage canonical claude-sonnet-5-5/provider firstParty, is_error=false. No confirmed blockers in supplied source; this is not release approval. Actual AppState construction uses InputBackupClient(defaults: .standard), hence production default no-UI scalar provider (not a custom ordinary credential provider). KeychainQuery was included. Source cannot prove legacy trusted-app ACL prompt suppression on a re-signed build; real locked/ACL-restricted Keychain test remains NOT_RUN. No live Keychain accessed.

Review's nil-to-new-account visibility concern addressed: reconcileDisplayIdentity preserves first scope only when captured input owner is absent or equal; a different captured owner resets. Tests exercise nil-to-same preservation, nil-to-other clearing, A-to-nil clearing, nil-to-B after clearing; injected display credential A/B/nil never invokes ordinary credential getter and preserves salt bytes. Scoped follow-up verdict and final loop evidence will be appended before push.

Final follow-up actual sole canonical Sonnet5.5/provider firstParty/is_error=false: no confirmed blockers in supplied visibility fix. It did not execute tests. Nonblocking staged-request/archive-review scope-prefix visibility when identity is nil remains documented; all actions recheck their own scope and no plaintext or automatic send is exposed. Final osstack task_e4e83ebf/run_b5aa6502-d437-43e8-9c42-3f83f22fbfbe command0 (production isolated negative harness + full native build), diff0. Local patch held for a later batched push while d111b56 CI is running. No final GUI/no-prompt ACL claim.

## Staged owner metadata hardening, 2026-10-07

After the prior metadata-only audit observation, first-display account reconciliation also checks pending, staged request/input/draft, archive review/undo/list and unsubmitted recovery scopes. A current owner mismatch hides staged metadata as well as captured input. Synthetic staged input regression verifies same-owner preservation, different-owner clearing, zero transport, and encrypted file still recoverable afterward. Sole canonical Sonnet5.5/provider firstParty review private-archive-staged-owner-sonnet.json reported no confirmed blockers, but identified missing catalogScope/frozen inputAttribution.accountScope. Both were subsequently added. This final two-field addition is independently compiled/tested below, not represented as reaudited. Legacy ACL/GUI limitations unchanged.

Final two-field owner fix verification: task_bb01bb3a/run_efec5b67-18c9-4428-9d5e-9ca47b404a1c, isolated production harness + full native build exit0; diff0 and Ruff pass. Local-only batch, not installed/deployed. Remote9c08983 CI completed7SUCCESS/mobileFAIL; no new CI push for this small follow-up.

## P01 explicit ciphertext fingerprint diagnostic

The new per-file action reads at most2MB of the selected current-scope file, computes SHA256 and compares it with the filename label. Ordinary metadata listing still never reads contents. The action never requests vault keys, decrypts, regenerates keys, sends, restores or deletes. A match does NOT establish authenticated encryption, valid plaintext, account authorization at the server or delivery. A mismatch preserves original bytes. Root/Archived/file opens are descriptor-relative after existing root-chain validation, O_NOFOLLOW/CLOEXEC/nonblocking, currentuid/private regular/single-link checks. Pre/post size/mtime/ctime checks reject observed in-place changes; this is a snapshot check, not a promise about future content or tampering by the same UID. Existing ancestor and filesystem stall limits remain.

Synthetic tests cover noncipher bytes with matching label (deliberately proving no plaintext validity claim), mismatch, foreign scope, invalid label/path, no vault key getter, row owner drift and status hiding; disposable matching fixture removed only in temp harness. No production/user files touched. Final osstack/audit evidence pending below; installed GUI NOT_RUN due locked Mac.

Local validation task_20689c43/run_7353a690-d9e7-4f71-9676-32eacfd4703a production synthetic harness/full native build execution0, diff0; Ruff0. Final UI wording uses checked snapshot, not current/live guarantee; follow-up native build2.93sec exit0. Final source audit disposition pending.

Actual raw private-archive-fingerprint-sonnet.json: sole canonical claude-sonnet-5-5/provider firstParty/is_error=false. No store/model blocker; conditional UI accessibility blocker repaired afterward with file-specific full-label button/identifier and row containment. Snapshot wording and explicit no-authentication/no-tamper-evidence text added. Final UI compile pass, specialist VoiceOver remains DEFERRED, locked GUI NOT_RUN; repaired UI not represented as a specialist/audit PASS. Same-UID rewrite/coarse timestamps, no cleanup/key-loss recovery, synchronous I/O and incomplete mutation-during-read fixture coverage remain limitations.

Fingerprint negative-path follow-up (2026-10-07): production fingerprint API itself now exercised against unsafe0644, symlink, hardlink, zero-size, over2MB and FIFO fixtures, supplementing prior list-only rejection tests. No production source changed; no duplicate model audit or CI push for these six test assertions. Mutation-during-read scheduling is still not deterministically covered. Final local loop outcome pending below.

Final negative-path osstack task_110965a4/run_2dd71d08-ee4f-4f9c-8e3a-69ade6827371 production harness execution0, diff0, Ruff0. Prior remote head7cccbe1 has7SUCCESS/mobileFAIL; all4PR stillOPEN without new inline review. Local test-only commit will be batched with the next feature, not trigger a separate CI.

2026-10-07 limited UI repair reaudit raw private-archive-fingerprint-ui-sonnet.json used sole actual canonical claude-sonnet-5-5/provider firstParty/is_error=false, but returned only textual attempted Grep invocations despite tools disabled and no verdict. Mark INCOMPLETE/NOT_PASS, not approval; prior conditional finding source repair and native build evidence remain, specialist/GUI still unverified. No repeat audit launched merely to force a passing result.

## P01 explicit archive-key availability diagnostic

A separate explicit button warns that strict Keychain lookup may require unlocking. Only when current-scope archived files exist, it reads the existing request-vault key and classifies missing, malformed32-byte base64, readable-format-present, or unavailable. Missing and denied/locked/error remain distinct; unavailable is NOT evidence of lost key. No keys created/replaced, no decryption, recovery, HTTP, replay or deletion. Format-present does not establish the right key or recoverability. Current-account pins and generation checks gate model results; reset/suspend/browse clear status. Synthetic memory-key tests only; real Keychain/GUI NOT_RUN. Results are point-in-time; project remains IN_PROGRESS.

Key diagnostic scoped raw private-archive-key-diagnostic-sonnet.json: sole actual canonical claude-sonnet-5-5/provider firstParty/is_error=false, no confirmed supplied-source blockers. It did not inspect tests or real Keychain. Generation post-check added independently; final GUI text clarifies missing means this app query not deletion, and format-present is not recovery proof. Shared request key is not per-account/per-file; results stale after Keychain changes, synchronous prompt/IO liveness and invalid UTF8 mapped unavailable remain limitations. Fingerprint failure leaves hidden key enum until next browse/reset (no displayed leak). No recovery path/no-prompt guarantee.

Initial osstack task_9a2a492b/run_09d6f222-9cd7-4640-9b63-da09ce5c2992 FAILED: source was edited while native compilation was running. Retained NOT_PASS, not an algorithmic test pass. After freezing model/store source, standalone production harness exit0/2744 expect assertions (not cases), synthetic missing/denied/invalid/present/path/owner diagnostics passed; transcript in ignored archive-key-diagnostic-reproduce.log. Separate final native UI wording build recorded below. No real keys/files/network touched.

Final task_73e3b96e/run_2feda787-d782-4d40-b460-58ae0bfaa3f7 native build/Ruff execution0, diff0. Loop also rediscovered failed task9a2a492b and ran the same native-only command again (run_f3417248-bee4-41df-867e-bf2a1444870d); this is redundant verification, not a second harness run or erased earlier failure. Source frozen during both.
