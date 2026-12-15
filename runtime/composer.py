"""Compose working-library portable persona + selected skills. This does not execute an AI or any tools."""
from pathlib import Path
import argparse
import json
import re
import sys

def load_catalogs(root):
    root=Path(root).resolve()
    people=json.loads((root/'agents/catalog.json').read_text(encoding='utf-8'))
    pool=json.loads((root/'skills/catalog.json').read_text(encoding='utf-8'))
    public={r['slug']:r for r in pool['skills']}
    support={r['slug']:r for r in pool.get('supportSkills',[])}
    aliases={r['slug']:r for r in pool.get('aliases',[])}
    if len(aliases)!=len(pool.get('aliases',[])) or set(aliases)&(set(public)|set(support)):
        raise ValueError('Duplicate or overlapping skill aliases.')
    if any(r.get('aliasOf') not in public or r.get('dependencies')!=[r['aliasOf']] for r in aliases.values()):
        raise ValueError('Alias must point directly to a selectable skill.')
    if set(public)&set(support):
        raise ValueError('Public and support skill names overlap.')
    if len(public)!=len(pool['skills']) or len(support)!=len(pool.get('supportSkills',[])):
        raise ValueError('Duplicate skill names.')
    agent_index={r['slug']:r for r in people['agents']}
    if len(agent_index)!=len(people['agents']) or people['count']!=len(agent_index):
        raise ValueError('Duplicate agents or inconsistent agent count.')
    if pool['count']!=len(public):
        raise ValueError('Inconsistent skill count.')
    return agent_index,pool,public,{**public,**support,**aliases}

def resolve_skills(selected,public,nodes):
    ordered=[]
    active=set()
    visited=set()
    def visit(slug):
        if slug not in nodes:
            raise ValueError(f'Missing skill dependency: {slug}')
        if slug in active:
            raise ValueError(f'Cyclic skill dependency: {slug}')
        if slug in visited:
            return
        active.add(slug)
        for dep in nodes[slug].get('dependencies',[]):
            visit(dep)
        active.remove(slug)
        visited.add(slug)
        if not nodes[slug].get('aliasOf'):
            ordered.append(slug)
    for slug in selected:
        if slug not in public and not nodes.get(slug,{}).get('aliasOf'):
            raise ValueError(f'Unknown selectable skill: {slug}')
        visit(slug)
    return ordered

def safe_project_path(root,relative):
    root=Path(root).resolve()
    p=(root/relative).resolve()
    if not p.is_relative_to(root) or p==root:
        raise ValueError(f'Path must stay within the project: {relative}')
    return p

def skill_instruction(root,r):
    text=safe_project_path(root,r['skillPath']).read_text(encoding='utf-8')
    if r.get('slug')=='grill-me' and r.get('origin')=='upstream':
        return r['instruction'].strip()
    body=re.sub(r'\A---\r?\n.*?\r?\n---\r?\n','',text,count=1,flags=re.S).strip()
    if r.get('origin')=='project-original':
        body=re.sub(r'\A#[^\n]*\n+','',body,count=1).strip()
    if body!=r['instruction'].strip():
        raise ValueError(f"Skill index/body mismatch: {r['slug']}")
    return body

def compose(root,agent,selected=None,task=''):
    root=Path(root).resolve()
    people,pool,public,nodes=load_catalogs(root)
    if agent not in people:
        raise ValueError(f'Unknown agent: {agent}')
    person=people[agent]
    core=person['systemPrompt']
    person_file=safe_project_path(root,person['agentPath']).read_text(encoding='utf-8')
    if core not in person_file:
        raise ValueError(f'Persona index/core mismatch: {agent}')
    rules=(root/'skills/POOL.md').read_text(encoding='utf-8').strip()
    selected=list(dict.fromkeys(selected or []))
    lines=[f"# {person['name']} · {person['inspiration']}啟發",'',
           '## 人物核心（保持原樣）','',core,'']
    loop=person.get('operatingLoop')
    if loop:
        raw=safe_project_path(root,loop['instructionPath']).read_text(encoding='utf-8')
        if loop.get('inCore'):
            if loop['instruction']!=core or loop['instruction'] not in raw:
                raise ValueError(f'Inline operating loop/core mismatch: {agent}')
        else:
            body=re.sub(r'\A#[^\n]*\n+','',raw,count=1).strip()
            if body!=loop['instruction'].strip():
                raise ValueError(f'Operating loop index/body mismatch: {agent}')
            lines+=['## 人物專屬運作循環','',loop['instruction'],'',
                    '依結果更新本輪任務狀態。缺輸入、待觀察與已完成分開標示；已解問題不重問。迴路紀錄在本次對話中簡記即可，不需每輪輸出整張表。','']
    lines += [rules,'']
    if selected:
        resolved=resolve_skills(selected,public,nodes)
        capabilities=sorted({c for slug in resolved for c in nodes[slug].get('requiredCapabilities',[])})
        lines+=['## 本次技能組合','',f"選擇：{', '.join(selected)}。",'工具能力須由執行環境實際提供：'+', '.join(capabilities)+'。','']
        for slug in resolved:
            node=nodes[slug]
            lines += [f"### {node['name']} · {slug}",'',skill_instruction(root,node),'']
    else:
        resolved=[]
        lines+=['## 可選技能目錄','',
                '依任務選擇必要技能，再從專案根目錄讀取下列路徑。這裡只有用途索引，尚未載入完整技能。無法讀檔時請先取得所選技能內容。','']
        for r in pool['skills']:
            lines.append(f"- {r['slug']}｜{r['name']}：{r['description']}（{r['skillPath']}）")
    lines+=['','## 本次任務','',task.strip() or '尚未提供任務；請先確認使用者想完成的具體工作。','']
    return '\n'.join(lines),resolved

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument('--agent')
    parser.add_argument('--skills',nargs='*')
    parser.add_argument('--task',default='')
    parser.add_argument('--out')
    parser.add_argument('--list-skills',action='store_true')
    parser.add_argument('--list-agents',action='store_true')
    args=parser.parse_args()
    root=Path(args.root).resolve()
    try:
        people,pool,public,nodes=load_catalogs(root)
        if args.list_skills:
            for r in pool['skills']:
                print(f"{r['slug']}\t{r['name']}\t{r['description']}")
            return
        if args.list_agents:
            for r in people.values():
                print(f"{r['slug']}\t{r['inspiration']}\t{r['name']}")
            return
        if not args.agent:
            parser.error('--agent is required unless listing.')
        result,_=compose(root,args.agent,args.skills,args.task)
        if args.out:
            dest=safe_project_path(root,args.out)
            freeze=root/'FREEZE.json'
            if freeze.exists() and json.loads(freeze.read_text(encoding='utf-8')).get('status')=='frozen' and not dest.is_relative_to(root/'outputs'):
                raise ValueError('Frozen baseline: write generated results under outputs/; use a new version for definition changes.')
            if dest.exists():
                raise ValueError(f'Refusing to overwrite existing output: {dest}')
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('x',encoding='utf-8') as f:
                f.write(result)
            print(str(dest))
        else:
            print(result,end='')
    except (ValueError,KeyError,OSError,json.JSONDecodeError) as error:
        parser.exit(2,f'Error: {error}\n')

if __name__=='__main__':
    if hasattr(sys.stdout,'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    main()
