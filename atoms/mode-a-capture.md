---
id: mode-a-capture
title: Mode A — capture in myClick
hubs: [photographing, school]
screens: [camera, capture-review, help]
roles: [photographer, school-staff]
intents: [mode-a-capture]
summary: Shoot in the myClick camera; recognition follows your can_capture Clicks and premises; finished shots land on the Light Table.
---

**Mode A** means the photo or video is taken with the myClick camera.

Recognition set = your accepted `can_capture` Clicks, filtered by active premises. Viewfinder chip shows contributors; post-shutter review lets you adjust per capture. After processing, the finished result lands on the **Light Table** for review, **My Photos**, or **Publish** — not an automatic dump to Apple Photos.

On-disk honesty matters:

- **Flow A** (frame-accessible capture): the unobscured frame stays in memory, gets processed, and is not kept as a cleartext original you can reopen later.
- **Flow B** (some OS-owned pipelines — certain cinematic / ProRes / slow-mo / Live Photo paired movie cases): iOS may hand the app a finished file. Those originals are held as encrypted scratch with strong protection, tracked, and crypto-shredded after obscuring — not treated as a second photo library.

If a capture mode cannot meet the posture, the product should fail loud rather than silently keep a clear original "for convenience."
