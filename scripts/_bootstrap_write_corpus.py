#!/usr/bin/env python3
"""One-shot bootstrap writer for the first myclick-help corpus.

Run from repo root: python3 scripts/_bootstrap_write_corpus.py
Safe to re-run; overwrites generated content files.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def write(rel: str, content: str) -> None:
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if not content.endswith("\n"):
        content += "\n"
    path.write_text(content, encoding="utf-8")


def atom(
    id_: str,
    title: str,
    hubs: list[str],
    screens: list[str],
    roles: list[str],
    intents: list[str],
    summary: str,
    body: str,
    diagram: str | None = None,
) -> None:
    fm_hubs = "[" + ", ".join(hubs) + "]"
    fm_screens = "[" + ", ".join(screens) + "]"
    fm_roles = "[" + ", ".join(roles) + "]"
    fm_intents = "[" + ", ".join(intents) + "]"
    extra = f"\ndiagram: {diagram}" if diagram else ""
    text = f"""---
id: {id_}
title: {title}
hubs: {fm_hubs}
screens: {fm_screens}
roles: {fm_roles}
intents: {fm_intents}
summary: {summary}{extra}
---

{body.strip()}
"""
    write(f"atoms/{id_}.md", text)


# ---------------------------------------------------------------------------
# Getting oriented (11)
# ---------------------------------------------------------------------------

atom(
    "what-myclick-is",
    "What myClick is",
    ["getting-oriented", "school"],
    ["home", "help", "camera"],
    ["new", "member", "school-staff", "guardian", "photographer"],
    ["what-myclick-is"],
    "A camera and photo tool that keeps recognised people clear and obscures everyone else — on your phone, for your Clicks.",
    """
myClick is a native iOS camera and photo-processing app for parents and schools who need to photograph children without leaving strangers' faces clear in the finished picture.

The idea is simple. You belong to one or more **Clicks** — private circles of people who have consented to recognise each other's children at specified places. When you take or import a photo under those Clicks, faces myClick recognises stay clear. Faces it does not recognise are obscured (blur or icon — configurable). Matching runs on the device. Raw images of children's faces are not uploaded to myClick's servers for recognition.

There are two ways photos enter the product:

- **Mode A** — you capture with the myClick camera.
- **Mode B** — you import photos taken elsewhere (a DSLR shoot, an old camera roll, a WeTransfer drop) and process them under a Click you choose.

myClick is not a replacement for Apple Camera for every everyday shot. It is the contextual camera you reach for when other people's children might be in frame — school grounds, sports day, a birthday party in a park — and the workflow tool schools use instead of hours of manual spreadsheet-and-Photoshop touch-up.

Honest limit: myClick cannot reach into photos that already left the device. Privacy here is about what we write next, not rewriting the past.
""",
)

atom(
    "what-is-a-click",
    "What is a Click?",
    ["getting-oriented", "school", "running-a-click"],
    ["clicks-list", "click-detail", "join", "help"],
    ["new", "member", "school-staff", "admin", "guardian"],
    ["what-is-a-click"],
    "A private circle of people who consent to recognise each other's children at specified places.",
    """
A **Click** is the universal grouping primitive in myClick. It is a private circle of people who consent to recognise each other's children at specified places (premises).

Your family can be a Click. A class can be a Click. A school's marketing-photo group can be a Click. Same idea whether there are four members or four hundred.

What a Click carries:

- **Membership** — who is in, with roles (admin, photographer rights, biometric enrolment, and so on).
- **Recognition roster** — whose faces the camera is allowed to keep clear when capturing under this Click.
- **Premises** — optional map polygons that scope when the Click is "active" for capture. Some Clicks are unrestricted (anywhere); those come with a stark warning.
- **Capturer ACL** — who may take or process photos under this Click (symmetric peer groups vs asymmetric staff-only patterns).
- **Streaming** (when enabled) — whether finished photos can be published to members who chose to receive.

There is no separate "Family" entity under the hood. The first Click you create often *feels* like "your family" in the UI; structurally it is still a Click.

Tap the interactive diagram on this topic (web Help) for a whiteboard walkthrough of how people, premises, and recognition fit together.
""",
    diagram="what-is-a-click",
)

atom(
    "account-one-human",
    "One human, one account",
    ["getting-oriented"],
    ["home", "settings", "join", "help"],
    ["new", "member", "guardian", "school-staff"],
    ["account-one-human"],
    "One person equals one account. Roles live on memberships inside Clicks, not as separate logins.",
    """
myClick uses an **account-as-principal** model: one human, one account. Always.

That account can wear different hats in different Clicks:

- Biometrically enrolled in a family Click (your face is on the roster).
- Authenticated-only in a class Click (you manage a child's membership without enrolling your own face).
- Admin + photographer in a school marketing Click without being on the recognition roster yourself.

Schools often use a shared Apple ID pattern for an institutional account (for example a marketing mailbox). That is still one account principal — treat shared credentials with the same care you would any school system login.

You do not create a separate "parent account" and "school account" as different product types. You join or create Clicks; membership attributes do the rest.
""",
)

atom(
    "first-open",
    "First open — what to expect",
    ["getting-oriented"],
    ["home", "join", "clicks-list", "help", "settings"],
    ["new", "member"],
    ["first-open"],
    "Sign in, land somewhere calm, then either join a Click you were invited to or create your first one.",
    """
On first open you will sign in (passkey / passwordless flow as shipped) and land on a home surface that points you toward Clicks — not a blank form asking you to invent a life story.

Typical first paths:

1. **You were invited** — open the invite / join flow, accept membership, then follow whatever the admin asked (opt a child in, request photographer rights, set receive preferences).
2. **You are starting fresh** — create a Click with a sensible default name, rename it inline, invite the people who belong there.
3. **You are school staff onboarding** — join or create the school / class Click your lead described; do not invent a parallel Click "just to try" if your school already has one.

You will not be forced to enrol a face on day one. Enrolment is deliberate and consent-shaped. Photographer rights are two-sided: someone proposes, you accept.

If something feels missing, open Help from the app (or this site) and start with Getting oriented — that is what this hub is for.
""",
)

atom(
    "joining-a-click",
    "Joining a Click",
    ["getting-oriented", "looking-after-people"],
    ["join", "clicks-list", "click-detail", "help"],
    ["new", "member", "guardian"],
    ["joining-a-click"],
    "Accept an invite, understand what you are joining, then set enrolment and receive preferences deliberately.",
    """
Joining a Click means you are entering a private circle with shared recognition and (sometimes) shared photo streams. Read the invite context before you accept.

After you join:

- You may be **authenticated-only** — present as a member without your face on the roster (common for parents opting a child in).
- You may be asked to **enrol** yourself or a dependent — that stores an embedding, not a photo album of faces on our servers.
- You may later **request photographer rights** — capture is not automatic for every member; admins approve, and you must accept the grant.
- You may set **receive scope** if the Click streams — how much of the published stream you want to see.

Leaving and removal are real. Revocation of recognition is forward-only: future captures respect the change; photos already on other people's devices cannot be retroactively scrubbed by myClick. We say that plainly because it is true.
""",
)

atom(
    "consent-what-you-agree",
    "Consent — what you are agreeing to",
    ["getting-oriented", "looking-after-people", "school"],
    ["join", "enrolment", "click-members", "help"],
    ["new", "guardian", "member", "school-staff"],
    ["consent-what-you-agree"],
    "Consent covers recognition in the Click's scope, not a blank cheque for the company to keep children's photos.",
    """
When you enrol someone (yourself or a dependent) into a Click, you are agreeing that **members with capture rights under that Click** may keep that person's face clear in photos taken or processed in that Click's context — typically at the Click's premises.

You are not agreeing that myClick stores a gallery of children's face photos in the cloud. Enrolment frames are used to extract an embedding and then discarded. Unrecognised faces encountered during capture or import are matched in memory and zeroed; we do not build a stranger database.

Photographer rights are a separate consent: an admin cannot silently drop you into a biometric-processing capture role. They propose; you accept.

Streaming is another dial: receiving published photos is not the same as enrolling a face. You can receive without being on the roster, and you can be on the roster without receiving everything.

Legal documents (Privacy Policy, Terms, school DPA) live on their own pages. Help explains the product honestly; it is not a substitute for those documents.
""",
)

atom(
    "roles-comparison-short",
    "Roles in plain English",
    ["getting-oriented", "running-a-click"],
    ["click-members", "click-detail", "help", "settings"],
    ["new", "member", "admin", "photographer", "guardian", "school-staff"],
    ["roles-comparison-short"],
    "Membership attributes stack: enrolled, can capture, admin — independent switches, not one ladder.",
    """
Inside a Click, three attributes matter most — and they are independent:

| Attribute | Plain English |
| --- | --- |
| **Biometrically enrolled** | This person's face is on the recognition roster. |
| **Can capture** | This person may take or process photos under this Click (photographer). Two-sided grant. |
| **Admin** | This person can invite, remove, configure premises, manage capturer ACL, toggle streaming, and so on. |

Examples:

- A school marketing officer: can capture + admin, **not** enrolled.
- A parent in a class Click: authenticated member, child enrolled, parent not enrolled, receive stream on.
- A family peer: enrolled + can capture, maybe admin.

Help also uses soft role tags for ranking articles (`new`, `photographer`, `receiver`, `admin`, `guardian`, `school-staff`, `member`). Those tags do not lock you out of reading other hubs — they help surface the right starting points.
""",
)

atom(
    "where-photos-go",
    "Where photos go",
    ["getting-oriented", "photographing"],
    ["capture-review", "import-review", "settings", "help", "home"],
    ["new", "photographer", "member", "school-staff"],
    ["where-photos-go"],
    "Finished obscured (or Normal Mode) photos go to Apple Photos or your chosen institutional destination — myClick is not a cloud photo album.",
    """
myClick is not trying to be your forever cloud photo library.

**Mode A (in-app capture):** after processing, the finished photo is written toward Apple Photos (or a chosen folder pattern for institutional accounts, as shipped). The product posture is that no recoverable cleartext original of a Mode A capture should persist as the thing you keep — see the photographing hub for Flow A vs Flow B honesty.

**Mode B (import):** you bring photos in, process under a Click, export the obscured results. myClick does not keep the imported original as its own library copy.

**Streaming (when enabled on a Click):** photographers can publish finished items to members who chose to receive. That is a distribution path inside the product, not "myClick stores everyone's camera roll."

If you need a photo outside myClick, use the finished output in Photos / export — not an expectation that servers hold a second album for you.
""",
)

atom(
    "what-we-never-do",
    "What we never do",
    ["getting-oriented", "school"],
    ["help", "settings", "home"],
    ["new", "member", "guardian", "school-staff", "admin"],
    ["what-we-never-do"],
    "No cloud face gallery, no stranger biometric database, no silent photographer grants, no third-party tracking SDKs.",
    """
Short list of lines we do not cross:

- **No raw face photo gallery on our servers for recognition.** Embeddings only, end-to-end encrypted with keys the company cannot casually use as a face search engine.
- **No persistent biometric for unconsented faces.** Strangers are matched in memory and forgotten.
- **No silent capture grants.** Photographer rights require accept, not just admin toggle-and-hope.
- **No third-party analytics / crash / tracking SDKs** in the privacy posture we publish. Apple-native crash reports via App Store Connect only.
- **No pretending revocation rewrites the past.** Forward-only is the honest model.
- **No intercepting Apple Camera** as a silent filter on everything you shoot. myClick is its own camera and import path.

If a future feature would break one of these, it has to change the public promise in the same change — not quietly.
""",
)

atom(
    "stuck-where-is-help",
    "Stuck? Where Help lives",
    ["getting-oriented"],
    ["help", "home", "settings"],
    ["new", "member", "photographer", "admin", "guardian", "school-staff", "receiver"],
    ["stuck-where-is-help"],
    "Global Help, this website under /help/, and later screen-local tips — same corpus, not three wikis.",
    """
If you are stuck:

1. Open **Help** in the app (global entry).
2. Or open **myclick.camera/help/** in a browser — same product guide.
3. Pick a **hub** that matches what you were trying to do (photographing, receiving, running a Click, looking after people, school).
4. Read the short atoms; follow "also see" links into neighbouring hubs.

Later, screen-local “?” entry points and an in-app Assistant will read from this same pack. They are not a second knowledge base. Internal engineering docs are never the Assistant's reading room.

If Help is wrong or missing a shipped control, that is a content bug — tell the person who invited you to the beta, or file feedback through the channel your school/admin uses.
""",
)

atom(
    "what-is-not-in-v1",
    "What is not in v1",
    ["getting-oriented", "school"],
    ["help", "home"],
    ["new", "member", "school-staff", "admin"],
    ["what-is-not-in-v1"],
    "Honest scope: no Android at launch, no full web portal for day-to-day school ops, no magic retroactive blur of photos already shared.",
    """
Useful expectations for early builds and v1 positioning:

- **iOS first.** Android is post-v1.0.
- **No full school web portal at launch** for running the product day to day — the phone (and this Help site) carry the workflow.
- **No retroactive scrub** of photos already in someone else's Photos library.
- **No cloud face recognition service** (no "send the school album to a vendor API").
- **Brand and domain** details may still be settling; product behaviour in Help tracks what the app actually does.

If something appears in a pitch deck but not in the app yet, Help will not invent the UI. We would rather say "not in this build" than describe a button that is not there.
""",
)

# ---------------------------------------------------------------------------
# Photographing (14)
# ---------------------------------------------------------------------------

atom(
    "photographer-means-can-capture",
    "Photographer means can capture",
    ["photographing", "running-a-click"],
    ["camera", "click-members", "click-detail", "help"],
    ["photographer", "admin", "member", "school-staff"],
    ["photographer-means-can-capture"],
    "Capture rights are a membership attribute you accept — not a silent admin toggle.",
    """
In myClick, **photographer** means you have `can_capture` on a Click: you may take Mode A photos or run Mode B import under that Click's recognition context.

How you get there:

1. An admin proposes photographer rights (or you request them, depending on the flow shipped).
2. **You explicitly accept.** Admins cannot drop people into biometric-processing capture roles without that accept step.
3. Until then, you may still be a member, guardian, or receiver — just not a capturer.

School pattern: staff are often photographers on an asymmetric ACL (staff capture; parents generally do not). Family / class peer groups are often symmetric (adults can capture).

If the shutter or import path refuses you, check membership and whether your photographer grant is accepted — not only whether you "feel like" the photographer.
""",
)

atom(
    "recognition-plain-english",
    "Recognition in plain English",
    ["photographing", "looking-after-people"],
    ["camera", "capture-review", "import-review", "enrolment", "help"],
    ["photographer", "guardian", "member", "new"],
    ["recognition-plain-english"],
    "On-device matching: enrolled faces stay clear; everyone else is obscured. Fail closed when unsure.",
    """
Recognition means: for each face in a photo or frame, myClick asks whether that face matches someone on the **active recognition set**. If yes, the face stays clear. If no — or if the pipeline cannot decide — the face is obscured.

Matching runs on the iPhone (Neural Engine). The durable biometric artefact is an **embedding** (a compact face vector), not a cloud folder of kid selfies.

Unrecognised faces are not enrolled by accident. Their embeddings are computed in memory for the obscure-or-keep decision and then zeroed. That is deliberate: we do not build a database of children we do not have consent to remember.

Fail-closed is the rule. Ambiguity obscures. You can review after capture; you should not expect the system to "guess clear" when unsure.
""",
)

atom(
    "recognition-set-from-identity",
    "Recognition set comes from who you are",
    ["photographing"],
    ["camera", "capture-review", "clicks-list", "help"],
    ["photographer", "admin", "member"],
    ["recognition-set-from-identity"],
    "Mode A builds the recognition universe from your can_capture Clicks and active premises — not a per-shutter checklist.",
    """
In **Mode A**, you do not hand-pick "which kids are allowed" at the shutter for every shot. The recognition set is computed from **your identity as photographer**:

- Union of Clicks where you have `can_capture` (accepted).
- Filtered by which of those Clicks are active for the current premises / location rules.

A viewfinder chip shows which Clicks are contributing. After the shutter, review lets you exclude a Click from that capture when you need to.

**Mode B is the exception.** Imports were not taken under your myClick photographer identity, so you **explicitly choose the Click context** at import time. That is the one place the recognition context is a manual choice by design.
""",
    diagram="recognition-set-from-identity",
)

atom(
    "viewfinder-chip",
    "The viewfinder chip",
    ["photographing"],
    ["camera", "help"],
    ["photographer", "school-staff"],
    ["viewfinder-chip"],
    "The chip shows which Clicks are contributing to recognition right now — glance before you shoot.",
    """
While you are in the myClick camera, a **viewfinder chip** surfaces which Clicks are currently contributing to the recognition set.

Use it as a sanity check:

- Wrong Click active? Fix membership, premises, or which Clicks you are capturing under before you fill a roll.
- Unexpectedly empty? You may be outside premises, missing `can_capture`, or in Normal Mode.
- Multiple Clicks? That can be correct (family + class on the same grounds). Post-shutter review can exclude one if a particular shot should not use both.

The chip is orientation, not a deep settings panel. For premises and ACL changes, go to the Click.
""",
)

atom(
    "post-shutter-review",
    "Post-shutter review",
    ["photographing"],
    ["capture-review", "camera", "help"],
    ["photographer", "school-staff"],
    ["post-shutter-review"],
    "After capture, review faces and per-capture Click exclusion before the finished photo settles.",
    """
After a Mode A capture, you get a **review** step. This is where you check that obscuring looks right and that the Click context for this shot is what you intended.

Typical uses:

- Exclude a Click that contributed but should not apply to this particular photo.
- Catch a fail-closed obscure you want to understand (lighting, angle, enrolment quality).
- Confirm you were not in Normal Mode by accident when you needed recognition.

Review is not a promise that every edge case is perfect. It is the human checkpoint the product owes you before the finished output is what you keep and share.
""",
)

atom(
    "normal-mode",
    "Normal Mode",
    ["photographing"],
    ["camera", "capture-review", "help"],
    ["photographer", "member"],
    ["normal-mode"],
    "Per-capture override when you do not need obscuring — default remains recognition on.",
    """
**Normal Mode** is a per-capture override for shots that do not need recognition obscuring — a still life of a birthday cake, a landscape, a document.

Default posture is recognition **on**. Normal Mode is the exception you choose when the privacy machinery would only get in the way.

Do not leave Normal Mode on out of habit on a sports field. The whole point of myClick in public is the opposite default.
""",
)

atom(
    "mode-a-capture",
    "Mode A — capture in myClick",
    ["photographing", "school"],
    ["camera", "capture-review", "help"],
    ["photographer", "school-staff"],
    ["mode-a-capture"],
    "Shoot in the myClick camera; recognition follows your can_capture Clicks and premises.",
    """
**Mode A** means the photo or video is taken with the myClick camera.

Recognition set = your accepted `can_capture` Clicks, filtered by active premises. Viewfinder chip shows contributors; post-shutter review lets you adjust per capture.

On-disk honesty matters:

- **Flow A** (frame-accessible capture): the unobscured frame stays in memory, gets processed, and is not kept as a cleartext original you can reopen later.
- **Flow B** (some OS-owned pipelines — certain cinematic / ProRes / slow-mo / Live Photo paired movie cases): iOS may hand the app a finished file. Those originals are held as encrypted scratch with strong protection, tracked, and crypto-shredded after obscuring — not treated as a second photo library.

If a capture mode cannot meet the posture, the product should fail loud rather than silently keep a clear original "for convenience."
""",
)

atom(
    "mode-b-import",
    "Mode B — import and process",
    ["photographing", "school"],
    ["import", "import-review", "help"],
    ["photographer", "school-staff", "admin"],
    ["mode-b-import"],
    "Import external photos, pick the Click context, process in memory, export obscured results — school workhorse.",
    """
**Mode B** is for photos that already exist outside myClick: DSLR cards, a parent's camera roll, AirDrop / WeTransfer deliveries, last year's day photos.

Because those files were not shot under your myClick photographer identity, you **choose the Click** at import time. That is intentional.

Workflow shape:

1. Pick the Click context (class, marketing, etc.).
2. Import a batch.
3. Process with recognition; review on a grid.
4. Export / save the obscured outputs.
5. myClick does not retain the imported original as its own library copy.

For schools, Mode B is the upgrade path away from manual spreadsheet cross-reference and Photoshop redaction. It is positioned as improving a workflow where originals already exist — not as a concession that weakens Mode A's capture guarantee.
""",
)

atom(
    "fail-closed",
    "Fail closed",
    ["photographing"],
    ["camera", "capture-review", "import-review", "help"],
    ["photographer", "school-staff", "guardian"],
    ["fail-closed"],
    "If myClick cannot tell recognised from stranger, it obscures.",
    """
**Fail closed** means: when the on-device pipeline cannot confidently decide that a face is in the recognition set, that face is obscured.

Why: the cost of a wrong clear face on a stranger's child is higher than the cost of an extra blur you notice in review.

What to do when something looks over-blurred:

- Check enrolment quality and whether the person is actually on the Click roster.
- Check premises / active Clicks / Normal Mode.
- Re-shoot or re-import with better angle and light if the face was barely visible.
- Use review tools as shipped — do not expect a silent "cloud second opinion."
""",
)

atom(
    "face-only-obscuring",
    "Face-only obscuring",
    ["photographing"],
    ["capture-review", "import-review", "camera", "help"],
    ["photographer", "school-staff", "guardian"],
    ["face-only-obscuring"],
    "We obscure faces, not whole bodies — aggressive full-body redaction is not the default look.",
    """
myClick obscures **faces**, not entire bodies by default. Whole-body silhouettes read as aggressive and often destroy the photo's usefulness for the families who *are* consented.

Configurable treatment (blur vs icon, strength) is a product setting territory — Help will not invent controls that are not shipped. The principle stays: protect identity of unconsented faces without turning every playground photo into a witness-protection poster.
""",
)

atom(
    "video-live-photo-expectations",
    "Video and Live Photo expectations",
    ["photographing"],
    ["camera", "capture-review", "help"],
    ["photographer", "school-staff"],
    ["video-live-photo-expectations"],
    "Video and Live Photos are heavier; some paths use encrypted scratch and async review — still fail closed.",
    """
Video and Live Photos are not "a still photo with extra frames" in engineering terms. Some capture paths are OS-owned (Flow B): the system may produce a file myClick must handle as encrypted scratch, then obscure, then shred.

Expectations to hold:

- Processing can take longer; review may be scrub- or batch-oriented rather than instant.
- Fail-closed still applies across frames — we do not leave a clear stranger face because one frame was hard.
- If a mode cannot meet the privacy posture, it should not silently degrade into keeping clear originals.

For school sports and assemblies, prefer the capture modes your build documents as supported for Mode A; use Mode B when the footage already lives elsewhere.
""",
)

atom(
    "finished-photo-and-originals",
    "Finished photos and originals",
    ["photographing"],
    ["capture-review", "import-review", "settings", "help"],
    ["photographer", "school-staff", "admin"],
    ["finished-photo-and-originals"],
    "Keep the finished obscured output; do not plan on a recoverable cleartext original from Mode A.",
    """
What you should plan to keep: the **finished** photo after obscuring (or a Normal Mode shot you intentionally took without recognition).

What you should not plan on: myClick as a vault of recoverable cleartext originals for Mode A captures. Flow A never writes that original; Flow B holds encrypted scratch only long enough to finish the job.

Mode B starts from originals you already had outside the app. myClick processes and exports; it does not become a second archive of the clear imports.

If your school policy requires retaining untouched DSLR masters, keep those in your existing DAM / drive workflow — Mode B is the redaction pass, not a replacement archives policy.
""",
)

atom(
    "troubleshooting-clear-or-blurred",
    "Troubleshooting: too clear or too blurred",
    ["photographing"],
    ["capture-review", "import-review", "camera", "enrolment", "help"],
    ["photographer", "school-staff", "guardian"],
    ["troubleshooting-clear-or-blurred"],
    "Wrong clear or wrong blur usually traces to roster, premises, Normal Mode, or enrolment quality.",
    """
**Someone who should be clear is blurred**

- Are they enrolled on a Click that was active for this capture/import?
- Mode A: were you inside premises / had the right Clicks on the chip?
- Mode B: did you pick the correct Click at import?
- Is enrolment out of date (haircut, glasses, age jump)? Re-enrol.
- Was the face tiny, edge-on, or crushed by backlight? Fail-closed will obscure.

**Someone who should be obscured is clear**

- Stop and check which Clicks contributed — accidental overlapping roster?
- Normal Mode on?
- Wrong Click selected on Mode B?
- Report as a product defect if roster and mode look correct — do not "fix" it by deleting the stranger from reality.

When in doubt, obscure and re-check membership before publishing a stream.
""",
)

atom(
    "premises-matter",
    "Premises matter",
    ["photographing", "running-a-click"],
    ["premises", "camera", "click-detail", "help"],
    ["photographer", "admin", "school-staff"],
    ["premises-matter"],
    "Premises scope when a Click contributes to recognition — unrestricted Clicks are allowed but warned.",
    """
**Premises** are map polygons on a Click (school grounds, campus, a defined venue). They scope when that Click is active for capture-context union.

If you are a photographer and recognition seems empty outdoors, check:

- Is the Click premises-bound while you are off grounds?
- Is location permission available to the app when the build requires it for premises?
- Are you relying on an unrestricted Click by mistake?

Unrestricted (always-on, anywhere) Clicks exist for real family needs — and they carry a stark warning because the blast radius is larger. Admins should not make a whole school Click unrestricted "for convenience."
""",
)

# ---------------------------------------------------------------------------
# Looking after people (12)
# ---------------------------------------------------------------------------

atom(
    "who-this-hub-is-for",
    "Who this hub is for",
    ["looking-after-people"],
    ["enrolment", "roster", "click-members", "help"],
    ["guardian", "member", "admin", "new"],
    ["who-this-hub-is-for"],
    "Guardians and members who enrol people, opt children in, and manage recognition — not only photographers.",
    """
This hub is for anyone who looks after **people records** in a Click: enrolling a child, joining so a dependent can be recognised, understanding what leaves the device, and what happens when someone leaves.

You might never press the shutter. You still matter. Recognition quality and consent live here.

Photographers should read this hub too — a perfect camera with a wrong roster still fails families.
""",
)

atom(
    "enrolling-a-person",
    "Enrolling a person",
    ["looking-after-people"],
    ["enrolment", "roster", "click-detail", "help"],
    ["guardian", "admin", "member"],
    ["enrolling-a-person"],
    "Mint a person with a default name, rename inline, capture enrolment frames — no blank form + Save ritual.",
    """
Enrolment adds someone to a Click's recognition roster.

Product habit: we do not make you fill a blank form to create a person. The app mints a sensible default name, shows it immediately, and lets you rename **inline**. Persist as you go.

You will capture enrolment frames on device. Those frames exist to extract an embedding. They are not meant to become a keepsake album inside myClick.

Only enrol people you have the right to enrol. For dependents, that is a guardian responsibility. Duplicate-child edge cases are handled with explicit consent rules in the product — do not try to "share" one child's biometric by informal workarounds.
""",
)

atom(
    "what-enrolment-stores",
    "What enrolment stores",
    ["looking-after-people", "getting-oriented"],
    ["enrolment", "roster", "help", "settings"],
    ["guardian", "member", "school-staff", "admin"],
    ["what-enrolment-stores"],
    "A face embedding under encryption — not a browsable cloud photo of your child.",
    """
The durable biometric artefact is a **face embedding** (a compact vector), encrypted with keys aligned to the account / Click crypto design. That is what recognition compares against.

Enrolment is not "upload these JPEGs to myClick's servers so staff can browse faces." Frames are working material for extraction.

Names and membership metadata exist so humans can administer the Click. Treat displayed names as editable labels, not legal identity documents.

If you need the formal data map, read the Privacy Policy. This atom is the plain-English version for guardians.
""",
)

atom(
    "enrolment-frames-discarded",
    "Enrolment frames are discarded",
    ["looking-after-people"],
    ["enrolment", "help"],
    ["guardian", "member", "school-staff"],
    ["enrolment-frames-discarded"],
    "After embedding extraction, enrolment frames are zeroed — they are not the thing we keep.",
    """
During enrolment, the app captures frames to compute an embedding. When extraction succeeds, those frames are discarded from memory / working storage according to the capture posture — they are not retained as a face photo library.

If enrolment fails partway, follow the in-app retry. Do not screenshot enrolment frames "as backup" into a shared staff chat; that recreates the problem myClick is trying to avoid.
""",
)

atom(
    "adding-vs-enrolling",
    "Adding someone vs enrolling them",
    ["looking-after-people", "running-a-click"],
    ["click-members", "enrolment", "roster", "join", "help"],
    ["admin", "guardian", "member"],
    ["adding-vs-enrolling"],
    "Membership and biometric enrolment are different — a parent can join without putting their own face on the roster.",
    """
**Adding / joining** makes an account a member of a Click (authenticated relationship).

**Enrolling** puts a face on the recognition roster (`is_biometrically_enrolled` for that person record).

A parent often joins a class Click to opt a child in without enrolling themselves. A marketing officer may administer and capture without ever enrolling their own face.

Do not confuse "they are in the member list" with "the camera will keep them clear." Only enrolment (for that person) does the second job.
""",
)

atom(
    "joining-to-opt-child-in",
    "Joining to opt a child in",
    ["looking-after-people", "school"],
    ["join", "enrolment", "roster", "help"],
    ["guardian", "member", "new"],
    ["joining-to-opt-child-in"],
    "Parents join the Click, enrol the child, and usually stay authenticated-only themselves.",
    """
Common school / class pattern:

1. Guardian receives an invite to the class or school Click.
2. Guardian joins (their own face not required).
3. Guardian enrols the child who should be recognisable.
4. Guardian sets receive preferences if the Click streams (sports day, concerts).

Admin curation may remove mistaken joins; opt-in is designed to be immediate for guardians with admin cleanup available — follow the flows your build ships rather than side-channel spreadsheets.
""",
)

atom(
    "co-guardians-honest",
    "Co-guardians — the honest version",
    ["looking-after-people"],
    ["enrolment", "click-members", "help"],
    ["guardian", "admin", "member"],
    ["co-guardians-honest"],
    "More than one adult may need access; coordinate enrolment and avoid duplicate biometric messes.",
    """
Families are not always one adult. Co-guardians may both need membership, receive access, or enrolment rights depending on how the Click is run.

Honest constraints:

- Do not enrol the same child twice as two different people "to be safe."
- Agree who owns re-enrolment when appearance changes.
- Removal and leaving affect recognition going forward — talk before you yank a co-guardian in anger mid-term.

If the product surfaces a duplicate-child consent path, use it; do not invent a second shadow roster.
""",
)

atom(
    "removing-or-leaving",
    "Removing or leaving",
    ["looking-after-people", "running-a-click"],
    ["click-members", "roster", "click-detail", "help"],
    ["admin", "guardian", "member"],
    ["removing-or-leaving"],
    "Leaving stops future recognition; it does not unspread photos already on other devices.",
    """
A member can leave; an admin can remove. Group keys rotate on membership change. Recognition and streaming rights update for **future** activity.

What leaving does **not** do: reach into Apple Photos on someone else's phone and re-blur last Saturday. That limitation is structural, not a missing button.

If a child should no longer be recognisable, remove or un-enrol per the shipped controls, and tell photographers to stop using stale assumptions. Re-enrolment later is possible when appropriate.
""",
)

atom(
    "revocation-forward-only",
    "Revocation is forward-only",
    ["looking-after-people", "getting-oriented", "school"],
    ["click-members", "roster", "help", "settings"],
    ["guardian", "admin", "member", "school-staff"],
    ["revocation-forward-only"],
    "Future photos respect removal quickly; past photos already elsewhere cannot be retroactively obscured.",
    """
When membership or enrolment changes, myClick's job is to respect the new truth **from then on**. Key rotation and roster updates are forward-immediate in product intent.

Forward-only means: we cannot promise a global recall of clear faces in photos that already shipped to other members' devices or were exported.

Say this to parents in plain language. Over-promising retroactive magic is how trust dies.
""",
)

atom(
    "re-enrol-when-appearance-changes",
    "Re-enrol when appearance changes",
    ["looking-after-people"],
    ["enrolment", "roster", "help"],
    ["guardian", "admin", "member"],
    ["re-enrol-when-appearance-changes"],
    "Haircuts, glasses, growth spurts — re-enrolment refreshes the embedding without treating it as a brand-new stranger forever.",
    """
Children change. If recognition quality drops after a major appearance change, **re-enrol**.

Re-enrolment refreshes the embedding material. Crypto design aims to reuse the appropriate content key rather than inventing a confusing duplicate person — follow the in-app re-enrol flow rather than creating "Jamie 2".

Photographers: if a whole class suddenly fail-closes after term break, ask guardians about re-enrolment before blaming the camera.
""",
)

atom(
    "subject-contributor-role",
    "Subjects and contributors",
    ["looking-after-people", "photographing"],
    ["roster", "click-members", "help"],
    ["guardian", "member", "photographer", "admin"],
    ["subject-contributor-role"],
    "Being on the roster (subject) is different from publishing or capturing (contributor).",
    """
Plain split:

- **Subject** — enrolled to be recognised (kept clear when consented).
- **Contributor / photographer** — allowed to capture or publish under the Click.
- **Receiver** — sees streamed output per their dial, without needing to be enrolled.

One account can be several of these across Clicks. A child is typically a subject. A teacher may be contributor only. A parent may be receiver + guardian manager without being a subject.
""",
)

atom(
    "privacy-for-dependents",
    "Privacy for dependents",
    ["looking-after-people", "school"],
    ["enrolment", "roster", "help", "settings"],
    ["guardian", "school-staff", "admin"],
    ["privacy-for-dependents"],
    "Guardians hold the consent pen for children; schools should prefer opt-in rosters over assumed inclusion.",
    """
Children do not sign POPIA / GDPR forms with full agency in practice — guardians do. myClick's school-friendly pattern is **opt-in roster**: children appear in recognition because a guardian enrolled them, not because a spreadsheet assumed yes.

Staff should not enrol children from a hallway photo "to help." Use the guardian join / enrol path.

Dependents' embeddings are still embeddings: protect admin access to school accounts, avoid shared logins on personal phones without policy, and delete / remove when a child leaves the school Click.

Help is not legal advice; school DPAs and your Information Officer still own the formal basis.
""",
)

# ---------------------------------------------------------------------------
# Running a Click (12)
# ---------------------------------------------------------------------------

atom(
    "what-admin-can-do",
    "What an admin can do",
    ["running-a-click"],
    ["click-detail", "click-members", "click-invite", "premises", "help"],
    ["admin", "school-staff"],
    ["what-admin-can-do"],
    "Invite, remove, configure premises, manage capturer ACL, toggle streaming — not silently enrol faces without process.",
    """
Admins govern a Click:

- Invite and remove members.
- Configure premises (or unrestricted, with warning).
- Manage who may capture (symmetric vs asymmetric ACL patterns).
- Approve photographer requests / grants (with member accept).
- Toggle whether the Click is a streaming Click.
- Point people at Help instead of inventing parallel PDF guides.

Admins are not above consent. Photographer grants are two-sided. Guardian opt-in still owns children's faces. Admin power is stewardship, not a back door past the privacy model.
""",
)

atom(
    "creating-a-click",
    "Creating a Click",
    ["running-a-click", "getting-oriented"],
    ["clicks-list", "click-detail", "help"],
    ["admin", "new", "school-staff"],
    ["creating-a-click"],
    "Mint with a default name, rename inline, then invite — no empty Create form ceremony.",
    """
Create a Click from the Clicks list. The product should mint something like a default name immediately, show you the Click, and let you rename inline.

Next steps that usually matter:

1. Decide category / purpose (family, class, marketing — see click categories).
2. Set premises or consciously choose unrestricted.
3. Invite members.
4. Decide capturer ACL pattern before fifty people join.
5. Only enable streaming when you mean to distribute.

Do not create five overlapping Clicks for the same class because naming was unclear. Rename the one you have.
""",
)

atom(
    "click-categories",
    "Click categories",
    ["running-a-click", "school"],
    ["click-detail", "clicks-list", "help"],
    ["admin", "school-staff", "member"],
    ["click-categories"],
    "Same primitive, different shapes: family, class, marketing — ACL and roster patterns differ.",
    """
Under the hood everything is a Click. In practice, shapes differ:

- **Family** — small, often symmetric capture, unrestricted or home-centric premises.
- **Class** — guardians opt children in; teachers may capture; streaming for events is common.
- **School marketing / photo group** — asymmetric ACL (staff capture), large opted-in roster, premises on school grounds.

Pick the shape on purpose. A marketing Click with "every parent can capture" is usually the wrong blast radius. A family Click with school-grounds premises only may frustrate weekend photos.
""",
)

atom(
    "inviting-people",
    "Inviting people",
    ["running-a-click"],
    ["click-invite", "click-members", "join", "help"],
    ["admin", "school-staff"],
    ["inviting-people"],
    "Send invites that explain which Click and why — members should not join blind.",
    """
Use the Click invite flow. Good invites state:

- Which Click (class name / school photo group).
- Whether the person should enrol a child, only receive, or request photographer rights.
- That revocation is forward-only.

Avoid parallel invite tracking in spreadsheets that drift from the member list. The Click membership list is the source of truth.
""",
)

atom(
    "approving-photographer-requests",
    "Approving photographer requests",
    ["running-a-click", "photographing"],
    ["click-members", "click-detail", "help"],
    ["admin", "school-staff", "photographer"],
    ["approving-photographer-requests"],
    "Admin proposes or approves; the member must accept before can_capture is real.",
    """
Photographer access is a **two-sided grant**. Whether the UI surfaces a request from the member or a proposal from the admin, the end state requires explicit accept by the person who will capture.

Do not share a staff Apple ID password as a substitute for granting `can_capture` on the correct account. Do not leave former volunteers with capture rights after they leave.

After approval + accept, they should see the camera / import paths work under that Click; until then, fail loud is correct.
""",
)

atom(
    "capturer-acl-symmetric-vs-asymmetric",
    "Capturer ACL: symmetric vs asymmetric",
    ["running-a-click", "school"],
    ["click-members", "click-detail", "help"],
    ["admin", "school-staff"],
    ["capturer-acl-symmetric-vs-asymmetric"],
    "Peer cohorts share capture; institutional Clicks keep capture on staff — that is how large school Clicks stay safe.",
    """
**Symmetric ACL** — adult members (or a defined peer set) can capture. Typical for family and some class parent groups.

**Asymmetric ACL** — only admin-selected staff capture; parents are receivers / guardians, not photographers. Typical for school marketing and large institutional Clicks.

Asymmetric ACL plus an **opted-in children roster** is what makes an 800-parent school Click workable. If everyone can capture, you have not simplified consent — you have multiplied it.
""",
)

atom(
    "premises-manage",
    "Managing premises",
    ["running-a-click"],
    ["premises", "click-detail", "help"],
    ["admin", "school-staff"],
    ["premises-manage"],
    "Draw school grounds or venues as polygons; keep them accurate or photographers will shoot into an empty recognition set.",
    """
Premises are polygons on a map. Admins should keep them accurate enough that on-grounds capture works and off-grounds capture does not silently include the school Click.

Tips:

- Prefer real school boundaries over a single pin with a huge radius if the UI gives you polygon control.
- Update after campus moves / sports venue changes.
- Document for staff which Click is premises-bound vs unrestricted.

Photographers who work off-site may need a different Click or an intentional unrestricted family Click — not a hacked school boundary covering the whole city.
""",
)

atom(
    "unrestricted-clicks-warning",
    "Unrestricted Clicks — warning",
    ["running-a-click"],
    ["premises", "click-detail", "help"],
    ["admin", "member"],
    ["unrestricted-clicks-warning"],
    "Always-on anywhere Clicks are allowed with a stark warning — do not use them as a school default.",
    """
An **unrestricted** Click is active without premises filtering. That is useful for a family that photographs everywhere they go together.

It is a bad default for a school marketing Click. The recognition universe should not follow a teacher to a weekend mall without a deliberate, warned choice.

If you enable unrestricted, read the warning. Tell members what you did. Prefer premises for institutional Clicks.
""",
)

atom(
    "streaming-click-toggle",
    "Streaming Click toggle",
    ["running-a-click", "receiving-streams"],
    ["click-detail", "stream-prefs", "help"],
    ["admin", "school-staff"],
    ["streaming-click-toggle"],
    "Admins enable streaming on the Click before anyone can publish or receive a stream there.",
    """
Streaming is not automatic for every Click. An admin enables the Click as a streaming Click. Until then, photographers should not expect publish-to-members to work, and receivers should not expect a feed.

Enable streaming when you have a real distribution intent (class moments, sports day, marketing selects). Leave it off for Clicks that are capture-and-export only.

Receivers still control their own receive scope after you enable the pipe.
""",
)

atom(
    "removing-a-member",
    "Removing a member",
    ["running-a-click", "looking-after-people"],
    ["click-members", "click-detail", "help"],
    ["admin", "school-staff"],
    ["removing-a-member"],
    "Remove when someone should lose future recognition and access; say the forward-only limit out loud.",
    """
Remove members who should no longer access the Click or appear in future recognition contexts tied to that membership.

Effects are forward-looking. Tell guardians plainly if their child's recognition will stop. Rotate responsibilities (who captures, who admins) before you remove the only admin.

If you removed the wrong person, re-invite promptly; do not try to "undo" by restoring from a spreadsheet of face photos.
""",
)

atom(
    "multiple-admins",
    "Multiple admins",
    ["running-a-click", "school"],
    ["click-members", "click-detail", "help"],
    ["admin", "school-staff"],
    ["multiple-admins"],
    "Appoint more than one admin so a single shared login or one staff departure cannot strand the Click.",
    """
Institutional Clicks should not depend on one person's phone.

Appoint multiple admins. Prefer named staff accounts over a single shared password wherever your school policy allows. Document who can invite, who approves photographers, and who toggles streaming.

If you use a shared school Apple ID pattern, still keep a written break-glass path — Help cannot replace your IT handover checklist.
""",
)

atom(
    "point-members-at-help",
    "Point members at Help",
    ["running-a-click", "getting-oriented"],
    ["help", "click-detail", "click-invite"],
    ["admin", "school-staff"],
    ["point-members-at-help"],
    "Send people to hubs and articles — not a third wiki in Google Docs that will drift.",
    """
When parents ask "where do photos go?" or teachers ask "why is everyone blurred?", send them to this Help corpus:

- Getting oriented for first principles.
- Photographing for shutter / import behaviour.
- Looking after people for enrolment.
- Receiving streams for the dial.
- School for institutional rollout.

A parallel PDF that is not updated with the app will be wrong by mid-term. This pack is the product guide.
""",
)

# ---------------------------------------------------------------------------
# Receiving streams (12)
# ---------------------------------------------------------------------------

atom(
    "what-streaming-is",
    "What streaming is",
    ["receiving-streams", "school"],
    ["home", "stream-prefs", "help"],
    ["receiver", "guardian", "member", "school-staff", "new"],
    ["what-streaming-is"],
    "Streaming publishes finished photos from a Click to members who chose to receive — not a live CCTV feed.",
    """
In myClick, **streaming** means photographers (or publish-capable flows) can send **finished** photos into a Click's distribution path so members who opted to receive can see them in-app.

It is not:

- A live CCTV camera to the classroom.
- Automatic upload of everything in Apple Photos.
- Enrolment by another name.

Admin must enable streaming on the Click. Receivers choose scope. Photographers publish deliberately (light-table / publish flows as shipped).
""",
)

atom(
    "who-publishes",
    "Who publishes",
    ["receiving-streams", "photographing"],
    ["import-review", "capture-review", "help", "home"],
    ["photographer", "school-staff", "receiver"],
    ["who-publishes"],
    "People with capture / publish rights send finished items; receivers do not silently republish the school.",
    """
Publishing into a stream is a contributor action — tied to photographer / publish capability on a streaming-enabled Click.

Receivers consume. Guardians should not need capture rights only to see their child's sports day photos.

If you can capture but cannot publish, check whether streaming is enabled on the Click and whether your build separates capture from publish destinations.
""",
)

atom(
    "receive-scope-dial",
    "The receive scope dial",
    ["receiving-streams"],
    ["stream-prefs", "settings", "help"],
    ["receiver", "guardian", "member"],
    ["receive-scope-dial"],
    "You choose how wide a stream you receive — from tighter family-centred views to more of the Click.",
    """
Receive scope is **your** dial on a streaming Click. It controls how much of what is published you pull into your receiving experience.

Exact labels follow the shipped UI. Conceptually you can aim tighter (for example preferring photos relevant to your family / enrolled dependents) or wider (more of the Click's published set).

This dial is not enrolment. Turning receive down does not remove your child from the recognition roster. Turning it up does not enrol anyone.
""",
)

atom(
    "where-set-receive-scope",
    "Where to set receive scope",
    ["receiving-streams"],
    ["stream-prefs", "settings", "click-detail", "help"],
    ["receiver", "guardian", "member"],
    ["where-set-receive-scope"],
    "Use stream preferences / settings on the Click — look for receive controls, not the camera shutter.",
    """
Set receive scope in the Click's stream preferences (or settings entry that owns receiving). You will not find it on the shutter — camera controls are for photographers.

If you cannot see receive controls:

- Streaming may be off for the Click (ask an admin).
- You may not be a member yet.
- You may be looking at a capture-only Click.

After you set it, give publish + sync a moment before assuming nothing works.
""",
)

atom(
    "my-family-vs-everything",
    "Tighter vs wider receiving",
    ["receiving-streams", "school"],
    ["stream-prefs", "help"],
    ["receiver", "guardian"],
    ["my-family-vs-everything"],
    "Most guardians want their people, not every published frame from a huge school Click.",
    """
On a large school Click, "receive everything" can be noisy. Prefer a tighter scope when you mainly want moments featuring your enrolled family members; widen when you truly want more of the event.

Photographers and admins should not shame parents for choosing a narrow dial. The dial exists so streaming stays usable.
""",
)

atom(
    "admin-must-enable-streaming",
    "Admin must enable streaming",
    ["receiving-streams", "running-a-click"],
    ["click-detail", "stream-prefs", "help"],
    ["admin", "receiver", "school-staff"],
    ["admin-must-enable-streaming"],
    "No amount of receiver dial-twiddling works if the Click is not a streaming Click.",
    """
If receivers see nothing and photographers cannot publish to members, check the admin streaming toggle first.

Enabling streaming is a deliberate Click configuration. It should match a real plan for distribution and parent communication — not an accidental switch during setup.
""",
)

atom(
    "what-you-see-when-receiving",
    "What you see when receiving",
    ["receiving-streams"],
    ["home", "stream-prefs", "help"],
    ["receiver", "guardian", "member"],
    ["what-you-see-when-receiving"],
    "Finished published items in your in-app receiving surfaces — scoped by your dial.",
    """
When receiving works, you see finished published photos (and related items as shipped) in the app's stream / home receiving surfaces, filtered by your receive scope.

You should not expect:

- Raw unobscured originals from the photographer's scratch path.
- Photos that were never published.
- Automatic inclusion of every Apple Photos shot on a teacher's personal phone.

If notifications are enabled in your build, they tip you toward new published items; they are not a second photo archive.
""",
)

atom(
    "turning-off",
    "Turning receiving off",
    ["receiving-streams"],
    ["stream-prefs", "settings", "help"],
    ["receiver", "guardian", "member"],
    ["turning-off"],
    "Dial down or stop receiving without leaving the Click — leaving is a bigger door.",
    """
You can reduce or stop receiving while remaining a member — useful when you need a quiet week but your child should still be recognisable on the roster.

Leaving the Click is the bigger action (future recognition / access implications). Prefer the receive dial when the only problem is feed noise.
""",
)

atom(
    "privacy-receiving-not-enrolling",
    "Receiving is not enrolling",
    ["receiving-streams", "looking-after-people"],
    ["stream-prefs", "enrolment", "help"],
    ["receiver", "guardian", "new"],
    ["privacy-receiving-not-enrolling"],
    "You can receive streams without putting your face on a roster; enrolment remains a separate consent.",
    """
Receiving published photos does not enrol your biometrics. Enrolment is a separate, explicit path.

Likewise, enrolling a child does not force you to receive the entire school firehose — set the dial.

Keep these mental model pieces separate when explaining the product to another parent. Mixing them creates fear that is unnecessary or consent that is incomplete.
""",
)

atom(
    "troubleshooting-receive",
    "Troubleshooting receiving",
    ["receiving-streams"],
    ["stream-prefs", "click-detail", "home", "help"],
    ["receiver", "guardian", "admin", "photographer"],
    ["troubleshooting-receive"],
    "Check membership, streaming toggle, publish actually happened, then your dial — in that order.",
    """
See nothing?

1. Are you a member of the Click?
2. Has an admin enabled streaming?
3. Did a photographer **publish** finished items (not only capture to Photos)?
4. Is your receive scope too tight for what was published?
5. Network / offline cache — try again when online if your build caches packs and streams differently.

Still broken with all five green? That is a defect worth reporting — not a reason to demand teachers AirDrop instead forever.
""",
)

atom(
    "vs-airdrop-albums",
    "Versus AirDrop and shared albums",
    ["receiving-streams", "school"],
    ["help", "home"],
    ["receiver", "school-staff", "guardian", "admin"],
    ["vs-airdrop-albums"],
    "Streaming keeps distribution inside a consent-scoped Click; AirDrop and shared albums skip that machinery.",
    """
AirDrop, WhatsApp groups, and shared albums are familiar — and they routinely leak unobscured faces because the redaction step was manual and skipped.

myClick streaming is slower to adopt and stricter: obscure first, publish to members who opted in, respect receive scope.

Schools can still export finished photos for a yearbook pipeline. Streaming is the parent-facing distribution path that matches the consent model — not a ban on every other tool.
""",
)

atom(
    "pointers-other-hubs",
    "Pointers to other hubs",
    ["receiving-streams"],
    ["help"],
    ["receiver", "guardian", "member", "new"],
    ["pointers-other-hubs"],
    "Receiving sits beside photographing, enrolment, and admin toggles — follow the links when the dial is not the real issue.",
    """
If your question is actually:

- **Why faces look wrong** → Photographing / Looking after people.
- **Who can publish** → Photographing + Running a Click.
- **School sports day rollout** → School hub.
- **What myClick is at all** → Getting oriented.

Receiving streams is one hub on purpose. It should stay short and operational.
""",
)

# ---------------------------------------------------------------------------
# School (16)
# ---------------------------------------------------------------------------

atom(
    "why-schools-use-myclick",
    "Why schools use myClick",
    ["school", "getting-oriented"],
    ["help", "home", "import"],
    ["school-staff", "admin", "guardian"],
    ["why-schools-use-myclick"],
    "Replace hours of manual consent cross-check and face redaction with on-device recognition under opted-in Clicks.",
    """
Schools already photograph children. The pain is not "we need more cameras." The pain is **consent logistics** and **manual touch-up**: spreadsheets, Photoshop, fear of the one unconsented face in the newsletter.

myClick turns that into:

- Opt-in recognition rosters inside Clicks.
- Mode B batch processing for DSLR / existing shoots.
- Mode A on premises for staff who shoot on phones.
- Streaming to guardians who want the moments — without posting clear strangers to a public page.

Pitch it as a **workflow tool** that reduces leak risk, not as abstract privacy philosophy. Teachers feel the hours; parents feel the trust.
""",
)

atom(
    "every-teacher-photograph-safely-stream-to-parents",
    "Every teacher can photograph safely — and stream to parents",
    ["school"],
    ["camera", "import", "stream-prefs", "help", "home"],
    ["school-staff", "admin", "guardian", "photographer"],
    ["every-teacher-photograph-safely-stream-to-parents"],
    "Differentiator: staff capture under asymmetric school Clicks; guardians receive finished moments without a stranger-face lottery.",
    """
This is the school differentiator to say in one breath:

**Any approved teacher (or staff photographer) can shoot or import under the school / class Click, keep opted-in children clear, obscure everyone else, and — when streaming is on — publish finished moments to guardians who chose to receive.**

Why that matters:

- You are not limited to one official photographer who "knows the spreadsheet."
- Parents are not asked to trust an open shared album.
- Consent lives in membership + enrolment, not in a race to blur before the newsletter deadline.

What it is not: surveillance of classrooms for admin dashboards. Publishing is deliberate. Receiving is opted. Recognition is on-device.

Roll this out with asymmetric ACL (staff capture), guardian opt-in for children, premises on school grounds, and a clear parent explanation of forward-only revocation.
""",
)

atom(
    "class-vs-marketing-click",
    "Class Click vs marketing Click",
    ["school", "running-a-click"],
    ["clicks-list", "click-detail", "help"],
    ["school-staff", "admin"],
    ["class-vs-marketing-click"],
    "Class Clicks serve a cohort; marketing Clicks serve school-wide storytelling — do not mash them without thought.",
    """
**Class Click** — one class (or tight cohort). Guardians join to opt children in. Teachers capture. Streaming for class life works well.

**Marketing / school photo Click** — wider roster of opted-in children for newsletters, admissions, social. Capture stays on staff (asymmetric). Premises on school grounds.

You can run both. What hurts is one mega-Click with unclear ACL and every parent as photographer. Separate purpose → separate Click when the audience and blast radius differ.
""",
)

atom(
    "asymmetric-acl-staff",
    "Asymmetric ACL for staff",
    ["school", "running-a-click"],
    ["click-members", "click-detail", "help"],
    ["school-staff", "admin"],
    ["asymmetric-acl-staff"],
    "Staff capture; parents generally do not — required pattern for large school Clicks.",
    """
For institutional Clicks, set capturer ACL so **staff (and approved photographers)** capture, not the entire parent body.

Parents still matter: they join, enrol children, receive streams, and can be admins in some governance models — but "800 parents may shutter" is not the safe default.

Approve photographer rights per person; require accept; remove capture when staff leave.
""",
)

atom(
    "opt-in-children-roster",
    "Opt-in children roster",
    ["school", "looking-after-people"],
    ["roster", "enrolment", "join", "help"],
    ["school-staff", "admin", "guardian"],
    ["opt-in-children-roster"],
    "Children are recognisable because a guardian opted them in — not because a census spreadsheet assumed yes.",
    """
Build the recognition roster from guardian enrolment. That is the school-friendly consent story.

Operational tips:

- Invite guardians with clear instructions (join → enrol child → set receive).
- Do not batch-enrol from an old portrait day folder in a back office.
- Accept that some children will remain obscured — that is success, not failure.
- When a child leaves the school, remove them promptly; remember forward-only limits for past photos.
""",
)

atom(
    "mode-b-school-workhorse",
    "Mode B is the school workhorse",
    ["school", "photographing"],
    ["import", "import-review", "help"],
    ["school-staff", "photographer", "admin"],
    ["mode-b-school-workhorse"],
    "Most school photography still arrives from DSLRs and shared drops — Mode B is how myClick meets that reality.",
    """
Many school shoots will not start in the myClick shutter. They start on a DSLR or a parent's camera.

**Mode B** is how those batches become consent-aware outputs: choose the Click, import, review on a grid, export obscured results. Originals stay in your existing storage policy; myClick does not become the DAM.

Train one or two staff deeply on Mode B before you mandate Mode A for everyone. Wins compound when the newsletter pipeline stops depending on heroic late-night Photoshop.
""",
)

atom(
    "mode-a-on-premises",
    "Mode A on school premises",
    ["school", "photographing"],
    ["camera", "premises", "capture-review", "help"],
    ["school-staff", "photographer"],
    ["mode-a-on-premises"],
    "Phone capture on grounds with the school Click active — chip check, then shoot.",
    """
Mode A shines when staff already have a phone out on grounds: sideline moments, classroom celebrations, quick assemblies.

Checklist:

- Photographer grant accepted on the right Click.
- Premises cover where you are standing.
- Viewfinder chip shows the school / class Click.
- Streaming publish is a separate deliberate step if parents should receive the moment.

Normal Mode is fine for a photo of a trophy with no faces. It is the wrong default on the pitch.
""",
)

atom(
    "premises-school-grounds",
    "Premises = school grounds",
    ["school", "running-a-click"],
    ["premises", "click-detail", "help"],
    ["admin", "school-staff"],
    ["premises-school-grounds"],
    "Draw the campus; keep sports venues honest; avoid unrestricted school Clicks.",
    """
Set premises to real school grounds (and satellite sports fields if needed). Photographers off-campus should not silently inherit the full school recognition set unless you intentionally designed that.

If a match is at an away venue, decide the policy: temporary premises, a different Click, or accept that recognition may be empty / Mode B later.

Unrestricted school Clicks are almost always the wrong convenience.
""",
)

atom(
    "shared-school-apple-id-pattern",
    "Shared school Apple ID pattern",
    ["school"],
    ["settings", "help", "click-members"],
    ["school-staff", "admin"],
    ["shared-school-apple-id-pattern"],
    "Some schools use a shared marketing Apple ID — treat it as a controlled system account, not a casual login.",
    """
A shared `marketing@school…` Apple ID can be a pragmatic institutional account. It is still one account principal in myClick.

Hardening habits:

- Limit who knows the credentials.
- Prefer individual staff accounts with admin / photographer grants when workable.
- Document handover when marketing staff change.
- Do not enrol children's faces under a shared login from a personal device with a messy photo library open beside it.

Help cannot replace your school's access-control policy; it can refuse to romanticise shared passwords.
""",
)

atom(
    "photographer-approval-for-staff",
    "Photographer approval for staff",
    ["school", "running-a-click"],
    ["click-members", "help"],
    ["admin", "school-staff", "photographer"],
    ["photographer-approval-for-staff"],
    "Onboard staff with explicit capture grants; offboard by removing can_capture the same week they leave.",
    """
Staff photographer onboarding:

1. Member account exists (invite).
2. Admin grants / approves photographer.
3. Staff accepts.
4. Short practical drill: Mode A chip check + Mode B tiny batch.

Offboarding: remove capture (and admin) promptly. Forward-only still applies to photos already published — another reason not to delay.
""",
)

atom(
    "streaming-for-guardians-sports-day",
    "Streaming for guardians on sports day",
    ["school", "receiving-streams"],
    ["stream-prefs", "home", "help"],
    ["school-staff", "guardian", "admin", "receiver"],
    ["streaming-for-guardians-sports-day"],
    "Enable streaming, publish finished moments, tell parents how to set receive scope before the starting gun.",
    """
Sports day / concert playbook:

1. Admin enables streaming on the relevant Click(s) ahead of time.
2. Guardians join, enrol, set receive dial **before** the day.
3. Staff photograph under the Click; review; publish finished items.
4. Parents receive in-app — not a public Facebook album.

Communicate forward-only and fail-closed in the same note. Parents handle honesty better than a surprise blur with no explanation.
""",
)

atom(
    "what-school-promises-parents",
    "What a school can promise parents",
    ["school"],
    ["help", "join"],
    ["school-staff", "admin", "guardian"],
    ["what-school-promises-parents"],
    "Promise process and posture — not perfection, not retroactive scrub, not a cloud face gallery.",
    """
Safe promises:

- We use an opt-in roster for recognition.
- Staff capture under controlled rights.
- Unrecognised faces are obscured; we fail closed.
- Streaming is optional for guardians.
- We cannot un-share photos already on other devices.

Unsafe promises:

- "Nobody will ever appear blurred by mistake."
- "We can delete the photo from every grandparent's phone."
- "The vendor keeps all school photos safe in their cloud album."

Align newsletter and admissions copy with those lines.
""",
)

atom(
    "rollout-start-small",
    "Rollout: start small",
    ["school"],
    ["help", "clicks-list"],
    ["admin", "school-staff"],
    ["rollout-start-small"],
    "One class or one marketing workflow first — prove Mode B and guardian opt-in before whole-school mandates.",
    """
Suggested rollout:

1. One willing class **or** one marketing pipeline (not both on day one unless staffed).
2. Train two admins and a handful of photographers.
3. Get guardians through join + enrol + receive once.
4. Run a real event (assembly, match, newsletter batch).
5. Collect friction; fix process; then widen.

Whole-school mandates before Mode B is fluent create spreadsheet nostalgia.
""",
)

atom(
    "who-talks-to-whom",
    "Who talks to whom",
    ["school"],
    ["help", "click-invite"],
    ["admin", "school-staff", "guardian"],
    ["who-talks-to-whom"],
    "Admins own Click configuration; guardians own child enrolment; staff photographers own capture quality; Help owns how-to.",
    """
RACI in plain English:

- **School admin / Click admin** — premises, ACL, streaming toggle, invites, staff photographer grants.
- **Guardians** — join, enrol dependents, receive dial, questions about their child.
- **Staff photographers** — Mode A/B practice, review before publish.
- **myClick Help** — product how-to (this site).
- **Legal / Information Officer** — DPA, Privacy Policy, formal POPIA basis — not replaced by Help.

When parents ask legal questions, do not invent answers from a Help atom. Escalate inside the school.
""",
)

atom(
    "what-myclick-is-not-for-schools",
    "What myClick is not for (schools)",
    ["school"],
    ["help"],
    ["school-staff", "admin"],
    ["what-myclick-is-not-for-schools"],
    "Not CCTV, not a full SIS, not a public CDN for clear faces, not Android-first, not retroactive scrub.",
    """
Do not buy or pitch myClick as:

- Classroom surveillance / live CCTV.
- A student information system.
- A public marketing CDN that ignores opt-in.
- A guarantee that every historical archive will be re-scrubbed.
- An Android staff-phone solution at v1.

Do pitch it as consent-aware capture + import processing + optional guardian streaming under Clicks.
""",
)

atom(
    "beta-offer",
    "Closed beta — what may be offered",
    ["school"],
    ["help"],
    ["school-staff", "admin"],
    ["beta-offer"],
    "Closed beta may include free Pro for participating parents and a free school account — conditional, not a forever public promise.",
    """
For schools in a **closed beta**, myClick may offer arrangements such as free Pro for that school's participating parents and a free school account for the duration of the beta. That framing comes from the founding plan for early school partners.

This is **not** a permanent public price list. Terms can differ by agreement, geography, and phase. Nothing in Help overrides a written beta or commercial agreement with your school.

If you are evaluating myClick for beta: ask the myClick contact what applies to *your* school this term, and put it in writing. If you are a parent, ask your school whether they are in a closed beta and what they were offered — do not assume a website rumour equals entitlement forever.
""",
)

print(f"Wrote atoms into {ROOT / 'atoms'}")


# ---------------------------------------------------------------------------
# Hubs
# ---------------------------------------------------------------------------

HUBS = [
    (
        "getting-oriented",
        "Getting oriented",
        "Start here if myClick is new. What it is, what a Click is, where photos go, and what we never do.",
        [
            "what-myclick-is",
            "what-is-a-click",
            "account-one-human",
            "first-open",
            "joining-a-click",
            "consent-what-you-agree",
            "roles-comparison-short",
            "where-photos-go",
            "what-we-never-do",
            "stuck-where-is-help",
            "what-is-not-in-v1",
        ],
    ),
    (
        "photographing",
        "Photographing",
        "Capture and import under a Click: recognition, Mode A and Mode B, review, fail-closed, premises.",
        [
            "photographer-means-can-capture",
            "recognition-plain-english",
            "recognition-set-from-identity",
            "viewfinder-chip",
            "post-shutter-review",
            "normal-mode",
            "mode-a-capture",
            "mode-b-import",
            "fail-closed",
            "face-only-obscuring",
            "video-live-photo-expectations",
            "finished-photo-and-originals",
            "troubleshooting-clear-or-blurred",
            "premises-matter",
        ],
    ),
    (
        "looking-after-people",
        "Looking after people",
        "Enrolment, guardians, dependents, leaving, and forward-only revocation — the human side of recognition.",
        [
            "who-this-hub-is-for",
            "enrolling-a-person",
            "what-enrolment-stores",
            "enrolment-frames-discarded",
            "adding-vs-enrolling",
            "joining-to-opt-child-in",
            "co-guardians-honest",
            "removing-or-leaving",
            "revocation-forward-only",
            "re-enrol-when-appearance-changes",
            "subject-contributor-role",
            "privacy-for-dependents",
        ],
    ),
    (
        "running-a-click",
        "Running a Click",
        "Admin stewardship: create, invite, ACL, premises, streaming toggle, remove, point people at Help.",
        [
            "what-admin-can-do",
            "creating-a-click",
            "click-categories",
            "inviting-people",
            "approving-photographer-requests",
            "capturer-acl-symmetric-vs-asymmetric",
            "premises-manage",
            "unrestricted-clicks-warning",
            "streaming-click-toggle",
            "removing-a-member",
            "multiple-admins",
            "point-members-at-help",
        ],
    ),
    (
        "receiving-streams",
        "Receiving streams",
        "How published photos reach members: enablement, the receive dial, troubleshooting, vs AirDrop albums.",
        [
            "what-streaming-is",
            "who-publishes",
            "receive-scope-dial",
            "where-set-receive-scope",
            "my-family-vs-everything",
            "admin-must-enable-streaming",
            "what-you-see-when-receiving",
            "turning-off",
            "privacy-receiving-not-enrolling",
            "troubleshooting-receive",
            "vs-airdrop-albums",
            "pointers-other-hubs",
        ],
    ),
    (
        "school",
        "School / institutional",
        "School overlay: why schools use myClick, the teacher→parents differentiator, ACL, Mode B, rollout, beta framing.",
        [
            "why-schools-use-myclick",
            "every-teacher-photograph-safely-stream-to-parents",
            "class-vs-marketing-click",
            "asymmetric-acl-staff",
            "opt-in-children-roster",
            "mode-b-school-workhorse",
            "mode-a-on-premises",
            "premises-school-grounds",
            "shared-school-apple-id-pattern",
            "photographer-approval-for-staff",
            "streaming-for-guardians-sports-day",
            "what-school-promises-parents",
            "rollout-start-small",
            "who-talks-to-whom",
            "what-myclick-is-not-for-schools",
            "beta-offer",
        ],
    ),
]

for hub_id, title, intro, atoms in HUBS:
    atom_lines = "\n".join(f"- {a}" for a in atoms)
    write(
        f"hubs/{hub_id}.md",
        f"""---
id: {hub_id}
title: {title}
---

{intro}

## Topics

{atom_lines}
""",
    )

print(f"Wrote {len(HUBS)} hubs")


# ---------------------------------------------------------------------------
# Articles
# ---------------------------------------------------------------------------

write(
    "articles/getting-started.md",
    """---
id: getting-started
title: Getting started with myClick
summary: A short reading path from zero to useful — what myClick is, joining, consent, and where to go next.
hubs: [getting-oriented]
roles: [new, member, guardian]
atoms:
  - what-myclick-is
  - what-is-a-click
  - account-one-human
  - first-open
  - joining-a-click
  - consent-what-you-agree
  - where-photos-go
  - what-we-never-do
  - stuck-where-is-help
---

# Getting started with myClick

Read these atoms in order if you are new. Skim what you already know; do not skip consent or "what we never do."

After this path:

- Photographers → **Photographing** hub.
- Guardians enrolling children → **Looking after people**.
- Admins → **Running a Click**.
- Parents mainly receiving → **Receiving streams**.
- School staff → **School** hub (and the school walkthrough article).
""",
)

write(
    "articles/school-walkthrough.md",
    """---
id: school-walkthrough
title: School walkthrough (sales and beta)
summary: Institutional reading path — differentiator, Click shapes, Mode B, streaming sports day, promises, rollout, beta framing.
hubs: [school]
roles: [school-staff, admin]
atoms:
  - why-schools-use-myclick
  - every-teacher-photograph-safely-stream-to-parents
  - class-vs-marketing-click
  - asymmetric-acl-staff
  - opt-in-children-roster
  - mode-b-school-workhorse
  - mode-a-on-premises
  - premises-school-grounds
  - shared-school-apple-id-pattern
  - photographer-approval-for-staff
  - streaming-for-guardians-sports-day
  - what-school-promises-parents
  - rollout-start-small
  - who-talks-to-whom
  - what-myclick-is-not-for-schools
  - beta-offer
---

# School walkthrough

Use this path when talking to a school lead or onboarding a closed-beta campus. Lead with the differentiator atom; close with honest promises and soft beta framing.

Pair with **Running a Click** for ACL/premises detail and **Receiving streams** for parent dial questions.
""",
)

print("Wrote articles")
print("Bootstrap corpus writer finished.")
