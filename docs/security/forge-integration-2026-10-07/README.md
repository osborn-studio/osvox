# Real tarball integration experiment

Two private modified parent tarballs (@expo/cli 57.0.27 and @expo/code-signing-certificates 0.0.6) installed by exact scoped file overrides on top of the three private matcher parent candidates. Actual fresh npm ci --ignore-scripts passes; actual npm audit reports zero all severities; lock contains neither node-forge nor braces. Installed certificate package smoke exercises self-signed creation, CSR, issuance, custom OID, signature and expiry/wrong-key rejection. Package receipts, SHA-256, full candidate manifest/lock and two CLI source diffs retained. Production manifests/locks unchanged; private tarballs not published.

NOT QUALIFIED: this consumer is the full dependency graph, not the full application checkout. Install scripts were disabled. No 152 app tests/typecheck/prebuild/watch/bundle performed against this graph yet. Installed-check exercises parent exports, not live CLI signing entrypoints. Public declaration main.d.ts still references forge and synchronous generation; this is a concrete known incompatibility that must be fixed before candidate typecheck. Original source maps no longer correspond to changed JavaScript. Fork versions have not been assigned and same-version private artifacts must not be published as official packages. The async CSR caller patch is minimal, but all public callers/types require review. No trusted chain/adversarial ASN.1 qualification completed. Zero audit does not mean four production PRs are fixed or safe to merge.

Next gate: regenerate truthful declarations/source maps, copy actual mobile app sources into disposable consumer, run real typecheck/tests and Expo prebuild offline with synthetic configuration. Preserve failures and inspect actual caller execution. Production adoption requires explicit review of the five maintained parent forks and their contracts.

## Full application copy verification

Actual mobile app source, scripts, packages and security manifest copied into disposable matching layout. Full npm ci WITH scripts failed first because fixture omitted security manifest; after copying it, npm rebuild and normal npm test fail on the existing guard requiring exactly one braces node (candidate has zero). Those failures are preserved; installation and full npm test are NOT PASS. No guard was disabled or modified.

Standalone app tsc --noEmit passed; all 22 Vitest files /152 business tests passed; asset parser verification passed; offline CI Expo prebuild --no-install --platform ios completed. No CocoaPods install, native build or device run. Actual app dependency audit zero all severities. These successes are subsets and do not override failed installation/security regression. Prebuild edits only disposable package/native files.

Proposed accurate async/KeyObject declarations retained, but not yet repacked/installed; earlier passing application tsc does not validate those declarations or downstream public API compatibility. Remaining finite work is declaration/source-map repack plus migration of legacy braces/forge patch guards to strict candidate provenance/absence checks with regression coverage, then truly clean npm ci and normal npm test. Current tarballs remain non-release artifacts. Production forks not adopted.

## Candidate-only strict provenance gate prototype

Five installed parent inventories, exact lock SHA-256, resolved URLs/integrity and every parent file SHA-256 are pinned in a reviewable manifest; caller must supply an independently pinned manifest digest. Gate rejects legacy braces/micromatch/forge lock nodes before recognizing legacy patch as not applicable. Six negative cases pass: forged manifest digest, three dependency regressions, source drift/unapplied adapter, parent version drift. Artifact tarball receipts and hashes remain separately retained.

This gate is not wired into application postinstall/security regression and does not replace original defenses. It is an exact experimental graph verifier, not a reusable signed release provenance system. File inventories are trusted only through externally approved manifest digest, not auto-generated acceptance at runtime. Extra undeclared installed files/packages, malicious tarball provenance, symlink and full installer defense corpus remain qualification gaps; these must be covered before introducing NOT_APPLICABLE into installer. Original full npm test remains failure, not pass. No npm audit threshold change or production guard mutation occurred.

## Filesystem gate + isolated installer

Gate rejects extra/missing parent files, symlink files/parent roots and nlink != 1 regular parent files. Actual owned filesystem probes for extra file, symlink and hardlink rejected and cleaned. Frozen manifest digest is literal in isolated installer code; no runtime self-learning or caller-selected digest acceptance in installer. Missing candidate manifest falls through unchanged legacy patch behavior; wrong manifest fails closed. Production installer unchanged. This proves candidate-only behavior, not approval of the frozen manifest itself.

Actual npm rebuild exit0 and fresh npm ci with postinstall exit0 on complete app fixture, receipts captured. Full security:regression STILL exit1: next original verify_mobile_dependency_defenses imports the now absent braces/forge. It was not removed or bypassed. Migration of these legacy dependency-specific oracle tests into candidate coverage is still required; original uuid/prebuild/install-defense checks must continue to run. Do not describe the full security chain as passing. Declared types/source maps repack, illegal duplicate parent and undeclared nested dependency checks remain pending. No production adoption or paid CI.

## Original attack fixture mapping and concrete compatibility failure

Copied 4,900-depth balanced braces, parentheses and incomplete braces from original defense corpus into actual installed picomatch string matcher (10s subprocess /64MiB Node heap bound); all completed false without stack error. This is string matching only; old parse/expand/stringify AST interfaces are not used by inventoried parent watcher consumers, so malicious AST cases are not equivalent live entrypoints. No claim all old brace semantics pass.

Recreated original malformed RSA DigestInfo attack without any forge dependency, using explicit DER and Node RSA_NO_PADDING private-key operation on synthetic in-memory keys. Node verification rejects extra nested AlgorithmIdentifier element with both NULL and omitted parameters, and rejects wrong message; canonical NULL-parameter valid signature passes. BUT valid omitted-NULL signature is rejected by Node while original defense corpus expects acceptance. This is an actual behavior incompatibility, not security-regression PASS. Using Node verifier changes supported signature encodings. Do not delete that positive fixture or silently accept narrower semantics. It requires a reviewed compatibility choice or an independently maintained strict verifier supporting both valid encodings without accepting extra elements. Current parent replacement remains unqualified.

Therefore full legacy security test migration cannot honestly be completed by wiring the new subset and removing old positive cases. Candidate guard install success/audit0 does not resolve this correctness gap. No production security tests, manifests or locks changed.

## Standards correction and one maintained verifier candidate

Correction to earlier “valid omitted NULL” terminology: RFC 8017 Appendix B.1 has a general SHA AlgorithmIdentifier absent/NULL acceptance rule, but explicitly requires NULL when formatting EMSA-PKCS1-v1_5 DigestInfo. See https://www.rfc-editor.org/rfc/rfc8017.html#appendix-B.1 and section9.2. Thus omitted NULL is an existing Forge compatibility acceptance, not something this experiment establishes as standard-conforming encoding. The original positive compatibility fixture remains preserved; choosing to narrow legacy behavior still requires review.

Installed maintained PKI.js3.4.1 (official https://github.com/PeculiarVentures/PKI.js) in disposable private package, exact lock retained; candidate audit zero all severities. Actual CryptoEngine.verifyWithPublicKey on the same four synthetic DigestInfo variants: canonical NULL passes; extra nested element with NULL rejects; omitted NULL rejects with or without extra element. Source delegates final verification to WebCrypto. It does not solve legacy acceptance difference. No custom rawRSA/DER verification fallback introduced. Only fixture generation uses private RSA_NO_PADDING, never production verifier.

Finite decision: retain canonical Node/WebCrypto verification with explicitly reviewed legacy encoding restriction, or wait for maintained compatible verifier/upstream fix. Do not build bespoke relaxed crypto parser to clear CI. Async exports/type/source-map/installer regression and five-fork maintenance review remain independent gates. Four production PRs are not qualified.

## Repacked truthful type contracts

New private tarball paths include accurate KeyObject/Promise types; stale sourceMappingURL and corresponding changed-file .map removed rather than pretending old source maps match new JS. Actual app tsc checks a new consumer probe where awaiting is required; @ts-expect-error verifies synchronous CSR assignment is rejected. Fresh full npm ci with candidate frozen provenance exit0; typecheck0,152 Vitest tests0,audit0,offline iOS prebuild0. Normal security regression remains1 on original direct-import tests, unchanged and not bypassed. Per-stage receipts retained. An initial wrong-cwd manifest-update attempt did not apply new artifacts and is not counted as qualification; subsequent root-cwd Python stages independently captured.

Actual typed artifacts remain private five-parent forks with async public API changes. Existing source tests/maps unrelated to modified entrypoints are retained. No complete chain policy, optional-NULL compatibility approval, Watchman/native/Windows/device or release audit approval. Sonnet code audit NOT_RUN this round: remaining budget eligibility is not verified after earlier timed-out audit of unknown cost; no paid call/CI started. Do not call candidate ready or production PR fixed.

## Additional defenses and budget qualification

Typed candidate uuid verifier and prebuild parity exit0; all three real FallbackWatcher families exit0 with nonzero picomatch factory calls. Legacy installer regression exit1: original fixture builder reads removed dependency source, not migrated or bypassed. Full security chain remains failure. Every regular file in five actual resolved tarballs matches installed SHA; archive nonregular members rejected. Manifest retained. Initial manifest inventory used wrong base for relative npm file URL; corrected relative to app and verified before any success claim.

Readonly billing: returned osvox monthly ActionsWindows2997min/USD27.00 and macOS3core1245min/USD64.48, sumUSD91.48. This is not session or combined provider budget. Timed-out Sonnet raw stdout0bytes/stderr445bytes has no modelUsage/canonicalModel/cost receipt; actual paid cost UNKNOWN. Previous96.75/100 estimate cannot be reconciled with authoritative combined provider ledger. Paid audit eligibility remains unverified, so no new paid call or CI. No cost-saving claim. Local work continued independently.

## Budget correction, bounded code audit, legacy fixture repair

Supersedes earlier combined-budget qualification statements: parent thread has verified Claude CLI Max/claude.ai firstParty subscription. USD100 cap applies to GitHub Actions, not an inferred combined Claude ledger. CLI reported model prices or timed-out calls are not Actions spend. Necessary subscription audit proceeded; no extra budget approval was requested. No actual extra-usage enabled evidence observed.

Bounded actual-code audit requested --model claude-sonnet-5-5, supplied parent adapter/types/provenance gate/installer diff/real caller diffs/attack results; 60s timeout ->SIGTERM/exit143. Raw stdout/stderr and receipt retained. No actual modelUsage/canonicalModel returned, audit NOT_PASS; no fallback or repeated identical audit. Independent checks continued.

Legacy installer fixture now reads reviewed frozen bytes from security/legacy-defense-fixtures rather than absent installed packages. Official braces3.0.3/node-forge1.4.0 tarball source matches each pinned BEFORE hash; original edits produce each AFTER hash exactly. Old four installer scenarios then PASS with all assertions preserved, testing unchanged legacy fallback. Correct fixture source was needed because existing other-worktree stringify bytes did not match this manifest; no other checkout mutated. Official pack receipts/tar hashes/frozen source/diff retained. These fixtures are test-only and not app dependencies. Candidate security:regression overall still NOT_PASS: dependency behavior oracle migration and omitted-NULL compatibility decision remain unresolved. New audit metadata all counts zero including high/critical/total, not merely exit0.

## Validity contract failure and repaired isolated artifact

Independent original-contract probe showed pre-fix candidate accepts notBefore == notAfter (exit1 retained). Fixed generator explicitly requires finite Date inputs and notAfter > notBefore before issuance. Four negative cases equal/reversed/invalid-start/invalid-end plus valid self-signature baseline PASS against newly installed real tarball, not merely source helper. Exact new artifact path/receipt,frozen five-parent manifest and full new lock retained; old manifest is superseded for this version, never silently reused. New fresh npm ci0,tsc0,audit0(all severities zero) receipts retained. Scope delta is range validation; prior152/watcher/prebuild belong to previous typed artifact, not silently relabeled as post-fix tests.

The concurrently running300s Sonnet review input was frozen before this range correction. Its result cannot approve the corrected artifact without considering the explicit delta. No second concurrent audit launched. Full security oracle migration/legacy signature compatibility/chain/fork production review remain incomplete.

## Completed independent Sonnet CODE audit

Previous stderr only reports cancelled SessionEnd hook, not connection/credit failure. Readonly auth status confirms claude.ai/Max/firstParty. Exactly one300s complete-code review ran with per-call disableAllHooks (no persistent settings changed), no tools/MCP; input199k characters bound to hashes. Completed exit0 within272s. Actual modelUsage key and canonicalModel inside usage are claude-sonnet-5-5, providerfirstParty, is_errorfalse. Top-level canonicalModel absent; model identity is proven by actual usage. costUSD0.7282778 is explicitly costBasis=list and NOT an extra-usage bill or Actions charge.

Verdict: release gate NOT QUALIFIED. Raw JSON/review/input manifest retained. Findings include security regression failure, incomplete async caller inventory, missing actual CLI signing/Apple consumer execution, reproducible packaging/maintenance gaps, insufficient attack oracles, actual filesystem gate gaps, invalid validity and non-RSA acceptance. Some provenance/committed negative-test absence comments reflect incomplete supplied original-source/test corpus, not proof those files do not exist; earlier evidence remains valid but input completeness is a limitation. Preserve actionable issues and do not count review completion as approval.

Independent review delta fixes in source prototype: Peculiar parses native.raw instead of second independent PEM parse; self-signed validation rejects Invalid Date; signing explicitly rejects non-RSA keys. Validity generator range fix had already completed in separate real tarball. Post-review delta normal RSA/invalid-date/non-RSA checks pass; this newer prototype is not yet packed or re-audited, and prior audit cannot approve it. Other findings and full security suite remain open. No production dependency changes, push, paidCI or merge.

## Repository runnable candidate provenance entrypoints

Actual code added at security/mobile-candidate/provenance.cjs and scripts/verify_mobile_candidate_provenance{,_tests}.cjs, outside documentation. CLI requires explicit --app-root and hardcodes frozen manifest digest. Candidate stays separate from production postinstall. Scan actual installed package tree rejects legacy dependencies and undeclared/duplicate parent copies; parent files reject extra/symlink/multilink. Eleven meaningful negative cases pass with real owned probes restricted to repository build fixtures and cleanup; baseline remains unchanged. Reproduction needs the recorded exact candidate artifacts, not a clean clone-ready release; packaging gate still open.

Actual npm ls executed in isolated full app cwd; JSON dependency tree retained. First attempted npm ls mistakenly ran repository root and is not counted, owned misplaced output removed; corrected stage separately captured. These code changes do not imply whole security suite passes or production forks approved. Frozen manifest covers validity-repaired installed artifact, not uninstalled post-review delta source.

## Actual CLI consumers (repository code, offline only)

scripts/verify_mobile_candidate_cli.cjs requires explicit isolated app root, resolves actual fork CLI through Expo dependency resolution. Actual getCodeSigningInfoAsync project signing path + synchronous signManifestString verified end to end with synthetic files; actual resolveCertificateSigningInfoAsync executes a temporary PATH security stub and parses synthetic CN/missingO behavior. Damaged cached PEM through stubbed readAsync rejects without touching real cache. Invalid configured PEM rejects. Temporary synthetic key files0600 removed in finally; no Keychain/account/network call. This covers identified parsing/signing callers but NOT online fetch-and-cache CSR generation; changed await path still needs controlled API/account stubs. Runtime inventory and npm ls retained; no additional runtime importer observed in installed graph, but public library/downstream and shipped upstream tests remain unqualified.

Actual ./node_modules/.bin/expo --version executed; argv/cwd/realpath/version receipt retained. Candidate provenance11 negatives/actual-tree checks and CLI consumer are repository scripts; production security:regression has not adopted them. B1/full security suite and B5/reproducible clean-clone construction remain open. No production dependency or behavior change.

## Reproducible builder and validated response boundary

Real code scripts/build_mobile_security_candidates.py and security/mobile-candidate/source-patches.json plus five reviewable .patch files rebuild exact private source from supplied official tarballs. Original SHA256/SHA512 integrity pinned; no network/dependency install/publish in builder. Two independent owned temp rebuilds produce identical five artifact hashes; receipts retained. This is local reproducibility with offline materials, not an official published five-fork release or registry signatures.

Actual online CSR script executes original fork caller with isolated actor/query/API stubs; actual CSR await verifies through API stub. New CLI validates parsed response certificate dates, leaf key matches generated CSR key, keyUsage/EKU and issuer signature pair BEFORE cached state write. Invalid PEM and wrong public key both reject before cache; prior cache bytes and write counter unchanged. This is response integrity/pair checking, NOT trusted root-chain validation or a new trust authority. Real account/Keychain/network untouched. Full repo script preserves invalid-cache case and normal issued-manifest signature.

Rebuilt installed five packages now contain post-review M1/M2/M7 fixes AND CLI cache boundary. New frozen manifest and lock replace earlier candidate identity. Fresh npm ci0,tsc0,152 business tests0,audit0(all severity counts0),actual signing+Apple caller0,onlineCSR0 and provenance11 negatives0. Actual full security regression STILL1 because legacy direct dependency oracle has not been migrated and compatibility positive remains unresolved. This cannot be called whole suite or four PR pass. Latest code delta is NOT approved by the earlier Sonnet review. No push/merge/production adoption.

## Clean clone and adoption decision scope

Actual new shallow clone of committed b8ca941 built all five packages using only supplied official offline archives. No existing build checkout code reused; builder emits five identical hashes compared with two earlier runs. Clone/build receipts retained; owned temporary clone removed after collecting evidence. Offline archives remain local ignored materials, not a registry release. Clone reproduction requires obtaining exact pinned official tarballs; builder fails on wrong bytes.

Maintenance scope: metro-file-map0.84.4,metro-file-map0.84.5,@expo/metro-file-map57.0.3,@expo/code-signing-certificates0.0.6,@expo/cli57.0.27. Each upstream update needs source/tar integrity refresh, patch-context review, public type/caller tests, installed-tree gate, watcher/matcher and certificate regression, audit/full app/native-platform acceptance and rollback lock. Current private artifacts keep upstream version labels only for experiment; any adopted distribution needs explicit fork identity/version and ownership, never silent same-version publication. Five-parent maintenance exceeds a compatible lock patch.

Optional-NULL decision: canonical Node signer passes and emits NULL; old Forge accepted omitted-NULL signatures and legacy positive test requires that. External issuers/signers may depend on this tolerance; synthetic tests cannot prove actual tenant/server certificate encoding. Alternatives are explicitly review canonical-only verification with migration/rejection messaging; obtain maintained upstream-compatible implementation; or wait for official fix. Do not add custom relaxed rawRSA parser. Async three-generation exports also change public API; actual installed runtime CLI caller inventory/await tests pass but external downstream consumers and original library tests remain approval gates. These are concrete adoption choices, not permission to publish current artifacts.

## Actual safety oracle migration (isolated branch only)

Repository script verify_mobile_candidate_attacks.cjs binds explicit app-root. All three actual includedByGlob consumers assert original depth patterns and long paths/normal match (15 checks). Actual certificate conversion, verify and validateSelfSignedCertificate assert seven malicious signed DigestInfo/padding cases: extra nested elements with/without NULL,wrong hashOID,trailing bytes,nonminimal DER,zero padding,short padding. Canonical NULL signature positive passes. Old omitted-NULL positive remains required and fails, exits1. No expected-reject conversion or skipped positive.

Isolated original dependency-defense script retains old corpus in fallback and adds frozen-provenance-gated candidate dispatch to real attack script; production script unchanged, reviewable dispatch patch retained. Actual full security:regression now reaches behavior oracle and exits1 specifically on preserved omitted-NULL compatibility, not missing direct dependency imports. Separately all four historical installer scenarios,uuid and prebuild-parity exit0. This narrows B1's infrastructure gap; safety suite remains NOT_PASS. Runtime standard/compatibility adoption decision and other trust/platform issues still open.

## Shared cache validation delta — 2026-10-07

Candidate CLI now shares chain shape, finite/ranged dates, leaf key, KU/EKU and issuer-pair checks between responses and cache reads. Cache parse/key/policy failures become misses; synthetic corrupt-cache online recovery succeeds. Dynamic fixture dates replace fixed calendar dates. Harness blocks global fetch and socket/TLS connect as well as HTTP requests. osstack loop_1c3121a7-5099-4c9c-a0b7-d8acc3650eb1 executed actual candidate CLI and verified online CSR (both exit0); evidence beside this note. Synthetic CSR5/cache writes2 includes recovery. No production/network/account use.

New source-patches and expected private CLI artifact identity changed. This is prototype validation: old frozen installed manifest now intentionally mismatches modified candidate source, and prior clean-clone/full-app/audit passes do not qualify these new bytes. Fresh packaging/install/frozen manifest, expanded policy and provenance tests, Apple subject coverage and bounded final review remain pending. Optional-NULL required positive remains unresolved. Do not push/adopt this delta as a complete security fix.

Follow-up rebuilt all five private artifacts from pinned upstream archives, installed new lock with npm ci, and explicitly refreshed review pin only after proving old literal gate rejected the changed lock. Candidate gate now covers 16 installed critical dependency copies and exact file inventories/hashes. Hardlink probe lives outside parent inventory so nlink alone rejects; metadata mutation uses a consistent modified lock digest so metadata validation actually executes. Twelve negative probes pass. CLI literal-pin entrypoint passes. Real generated expired/future/missing-KU/missing-EKU/wrong-signer responses reject with precise expected messages, unchanged cache; good offline cache and four invalid cache cases pass. All five API/env stubs report hits and real-network attempts0. Synthetic full Apple CN/O/OU result matches exact expected strings.

Fresh typecheck0, independent Vitest152/22files0, npm audit0, installer0,uuid0,prebuild parity0. npm test initially failed on intentionally stale fixture gate; refreshed review fixture full security now reaches retained omitted-NULL positive and exits1. No full test pass. New shared-cache logs/build receipts distinguish all stages. Final code review, fuller invalid-date/mutation/dependency-tree coverage and clean-clone replay of latest bytes remain pending; NOT_QUALIFIED.

## Second review follow-up batch

Sonnet shared-cache receipt completed firstParty claude-sonnet-5-5, NOT_QUALIFIED. Its substantive F1/F3/F4/F5/F6/F7 gaps prompted one batch: matcher shim callback now wraps the matcher to prevent array index becoming returnObject; 21 actual matcher checks include two array inputs in all three families. RSA key/InvalidDate/equal/reversed range and random serial negatives/positives now execute against actual candidate library. Original attack compatibility positive remains unchanged; attacks use exit2 exclusively for omitted-NULL failure and exit1 for assertion/error. New candidate safety aggregator runs all stages and remains nonzero2, distinguishing regression from unqualified compatibility. Actual literal CLI pin altered-manifest and synthetic canonical regression mutation checks pass.

Critical set is derived recursively from cert dependency resolution and all installed copies plus picomatch, now 27 copies including tsyringe. Gate checks closure membership/equality and file hashes; renamed legacy directory, hidden installed package and extra critical copy negatives are precise. Fifteen provenance negatives pass. Unified display patches are independently regenerated/compared by builder; stale dispatch hash and absolute diff path corrected. Actual builder baseline plus SHA512/display-patch/frozen-artifact mutations pass. Artifacts rebuilt once for source changes then independently rebuilt against explicit expected pins; fresh npm ci0. 152 business tests/typecheck/audit0 remain separate from aggregate safety2. No root authority or public API/fork-maintenance adoption assumed.

Remaining qualification gates include issuer-pair-only scope vs genuine external chain policy; original Forge-shaped upstream tests/public API migration; omitted-NULL owner decision; deeper unknown-critical/duplicate-extension and PEM serialization policy. No real Expo/Feishu account request, push, merge or production changes. Loop's second task accurately escalated because compatibility2, rather than reporting complete security success.

### 2026-10-07 real cache-file boundary finding

The five cache-read candidates were independently rebuilt and installed only in
an owned fixture. The previous frozen provenance pin rejected the changed lock
before explicit review refresh. Real cache-file testing then exposed a distinct
failure: upstream JsonFile.mergeAsync mutates its cantReadFileDefault object via
Object.assign. Passing the shared defaults object lets later malformed cache
reads recover old key material from memory rather than return a miss. The source
candidate now passes a fresh defaults copy. This latest correction is not yet
repacked/qualified; the failing positive test remains intact. No production
manifest, credential, user cache, registry, or CI was changed. The aggregate
safety gate still exits 2 for the preserved omitted-NULL compatibility blocker.

### Defaults-copy candidate verification

Fresh reviewed source was packed into five new immutable candidate tarballs;
an independent builder reproduced all five pinned identities. An old provenance
pin rejected the changed lock before an explicit frozen-manifest refresh.
Real JSON cache roundtrip, corrupt JSON preservation, recovery, four invalid IDs,
configured CLI, synthetic online CSR, provenance mutations, and gate mutations
pass. The complete safety entrypoint executes all stages and remains exit 2 for
the preserved omitted-NULL positive. Fixture verifier entrypoint hashes are now
checked before execution. Typecheck and 152 Vitest tests pass; isolated audit has
zero vulnerabilities. These results are private fixture qualification only;
production adoption, public API migration, trusted Expo chain capture, and the
compatibility decision remain outstanding. No registry publish or paid CI.

### Complete static review of defaults-copy batch

Sonnet canonical model claude-sonnet-5-5 (firstParty) returned a usable static
NOT APPROVED verdict. It found further verification coverage, cache permissions,
matcher parity, and builder isolation work. The earlier output containing only
textual tool invocations is retained as an unusable audit, not a pass. Neither
review executed commands. Cost basis is model list pricing, not Actions spend.
These engineering findings must be resolved or evidenced with dispositions;
owner-decision.md is not a claim that only owner decisions remain.

### Post-review engineering follow-up (not final qualification)

Candidate dispatch now requires explicit --candidate and --candidate-repo,
uses actual repository verifiers, and fails closed on missing source. Actual
legacy-entry dispatch still exits 2 for the preserved positive. npm pack runs
from an owned directory with separate empty user/global configs and no inherited
NPM_CONFIG settings. Builder mutations now cover before/after hash mismatch,
unsafe patch paths, traversal and symlink tar entries, in addition to earlier
identity tests. Cache writes enforce file 0600 and directory 0700, reject symlink
directories, and the real cache-file test asserts permissions. Five new pinned
artifacts are installed only in the owned fixture. All 11 aggregate stages ran:
10 pass and attacks exits 2 solely for unresolved omitted-NULL compatibility.
Further matcher parity, crypto policy/identity trust scope dispositions and
clean-clone/full review of these latest bytes remain unfinished. No production
adoption, four-PR readiness, or final engineering closure is claimed.

### Final independent candidate review

See policy-evidence-index.json for current versus superseded evidence.
Code 52f2297 was reproduced in a clean tracked clone, all five frozen tarballs
matched, fresh isolated npm ci preserved the exact lock hash, and 13 gate stages
executed. Only the preserved omitted-NULL positive fails (exit2). Actual firstParty
canonical Sonnet5.5 returned an acceptable private-candidate verdict with no
blocking engineering defect, explicitly not a production approval. Minor
historical labeling, trusted-runner self-hash boundary, scenario-count and parser
independence limits are retained. Four remote PRs still fail mobile-test. Only
owner compatibility/public API/fork maintenance/real trust-service adoption gates
remain for this candidate; wider product task catalog remains incomplete.
