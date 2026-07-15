# Handoff — Help voice + grounding run (autonomous), 2026-07-15

What started as "fix the `click-categories` atom's voice" became (1) a voice + grounding **direction for all atoms**, and (2) the discovery that the grounding **pipeline already exists**. This is where things stand.

## 1. Merged to `main` (myclick-help) — not deployed

- **#87** — `click-categories` rewritten in plain decision-support voice, grounded to the real `ClickCategory {family, school→"Organisation", peer}`. Replaces the hallucinated "family/class/marketing".
- **#86** — `AUTHORING_STANDARD.md` (repo root): the agreed direction — **voice** (plain, cut anything that doesn't change what the reader does), **grounding** (every claim traces to an acknowledged fact), **accuracy** (agent-authored contracts → load-bearing facts are *test-anchored*).

Nothing was deployed — see §5.

## 2. Open PRs awaiting your review

- **myclick-help #88** — content scrub: corrected `creating-a-click`, `what-is-a-click`, `capturer-acl-symmetric-vs-asymmetric` to the real categories; **removed `class-vs-marketing-click`** (built entirely on two non-existent categories) with full reference cleanup (82→81 atoms, validation green). **Removing a live public atom needs your explicit OK before merge.**
- **myClick #798** — ADR-0037 amendment: agent-authored contracts confer no authority → a pre-projection accuracy stage (test-anchored load-bearing facts + adversarial verification). Proposal, based on `main` (only branch the ADR lives on).
- **myClick #800** — pgTAP `0026` capture-ACL test + a `db-tests.yml` CI workflow, based on `integ/light-table-wave-july` (where the CI infra lives). **The test PASSES locally** (Docker + Supabase, migrations 0001–0051): `create_click` → creator `can_capture=true` for all three categories; `admit_member` → `true` for peer/family, **`false` for school**. Confirms migration 0026's per-category capture ACL. Two caveats in §4.

## 3. The big correction — the grounding pipeline is already BUILT

ADR-0037's pipeline is **not** unbuilt. It is fully built and backfilled on **`integ/light-table-wave-july`** (merged **PR #690**, "Build structured Help contracts and full feature backfill", 2026-07-10):

- `help-contracts/schema/v1.json` (source schema), `scripts/help_contracts.py` (projector), `help-contracts/generated/app-contracts.json` (projection), `help-contracts/inventory.yaml`, discrepancy records
- `.github/workflows/help-contracts.yml` (the "Help contract" CI gate) and `.github/workflows/help-projection-sync.yml` (cross-repo sync)
- ~20 per-module `help-contract.yaml` files, including `ios/MyClick/Clicks/help-contract.yaml` (`clicks-membership-premises`)

It lands on `main` when that integration wave promotes. The mid-run planning agent concluded "unbuilt" because it only checked `main` + worktrees, not the integration branch. **Consequences of the correction:** I **closed #799** (my own agent's PR — it forked a *separate* `docs/contracts/` schema) and **cancelled the projector build** (redundant).

## 4. The genuine gap (net-new value of this run)

The existing `clicks-membership-premises` contract says only *"a Click … with a category"* — it does **not** cover: the three categories, **family-cannot-stream**, or the **per-category capture ACL**. And **no test asserts the ACL** (verified: `AccountProvisionerTests` checks only the category value + the creator's own flag).

- **#800's pgTAP test** closes exactly this — and **passes locally**, confirming school→`can_capture=false`, peer/family→`true`. Genuinely missing from the shipped system. **Caveat:** the `db-tests.yml` gate it adds will stay **red** until a *pre-existing* migration-history bug is reconciled — a clean `supabase start` fails on the streaming/audit migrations at/after `0052` (one migration's own comment: an object "already exists live on staging"). Same blocker `ios-ci.yml`'s SQL gate already hits; the test logic itself is green (verified on the 0001–0051 prefix). Also: the runner uses `psql -v ON_ERROR_STOP=1 -f` (the repo's actual test style — all 15 existing tests are assert+rollback, not TAP), not `supabase test db`.
- **Correct way to ground `click-categories`** (do NOT re-fork a schema): add these facts to the **existing** `ios/MyClick/Clicks/help-contract.yaml`, using `help-contracts/schema/v1.json`, anchored to:
  - `capture-acl-by-category` (load-bearing) → #800's `0026` test (passing locally)
  - `family-cannot-stream` (load-bearing) → **still needs a pgTAP test** (streaming RPC refuses a family Click; migration 0052)
  - `three-categories`, `family-auto-and-hidden`, `create-presets` (ordinary) → code evidence
  - The grounded fact wording is preserved in the **closed #799** for reference.

## 5. Only you can do these

1. **GitHub App + 2 Actions secrets** — the `help-projection-sync.yml` cross-repo workflow needs them installed to run. Owner-only; this is the real activation gate.
2. **Review/merge #88** (incl. the `class-vs-marketing-click` removal) and **#798**.
3. **Deploy decision** — I did **not** deploy. The content fixes are on `main` but not live. Deploying now would put "Organisation" live while the app still shows "School" (rename in flight elsewhere). Deploy `myclick-web` when ready via the `help-deploy-site` skill.

## 6. Corpus cleanup still outstanding

- ~8 more school-hub atoms still contain "class Click" / "school marketing Click" wording.
- Jargon frontmatter **titles** (e.g. `Capturer ACL: symmetric vs asymmetric`, `Asymmetric ACL for staff`) — bodies fixed, titles/ids not.
- Add the category facts to the existing Clicks contract (§4) once the integ wave and the two pgTAP tests are in.

---
*Merged this run: #86, #87. Open for review: #88 (myclick-help), #798 + #800 (myClick). Closed: #799. Cancelled: standalone projector. Not done (yours): GitHub App + secrets, deploy, PR reviews, the post-0052 migration-history fix that unblocks the db-tests CI gate.*
