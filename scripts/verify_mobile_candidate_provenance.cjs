'use strict';
const path=require('node:path');
const {verify}=require('../security/mobile-candidate/provenance.cjs');
const flag=process.argv.indexOf('--app-root');
if(flag<0||!process.argv[flag+1])throw new Error('Explicit isolated --app-root required; production adoption is not authorized');
console.log(verify(require('node:fs').realpathSync(process.argv[flag+1]),path.resolve(__dirname,'../security/mobile-candidate/frozen-manifest.json'),'6910120b7ef430d07b4ef580cf8d46c1575e62c40f6d3cd190f5ac1f15299e46'));
