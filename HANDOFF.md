# Agent Atelier — Local + public handoff

Current website sources:108 personas /132 skills /3 quick starts.
Start with npm start (Node20+, Python3.10+). Private memory and pasted answers work only at the loopback local server. Public GitHub Pages remains a static explorer and prompt composer.

Main files:app.mjs, index.html, styles.css; composer.mjs for portable prompt parity; server.mjs and runtime/web_bridge.py for local API; runtime/engine.py for explicit memory and sessions.
Generated .local-library and private .local-state are ignored. Never include them in a commit or copy them to a public host.

28 tests passed. Desktop browser workflow exercised with synthetic data. Mobile390px and full keyboard-only walkthrough remain unverified due to browser CDP failure. Do not convert that into a pass claim.

Deployment is main push → GitHub Actions → explicit package-public.mjs allowlist. No server or private data is deployed to Pages. See README.md for the exact privacy and model-bridge limitations.
