'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const modules=path.resolve('mobile/voxagent-companion/node_modules'),metro=require(path.join(modules,'metro')),mc=require(path.join(modules,'metro-config'));
(async()=>{const dir=fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(),'vox-synthetic-bundle-')));
try{fs.writeFileSync(path.join(dir,'package.json'),JSON.stringify({name:'vox-synthetic-bundle',private:true}));fs.writeFileSync(path.join(dir,'entry.js'),"const value = require('./value'); global.__VOX_SYNTHETIC_RESULT__ = value;\n");fs.writeFileSync(path.join(dir,'value.js'),'module.exports = 42;\n');
let config=await mc.getDefaultConfig(dir);config=mc.mergeConfig(config,{projectRoot:dir,watchFolders:[dir,modules],maxWorkers:1,cacheStores:[],resolver:{useWatchman:false,nodeModulesPaths:[modules]},reporter:{update(){}},serializer:{getPolyfills:()=>[],getModulesRunBeforeMainModule:()=>[]}});
console.log('FILEMAP_ROOTS',JSON.stringify(config.watchFolders));
const baseline=await metro.runBuild(config,{entry:path.join(dir,'entry.js'),platform:'ios',dev:false,minify:false,out:path.join(dir,'out.js')});
const mm=require(path.join(modules,'micromatch')),pm=require(path.join(modules,'picomatch')),saved=mm.some;let candidateCalls=0;
try{mm.some=(list,patterns,options)=>{candidateCalls++;return [].concat(patterns).some(p=>[].concat(list).some(pm(String(p),options)));};
const candidate=await metro.runBuild(config,{entry:path.join(dir,'entry.js'),platform:'ios',dev:false,minify:false,out:path.join(dir,'candidate.js')});assert.equal(candidate.code,baseline.code);console.log('PASS same-config baseline/candidate bundle code equality; candidate some calls',candidateCalls);
}finally{mm.some=saved;}
assert(fs.existsSync(path.join(dir,'out.js')));const bundle=fs.readFileSync(path.join(dir,'out.js'),'utf8');assert(bundle.includes('__VOX_SYNTHETIC_RESULT__'));assert(bundle.includes('42'));console.log('PASS real Metro baseline synthetic two-module iOS bundle');console.log('COVERAGE LIMIT: zero some calls means non-watching bundle does not cover candidate matcher; actual watcher test is separate. Production unchanged.');
}finally{fs.rmSync(dir,{recursive:true,force:true});}})().catch(e=>{console.error(e);process.exitCode=1;});
