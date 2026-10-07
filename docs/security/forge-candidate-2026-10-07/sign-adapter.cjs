const crypto=require('node:crypto');
function sign(privatePem, certificatePem, data) {
 const key=crypto.createPrivateKey(privatePem),cert=new crypto.X509Certificate(certificatePem);
 if(key.asymmetricKeyType!=='rsa'||cert.publicKey.asymmetricKeyType!=='rsa') throw new Error('RSA key required');
 const signature=crypto.sign('sha256',data,{key,padding:crypto.constants.RSA_PKCS1_PADDING});
 if(!crypto.verify('sha256',data,{key:cert.publicKey,padding:crypto.constants.RSA_PKCS1_PADDING},signature)) throw new Error('Signature generated with private key not valid for certificate');
 return signature.toString('base64');
}
module.exports={sign};
