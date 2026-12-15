export function resolveSkills(library, selected) {
  const publicSkills = new Map(library.skills.map(s => [s.slug, s]));
  const aliases = new Map(library.aliases.map(a => [a.slug, a]));
  const nodes = new Map([...library.skills, ...library.support, ...library.aliases].map(s => [s.slug, s]));
  const active = new Set(), visited = new Set(), ordered = [];
  function visit(slug) {
    if (!nodes.has(slug)) throw new Error(`缺少相依技能：${slug}`);
    if (active.has(slug)) throw new Error(`技能相依形成循環：${slug}`);
    if (visited.has(slug)) return;
    active.add(slug);
    for (const dep of nodes.get(slug).dependencies || []) visit(dep);
    active.delete(slug); visited.add(slug);
    if (!nodes.get(slug).aliasOf) ordered.push(slug);
  }
  for (const slug of selected) {
    if (!publicSkills.has(slug) && !aliases.has(slug)) throw new Error(`找不到技能：${slug}`);
    visit(slug);
  }
  return ordered;
}

export function compose(library, selected = [], task = '', agentSlug = library.agent.slug) {
  const person = (library.agents || [library.agent]).find(p => p.slug === agentSlug);
  if (!person) throw new Error(`找不到人物：${agentSlug}`);
  const loop = person.operatingLoop;
  const unique = [...new Set(selected)];
  const lines = [`# ${person.name} · ${person.inspiration}啟發`, '', '## 人物核心（保持原樣）', '', person.systemPrompt, ''];
  if (loop && !loop.inCore) lines.push('## 人物專屬運作循環', '', loop.instruction, '', '依結果更新本輪任務狀態。缺輸入、待觀察與已完成分開標示；已解問題不重問。迴路紀錄在本次對話中簡記即可，不需每輪輸出整張表。', '');
  lines.push(library.rules, '');
  let loaded = [];
  if (unique.length) {
    loaded = resolveSkills(library, unique);
    const nodes = new Map([...library.skills, ...library.support].map(s => [s.slug, s]));
    const capabilities = [...new Set(loaded.flatMap(s => nodes.get(s).requiredCapabilities || []))].sort();
    lines.push('## 本次技能組合', '', `選擇：${unique.join(', ')}。`, `工具能力須由執行環境實際提供：${capabilities.join(', ')}。`, '');
    for (const slug of loaded) { const s = nodes.get(slug); lines.push(`### ${s.name} · ${slug}`, '', s.instruction.trim(), ''); }
  } else {
    lines.push('## 可選技能目錄', '', '依任務選擇必要技能，再從專案根目錄讀取下列路徑。這裡只有用途索引，尚未載入完整技能。無法讀檔時請先取得所選技能內容。', '');
    for (const s of library.skills) lines.push(`- ${s.slug}｜${s.name}：${s.description}（skills/${s.slug}/SKILL.md）`);
  }
  lines.push('', '## 本次任務', '', task.trim() || '尚未提供任務；請先確認使用者想完成的具體工作。', '');
  return { prompt: lines.join('\n'), loaded };
}
