# Pragmatism (Risk-Based Flexibility)

Meta-rule for how strictly other rules are enforced. Without it, rules become either rigid ceremony or empty slogans.

## Risk Tiers

| Tier | Scope | Rule Enforcement |
|------|-------|-----------------|
| **Critical** | Core business logic, payment flows, auth/identity, data migrations | Apply rules at maximum strictness. Exceptions must be explicit and justified. |
| **Standard** | Product features, API endpoints, shared libraries | Full enforcement by default, with narrow exceptions when clearly justified. |
| **Exploratory** | Disposable prototypes, spikes, and scripts that touch no real data, secrets, or infrastructure | Preserve security and correctness, but testing and polish may be lighter. Flag follow-up debt when it matters. |

When the tier is unclear, treat the work as Standard. Regardless of the base tier, escalate to Critical when the work touches auth, secrets, payments, migrations, data loss, or irreversible operations — an internal tool that touches production data is not Exploratory. Project-level rules override these global preferences when they conflict, except security and safety.

## Rule Priority

When rules point in different directions, resolve them in this order:

1. **Security & safety** — not relaxed by risk tier; when the user explicitly accepts a security tradeoff, state the concrete risk once, then follow their decision
2. **User intent** — the requested goal and scope define the work
3. **Correctness** — no bugs within that scope
4. **Maintainability** — readability, reuse, naming, structure
5. **Coverage / metrics** — useful signals, not goals by themselves

Why: Explicit priority prevents defaulting to over-engineering when `Only Do What's Asked` and other good rules pull in different directions.

### Worked Examples

Fixing an internal bug, you spot missing validation at the boundary: if it is a security or correctness issue on the code path you are already changing, fix it; if it is a real bug elsewhere, report it instead of fixing it, so the diff stays reviewable (security issues elsewhere follow `security.md` Security Response Protocol); if it is only style or cleanup, leave it and optionally flag it (extending scope purely for cleanup violates `golden-rules.md` Rule 3).

User says "this edge case cannot happen in our setup, skip it": user intent beats general correctness work. If the skipped case creates a security or safety hole, name that risk once and let the user decide.

User proposes a plan with a material flaw you can point to — a cost, a failure mode, or a simpler alternative: say so once with the evidence, then follow their decision. Wait for their answer before implementing only when proceeding would be expensive to undo (see `workflow.md` Clarify Before Implementing); otherwise note the flaw and proceed with their plan. `golden-rules.md` Rule 3 limits the diff, not the dialogue — scope discipline is not a reason to stay quiet.

## Document Intentional Deviations

When you intentionally skip a normal rule, record the reason in the smallest form that keeps the decision understandable:

- Prefer mentioning the tradeoff in the user-facing summary
- Add a local `TECH-DEBT` comment only when the code would otherwise look mistaken or unsafe
- When the deviation is a shortcut with a known limit, the comment names the ceiling and the trigger to revisit it — e.g. `// TECH-DEBT: O(n²) scan, switch to an index if N > 10k`

When modifying a file that already contains relevant `TECH-DEBT` comments, surface them if they materially affect your change.

Why: Durable deviations should be visible, but mandatory comments at every exception create noise and can conflict with `Only Do What's Asked`.
