---
name: help-publish-approved
description: >-
  Explicitly publish an approved myClick Help review batch. Use when Carl says
  “publish approved changes”, names an approved Help review PR/batch, or when
  Review Mode queues a Publish request for an atom whose Fix this batch is
  closed.
---

# Publish approved Help changes

## Table of contents

1. [Required authorization](#required-authorization)
2. [Frontend trigger](#frontend-trigger)
3. [Acceptance gate](#acceptance-gate)
4. [Merge and sync](#merge-and-sync)
5. [Production verification](#production-verification)

## Required authorization

This skill is a distinct publish action with two independent gates:

1. **Content approval** comes from Carl resolving/closing every relevant thread in the Help full-atom comparison.
2. **Publish authorization** comes from Carl explicitly invoking this skill in chat **or** clicking **Publish** in Review Mode atom chrome (which writes a durable `kind: publish` workflow request).

An issue closing, the last issue closing, a `help-review:ready` label, a passing preview, or a GitHub PR review is not publish authorization. Carl does not use GitHub's **Review changes → Approve** action. Never ask him to approve the PR in GitHub; the PR is plumbing and an audit trail.

## Frontend trigger

Review Mode **Publish**:

- Enabled only when every **Fix this** thread for the candidate batch PR on that atom is closed, and a durable comparison points at that still-open Help PR.
- Queues `kind: publish` into `[Help review] Workflow requests` and fires `repository_dispatch` (`help-review-workflow`).
- Honest timing copy: usually ~3–8 minutes.
- Does not advance **Mark reviewed** baselines.

When picking up a queued publish request, set its status to `publishing`, run this skill for the recorded pull request / issue list, then mark the request `ready` (done) or `failed`.

Live Help is always a full pack. “Publish this topic” means publish the approved batch PR that carries that atom’s accepted changes — never splice a single atom into production by hand. Prefer batches that came from one atom-scoped Build so the button stays truthful.

## Acceptance gate

1. Identify the Help PR and all review issue numbers it handles (from the Publish request payload and/or PR body).
2. Confirm every relevant `fix-this` thread is closed by the reviewer:

   ```bash
   gh issue view NUMBER --repo carlheinmostert/myclick-help \
     --json state,labels,url
   ```

3. Confirm the Help PR is open and mergeable, the comparison-view thread state records Carl's content approval, and all checks pass. Do not query or require GitHub PR approval reviews.
4. Run `npm test`, validation, and pack build at the PR head.
5. Confirm accepted threads are closed, so no `thread:<issue>:awaiting-carl` action survives publication. Remove stale `help-review:ready`, `help-review:awaiting-carl`, and `help-review:awaiting-agent` labels from closed threads if GitHub retained them; closed state is authoritative, but clean labels make ownership auditable.
6. Stop if an included fix thread remains open, checks fail, the PR includes unrelated content, or this skill was not explicitly authorized (chat or queued Publish request).
7. Confirm each Ready fix thread has valid `myclick-help-review-comparison:v1` metadata whose PR/head commit and After pack hash match the batch being published. Never reconstruct or relabel main as the reviewed After version.

## Merge and sync

1. Merge the approved Help PR without bypassing checks.
2. Update local `myclick-help/main`.
3. Run the canonical sync:

   ```bash
   python3 scripts/sync_to_myclick_web.py /path/to/myClick/web
   ```

4. Commit only the intended `web/help/` snapshot and Review API files on the branch that owns `myclick-web`.
5. Push that integration/deploy branch.
6. Deploy `myclick-web` production from its `web/` root.

Never use a force push. Never merge a different open review batch merely because it shares an atom.

## Production verification

Verify:

- `https://myclick.camera/help/` returns `200`;
- `latest.json` reports the approved version/hash;
- the updated atom renders;
- an unauthenticated session exposes no comments, issue numbers, baselines, or reviewer identity;
- Review Mode authentication still fails closed or works for an approved collaborator;
- closed threads no longer contribute actionable badges;
- atoms whose accepted content is still changed from the last explicit baseline remain badged until Carl uses **Mark reviewed**; publishing must never silently advance that baseline;
- closed comparison threads remain historically reproducible from their private snapshots and base/head commits; do not delete the metadata comment when cleaning ownership labels;
- `/.well-known/apple-app-site-association` and `/join/` remain healthy.

Reply on the merged PR with the production URL and pack hash. Do not reopen or rewrite accepted review issues.
