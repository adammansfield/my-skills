# Carry Me

An agent-led design interview that accepts its own recommendations for nearly every decision and asks only when it cannot infer a goal and a wrong guess would be costly, or, in guide mode, asks whenever a consequential choice turns on goals the user has not shared: by default it carries you, the way one player does the heavy lifting for a team, and in guide mode it works like a tour guide who handles the route and asks you to choose at the forks that matter; either way, you confirm on arrival.

## Invocation

Follow the implicit user-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "carry me" or "guide me", not "guide me through" a task.` Keep model invocation enabled so either natural-language phrase, including a spoken "Guide me?" opener, can select the skill, and so `carry-with-docs` can load it by name. The exclusion keeps the common request for step-by-step instructions from starting an interview for users who never meant to invoke it; "carry me" is rarely an ordinary request, so it needs none.

## Packaging

- The skill is named `carry-me`, with the display name "Carry Me" and the short description "Settle design decisions in an agent-led or guided interview".
  - _Why:_ ordinary task matching should not select the interview without one of the phrases.
  - _Why:_ one skill holds both modes. A separate Guide Me skill, adapted in-repo by Carry Me, made every edit to it a second edit and a regenerated snapshot here, and paired with-docs wrappers that differed only in name, while Carry Me ran in more than twenty times as many sessions. Saying "guide me" still starts guide mode, so dropping that skill costs only its slash command and its separate install.
- The interview lives in this skill rather than in a separate workflow skill.
  - _Why:_ grilling's repository splits it into explicit-only `grill-me`, which only calls `grilling`, because its commands may not call other commands. Here `carry-me` stays model-callable, so `carry-with-docs` loads it directly, as `AGENTS.md` allows for skills called by other skills.
- The skill ships `scripts/labels.mts`, the recap check below, written in TypeScript and tested by `scripts/labels.test.mts`.
  - _Why:_ Cross-Platform Scripting's rule 5 picks TypeScript because this repository already runs Node.
  - _Why:_ a script costs no context until it runs, so shipping it with the skill is free for sessions outside T3 Code.

## Structure

`SKILL.md` follows the order the agent works: the opening and design tree, deciding and asking with the two modes, the round loop, fact lookups, the second opinion and its model family, labels, the example round and its question wording, reshaping the tree after answers, and completion with the recap. The opening stays above the first header, and `##` headers mark the rest without changing that order: Deciding and asking, Rounds, Facts, Second opinion, Labels and round format, After the answers, and Completion.

- _Why:_ each paragraph then builds only on terms already introduced, and a rule sits beside what it governs, such as the labels beside the example round. Carry Me once kept grilling's paragraph order and inserted its own paragraphs, which put the labels before the rounds and second opinion they refer to, and fact lookups after the second opinion that relies on them.
- _Why:_ rules that grilling stated twice are stated once: numbering questions lives with the labels, and which questions wait for a later round lives with the round loop rather than with reshaping.
- _Why:_ headers give an agent a named place to find a rule again mid-interview, such as the labels or the second opinion's model family, and match the layout of the other long skills here. Each round stays prose rather than numbered steps: a round loops through newly unblocked decisions and asks while lookups run, which a numbered sequence would flatten, and steps would restate rules that live in their own sections. Adopt steps only if a trial with and without them shows they fix an observed failure.
- _Why:_ everything stays in `SKILL.md` rather than `references/`: every round uses the second opinion's model-family rules, and every T3 Code interview ends with the recap check.

## Design tree and rounds

The skill opens with "Question the design relentlessly until you and the user reach a shared understanding." and maps the work as a **design tree**, where every decision branches into the decisions that hang off it. It works the tree in **rounds** over the **frontier**, every decision whose prerequisites are already settled. Each round resolves automatic decisions, gets the second opinion on them, recomputes the frontier, and continues through newly unblocked automatic decisions, then asks the whole remaining frontier at once, giving a recommended answer to each question, and waits for the user's answers. A question whose answer depends on another question still open in the round waits for a later round.

- The round loop names the second opinion as one of its steps.
  - _Why:_ the rule to check consequential decisions before anything builds on them otherwise sat apart from the loop that builds on them, where an agent continuing through unblocked decisions could pass it by.

- The opening targets the design rather than the user.
  - _Why:_ questioning stays relentless but targets the design rather than the user; the decision rules decide who answers each question. Grilling's "Interview the user" pulls toward asking, against deciding by default.
- Automatic decisions are resolved before the round is asked.
  - _Why:_ automatic decisions unblock others, so a round asks only what is left after deciding everything it can.
- When a round has no questions, keep resolving in the same turn through "continue through newly unblocked automatic decisions", stopping only for a genuine question or the final confirmation.
  - _Why:_ under the default, a round often has no questions.
- The first round opens with the goal being designed for, in one sentence, so the user can correct it before decisions build on it.
  - _Why:_ every automatic decision rests on the goal the agent inferred, so stating it once, before decisions build on it, lets the user catch a wrong inference at the cheapest point. Interview-me's confidence number is left out: the stated goal is what the user can correct.
- Each round of user answers and automatic decisions reshapes the tree, pushing the frontier outward. When the user overturns a decision, revisit the decisions that depended on it, keep their labels, and say which changed.
  - _Why:_ automatic decisions settle prerequisites just as answers do, so they also push the frontier outward.
  - _Why:_ revisiting dependants means later decisions never rest on a rejected one.
- A revisited decision that waits on a question still open shows as on hold until that question is answered.
  - _Why:_ in a trial, after the user overturned an answer, two of three runs showed a reopened storage decision as a settled 🤖 decision while it still depended on an open question about syncing, and one run's brief to the second opinion even called it open. Showing it as a question instead would break the rule that a question depending on another open question waits for a later round; "on hold" under its old number keeps both rules.

## Deciding and asking

The skill decides on the user's behalf by default, "accepting your recommended answer even for consequential decisions with legitimate alternatives", and adds "When in doubt, decide and say so." It asks only when a decision depends on the user's goals, values, or constraints that it cannot reasonably infer, and a wrong guess would be costly or hard to reverse. Guide mode starts when the user, or a skill that loads this one, asks to be guided; it asks instead whenever missing information about the user's goals or priorities could materially change a consequential decision, "even where the rest of this skill would have you decide". The user can switch between guide mode and the default carry mode at any point, from the next round. A decision is consequential when choosing poorly would cause substantial harm, waste significant effort, or meaningfully constrain future options. Ordinary decisions get one short line each, routine details that share a reason are grouped, and consequential choices, meaningful tradeoffs and uncertainty are explained. Grilling's "The _decisions_ are the user's: put each to them and wait." is left out.

- _Why:_ deciding by default is inherent to the workflow, so it needs no sign of indifference or delegation phrase from the user; asking is reserved for consequential decisions that depend on goals the user has not shared.
- _Why:_ the default leans toward deciding, so the user answers only where a wrong guess is costly. Guide mode lowers that bar for a user who wants a say at every consequential fork, asking whenever missing goals could change one.
- _Why:_ guide mode changes only when the agent asks. Everything else, including the second opinion on the consequential decisions it still makes itself, the markers and the final list, is shared, so the mode's text sits in one place in the skill.
- _Why:_ "even where the rest of this skill would have you decide" lets guide mode override "accepting your recommended answer" and "When in doubt, decide", which would otherwise pull it toward deciding at the borderline forks guide mode exists to ask about. It also overrides the second opinion's "Keep the consequential decisions where it picks your answer", which comes later in the skill: in a trial, two of six guide-mode runs kept a goal-dependent target, what "instant" search means, as a 🤖 decision because the second opinion agreed with it or marked it consequential, where the earlier "sentences above" did not reach.
- _Why:_ a skill that loads this one and names no mode gets the default, which every caller wanted before the modes merged. Naming it carry mode gives the user a term for switching back, and naming loading skills as a source of guide mode lets `carry-with-docs` pass it on.
- _Why:_ switching takes effect from the next round, so the user can ask to be guided through one part of a design and carried through the rest without restarting, and no round mixes the two thresholds.
- _Why:_ judging the cost of a poor choice keeps the blind second opinion's pick mandatory for consequential decisions while leaving routine preferences to the lead agent; the second opinion checks an ordinary decision only for whether it is consequential.
- _Why:_ a short line keeps each ordinary decision visible for correction while reserving the user's attention for tradeoffs and uncertainty.
- _Why:_ grilling's sentence putting every decision to the user contradicts deciding by default.

## Facts

Finding facts is the agent's job, never the user's: it never asks the user for anything it could look up. A lookup a quick read settles is done directly. A round's lookups that need more, such as an open-ended search or reading across several files, go together to one read-only sub-agent with a fresh context window, so what it reads stays out of the interview. While it runs, the agent asks the rest of the frontier: a running exploration is an unsettled prerequisite, so only the questions downstream of it wait for its report.

- _Why:_ a sub-agent keeps the files and search output of a bigger lookup out of an interview that runs for many rounds, where settled decisions have to last until the final list.
- _Why:_ a quick read costs less done directly than briefing a sub-agent and waiting for it, and adds little to the thread. Each lookup is classed on its own, so several quick reads stay inline rather than being batched.
- _Why:_ sending a round's bigger lookups together to one sub-agent avoids starting several at once.
- _Why:_ "read-only" keeps a sub-agent that shares the checkout, such as a T3 Code delegate, from editing files while it explores.
- _Why:_ questions that don't depend on a running lookup can be answered while it runs, so the user isn't kept waiting. Grilling removed its equivalent sentence in 72188b2 ("stop asking questions while sub-agents explore"); the "every fact looked up" completion criterion, which grilling added in 1fffdf0, still keeps the interview from ending before every lookup has reported.
- _Why:_ "While it runs, ask the rest of the frontier" states the behavior wanted, where the earlier "Don't block on it" named the behavior to avoid.

## Second opinion

A blind **second opinion** comes before building on or presenting the automatic decisions just made or revisited. They go unlabeled, in one batch, to a read-only sub-agent with a fresh context window, with the options weighed, the user's known goals and the settled decisions they build on, but not the lead agent's choices; it may propose a better option. The lead agent says which it judges consequential; the sub-agent marks each decision with one word, consequential or ordinary, and picks an answer for every decision either of them marks consequential, and the lead agent treats those decisions as consequential. A factual claim from the second opinion that changes a decision is verified before relying on it. Consequential decisions where it picks the same answer stay decisions; the rest become questions that show both answers and recommend the stronger one.

- _Why:_ it restores some of the review the stronger default removes without asking the user about every consequential decision.
- _Why:_ ordinary decisions go to the second opinion too, because the lead agent can confidently misjudge a consequential decision as ordinary, and nothing else checks that judgment before the user reads the round. In a trial of a guide-mode round, 2 of 8 runs settled a consequential choice as an ordinary line, such as defining the user's "instant" search target as "under 100 ms", and made no second-opinion call because the round had no other automatic decisions. Adding ordinary decisions only to calls already made, or telling the agent to treat a decision it is unsure about as consequential, would have caught neither: those rounds made no call, and the agents were not unsure.
- _Why:_ revisited decisions go too, even one re-decided with the same answer, because a changed prerequisite can undo the reasoning behind an unchanged answer. In a trial, two of three runs left a reopened consequential decision out of the brief, treating it as not one they "just made"; "revisited" is the word the label tag already uses, so it names the items the agent has marked.
- _Why:_ in carry mode nearly every round already makes the call, so including ordinary decisions costs a few lines in it. Guide mode, which asks more and so decides fewer consequential decisions itself, pays a call in rounds that have only ordinary decisions; the user, who mostly uses carry mode, accepted that cost.
- _Why:_ ordinary decisions go blind with their options, like consequential ones, so a decision the sub-agent flags already has an independent pick from the same call, and a 🤖 decision's "the second opinion also chose" stays true.
- _Why:_ the sub-agent marks each decision with one word because, in a trial of this rule, a reviewer that graded a new command "mildly consequential" left the lead agent room to keep it as an ordinary line. Asking for the mark states the binary choice without naming the hedge.
- _Why:_ one rule covers both judgments: a decision either agent marks consequential is treated as consequential, so the lead agent cannot keep the reviewer's mark apart from its own.
- _Why:_ "Treat those decisions as consequential" brings every consequential rule with it: guide mode asks about it when missing goals could change it, and otherwise it stays a 🤖 decision when the picks match or becomes a question when they differ.
- _Why:_ it applies in guide mode too, to the consequential decisions guide mode still makes itself, and a disputed one becomes a question, as guide mode would want.
- _Why:_ it is blind so the sub-agent's answer is not anchored on the lead agent's.
- _Why:_ because it runs before anything builds on a decision, nothing rests on a disputed one, and a disputed decision appears only as a numbered question, never with a D label.
- _Why:_ sharing the options keeps it to one cheap sub-agent call per batch rather than a second exploration. The lead agent's framing may still steer the sub-agent; the invitation to propose another option catches some missed alternatives.
- _Why:_ a second opinion can change the design on a mistaken premise. The lead agent checks the new claim that changes its choice, so the reviewer needn't repeat the original investigation.
- _Why:_ "read-only" keeps a sub-agent that shares the checkout, such as a T3 Code delegate, from editing files while it reviews.
- _Why:_ "unlabeled" because labels are assigned only once the second opinion has settled which items are decisions and which are questions; until then, each item is referred to by its title.

The second opinion comes from a different model family when one is available, "such as GPT for a Claude agent", using the account, model and effort the user's instructions name, or else the most capable model available from that family at high reasoning effort. The agent falls back to its own sub-agent tool when none is available, or when that sub-agent fails or ends without an answer. Each round names the model that gave its second opinion and, when it is from the agent's own family, why it fell back, quoting the exact error message, if there was one, without its stack trace.

- _Why:_ a model from another family shares fewer of the lead agent's blind spots than a copy of itself, so its agreement means more. The idea follows the [council](https://github.com/t3dotgg/tstack/blob/main/skills/council/SKILL.md) skill in tstack, which gets reviews from several providers.
- _Why:_ "model family" rather than "provider", because T3 Code lists each account as its own provider, and another account with the same models adds no independence.
- _Why:_ one other model family, not one per available family, keeps the one-call budget.
- _Why:_ the most capable model makes the review strong, and high effort suits reviewing consequential decisions. A provider's default model was not enough: a host may list several models without marking a default, and a default may be a small, fast model.
- _Why:_ "most capable" rather than council's "flagship", because the newest or headline model is a weak proxy for review quality, and an agent may not know which models are newest; comparing the tiers a host lists is a judgment it can make.
- _Why:_ "from that family" spans every account of the family, so an account offering only a small model does not limit the pick when another offers a stronger one.
- _Why:_ it names no specific models, which would age and rank models on the host's behalf; "such as GPT for a Claude agent" already shows what a different family means.
- _Why:_ naming the account lets user rules about which accounts to use pick among several eligible instances, so the skill needs no preference order.
- _Why:_ unlike [Council](council.md), which reports a missing family and leaves its seat empty, Carry Me falls back to its own sub-agent so the interview keeps moving.
- _Why:_ it names no host tools: a host that runs other model families, such as T3 Code with `orchestrator_capabilities` and `delegate_task`, already says how, so naming them here would cache the host's instructions.
- _Why:_ "ends without an answer" rather than "times out", because T3 Code's `delegate_task` stops waiting after 45 seconds while a sub-agent at high effort keeps running; only a sub-agent that finishes or fails without an answer triggers the fallback.
- _Why:_ naming the model every round makes a skipped cross-family review visible, whether none was available, the agent never looked, or the call failed; silence would look the same as success. One phrase per round is the cost.
- _Why:_ a summary such as "unavailable" hides whether the cause was a disabled provider instance, a broken local config, an exhausted quota or an unknown model id; the exact message gives the user somewhere to start fixing it.
- _Why:_ "without its stack trace" keeps the round readable: the message names the cause, and a trace would bury the decisions around it.
- _Why:_ it adds no rule to redact secrets: these are host and provider capability errors, which rarely carry one, and agents already avoid leaking secrets, so the words would cost every reading to guard against a rare case.

## Labels

Automatic decisions are labelled **D1**, **D2**, … and questions **Q3**, **Q4**, … from one sequence, so each number names one item. A round's items are numbered only as it is written, after the second opinion has settled which are decisions and which are questions: new decisions first, then new questions, in the order presented, so a round's new labels run without gaps. The sequence continues across rounds, each label is retained throughout the thread, and an unclear label is read by its number. A re-asked question or a revisited decision keeps its old number, goes before the round's new items, and is marked "(re-asked)" or "(revisited)". Each round after the first opens by naming the highest label so far, such as "Continuing after Q22".

- _Why:_ naming the highest label keeps the counter in view, so the sequence continues correctly even after older rounds have been summarized out of a long thread. "Highest" rather than "last", because a round that only re-asks or revisits items ends on an old label, and continuing after it would reuse a number.
- _Why:_ the D prefix tells objections to decisions apart from answers to questions at a glance, and questions keep grilling's **Q** format; only their numbers come from the shared sequence.
- _Why:_ numbered labels survive voice dictation, which garbles single letters: B, D, E, G, P, T and V sound alike, and a lone "T" comes out as "tea" or "the".
- _Why:_ one sequence means each number names one item, so a misheard prefix, such as "T3" or "the 3" for D3, still identifies it, and "read an unclear label by its number" makes that explicit. Separate D and Q sequences would make a bare number ambiguous; numbers without prefixes would lose the at-a-glance difference.
- _Why:_ the reading rule covers only unclear labels and gives no transcription examples, so an ordinary number in a reply is not taken as a reference.
- _Why:_ the cost is that a round's questions rarely start at Q1; the example starts its questions at Q3 so this does not read as missing questions.
- _Why:_ numbering a round only as it is written, after the second opinion has turned some automatic decisions into questions, means no item is labelled before its kind is settled, so nothing is renumbered and retaining labels cannot leave a question with a stray earlier number among the round's decisions.
- _Why:_ new decisions first, then new questions, in the order shown, gives each its own unbroken run, such as D12-D16 then Q17-Q22, so a gap in a round's new labels always means a missing item.
- _Why:_ "new" means not yet shown to the user. A re-asked or revisited item keeps its old number, so references to it from earlier rounds still hold; listing it before the new run keeps that run unbroken, and the "(re-asked)" or "(revisited)" tag explains why its number is out of sequence. The tag stays when the emoji marker changes, such as to 🔁.
- _Why:_ "number" rather than "label", because a revisited decision may come back as a question: its prefix then follows its new kind, such as D7 becoming Q7, so a question never carries a D label, and the shared sequence keeps the number free of clashes.

## Round format

The example round is introduced with "A round can look like this; give each decision, question, and recommendation an emoji marker, but markers, annotations, and grouping may vary as needed, as long as each round's new items stay in label order:". It shows automatic decisions as bullets, each with its marker inside the bullet, then a separator, then grilling's question format with a separator between questions:

```
- 🤖 **D1** - **<consequential decision title>.** <summary of the automatic decision the second opinion also chose, its reasons and any meaningful tradeoffs>.
- 🟢 **D2** - <ordinary decision in one short line>.

---

❓ **Q3** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>

---

❓ **Q4** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>
```

`Word each question so "yes" accepts your recommended answer.` follows the example. The emoji are named only in the example.

- _Why:_ rounds keep the example's general shape of new decisions before new questions, after any re-asked or revisited items, but may annotate, group, or order items within each run where that conveys a quicker understanding.
- _Why:_ the label-order condition stops that freedom from scattering a round's labels on screen, which an unconditional "ordering may vary" allowed.
- _Why:_ "can look like" stays, and only the marker clause is firm, so the example reads as a shape to adapt rather than a template to copy; a stricter opener such as "Format every round like this" would make the shape rigid too.
- _Why:_ a model read "can look like" and "may vary" as making the emoji optional and omitted them from the first round, so every item must carry a marker. Which marker may vary, so a revised decision can show 🔁 alone rather than beside 🟢.
- _Why:_ the skill decides on the user's behalf, including consequential decisions the user did not make, so 🤖 lets the user spot those weighty choices. The placeholder names the second opinion so 🤖 reads as checked, not merely automatic.
- _Why:_ the green 🟢 marks a settled ordinary decision apart from the red ❓ of an open question at a glance, and reads as "going ahead" rather than as approval the user has not yet given.
- _Why:_ listing a 🤖 bullet first shows the consequential decisions before the ordinary ones.
- _Why:_ the placeholders carry the meaning, so no rule outside the example is needed.
- _Why:_ inside a bullet, long decisions wrap aligned with their text rather than under the marker.
- Under the permission to vary markers, change a marker only to add meaning, such as a revised decision, and keep consequential automatic decisions marked apart from ordinary ones.
  - _Why:_ swapping 🤖 for 🟢 would hide the weighty choices 🤖 exists to surface.

## Completion

The session is done when the frontier is empty: every branch of the design tree visited, every fact looked up, nothing left silently assumed. Before asking for confirmation, the agent lists the label and outcome of every decision still in effect, leading with decisions that are hard to reverse or made with low confidence. It may group related items and omit emoji, repeats reasoning only where a decision changed or deserves particular attention, and ends with what is out of scope. It does not act until the user confirms a shared understanding.

- _Why:_ with fewer questions, the final summary is the user's main checkpoint. Automatic decisions do not replace that final confirmation or authorize implementation.
- _Why:_ the user can check every outcome by label without rereading the entire interview, and the record survives long threads.
- _Why:_ naming what is out of scope surfaces exclusions the agent assumed silently, which no decision label shows; interview-me finds that silent disagreement about non-goals causes much of the misalignment.
- _Why:_ the recap comes right before a confirmation question, so a model may format it as one more round; markers on every item would overwhelm it, and grouping related items, such as a decision with the question it answered, can read more clearly.
- _Why:_ the recap is not a round, so the rounds' label order does not bind it: it leads with the decisions that are hard to reverse or made with low confidence.

The recap sits under a line reading **Decisions still in effect**. In T3 Code, once the user confirms and before acting, the agent runs `scripts/labels.mts`, which reads the thread through the T3 CLI and prints every label the rounds showed, with its latest kind and title and whether the recap mentions it, plus numbers never shown, labels repeated without a revisit mark, and wrong "Continuing after" openers. It takes the recap from the agent's last reply before the confirmation, whichever of that reply's messages holds the line, and reports `incomplete` when none does. The agent checks the recap against it, and for a decision left out or a label that now names something else, shows the corrected recap lines and asks the user to confirm again. A replaced decision or a reworded title needs nothing. An `incomplete` result or a failed run is reported as a check that could not complete; outside T3 Code the script reports `skipped`.

- _Why:_ a December 2026 scan of 30 past interviews that used numbered labels found two recaps that dropped a decision still in effect, and two rounds that skipped a number. None followed a context summary: the agent had the decisions in context and overlooked them, so a state file would not have helped, while a mechanical list points its attention at each label.
- _Why:_ the fixed line lets the script tell the recap from round items, since both use bold labels, including recaps given before an earlier, unconfirmed ending. Only the reply the user confirmed counts: an earlier recap would hide every round after it. T3 Code stores one reply as a message per text segment between tool calls, so the recap need not be the last of them.
- _Why:_ the main agent judges the list because it knows which decisions were replaced on purpose. A fresh sub-agent would have to reconstruct that to separate deliberate replacements from omissions, and the list costs about 2,000 tokens once per interview.
- _Why:_ the T3 CLI is a public command, while T3's database schema is internal and has changed before; the read takes a few seconds once per interview. A read that fails or may be cut short is reported as incomplete rather than clean, so a check that did not run never passes for one that found nothing.
- _Why:_ asking again after a discrepancy keeps the user's confirmation meaning what it says; fixing the recap silently would act on a design the user never saw.
- _Why:_ only T3 Code exposes the thread and its id to a script. Elsewhere the step is skipped, and the recap rules above still apply.

## Influences

- [grilling](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/productivity/grilling/SKILL.md): the design tree worked in rounds over its frontier, the question format with a recommended answer worded so "yes" accepts it, looking facts up rather than asking, the empty-frontier completion criterion and the confirmation gate, and much of the wording for each. Carry Me adapted it as its upstream until deciding by default, guide mode, labels, the second opinion and the recap outgrew its structure.
- [council](https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/council/SKILL.md): a second opinion from a different model family.
- [interview-me](https://github.com/addyosmani/agent-skills/blob/702dac3bb2282d8c88c003acb15070e21331cd08/skills/interview-me/SKILL.md): stating the goal being designed for before asking anything, and naming what is out of scope in the final restate.
