"""Export only the chosen persona and actual release skills; no memories or private outputs."""
from pathlib import Path
import hashlib,importlib.util,json,sys
ROOT=Path(__file__).resolve().parent
release=Path(sys.argv[1]) if len(sys.argv)>1 else Path('D:/skills/releases/v0.2.1')
sys.path.insert(0,str(release/'scripts'))
spec=importlib.util.spec_from_file_location('release_composer',release/'scripts/compose_agent_v021.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
people,pool,public,nodes=m.load_catalogs(release)
p=people['marie-curie']
payload=dict(version=pool.get('version','0.2.1'),agent={k:p[k] for k in ('slug','name','inspiration','description','systemPrompt','sourceStatus','sources','sourceBasis','designAdaptation','operatingLoop')},rules=(release/'skills/POOL.md').read_text('utf-8').strip(),skills=[],support=[],aliases=pool.get('aliases',[]),categories=pool['categories'])
for collection,key in ((public,'skills'),({s:r for s,r in nodes.items() if s not in public and not r.get('aliasOf')},'support')):
    for slug,r in collection.items():
        payload[key].append(dict(slug=slug,name=r['name'],description=r.get('description',''),categoryId=r.get('categoryId',r.get('category','')),category=r.get('category',''),family=r.get('family','task'),instruction=m.skill_instruction(release,r),dependencies=r.get('dependencies',[]),requiredCapabilities=r.get('requiredCapabilities',[]),status=r.get('status','draft'),behavioralValidation=r.get('behavioralValidation','not-run'),origin=r.get('origin'),source=r.get('source')))
(ROOT/'data').mkdir(exist_ok=True)
(ROOT/'data/library.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(ROOT/'data/marie-curie-reference.md').write_text((release/p['referencePath']).read_text('utf-8'),encoding='utf-8')
proof=dict(release='v0.2.1',agent=p['slug'],agentCoreSha256=hashlib.sha256(p['systemPrompt'].encode()).hexdigest(),skills=len(public),scope='One persona; full selectable skill pool; no private user or agent memory.',baselineUnmodified=True)
(ROOT/'data/provenance.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# Reference outputs exercise parity with the real release composer.
(ROOT/'tests').mkdir(exist_ok=True)
cases=[[],['evidence-map','playful-explore','perspective-shift'],['grill-me'],['teach-back','concept-explain'],['memory-curate']]
expected=[]
for selected in cases:
    prompt,loaded=m.compose(release,p['slug'],selected,'幫我檢查這個構想。')
    expected.append(dict(selected=selected,task='幫我檢查這個構想。',prompt=prompt,loaded=loaded))
(ROOT/'tests/reference-prompts.json').write_text(json.dumps(expected,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(proof,ensure_ascii=False))
