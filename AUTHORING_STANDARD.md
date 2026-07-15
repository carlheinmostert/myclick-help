# Help authoring standard — voice, grounding, accuracy

Every atom passes three tests before it ships: it speaks in the reader's
language (**voice**), every product claim traces to an acknowledged fact
(**grounding**), and every load-bearing fact is proven by a test
(**accuracy**). Voice makes an atom worth reading; grounding and accuracy make
it safe to trust. This standard is the settled direction; the pipeline that
enforces it is still being built (see [Current reality](#current-reality)).

Anchors: founder voice ([`README.md`](README.md)), the evidence model
([`ARCHITECTURE.md`](ARCHITECTURE.md) → *App contract evidence*), and **ADR-0037**
(*grounding + projection*) in the private `myClick` app repo.

## Table of contents

1. [Part 1 — Voice: plain decision-support](#part-1--voice-plain-decision-support)
2. [Part 2 — Grounding: every claim traces to an acknowledged fact](#part-2--grounding-every-claim-traces-to-an-acknowledged-fact)
3. [Part 3 — Accuracy: agent-authored, so verify](#part-3--accuracy-agent-authored-so-verify)
4. [Worked example — the click-categories atom](#worked-example--the-click-categories-atom)
5. [Current reality](#current-reality)
6. [Author checklist](#author-checklist)

## Part 1 — Voice: plain decision-support

Write for the person in front of the screen — an organisation admin, a parent, a
teacher — **not** for the owner and not for an engineer. Say what the reader
needs to decide or do, in their words.

**Hard rule: cut any sentence that does not change what the reader does or
decides.** That single rule removes internal architecture vocabulary — "ACL",
"blast radius", "roster patterns", "primitive", "symmetric / asymmetric" — and
keeps the genuinely useful "which one do I pick, and what happens as a result".

- Reader-facing labels come from the app's **real UI strings** (the category the
  app shows as "Organisation"), never invented or paraphrased.
- Founder voice: plain, warm, honest about limits. Name the limit plainly rather
  than hiding it.
- Same house rules as the rest of the corpus: no emoji, no coral (`#FF6B35`).

## Part 2 — Grounding: every claim traces to an acknowledged fact

Per **ADR-0037**, every product claim in an atom must trace to a **projected,
acknowledged fact**:

- the fact is present in [`evidence/app-contracts.json`](evidence/app-contracts.json)
  (the allowlisted projection of the app's behaviour), **and**
- a human has reviewed that exact fact in
  [`evidence/acknowledgements.json`](evidence/acknowledgements.json), recorded by
  its hash. A changed fact leaves the acknowledgement stale and fails validation
  loudly until an author re-reviews it.

**If the evidence does not support a claim, cut the claim** — do not soften it,
do not hedge it, cut it.

An atom that makes product claims but maps to **no** acknowledged fact is an
**orphan**. An orphan is where hallucinations live. Orphans must not persist once
their area is contracted: when real facts exist for an atom's area, that atom is
either grounded against them or removed.

## Part 3 — Accuracy: agent-authored, so verify

The contracts in `app-contracts.json` are **agent-authored** — an AI reads the
code and writes the facts. **Authorship confers no authority.** A fact is not
true because an agent wrote it; it is true because it has been verified. How much
verification depends on what the fact carries:

| Fact type | Examples | Bar to ship |
| --- | --- | --- |
| **Load-bearing** | privacy, permissions, retention, recognition, destinations | **Test-anchored.** Not trusted until an automated test asserts *exactly* that behaviour. No test → the claim is a **test obligation**: write the test first, or do not ship the claim. |
| **Ordinary UI** | labels, where a control lives, screen flow | Cited code **plus** an adversarial-verification pass: a second agent tries to refute the fact against the code, and it ships only if the refutation fails. |

The owner signs off the load-bearing facts. Acknowledgement is that human step.

## Worked example — the click-categories atom

`click-categories` shipped as an orphan — in `hubs/running-a-click.md` and the
topic map, but mapped to no fact and no acknowledgement. With no contract to
check it against, it invented its content:

> *As shipped:* "Same primitive, different shapes: family, class, marketing — ACL
> and roster patterns differ… a marketing Click with 'every parent can capture'
> is usually the wrong blast radius."

Each part of the standard catches a different failure:

1. **Voice** — "primitive", "ACL", "roster patterns", "blast radius" are
   owner/engineer words; none change what the reader decides. Cut them.
2. **Grounding** — the atom maps to no acknowledged fact: an orphan. The
   categories were hallucinated. The real enum is
   `ClickCategory { family, school, peer }`, where `school` shows in the UI as
   **"Organisation"**. "Class" and "marketing" are *use-cases*, not categories —
   invented.
3. **Accuracy** — the one useful claim that survives, "in an Organisation only
   approved staff can take photos; parents receive", is a **permission** claim →
   load-bearing. **No per-category capture-ACL test exists today.** So that
   sentence is a **test obligation**: write the test in the app repo asserting
   the Organisation category's capture rule, get owner sign-off, *then* write the
   sentence. That is the accuracy rule working as intended.

Grounded, reader-facing rewrite (using real labels, claims kept only where
verifiable):

> When you create a Click you choose a category: **Family**, **Organisation**, or
> **Peer**. The category sets who is expected to take photos and who mainly
> receives them. `[Organisation: only approved staff photograph; everyone else
> receives — PENDING TEST before this line ships.]`

## Current reality

This standard is aspirational until the pipeline lands. Today the app repo has
**zero** `help-contract.yaml` files and **no projector**, so
`evidence/app-contracts.json` is a small hand-seeded **bootstrap slice**, not a
full projection. Until ADR-0037's pipeline is built: ground against the bootstrap
slice, flag orphans by hand, and treat every load-bearing claim as a test
obligation rather than a settled fact.

## Author checklist

- [ ] Every sentence changes what the reader does or decides — no owner/engineer
      vocabulary.
- [ ] Every reader-facing label matches a real app UI string.
- [ ] Every product claim maps to an acknowledged fact (hash present in
      `evidence/acknowledgements.json`); no orphans.
- [ ] Every load-bearing claim (privacy, permissions, retention, recognition,
      destinations) has a test asserting exactly it — otherwise it is a written
      test obligation, not shipped prose.
- [ ] Ordinary UI facts cite code and pass an adversarial-verification pass.
- [ ] Owner has signed off the load-bearing facts.
- [ ] Founder voice; honest about limits; no emoji; no coral.
