# myclick-help

## Table of contents

1. [What this is](#what-this-is)
2. [Status](#status)
3. [Contract](#contract)
4. [Layout](#layout)
5. [Local preview](#local-preview)
6. [Concept icons](#concept-icons)
7. [Authoring](#authoring)
8. [Publish](#publish)
9. [Pull request approval](#pull-request-approval)
10. [Assistant allowlist](#assistant-allowlist)
11. [Relationship to myClick](#relationship-to-myclick)
12. [Review Mode](#review-mode)

## What this is

Private repo for **myClick product Help**: atomic markdown cards, hubs, articles, whiteboard diagrams, and a versioned **content pack** served at `myclick.camera/help/` (and `/help/pack/`).

Founder voice. Plain English. Honest about limits. School-facing from the first corpus.

## Status

Private until the corpus and Help UI are fit for school eyes. Then flip public.

Pack version: see `manifest.yaml`.

## Contract

- Full contract: [`ARCHITECTURE.md`](ARCHITECTURE.md)
- Locked topic maps: [`TOPIC_MAP.md`](TOPIC_MAP.md)
- Enums / version: [`manifest.yaml`](manifest.yaml)
- Decision record in the app repo: **ADR-0036** (*Product Help: dedicated help repo + versioned content pack*)

## Layout

```
atoms/          markdown atoms + YAML frontmatter
hubs/           hub intros + ordered atom ids
articles/       reading paths
assets/diagrams whiteboard SVGs + .hotspots.yaml
assets/icons    myClick-owned web icon sprite
assets/screenshots  rare; see README there
concept-icons.yaml canonical app-to-Help concept icon registry
theme/          help-theme.css tokens
web/            minimal static Help shell
scripts/        validate_corpus.py, build_pack.py
dist/pack/      build output (gitignored)
```

## Local preview

```bash
python3 scripts/validate_corpus.py
python3 scripts/build_pack.py
cd web && python3 -m http.server 8765
```

Open `http://127.0.0.1:8765/` in Cursor’s browser. The shell loads `../dist/pack/latest.json` then the versioned pack.

Home uses a **Hubs / Reading paths** toggle (one panel). Opening a hub or path lands on a two-panel atom view (`atom.html?id=…&hub=…` or `&article=…`) with the outline on the left.

Optional npm scripts (if you prefer): `npm run validate` / `npm run build` / `npm run preview`.

**Ports:** `:8770` is a static `http.server` of `web/` (layout only — no Review API, so Mark reviewed / Build / Publish will not appear). Taste **two-panel + Review Mode** on `:8767` (`scripts/local_review_server.py`), which launchd points at this worktree.

Authenticated review preview:

```bash
gh auth status
python3 scripts/local_review_server.py --port 8767
```

Flip **Review Mode** on in the top-right (defaults off; `?review=1` alone does not turn it on). Ready threads open a durable full-atom Before/After comparison from the drawer or notification badge. Direct link shape:

```text
http://127.0.0.1:8767/atom.html?id=<atom-id>&hub=<hub-id>&review=1
```

Issue deep links (`&issue=<number>`) also turn Review Mode on for the tab session.

## Concept icons

Defined product concepts opt into the canonical registry through `glossary.yaml`:

```yaml
iconId: light-table
iconRequired: true
```

Choose the app source from current iOS code, then register it in `concept-icons.yaml`. Record the exact SF Symbol `systemName` but never copy Apple glyph artwork into Help; use a clearly marked myClick-owned fallback. For custom myClick artwork, retain the source path and say whether the web drawing is exact or an adaptation. Validation rejects unknown ids, missing assets, missing accessibility/provenance, and required concepts without icons.

## Authoring

1. Edit or add an atom under `atoms/` (frontmatter must use manifest enums).  
2. Update the hub list in `hubs/` if the topic is new.  
3. Update `TOPIC_MAP.md` in the same change when the map moves.  
4. Diagrams: skill `help-whiteboard-diagram` + hotspot sidecar.  
5. Run validate + build.  
6. Open a **PR** via skill `help-author-publish` — do not direct-deploy.

## Publish

1. PR → merge to `main` (CI validates, builds pack, uploads `help-site` artifact).
2. Sync into the camera site deploy root:

```bash
python3 scripts/sync_to_myclick_web.py /path/to/myClick/web
```

3. Commit `web/help/` in myClick and deploy Vercel project **myclick-web** (production: `https://myclick.camera/help/`).

Do not edit `web/help/` by hand in myClick — it is a vendored snapshot.

## Pull request approval

Carl never approves PRs through GitHub's **Review changes → Approve** UI. GitHub PRs are implementation plumbing and an audit trail.

- For infrastructure, contract, projection, and code PRs, the agent provides a clickable PR link in chat, summarizes the change, risks, checks, and merge recommendation, then obtains Carl's explicit approval in chat before merging.
- For Help content PRs, Carl reviews and accepts the content in the Help comparison view by resolving/closing its review threads. Publication additionally requires an explicit `help-publish-approved` invocation in chat; GitHub PR approval is not required.
- Never ask Carl to “approve the PR in GitHub.”

## Assistant allowlist

The planned in-app Assistant (#342) may ground on:

- this repository’s published corpus / pack, and/or  
- the hosted pack at `/help/pack/`

It must **not** treat the private `myClick` engineering tree (ADRs, handovers, wave board) as its knowledge base. Isolation is structural — see ARCHITECTURE.

## Relationship to myClick

| Concern | Where it lives |
| --- | --- |
| App code, ADRs, protocol | `myClick` (private working) / public mirror |
| User-facing Help prose + pack | **this repo** |
| Legal (Privacy / ToS / DPA) | Dedicated legal pages — link from Help, do not fork into atoms |

In-app Help UI and screen-local “?” consume the pack; they do not own prose.

## Review Mode

Approved private-repo collaborators can annotate exact text, blocks, diagrams, and concept media on localhost or live Help. GitHub issues preserve each conversation, durable comparison snapshots, and atom review baselines. Ready batches compare the last-reviewed/comment-created atom with the exact PR preview atom without relying on a preview URL remaining alive. Carl reviews and accepts Help content by resolving its threads in this comparison view, then separately invokes `help-publish-approved` in chat. GitHub PR approval is neither requested nor required; the PR is plumbing and an audit trail. Public visitors see no review controls or private state.

- Contract and UX: [`REVIEW_MODE.md`](REVIEW_MODE.md)
- OAuth, Vercel and fail-closed deployment: [`DEPLOYMENT.md`](DEPLOYMENT.md)
- Handle comments: `.claude/skills/help-handle-comments/SKILL.md`
- Publish an accepted batch: `.claude/skills/help-publish-approved/SKILL.md`
