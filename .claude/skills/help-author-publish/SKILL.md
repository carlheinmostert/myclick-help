---
name: help-author-publish
description: >-
  Edit myClick Help atoms/hubs/articles, validate the corpus, build the pack,
  and open a PR for publish-on-merge. Use when updating product Help content,
  fixing Help copy, adding topics, or when Carl asks to publish Help changes.
  Never direct-deploy to production from the skill.
---

# Help author → validate → PR

## Table of contents

1. [When to use](#when-to-use)
2. [Rules](#rules)
3. [Workflow](#workflow)
4. [Concept icon checklist](#concept-icon-checklist)
5. [Frontmatter checklist](#frontmatter-checklist)
6. [Do not](#do-not)

## When to use

- New or edited Help atoms, hubs, articles, diagrams, or theme tokens
- Carl asks to update school-facing copy or fix a wrong Help claim
- After a product behaviour change that Help must match (same PR as the claim change when possible)

## Rules

- **PR only.** CI on merge to `main` builds the pack and prepares the `help-site` artifact. Do not scp/vercel deploy from the agent unless Carl explicitly asks outside this skill.
- **Founder voice.** Plain English, slightly warm, honest about limits. No emoji. No coral. Do not invent unshipped UI.
- **Enums from `manifest.yaml`.** Unknown hub/screen/role fails validation.
- **Topic map.** If hub topic order/ids change, update `TOPIC_MAP.md` in the same PR.
- **Diagrams.** Use `help-whiteboard-diagram` for SVGs; keep `*.hotspots.yaml` beside the SVG with `alt` + `atomId` refs.
- **Concept icons.** New or changed defined product concepts use `concept-icons.yaml` and a myClick-owned asset under `assets/icons/`.
- **Legal stays out.** Link to Privacy / ToS / DPA; do not paste policy prose into atoms.
- **Review batches stay preview-first.** If the change handles `help-review` issues, use `help-handle-comments`: open a PR and preview, reply and mark ready. Do not merge or publish until Carl separately invokes `help-publish-approved` after the relevant threads are closed.
- **Help approval lives in Help.** Carl reviews Help content in the full-atom comparison and approves it by resolving/closing the relevant threads. Never ask him to use GitHub's **Review changes → Approve** action; the Help PR is plumbing and an audit trail.
- **Read app evidence first.** Before drafting or changing a product-behavior claim, read `evidence/app-contracts.json` and its matching entry in `evidence/acknowledgements.json`. A changed or unacknowledged fact hash is drift to review, never permission to guess the new prose. The projection is evidence; Help remains human-authored.

## Workflow

1. Confirm you are in the `myclick-help` repo (not the app tree).
2. Read the relevant projected contract facts and acknowledged atom mappings under `evidence/`.
3. Edit corpus files under `atoms/`, `hubs/`, `articles/`, `assets/`, `theme/` as needed.
4. Run:

   ```bash
   python3 scripts/validate_corpus.py
   python3 scripts/build_pack.py
   ```

5. Fix any validation errors, including stale fact acknowledgements (fail loud — do not skip).
6. Preview locally if copy/layout matters:

   ```bash
   cd web && python3 -m http.server 8765
   ```

7. Commit on a branch (`docs/…` or `feat/help-…`). Ask Carl for the branch name if substantive and unset.
8. Push and open a PR with a short summary of which hubs/atoms changed, which fact hashes were acknowledged, and why. For a review batch, hand Carl the Help comparison links; never ask for GitHub PR approval.
9. After an ordinary non-review merge (or when Carl asks to ship Help live), sync the pack into the camera site and deploy. For review batches, this step is prohibited until the separate explicit **Publish approved changes** action:

   ```bash
   python3 scripts/sync_to_myclick_web.py /path/to/myClick/web
   ```

   Then commit `web/help/` on the myClick branch that owns `myclick-web` and deploy that project
   (`vercel --prod` from `web/`, or the usual git-linked deploy). Target URL:
   `https://myclick.camera/help/`. Never touch `/.well-known/` or `/join` in that sync.

## Concept icon checklist

1. Search the current iOS implementation for the real control/concept identity. Record its exact SF Symbol `systemName`, custom asset name/path, or custom drawing type; do not guess.
2. Add or update one stable entry in `concept-icons.yaml` with an accessible label, provenance, web asset, and relationship.
3. Never export or trace Apple SF Symbol glyph artwork into Help. Keep the exact `systemName` as metadata and draw a simple, clearly marked myClick-owned web fallback.
4. For myClick-owned custom assets, copy the actual SVG/PDF when available and retain provenance. A static interpretation of SwiftUI drawing code is an `adaptation`, not `exact`.
5. Add `iconId` to the relevant glossary term. Use `iconRequired: true` for coined product concepts and core app nouns; ordinary words stay unmarked.
6. Run validation and build. Both must fail loud if an icon id, asset, accessible label, provenance, or required mapping is missing.

## Frontmatter checklist

```yaml
---
id: example-id          # == filename stem
title: Human title
hubs: [getting-oriented]
screens: [help, home]
roles: [new, member]
intents: [example-id]
summary: One plain sentence.
diagram: optional-diagram-id
---
```

## Do not

- Commit built `dist/pack/` (gitignored) unless Carl asks for an exception
- Direct push deploy past CI
- Ground the Assistant on myClick ADRs from this skill — pack only
- Describe buttons/screens that are not shipped
- Claim a Help fallback is the exact Apple glyph or an unshipped app icon
- Treat a closed review issue as permission to merge or publish
- Ask Carl to approve a Help content PR in GitHub
