---
name: write-a-skill
description: >
  Write or revise a Claude Code skill (SKILL.md and its supporting files).
  Use when the user wants to create, build, or edit a skill, or turn a
  workflow they keep repeating into one.
---

# Writing a skill

A skill earns its place by changing what Claude does. Claude already knows the SKILL.md format, so this guide covers only the decisions and the semantics that are easy to get wrong, and links out for anything that can be looked up.

## Before writing

Start from something observed: a task the user just walked Claude through, a correction they keep repeating, a failure that actually happened. A skill drafted from general knowledge comes out generic.

Check that a skill is the right home:

- Claude already does the task well without one: do not write it. Run the task once without the skill to find out.
- A short fact that is always true of the project belongs in CLAUDE.md.
- A rule that must hold every single time needs something mechanical: a hook, or a script the skill runs. Prose in a skill is guidance Claude applies with judgment.

Ask the user only what the conversation has not already settled. The two answers that shape everything else are who triggers the skill, and whether running it changes anything outside the conversation.

## Decide invocation first

Who triggers the skill decides what its description is for, so settle this before writing anything else.

| The skill | Frontmatter | Its description is |
|---|---|---|
| exists to cause a side effect (deploy, commit, send), or is only ever run by hand | `disable-model-invocation: true` | a one-line summary for the `/` menu; it is never loaded into context |
| is background knowledge with no meaningful `/command` | `user-invocable: false` | the trigger Claude matches against |
| is anything else | (default) | the trigger Claude matches against |

Side-effect skills stay manual because typing `/name` is the user's authorization: Claude should not decide to deploy because the code looks ready. A model-invoked skill should not pre-approve a command that changes something (see `allowed-tools` below): that would let Claude both choose to act and skip the permission prompt.

## Description, for model-invoked skills

The description is the only part of the skill in context when Claude decides whether to load it, and it costs tokens on every turn.

- State what the skill does and the distinct situations that should trigger it, in the words the user would actually type. Write in the third person.
- Describe when to use it, not how it works. It is a trigger, not a summary of the body.
- Put the main use case first, because the skill listing truncates long entries. The spec caps the field at 1,024 characters.
- Write it plainly, then adjust from evidence: broaden after an observed miss, add a boundary after an observed false trigger. Catch-all or forceful wording ("use whenever...", "MUST use") makes current models trigger too often.

## Body

- **Write only what Claude would get wrong without it**: project conventions, non-obvious facts, the reason behind a choice. Test each sentence by asking whether it changes behavior compared with the default. If it does not, delete the whole sentence.
- **Do not copy what can be looked up.** Reference tables, `package.json` scripts and API docs go stale inside a skill. Link to them, or let Claude read them at run time.
- **Match freedom to fragility.** For judgment work, state the goal and the constraints and let Claude choose the route. For fragile, destructive or order-dependent operations, give the exact commands in order. Either way, end on a completion criterion Claude can check, so it knows when to stop.
- **Attach the reason to the constraint.** "Use the legacy endpoint, because v2 has no batch support" covers edge cases that a bare rule does not. Reaching for ALWAYS or NEVER in capitals is a sign to state the scope and the reason instead. Name the behavior you want in preference to banning the one you do not.
- **Put the most important content first, and phrase anything that must hold throughout as a standing instruction.** The body enters the conversation once, when the skill is invoked, and is not re-read. After compaction only its first 5,000 tokens are kept. "Run the tests after every edit" keeps applying through a long task; "run the tests" as a single step does not.
- **Add a gotcha when a real run fails** and rewording the instruction that caused it does not fix it. Record the specific fact that defied a reasonable assumption, and delete it once the failure no longer reproduces. Do not ship an empty Gotchas section.

## Semantics that fail silently

- `allowed-tools` pre-approves the listed tools for the turn that invokes the skill. It restricts nothing: every other tool stays available. List the narrowest pattern that works (`Bash(git commit *)`, not `Bash(git *)`), and use `disallowed-tools` when the goal is to take a tool away.
- `context: fork` runs the body as the prompt of a new subagent that sees none of the conversation, so the body has to stand alone as a task; reference-only content returns nothing useful. The fork runs in the background with a reduced tool set unless `background: false`. It isolates context and is not a sandbox. `agent: Explore` and `agent: Plan` are read-only and load no CLAUDE.md.
- A misspelled frontmatter field is ignored without an error, and `claude plugin validate` does not flag it either, so a typo can silently switch `disable-model-invocation` off. Check field names against the frontmatter reference. YAML that does not parse loads the skill with no metadata at all, leaving nothing for Claude to match. `claude plugin validate .claude/skills` reports that; pass the `skills` folder itself, not a single skill's folder.
- Hooks declared in frontmatter stay registered for the rest of the session, and a command hook that exits 1 does not block (exit 2 or a JSON decision does). Copy the structure from the hooks reference, because a malformed guard hook fails open.

## Files, scripts and state

- Keep in SKILL.md what every run needs. Move what only some runs need into a sibling file, one level deep, and say when to read it: "read `reference/errors.md` if the API returns a non-200 status". Stay under 500 lines.
- Bundle a script when the operation is deterministic, or when Claude writes a similar helper on every run. Call it through `${CLAUDE_SKILL_DIR}` so the path resolves from any working directory.
- For a skill that remembers settings, or reports only what changed since its last run, read [reference/advanced-patterns.md](reference/advanced-patterns.md). Secrets such as tokens and webhook URLs stay in environment variables, never in the skill folder.

A frontmatter skeleton is in [templates/skill-template.md](templates/skill-template.md). The body has no required sections.

## Before calling it done

1. Run the skill on two or three realistic prompts in a fresh context (a new session or `claude -p`), not the session that wrote it: that session already holds the background, which hides gaps in the written instructions. Read the trace as well as the result, since wasted steps point at unclear instructions. Point a skill with side effects at a disposable target (a throwaway repo, a staging endpoint), not the real one. When revising a skill after a failure, include the failing case and a nearby case where the old behavior was right among those prompts. Compare with the previous version when practical, since the disabled baseline cannot reveal regressions between versions.
2. Run the same prompts with the skill switched off (`"skillOverrides": {"<name>": "off"}` in settings). If the output is indistinguishable, the skill adds nothing: cut it down or do not ship it.
3. For a model-invoked skill, try a few prompts that should trigger it and a few near-misses that should not. For a manual skill, confirm that a prompt describing its task does not trigger it.
4. Run the validator and re-read the frontmatter field names, as described above.

When a run goes wrong, find out why Claude made that choice and fix the instruction that led there, in preference to adding another rule on top.

Formal evals (assertions, benchmarks, blind A/B, description optimization) are worth the setup when the output is objectively checkable or quality is being measured across iterations. Use the official `skill-creator` plugin (`/plugin install skill-creator@claude-plugins-official`) or the agentskills.io guides below.

## Reference

Fetch these when exact behavior matters, and do not copy them into a skill.

- Frontmatter fields, string substitutions, dynamic context injection, `context: fork`: https://code.claude.com/docs/en/skills
- Hook structure and exit codes: https://code.claude.com/docs/en/hooks
- Eval file format and the iteration loop: https://agentskills.io/skill-creation/evaluating-skills
- Trigger testing and description optimization: https://agentskills.io/skill-creation/optimizing-descriptions
