---
id: video-live-photo-expectations
title: Video and Live Photo expectations
hubs: [photographing]
screens: [camera, capture-review, help]
roles: [photographer, school-staff]
intents: [video-live-photo-expectations]
summary: Video and Live Photos are heavier; blur holds across a missed frame, and naming a person in a clip is not built yet.
---

Video and Live Photos are not "a still photo with extra frames" in engineering terms. Some capture paths are OS-owned (Flow B): the system may produce a file myClick must handle as encrypted scratch, then obscure, then shred.

Expectations to hold:

- Someone the clip blurs **stays** blurred on the frames where face detection loses them for a moment. The blur holds their last known position rather than blinking off — a frame the app could not read is a frame it covers.
- Fail-closed still applies across frames — we do not leave a clear stranger face because one frame was hard.
- A clip that is still finishing can be opened and watched while it works: you see the frame being processed, how far along it is, and which stage it is in. myClick finishes one clip at a time, so anything recorded behind a long one waits its turn, and you cannot edit a clip until it is done.

**Naming a person in a clip is not built yet.** Tapping a face on a video, or on a Live Photo, does not offer roster names; naming still works normally on a still photo. You can show someone for the whole clip or blur them again, but showing them is editorial only — it says nothing about who they are, so they stay blurred in anything you publish.

**You do not have to pause first.** Tap the face where you can see it, on a clip that is playing as much as on one that is paused. The clip stops as the menu opens, so the face you are acting on is still the one under your finger.

**The honest limit:** the blur holds through a brief drop, not a long one. If detection loses someone for a sustained stretch mid-clip, frames past the hold can still show them.

For school sports and assemblies, prefer the capture modes your build documents as supported for Mode A; use Mode B when the footage already lives elsewhere.
