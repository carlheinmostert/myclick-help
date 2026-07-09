---
id: what-we-never-do
title: What we never do
hubs: [getting-oriented, school]
screens: [help, settings, home]
roles: [new, member, guardian, school-staff, admin]
intents: [what-we-never-do]
summary: No cloud face gallery, no stranger biometric database, no silent photographer grants, no third-party tracking SDKs.
---

Short list of lines we do not cross:

- **No raw face photo gallery on our servers for recognition.** Embeddings only, end-to-end encrypted with keys the company cannot casually use as a face search engine.
- **No persistent biometric for unconsented faces.** Strangers are matched in memory and forgotten.
- **No silent capture grants.** Photographer rights require accept, not just admin toggle-and-hope.
- **No third-party analytics / crash / tracking SDKs** in the privacy posture we publish. Apple-native crash reports via App Store Connect only.
- **No pretending revocation rewrites the past.** Forward-only is the honest model.
- **No intercepting Apple Camera** as a silent filter on everything you shoot. myClick is its own camera and import path.

If a future feature would break one of these, it has to change the public promise in the same change — not quietly.
