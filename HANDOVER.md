# Handover — myClick Help, 2026-07-15

Point-in-time handover so a fresh session inside `myclick-help` can pick up the unfinished work. Written from a session that was running in the **myClick** worktree (not this repo), which is why the work is being handed across.

## Table of contents

1. [Read first: the unfinished work you're picking up](#read-first-the-unfinished-work-youre-picking-up)
2. [What landed on main this session](#what-landed-on-main-this-session)
3. [Live production](#live-production)
4. [Flags and pending decisions](#flags-and-pending-decisions)
5. [Filed issues](#filed-issues)
6. [Environment notes](#environment-notes)
7. [Suggested first steps](#suggested-first-steps)

## Read first: the unfinished work you're picking up

**Your stashed WIP** — parked, recoverable, backed up nowhere else:

- Worktree: `/Users/chm/dev/myclick-help-two-panel-nav`, branch `feat/help-two-panel-nav`.
- `git -C /Users/chm/dev/myclick-help-two-panel-nav stash list` -> `stash@{0}: On feat/help-two-panel-nav: WIP Review-Mode work parked for #51 merge 2026-07-15`.
- ~3,523 lines of in-progress Review-Mode work: `web/review.js` +1,315, `tests/review-dom.test.js` +925, `scripts/local_review_server.py` +524, plus untracked `tests/test_atom_edit.py` and a `web/assets/screenshots/review-edits/*.png` preview artifact.
- Recover with `git -C /Users/chm/dev/myclick-help-two-panel-nav stash pop`.
- NOTE: PR #51 has already merged to `main`, so `feat/help-two-panel-nav` is now merged. Prefer a fresh branch off `main` and `git stash pop` onto it, resolving any overlap with what #51 already landed.

**The known-red test** — you said you'd fix it elsewhere:

- Merging #51 landed the Review-Mode overhaul on `main` with a failing Python unit test, so **main CI is currently red**. Reproduce with `npm test` (needs Python 3.11+; see Environment notes). It is in the Review-Mode test suite. Fix it to get main green.

## What landed on main this session

All merged via PR into `myclick-help/main`:

- **#79 — Legal hub "Your rights & the law":** new `legal` hub + anchor atom `myclick-and-the-law-on-childrens-photos` (a POPIA/GDPR obligation map for photographing children) + 5 supporting atoms: `what-deleting-destroys`, `stream-retention-and-expiry`, `provenance-stamp`, `open-source-and-auditable`, `data-processing-agreement`. 18 glossary popup terms (POPIA, GDPR, DPA, DPIA, controller, operator, embedding, crypto-shred, ...). Contract edits: the ARCHITECTURE isolation row now permits plain-English legal duties as atoms; ADR-0036 was amended in the myClick repo (docs on main). The atom's "Subject to" items are public-safe plain "planned" (no private issue links reach the pack).
- **`layout: reference` accordion (#79):** reusable long-atom layout — `applyReferenceLayout` in `web/app.js` + `.ref-*` rules in `web/help-theme.css`, opted in with a `layout: reference` frontmatter flag. The legal atom uses it.
- **Cache-busting (#79):** `scripts/stamp_web.py` stamps `?v=<content-hash>` onto shell asset refs, wired into `build_pack.py`, so shell JS/CSS never serve stale after a deploy.
- **#80 — allowlist fix:** `legal` added to `ALLOWED_HUB_IDS` in `scripts/local_review_server.py` (a test asserts this set equals the manifest hubs).
- **#81 — two-panel navigation:** Hubs | Reading paths home toggle + left-outline atom shell (`renderOutlineList` / `mountOutlineChrome` in `app.js`, `.help-outline*` CSS, `tests/navigation.test.js`). Extracted cleanly from #51 onto today's main.
- **#82 — deploy skill:** `.claude/skills/help-deploy-site/SKILL.md` — the concrete myclick.camera deploy recipe and its landmines.
- **#51 — Review Mode overhaul (just merged):** the large `review.js` overhaul (marks, threads, atom lifecycle, Build/Publish) AND a monochrome dark-by-default Help chrome redesign (commit `da96f5a`). See Flags.

## Live production

- **https://myclick.camera/help/** is live: 82 atoms, 7 hubs (including `legal`), the two-panel nav, the accordion, the popups.
- It was deployed BEFORE #51 merged, so the live site does NOT yet have #51's Review-Mode overhaul or the monochrome chrome redesign.
- Deploy is documented in the `help-deploy-site` skill. Summary: Vercel project **`myclick-web`** (NOT the decoy project `web`); the site lives in the myClick repo's `web/` on branch `feat/mobile-web-friendly-product-guide`; run `python3 scripts/sync_to_myclick_web.py <myClick>/web`, commit `web/help`, then `vercel deploy --prod --yes --cwd <myClick>/web`.

## Flags and pending decisions

1. **Monochrome dark chrome redesign is now on main but not deployed.** #51 carried a monochrome dark-by-default Help theme (commit `da96f5a`). The #51 conflict resolution deliberately kept "ours" (the monochrome redesign) over main's light/teal palette on 4 `help-theme.css` conflicts. The next site deploy would flip the public Help to that look — confirm it is the intended look first.
2. **Main CI is red** (the Review-Mode test above). Fix, then green.
3. **The legal content is publicly live without a lawyer's review** — flagged during the session; fully reversible (pull the legal hub + redeploy) if you want to hold it for legal sign-off.

## Filed issues

The legal atom's "planned" items point at these (all in the myClick repo). They are the future features that will let column-C responsibilities move into the app:

- #780 consent purposes (per-purpose consent + purpose-aware develop/Stream gating)
- #781 guardian binding via school-roster invite
- #782 controller evidence view
- #783 parent-facing "your child's data" view
- #784 proactive parent transparency notices
- #458 streaming withdrawal re-blur (pre-existing)

They were filed bare in TRIAGE but are NOT on Project #4 (the `gh` token lacked `project` scope). Add them via the next `manage-issues` sweep, or `gh auth refresh -s project` then `gh project item-add`.

## Environment notes

- Local Python here is 3.9, so the Python unit tests cannot run locally (they use `datetime.UTC`, which needs 3.11+). CI uses 3.12. `node --test` and `build_pack.py` run fine locally. Run `npm ci` for test deps (jsdom).
- Worktrees in play: `myclick-help-legal-atom` (this session's Help worktree, currently on a handover branch), `myclick-help-two-panel-nav` (the #51 branch + your stash). Many other `myclick-help-*` worktrees exist.
- Cache-busting is automatic on build; your own browser may need one hard-refresh after a shell change.

## Suggested first steps

1. `git -C /Users/chm/dev/myclick-help-two-panel-nav stash list` — confirm your WIP is intact.
2. Decide on the monochrome chrome redesign (Flag 1) before any deploy.
3. Fix the red Review-Mode test so main goes green.
4. `git stash pop` your parked WIP onto a fresh branch off `main` and continue the Review-Mode work.
