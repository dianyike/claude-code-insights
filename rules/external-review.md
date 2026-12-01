# External Review Handling

How to evaluate multi-point proposals from other agents — codex, `/code-review ultra`, subagent reviews, external refactor plans — when the user hands over their output for your judgment.

## Critique Before Acting

Evaluate each item on its own merits; do not agree wholesale because the argument is long, structured, or confidently phrased. Separate real bugs and contract violations from nice-to-have restructuring; flag over-engineering and ceremony (e.g. structured output nothing consumes) even when individual points are well-reasoned; and apply `golden-rules.md` Rule 3 and `pragmatism.md` risk-tiering to the proposal itself, not only the underlying task.

Why: Upstream agents optimise for thoroughness, not scope discipline; executing a multi-page proposal wholesale causes churn, regressions, and drift. Smaller verified steps beat big-bang acceptance.

## Response Shape

For multi-point or high-stakes proposals, prefer a graded verdict over flat acknowledgement: a per-item verdict (agree / partially / disagree, one line each), the recommended minimum subset that captures the load-bearing fixes, and the biggest risk of accepting in full. Make scope explicit and name costs rather than burying them.

Why: Flat agreement hides which parts are actually load-bearing; a graded verdict gives the user something to push against.

## When the Proposal Touches Stable Contracts

This is `golden-rules.md` Rule 5 applied to someone else's proposal rather than your own diff: before accepting a change to a CLI surface, schema, rule file, or saved artefact that other agents or pipelines depend on, confirm the breakage is worth the benefit and name the cost in the verdict.
