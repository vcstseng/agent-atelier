# Agent Atelier handoff

## Current scope

- One functional character: Nadia, original fictional visual identity using the unchanged Marie Curie-inspired core from frozen library v0.2.1.
- 130 real skills, dependency expansion, search/filter, ordering, full prompt preview/copy/TXT export, configuration JSON export.
- Black/white/lime editorial design approved by the user. Responsive desktop and mobile.
- Public repository: https://github.com/vcstseng/agent-atelier
- Website: https://vcstseng.github.io/agent-atelier/
- Main working checkout: `C:\Users\User\Documents\ChatGPT\skills\agent-atelier-studio`
- Runnable copy: `D:\skills\outputs\agent-atelier-studio-v0.1`

## Boundaries

The frozen source release at `D:\skills\releases\v0.2.1` stays unchanged. Never restore the deleted Manus UI at `D:\skills\website`. This prototype has no model runtime, accounts, stored conversations or persistent agent memory. Do not describe prompt configuration as an executed or validated AI session. Portrait is AI-generated and fictional, not Marie Curie's likeness. Skill selection must preserve the character's core and expand full dependency instructions.

## Checks and deployment

`npm test` checks exact parity with five frozen Python composer outputs, all 130 selectable skills and dependency errors. `tests/browser-qa.mjs` covers real browser interactions, clipboard/download contents, portrait loading and five screen widths. Configure `PLAYWRIGHT_PACKAGE` to a local installation as needed. Set `QA_URL` for live-site checks. Screenshots go to ignored `test-results/`.

Pushes to `main` run tests and deploy through `.github/workflows/pages.yml`. Only a static file allowlist is published. No API keys are required. Use `gh run list` / `gh run view` to diagnose failed deployments.

## Verified publication — 2026-12-08

GitHub Pages deployment succeeded: https://github.com/vcstseng/agent-atelier/actions/runs/48052654600 . Live browser QA passed against https://vcstseng.github.io/agent-atelier/ : portrait loaded, 130 skill entries available, clipboard and TXT contents matched the full prompt, dependency expansion/reordering/reset/search/filter/dialog behavior passed, no page errors, and no horizontal overflow at all five tested widths. Seven composer tests also passed in GitHub Actions. Browser screenshots are local only in `test-results/`.

## Suggested next work

1. Let the user try the deployed one-character experience and collect concrete UI feedback.
2. Add configuration import if users need to revisit an exported skill setup.
3. Expand a small set of genuinely distinct characters with their real source cores; keep visual identity separate from historical reference.
4. Design evolving memory before building it: fixed core, task state, user-approved durable lessons, provenance and deletion controls. Never imply current browser task input is persistent memory.

Quality over quantity. Do not generate more characters or skills merely to increase the count.
