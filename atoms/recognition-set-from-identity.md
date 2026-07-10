---
id: recognition-set-from-identity
title: Recognition set comes from who you are
hubs: [photographing]
screens: [camera, capture-review, clicks-list, help]
roles: [photographer, admin, member]
intents: [recognition-set-from-identity]
summary: Mode A and Mode B build the recognition set from your eligible can_capture Clicks, active premises, and unrestricted Clicks.
diagram: recognition-set-from-identity
---

In **Mode A** and **Mode B**, you do not hand-pick a Click context. myClick builds the recognition set from **your identity as the signed-in photographer**:

- The union of Clicks where you have accepted `can_capture`.
- Filtered to Clicks active at the phone's current premises, plus unrestricted Clicks.

Mode A may refresh that context while you are shooting. Mode B fixes the same context when the batch starts, then uses it for the whole import.
