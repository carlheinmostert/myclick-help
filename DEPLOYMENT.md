# Help deployment

## Table of contents

1. [Static Help](#static-help)
2. [Review API files](#review-api-files)
3. [One-time GitHub OAuth setup](#one-time-github-oauth-setup)
4. [Vercel environment](#vercel-environment)
5. [Fail-closed deployment](#fail-closed-deployment)
6. [Verification](#verification)

## Static Help

Build and vendor the complete Help surface into the `myclick-web` deploy root:

```bash
python3 scripts/sync_to_myclick_web.py /Users/chm/dev/myclick-mobile-web-friendly-product-guide/web
```

The sync updates `web/help/`, copies the Review API function plus its non-routable server helper, and leaves `/.well-known/` and `/join` untouched.

## Review API files

- `api/help-review.js` — Vercel function and OAuth/API router.
- `.help-review-server/review_store.js` — non-routable helper bundled into the function: validation, encrypted sessions, collaborator authorization, GitHub issue/baseline storage.

The endpoint is `/api/help-review?action=<action>`. Static Help is independently usable when the endpoint is disabled.

## One-time GitHub OAuth setup

An owner of `carlheinmostert` must do this once:

1. GitHub → **Settings** → **Developer settings** → **OAuth Apps** → **New OAuth App**.
2. Application name: `myClick Help Review`.
3. Homepage URL: `https://myclick.camera/help/`.
4. Authorization callback URL: `https://myclick.camera/api/help-review?action=callback`.
5. Create the app and generate one client secret.
6. Keep the client id and secret out of git and chat transcripts.

The app requests `repo` because the conversation store is a private repository. Successful OAuth alone is insufficient: the API also verifies collaborator permission on every session use.

## Vercel environment

From the `web/` deploy root linked to project `myclick-web`, add these to **Production** and **Preview**:

```bash
vercel env add GITHUB_OAUTH_CLIENT_ID
vercel env add GITHUB_OAUTH_CLIENT_SECRET
openssl rand -base64 48 | vercel env add HELP_REVIEW_SESSION_SECRET production
vercel env add HELP_REVIEW_ENABLED
```

Enter `true` for `HELP_REVIEW_ENABLED`. Add the generated session secret separately for Preview if previews need live OAuth; each environment may have its own secret.

Vercel’s project settings must use the `web` directory as the project root. Never use a public `NEXT_PUBLIC_` or `VITE_` prefix for these values.

## Fail-closed deployment

If OAuth credentials are unavailable:

1. deploy the static and API files with `HELP_REVIEW_ENABLED` absent or `false`;
2. the endpoint returns `404`;
3. ordinary public Help behaves normally;
4. `?review=1` reports that Review Mode is unavailable without exposing private data.

Do not substitute a shared password, query token, browser-stored GitHub token, or anonymous issue proxy.

## Verification

```bash
curl -i https://myclick.camera/help/
curl -i 'https://myclick.camera/api/help-review?action=session'
```

Expected before OAuth enablement: Help `200`; Review endpoint `404`.

Expected after enablement: Help `200`; session returns `{"authenticated":false}` without private fields. Then open `/help/?review=1`, sign in, toggle Review Mode, create and resolve a marked test thread, and close the test issue after confirming it is not present in `/help/pack/pack.json`.
