---
name: help-deploy-site
description: >-
  Deploy the myClick Help site to production at myclick.camera. Use when Carl
  says deploy/publish/push the Help site live, ship Help to myclick.camera, or
  after merging Help changes that should go public. Covers the sync + Vercel
  production deploy and the two-project landmine. This is the concrete deploy
  recipe that help-publish-approved's "deploy myclick-web" step refers to.
---

# Deploy the myClick Help site to myclick.camera

## Table of contents

1. [What lives where](#what-lives-where)
2. [Build and sync](#build-and-sync)
3. [Commit](#commit)
4. [Deploy to production](#deploy-to-production)
5. [Verify](#verify)
6. [Landmines](#landmines)

## What lives where

- The Help corpus (atoms/hubs/articles) and web shell live in the **`myclick-help`** repo. Build the pack and shell there.
- The public site is served from the **`myClick`** repo's `web/` directory, on the long-running site branch **`feat/mobile-web-friendly-product-guide`** (far from `main`; `main` has no `web/help`). Local checkout: `/Users/chm/dev/myclick-mobile-web-friendly-product-guide` (a checkout of `carlheinmostert/myClick`).
- Vercel project: **`myclick-web`** — this is the one that owns the `myclick.camera` domain. There is ALSO a decoy project named **`web`** in the same team (`carlheinmosterts-projects`). Deploying to `web` succeeds and returns a healthy URL, but it does **not** touch myclick.camera. **Always target `myclick-web`.**
- `myclick-help` is a private repo; the pack publishes as static files, so the site is public without the repo being public.

## Build and sync

From a `myclick-help` checkout on `main`:

```bash
python3 scripts/sync_to_myclick_web.py /Users/chm/dev/myclick-mobile-web-friendly-product-guide/web
```

This validates the corpus, rebuilds the pack, and vendors the shell + pack into `web/help/`, the Review API into `web/api/`, and helpers into `web/.help-review-server/`. It leaves `/.well-known/` and `/join` untouched. Delete any stale pack file it does not overwrite (e.g. `web/help/pack/pack-v0.2.1.json`).

## Commit

In the myClick site repo, stage **only** the Help snapshot — the site branch carries unrelated in-progress mobile-web work you must not sweep in:

```bash
git -C /Users/chm/dev/myclick-mobile-web-friendly-product-guide add web/help
git -C /Users/chm/dev/myclick-mobile-web-friendly-product-guide commit -m "content(help): <what changed>"
```

## Deploy to production

myclick.camera is deployed with the **Vercel CLI**, not git-push — pushing the branch does NOT deploy. The CLI is authed as `carlheinmostert`.

```bash
WEB=/Users/chm/dev/myclick-mobile-web-friendly-product-guide/web
vercel link --yes --project myclick-web --cwd "$WEB"
vercel deploy --prod --yes --cwd "$WEB"
```

- `vercel --prod` publishes the **entire** `web/` working tree (the whole current branch), not just Help — confirm with Carl the branch is deploy-ready before running it.
- If a deploy stages to production but the domain does not update, run `vercel promote <deployment-url> --cwd "$WEB"`. On `myclick-web` it usually aliases immediately.

## Verify

```bash
curl -s "https://myclick.camera/help/pack/latest.json?nc=1"     # expect the new version / atomCount
curl -s -o /dev/null -w "%{http_code}\n" https://myclick.camera/  # expect 200
```

Poll `latest.json` (cache-bust with `?nc=`) until `atomCount` matches what you shipped. For a shell-only change (pack unchanged), grep the live `index.html` / `app.js` for the new markup or function instead. Confirm a changed atom page returns 200 and `/.well-known/` + `/join` still work.

## Landmines

- **Wrong project.** Deploying to `web` instead of `myclick-web` silently misses myclick.camera. Symptom: `vercel promote` reports "already current production" but the live domain does not change → you deployed the decoy project. Re-`link` to `myclick-web` and redeploy.
- **Cache-busting is automatic.** `build_pack.py` stamps `?v=<hash>` onto shell asset refs (`scripts/stamp_web.py`), so a fresh visitor always fetches new JS/CSS after a deploy. Your own browser may still hold the old shell — hard-refresh (Cmd+Shift+R) once.
- **DNS warning is benign.** `vercel domains inspect myclick.camera` shows a nameserver mismatch (dns-parking vs vercel-dns). Pre-existing; the domain resolves and works. Do not chase it mid-deploy.
- **Whole-branch deploy.** Because `vercel --prod` deploys the working tree, any uncommitted or in-progress changes on the site branch go live too. Keep the sync commit clean and check the branch state first.
