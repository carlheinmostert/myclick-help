# Help Review Mode

## Table of contents

1. [Purpose](#purpose)
2. [Trust boundary](#trust-boundary)
3. [Storage model](#storage-model)
4. [Issue schema](#issue-schema)
5. [Anchoring](#anchoring)
   - [In-context comments](#in-context-comments)
6. [Atom review lifecycle](#atom-review-lifecycle)
7. [Review baselines](#review-baselines)
8. [Workflow](#workflow)
9. [Local use](#local-use)
10. [Actionable notification hierarchy](#actionable-notification-hierarchy)
11. [Full-atom comparison](#full-atom-comparison)
12. [Retention and recovery](#retention-and-recovery)
13. [Public-pack boundary](#public-pack-boundary)

## Purpose

Help Review Mode lets an approved reviewer annotate the rendered Help without turning private review conversation into public content. The static Help remains unchanged for ordinary visitors. Review code only becomes visible after an authenticated session and an explicit Review Mode toggle. The toggle defaults to **off** when no preference is stored; an explicit on/off choice is remembered for the browser tab session. An issue deep link (`?issue=<number>` with `review=1`) is treated as intent to enter Review Mode and turns the preference on. `?review=1` alone only surfaces the sign-in prompt or the toggle — it does not claim Review Mode is on. Ready-for-review links land on the **normal atom reading view** with review chrome; the comparison overlay opens only when the reviewer chooses **Show changes** / **Compare full atom**. Comparison defaults to **Updated only** (clean WYSIWYG After reading; **Highlight changes** off) and builds Side by side / Inline panes lazily.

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

- One normal issue per annotation, labelled `help-review` and either `help-review:fix-this`, `help-review:discuss-this`, or `help-review:replace-this`.
- **Replace this** creates a closed audit issue immediately (before/after in the body). It never receives `awaiting-agent` / `awaiting-carl` and does not enter Fix/Build queues.
- Agent replies are ordinary issue comments.
- Authenticated reviewers can post ordinary issue comments from the drawer. The same guarded endpoint is used by local `gh` mode and live OAuth mode.
- `help-review:ready` means the agent reply/change is ready for the reviewer.
- `help-review:awaiting-carl` and `help-review:awaiting-agent` explicitly identify who owns the next move. New threads and Carl's Review Mode replies move to `awaiting-agent`; an agent answer/change removes that label and adds `awaiting-carl` plus compatibility label `help-review:ready`.
- The reviewer closes the issue to discard or accept that thread (**Delete** to get rid of it, or **Resolve thread** when Ready means the fix is accepted). That drops the on-page mark and attention badge; GitHub keeps the issue history. Both controls appear on Ready threads; only Delete appears otherwise. Delete is also available on the hover preview of a marked quote.
- One private system issue named `[Help review] Reviewer baselines`, labelled `help-review:system`, stores a JSON map of atom review baselines.
- Every Ready-for-review fix batch adds a hidden `myclick-help-review-comparison:v1` issue comment. It records PR and deployment identity plus immutable full-atom Before and After snapshots. This is private review metadata and never enters the public pack.
- A comment created against a comparison's After snapshot is a new review issue, linked to the parent Ready issue by structured `reviewContext`. The server copies batch, PR, preview-pack, and commit identity from the validated parent metadata; it does not accept repository or preview URLs from the browser.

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
  "atomSnapshot": {
    "id": "what-myclick-is",
    "title": "What myClick is",
    "hubs": ["getting-oriented"],
    "bodyHtml": "complete rendered atom",
    "contentHash": "sha256",
    "blocks": []
  },
  "type": "fix-this",
  "pageUrl": "https://myclick.camera/help/atom.html?id=what-myclick-is"
}
```

For immediate replacements, `type` is `replace-this` and the metadata also carries `replacement` (the new wording). The human note records before/after; the issue is closed as soon as it is created.

The human note and quoted original snapshot follow as Markdown. New atom comments include the complete atom snapshot, including title and intended hub ids; older v1 issues remain readable and receive a full snapshot when their next Ready batch is recorded. API validation constrains ids, hashes, sizes, annotation types, target repository, replies, and close transitions. Before either a reply or close mutation, the API fetches the target issue and verifies the private repository's schema metadata plus `help-review` and annotation-type labels. System and ordinary issues are rejected.

Comments made in a comparison add this server-derived object to the ordinary annotation metadata:

```json
{
  "reviewContext": {
    "kind": "comparison-after",
    "parentIssueNumber": 16,
    "batchId": "review-2026-07-10",
    "pullRequest": {},
    "preview": {},
    "commits": {}
  }
}
```

The create endpoint accepts only `comparisonSide: after`. It reloads and validates the parent review issue and its durable comparison comment, requires that the parent is open and awaiting Carl, and resolves the requested block or diagram against `after.atom`. Selected quote context and media identity must exist in that snapshot. A forged Before target, arbitrary block, stale quote, client-supplied URL, or atom absent from the durable After snapshot fails closed. A new atom does not need baseline pack membership because the durable After snapshot is the authority.

Ready batches add a second machine-readable comment:

```json
{
  "schemaVersion": 1,
  "batchId": "review-2026-07-10",
  "atomId": "what-myclick-is",
  "issueNumber": 8,
  "pullRequest": {
    "number": 12,
    "url": "https://github.com/carlheinmostert/myclick-help/pull/12"
  },
  "preview": {
    "baseUrl": "https://myclick-…-carlheinmosterts-projects.vercel.app",
    "packUrl": "https://myclick-…-carlheinmosterts-projects.vercel.app/help/pack/pack.json",
    "packSha256": "sha256"
  },
  "commits": {
    "base": "40-character Git commit",
    "head": "40-character Git commit"
  },
  "before": {
    "source": "last-reviewed",
    "atom": {}
  },
  "after": {
    "atom": {}
  },
  "createdAt": "ISO-8601"
}
```

The Review API accepts only the private Help repository's validated review issues. Preview URLs must be HTTPS on `myclick.camera` or this project's exact Vercel preview-host shape; pack paths must be under `/help/pack/`. Credentials, deceptive suffixes, localhost, private IPs, and arbitrary hosts are rejected. The server never follows the preview URL while serving comparison data, so it has no SSRF path. For an awaiting-Carl or awaiting-agent thread, the private dashboard derives a small `targetAtom` object (`id`, sanitized `title`, current-manifest `hubs`, optional `articles` reading-path ids) from the validated durable `after.atom` or issue-body snapshot; a validated annotation snapshot is the fallback. Unknown hubs/articles and malformed target identity fail closed.

GitHub issue and comment content is treated as untrusted. The drawer builds text nodes and permits only plain text plus explicit `http` and `https` links; it never injects issue Markdown or HTML.

## Anchoring

`review-blocks.json` is the checked-in stable-id registry. The pack builder reconciles each composition’s semantic blocks against the previous snapshots:

1. exact content and element type;
2. similarity match for ordinary edits;
3. a new stable id for a genuinely new block.

Rendered semantic blocks carry `data-help-block-id` and a content hash. Threads also retain quote, prefix, suffix, original snapshot, pack version, and hash. The client first resolves the stable id, then quote plus context, then quote alone. Anything unresolved remains in the drawer under **Changed or removed**.

### In-context comments

Comments live on the marked text. The primary path is not a global comments dump.

1. Open threads highlight their quoted range on the atom body (Fix and Discuss use distinct mark colours). Inline `#N` pins are off — the issue number appears in the hover preview meta only.
2. Hover or focus a mark to open an in-context preview card: quote, Fix/Discuss type, one-line summary, author/time, and **Open thread**.
3. **Open thread** opens the right drawer scoped to that one issue. Clicking a mark never dumps every conversation on the atom.
4. New comments: select text → **Fix this** / **Discuss this** / **Replace this** → a fixed right-gutter composer (same rail as the thread drawer; always in viewport with Cancel / Create thread reachable without scrolling). The selected quote stays in the panel; a dashed connector may point back to the selection when the pin is reliable. Click outside the composer or press Escape cancels compose (thread drawer stays until explicit close). After Fix/Discuss create, the sticky mark appears and the scoped drawer opens for that issue. **Replace this** shows the original quote read-only plus an editable replacement field; on submit it updates the visible atom body immediately (optimistic), writes the change into the atom markdown source on local Review (`:8767`), rebuilds the pack so refresh keeps it, and files a closed `replace-this` audit issue. Anchored replace fails loud if the quote is missing or the block hash drifted. Production/OAuth Review still records the audit issue but does not edit the live published pack — shipping that edit still goes through the normal Help Publish / branch merge path. Replace this is not offered on comparison After panes.
5. Atom bar **Browse all** is a quiet secondary escape hatch that lists every thread on the topic (orphans / triage). It replaces the old primary **Open comments** control.
6. Atom bar exposes **Start review** / **Approve**, **Build**, **Cancel Build** (while Waiting for agent or Build is queued/building), and **Show changes**. **Publish** lives on Help home while Review Mode is on (ships Approved-but-unpublished). **Mark reviewed** is removed.

## Atom review lifecycle

Each atom has a durable master status. Global **Review Mode on** only unlocks tools — it does **not** put every atom In review.

```mermaid
stateDiagram-v2
  direction TB
  [*] --> Approved: live atoms start here
  [*] --> RequireReview: system: new atom
  Approved --> RequireReview: system: agent changed content
  RequireReview --> InReview: Start review
  Approved --> InReview: Start review
  RequireReview --> InReview: Fix this
  RequireReview --> InReview: Discuss this
  RequireReview --> InReview: Replace this
  Approved --> InReview: Fix this
  Approved --> InReview: Discuss this
  Approved --> InReview: Replace this
  state InReview {
    [*] --> YourTurn
    YourTurn --> WaitingForAgent: Build
    WaitingForAgent --> YourTurn: system: Ready
    WaitingForAgent --> YourTurn: Cancel Build
    YourTurn --> YourTurn: Fix this
    YourTurn --> YourTurn: Discuss this
    YourTurn --> YourTurn: Replace this
    YourTurn --> YourTurn: Fix it now
    YourTurn --> YourTurn: Delete
    YourTurn --> YourTurn: Resolve thread
    YourTurn --> YourTurn: Show changes
    WaitingForAgent --> WaitingForAgent: Show changes
  }
  InReview --> Approved: Approve
```

| Master | Meaning |
|--------|---------|
| **Approved** | Steady state for live atoms; good to leave alone |
| **Require review** | New atom (never approved) or agent changed content on an Approved atom |
| **In review** | Session open; sub-turn is **Your turn** or **Waiting for agent** |

| Control | Where | Effect |
|---------|--------|--------|
| **Start review** | Atom | → In review (Your turn) from Approved or Require review |
| **Fix this** / **Discuss this** / **Replace this** | Atom | Enter In review (Your turn) if not already; stay In review once inside |
| **Build** | Atom | → Waiting for agent (still In review) |
| **Cancel Build** | Atom (while Waiting for agent / Build queued or building) | Drop durable Build queue for this atom (`cancelled`); → Your turn; stay In review; open Fix this stays |
| system **Ready** | — | Waiting for agent → Your turn |
| **Approve** | Atom | → Approved; blocked while open Fix this or Ready remain; Discuss may remain |
| **Publish** | **Home** (Review Mode on) | Ship Approved-but-unpublished batches to live Help |

Outline icons: **Approved** / **Require review** / **In review** (**Your turn** | **Waiting for agent**).

Lifecycle state is stored with the reviewer baselines system issue (`status`, `turn`, plus the content-hash snapshot written on **Approve**). Legacy “reviewed” baseline stamps migrate to **Approved** (or **Require review** when the hash no longer matches); open Fix/Discuss threads and waiting-agent work migrate into **In review**.

## Review baselines

The unit is an atom. **Approve** writes the exact atom hash, pack version, reviewer, block snapshots, full atom snapshot, and `status: approved`. Merely opening or scrolling does nothing. **Start review** opens a session without advancing the approved hash.

The dashboard still surfaces attention leaves (Ready threads, changed blocks vs last approval). Lifecycle icons are separate from the red awaiting-Carl badge count.

## Workflow

1. New atoms start in **Require review**. Live pack atoms start **Approved** until an agent content change knocks them to Require review.
2. **Start review**, or the first **Fix this** / **Discuss this** / **Replace this**, places the atom **In review** (Your turn). Global Review Mode alone does not.
3. **Discuss this** is answered in-thread (queued for the agent immediately — it does not wait for Build). After the answer, the reviewer can **Fix it now** to promote that discussion into a `Fix this` brief.
4. **Build** (atom chrome) queues atom-scoped `help-handle-comments` for open **Fix this** only on this atom → Help PR + preview → Ready. Turn flips to **Waiting for agent**. Build does **not** publish. **Cancel Build** drops that durable Build queue (`status: cancelled`), returns the turn to **Your turn**, and leaves open Fix this threads in place — the escape when Build was pressed too soon or Waiting is stuck.
5. When the agent marks work Ready, turn flips back to **Your turn**. Reviewer opens **Show changes**, accepts by resolving Ready threads.
6. **Approve** ends the session → **Approved**, only when no open Fix this / Ready remain (Discuss may remain).
7. **Publish** on Help home (Review Mode on) queues `help-publish-approved` for Approved-but-unpublished batches → live Help. Honest timing: usually ~3–8 minutes.

Chat slash commands `/help-handle-comments` and `/help-publish-approved` remain valid. The atom chrome **Build** button and home **Publish** button write a durable request into the `[Help review] Workflow requests` system issue and fire `repository_dispatch` (`help-review-workflow`). A watching agent picks up **Queued for agent** work; v1 does not claim an unattended cloud rewriter.

Prefer **one Help PR per atom Build** so Publish stays truthful. Live Help is always a full pack; home Publish ships the approved batch PR(s) that carry accepted changes.

GitHub PR approval is not a workflow state. Carl never needs to use **Review changes → Approve**, and agents must never ask him to approve a Help PR in GitHub. The PR exists for implementation plumbing, checks, merge mechanics, and audit history.

## Local use

Prerequisites: authenticated `gh` access to the private Help repo.

```bash
gh auth status
npm run review
```

Open the printed `127.0.0.1` URL inside Cursor. Hover a marked passage for a summary, then **Open thread** for that conversation alone; use quiet **Browse all** only when you need every thread on the topic. Reply, compare, or refresh without leaving Help. A ready-for-review atom URL has `review=1&issue=<number>` and opens the normal atom with review chrome and the scoped drawer for that issue; **Show changes** opens the comparison overlay. Legacy `compare=1` in the URL is ignored for auto-open. For issue #16 locally, use `http://127.0.0.1:8767/index.html?review=1` and `http://127.0.0.1:8767/atom.html?id=navigating-the-app&review=1&issue=16`. The After pane, Updated only, current side of Inline diff, and mobile After toggle all support text selection comments plus contextual diagram/media comments. Before is intentionally read-only. Local and live clients use the same `/api/help-review?action=...` contract and the same issue/baseline schemas.

## Actionable notification hierarchy

Review badges count unique work Carl still owes, not open-comment volume and not every atom that has never been reviewed.

An action exists only when one of these is true:

1. an open thread is explicitly `help-review:awaiting-carl` (legacy `help-review:ready` is treated the same);
2. a block differs from the atom's last explicit **Approve** baseline;
3. a `Discuss this` thread is explicitly awaiting Carl.

Closed threads, never-reviewed atoms that are merely **Require review** with no awaiting-Carl leaf, and discussions awaiting the agent contribute zero to the red badge. If an awaiting-Carl thread is anchored to a block that also differs from baseline, the thread owns that review action and the changed-block representation is suppressed. Multiple genuinely separate threads remain separate actions.

Deterministic IDs make this deduplication inspectable:

- thread: `thread:<issue-number>:awaiting-carl`;
- changed block: `changed:<atom-id>:<block-id>:<baseline-hash-or-none>:<current-hash>`;
- removed baseline block: `orphan:<atom-id>:<removed-block-id>:<baseline-hash>:removed`.

Each unique leaf rolls upward through current pack membership: block → atom → every hub and reading path containing that atom → global Review Mode chrome. There is no separate Review dashboard panel — attention overlays the normal Help UI (home hub/path cards, hub/path outlines, atom chrome). A preview-only atom instead uses its validated private `targetAtom` metadata (`id`, `title`, `hubs`, and optional `articles` reading-path ids from the After pack) and is injected **inline** into the hub outline and reading-path outline it belongs to — not only a disconnected New content strip. Home may still list New content as a fallback discovery surface. Preview-only atoms with open awaiting-agent threads keep the same nav placement so they cannot vanish after Approve. Removed blocks and atoms remain reachable from Browse all; they are never relabelled as new content. The badge never clears on glance. Replying moves ownership to the agent, resolving closes the thread action, and **Approve** replaces the changed-block baseline. Counts recalculate after every mutation and refresh.

Navigation follows the same tree. Global count opens Help home with Review Mode preserved; home hub and reading-path badges open the affected context (two-panel atom with `hub=`/`article=` + `attention=1`); outline badges open the first actionable block/thread; atom-level Previous/Next attention controls traverse actionable destinations. On a two-panel atom, the left outline stays visible — Review chrome stays on the right drawer/composer and does not steal that column, and removed anchors land at the focusable **Changed or removed** destination and remain in the drawer. On every hub/path outline row (and on the atom chrome), Review Mode shows a lifecycle icon: **Approved**, **Require review**, or **In review** (**Your turn** / **Waiting for agent**). A red badge counts active awaiting-Carl issues only. When agent flips threads back to Ready, In review returns to Your turn. **Build** stays on atom chrome; **Publish** is on home.

The browser fetches the private dashboard API only after collaborator authentication and Review Mode activation. Turning Review Mode off removes counts, private-state markers, deep-link rewrites, and accessibility announcements from the DOM. Badge text caps visually at `99+`, while its accessible label retains the exact count. Quote comment marks use a luminous yellow highlight with dark text so selected passages stay readable and obvious.

## Full-atom comparison

Ready-for-review entries open the atom at `atom.html?id=<atom>&review=1&issue=<issue>`. The authenticated comparison endpoint returns the private thread and its durable manifest when the reviewer opens **Show changes**.

- **Before** is the full atom captured from the latest explicit reviewer baseline available when the batch is prepared. If no full baseline exists, it is the full atom captured with the original comment. Legacy threads can be backfilled once from the pack matching their comment baseline. For a genuinely new atom absent from the reviewed pack, its source is `not-present`, the pane explicitly says **Not present in your reviewed version**, and the comparison shows one low-clutter **New content · 1 review item** cue instead of red per-row pins. Previous/Next change navigation is hidden for wholly new atoms because every block would otherwise become a false “change”.
- **After** is the full atom extracted from the exact pack deployed for the PR preview. It is never local main and never a silent fallback to current production.
- Stable block ids align unchanged and changed blocks. A unique content hash is the fallback when an unchanged block's id moved. Added and deleted blocks stay on their respective side.
- Desktop defaults to **Updated only** (the After atom alone), rendered as a clean WYSIWYG reading of the After content. **Highlight changes** is off by default (remembered for the tab session when toggled). With highlighting off, Updated only suppresses teal added/changed rails, change markers, and Previous/Next change navigation so new atoms and ordinary edits read like the published Help. Turning **Highlight changes** on restores that chrome for spotting which blocks moved. Side by side and Inline diff are opt-in mode buttons; their DOM is built lazily on first use, and those modes keep their explicit delta styling. Side by side uses synchronized proportional scrolling, an opt-out toggle, alignment spacers, neutral change markers for existing-atom edits, and Previous/Next controls when those markers are useful. Markers do not visually imply unresolved comments; real thread anchors remain separate.
- Narrow layouts show an explicit Before/After switch. Inline diff and Updated only remain available at every width.
- Annotation is selection-first for text: paragraphs, headings, and lists in After / Updated only / Inline do not show a persistent Comment button. Selecting text opens the existing Fix this / Discuss this toolbar. Diagrams, concept icons, and other media keep a contextual Comment affordance (hover, `:focus-within`, keyboard focus, and a 44px target on coarse pointers) because text selection is impossible.
- Annotation controls bind only to trusted review roots. After and the current side of Inline diff carry durable After block identities; Before never receives create controls. The selection toolbar is viewport-positioned so it stays usable inside independently scrolling panes.
- Durable `diagramSnapshots` (plural; legacy singular `diagramSnapshot` still accepted) render as sanitized interactive SVG in After, Updated only, and Inline from the private issue snapshot alone — no preview network fetch. Hotspots keep ordinary Help return/`from` semantics and stash the comparison URL so review state can be restored.
- Creating an After annotation preserves the selected comparison mode, scroll-sync preference, and highlight-changes preference, refreshes the private dashboard counts, reopens the same parent comparison, and displays the linked child thread without a page navigation.
- The issue conversation, reply composer, and resolve action stay in the comparison panel. Successfully parsed `myclick-help-review-comparison:v1` machine comments are omitted from the visible conversation; malformed structured-looking comments remain visible for diagnosis. Human comments stay in original order. Resolving does not merge or publish. **Approve** remains on the published atom reading view, because advancing an approval baseline against an unmerged preview would be incorrect.
- Pack HTML is rebuilt through an allowlisted DOM policy before insertion. GitHub prose remains plain text plus explicit HTTP(S) links.

If comparison metadata or its durable atom snapshots are missing or invalid, the endpoint returns a clear recovery error. The client must never substitute main or production and label it After.

A direct preview-only link receives a provisional loading shell before authenticated Review Mode initializes. It never renders the ordinary **Topic not found** dead-end. Once Review Mode is on, the client loads the durable comparison **After** atom (issue snapshot — never an expired Vercel preview pack) into the normal atom reading view so title, summary, diagrams, and body appear WYSIWYG with **Start review** / **Approve** / **Browse all** / **Show changes**. If After cannot be obtained, the shell is replaced with a clear error — never an infinite loading state. Review Mode off and unauthenticated public pages neither fetch the private dashboard/comparison nor render `targetAtom` metadata. Comparison is never forced open from the URL; the reviewer opens it from **Show changes**.

## Retention and recovery

Vercel previews are useful provenance, not the durable data store. The private issue comment retains:

- complete Before and After atom payloads, including stable blocks and durable diagram snapshot(s);
- PR number and URL;
- base and head commits;
- preview origin, pack URL, and pack SHA-256;
- batch and issue identity.

The snapshots survive a deleted or protected preview. The Git commits reconstruct the complete source tree, and the pack hash verifies a recovered build. `help-handle-comments` uses `scripts/record_review_comparison.py` after building and deploying the preview pack. Existing issue #8 / PR #12 is supported through the same metadata comment, without merging or closing either item.

## Public-pack boundary

The public pack includes stable rendering ids and content hashes because they are content structure, not reviewer data. It contains no issue numbers, comments, selected quotes, reviewer identities, baselines, GitHub URLs, or review state. A build test scans for the private schema marker and review labels.
