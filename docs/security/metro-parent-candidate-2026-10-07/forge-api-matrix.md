# Remaining forge replacement boundary (2026-10-07)

Status: design/inventory evidence only; no production dependency replacement, no CI waiver, no paid audit or CI triggered.

Installed disposable consumer inventory: exactly two package manifests directly declare node-forge: @expo/code-signing-certificates 0.0.6 (^1.3.3) and expo/node_modules/@expo/cli 57.0.27 (^1.3.3). Installed @expo/devcert 1.2.1 has only debug and @expo/sudo-prompt dependencies; upgrading devcert cannot remove these two edges. Four final audit high entries are forge plus propagated parents, not four independent flaws.

## Required API matrix

| Existing consumer behavior | Candidate | Evidence and remaining gate |
| --- | --- | --- |
| RSA key generation and PEM public/private conversion | Node crypto KeyObject / generateKeyPairSync | Existing isolated signature test covers interoperability subset; forge object n/e and method compatibility is not established. |
| SHA-256 RSA manifest signing, Base64 and verification | Node crypto sign/verify | Isolated valid, tampered and wrong-message tests passed; production Expo return/error contract needs dedicated tests. |
| PEM certificate parse, public key, validity | Node X509Certificate | Official API and isolated self-signed interoperability cover subset; Expo expects certificate.publicKey and certificate.validity object shape, requiring explicit adapter. |
| Self-signed certificate creation, serial, subject and extensions | @peculiar/x509 X509CertificateGenerator | Officially documented, NOT executed here; async API conflicts with current synchronous Expo exports. |
| PKCS#10 creation, PEM parse, signature verification | @peculiar/x509 PKCS#10 APIs | Officially documented generation; exact Expo CSR parse/verify and RSA algorithm parameters NOT_RUN. Node X509 alone does not provide CSR generation. |
| Issue development certificate from CSR, custom Expo OID and critical extensions | @peculiar/x509 with ASN.1 extension adapter | NOT_RUN: preserve exact DER payload, OID, issuer, validity, serial and critical bits; do not drop extensions. |
| Chain and cached development certificate handling | Explicit compatibility layer | NOT_RUN: preserve expiry/offline cache behavior and trusted issuer policy. Matching PEM parse is not complete chain validation. |

Installed main.js uses pki key/certificate/CSR conversion, createCertificate/createCertificationRequest, random bytes, SHA-256 and Base64. CLI codesigning.js also directly consumes publicKey and validity.notBefore/notAfter, generates CSR synchronously and signs manifests. Replacing only import names is unsafe.

## Candidate dependencies and sources

Registry observation: @peculiar/x509 2.1.0 supports X.509/PKCS#10 and depends on maintained ASN.1 packages, tslib, tsyringe and pvtsutils. Its documented examples require a reflection polyfill and WebCrypto provider; generation returns promises. This is a candidate, not a security endorsement; isolated clean install and actual dependency audit remain required. selfsigned 5.5.0 depends on @peculiar/x509 and pkijs, but does not by itself establish the full Expo CSR/custom-OID contract.

Primary sources: [Peculiar x509 API/examples](https://github.com/PeculiarVentures/x509), [Node crypto X509Certificate](https://nodejs.org/api/crypto.html#class-x509certificate), [Expo certificate package source](https://github.com/expo/code-signing-certificates), [Expo CLI source](https://github.com/expo/expo/tree/main/packages/@expo/cli). Registry observations are time-bound; installed source inventory above is authoritative for this experiment.

## Finite next experiment

Install exact candidate and reflection dependency in a disposable private package; retain tarball integrity and audit JSON. Generate keys only in memory. Test CSR signature, PEM roundtrip, custom OID bytes and critical extensions against existing Expo implementation; test signature tamper and malformed CSR rejection. Record async/sync mismatch explicitly. Do not migrate production until parent adapter contract, license/provenance, ownership, rollback and full Expo checks are reviewed. No private key material may enter artifacts or logs.
