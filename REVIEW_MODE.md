# Help Review Mode

## Table of contents

1. [Purpose](#purpose)
2. [Trust boundary](#trust-boundary)
3. [Storage model](#storage-model)
4. [Issue schema](#issue-schema)
5. [Anchoring](#anchoring)
6. [Review baselines](#review-baselines)
7. [Workflow](#workflow)
8. [Local use](#local-use)
9. [Actionable notification hierarchy](#actionable-notification-hierarchy)
10. [Public-pack boundary](#public-pack-boundary)

## Purpose

Help Review Mode lets an approved reviewer annotate the rendered Help without turning private review conversation into public content. The static Help remains unchanged for ordinary visitors. Review code only becomes visible after an authenticated session and an explicit Review Mode toggle.

## Trust boundary

- Live entry is GitHub OAuth with `repo` scope.
- Every authenticated API request re-checks the signed-in user against the private `carlheinmostert/myclick-help` collaborator permission endpoint.
- The GitHub access token is held only inside an authenticated-encrypted, `HttpOnly`, `Secure`, `SameSite=Lax` cookie. It is never returned to JavaScript or browser storage.
- OAuth state is authenticated-encrypted and expires after ten minutes.
- Mutations require a per-session CSRF token and are rate-limited per warm serverless instance. GitHub applies the durable API rate limit.
- `HELP_REVIEW_ENABLED=true` and complete credentials are required. Missing configuration fails closed.
- Local mode uses the existing `gh` credential server-side. The browser receives no GitHub token.

## Storage model

Private GitHub issues are the durable store. The Review drawer renders the original annotation and every reply inline, so the normal review conversation does not require leaving Help.

- One normal issue per annotation, labelled `help-review` and either `help-review:fix-this` or `help-review:discuss-this`.
- Agent replies are ordinary issue comments.
- Authenticated reviewers can post ordinary issue comments from the drawer. The same guarded endpoint is used by local `gh` mode and live OAuth mode.
- `help-review:ready` means the agent reply/change is ready for the reviewer.
- `help-review:awaiting-carl` and `help-review:awaiting-agent` explicitly identify who owns the next move. New threads and Carl's Review Mode replies move to `awaiting-agent`; an agent answer/change removes that label and adds `awaiting-carl` plus compatibility label `help-review:ready`.
- The reviewer closes the issue to resolve that thread.
- One private system issue named `[Help review] Reviewer baselines`, labelled `help-review:system`, stores a JSON map of atom review baselines.

The baseline issue is deliberately separate from content PRs and the public pack. GitHub is already the private, access-controlled durable system; a second database would add operational and privacy surface without improving the workflow.

## Issue schema

Every review issue begins with a machine-readable HTML comment:

```json
{
  "schemaVersion": 1,
  "compositionId": "atom:what-myclick-is",
  "atomId": "what-myclick-is",
  "blockId": "b-123456789abc",
  "quote": "exact selected words",
  "prefix": "up to 48 characters before",
  "suffix": "up to 48 characters after",
  "mediaIdentity": "",
  "packVersion": "0.4.0",
  "contentHash": "sha256",
  "originalSnapshot": "complete original block",
  "type": "fix-this",
  "pageUrl": "https://myclick.camera/help/atom.html?id=what-myclick-is"
}
```

The human note and quoted original snapshot follow as Markdown. API validation constrains ids, hashes, sizes, annotation types, target repository, replies, and close transitions. Before either a reply or close mutation, the API fetches the target issue and verifies the private repository's schema metadata plus `help-review` and annotation-type labels. System and ordinary issues are rejected.

GitHub issue and comment content is treated as untrusted. The drawer builds text nodes and permits only plain text plus explicit `http` and `https` links; it never injects issue Markdown or HTML.

## Anchoring

`review-blocks.json` is the checked-in stable-id registry. The pack builder reconciles each composition’s semantic blocks against the previous snapshots:

1. exact content and element type;
2. similarity match for ordinary edits;
3. a new stable id for a genuinely new block.

Rendered semantic blocks carry `data-help-block-id` and a content hash. Threads also retain quote, prefix, suffix, original snapshot, pack version, and hash. The client first resolves the stable id, then quote plus context, then quote alone. Anything unresolved remains in the drawer under **Changed or removed**.

## Review baselines

The unit is an atom. **Mark reviewed** writes the exact atom hash, pack version, reviewer, and block snapshots. Merely opening or scrolling does nothing.

The dashboard calculates:

- Not reviewed
- Reviewed
- Changed since review
- Open comments
- Ready for your review

Changes are cumulative from the last explicit baseline. Only changed blocks receive a side marker. Their details expose a word-level before/after diff; removed blocks remain in private baseline and thread storage.

## Workflow

1. Reviewer creates a `Fix this` or `Discuss this` thread.
2. Invoke `help-handle-comments`.
3. Fixes go to one Help branch/PR and preview; discussions receive an issue reply.
4. Agent comments include what changed, before/after, PR and preview links, then adds `help-review:ready`. These comments appear directly in the Review drawer.
5. Reviewer reads and replies in the drawer, refreshes the conversation there when needed, and accepts by closing the thread in Review Mode. **View on GitHub** remains a secondary escape hatch.
6. Invoke `help-publish-approved` as a separate explicit action. Closing the final thread never merges or publishes automatically.

## Local use

Prerequisites: authenticated `gh` access to the private Help repo.

```bash
gh auth status
npm run review
```

Open the printed `127.0.0.1` URL inside Cursor. Open a numbered marker or **Open comments** to read the complete conversation, reply, or refresh without leaving the atom. Local and live clients use the same `/api/help-review?action=...` contract and the same issue/baseline schemas.

## Actionable notification hierarchy

Review badges count unique work Carl still owes, not open-comment volume and not every atom that has never been reviewed.

An action exists only when one of these is true:

1. an open thread is explicitly `help-review:awaiting-carl` (legacy `help-review:ready` is treated the same);
2. a block differs from the atom's last explicit **Mark reviewed** baseline;
3. a `Discuss this` thread is explicitly awaiting Carl.

Closed threads, never-reviewed atoms, and discussions awaiting the agent contribute zero. If an awaiting-Carl thread is anchored to a block that also differs from baseline, the thread owns that review action and the changed-block representation is suppressed. Multiple genuinely separate threads remain separate actions.

Deterministic IDs make this deduplication inspectable:

- thread: `thread:<issue-number>:awaiting-carl`;
- changed block: `changed:<atom-id>:<block-id>:<baseline-hash-or-none>:<current-hash>`;
- removed baseline block: `orphan:<atom-id>:<removed-block-id>:<baseline-hash>:removed`.

Each unique leaf rolls upward through current pack membership: block → atom → every hub containing that atom → global Review Mode chrome. The badge never clears on glance. Replying moves ownership to the agent, resolving closes the thread action, and **Mark reviewed** replaces the changed-block baseline. Counts recalculate after every mutation and refresh.

Navigation follows the same tree. Global count opens Help home with Review Mode preserved; home hub badges open the affected hub; atom badges open the first actionable block/thread; atom-level Previous/Next attention controls traverse actionable destinations. Removed anchors land at the focusable **Changed or removed** destination and remain in the drawer.

The browser fetches the private dashboard only after collaborator authentication and Review Mode activation. Turning Review Mode off removes counts, private-state markers, deep-link rewrites, and accessibility announcements from the DOM. Badge text caps visually at `99+`, while its accessible label retains the exact count.

## Public-pack boundary

The public pack includes stable rendering ids and content hashes because they are content structure, not reviewer data. It contains no issue numbers, comments, selected quotes, reviewer identities, baselines, GitHub URLs, or review state. A build test scans for the private schema marker and review labels.
