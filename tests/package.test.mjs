import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,readdir,readFile,rm} from 'node:fs/promises';
import path from 'node:path';
import {tmpdir} from 'node:os';
import {packagePublic,files} from '../package-public.mjs';
test('public package is an exact allowlist and contains no private runtime payloads',async()=>{const tmp=await mkdtemp(path.join(tmpdir(),'atelier-public-'));try{const dest=path.join(tmp,'public');const proof=await packagePublic(dest);async function walk(dir,prefix=''){const out=[];for(const item of await readdir(dir,{withFileTypes:true})){const rel=prefix+item.name;if(item.isDirectory())out.push(...await walk(path.join(dir,item.name),rel+'/'));else out.push(rel);}return out;}assert.deepEqual((await walk(dest)).sort(),[...files,'.nojekyll'].sort());assert.equal(Object.keys(proof.files).length,8);const data=JSON.parse(await readFile(path.join(dest,'data/library.json'),'utf8'));assert.equal(data.agents.length,108);assert.equal(data.skills.length,132);for(const bad of ['memory','sessions','facts','experiences','user','events','runId'])assert.ok(!Object.hasOwn(data,bad),bad);await assert.rejects(packagePublic(dest),/EEXIST/);}finally{await rm(tmp,{recursive:true,force:true});}});
