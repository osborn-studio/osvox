'use strict';
// Isolated candidate only. Execute every stage; compatibility failure never means success.
const path=require('node:path'),fs=require('node:fs'),{spawnSync}=require('node:child_process');
const flag=process.argv.indexOf('--app-root');if(flag<0||!process.argv[flag+1])throw Error('Explicit isolated --app-root required');
const root=path.resolve(process.argv[flag+1]),repo=path.resolve(__dirname,'..');
if(!fs.realpathSync(root).startsWith(fs.realpathSync(path.join(repo,'build'))+path.sep))throw Error('Candidate safety only allowed in owned build fixtures');
const stages=[['provenance',[path.join(__dirname,'verify_mobile_candidate_provenance.cjs'),'--app-root',root]],['attacks',[path.join(__dirname,'verify_mobile_candidate_attacks.cjs'),'--app-root',root]],...['verify_mobile_patch_installer.cjs','verify_mobile_xcode_uuid.cjs','verify_mobile_prebuild_parity_tests.cjs'].map(name=>[name,[path.resolve(root,'../../scripts',name)]])];
let failed=false,compatibility=false;const results=[];
for(const [name,args]of stages){const run=spawnSync(process.execPath,args,{cwd:root,encoding:'utf8',timeout:30000,maxBuffer:2*1024*1024});process.stdout.write(run.stdout||'');process.stderr.write(run.stderr||'');results.push({name,status:run.status,error:run.error?.message});if(name==='attacks'&&run.status===2)compatibility=true;else if(run.status!==0)failed=true;}
console.log(JSON.stringify({results,attackRegression:failed,unresolvedCompatibility:compatibility}));process.exitCode=failed?1:compatibility?2:0;
