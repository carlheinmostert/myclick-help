---
id: where-photos-go
title: Where photos go
hubs: [getting-oriented, photographing]
screens: [capture-review, import-review, settings, help, home]
roles: [new, photographer, member, school-staff]
intents: [where-photos-go]
summary: After processing, photos land on the Light Table first — then you deliberately develop to My Photos, Publish to Click streams, shred, or keep reviewing.
---

After Mode A capture or Mode B import finishes processing, the finished photo lands on the **Light Table** — myClick's on-device encrypted review pocket. It does **not** auto-save to Apple Photos.

From the Light Table you choose what happens next:

1. **Keep reviewing** — leave it on the Light Table until you are ready.
2. **My Photos** — a deliberate develop action that writes the finished photo into your Apple Photos library (or the institutional destination pattern your build ships). Local keep, on purpose.
3. **Publish** — send it to one or more Click streams over the E2EE relay so members who chose to receive can see it in-app. That is in-product distribution, not a cleartext cloud album myClick runs for everyone.
4. **Shred** — cryptographically destroy a finished photo you do not want to keep. It is gone from the Light Table for good; there is no recycle bin.

Nothing on the Light Table is reachable from outside your device — it is encrypted and private. A photo leaves the pocket only by a deliberate act: develop it to My Photos, publish it, or shred it. Do nothing and it simply stays put; myClick never sends a photo to My Photos on its own, and never publishes on its own. It may remake the picture of a clip where it lies, as the next section describes — but that is the picture being redrawn in the pocket, never a photo leaving it.

**A tightened rule reaches clips you already finished, and myClick does that part itself.**
Sometimes an app update raises the bar a face has to clear before it is shown clear in a clip. Clips
already sitting on your Light Table were drawn under the old bar, and leaving them there would mean a
clip still showing a face today's rule would cover. So myClick looks over the finished clips and, where
today's rule reaches one, draws it again. It starts this on its own, in the background, the next time
you open the app — it does not wait to be asked, and it does not wait for you to open the Light Table,
so clips may already be working by the time you get there.

Your own decisions ride along. Who is shown and who is blurred is replayed from what the clip already
recorded, not worked out afresh, so anyone you chose to show or blur stays exactly as you chose. The
sealed original is never touched, and a clip only counts as brought up to date once the new version has
actually landed — so force-quitting part-way through loses nothing, and the next launch picks it up.
One kind of clip is deliberately left out: one whose last develop failed, because re-running what has
already failed only fails again. The way back there is the clip's own Retry, and choosing to keep the
version you have settles it — you are not asked about that clip again for that rule, though a later
update that moves the rule again will ask afresh. One consequence worth knowing: a clip whose redraw
failed is no longer held back, so its older picture can be sent out. Holding those back for good would
trap every clip too old to carry a note of which rule it matches, and that is the worse trade.

While a clip is being redrawn it wears the same working look as a clip finishing for the first time —
the grey picture, the progress ring, the stage it is at, and a pause. That grey working picture covers
the version you have; what is on the tile is the picture being made. You can open the clip and page to
it, but you cannot play or scrub it, and you cannot send it out — to a Click, or to My Photos — until it
is done. Same reason for all three: what would play, and what would leave, is the version being replaced,
and out is a one-way door. Throwing the clip away is the exception and stays available: the upward cut
works at any point. If you try to send one out mid-redraw, myClick says so rather than quietly doing
nothing.

**The honest limits.** The check reads only the faces a clip showed clear. It never looks at a face the
clip already covered, so a change to how long a cover is held after someone has left the picture is
invisible to it, and a clip where everyone was covered is recorded as up to date whatever such a change
does. Those clips keep the picture they have. myClick can also tell only that today's rule reaches a
clip, not that the new picture will
come out different — so a clip can be redrawn and look the same. Nothing on screen says a clip is being
brought up to date, or why; there is no notice and no list. And this only ever changes the copy in your
pocket. Anything that already left — saved to My Photos, or published into a Click — keeps the picture
it left with, and is not reached. That is the same forward-only limit that applies everywhere else in
myClick, and it is the reason the bar is worth raising promptly rather than at leisure.

**When a shred cannot finish.** Occasionally it can't — the phone locks at the wrong moment, storage is full, a file has gone missing underneath us. When that happens the photo comes back to the Light Table and myClick tells you why it is back. That is the behaviour we want: the photo is still sealed in the pocket where you can try again, and nothing was written out to Apple Photos in the meantime. A shred either finishes or leaves the photo exactly as it was; there is no in-between where a photo looks discarded but the original is still sitting on the phone. Shred a whole selection and you get one message covering however many came back, not one per photo — and the ones that did shred stay shredded.

**Publishing to several Clicks at once is one send.** If part of it fails, use the retry myClick offers you: it re-sends only the Clicks that missed out. Sending the photo again by hand instead starts a fresh send, so a Click that already received it gets a second copy. We chose that on purpose over keeping a running record of who has already been sent what — a stale record would quietly skip a Click that never actually got the photo, and a duplicate you can see and delete is the smaller problem of the two.

myClick is not your forever cloud photo library. Streaming Publish is a Click distribution path; My Photos is how a finished shot leaves the pocket into Photos when you say so.

**Mode A** and **Mode B** both feed the Light Table after processing. Mode B still does not keep the imported original as a second library copy inside myClick — the sealed, obscured result is what you review and route.
