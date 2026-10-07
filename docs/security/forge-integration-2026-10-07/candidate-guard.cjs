const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function verify(root,manifest,pinnedManifestHash,read=fs.readFileSync){
 const bytes=read(manifest);if(sha(bytes)!==pinnedManifestHash)throw new Error('manifest provenance mismatch');
 const m=JSON.parse(bytes),lockBytes=read(path.join(root,'package-lock.json'));const lock=JSON.parse(lockBytes);
 for(const k of Object.keys(lock.packages))if(/(?:^|\/)node_modules\/(braces|micromatch|node-forge)$/.test(k))throw new Error('legacy dependency regression');
 if(sha(lockBytes)!==m.lockSHA256)throw new Error('lock provenance mismatch');
 if(m.parents.length!==5)throw new Error('parent inventory mismatch');
 for(const p of m.parents){const installed=lock.packages[p.path];if(!installed||installed.version!==p.version||installed.resolved!==p.resolved||installed.integrity!==p.integrity)throw new Error('parent provenance mismatch');
  for(const [name,hash]of Object.entries(p.files)){const f=path.resolve(root,name);if(!f.startsWith(path.resolve(root)+path.sep))throw new Error('unsafe manifest path');if(sha(read(f))!==hash)throw new Error('parent source mismatch');}}
 return 'Legacy patch NOT_APPLICABLE only for this pinned isolated graph';
}
module.exports={verify,sha};
