---
id: video-live-photo-expectations
title: Video and Live Photo expectations
hubs: [photographing]
screens: [camera, capture-review, help]
roles: [photographer, school-staff]
intents: [video-live-photo-expectations]
summary: Video and Live Photos are heavier; some paths use encrypted scratch and async review — still fail closed.
---

Video and Live Photos are not "a still photo with extra frames" in engineering terms. Some capture paths are OS-owned (Flow B): the system may produce a file myClick must handle as encrypted scratch, then obscure, then shred.

Expectations to hold:

- Processing can take longer; review may be scrub- or batch-oriented rather than instant.
- Fail-closed still applies across frames — we do not leave a clear stranger face because one frame was hard.
- If a mode cannot meet the privacy posture, it should not silently degrade into keeping clear originals.

Where the finished result goes:

- A finished **video** develops to **My Photos** (your Apple Photos library, or the institutional destination your build ships) and can **Publish** to a Click's Stream — the same routes a still photo takes from the Light Table.
- A **Live Photo** plays in place on the **Light Table**, so you can watch it move without leaving review. Its paired movie is still handled under the same encrypted-scratch, fail-closed rules as any Flow B original.

For school sports and assemblies, prefer the capture modes your build documents as supported for Mode A; use Mode B when the footage already lives elsewhere.
