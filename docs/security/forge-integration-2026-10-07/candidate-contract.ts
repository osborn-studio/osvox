import * as c from '@expo/code-signing-certificates';
const keys=c.generateKeyPair();
const csr:Promise<import('@peculiar/x509').Pkcs10CertificateRequest>=c.generateCSR(keys,'fixture');
// @ts-expect-error async generation must not be mistaken for synchronous CSR
const bad:import('@peculiar/x509').Pkcs10CertificateRequest=c.generateCSR(keys,'fixture');
void csr;void bad;
