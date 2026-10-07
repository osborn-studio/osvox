'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{spawnSync}=require('node:child_process');
const at=process.argv.indexOf('--fixture-root');if(at<0)throw Error('Explicit owned --fixture-root required');
const repo=path.resolve(__dirname,'..'),root=fs.realpathSync(process.argv[at+1]);
if(!root.startsWith(fs.realpathSync(path.join(repo,'build'))+path.sep))throw Error('Owned build fixture required');
const entry=path.join(root,'scripts/verify_mobile_delivery_install.cjs');
const run=args=>spawnSync(process.execPath,[entry,...args],{encoding:'utf8',timeout:30000});
const args=['--contract','vox-canonical-signature-v1'];assert.equal(run(args).status,0);
for(const invalid of [[],['--contract','historical-forge'],[...args,'--skip']]){const r=run(invalid);assert.equal(r.status,1);assert.match(r.stderr,/Explicit reviewed canonical contract required/);}
let rejected=3;
for(const [rel,pattern]of [
 ['security/mobile-candidate/provenance.cjs',/module pin mismatch/],
 ['security/mobile-candidate/canonical-contract.json',/contract pin mismatch/],
 ['mobile/voxagent-companion/package.json',/package contract mismatch/],
 ['security/mobile-candidate/frozen-manifest.json',/manifest provenance mismatch/],
 ['mobile/voxagent-companion/package-lock.json',/lock provenance mismatch/],
 ['mobile/voxagent-companion/node_modules/@expo/code-signing-certificates/build/main.js',/parent source mismatch/],
]){const file=path.join(root,rel),original=fs.readFileSync(file);try{fs.appendFileSync(file,'\n');const r=run(args);assert.equal(r.status,1,rel);assert.match(r.stderr,pattern,rel);rejected++;}finally{fs.writeFileSync(file,original);}assert.equal(run(args).status,0,'restored baseline');}
console.log(JSON.stringify({actualInstallerBaseline:true,rejectedVectors:rejected,restoredBaseline:true,scope:'owned synthetic fixture only; no external calls'}));
