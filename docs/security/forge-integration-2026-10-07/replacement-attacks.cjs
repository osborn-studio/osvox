const assert=require('node:assert/strict'),crypto=require('node:crypto'),{createRequire}=require('node:module'),path=require('node:path');
const req=createRequire(path.resolve(__dirname,'app/mobile/voxagent-companion/package.json'));
const match=req('picomatch');
const deep='{'.repeat(4900)+'x'+'}'.repeat(4900);
let matcher=[];for(const pattern of [deep,'('.repeat(4900)+'x'+')'.repeat(4900),'{'.repeat(4900)+'x']){try{matcher.push({result:match(pattern)('src/x.ts')})}catch(e){matcher.push({error:e.name,message:e.message})}}
const keys=crypto.generateKeyPairSync('rsa',{modulusLength:1024}),message=Buffer.from('Vox dependency regression synthetic text'),digest=crypto.createHash('sha256').update(message).digest();
const tlv=(tag,b)=>Buffer.concat([Buffer.from([tag,b.length]),b]);
function signature(parameters,extra){const oid=Buffer.from('0609608648016503040201','hex');const alg=tlv(48,Buffer.concat([oid,parameters?Buffer.from('0500','hex'):Buffer.alloc(0),extra?tlv(4,Buffer.from('unexpected')):Buffer.alloc(0)]));const der=tlv(48,Buffer.concat([alg,tlv(4,digest)]));const block=Buffer.concat([Buffer.from([0,1]),Buffer.alloc(128-der.length-3,255),Buffer.from([0]),der]);return crypto.privateEncrypt({key:keys.privateKey,padding:crypto.constants.RSA_NO_PADDING},block)}
const rsa=[];for(const parameters of [true,false]){const valid=crypto.verify('sha256',message,keys.publicKey,signature(parameters,false));const extra=crypto.verify('sha256',message,keys.publicKey,signature(parameters,true));assert.equal(extra,false);rsa.push({parameters,valid,extraRejected:!extra})}
assert.equal(crypto.verify('sha256',Buffer.from('wrong'),keys.publicKey,signature(true,false)),false);
console.log(JSON.stringify({matcher,rsa,scope:'actual resolved matcher and Node verifier; not whole security chain pass'}));
