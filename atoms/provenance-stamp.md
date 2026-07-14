---
id: provenance-stamp
title: The provenance stamp on every photo
hubs: [photographing, legal]
screens: [capture-review, import-review, settings, help]
roles: [photographer, school-staff, admin]
intents: [provenance-stamp]
summary: Every developed photo carries a small, identity-free record of the consent context, readable back on-device.
---

Every photo myClick develops — whether you captured it in the app or imported it — carries a small, **identity-free** stamp written into the file's own metadata. It records the obscure mode, the opaque Click ids that set the recognition context (ids only, never names), the kept and obscured face counts, the develop timestamp, and the app version.

It says *what consent context this photo was developed under*, without naming a single child.

**It is a marker, not court-proof.** Where a downstream pipeline strips metadata — a social upload, some export tools — the stamp is simply **absent**. myClick never reports that as "tampered", because a missing stamp and a forged one are not the same thing, and we will not pretend otherwise.

An on-device report reads the stamps back and resolves the Click ids to names locally, on your device — so the names stay where they always were, with you.
