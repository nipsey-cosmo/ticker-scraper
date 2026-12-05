---
name: delete-comment
description: Clean up code comments in one file or folder of ticker-scraper by sorting each into Tautology, Excuse, Stale or Decision, then deleting, filing an issue, or moving it to an ADR. Use when the user says /delete-comment, asks to clean up or remove comments, or the comment ratchet fails.
---

# /delete-comment

Policy: `docs/adr/0001-comment-policy.md`. Audit of the first pass: `docs/comment-audit.md`.

Argument: a file or folder path. With no argument, take the file with the most
comment lines from `.comment-baseline.json`.

## Steps

1. List the comment blocks:
   `python3 scripts/comment_ratchet.py blocks | python3 -c "import json,sys; [print(b['file'], b['start'], '\n', b['comment'], '\n') for b in json.load(sys.stdin) if b['file'].startswith(sys.argv[1])]" <path>`
   If `docs/comment-audit.md` already lists the file, start from its verdicts and re-check them against the current code.
2. Read the whole file, then sort each block:

   | Category | Test | Action |
   |---|---|---|
   | Tautology | The code already says it; section banners; signature restated | Delete |
   | Excuse | Justifies a shortcut in *our* code ("for now", "hack", "good enough") | Delete; draft an issue (title + 2 lines) to fix the code |
   | Stale | Contradicts the current code. Check before claiming this | Delete |
   | Decision | A real why: trade-off, external quirk, invariant | Move into an ADR |

3. For each Decision, decide if it is **load-bearing**: would an agent editing
   here without the comment plausibly "simplify" it into a regression? (A
   workaround for a site's quirk, a deliberate odd value, an order that matters.)
   - Load-bearing: replace the comment with exactly `# WORKAROUND: see ADR-NNNN`
     (`// WORKAROUND: see ADR-NNNN` in TS). Nothing else on that line.
   - Not load-bearing: delete it once its content is in the ADR.
4. ADRs: add to an existing ADR in `docs/adr/` when the topic matches; otherwise
   copy `docs/adr/template.md` to the next free number. Keep the original
   reasoning; don't summarise away the specifics (site names, versions, numbers).
5. Never delete: tool directives (`noqa`, `type: ignore`, `eslint-disable`,
   `@ts-expect-error`), license headers, shebangs.
6. Verify, from the repo root:
   - `cd backend && poetry run pytest -q` for Python changes, `cd frontend && npm test` for TS.
   - `python3 scripts/comment_ratchet.py check`, then `update` to lower the baseline.
7. Report: lines deleted per category, ADRs created or extended, pointers left,
   issue drafts (do not file issues without asking), and the new baseline total.

Do one file or folder per run. Ask before deleting a block you rated Decision
with low confidence.
