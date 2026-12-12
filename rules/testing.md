# Testing Requirements

These apply to production code. For documentation, non-production config, and exploratory work, verify only what is relevant.

When the user does not explicitly ask for tests, use the risk tier from `pragmatism.md`:
- **Critical**: add or update tests proactively
- **Standard**: add tests when the gap is clear (the change would break in production and existing tests would not catch it — see "Coverage Is a Diagnostic" below); otherwise mention the gap only when the untested risk is material
- **Exploratory**: lightweight verification is enough unless the change touches a risky path

When you fix a bug you were able to reproduce, keep the reproduction as a regression test at any tier. Skip it only when repeating it is expensive — it needs a real browser, a network, or manual steps — and then say how you reproduced it.

Why: "Is the gap clear?" is answered by the agent most likely to have overlooked the gap. A bug that already happened is a gap nobody has to judge, and its reproduction is a test known to fail on the broken code.

## Coverage Is a Diagnostic, Not a Target

Ask: "If this code breaks in production, would the existing tests catch it?" If no, that is a real gap — whether to add the test now follows the risk tier above. If yes, do not add a test just to move a coverage number.

Why: Coverage percentages can be gamed. Detection of real regressions is the goal.

## Test Real Behavior, Not Mirrored Implementation

Tests should verify externally observable behavior, not hardcoded outputs copied from the implementation. If a no-op implementation still passes, the test is weak.

When a test fails, fix the code rather than the test. Change a test only when it is demonstrably wrong, and say why; do not skip it, weaken assertions, or special-case inputs to get a pass.

Why: A pass obtained by editing the check proves nothing.
