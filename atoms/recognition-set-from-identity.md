---
id: recognition-set-from-identity
title: Recognition set comes from who you are
hubs: [photographing]
screens: [camera, capture-review, clicks-list, help]
roles: [photographer, admin, member]
intents: [recognition-set-from-identity]
summary: Mode A builds the recognition universe from your can_capture Clicks and active premises — not a per-shutter checklist.
diagram: recognition-set-from-identity
---

In **Mode A**, you do not hand-pick "which kids are allowed" at the shutter for every shot. The recognition set is computed from **your identity as photographer**:

- Union of Clicks where you have `can_capture` (accepted).
- Filtered by which of those Clicks are active for the current premises / location rules.

A viewfinder chip shows which Clicks are contributing. After the shutter, review lets you exclude a Click from that capture when you need to.

**Mode B is the exception.** Imports were not taken under your myClick photographer identity, so you **explicitly choose the Click context** at import time. That is the one place the recognition context is a manual choice by design.
