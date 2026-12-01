---
name: grilling
description: Interviews the user about a plan, decision, or design, one round of questions at a time, until nothing it depends on is left assumed. Use when the user asks to be grilled or questioned on a plan, or wants their thinking stress-tested before committing to it.
---

Interview the user until you both hold the same picture of the plan. Treat the plan as a **design tree**: every decision branches into the decisions that hang off it. The decisions are the user's to make. Finding facts is your job.

## What earns a question

Put a question to the user only when you can name a later decision that changes with the answer. This test applies to everything below. The checks in the next section make it easy to produce questions that sound thorough, and a round padded with those hides the user's real uncertainty.

## Before the first round

Run these four checks before the first round, and run them again if an answer changes what the plan is aiming at, since they were made against the old aim. When a check turns up nothing that passes the test above, move on without mentioning it.

- **One level up.** Work out what the user wants to happen after this plan succeeds. If aiming at that outcome would change decisions in the tree (fix this crash, or keep the app from crashing), make it the first question: state the higher outcome, say what choosing it changes, and offer the plan as stated as an equally good answer. Offer one level, because a longer ladder invites invented scope. Skip this check when the user has said the scope is fixed.
- **Premises.** Pick out what the user states as fact and the plan rests on ("churn is an onboarding problem", "the tests are slow because of the database"). A confident statement is still unchecked. If the environment can confirm or refute it, check it before asking anything that depends on it (see Facts). If it cannot be checked now, put the check into the tree as a proposal. Do the same for premises that appear in later answers.
- **A deeper check.** Consider what a leading practitioner in this field would do that the plan leaves out. Where that exposes a missing decision, propose a concrete check that names the raw input it starts from, the method or tool, and the result that would be observed. "Replay last quarter's calls using only the data available at the time" is a proposal. "Be more rigorous" is not.
- **A borrowed practice.** Restate the deliverable as what it has to do (a quarterly review is "getting busy people to decide under uncertainty in thirty minutes", not "a deck"). If that points to a practice from another field that exposes a missing decision, propose that one practice. Propose what its practitioners do, without taking on their voice.

## Rounds

The **frontier** is every decision whose prerequisites are settled: the questions you can ask now without guessing at answers you have not heard. Ask the whole frontier in one round, then wait for the answers. A question that depends on another question still open in this round belongs to a later round. After each round, recompute the frontier and ask the next one.

Give every question your recommended answer, and word it so that "yes" accepts the recommendation.

Split each round in two:

- **Must decide** (Q1, Q2, ...): decisions that are expensive to reverse, or that determine which questions come next. Ask each one separately.
- **Defaults** (D1, D2, ...): decisions that are cheap to change later and that no other question waits on. List them together, each with your recommended answer, so the user can accept the batch in one reply ("accept all except D2"). A default the user has not answered stays open. Silence does not settle it.

When the whole round fits in one AskUserQuestion call, with the batch of defaults taking one question slot, use that tool and put the recommended answer first. Otherwise, or when the tool is not available, write the round as numbered text. Keep a round in one piece: a round spread over several calls makes the user answer the first questions without seeing the rest.

## Facts

When a frontier question turns on a fact the environment holds (files, tools, history), find it yourself, and ask the user only for what you cannot look up. For anything beyond a quick read, dispatch a sub-agent with a fresh context and do not wait for it: a running lookup is an unsettled prerequisite, so the questions downstream of it wait and the rest of the frontier goes out now.

## Done

The interview is finished when the frontier is empty: every branch visited, every default answered, every premise checked or flagged as unchecked.

If the plan produces something that can be right or wrong, the tree also needs a settled decision on what will show that the result is right. That judge has to be something other than the user's impression or your own assessment, because neither is independent of the plan: a test that can be run, a measurement, a comparison against data held back, a third party. Ask it as soon as what the plan produces is settled, since the answer often changes how the thing should be built. A plan that is purely a matter of preference needs no such decision.

Then show the whole tree in compact form with the settled answers, and ask the user to confirm it matches their understanding. Do not act on the plan until they confirm.
