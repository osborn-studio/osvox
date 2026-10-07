'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),{createRequire}=require('node:module');
const root=path.resolve('mobile/voxagent-companion/node_modules');
const sources=['metro-file-map/src/watchers/common.js','@expo/metro-file-map/build/watchers/common.js','@expo/metro/node_modules/metro-file-map/src/watchers/common.js'];
const patterns=[[],['**/*'],['**/*.js'],['**/*.{js,ts}'],['{src,lib}/**'],['file{1..3}.txt'],['src/**/!(*.test).js'],['!(vendor)/**'],['!**/*.test.js'],['**/*.js','!**/*.test.js'],['[ab]*.js'],['file?.txt'],['src/**'],['literal{'],['{a,{b,c}}.js']];
const files=['a.js','b.ts','.hidden.js','src/a.js','src/.hidden.js','src/a.test.js','src/sub/a.ts','lib/a.js','vendor/a.js','file1.txt','file2.txt','file4.txt','a/b.js','literal{','b.js','c.js','a\\b.js',''];
let checks=0;
const candidateRoot=path.resolve("build/metro-parent-experiment/consumer/node_modules");
for(const rel of sources){
 const file=path.join(root,rel),req=createRequire(file),pm=req('picomatch');
 const candidate={some:(list,globs,options)=>[].concat(globs).some(pattern=>[].concat(list).some(pm(String(pattern),options)))};
 const module={exports:{}};
 const candidateRel=rel==='metro-file-map/src/watchers/common.js'?'metro/node_modules/metro-file-map/src/watchers/common.js':rel==='@expo/metro/node_modules/metro-file-map/src/watchers/common.js'?'metro-file-map/src/watchers/common.js':rel;
 module.exports=require(path.join(candidateRoot,candidateRel));
 const oracle=req(file).includedByGlob;
 for(const globs of patterns)for(const f of files)for(const dot of [false,true])for(const type of ['f','d','l']){
 assert.equal(module.exports.includedByGlob(type,globs,dot,f),oracle(type,globs,dot,f),JSON.stringify({rel,globs,f,dot,type}));checks++;
 }
 console.log('PASS watcher oracle',rel);
}
console.log('PASS',checks,'synthetic watcher comparisons; no production dependency replacement or bundle/device claim');
