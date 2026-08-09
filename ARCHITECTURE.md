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
9. [Web shell navigation](#web-shell-navigation)
10. [Glossary](#glossary)
11. [Concept icons](#concept-icons)
12. [App contract evidence](#app-contract-evidence)
13. [Content pack](#content-pack)
14. [Publish path](#publish-path)
15. [Consumers](#consumers)
16. [Skills](#skills)
17. [Local validate and build](#local-validate-and-build)
18. [Review Mode](#review-mode)

## Purpose

This repo is the **only** authoring home for user-facing myClick product Help: how the product works, short honest limits, school-facing walkthroughs. It is not the founding brief, not ADRs, not the wave board.

## Relationship to ADR-0036

[ADR-0036](https://github.com/carlheinmostert/myClick) (*Product Help: dedicated help repo + versioned content pack*) in the private `myClick` tree is the short pointer for engineers and the future Assistant (#342). **This file is the full contract** — pack schema, hub maps, enums, theme, publish layout. When ADR and this repo disagree on Help mechanics, update both in the same change set (ADR on `main` in myClick; contract here).

## Isolation

| May read Help | Must not be the Help KB |
| --- | --- |
| `myclick-help` corpus | Private `myClick` engineering tree |
| Published pack at `/help/pack/` | Internal ADRs / handovers as Assistant grounding |
| In-app Help shell (later) | Binding legal instruments (signed Privacy Policy / ToS / DPA) — link out, don't reproduce. Plain-English *explanation* of legal duties DOES live in Help as atoms (the `legal` hub); see the ADR-0036 amendment. |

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

## Web shell navigation

The static shell in [`web/`](web/) uses one browse surface and one reading surface:

| Surface | Behaviour |
| --- | --- |
| Home (`index.html`) | Segmented **Hubs** (default) \| **Reading paths**. One panel swaps; hub cards and path cards share the same card language. Never stack both forever. Deep link: `?mode=paths`. |
| Atom (`atom.html`) | Two-panel when parent context is known: left outline of hub/path atoms, main = atom body. Mobile collapses the rail into **In this hub** / **In this path**. |
| Legacy hub/article URLs | `hub.html?id=` and `article.html?id=` redirect to the first atom with `hub=` / `article=` parent context (review query params preserved). |

URL contract for atoms:

- `atom.html?id=<atom>&hub=<hubId>` — reading inside a hub
- `atom.html?id=<atom>&article=<articleId>` — reading inside a reading path (ordered steps + prev/next)
- `atom.html?id=<atom>` alone — infer primary hub from the atom’s `hubs[0]` when present; otherwise show the atom without an outline rail

Review Mode keeps the left outline free and keeps the review drawer/composer on the right gutter. It does not replace the outline.

## Glossary

[`glossary.yaml`](glossary.yaml) defines acronyms and coined product terms (Mode A, Light Table, ACL, and so on). Pack build wraps matching phrases in atom/hub/article `bodyHtml` / `introHtml` with `<span class="glossary-term">`; the web shell shows a short definition popup (optional link to an atom). The pack also ships a top-level `glossary` array for the Assistant and offline shells.

A term may set `coined: true`. That marks a word Help uses for a surface the app does **not** label on screen — `film strip` and `loupe` are the first two. The popup then says so under the definition, so a reader never hunts the screen for a control by a name that is not there. Absence of the flag means "unmarked", not "app label"; an app label is written in the app's own string and set in bold in atom prose.

## Concept icons

[`concept-icons.yaml`](concept-icons.yaml) is the single registry connecting a stable Help concept id to the icon identity used by the iOS app. A glossary term opts in with `iconId`; `iconRequired: true` makes validation fail if that defined product concept loses its icon. Ordinary words do not need icons.

Each registry entry records:

- the exact app source: an SF Symbol `systemName`, a myClick-owned custom drawing/asset, or an explicit `none`;
- an accessible label and source provenance;
- a Help SVG under [`assets/icons/`](assets/icons/);
- whether the web artwork is exact, an adaptation, or a fallback.

Apple SF Symbol glyph artwork is not redistributed. For an `sfSymbol` source, Help records the exact `systemName` as identity metadata and renders a simple myClick-owned SVG fallback. The validator requires that distinction. Custom SwiftUI drawings may use a recognisable static web adaptation; only a copied myClick asset may be marked `exact`.

Build output embeds both top-level `conceptIcons` metadata and `iconAssets`, so web, app, and Assistant consumers do not need a second asset host. The web shell shows the cue beside each wrapped term and again in its definition popup; the text remains present and linked.

## App contract evidence

The private app repo owns full module-local `help-contract.yaml` files. Only its deterministic, allowlisted projection enters this repo at [`evidence/app-contracts.json`](evidence/app-contracts.json). It contains current user-visible facts, limits, roles, screens, atom mappings and fact hashes; it excludes code/test paths, planned work, discrepancies and engineering notes.

[`evidence/acknowledgements.json`](evidence/acknowledgements.json) records the exact fact hash and Help atoms a human reviewed. A changed app fact updates the projection but leaves the acknowledgement stale, so validation fails loudly until an author reviews the behavioral change and updates the mapping. The projection is evidence for authoring, not generated Help prose.

Cross-repo automation may update a visible Help PR branch. It never writes directly to `main`, never changes atoms semantically, and never enters the public pack. Missing private-repo credentials fail the app workflow rather than skipping synchronization.

## Content pack

`scripts/build_pack.py` produces:

| Artifact | Role |
| --- | --- |
| `dist/pack/pack-v{version}.json` | Full pack (atoms with markdown+html, hubs, articles, diagrams, glossary, concept icons/assets, manifest slice) |
| `dist/pack/latest.json` | `{ version, url, sha256, atomCount, hubCount }` |
| `dist/pack/pack.json` | Convenience copy for local web |

Version comes from `manifest.yaml`. Built packs are gitignored; CI rebuilds on merge.

## Publish path

1. Author edits corpus on a branch.  
2. `help-author-publish` skill: validate, open **PR** (not direct deploy).  
3. For a review batch, Carl accepts content by resolving/closing its Help comparison threads, then explicitly invokes `help-publish-approved` in chat. GitHub PR approval is not part of the gate.
4. On merge to `main`, CI validates, builds pack, assembles `deploy/help/` + `deploy/help/pack/`.
5. Production host: **`myclick.camera/help/`** and **`myclick.camera/help/pack/`** (Vercel project for the marketing/camera site — wire deploy when that project is ready). Do not disturb `/.well-known/` or `/join`.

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
| `help-handle-comments` | this repo | Triage review issues, prepare fix PR + preview, reply |
| `help-publish-approved` | this repo | Explicitly merge and publish an accepted review batch |

## Local validate and build

```bash
python3 scripts/validate_corpus.py
python3 scripts/build_pack.py
cd web && python3 -m http.server 8765
# open http://127.0.0.1:8765/  (pack resolved via ../dist/pack/)
```

Requires Python 3 stdlib only (no `requirements.txt` unless you optionally install PyYAML — not required).

## Review Mode

Review Mode is a private overlay on the same static Help used by the public. The complete contract is [`REVIEW_MODE.md`](REVIEW_MODE.md); deployment and OAuth setup are in [`DEPLOYMENT.md`](DEPLOYMENT.md).

- Stable block ids and content hashes are emitted in schema v2 packs.
- Private GitHub issues hold annotation conversations; one private system issue holds explicit atom baselines.
- Ready batches add private, machine-readable full-atom Before/After snapshots with PR, preview-pack, commit, hash, atom, issue, and batch identity. Preview URLs are provenance only; GitHub snapshots and commits are the durable recovery path.
- Preview-only atoms carry title and intended hub ids in the validated After snapshot. The authenticated dashboard exposes only that sanitized target identity so Review Mode can roll one new-content action through global, hub, and atom navigation without adding private metadata to the public pack.
- Live access uses GitHub OAuth plus a private-repository collaborator check.
- Local access uses server-side `gh` authentication through `npm run review`.
- Review data never enters the public pack.
- A resolved issue and a published content batch are separate state transitions.
- GitHub PRs are plumbing and an audit trail. Carl never needs to use **Review changes → Approve**; comparison-thread closure records content approval, and explicit chat invocation authorizes publication.
- The comparison endpoint never fetches arbitrary preview URLs. It validates the private issue and the allowlisted source metadata, then returns the stored snapshots to the authenticated Review client.
- Comparison comments are After-only. The create endpoint derives their atom, stable block, full snapshot, parent batch, PR, preview-pack, and commit metadata from the validated parent review issue; client-supplied Before or arbitrary snapshot targets are rejected.
