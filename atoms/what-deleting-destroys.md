---
id: what-deleting-destroys
title: Deleting a person destroys their data
hubs: [looking-after-people, legal]
screens: [roster, click-members, settings, help]
roles: [guardian, admin, school-staff]
intents: [what-deleting-destroys]
summary: Delete a person and their embedding and encrypted crop are crypto-shredded on device and server — nothing recoverable.
---

Deleting a person is not a soft hide. It destroys that person's **content key** — the single key their biometric material was sealed with — and shredding that key crypto-shreds everything it protected: their face embedding, their name, and their one encrypted face crop, together.

That happens in **both** places at once — on your device, and on our server, where the wrapped key is nulled and the stored object deleted. There is no orphaned copy left behind: deletion is one-to-one with the person, and the app reconciles it to empty on every launch. Once it is done, nothing about that person is recoverable.

**The honest limit:** this reaches everything myClick still holds — but it cannot reach a photo that has already left. A shot developed to Apple Photos, exported, printed, or already published to other members' devices is out of reach. Deleting the person stops all future recognition of them and destroys the biometric; it does not claw back copies that are already gone. That is the same forward-only truth as [revocation](revocation-forward-only).
