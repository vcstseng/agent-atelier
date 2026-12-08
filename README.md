# Agent Atelier — Character Studio

A working single-character prototype based on the approved black-and-white / lime editorial design. Nadia is an original fictional character with a method inspired by Marie Curie, backed by the frozen v0.2.1 library's `marie-curie` persona. Her AI-generated portrait is not a historical likeness.

## Run locally

Requires Node.js 20 or later. No installation or API key needed.

```sh
npm start
```

Open http://127.0.0.1:4173. To use another port, set `PORT`. This is a static browser application; `server.mjs` is a local preview server. HTML, CSS, modules, assets and data can also be served from a static host, including a subdirectory.

## Working features

- One character, full original persona core and operating loop.
- Searchable pool of 130 real skills, grouped filters and instruction disclosure.
- Add/remove skills; reorder with arrow buttons or drag.
- Optional task, full prompt preview, clipboard copy and TXT export.
- Dependency expansion (`grill-me` includes `grilling`), alias resolution and deduplication.
- Export configuration as JSON; no configuration import in this version.
- Responsive desktop/tablet/mobile layout; keyboard controls and native dialogs.

The Nadia display name is a visual identity. Export deliberately preserves the source persona's name and core unchanged. Changing the skill mix does not rewrite the core.

All prompt composition happens in the browser. There are no model calls, external fonts, analytics, memory writes or account services. Tasks are not persisted. Exported prompts may require tools the receiving AI environment must provide. No claim is made that every combination has been behaviorally validated. Empty selection exports a routing index, not full instructions for all skills.

## Data and provenance

`data/library.json` is a scoped snapshot: one persona, the shared public skill pool, support dependency, aliases and rules. No private memories or unrelated project files are included. `data/provenance.json` records the source version and persona-core hash. `data/marie-curie-reference.md` retains the source record. Historical references retain the release's review status; this UI project does not independently revalidate them.

`export_library.py` can regenerate the snapshot from a compatible local release directory:

```sh
python export_library.py PATH_TO_RELEASE
```

The frozen release is read only. Export writes only to this application directory. Running the website does not require that original directory or Python.

## Validation

```sh
npm test
```

Seven tests cover five exact-output comparisons with the frozen Python composer, all 130 skills, and missing/cyclic dependency failures.

Optional browser QA requires Playwright and installed Microsoft Edge. Set `PLAYWRIGHT_PACKAGE` to the local Playwright module directory if the bundled runtime is unavailable. Run from the repository root:

```sh
node --preserve-symlinks tests/browser-qa.mjs
```

The browser test owns and stops its local server on port 4174. It checks copy and download contents, dependencies, ordering, reset, search, filters, dialogs, console errors and overflow at 320/390/768/1024/1440 pixels. Windows clipboard line endings are normalized for comparison. Screenshots are written to ignored `test-results/`.

## Attribution

The imported `grill-me` / `grilling` instructions originate from Matt Pocock's skills repository; original source URLs and origin labels are retained in the snapshot. Other instructions retain the project's source and status metadata. No blanket license is applied to third-party material; review upstream terms before redistribution. This repository is public at the owner's request.

This prototype does not provide an AI chat runtime, persistent evolving-agent memory, or multi-character browsing.

## Public website

https://vcstseng.github.io/agent-atelier/

GitHub Actions tests and publishes on pushes to `main`. Only the website files, assets and scoped data are included in the deployment; source scripts, tests and repository metadata are excluded. See `.github/workflows/pages.yml`.

For live browser QA, set `QA_URL` to the deployed website before running `tests/browser-qa.mjs`. The test then skips the local preview server.
