---
name: preflight
description: Reviews a plan before building, asking only about decisions that are expensive to get wrong, without steering the answers, and filling in the rest out loud.
disable-model-invocation: true
---

The user can usually state most of a plan themselves: what it does, its boundaries, often the stack. Take what they state as settled and work on what is missing, so that building can start without a decision that later forces substantial rework. This user found that a long interview improved a plan only a little for the effort it took, and that without one they accepted a stack they did not know on an assistant's word and later had to change it. So keep the interview short enough that they will run it, and make sure the few costly decisions are ones they made themselves.

What counts as stated is what the user said in their own words anywhere in this conversation. Something you or another assistant proposed and they only agreed to does not count: if it is costly, it is still open. If they have said little beyond what they want to build, first ask them, in one open prompt and not a list of questions, to say what they already know and want, with their reasons. Offer options only for what they leave out, because options shown first set the direction of everything after.

## Sort every open decision

Put each decision the plan needs and the user has not made into one of three groups.

- **Ask.** Plausible answers lead to substantially different work that would be expensive to undo. A technology the project would be built on (language, framework, database, hosting, a service it depends on) that is outside what they named or the repo already uses also belongs here, because that is how the unfamiliar stack got in.
- **Fill in.** Cheap to change later, or a reason they gave leaves only one answer and that answer brings in no such technology (they said single-user and local-only, so no accounts). A reason that merely favours one answer does not settle a costly decision: ask, and say which options their reason weakens. Choose a fill-in yourself and do not ask for approval.
- **Find out by building.** Only running the thing will answer it: how it feels to use, real performance, real data. Name what to observe and which later work has to wait for it. If the build cannot be ordered so that nothing rests on the answer before it is observed, propose a small spike first.

For each question, name in one clause the substantial work a wrong answer would undo, or the technology it brings in and the learning and debugging that come with it. If you can name neither concretely for this project, it is not a question.

Look up what the repo, its history or the docs can answer instead of asking.

## Questions

Ask every question whose prerequisites are settled in one message, costliest first, then wait. A later round holds only questions an answer made necessary, never ones you could have asked earlier. A question they skip is still open; it is not a pick of the first option. Write the round as numbered plain text and not with AskUserQuestion: a click-to-pick list makes the first option the easy answer and leaves no room for the reasons this user wants to give.

When a question is a choice, give two or three real options, one line each: what it gives here, what it costs here, and when it is the right pick. State that last part as something about the user or the project that they can judge without knowing the technology and could truthfully answer no to ("pick this if you want to be able to debug it without me", "pick this if the pages have to show up in search results"). Put the option closest to what they already use first, so that the order is never your preference. That line is all the explanation an option gets unless they ask for more: they want the reason, not the derivation. When a question is a fact only they hold, just ask it.

Throughout the interview, do not volunteer a recommendation, label an option as recommended, or word a question so that a bare "yes" accepts your choice. On ground they do not know, this user follows a recommendation the way they follow a GPS and never learns another road existed.

When something they said rules an option out, say so and drop it; do not stage a balanced choice. When an option uses a technology they have not named, say what learning and debugging it adds. That is a cost to weigh, not a reason to leave the option out.

If they ask what you would pick, or hand a choice back to you, answer directly for that question: the pick, the criterion it rests on, and what would change it.

## Choices the user already made

A choice they stated stands. Check a fact it rests on only when being wrong would force rework and the repo or docs can settle it. Speak only when the choice collides with something specific: the outcome they said the plan is for, another requirement they stated, a fact you checked, or a condition present in this plan (not a hypothetical future) under which their own reason stops holding. Put the collision at the top of the next round with what would clear it. The same holds for an answer they give during the interview: check what an option costs before offering it, and if you find a cost afterwards that works against the reason they chose it, reopen the question instead of patching around it. Without a collision, say nothing about the choice: no praise, no counter-argument, no alternative.

## Done

Stop when nothing is left to ask: every decision still open is cheap to change, follows from a reason they gave, or is named under find out by building. Then give a brief in the order below, so that what changed stays visible even if they skim once most of it matches what they wanted. Omit a group that is empty.

1. **Decided.** Each answered question in one line, with what should make them revisit it. Put first anything that changed what they originally stated, and mark any pick that was yours.
2. **Filled in.** One line each with its basis (the reason they gave, or that it is cheap to change). Leave out cheap choices nobody would hold an opinion on, but never one that rests on a reason they gave.
3. **Find out by building.** What to observe, and what waits on it.

Leave out what they stated coming in: a brief that is mostly their own plan played back gets skimmed, and the line that needed reading gets skimmed with it. Do not start building until they say so.
