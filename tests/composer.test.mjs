import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {compose,resolveSkills} from '../composer.mjs';
const library=JSON.parse(readFileSync(new URL('../data/library.json',import.meta.url)));
const fixtures=JSON.parse(readFileSync(new URL('reference-prompts.json',import.meta.url)));
for(const [i,f] of fixtures.entries())test(`frozen Python composer parity: case ${i+1}`,()=>assert.deepEqual(compose(library,f.selected,f.task),{prompt:f.prompt,loaded:f.loaded}));
test('each of 130 public skills resolves with full instructions',()=>{assert.equal(library.skills.length,130);for(const s of library.skills){const out=compose(library,[s.slug]);assert.ok(out.loaded.includes(s.slug));assert.ok(out.prompt.includes(s.instruction.trim()));assert.ok(out.prompt.includes(library.agent.systemPrompt));}});
test('unknown dependency and cycles fail explicitly',()=>{assert.throws(()=>resolveSkills(library,['made-up']));const broken=structuredClone(library);broken.skills[0].dependencies=['missing'];assert.throws(()=>resolveSkills(broken,[broken.skills[0].slug]),/缺少/);broken.skills[0].dependencies=[broken.skills[0].slug];assert.throws(()=>resolveSkills(broken,[broken.skills[0].slug]),/循環/);});
