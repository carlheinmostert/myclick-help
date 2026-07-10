---
name: help-whiteboard-diagram
description: >-
  Create or redraw myClick product-guide diagrams in the locked lo-fi
  whiteboard (hand-drawn teaching) style. Use when adding Help diagrams,
  refreshing stale guide graphics, iterating diagram style tokens, or when
  Carl asks to redraw / restyle product-guide SVGs.
---

# Help whiteboard diagram

## Table of contents

1. [When to use](#when-to-use)
2. [Locked style](#locked-style)
3. [Create a new diagram](#create-a-new-diagram)
4. [Registered concept icons](#registered-concept-icons)
5. [Iterate / redraw later](#iterate--redraw-later)
6. [Restyle after brand finalizes](#restyle-after-brand-finalizes)
7. [Do not](#do-not)

## When to use

- New atom needs a **diagram** (relationships / flows) — not a UI screenshot
- Existing Help SVG is stale, wrong, or Carl wants a redraw
- Brand tokens change and diagrams need a **token pass** (not a conceptual rewrite)

Full rules + tokens: [STYLE.md](STYLE.md). SVG stroke vocabulary: [kit.svg](kit.svg).
Canonical lock mockup may still live in the myClick AB worktree (`docs/mockups/help-whiteboard-diagram-style.html`); STYLE.md here is authoritative for new diagrams.

**Home:** `myclick-help` (this repo). Do not invent a second diagram language.

## Locked style

- **Lo-fi hand-drawn whiteboard** — teaching theme, marker on board
- **Diagrams = ideas**; **screenshots = real controls** (never fake iPhone chrome)
- Labels: Caveat (or equivalent handwritten feel); body UI copy stays Source Sans / product fonts
- Colours via CSS/SVG variables only — see STYLE.md (`--marker` is temporary, not coral, not final brand)
- One idea per figure; max ~5–7 labels; alt text required
- Prefer **SVG** so redraw/restyle is cheap

## Create a new diagram

1. Read [STYLE.md](STYLE.md) and skim the lock mockup.
2. Write a one-sentence **teaching point** (if you need two sentences, split into two diagrams).
3. Draft SVG using [kit.svg](kit.svg) primitives (wobbly box, circle, arrow, stick figure, accent stroke).
4. Set `role="img"` + meaningful `aria-label` / `<title>` (Assistant + a11y).
5. Preview via local static server from the mockups or help assets folder; open in Cursor browser.
6. Wire into the atom as a media id (when the help corpus exists); keep source SVG in the help repo `assets/diagrams/`.

## Registered concept icons

When a diagram names a real in-app control or defined product concept, look it up in `concept-icons.yaml` and reuse the registered Help symbol from `assets/icons/`. Keep it small and subordinate to the teaching flow.

The registry does not turn a diagram into fake UI. Preserve the hand-drawn board, arrows, and relationships; do not add phone chrome or imply that a Help fallback is the exact app glyph. SF Symbol-backed concepts use the registered legal web fallback, while myClick-owned custom drawings use their registered adaptation or exact asset.

## Iterate / redraw later

When Carl says “redraw X” or style drifts:

1. Open the existing SVG + the atom’s teaching point (do not change the point unless asked).
2. Re-apply STYLE.md — fix out-of-style bits (fake UI, too many labels, wrong accent).
3. Keep the same **media id** if the meaning is unchanged; bump asset hash / file when publishing the pack.
4. Re-preview on localhost; show Carl before publishing.
5. If the **method** itself changes (new rules), update STYLE.md + the lock mockup **in the same change** as the first redraw that uses the new rules — never leave skill and mockup disagreeing.

## Restyle after brand finalizes

1. Update CSS variables in STYLE.md + lock mockup (`--marker`, board, ink).
2. Batch-replace variable values in SVG sources (do not hand-recolour paths to hex).
3. Do **not** redraw every diagram unless shapes themselves are wrong.
4. Still no coral (`#FF6B35` / homefit accent).

## Do not

- Draw fake phone bezels, shutter buttons, or UI that pretends to be a screenshot
- Use emoji, glow, purple gradients, or dense “infographic” clutter
- Put legal/Privacy Policy prose into a diagram
- Author diagrams only as raster PNG when SVG will do
- Change the locked style casually mid-corpus — update STYLE.md + mockup first
- Redraw a registered product concept with a competing ad hoc icon
