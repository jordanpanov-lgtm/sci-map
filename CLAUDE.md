# Sci-Map — Agent Instructions

## This project

- **Repo:** GitHub `jordanpanov-lgtm/sci-map` — clone it anywhere; every path in this file is relative to the repo root
- **Live site:** GitHub Pages on the `main` branch — `jordanpanov-lgtm.github.io/sci-map`
- **Dev server:** `npx http-server -p 8131 -c-1 .` from the repo root (port 8131)
- **Do NOT confuse with** `knowledge-library` or `mydceo` (sibling projects on the original machine) — they are separate repos with separate servers.

---

## Setting up on a new machine

1. Install **Git** and **Node.js** (the repo's scripts have no npm dependencies; developed on Node 24). Python 3 with `Pillow` + `requests` is only needed for the portrait downloader in `assets/diagrams/`.
2. `git clone https://github.com/jordanpanov-lgtm/sci-map.git` — no `npm install` step.
3. Check the install: `node modules/validate.js` should report `PASSED — 0 errors, 0 warning(s)`.
4. Preview: `npx http-server -p 8131 -c-1 .` → `http://localhost:8131`.

**Not in Git (by design — copy by hand if you want them):** `assets/audio (do not load)/` (gitignored, see below) and `.claude/launch.json` (local preview config; the dev-server command above is all it holds).

---

## For any folio work — read these two files first, every time

```
modules/FIELD_GUIDE.md          ← canonical schema spec (entry fields, repl rules, tag vocab, checklist)
.claude/commands/new-folio.md   ← full creation workflow incl. batch checkpointing
```

Do **not** infer the schema from existing JSON files — they may have minor deviations. FIELD_GUIDE.md is the truth.

---

## The Chain of Discovery extension

`chain-of-discovery/` is a separate, experimental extension of this repo — **not** a folio, **not** governed by FIELD_GUIDE.md. It reworks the same physics subject matter as a network diagram (phenomenon → study → application) instead of the eight-category schema. Read `chain-of-discovery/README.md` before touching anything in that directory; do not apply folio rules there, and do not treat its content as folio entries. `modules/*.json` is not edited as part of this work.

---

## Key locations in `config/`

| Thing | Where |
|---|---|
| `FIELDS` array (register/flip status) | `config/registry.js` |
| `STUDY_PLANS` object (study plan) | `config/study-plans.js` |

Register every new folio in **both** places.

---

## Global cross-folio index

`modules/_global_index.json` maps every `folio::entryId` across all ready folios.

**Always rebuild it as the last step when completing a folio:**
```
node modules/build-global-index.js
```

Commit `_global_index.json` alongside `config/registry.js` in the final "feat: … folio complete" commit.

The `xlinks` field on entries (format: `["folio::id"]`) is the schema for cross-folio references.
Add them manually when you are confident both entries refer to the same entity. Use `_global_index.json`
or the standalone `modules/build-xlink-candidates.js` script as research tools when searching for candidates.
See FIELD_GUIDE.md §xlinks for authoring rules and validation.

---

## Audio files

`assets/audio (do not load)/` is gitignored — never commit audio files, even if stored locally.
