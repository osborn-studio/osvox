**Verdict: neither original blocker remains in the code shown, and I see no new blocker. This is static only; I have not compiled or run anything.**

**1. eventFingerprint consistency: resolved**
- `eventFingerprint(_:)` is the only definition, `SHA256(eventId + "|" + (mutationId ?? ""))`. `reviewArchive`, `archive`, `holdArchived` and `inspectAuthenticatedArchive` all call it.
- The fixture recomputes `SHA256(event + "|")` independently, which matches the nil-`mutationId` branch.
- Residual (non-blocking): the `|` separator is unescaped. It is only ambiguous if `ContextWeeklySource.identifier` permits `|`, which I can't see from here. If it does, length-prefix the fields.

**2. Negative AAD/schema fixtures: resolved, with test-strength caveats**
- Wrong AAD: `rejectCipher(cipher, under: other)` has a filename and hash that pass listing, so the failure comes from `decode` under `aad(other)`.
- Tampered ciphertext: the last byte (GCM tag) is flipped and the filename hash recomputed, so only GCM can reject it.
- Wrong valid key and missing/invalid/denied keys: covered, and `readKey` can't create a key because `decode` calls `key(create:false)`.
- The four schema cases trace to rejections in the production code:
  - `scope` mismatch: fails the `draft.scope == scope` check.
  - Extra top-level key: fails the key-set check.
  - `version = 2`: fails `valid`.
  - `method = "DELETE"`: fails the `selected == nil` branch of `valid`.
- Each case is sealed with the correct key and AAD, so each reaches the schema layer.

**Test-strength gaps (should fix, not blockers):**
- `rejectCipher` uses `catch {}`, so any thrown error passes, including an unrelated listing or permission failure. Assert `CryptoKitError.authenticationFailure` for the AAD/tamper cases and `Failure.invalid` for the schema cases.
- Kind 0 only tests the scope-mismatch rejection if `other` is 64-char lowercase hex. Otherwise it fails earlier in `valid`. That helper isn't shown.
- Not covered:
  - unknown key inside `pending` (the `isSubset` check)
  - malformed `selected` key set
  - body/expected mismatch in `valid`
  - a positive `confirmed: true` case

**Production observations (no action required):**
- `archiveBytes` calls `listArchiveFiles` before taking `lock`, so the non-recursive `NSLock` is safe.
- `inspectAuthenticatedArchive` doesn't use `processLock`, matching the fixture's "no `.vault.lock`" assertion.
- `decode` runs outside the lock, so a Keychain prompt doesn't block it.

I'm assuming the unshown helpers (`bytes`, `owner`, `other`, `availableKeyStore`, `inventoryRoot`) are set up as the fixture implies.
