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

Nothing on the Light Table is reachable from outside your device — it is encrypted and private. A photo leaves the pocket only by a deliberate act: develop it to My Photos, publish it, or shred it. Do nothing and it simply stays put; myClick never auto-develops and never auto-publishes.

**When a shred cannot finish.** Occasionally it can't — the phone locks at the wrong moment, storage is full, a file has gone missing underneath us. When that happens the photo comes back to the Light Table and myClick tells you why it is back. That is the behaviour we want: the photo is still sealed in the pocket where you can try again, and nothing was written out to Apple Photos in the meantime. A shred either finishes or leaves the photo exactly as it was; there is no in-between where a photo looks discarded but the original is still sitting on the phone. Shred a whole selection and you get one message covering however many came back, not one per photo — and the ones that did shred stay shredded.

**Publishing to several Clicks at once is one send.** If part of it fails, use the retry myClick offers you: it re-sends only the Clicks that missed out. Sending the photo again by hand instead starts a fresh send, so a Click that already received it gets a second copy. We chose that on purpose over keeping a running record of who has already been sent what — a stale record would quietly skip a Click that never actually got the photo, and a duplicate you can see and delete is the smaller problem of the two.

myClick is not your forever cloud photo library. Streaming Publish is a Click distribution path; My Photos is how a finished shot leaves the pocket into Photos when you say so.

**Mode A** and **Mode B** both feed the Light Table after processing. Mode B still does not keep the imported original as a second library copy inside myClick — the sealed, obscured result is what you review and route.
