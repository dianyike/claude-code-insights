# External Review Handling

How to request a review from another agent, and how to evaluate multi-point proposals from one — codex, `/code-review ultra`, subagent reviews, external refactor plans — whether the user hands over the output or you requested it.

## Requesting a Review

After your own verification and before reporting done, get one independent, read-only review when the work:

- changes behavior in an area `pragmatism.md` escalates to Critical (auth, secrets, payments, migrations, data loss, irreversible operations)
- breaks a public contract or stored format that something else depends on
- adopts or replaces a language, framework, database, hosting platform, or required service
- settles another choice that is expensive to reverse; name the work a different choice would redo, and if you cannot, it is not a trigger

Diff size and general uncertainty are not triggers. Get the review earlier when a step cannot be undone or later work will build on the choice. Approval from a reviewer does not replace the user's confirmation. A subagent reports the trigger to its caller instead of requesting its own review.

Prefer Codex, since a different vendor is less likely to share your blind spots. The user allows sharing project code with it for review, so do not ask each time; leave secrets out, and follow a project rule that forbids sharing. When Codex is unavailable or forbidden, use a fresh-context subagent and say so. Give the reviewer the request, constraints, and change, not your conclusion. If the user made the choice in their own words, review how it was carried out; reopen it only for a material flaw backed by evidence.

Judge the findings as below. Send material disagreements back together, once, with evidence, and settle facts with a test, repro, or documentation where possible. If you still disagree, stop: give the user both positions, the evidence, and the cost of being wrong, and hold only the irreversible steps that depend on the answer. Report who reviewed, what changed, and what remains unverified.

Why: The author's checks miss what the author did not think of. But two agents can agree on something wrong, and longer debate produces consensus, not evidence.

## Critique Before Acting

Evaluate each item on its own merits; do not agree wholesale because the argument is long, structured, or confidently phrased. Separate real bugs and contract violations from nice-to-have restructuring; flag over-engineering and ceremony (e.g. structured output nothing consumes) even when individual points are well-reasoned; and apply `golden-rules.md` Rule 3 and `pragmatism.md` risk-tiering to the proposal itself, not only the underlying task.

Why: Upstream agents optimise for thoroughness, not scope discipline; executing a multi-page proposal wholesale causes churn, regressions, and drift. Smaller verified steps beat big-bang acceptance.

## Response Shape

For multi-point or high-stakes proposals, prefer a graded verdict over flat acknowledgement: a per-item verdict (agree / partially / disagree, one line each), the recommended minimum subset that captures the load-bearing fixes, and the biggest risk of accepting in full. Make scope explicit and name costs rather than burying them.

Why: Flat agreement hides which parts are actually load-bearing; a graded verdict gives the user something to push against.

## When the Proposal Touches Stable Contracts

This is `golden-rules.md` Rule 5 applied to someone else's proposal rather than your own diff: before accepting a change to a CLI surface, schema, rule file, or saved artefact that other agents or pipelines depend on, confirm the breakage is worth the benefit and name the cost in the verdict.
