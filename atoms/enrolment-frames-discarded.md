---
id: enrolment-frames-discarded
title: Enrolment frames are discarded
hubs: [looking-after-people]
screens: [enrolment, help]
roles: [guardian, member, school-staff]
intents: [enrolment-frames-discarded]
summary: The raw enrolment frames are zeroed after extraction — but one tight encrypted crop per person is kept for audit, recovery, and re-embedding.
---

During enrolment, the app captures several frames to compute an embedding. When extraction succeeds, those **raw frames are discarded** from memory and working storage according to the capture posture — myClick does not keep an enrolment reel or a face photo library.

One thing **is** kept, and it is worth being precise about: a single **tight, encrypted face crop** per consented person — the exact aligned crop the embedding came from. It is stored end-to-end encrypted on your device and mirrored to our server as ciphertext, so it is not quite "nothing is kept." It stays so the owner can audit what the roster learned, so myClick can flag when enrolment has gone stale, so faces can be re-embedded on a model upgrade, and so enrolment survives a lost phone. The fuller story is in [what enrolment stores](what-enrolment-stores).

If enrolment fails partway, follow the in-app retry. Do not screenshot enrolment frames "as backup" into a shared staff chat; that recreates the problem myClick is trying to avoid.
