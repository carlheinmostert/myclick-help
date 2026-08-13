---
id: video-live-photo-expectations
title: Video and Live Photo expectations
hubs: [photographing]
screens: [camera, capture-review, help]
roles: [photographer, school-staff]
intents: [video-live-photo-expectations]
summary: Video and Live Photos are heavier; blur holds across a missed frame, a face shown clear proves itself frame by frame, and Render again re-develops a finished clip under current rules.
---

Video and Live Photos are not "a still photo with extra frames" in engineering terms. Some capture paths are OS-owned (Flow B): the system may produce a file myClick must handle as encrypted scratch, then obscure, then shred.

Expectations to hold:

- Someone the clip blurs **stays** blurred on the frames where face detection loses them for a moment. The blur holds their last known position rather than blinking off — a frame the app could not read is a frame it covers.
- Fail-closed still applies across frames — we do not leave a clear stranger face because one frame was hard.
- A clip that is still finishing can be opened and watched while it works: you see the frame being processed, how far along it is, and which stage it is in. myClick finishes one clip at a time, so anything recorded behind a long one waits its turn, and you cannot edit a clip until it is done.

**Naming a person in a clip is not built yet.** Tapping a face on a video, or on a Live Photo, does not offer roster names; naming still works normally on a still photo. You can show someone for the whole clip or blur them again, but showing them is editorial only — it says nothing about who they are, so they stay blurred in anything you publish.

**You do not have to pause first.** Tap the face where you can see it, on a clip that is playing as much as on one that is paused. The clip stops as the menu opens, so the face you are acting on is still the one under your finger.

**The honest limit:** the blur holds through a brief drop, not a long one. If detection loses someone for a sustained stretch mid-clip, frames past the hold can still show them.

**A face shown clear proves itself, frame by frame.** Deciding once who someone is and then showing every frame of them used to be enough, and a real clip showed why it is not: two people crossed, one slipped behind the other, and the app came out the far side following the wrong person — a stranger shown clear for around nine seconds on the strength of a decision made about somebody else. Now a recognised person is shown clear only on the frames where recognition itself backs it being them: either the frame recognised them outright, or it scored against that person — and only that person — above a bar measured from what strangers actually score. Resembling somebody else in the circle does not count. A dip of a frame or two between solid sightings rides through rather than flickering; anything longer is covered, and a clip has to recognise a face on at least two frames before it treats it as a known person at all. Choosing to show someone yourself is the deliberate exception: that reveals them for the whole clip on your say-so, and they still stay blurred in anything you publish.

**The cost runs the safe way.** Someone the clip correctly recognises can blur for a stretch where the match genuinely drops — a long look away from the camera is the usual case. On those frames the score cannot tell them from a stranger, and myClick covers what it cannot back rather than extending trust across it. That trade is deliberate: an extra blur on the right person costs less than a stranger shown clear.

**Clips finished before this check carry older records.** The check runs when a clip is drawn, not when it was first analysed, so a clip already on your Light Table gets it too when it renders again — but it can only read what that clip's records kept, and records written under the old rule kept less. On such a clip, a stranger who merely resembles someone in the circle can still pass, and that cannot be repaired after the fact, because the measurements that would tell the difference were never kept. A clip only lives on the Light Table until you develop or discard it, which bounds how long this lasts. New recordings keep the right measurements from the start.

**Render again develops a finished clip once more.** A finished clip or Live Photo on the Light Table has a **Render again** action in the toolbar, under Edit. It develops the clip again from the sealed original kept on this phone, applying the app's current obscuring rules to the people it already found — useful when an update has improved those rules, because a clip developed earlier keeps its old treatment until you ask. Asking changes none of your decisions: anyone you chose to show or blur stays exactly as you chose. While the new version develops, the clip wears the same developing treatment as any clip that is finishing, and becomes the new version the moment the work lands. If developing again fails, the clip says so and keeps the version you have, with the choice to try again or keep it. It is not offered on a photo — a photo is corrected in place; there is nothing to develop again — nor on a clip so old it predates the development record it would need. While a clip is still developing, the action waits and says so.

For school sports and assemblies, prefer the capture modes your build documents as supported for Mode A; use Mode B when the footage already lives elsewhere.
