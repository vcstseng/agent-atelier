"""Loopback-only web adapter. Uses public definitions and a separate private local store."""
from pathlib import Path
import hashlib,importlib.util,json,os,shutil,sys
sys.stdin.reconfigure(encoding='utf-8');sys.stdout.reconfigure(encoding='utf-8')
WEB=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,s):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
def bundle():
 data=(WEB/'data/library.json').read_bytes();key=hashlib.sha256(data).hexdigest();root=WEB/'.local-library'/key
 if (root/'ready.json').exists():return root
 lib=json.loads(data)
 def safe(rel):
  dest=(root/rel).resolve()
  if not dest.is_relative_to(root.resolve()):raise ValueError('Unsafe public definition path')
  return dest
 for a in lib['agents']:
  write(safe(a['agentPath']),a['systemPrompt'])
  loop=a.get('operatingLoop')
  if loop and not loop.get('inCore'):write(safe(loop['instructionPath']),'# Operating loop\n\n'+loop['instruction']+'\n')
 for r in lib['skills']+lib['support']+lib['aliases']:
  body=r.get('instruction','')
  if r.get('origin')=='project-original':body='# '+r['name']+'\n\n'+body
  write(safe(r['skillPath']),'---\nname: '+r['slug']+'\ndescription: '+json.dumps(r.get('description',''),ensure_ascii=False)+'\n---\n\n'+body+'\n')
 write(root/'agents/catalog.json',json.dumps({'count':len(lib['agents']),'agents':lib['agents']},ensure_ascii=False))
 write(root/'skills/catalog.json',json.dumps({'count':len(lib['skills']),'skills':lib['skills'],'supportSkills':lib['support'],'aliases':lib['aliases']},ensure_ascii=False))
 write(root/'skills/POOL.md',lib['rules'])
 write(root/'scripts/compose_agent.py',(WEB/'runtime/composer.py').read_text(encoding='utf-8'))
 write(root/'ready.json',json.dumps({'publicDataHash':key}));return root
def main():
 request=json.load(sys.stdin);action=request['action'];d=request.get('data',{})
 lib=bundle()
 spec=importlib.util.spec_from_file_location('engine',WEB/'runtime/engine.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.ROOT=lib
 store=m.Store(Path(os.environ.get('ATELIER_STATE_ROOT',str(WEB/'.local-state'))),'local-owner')
 if action=='status':return {'mode':'local-bridge','userScope':'this computer owner','version':'0.2.2-work','automaticModelCalls':False}
 if action=='inspect':
  s=store.load();return {'facts':list(s['facts'].values()),'experiences':list(s['experiences'].values()),'sessions':[{'id':x['id'],'agent':x['agent'],'turnCount':len(x['turns']),'pending':bool(x['pending'])} for x in s['sessions'].values()]}
 if action=='session':
  s=store.load()['sessions'].get(d['session'])
  if not s:raise ValueError('Unknown session')
  return s
 if action=='prepare':return store.prepare(d['agent'],d['skills'],d['message'],d.get('session'))
 if action=='commit':return store.commit(d['session'],{'runId':d['runId'],'reply':d['reply'],'adapter':'manual-browser-bridge','model':'UNKNOWN','inputTokens':None,'outputTokens':None})
 if action=='abort':return store.abort(d['session'])
 if action=='remember':return store.remember(d['content'],d.get('confirmed') is True,d.get('sensitive') is True,d.get('permission') is True,d.get('id'))
 if action=='forget':return store.forget(d['id'])
 if action=='feedback':return store.feedback(d['session'],d['turn'],'User explicitly selected '+('helpful' if d.get('helpful') is True else 'not helpful'),d.get('helpful') is True)
 if action=='experience':
  refs=[]
  for s in store.load()['sessions'].values():
   if s['agent']==d['agent']:
    for t in s['turns']:
     if t.get('feedback') and t['feedback']['helpful']:refs.append({'session':s['id'],'turn':t['id']})
  return store.experience(d['agent'],d['content'],refs[-2:])
 if action=='promote':return store.promote(d['id'],True)
 if action=='retract':return store.retract(d['id'])
 raise ValueError('Unknown operation')
try:print(json.dumps({'ok':True,'result':main()},ensure_ascii=False))
except (ValueError,KeyError,OSError,json.JSONDecodeError) as e:print(json.dumps({'ok':False,'error':str(e)},ensure_ascii=False));sys.exit(2)
