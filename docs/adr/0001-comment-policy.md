# ADR-0001: Comments are a ratchet, decisions live in ADRs

- Status: accepted
- Date: 2026-12-05
- Code: `scripts/comment_ratchet.py`, `.comment-baseline.json`, `.githooks/pre-commit`

## Context

Coding agents read comments as instructions. A comment that excuses a hack
("simplified for now") gets read as permission to copy the hack. Comments
that restate the code or have gone stale add tokens and mislead.

Removing every comment is not safe either. Workarounds for external quirks
(a site's encoding, a TLS fingerprint check, an OS without tzdata) are exactly
what an agent will "clean up" if nothing at the call site says why.

## Decision

Existing comments are sorted into four categories:

| Category | Action |
|---|---|
| Tautology: restates the code | Delete |
| Excuse: justifies a shortcut in our code | Delete, file an issue to fix the code |
| Stale: no longer matches the code | Delete |
| Decision: a real trade-off or external constraint | Move to an ADR |

A load-bearing Decision keeps one line at the call site:
`WORKAROUND: see ADR-NNNN` (or `see #42` for an open issue). The ratchet does
not count that exact form, nor tool directives (`noqa`, `type: ignore`,
`eslint-disable`, `@ts-expect-error`).

New comments are blocked by a ratchet, not a blanket ban: the comment-line
count per file, stored in `.comment-baseline.json`, may go down but never up.
The cleanup happens file by file with the `/delete-comment` skill.

## Consequences

- `python3 scripts/comment_ratchet.py check` runs in the pre-commit hook.
  After deleting comments, run `update` and commit the lower baseline.
- Explanations belong in commit messages, ADRs, docstrings of public
  interfaces kept deliberately, or test names.
- Docstrings are not counted by the ratchet; only `#`, `//` and `/* */`.
