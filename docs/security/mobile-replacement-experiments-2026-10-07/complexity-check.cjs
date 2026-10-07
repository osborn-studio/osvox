'use strict';
const {spawnSync}=require('node:child_process'),path=require('node:path'),assert=require('node:assert/strict');
const pm=path.resolve('mobile/voxagent-companion/node_modules/picomatch');
const cases=[['huge-range','file{1..1000000000}.txt','file999999999.txt'],['nested64','{'.repeat(64)+'a,b'+'}'.repeat(64),'a'],['alternatives',Array(400).fill('{a,b}').join(''),'c'.repeat(400)],['extglob','*('.repeat(40)+'a'+')'.repeat(40),'b'.repeat(500)]];
for(const [name,pattern,input] of cases){const source=`const pm=require(${JSON.stringify(pm)});let result;try{result={status:'RETURNED',match:pm(${JSON.stringify(pattern)})(${JSON.stringify(input)})}}catch(e){result={status:'THREW',type:e.name}}console.log(JSON.stringify(result));`;
 const p=spawnSync(process.execPath,['--max-old-space-size=64','-e',source],{encoding:'utf8',timeout:2000,maxBuffer:2048});
 assert(!p.error,`${name} child timeout/error`);assert.equal(p.status,0,`${name} child crash`);const d=JSON.parse(p.stdout);console.log(JSON.stringify({name,...d}));
}
console.log('PASS four bounded child complexity probes, not exhaustive ReDoS/range semantic equivalence; no expansion performed');
