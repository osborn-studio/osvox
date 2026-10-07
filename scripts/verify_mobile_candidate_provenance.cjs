'use strict';
const path=require('node:path');
const {verify}=require('../security/mobile-candidate/provenance.cjs');
const flag=process.argv.indexOf('--app-root');
if(flag<0||!process.argv[flag+1])throw new Error('Explicit isolated --app-root required; production adoption is not authorized');
console.log(verify(path.resolve(process.argv[flag+1]),path.resolve(__dirname,'../security/mobile-candidate/frozen-manifest.json'),'1a2d633bd44598e26306fcfc8ce3fd3eec1bb254bb97ddfea6248d1022fbdb6b'));
