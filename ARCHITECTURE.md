# myClick Help — architecture contract

## Table of contents

1. [Purpose](#purpose)
2. [Relationship to ADR-0036](#relationship-to-adr-0036)
3. [Isolation](#isolation)
4. [Corpus shape](#corpus-shape)
5. [Tags and enums](#tags-and-enums)
6. [Hubs](#hubs)
7. [Media and interactivity](#media-and-interactivity)
8. [Formatting and theme](#formatting-and-theme)
9. [Glossary](#glossary)
10. [Content pack](#content-pack)
11. [Publish path](#publish-path)
12. [Consumers](#consumers)
13. [Skills](#skills)
14. [Local validate and build](#local-validate-and-build)

## Purpose

This repo is the **only** authoring home for user-facing myClick product Help: how the product works, short honest limits, school-facing walkthroughs. It is not the founding brief, not ADRs, not the wave board.

## Relationship to ADR-0036

[ADR-0036](https://github.com/carlheinmostert/myClick) (*Product Help: dedicated help repo + versioned content pack*) in the private `myClick` tree is the short pointer for engineers and the future Assistant (#342). **This file is the full contract** — pack schema, hub maps, enums, theme, publish layout. When ADR and this repo disagree on Help mechanics, update both in the same change set (ADR on `main` in myClick; contract here).

## Isolation

| May read Help | Must not be the Help KB |
| --- | --- |
| `myclick-help` corpus | Private `myClick` engineering tree |
| Published pack at `/help/pack/` | Internal ADRs / handovers as Assistant grounding |
| In-app Help shell (later) | Legal pages (Privacy / ToS / DPA) — link out, do not duplicate as atoms |

The Assistant (#342) is **allowlisted** to this repo and/or the published pack — never the private app tree as its reading room.

## Corpus shape

- **Atoms** (`atoms/*.md`) — one teaching card each: YAML frontmatter + founder-voice markdown body.
- **Hubs** (`hubs/*.md`) — short intro + ordered atom id list.
- **Articles** (`articles/*.md`) — reading-path compositions (ordered atom ids + light framing).
- **Assets** — whiteboard diagrams (default) and rare screenshots.

Atoms may appear in more than one hub via `hubs: [...]`. Hub files define teaching order for that hub.

## Tags and enums

Every atom carries:

| Field | Meaning |
| --- | --- |
| `id` | Stable slug; must match filename |
| `title` | Human title |
| `hubs` | One or more hub ids |
| `screens` | Stable product surface ids (for later contextual “?”) |
| `roles` | Soft ranking tags — never hard gates |
| `intents` | Retrieval / Assistant intents |
| `summary` | One-line plain English |
| `diagram` | Optional diagram id |

Canonical enums live in [`manifest.yaml`](manifest.yaml):

- **Hubs:** `getting-oriented`, `photographing`, `looking-after-people`, `running-a-click`, `receiving-streams`, `school`
- **Roles:** `new`, `photographer`, `receiver`, `admin`, `guardian`, `school-staff`, `member`
- **Screens:** `home`, `camera`, `capture-review`, `import`, `import-review`, `clicks-list`, `click-detail`, `click-members`, `click-invite`, `stream-prefs`, `premises`, `enrolment`, `roster`, `join`, `settings`, `help`, `whats-new`

Unknown tags fail validation.

## Hubs

Teaching order (chooser and pack):

1. Getting oriented  
2. Photographing  
3. Looking after people  
4. Running a Click  
5. Receiving streams  
6. School / institutional (overlay; includes teacher→parents differentiator)

Full topic lists: [`TOPIC_MAP.md`](TOPIC_MAP.md).

## Media and interactivity

- **Default medium:** lo-fi whiteboard SVG (`help-whiteboard-diagram` skill).
- **Screenshots:** sparingly, with rot metadata — see `assets/screenshots/README.md`.
- **Interactive whiteboard:** SVG + sidecar `*.hotspots.yaml` with regions (`x,y,w,h` normalized 0–1) → `atomId`. Hotspots are not buried only in SVG path soup.
- Experience: guided reading **plus** tap-hotspot → atom.

## Formatting and theme

- Author in markdown; pack build emits `bodyHtml` (semantic HTML).
- Chrome and tokens: [`theme/help-theme.css`](theme/help-theme.css). Brand may retokenize without rewriting atoms.
- No coral (`#FF6B35`). No purple glow stacks. No emoji in corpus.

## Glossary

[`glossary.yaml`](glossary.yaml) defines acronyms and coined product terms (Mode A, Light Table, ACL, and so on). Pack build wraps matching phrases in atom/hub/article `bodyHtml` / `introHtml` with `<span class="glossary-term">`; the web shell shows a short definition popup (optional link to an atom). The pack also ships a top-level `glossary` array for the Assistant and offline shells.

## Content pack

`scripts/build_pack.py` produces:

| Artifact | Role |
| --- | --- |
| `dist/pack/pack-v{version}.json` | Full pack (atoms with markdown+html, hubs, articles, diagrams, glossary, manifest slice) |
| `dist/pack/latest.json` | `{ version, url, sha256, atomCount, hubCount }` |
| `dist/pack/pack.json` | Convenience copy for local web |

Version comes from `manifest.yaml`. Built packs are gitignored; CI rebuilds on merge.

## Publish path

1. Author edits corpus on a branch.  
2. `help-author-publish` skill: validate, open **PR** (not direct deploy).  
3. On merge to `main`, CI validates, builds pack, assembles `deploy/help/` + `deploy/help/pack/`.  
4. Production host: **`myclick.camera/help/`** and **`myclick.camera/help/pack/`** (Vercel project for the marketing/camera site — wire deploy when that project is ready). Do not disturb `/.well-known/` or `/join`.

## Consumers

1. **Web Help** (`web/`) — minimal static shell.  
2. **iOS app** (later) — fetch pack, cache, ship fallback pack in binary.  
3. **Assistant #342** (later) — retrieval over the same pack only.

Role UX later: screen-first soft ranking + primary role + “Also see…” — never hard-gate by persona.

## Skills

| Skill | Home | Job |
| --- | --- | --- |
| `help-author-publish` | this repo | Edit atoms, validate, open PR |
| `help-whiteboard-diagram` | this repo | Create/redraw whiteboard SVGs |

## Local validate and build

```bash
python3 scripts/validate_corpus.py
python3 scripts/build_pack.py
cd web && python3 -m http.server 8765
# open http://127.0.0.1:8765/  (pack resolved via ../dist/pack/)
```

Requires Python 3 stdlib only (no `requirements.txt` unless you optionally install PyYAML — not required).
