# Isolated certificate candidate

Pinned @peculiar/x509 2.1.0 + reflect-metadata 0.2.2, installed with scripts disabled. Actual npm audit: zero vulnerabilities at experiment time. Full lock and executable fixture retained. Run fixture from the original build/forge-candidate location; its legacy oracle requires the ignored Metro consumer fixture. No production package changed.

PASS: RSA PKCS#10 creation, candidate self-verification, existing Expo PEM parsing and verification; tampered CSR signature rejection; exact Expo custom OID payload roundtrip; keyUsage and codeSigning critical=true and custom OID critical=false; existing Expo certificate publicKey/validity consumer access after PEM conversion; existing Expo manifest signing verified independently with Node crypto. Synthetic key material remained in memory and is absent from artifacts.

Limits: legacy object conversion/signing still uses forge as an interoperability oracle, so this is not forge removal. Certificate generation is asynchronous while Expo exports are synchronous. No issuer chain, development certificate issuance from CSR, malformed ASN.1 resource limits, adversarial corpus, native trust, Expo prebuild, or full app test completed. Zero candidate audit is not four PR CI success. Production adoption requires explicit parent adapters and review. No paid model audit or CI ran in this experiment.
