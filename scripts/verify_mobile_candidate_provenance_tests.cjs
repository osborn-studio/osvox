'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {verify,sha}=require('../security/mobile-candidate/provenance.cjs');
const idx=process.argv.indexOf('--app-root');if(idx<0)throw new Error('Explicit isolated app root required');
const repo=path.resolve(__dirname,'..'),root=path.resolve(process.argv[idx+1]);
if(!root.startsWith(path.join(repo,'build')+path.sep))throw new Error('Mutation probes allowed only in repository build fixtures');
const manifest=path.join(repo,'security/mobile-candidate/frozen-manifest.json'),hash=sha(fs.readFileSync(manifest)),m=JSON.parse(fs.readFileSync(manifest));
const run=read=>verify(root,manifest,hash,read);run();let count=0;
assert.throws(()=>verify(root,manifest,'0'.repeat(64)),/provenance/);count++;
const lockPath=path.join(root,'package-lock.json');
for(const name of ['braces','micromatch','node-forge']){const lock=JSON.parse(fs.readFileSync(lockPath));lock.packages['node_modules/'+name]={version:'unsafe'};assert.throws(()=>run(f=>f===lockPath?Buffer.from(JSON.stringify(lock)):fs.readFileSync(f)),/regression/);count++;}
const source=path.resolve(root,Object.keys(m.parents[0].files)[0]);assert.throws(()=>run(f=>f===source?Buffer.from('unapplied or drift'):fs.readFileSync(f)),/source mismatch/);count++;
const lock=JSON.parse(fs.readFileSync(lockPath));lock.packages[m.parents[0].path].version='999';assert.throws(()=>run(f=>f===lockPath?Buffer.from(JSON.stringify(lock)):fs.readFileSync(f)),/provenance/);count++;
const nonce=require('node:crypto').randomUUID();const extra=path.join(root,m.parents[0].path,'__owned_candidate_probe__'+nonce);
for(const kind of ['extra','symlink','hardlink']){try{if(kind==='extra')fs.writeFileSync(extra,'fixture',{flag:'wx'});if(kind==='symlink')fs.symlinkSync(source,extra);if(kind==='hardlink')fs.linkSync(source,extra);assert.throws(()=>run(),/parent file/);count++;}finally{fs.unlinkSync(extra)}}
for(const name of ['node-forge','@expo/cli']){const dir=path.join(root,'node_modules/__owned_candidate_probe__'+nonce);fs.mkdirSync(dir);try{fs.writeFileSync(path.join(dir,'package.json'),JSON.stringify({name,version:'unsafe'}));assert.throws(()=>run(),/regression|inventory mismatch/);count++;}finally{fs.rmSync(dir,{recursive:true})}}
run();console.log(`${count} candidate provenance negative cases and unchanged baseline passed`);
