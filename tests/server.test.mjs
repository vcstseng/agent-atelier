import {test,before,after} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,rm,readFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {createServer} from '../server.mjs';
let server,url,state;
before(async()=>{state=await mkdtemp(path.join(tmpdir(),'atelier-test-'));process.env.ATELIER_STATE_ROOT=state;server=createServer();await new Promise(r=>server.listen(0,'127.0.0.1',r));url=`http://127.0.0.1:${server.address().port}`;});
after(async()=>{await new Promise(r=>server.close(r));await rm(state,{recursive:true,force:true});delete process.env.ATELIER_STATE_ROOT;});
async function api(action,data={},extra={}){const r=await fetch(`${url}/api/${action}`,{method:'POST',headers:{'Content-Type':'application/json','X-Atelier-Local':'1',...extra},body:JSON.stringify(data)});return {status:r.status,data:await r.json()};}
test('stale abort is rejected without cancelling a later run',async()=>{
 const p=(await api('prepare',{agent:'seneca',skills:[],message:'old'})).data;
 await api('abort',{session:p.sessionId,runId:p.runId});
 const q=(await api('prepare',{agent:'seneca',skills:[],session:p.sessionId,message:'new'})).data;
 assert.equal((await api('abort',{session:p.sessionId,runId:p.runId})).status,400);
 assert.equal((await api('commit',{session:q.sessionId,runId:q.runId,reply:'correct'})).status,200);
});
test('API requires explicit sources, supports supplementing one source, and rejects duplicate evidence',async()=>{
 const refs=[];
 for(let i=0;i<2;i++){
  const p=(await api('prepare',{agent:'zhuangzi',skills:[],message:'source'+i})).data;
  const c=(await api('commit',{session:p.sessionId,runId:p.runId,reply:'actual synthetic answer'})).data;
  await api('feedback',{session:p.sessionId,turn:c.turnId,helpful:true});refs.push({session:p.sessionId,turn:c.turnId});
 }
 assert.equal((await api('experience',{agent:'zhuangzi',content:'arbitrary unsupported method'})).status,400);
 const e=(await api('experience',{agent:'zhuangzi',content:'supported method',refs:[refs[0],refs[0]],sourcesReviewed:true})).data;
 assert.equal((await api('promote',{id:e.id})).status,400);
 assert.equal((await api('revise-evidence',{id:e.id,refs,sourcesReviewed:false})).status,200);
 assert.equal((await api('promote',{id:e.id})).status,400);
 await api('revise-evidence',{id:e.id,refs,sourcesReviewed:true});
 assert.equal((await api('promote',{id:e.id})).status,200);
 assert.equal((await api('sources',{agent:'zhuangzi'})).data.length,2);
});
test('correction and deletion really remove old text from resumed prompts and invalidate pending responses',async()=>{
 const f=(await api('remember',{content:'OLD_ONLY_MARKER',confirmed:true})).data;
 const p=(await api('prepare',{agent:'seneca',skills:[],message:'history'})).data;
 await api('commit',{session:p.sessionId,runId:p.runId,reply:'OLD_ONLY_MARKER echoed'});
 const pending=(await api('prepare',{agent:'seneca',skills:[],message:'pending'})).data;
 await api('remember',{id:f.id,content:'NEW_ONLY_MARKER',confirmed:true});
 assert.equal((await api('session',{session:p.sessionId})).data.turns.length,0);
 assert.equal((await api('commit',{session:pending.sessionId,runId:pending.runId,reply:'stale'})).status,400);
 const q=(await api('prepare',{agent:'seneca',skills:[],message:'after correction'})).data;
 assert.ok(!JSON.stringify(q).includes('OLD_ONLY_MARKER'));assert.ok(JSON.stringify(q).includes('NEW_ONLY_MARKER'));
 await api('forget',{id:f.id});
 const r=(await api('prepare',{agent:'seneca',skills:[],message:'after deletion'})).data;
 assert.ok(!JSON.stringify(r).includes('ONLY_MARKER'));
 await api('abort',{session:r.sessionId,runId:r.runId});
});
test('static allowlist never serves private state or source; API rejects cross-site calls',async()=>{for(const file of ['/.local-state/users/local-owner/state.json','/runtime/engine.py','/server.mjs','/.git/config','/README.md','/data/../server.mjs'])assert.equal((await fetch(url+file)).status,404);assert.equal((await api('inspect',{}, {Origin:'https://untrusted.example'})).status,403);assert.equal((await api('status',{}, {'X-Atelier-Local':''})).status,403);assert.equal((await fetch(url+'/api/inspect')).status,405);const r=await fetch(url+'/');assert.equal(r.status,200);assert.match(r.headers.get('content-security-policy'),/frame-ancestors 'none'/);});
test('local bridge completes a real persisted turn, refuses duplicate commit, and resumes history',async()=>{assert.equal((await api('status')).data.mode,'local-bridge');const p=await api('prepare',{agent:'seneca',skills:['recovery-plan'],message:'SYNTHETIC:想休息一下'});assert.equal(p.status,200);assert.equal(p.data.agent,'seneca');const content='<script>window.__injected=true</script> 這是測試回覆';const c=await api('commit',{session:p.data.sessionId,runId:p.data.runId,reply:content});assert.equal(c.status,200);assert.equal(c.data.reply,content);assert.equal((await api('commit',{session:p.data.sessionId,runId:p.data.runId,reply:'duplicate'})).status,400);const s=await api('session',{session:p.data.sessionId});assert.equal(s.data.turns.length,1);assert.equal(s.data.turns[0].reply,content);assert.equal((await api('prepare',{agent:'not-real',skills:[],message:'x'})).status,400);});
test('memory is opt-in; correction/deletion purge old context; public data stays unchanged',async()=>{const before=await readFile(new URL('../data/library.json',import.meta.url),'utf8');assert.equal((await api('remember',{content:'PRIVATE_MARKER'})).status,400);const f=await api('remember',{content:'PRIVATE_MARKER',confirmed:true});assert.equal(f.status,200);let p=await api('prepare',{agent:'seneca',skills:[],message:'x'});assert.ok(JSON.stringify(p.data).includes('PRIVATE_MARKER'));await api('abort',{session:p.data.sessionId,runId:p.data.runId});assert.equal((await api('remember',{id:f.data.id,content:'UPDATED_PRIVATE_MARKER',confirmed:true})).status,200);assert.equal((await api('forget',{id:f.data.id})).data.deleted,true);assert.equal((await api('inspect')).data.facts.length,0);const after=await readFile(new URL('../data/library.json',import.meta.url),'utf8');assert.equal(before,after);assert.ok(!after.includes('PRIVATE_MARKER'));});
test('experience promotion needs distinct explicit feedback; confirmed method can be recalled and retracted',async()=>{const refs=[];for(let i=0;i<2;i++){const p=(await api('prepare',{agent:'seneca',skills:['recovery-plan'],message:'合成測試'+i})).data;const c=(await api('commit',{session:p.sessionId,runId:p.runId,reply:'一個可用建議'})).data;await api('feedback',{session:p.sessionId,turn:c.turnId,helpful:true});refs.push({session:p.sessionId,turn:c.turnId});}const e=await api('experience',{agent:'seneca',content:'TEST_METHOD:先給一個建議',refs,sourcesReviewed:true});assert.equal(e.status,200);assert.equal(e.data.status,'candidate');assert.equal((await api('promote',{id:e.data.id})).data.status,'confirmed');const p=(await api('prepare',{agent:'seneca',skills:['recovery-plan'],message:'新對話'})).data;assert.ok(p.memoryUsed.some(x=>x.kind==='experience'));await api('abort',{session:p.sessionId,runId:p.runId});assert.equal((await api('retract',{id:e.data.id})).data.retracted,true);const next=(await api('prepare',{agent:'seneca',skills:[],message:'撤回後'})).data;assert.ok(!next.memoryUsed.some(x=>x.kind==='experience'));await api('abort',{session:next.sessionId,runId:next.runId});});
