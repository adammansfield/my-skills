---
name: guide-with-docs
description: Use only when called by the improve-architecture skill.
---

Before starting the interview, check that both the "guide-me" and "domain-modeling" skills can be loaded. If either is unavailable, show the install command for each missing one, then stop:

- "guide-me": `npx skills add adammansfield/my-skills --skill guide-me`
- "domain-modeling": `npx skills add adammansfield/my-skills --skill domain-modeling`

Leave setup to the user: do not substitute another workflow or install skills automatically.

Once both dependencies are available, load and apply them together.

During the interview, apply "domain-modeling" in conversation only; write its glossary updates and decision records once the user confirms the shared understanding.
