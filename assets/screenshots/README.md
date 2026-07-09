# Screenshots (use sparingly)

## Table of contents

1. [When to use a screenshot](#when-to-use-a-screenshot)
2. [When to use a diagram instead](#when-to-use-a-diagram-instead)
3. [Required metadata](#required-metadata)
4. [Rot and rebuild](#rot-and-rebuild)

## When to use a screenshot

Use a real device screenshot only when the reader must see **which control to tap** on a shipped build — labels, placement, or a settings path that a whiteboard cannot teach honestly.

## When to use a diagram instead

Relationships, flows, and mental models belong in whiteboard SVGs under `assets/diagrams/` (skill `help-whiteboard-diagram`). Do not fake iPhone chrome in diagrams.

## Required metadata

When you add a screenshot, accompany it with a sidecar or pack entry fields:

- `screen:` — stable screen id from `manifest.yaml`
- `capture-build:` — app build / version string
- `captured-at:` — ISO date
- `alt:` — plain-English description (required)

## Rot and rebuild

UI moves. Screenshots rot. Prefer diagrams for durable teaching. When a screenshot is wrong, replace it in the same PR that updates the atom — do not leave a lying image in the pack.
