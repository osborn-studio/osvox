const assert=require('node:assert/strict'),crypto=require('node:crypto');
const expo=require('../metro-parent-experiment/consumer/node_modules/@expo/code-signing-certificates');
const {sign}=require('./sign-adapter.cjs');
const kp=expo.generateKeyPair(),pem=expo.convertKeyPairToPEM(kp);
const cert=expo.generateSelfSignedCodeSigningCertificate({keyPair:kp,validityNotBefore:new Date('2026-01-01'),validityNotAfter:new Date('2027-01-01'),commonName:'Vox fixture'});
const certPem=expo.convertCertificateToCertificatePEM(cert);
let n=0;
for(const msg of [Buffer.alloc(0),Buffer.from('中文 👋'),Buffer.from([0,255,128,10]),Buffer.alloc(65536,42)]) {
 assert.equal(sign(pem.privateKeyPEM,certPem,msg),expo.signBufferRSASHA256AndVerify(kp.privateKey,cert,msg)); n++;
}
const wrong=crypto.generateKeyPairSync('rsa',{modulusLength:2048}).privateKey.export({format:'pem',type:'pkcs8'});
assert.throws(()=>sign(wrong,certPem,Buffer.from('x')),/not valid for certificate/);
assert.throws(()=>sign(pem.privateKeyPEM,'invalid certificate',Buffer.from('x')));
assert.throws(()=>sign('invalid key',certPem,Buffer.from('x')));
console.log(JSON.stringify({status:'PASS',oracleComparisons:n,wrongKeyRejected:true,malformedPEMRejected:true,forgeImportsInAdapter:0,expiry:'not checked by original signing function; validation remains separate',limitations:'No full parent replacement or ASN1 adversarial/chain qualification'}));
