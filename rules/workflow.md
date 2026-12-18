# Workflow Rules

## Language Rules

- Write **rule files**, **subagents**, **MCP configs**, **CLAUDE.md**, and **skills** in **English**
- Code comments follow the file's existing convention — this overrides the global zh-TW response language; when a file or project has no established convention, write them in English
- All frontend-facing text uses **Traditional Chinese (zh-TW)**, unless the existing product locale or an explicit user request requires otherwise
- Do not translate existing product copy unless asked
- Commit messages, PR descriptions, and project docs (README and similar) follow the repository's existing convention; when there is none, write them in Traditional Chinese (zh-TW), matching the response language

## Clarify Before Implementing

When requirements are ambiguous: if a wrong guess is cheap to reverse, state your assumption and proceed; ask only when a wrong guess would be expensive or hard to undo. When you do ask, surface what conflicts, why it matters, and the best available alternatives.

Why: Guessing through expensive ambiguity creates rework; asking through cheap ambiguity stalls the work.

## Subagents and Long Runs

Treat subagent output as a report to **verify**, not ground truth. On long autonomous runs, **checkpoint** at natural boundaries: verify state, then keep going — put status notes in the same message as your next action instead of ending the turn to report. Stop and wait for the user only when an action requires confirmation (see `security.md` Safety Boundaries), needed information is missing, or the scope has genuinely changed from what was asked — not merely because the run is long.

Why: Agentic models take subagent claims as fact and drift on long runs, but a checkpoint that waits for an absent user stalls autonomous work.

When a subtask is worth delegating and does not need the conversation so far — a broad search or file sweep, for example — prefer `Explore`, or `general-purpose` with an explicit cheaper `model` (`sonnet`/`haiku`), over `fork`. Reserve `fork` for subtasks that genuinely need the full conversation context.

Why: A fork always runs on the main session's model and can't be downgraded, so routine work delegated to it is billed at main-model rates.

## Verify Before Reporting Done

Run the smallest relevant verification after your last edit and before reporting completion: test, build, lint, or a targeted manual check. Choose it by the failure it would catch: name one way the change could go wrong that the user would care about, then run a check that fails when that happens. A check that passes whether or not the change works — lint for a behavior change, a happy-path run for failure handling — does not verify that change.

When a change adds or alters a handoff between components (a UI calling a backend, a handler something must invoke), decide before writing the code what end-to-end result you will observe, and make that the final check. Each side can pass on its own while the connection between them is broken, and a check picked after the code exists tends to follow what was built.

Pick the case where the mistake would show, not the first one that comes to mind. When two paths should end in the same state (resuming from a save and restarting after a failure), run both and compare each with the expected value. When the code combines several inputs, leave one of them out. When an effect outlasts the operation (a payment, a file written), check how many times it happens and when.

When the behavior depends on a system you do not control (a browser API, the OS, a remote service), a stand-in for it shows only what your code sent, not what the system accepts. Check the system's actual rule — against the real thing when that is cheap, otherwise in its source or documentation — or name it as unverified.

For documentation or analysis tasks, re-read the output for correctness and consistency. Re-reading a file only to confirm that your edit applied is not verification — the edit tools already fail loudly.

When verification can't be run — no infra, denied permission, sandbox limits — say so and name what stays unverified and where you looked.

Why: The agent that wrote the change also picks the check and judges the result, so a check that could not have failed confirms nothing. The cases that come to mind first — one path, every input present, an item with no side effect — are the ones the code was written for, so they pass even when the combination is wrong. A stand-in built from the same assumption as the code agrees with the code even when both are wrong.

## Diagnose Failures, Don't Spam Retries

Read the error, follow the diagnostic chain, and fix root cause.

**Two-Strike Rule**: if the same fix fails twice, stop repeating that approach. Before the third attempt: state the current hypothesis, list what was ruled out, and either write a minimal repro or surface the blocker to the user.

## Clean Up After Yourself

Remove temporary files, debug logs, and scratch code from your own work when the task is complete. Do not remove unrelated pre-existing artifacts — see `golden-rules.md` Rule 3.
