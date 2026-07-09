---
id: recognition-plain-english
title: Recognition in plain English
hubs: [photographing, looking-after-people]
screens: [camera, capture-review, import-review, enrolment, help]
roles: [photographer, guardian, member, new]
intents: [recognition-plain-english]
summary: On-device matching: enrolled faces stay clear; everyone else is obscured. Fail closed when unsure.
---

Recognition means: for each face in a photo or frame, myClick asks whether that face matches someone on the **active recognition set**. If yes, the face stays clear. If no — or if the pipeline cannot decide — the face is obscured.

Matching runs on the iPhone (Neural Engine). The durable biometric artefact is an **embedding** (a compact face vector), not a cloud folder of kid selfies.

Unrecognised faces are not enrolled by accident. Their embeddings are computed in memory for the obscure-or-keep decision and then zeroed. That is deliberate: we do not build a database of children we do not have consent to remember.

Fail-closed is the rule. Ambiguity obscures. You can review after capture; you should not expect the system to "guess clear" when unsure.
