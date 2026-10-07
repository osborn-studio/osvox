'use strict';
const path=require('node:path');
const {verify}=require('../security/mobile-candidate/provenance.cjs');
const flag=process.argv.indexOf('--app-root');
if(flag<0||!process.argv[flag+1])throw new Error('Explicit isolated --app-root required; production adoption is not authorized');
console.log(verify(path.resolve(process.argv[flag+1]),path.resolve(__dirname,'../security/mobile-candidate/frozen-manifest.json'),'4dbf8afcd9c41f538b575a0f80aff283e9fcf209d478ef4a5eaaf73c78ff6ba1'));
