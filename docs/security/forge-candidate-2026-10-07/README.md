# Isolated certificate candidate

Pinned @peculiar/x509 2.1.0 + reflect-metadata 0.2.2, installed with scripts disabled. Actual npm audit: zero vulnerabilities at experiment time. Full lock and executable fixture retained. Run fixture from the original build/forge-candidate location; its legacy oracle requires the ignored Metro consumer fixture. No production package changed.

PASS: RSA PKCS#10 creation, candidate self-verification, existing Expo PEM parsing and verification; tampered CSR signature rejection; exact Expo custom OID payload roundtrip; keyUsage and codeSigning critical=true and custom OID critical=false; existing Expo certificate publicKey/validity consumer access after PEM conversion; existing Expo manifest signing verified independently with Node crypto. Synthetic key material remained in memory and is absent from artifacts.

Limits: legacy object conversion/signing still uses forge as an interoperability oracle, so this is not forge removal. Certificate generation is asynchronous while Expo exports are synchronous. No issuer chain, development certificate issuance from CSR, malformed ASN.1 resource limits, adversarial corpus, native trust, Expo prebuild, or full app test completed. Zero candidate audit is not four PR CI success. Production adoption requires explicit parent adapters and review. No paid model audit or CI ran in this experiment.

## Synchronous signing adapter experiment

Node-only adapter has no forge imports; four deterministic PKCS#1 SHA-256 signatures exactly match existing Expo for empty, UTF-8, binary and 64 KiB messages. Wrong key and malformed PEM reject. Test initially passed an incorrect positional fixture argument; corrected to actual exported object contract before the passing run. Adapter does not introduce expiry validation into signing because original sign function does not perform it; certificate validation must remain a separate preserved contract.

Additional direct CLI consumer found: run/ios/codeSigning/Security.js imports forge to parse Apple certificate subject CN/O/OU via subject.getField. This path must be replaced and tested too; removing only the signing package leaves forge installed. CSR generation at codesigning.js:370–373 is synchronous inside an async enclosing function, so introducing awaited generation there is a bounded caller change; signManifestString remains synchronous and can use Node crypto. All library exports and non-CLI downstream consumers still require inventory before changing public contracts. Full chain/expiry/ASN.1 adversarial coverage and complete installed application audit remain open. No production fork adoption, push or paid audit performed.

## Apple subject parser differential

Four synthetic certificates cover complete CN/O/OU, comma/plus in organization, UTF-8 subject, missing attributes and repeated CN. Candidate uses synchronous Peculiar subjectName parsing plus Node X509 validity/signature API. First-value/undefined behavior matches actual Expo subject.getField consumer. Exact validity timestamps match forge. Unknown critical extension bytes and critical flag survive parsing; three malformed samples reject within a 10s process bound and 64MiB Node heap bound (heap bound is not total resident memory). No user certificate or Keychain access occurred.

Node X509 alone provides a textual subject, not the old subject.getField object API. Parsing that text by delimiters would lose escaping/repeated attributes, so candidate explicitly uses ASN.1 Name parsing instead. This adds a maintained parser dependency and requires full dependency/contract review.

This test verifies signatures, NOT trusted chain construction. It preserves unknown critical extensions, NOT acceptance for trust; a future validation adapter must fail closed on unsupported critical extension policies. Expired/not-yet-valid and full issuer chain, keyUsage/EKU policy and adversarial ASN.1 resource corpus remain unqualified. The illustrative non-self-issued certificate uses the same synthetic key: it is not an independent issuer-chain test. This evidence cannot authorize production dependency replacement.
