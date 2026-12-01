# Golden Rules

Enforceable constraints. Use `pragmatism.md` for risk-tier scoping and conflict resolution.

## 1. Reuse Existing Shared Logic

Before adding new utilities or boundary logic, search the codebase for an existing shared implementation. Reuse it when it already fits; extend it only when the extension is still inside the user's requested scope.

This rule governs new code. While fixing existing code, duplication noticed in passing is not an automatic refactor trigger. If extracting or extending shared code would exceed scope, keep the change local and defer cleanup.

Search depth should scale with change size. A one-line fix does not warrant a repo-wide audit; reach for shared logic that the task already touches, and stop there.

Why: Duplicated logic across files and modules drifts out of sync and creates subtle bugs.

**Violation signal**: Nontrivial logic (beyond the few repeated lines Rule 3 tolerates) is duplicated across files where the copies are likely to drift, and there is no clear scope reason to keep it local.

## 2. Validate Untrusted Data At Boundaries

Validate untrusted data where it enters the system: user input, external APIs, file content, and other boundary surfaces. Prefer typed SDKs over raw HTTP clients, and use schema validation where practical. Fail fast on unexpected shapes.

Do not add redundant validation deep inside trusted internal flows unless there is a real correctness or security reason.

Why: Boundary failures are a common source of runtime surprises and security issues. Repeating validation everywhere adds noise without improving safety.

**Violation signal**: Raw `fetch`/`curl` or unchecked input reaches business logic without validation at the boundary.

## 3. Only Do What's Asked

Implement the smallest complete change that satisfies the request. Skip surrounding cleanup, speculative abstractions, and configurability the user did not ask for. A few repeated lines are better than a premature helper.

Why: Overengineering creates review burden, extra side effects, and unnecessary churn.

**Litmus test**: Every changed line should trace directly to the request, to an unavoidable correctness or security need, or to a testing obligation `testing.md` imposes at the current risk tier.

**Cleanup rule**: Remove imports, variables, and functions made unused by your own changes. Do not delete unrelated pre-existing dead code unless asked.

**Self-check trigger**: When the diff passes ~100 lines, or you reach for a design pattern (Strategy, Factory, abstract base class) for a single use site, pause and ask yourself: "Which behavior or contract requires this code?" Cut anything without an answer before continuing.

Why: Overengineering produces no error message, so `workflow.md`'s Two-Strike Rule never fires — the only stop signal is your own self-check.

## 4. Explain Why In Instructions

When writing prompts, instructions, or rules, explain *why*, not just *what*. Reserve absolute words (`must`, `always`, `never`, `only`) for true invariants; for judgment calls, prefer decision rules (`when X, do Y; otherwise Z`) over absolute commands.

Why: Rules without rationale get pattern-matched and misapplied; absolutes on judgment calls either freeze context-sensitive behavior or train the model to discount the absolutes that truly matter.

**Prune stale instructions**: A rule added for an older model or a single past failure can outlive its reason and fire where it now does harm. When you touch a rule whose stated *why* no longer holds, or that visibly over-applies, narrow or remove it instead of layering a counter-rule on top — a rule you can no longer justify is one you can retire.

## 5. Add Dependencies and Break Contracts Deliberately

Prefer the standard library, native platform capabilities (browser-native inputs, CSS over JS, DB constraints over app-layer code), existing dependencies, and established project patterns before adding a new package. Before changing a public CLI surface, API, schema, or persisted artifact, name the compatibility impact instead of burying it in the diff.

Why: Each new dependency adds supply-chain and maintenance surface; silent contract changes break downstream consumers in ways tests rarely catch.

**Violation signal**: A new package provides functionality an existing dependency already covers, or a public contract changes without the impact being named.
