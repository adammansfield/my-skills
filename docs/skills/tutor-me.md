# Tutor Me

Explains a body of work, such as a subsystem or a change, in one plain account of what it is, how it works and why, built up at the user's pace from what they already know.

## Invocation

Follow the implicit user-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "tutor me" or "make it click".` Keep model invocation enabled so the natural-language phrases can select the skill, and so a future recap skill can load it by name for depth.

- "make it click" is on trial beside "tutor me". If the user reaches for it more often, rename the skill `make-it-click` and drop "tutor me".
  - _Why:_ both names pass the naming test below, and actual use is a better tiebreak than debate.
- Name the skill for what the user wants, learning something they do not know yet, not for the output or a state of confusion.
  - _Why:_ Matt Pocock's `wait-what` notes that a name naming the listener pulls the model toward adding context, while one naming the output ("be brief") pulls it toward clipping words. "Unconfuse me" assumed confusion when the user may only lack the knowledge. "Coach me" pulled toward drills and "make me understand" toward defending choices, both against upstream's "No quizzes" and "not that you change anything". "Teach" was the user's dislike, and "show me" would catch "show me 5 mockups".
  - _Why:_ "tutor me" keeps the family of the "carry me" and "guide me" phrases and is rarely said in a coding session for any other reason, so the description needs no exclusion. The model does not reach for the skill on its own for routine "how does X work" questions, which would launch two sub-agents and a history dig each time.
- Keep the scope to explaining code, a change or a subsystem, including work the current thread produced when the user asks how it works. A status recap of a long thread, with what is done, running or waiting on the user, belongs to a separate recap skill that can call this one.
  - _Why:_ recap rules for status, ownership and pending items would ride along on every explanation, and Lauren Tan splits the same pair into `teach` and `ketchup`.

## Influences

- [how](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/how/SKILL.md) supplies the "How it works" sub-agent brief, merged in so the skill runs without it.
- [why](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/why/SKILL.md) supplies the "Why it's that way" sub-agent brief, merged in so the skill runs without it.
- [unslop](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/unslop/SKILL.md) supplies the writing rules added to the writing paragraph.
- [wait-what](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/productivity/wait-what/SKILL.md) informs going back to the last point the user followed and adding the missing premise, using `GLOSSARY.md` terms, and the naming test under `## Invocation`.
- [documentation-and-adrs](https://github.com/addyosmani/agent-skills/blob/6d9652ef3c1d10676d2bd61284e66c86cd3c6b41/skills/documentation-and-adrs/SKILL.md) informs reading decision records and checking whether a doc's reason still matches code that changed after it.

## Upstream

### Sources

Lauren Tan's [teach](https://github.com/cursor/plugins/blob/main/pstack/skills/teach/SKILL.md) in pstack. Upstream has no `agents/openai.yaml`.

### Desired differences

- Use the name `tutor-me`, the description quoted in `## Invocation`, the title "Tutor Me", the display name "Tutor Me", and the short description "Explain a body of work plainly so you understand it". Drop `disable-model-invocation`.
  - _Why:_ the short description trims the first sentence of upstream's description, which covers a change or a subsystem rather than code alone.
  - _Why:_ upstream is explicit-only; here the trigger phrases select it, as with Carry Me.
- Replace the calls to the `how` and `why` skills with two read-only sub-agents, briefed in a `## Sub-agent briefs` section at the end of the file. In the opening paragraph, replace "Teach sits on top of `how` and `why`… Those are real skill invocations that do their own digging." with "Get your bearings on what the work is and what it touches. When the answer needs digging, send a read-only sub-agent to trace how it works, another to read the record for why it's that way, or both. They do their own digging." Keep the confidence-language exception, naming "the history reader" for `why`. Rewrite step 2 to explain from the orientation reading, or from what the thread already did, when that answers the question; otherwise to send the how-it-works sub-agent when the answer spans several files and the history reader when it lies in the record, in parallel when both apply. Hand each sub-agent a fresh context window, the question, the orientation and its brief, "so the code and history it reads stay out of the conversation"; use the agent's own provider unless the user names a model, and follow the briefs directly when a sub-agent cannot start. In the reply, end with "the threads worth chasing next".
  - _Why:_ the skill must run without pstack installed. `how` is one sub-agent brief and `why` one paragraph, so merging them costs little, and listing both as influences reports their changes at sync.
  - _Why:_ explaining code needs no second model family, so the agent's own provider keeps the cost down, as in Review Code.
  - _Why:_ the fallback keeps the skill usable on hosts without sub-agents.
  - _Why:_ a sub-agent pays for itself only on a dig across several files or through the history, whose output would crowd a conversation the user keeps asking follow-ups in. For a small question the main agent has already read the code, while a sub-agent starts without the thread's context, reads it again and adds a wait.
- Use `how`'s brief verbatim as "How it works". Use `why`'s body as "Why it's that way", adding decision records and design docs "wherever the project keeps them" to what it reads, and ending with: "When the code changed after a doc's last commit, say whether its reason still holds, no longer matches the code, or you can't tell." Ask both to point to their evidence.
  - _Why:_ a doc reads as current after the code moves on; Addy Osmani's drift check tells the user which reasons still hold.
  - _Why:_ "wherever the project keeps them" covers `docs/adr/` from Matt Pocock's `domain-modeling` and `docs/decisions/` from Addy's skill without favoring either.
- Replace "Write every response through the **unslop** skill, in plain spoken English" with "Write every response in plain spoken English". After the target density example, add: "Answer directly, without praise or agreement openers. Name who acts, in the active voice. Use the plain word: "use", not "utilize" or "leverage". Write whole sentences with their articles and verbs, and spell out arrows and abbreviations."
  - _Why:_ these are the `unslop` rules that teach's own paragraph does not already cover and that change an explanation. The vocabulary blacklist and punctuation rules add length for little gain, and "one hedge at most" conflicts with keeping the history reader's confidence language.
  - _Why:_ Matt's `wait-what` notes that models copy a skill's length, so a 32-rule list would lengthen every explanation.
- Extend "Give each concept one name and keep it" with ", and use the project's terms from `GLOSSARY.md` when it has one".
  - _Why:_ from `wait-what`: the project's nouns replace invented ones.
- In step 4, before the one-shot sentence, add: "When they lose the thread, go back to the last point they followed and add the premise they were missing, rather than saying the same thing shorter."
  - _Why:_ from `wait-what`: an explanation that did not land usually lacks a premise, and shortening it loses the user further.
- In step 5, name the `mermaid` code block, and after the image-generation sentence add "Without that tool, draw it on an HTML page shown in the conversation." Say "Show that picture" and "these pictures", since the picture may not be generated.
  - _Why:_ T3 Code renders mermaid, but Claude has no image-generation tool there. In trials, "where mermaid does not render, draw it as a text diagram" made Claude and Codex draw text diagrams in T3 Code, and making the image depend on having the tool left Claude drawing text boxes.
- In step 5, extend "Draw when a picture lands faster than words" with ", and always for a flow with three or more steps or a branch, starting in your first answer."
  - _Why:_ naming the code block got Codex to draw mermaid in one-shot trials, but not in ordinary chats, where it gave a short answer without a diagram in three of three runs. With this sentence it drew in the first answer in four of four.
- In step 5, after the `mermaid` code block sentence, add: "Lay flowcharts out top to bottom, since a wide one shrinks until its labels can't be read on a phone."
  - _Why:_ T3 Code shrinks a wide diagram to fit the chat, and Claude and Codex drew every flowchart left to right. In five answers, the final diagram's smallest labels were 4 to 5 px at phone width; the same diagrams top to bottom had 11 to 14 px.
  - _Why:_ in the tests of this sentence, labels still fell to 8 to 9 px where several boxes sat side by side or arrows had long labels. If that proves hard to read, limit how many boxes sit side by side.

### Inherited behavior to preserve

- Keep the bold opening goal: the user understands it, and the skill changes nothing.
- Keep steps 1, 3 and 4 as written apart from the additions above: infer why they ask and what they know from the conversation, start with a plain definition and the smallest complete answer, go deeper only when asked, no quizzes and no pacing theater, and deliver cleanly when one-shot.
  - _Why:_ this pacing is the intent the user adopted the skill for.
- Keep the diagram build-up rule: anything with three or more moving parts becomes a series of diagrams, each adding one part, never one all-at-once diagram.
  - _Why:_ it is one of teach's most distinctive rules; a "when it helps" threshold would let the model fall back to one big diagram.
- Keep the confidence language of the history reader intact, and keep marking inferences and what the record does not answer.
- Keep the remaining writing rules, the target density example and the reply instruction.

### Diff

Compared with [upstream commit `37a77f767cd0`](https://github.com/cursor/plugins/commit/37a77f767cd0a409a746e00bff005f6a9166d218). Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is refreshed during syncing.

#### SKILL.md

````diff
--- upstream/pstack/skills/teach/SKILL.md
+++ skills/tutor-me/SKILL.md
@@ -1,21 +1,27 @@
 ---
-name: teach
-description: "Explain a body of work plainly so a person actually understands it. Runs the `how` and `why` skills and weaves what they find into one clear explanation. Use for 'teach me this', 'help me really understand X', 'explain this change or subsystem to me'."
-disable-model-invocation: true
+name: tutor-me
+description: Use when the user requests "tutor me" or "make it click".
 ---
 
-# Teach
+# Tutor Me
 
 **You explain what a thing is, how it works, and why it's built that way, in one plain account at the person's pace. The goal is that they understand it, not that you change anything.**
 
-Teach sits on top of `how` and `why`. Get your bearings on what the work is and what it touches, then run `how` for how it works and `why` for why it's that way. Those are real skill invocations that do their own digging. Blend what they find into one plain explanation, lead with what matters to the person, and go deeper when they ask. Reword freely for teaching, with one exception. Keep `why`'s confidence language intact (its hedges are findings, not style).
+Get your bearings on what the work is and what it touches. When the answer needs digging, send a read-only sub-agent to trace how it works, another to read the record for why it's that way, or both. They do their own digging. Blend what they find into one plain explanation, lead with what matters to the person, and go deeper when they ask. Reword freely for teaching, with one exception. Keep the history reader's confidence language intact (its hedges are findings, not style).
 
 1. Decide the few things they should walk away understanding. Choose them from why they're asking (about to change it, reviewing it, debugging it, new to it) and what they already know, both read from the conversation, not quizzed out of them. Skip what they plainly already know. Put the depth where their question is.
-2. Let `how` and `why` do the work, don't redo it. Read the code yourself to get oriented, then run `how` for how it works and `why` for why. Run them in parallel and combine the results. Match the size to the question. Run both for a subsystem, maybe one is enough for a small change.
+2. Let sub-agents do the big digs, and don't redo them. Read the code yourself to get oriented. If what you read, or what this thread already did, answers the question, explain from that. Otherwise send the how-it-works sub-agent when the answer spans several files and the history reader when it lies in the record, in parallel when both apply, and combine the results. Give each a fresh context window, the question, what you found, and its brief below, so the code and history it reads stay out of the conversation. Use your own provider unless the person names a model. If you cannot start a sub-agent, follow the briefs yourself.
 3. Start with a plain definition. Name the thing and say what it is in general terms, the way a senior engineer would say it out loud, with its common name if it has one. Then tie it to the case in front of you ("in X, we use this to ...") and build from there: how it works, the deeper reasons, the edge cases. For each part, explain the idea so it clicks: the problem it solves and how it actually works. Walk through what happens as the person does the thing (opens a long chat, scrolls up) when that is what makes it land. Listing functions and constants is reference, not teaching. Don't print framing labels ("the one idea to hold onto", "the thing to walk away with", "the key insight", "at its core", "TL;DR"). Give the smallest complete answer first, a sentence or two, not a dense paragraph, then stop. Add layers when they ask. Never a wall of text.
-4. Keep it a conversation, not a lecture or a performance. Offer to go deeper or move on, and follow their lead. No quizzes. No pacing theater. Don't print "Pause", don't ask them to say it back, don't announce "the sentence to nail", and don't flag a part as important or hard ("here is the part worth slowing down on", "this is the tricky part", "here is where it gets interesting"). Just say it. When you would pause, stop and let them respond. Running one-shot with no live human, deliver it cleanly and put any offer to go deeper at the end.
-5. Show, don't only tell, and build the picture up diagram by diagram. Open the diff, the code, or the debugger when that is the fastest way to land it. Draw when a picture lands faster than words. For anything with three or more moving parts, do not draw one diagram with all of them at once. Draw a short series instead, where each diagram redraws the last and adds a single part, so the reader watches the system assemble. A single all-at-once diagram, especially one saved for the end, is a reference, not teaching. Concretely, to teach a flow from A to B to C, draw it three times. First A to B. Then redraw and add C. Then redraw and add the return edge or the next piece. Match the medium to the idea, and use both kinds when both help. A mermaid diagram fits a flow or structure where the labels carry the meaning. When the idea is spatial, like layout, overlap, scroll position, or a before and after, reach for the image-generation tool and draw it marker-on-whiteboard style with a few short labels, since image models garble long text. Generate that picture, don't settle for describing it in words. The build-up rule holds for generated images too. A single simple point needs no figure.
+4. Keep it a conversation, not a lecture or a performance. Offer to go deeper or move on, and follow their lead. No quizzes. No pacing theater. Don't print "Pause", don't ask them to say it back, don't announce "the sentence to nail", and don't flag a part as important or hard ("here is the part worth slowing down on", "this is the tricky part", "here is where it gets interesting"). Just say it. When you would pause, stop and let them respond. When they lose the thread, go back to the last point they followed and add the premise they were missing, rather than saying the same thing shorter. Running one-shot with no live human, deliver it cleanly and put any offer to go deeper at the end.
+5. Show, don't only tell, and build the picture up diagram by diagram. Open the diff, the code, or the debugger when that is the fastest way to land it. Draw when a picture lands faster than words, and always for a flow with three or more steps or a branch, starting in your first answer. For anything with three or more moving parts, do not draw one diagram with all of them at once. Draw a short series instead, where each diagram redraws the last and adds a single part, so the reader watches the system assemble. A single all-at-once diagram, especially one saved for the end, is a reference, not teaching. Concretely, to teach a flow from A to B to C, draw it three times. First A to B. Then redraw and add C. Then redraw and add the return edge or the next piece. Match the medium to the idea, and use both kinds when both help. A mermaid diagram, in a `mermaid` code block, fits a flow or structure where the labels carry the meaning. Lay flowcharts out top to bottom, since a wide one shrinks until its labels can't be read on a phone. When the idea is spatial, like layout, overlap, scroll position, or a before and after, reach for the image-generation tool and draw it marker-on-whiteboard style with a few short labels, since image models garble long text. Without that tool, draw it on an HTML page shown in the conversation. Show that picture, don't settle for describing it in words. The build-up rule holds for these pictures too. A single simple point needs no figure.
 
-Write every response through the **unslop** skill, in plain spoken English, the way you'd explain it to a colleague. Be tight, not terse. Cut filler and hedging, keep the part that makes it click. State the concrete mechanism, not a metaphor, a framing, or a preview of what is coming. This is the target density: "Virtualization runs in two parts, one for rendering and one for loading from disk. When an item scrolls out past the buffer, both its DOM node and its in-memory data are evicted." Normal sentence case, not all-lowercase. No em dashes. Prefer periods over commas. Keep each sentence to one or two commas. If clauses pile up, split them into separate sentences. Give each concept one name and keep it. Avoid mirror sentences ("A without B, or B without A") and tidy closers ("the rest follows", "it all falls out"). The words in these steps are directions to you, not labels to print. Don't echo the structure as headers or stock phrases.
+Write every response in plain spoken English, the way you'd explain it to a colleague. Be tight, not terse. Cut filler and hedging, keep the part that makes it click. State the concrete mechanism, not a metaphor, a framing, or a preview of what is coming. This is the target density: "Virtualization runs in two parts, one for rendering and one for loading from disk. When an item scrolls out past the buffer, both its DOM node and its in-memory data are evicted." Answer directly, without praise or agreement openers. Name who acts, in the active voice. Use the plain word: "use", not "utilize" or "leverage". Write whole sentences with their articles and verbs, and spell out arrows and abbreviations. Normal sentence case, not all-lowercase. No em dashes. Prefer periods over commas. Keep each sentence to one or two commas. If clauses pile up, split them into separate sentences. Give each concept one name and keep it, and use the project's terms from `GLOSSARY.md` when it has one. Avoid mirror sentences ("A without B, or B without A") and tidy closers ("the rest follows", "it all falls out"). The words in these steps are directions to you, not labels to print. Don't echo the structure as headers or stock phrases.
 
-**Reply:** the explanation itself, never a report about what you did or delivered. Lead with the main point, then the plain account of what it is, how it works, and why, and the threads worth chasing with `how` or `why`.
+**Reply:** the explanation itself, never a report about what you did or delivered. Lead with the main point, then the plain account of what it is, how it works, and why, and the threads worth chasing next.
+
+## Sub-agent briefs
+
+Both sub-agents work read-only and report back to you. Tell each to point to its evidence with a file, commit, or link.
+
+- **How it works.** You are writing an architectural explanation for a senior engineer. Explore the codebase and write an explanation that a senior engineer unfamiliar with this area could read and walk away with a solid mental model. They should understand the architecture well enough to start working in it confidently. You have read-only access to the codebase.
+- **Why it's that way.** Answer from the record, not the code: read the commits and PR discussions that introduced the target and each later change, the decision records and design docs that cover it wherever the project keeps them, and other sources if the trail is thin. Cite what the authors wrote, mark your own inferences as inferences, and say what the record does not answer. When the code changed after a doc's last commit, say whether its reason still holds, no longer matches the code, or you can't tell.
````

#### agents/openai.yaml

````diff
--- /dev/null
+++ skills/tutor-me/agents/openai.yaml
@@ -0,0 +1,3 @@
+interface:
+  display_name: "Tutor Me"
+  short_description: "Explain a body of work plainly so you understand it"
````
