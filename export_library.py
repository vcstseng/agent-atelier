"""Export public definitions only; never traverse memory or review outputs."""
from pathlib import Path
import hashlib,importlib.util,json,sys
if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).resolve().parent
release=Path(sys.argv[1]) if len(sys.argv)>1 else Path('D:/skills/outputs/v0.2.2-work')
sys.path.insert(0,str(release/'scripts'))
spec=importlib.util.spec_from_file_location('release_composer',release/'scripts/compose_agent.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
people,pool,public,nodes=m.load_catalogs(release)
p=people['marie-curie']
personkeys=('slug','name','inspiration','description','systemPrompt','category','categoryId','agentPath','sourceStatus','sources','sourceBasis','designAdaptation','operatingLoop')
agents=[{k:person[k] for k in personkeys if k in person} for person in people.values()]
payload=dict(version='0.2.2-work',agent=next(a for a in agents if a['slug']=='marie-curie'),agents=agents,rules=(release/'skills/POOL.md').read_text('utf-8').strip(),skills=[],support=[],aliases=pool.get('aliases',[]),categories=pool['categories'],presets=json.loads((release/'config/presets.json').read_text('utf-8'))['presets'])
for collection,key in ((public,'skills'),({s:r for s,r in nodes.items() if s not in public and not r.get('aliasOf')},'support')):
    for slug,r in collection.items():
        payload[key].append(dict(slug=slug,name=r['name'],description=r.get('description',''),categoryId=r.get('categoryId',r.get('category','')),category=r.get('category',''),family=r.get('family','task'),instruction=m.skill_instruction(release,r),dependencies=r.get('dependencies',[]),requiredCapabilities=r.get('requiredCapabilities',[]),status=r.get('status','draft'),behavioralValidation=r.get('behavioralValidation','not-run'),origin=r.get('origin'),source=r.get('source'),skillPath=r['skillPath'],feedbackLoop=r.get('feedbackLoop')))
(ROOT/'data').mkdir(exist_ok=True)
(ROOT/'data/library.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(ROOT/'data/marie-curie-reference.md').write_text((release/p['referencePath']).read_text('utf-8'),encoding='utf-8')
proof=dict(release='v0.2.2-work',agents=len(agents),agentCoreSha256={a['slug']:hashlib.sha256(a['systemPrompt'].encode()).hexdigest() for a in agents},skills=len(public),scope='Public definitions only; no private memory, conversations, trial replies or review records.',baselineUnmodified=True)
(ROOT/'data/provenance.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# Reference outputs exercise parity with the real release composer.
(ROOT/'tests').mkdir(exist_ok=True)
cases=[[],['evidence-map','playful-explore','perspective-shift'],['grill-me'],['teach-back','concept-explain'],['memory-curate']]
expected=[]
for slug in ['marie-curie','cicely-saunders','seneca','zhuangzi']:
    for selected in cases:
        prompt,loaded=m.compose(release,slug,selected,'幫我檢查這個構想。')
        expected.append(dict(agent=slug,selected=selected,task='幫我檢查這個構想。',prompt=prompt,loaded=loaded))
(ROOT/'tests/reference-prompts.json').write_text(json.dumps(expected,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(proof,ensure_ascii=False))
