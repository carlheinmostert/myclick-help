---
id: what-enrolment-stores
title: What enrolment stores
hubs: [looking-after-people, getting-oriented]
screens: [enrolment, roster, help, settings]
roles: [guardian, member, school-staff, admin]
intents: [what-enrolment-stores]
summary: Two encrypted artefacts per person — a face embedding and one tight face crop — on your device and mirrored to our server as ciphertext no one at the company can read.
---

For each consented person, the app keeps **two** durable artefacts:

- a **face embedding** — a compact maths vector that recognition compares against; it is not a photo and cannot be turned back into one;
- **one tight, aligned encrypted face crop** — the exact crop the embedding was computed from, never a wider image and never anyone else in frame.

Both are **end-to-end encrypted**. Both live on your device **and** are mirrored to our server as **ciphertext the company cannot decrypt** — there is no plaintext image column anywhere for a staff member, or for us, to open.

Why keep the crop at all? Three honest reasons: so the owner can **audit** what the roster actually learned about a person; so enrolment **survives a lost or replaced phone**; and so faces can be **re-embedded** if the matching model is upgraded, without dragging everyone back for a fresh enrolment.

It is still **not** a browsable gallery for staff or for the company — only your device holds the keys — and the crop is **crypto-shredded** together with the embedding when you delete the person.

Names and membership metadata exist so humans can administer the Click. Treat displayed names as editable labels, not legal identity documents.

If you need the formal data map, read the Privacy Policy. This atom is the plain-English version for guardians.
