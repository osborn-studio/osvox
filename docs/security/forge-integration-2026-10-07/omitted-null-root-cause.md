# Omitted NULL: bounded root-cause decision package

Code freeze: 52f2297. Diagnostic probe and SHA-256 receipt are adjacent. No
production verifier, compatibility assertion, dependency lock or PR was changed.

## Three different rules

[RFC 8017 appendix B.1](https://www.rfc-editor.org/rfc/rfc8017.html#appendix-B.1)
allows absent or NULL parameters in general SHA AlgorithmIdentifiers, but makes
an explicit exception when formatting the SHA DigestInfo inside
EMSA-PKCS1-v1_5: NULL is required. Our omitted-NULL fixture exercises this inner
DigestInfo, not the certificate's outer signature algorithm. It is a retained
Forge compatibility positive, not evidence of canonical encoding compliance.

[RFC 4055 section 5](https://www.rfc-editor.org/rfc/rfc4055.html#section-5)
requires acceptance of absent parameters for the certificate signature
AlgorithmIdentifier. This does not establish acceptance of the inner fixture.

[RFC 5246 section 4.7](https://www.rfc-editor.org/rfc/rfc5246.html#section-4.7)
explicitly requires TLS implementations to accept both inner forms. That is
a TLS protocol interoperability requirement; it cannot silently establish the
supported contract for this Expo code-signing certificate consumer. Nor does
RFC 8017's formatting rule alone establish that every verifier must reject
the legacy form. Preserve the historical positive until an owner-approved
compatibility or migration decision.

## Actual refusal layer

Owned synthetic certificates were parsed successfully by native X509 and
Peculiar. Runtime Node 26.5.0 / OpenSSL 3.6.4 produced:

| Verification entry point | Canonical NULL | Omitted NULL |
| --- | --- | --- |
| Native X509Certificate.verify | true | false |
| node:crypto.verify | true | false |
| WebCrypto subtle.verify | true | false |
| PKIjs 3.4.1 using native WebCrypto | true | false |

All seven malformed-signature negatives still reject. The existing compatibility
positive still fails, so probe exit is **2**, not a passing acceptance result.

[Matching OpenSSL 3.6.4 source](https://raw.githubusercontent.com/openssl/openssl/openssl-3.6.4/crypto/rsa/rsa_sign.c)
contains the SHA-256 prefix with NULL and re-encodes the expected DigestInfo,
then compares its full length and bytes in `ossl_rsa_verify`. Thus this fixture
fails signature verification, not PEM/certificate parsing. PKIjs delegates to
the same native WebCrypto verifier here; replacing the ASN.1 wrapper alone
cannot fix it. No safe compatibility switch was demonstrated in these APIs.

## Safe routes and remaining evidence

1. Preserve compatibility: keep the five candidate packages quarantined and
   qualify an official fix or maintained verifier against both positives and
   all malformed/weak-key negatives. Other libraries are **unqualified**, not
   proven incapable. A historical implementation or current source search is
   insufficient acceptance evidence. No custom RSA recovery/relaxed DER fallback.
2. Prepare canonical-only migration for owner review: specify the breaking
   contract and public async/API migration, identify affected consumers, and
   reissue/re-sign affected artifacts through supported tooling. Rewriting PEM
   or outer algorithm bytes cannot repair the signed inner encoding. Migration
   requires actual artifact inventory and explicit service/device test scope.

The count of affected real historical certificates is **unknown**. Only
synthetic fixtures were inspected; no account, Keychain, real service or message
was accessed. Real inventory is a separate authorized task. Neither route is
automatically selected, and no security check is waived. Four remote PRs remain
blocked on mobile-test; private audit zero is not their CI result. Existing
production locks remain the rollback baseline. Independent Sonnet review of
the private candidate remains valid for its engineering scope; this standards
clarification does not expand its adoption verdict.
