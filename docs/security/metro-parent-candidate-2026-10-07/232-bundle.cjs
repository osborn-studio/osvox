'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const modules=path.resolve('build/metro-parent-experiment/consumer/node_modules'),metro=require(path.join(modules,'metro')),mc=require(path.join(modules,'metro-config'));
(async()=>{const dir=fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(),'vox-synthetic-bundle-')));
try{fs.writeFileSync(path.join(dir,'package.json'),JSON.stringify({name:'vox-synthetic-bundle',private:true}));fs.writeFileSync(path.join(dir,'entry.js'),"const value = require('./value'); global.__VOX_SYNTHETIC_RESULT__ = value;\n");fs.writeFileSync(path.join(dir,'value.js'),'module.exports = 42;\n');
let config=await mc.getDefaultConfig(dir);config=mc.mergeConfig(config,{projectRoot:dir,watchFolders:[dir,modules],maxWorkers:1,cacheStores:[],resolver:{useWatchman:false,nodeModulesPaths:[modules]},reporter:{update(){}},serializer:{getPolyfills:()=>[],getModulesRunBeforeMainModule:()=>[]}});
console.log('FILEMAP_ROOTS',JSON.stringify(config.watchFolders));
const baseline=await metro.runBuild(config,{entry:path.join(dir,'entry.js'),platform:'ios',dev:false,minify:false,out:path.join(dir,'out.js')});

assert(fs.existsSync(path.join(dir,'out.js')));const bundle=fs.readFileSync(path.join(dir,'out.js'),'utf8');assert(bundle.includes('__VOX_SYNTHETIC_RESULT__'));assert(bundle.includes('42'));console.log('PASS real installed patched-parent Metro synthetic two-module iOS bundle');console.log('COVERAGE LIMIT: non-watching bundle has no watcher matcher instrumentation; actual patched watcher coverage is separate. Production unchanged.');
}finally{fs.rmSync(dir,{recursive:true,force:true});}})().catch(e=>{console.error(e);process.exitCode=1;});
