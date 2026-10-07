const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{verify,sha}=require('./candidate-guard.cjs');
const root=path.resolve(__dirname,'app/mobile/voxagent-companion'),manifest=path.resolve(__dirname,'guard-manifest.json'),hash=sha(fs.readFileSync(manifest)),m=JSON.parse(fs.readFileSync(manifest)),base=path.resolve(root,m.parents[0].path),extra=path.join(base,'__owned_gate_probe__'),source=path.resolve(root,Object.keys(m.parents[0].files)[0]);
let count=0;console.log(verify(root,manifest,hash));
for(const kind of ['extra','symlink','hardlink']){try{if(kind==='extra')fs.writeFileSync(extra,'fixture');if(kind==='symlink')fs.symlinkSync(source,extra);if(kind==='hardlink')fs.linkSync(source,extra);assert.throws(()=>verify(root,manifest,hash),/parent file/);count++;}finally{fs.unlinkSync(extra)}}
console.log(JSON.stringify({status:'PASS',filesystemNegativeCases:count,cleanup:'owned probes removed'}));
