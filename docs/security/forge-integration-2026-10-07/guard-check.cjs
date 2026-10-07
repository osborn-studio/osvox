const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),{verify,sha}=require('./candidate-guard.cjs');
const root=path.resolve(__dirname,'app/mobile/voxagent-companion'),manifest=path.resolve(__dirname,'guard-manifest.json'),hash=sha(fs.readFileSync(manifest));
console.log(verify(root,manifest,hash));let count=0;
assert.throws(()=>verify(root,manifest,'0'.repeat(64)),/provenance/);count++;
const lockPath=path.join(root,'package-lock.json');
for(const name of ['braces','micromatch','node-forge']){const lock=JSON.parse(fs.readFileSync(lockPath));lock.packages['node_modules/'+name]={version:'unsafe'};assert.throws(()=>verify(root,manifest,hash,f=>f===lockPath?Buffer.from(JSON.stringify(lock)):fs.readFileSync(f)),/regression/);count++;}
const m=JSON.parse(fs.readFileSync(manifest)),file=path.resolve(root,Object.keys(m.parents[0].files)[0]);assert.throws(()=>verify(root,manifest,hash,f=>f===file?Buffer.from('unapplied adapter or drift'):fs.readFileSync(f)),/source mismatch/);count++;
const lock=JSON.parse(fs.readFileSync(lockPath));lock.packages[m.parents[0].path].version='999';assert.throws(()=>verify(root,manifest,hash,f=>f===lockPath?Buffer.from(JSON.stringify(lock)):fs.readFileSync(f)),/provenance/);count++;
console.log(JSON.stringify({status:'PASS',negativeCases:count,scope:'isolated gate only; original production regression unchanged'}));
