import { X509Certificate as NativeCertificate } from 'node:crypto';
import { X509Certificate as ParsedCertificate } from '@peculiar/x509';
import { KeyObject } from 'node:crypto';
import { Pkcs10CertificateRequest } from '@peculiar/x509';
export declare const expoProjectInformationOID: string;
export interface KeyPair { privateKey: KeyObject; publicKey: KeyObject; }
export interface Certificate { pem: string; native: NativeCertificate; parsed: ParsedCertificate; publicKey: KeyObject; validity: {notBefore: Date;notAfter: Date}; subject: {getField(name: string): {value: string}|null}; verify(issuer: Certificate): boolean; getExtension(name: string|{id:string}): {id:string;critical:boolean;value:string;digitalSignature:boolean;codeSigning:boolean}|null; }
export declare function generateKeyPair(): KeyPair;
export declare function convertKeyPairToPEM(keyPair: KeyPair): {privateKeyPEM:string;publicKeyPEM:string};
export declare function convertKeyPairPEMToKeyPair(pem: {privateKeyPEM:string;publicKeyPEM:string}): KeyPair;
export declare function convertPrivateKeyPEMToPrivateKey(pem:string):KeyObject;
export declare function convertPublicKeyPEMToPublicKey(pem:string):KeyObject;
export declare function convertCertificatePEMToCertificate(pem:string):Certificate;
export declare function convertCertificateToCertificatePEM(cert:Certificate):string;
export declare function generateCSR(keys:KeyPair,name:string):Promise<Pkcs10CertificateRequest>;
export declare function convertCSRToCSRPEM(csr:Pkcs10CertificateRequest):string;
export declare function convertCSRPEMToCSR(pem:string):Pkcs10CertificateRequest;
export declare function generateSelfSignedCodeSigningCertificate(p:{keyPair:KeyPair;commonName:string;validityNotBefore:Date;validityNotAfter:Date}):Promise<Certificate>;
export declare function validateSelfSignedCertificate(c:Certificate,k:KeyPair):void;
export declare function signBufferRSASHA256AndVerify(k:KeyObject,c:Certificate,data:Buffer):string;
export declare function generateDevelopmentCertificateFromCSR(k:KeyObject,c:Certificate,csr:Pkcs10CertificateRequest,appId:string,scopeKey:string):Promise<Certificate>;
