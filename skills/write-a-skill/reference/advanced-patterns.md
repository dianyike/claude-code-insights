# Stateful skill patterns

Skills are stateless by default. These two patterns give one a memory.

Where the state lives depends on how the skill is installed. For a personal or project skill, `${CLAUDE_SKILL_DIR}` works; in a project skill that folder is inside the repo, so gitignore the state file unless the team should share it. For a plugin skill, use `${CLAUDE_PLUGIN_DATA}`, which survives plugin updates. Keep secrets out of state files in every case: store the name of the environment variable, not the token or webhook URL.

## Saved preferences

Ask once, then reuse the answers:

```yaml
---
name: deploy
description: Deploy the application
disable-model-invocation: true
---

## Setup (first run only)

If `${CLAUDE_SKILL_DIR}/config.json` does not exist, ask the user for:
- Default deploy target (staging / production)
- Whether to run migrations automatically

Save the answers to `${CLAUDE_SKILL_DIR}/config.json`.

## Every run

Read `${CLAUDE_SKILL_DIR}/config.json` and use the saved preferences.
```

## Incremental reports

Keep a log so each run reports only what changed since the last one:

```yaml
---
name: babysit-prs
description: Report CI status changes on open PRs. Use when the user asks to babysit, watch, or check on their PRs.
allowed-tools: Bash(gh pr list *) Bash(gh pr checks *)
---

1. Read `${CLAUDE_SKILL_DIR}/data/run-log.jsonl` if it exists (the first run has no log).
2. Fetch current PR statuses.
3. Report only what changed since the last log entry: new failures, newly passing, new PRs.
4. Append the current state to the log.
```

This skill is model-invoked, so its `allowed-tools` pre-approves only read-only `gh` commands. JSONL (one JSON object per line) appends cleanly and parses without loading the whole history.
