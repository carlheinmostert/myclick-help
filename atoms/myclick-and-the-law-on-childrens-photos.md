---
id: myclick-and-the-law-on-childrens-photos
title: How myClick helps you meet the law on children's photos
hubs: [legal, school]
screens: [help, settings, join]
roles: [admin, school-staff, guardian]
intents: [myclick-and-the-law-on-childrens-photos]
summary: A plain-English map of your POPIA and GDPR duties for photographing children — what myClick does about each, and what stays the school's job.
layout: reference
---

**This is a plain-English guide to the shape of your obligations, not legal advice.** Confirm specifics with your Information Officer or Data Protection Officer.

myClick does not make you compliant — no app can. What it does is take on as much of the work of protecting children's photos as software honestly can, and show you plainly where the responsibility stays yours.

For each duty the law places on a school photographing children, this guide shows three things:

- **What the law asks** — the duty in plain English (POPIA in South Africa, GDPR in Europe).
- **Where myClick helps** — what the app does about it. A **More…** link goes to a Help page for a feature that is live today. A **Subject to →** link points to work that is planned and tracked, but not built yet.
- **What stays your job** — the part that remains the school's, because it is a decision or an accountability only the controller can hold.

The duties, in order: guardian consent, protecting children specifically, biometrics as special data, collecting as little as possible, using photos only for the agreed purpose, keeping them no longer than needed, letting people withdraw, keeping it secure, telling parents, and accountability.

## 1. Guardian consent to photograph and recognise a child

**What the law asks:** a child's face may only be photographed and recognised with a competent guardian's consent.

**Where myClick helps**

- The Click opt-in is a logged consent action — under our model, the lawful basis for recognising the child, recorded in-app (who, when, which Click) as your evidence it happened.  [More…](consent-what-you-agree)
- The opt-in is bound to the guardian contact the school already holds.  Subject to → [#781](https://github.com/carlheinmostert/myClick/issues/781)
- Consent is captured per publication purpose (public and press default off), not a blanket yes.  Subject to → [#780](https://github.com/carlheinmostert/myClick/issues/780)
- Those purposes are enforced at the two points we control — develop and the Stream.  Subject to → [#780](https://github.com/carlheinmostert/myClick/issues/780)
- Every consent and published photo lands in a per-child evidence trail.  Subject to → [#782](https://github.com/carlheinmostert/myClick/issues/782)

**What stays your job:** being the accountable controller — you decide the purposes and answer to the Regulator. myClick cannot be that for you.

## 2. Extra protection for children specifically

**What the law asks:** children get heightened protection — a child enters recognition only through a guardian, any child not opted in is protected by default, and no photo is disclosed except by a deliberate decision you own.

**Where myClick helps**

- A child is recognised only because a guardian opted them in — never assumed from a class list.  [More…](opt-in-children-roster)
- Staff cannot quietly enrol a child (for example, from a hallway photo) — enrolment runs through the guardian path.  [More…](privacy-for-dependents)
- Any child not opted in is obscured by default (fail-closed).  [More…](fail-closed)
- Every finished photo is held privately on the Light Table — nothing there is externally accessible. It leaves only by a deliberate act: publish it out, or shred it. Do nothing and it stays put; myClick never auto-publishes.  [More…](post-shutter-review)

**What stays your job**

- Deciding your photography policy — which events and children you photograph, and how you handle a child whose guardian has not opted in.
- The publish decision — because a photo leaves the Light Table only when someone deliberately publishes it, the choice of what goes out, and ultimate responsibility for it, is unavoidably yours. Fail-closed lowers the risk; it cannot make the decision for you.

## 3. Biometrics are special-category data

**What the law asks:** a child's face data is special-category information — it needs the strongest safeguards, and access must be limited to authorised people.

**Where myClick helps**

- For each consented person, the app keeps a face embedding (a maths vector) plus one tight encrypted face crop — both end-to-end encrypted (on your device and mirrored to our server as ciphertext we cannot read), openable only by your device, and crypto-shredded when you delete the person.  [More…](what-enrolment-stores)
- Matching runs on the phone (Neural Engine) — raw face data is not sent to a server to be recognised.  [More…](recognition-plain-english)
- The company cannot decrypt your biometrics or use them as a face search engine.  [More…](what-we-never-do)
- Who may take and process photos is a two-sided grant (an admin proposes, the person must accept) — no one is silently placed in a biometric-processing role.  [More…](approving-photographer-requests)

**What stays your job:** deciding who you authorise to take and process photos under a Click — and removing them promptly when they leave. myClick enforces the two-sided grant and logs it; the choice of whom to trust is yours.

## 4. Collect as little as possible

**What the law asks:** collect and keep only the minimum the purpose needs.

**Where myClick helps**

- What is retained is the minimum: per consented person, one embedding plus one tight face crop (the crop cannot contain anyone else). Nothing at all is kept for strangers — their faces are matched in memory and zeroed.  [More…](recognition-plain-english)
- The raw enrolment frames are discarded once that crop and embedding are made.  [More…](enrolment-frames-discarded)
- No cloud gallery anyone at the company can open — the only image on our server is your own crop, stored as ciphertext only your device can decrypt.  [More…](what-we-never-do)

**What stays your job:** not over-collecting outside myClick — no parallel spreadsheets of faces or consent, no side-channel copies. The app keeps its own footprint minimal; it cannot shrink what you keep elsewhere.

## 5. Use only for the agreed purpose

**What the law asks:** photos taken for one purpose should not be reused for an incompatible one — a photo consented for school-internal use is not automatically fair game for public marketing or the press.

**Where myClick helps**

- Recognition is scoped to the Click and its active premises — a face is only kept clear in the context it was consented for, not everywhere you shoot.  [More…](recognition-set-from-identity)
- Premises bind where a Click applies — the school Click does not follow a phone home; off-grounds it goes quiet.  [More…](premises-matter)
- Consent is captured per publication purpose, and a photo only develops or publishes for the purposes its subjects consented to.  Subject to → [#780](https://github.com/carlheinmostert/myClick/issues/780)

**What stays your job:** defining each Click's purpose honestly — deciding what a Click's photos are genuinely for, and being straight with parents about it. myClick can enforce the purposes you declare (once #780 ships); it cannot decide them for you.

## 6. Keep no longer than needed

**What the law asks:** biometrics and photos kept no longer than the purpose needs, and destroyed when they are not.

**Where myClick helps**

- Raw enrolment frames are discarded after the embedding and crop are made.  [More…](enrolment-frames-discarded)
- Captured originals are never kept as recoverable cleartext — Flow A never writes it; Flow B holds encrypted scratch only long enough to finish, then shreds it.  [More…](finished-photo-and-originals)
- Imports keep no copy — the original stays in your own archive, never a second copy inside myClick.  [More…](mode-b-import)
- Delete a person and their biometric is crypto-shredded — embedding and encrypted crop, on your device and our server.  [More…](what-deleting-destroys)
- Streamed copies auto-expire — myClick does not hold distributed photos forever. On expiry, photos a parent Loved are auto-exported to their My Photos so nothing valued is lost.  [More…](stream-retention-and-expiry)
- Anything on the Light Table can be shredded (cryptographic destroy).  [More…](where-photos-go)

**What stays your job:** retention of any copy that has left myClick's boundary — a photo developed to Apple Photos, exported to your CMS, printed, or downloaded or Loved out of a Stream. myClick governs only the copies it still holds (which it auto-expires); once a copy is in someone's Photos, its retention is theirs.

## 7. Let people withdraw or be forgotten

**What the law asks:** a guardian can withdraw consent and ask for a child's data to be deleted; the app must stop future processing and destroy what it holds.

**Where myClick helps**

- Withdraw at any time — opt a child out or remove a member and the Click's key rotates immediately; future photos re-obscure them within seconds.  [More…](revocation-forward-only)
- Delete the person and the biometric is crypto-shredded — embedding and encrypted crop, device and server; nothing recoverable.  [More…](what-deleting-destroys)
- On withdrawal, the child is re-blurred in photos already streamed in-app — so withdrawal reaches copies receivers are still viewing in myClick, not only future ones.  Subject to → [#458](https://github.com/carlheinmostert/myClick/issues/458)

**What stays your job:** the forward-only limit is structural. Withdrawal and deletion reach everything myClick still controls — but they cannot claw back photos already developed to Apple Photos, downloaded, printed, or posted. Recalling those — pulling a newsletter image, deleting from the CMS or socials — is your job as controller.

## 8. Keep it secure

**What the law asks:** protect children's biometrics and photos with strong security against loss and unauthorised access.

**Where myClick helps**

- End-to-end encrypted — biometrics and streamed photos are encrypted with keys held on your device (recoverable only through your own iCloud Keychain, never by us); our servers hold only ciphertext.  [More…](what-we-never-do)
- Processing happens on the phone — matching and obscuring run on-device, not on a server that sees faces.  [More…](recognition-plain-english)
- No cloud photo library the company can open — originals are never persisted unobscured; the Light Table and the relay are encrypted.  [More…](where-photos-go)
- No third-party tracking, analytics, or crash SDKs — fewer places anything can leak.  [More…](what-we-never-do)
- The cryptographic design is open-source and auditable — you do not have to take our word for it.  [More…](open-source-and-auditable)

**What stays your job:** securing your own endpoints and people — the phones running myClick, staff access discipline, the shared school Apple ID (a known weak point), and the photos once they are in your CMS or drives. myClick secures its pipeline end-to-end; it cannot secure a shared password or a lost, unlocked phone.

## 9. Tell parents (transparency)

**What the law asks:** parents must be told, in plain terms, what is collected about their child, why, by whom, and their rights — with proactive notice.

**Where myClick helps**

- When a guardian opts in, the app shows what they are agreeing to — recognition in that Click's scope, not a blank cheque.  [More…](consent-what-you-agree)
- Every developed photo carries an identity-free provenance stamp recording the consent context, so it can be shown on demand.  [More…](provenance-stamp)
- A parent-facing "your child's data" view — what is held, and where their child has appeared.  Subject to → [#783](https://github.com/carlheinmostert/myClick/issues/783)
- Proactive notices when photography extends to a new event, with one-tap opt-out.  Subject to → [#784](https://github.com/carlheinmostert/myClick/issues/784)

**What stays your job:** the formal, legally-sufficient privacy notice to parents and a published Privacy Policy. myClick surfaces the in-app consent moment and gives parents visibility (#783) and notices (#784), but the controller's formal notice and its legal sufficiency remain yours.

## 10. Accountability

**What the law asks:** as the accountable controller, you must be able to demonstrate compliance — run a DPIA, keep records of processing, register with the Regulator or appoint an Information Officer, and hold a processing agreement with any processor.

**Where myClick helps**

- Privacy-by-design lowers the risk your DPIA has to assess — on-device, end-to-end encrypted, no cloud face gallery, minimisation, fail-closed.  [More…](what-we-never-do)
- Records, not a manual reconstruction — the provenance stamp plus the controller evidence view (who consented, which purposes, what was published).  Subject to → [#782](https://github.com/carlheinmostert/myClick/issues/782)
- We act as your operator and sign a Data Processing Agreement — and supply the technical facts a DPIA needs (what is stored, where, encryption, lifecycle).  [More…](data-processing-agreement)

**What stays your job:** the accountability paperwork itself — commissioning the DPIA, registering with the Information Regulator and appointing an Information Officer (South Africa) or keeping records and a DPO where required (Europe), and executing the DPA. myClick lowers the risk and hands you the evidence; it cannot be the controller or file your paperwork.

## Where this comes from

The sections above map to these provisions. This is orientation, not a citation you can rely on in place of advice.

- Guardian consent → POPIA s.11, s.34–35 · GDPR Art 6, 8, 9
- Extra protection for children → POPIA s.34–35 · GDPR Art 8, Recital 38
- Biometrics as special data → POPIA s.26–27 · GDPR Art 9
- Collect as little as possible → POPIA s.10 · GDPR Art 5(1)(c)
- Use only for the agreed purpose → POPIA s.13–14 · GDPR Art 5(1)(b)
- Keep no longer than needed → POPIA s.14 · GDPR Art 5(1)(e)
- Withdraw or be forgotten → POPIA s.11(2), s.24 · GDPR Art 7(3), 17
- Keep it secure → POPIA s.19 · GDPR Art 5(1)(f), 32
- Tell parents → POPIA s.18 · GDPR Art 5(1)(a), 12–14
- Accountability → POPIA s.55, Regulation 4 · GDPR Art 5(2), 30, 35

Two rules run through all of this: myClick fails closed, and it never pretends to reach a photo once it has left your hands. Where the app can take work off your plate, it does; where it cannot, this page says so plainly.
