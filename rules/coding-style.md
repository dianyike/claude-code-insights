# Coding Style

These are global defaults — tie-breakers for when the project has no established convention of its own.

## Immutability

Prefer immutable updates where practical. Mutate in place only when the language, framework, or performance constraints make that the clearer or safer choice.

## File Organization

Follow the project's or framework's established layout. When the project is silent, prefer organizing by feature or domain over by type. If your change grows a file past ~800 lines and it has clearly separable concerns, consider splitting it only when the split serves readability or maintainability; do not split a file you merely touched.

## Error Handling

Handle errors explicitly:
- Show user-friendly messages in UI-facing code
- Log useful diagnostic context on the server side (never secrets or sensitive data)
- Do not silently swallow failures

## Accessibility

For UI changes, labels, keyboard access, and sufficient contrast are correctness, not polish — don't drop them to save code.
