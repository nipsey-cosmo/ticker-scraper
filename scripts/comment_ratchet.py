#!/usr/bin/env python3
"""Comment ratchet: the number of comment lines per file may go down, never up.

    python3 scripts/comment_ratchet.py check     # fail if any file gained comments
    python3 scripts/comment_ratchet.py update    # rewrite the baseline (after deleting comments)
    python3 scripts/comment_ratchet.py blocks    # dump every comment block as JSON (for audits)

Exempt lines (never counted): tool directives such as `noqa`, `type: ignore`,
`eslint-disable`, `@ts-expect-error`, and workaround pointers of the form
`WORKAROUND: see ADR-0003` or `WORKAROUND: see #42`. See docs/adr/0001.
"""

from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / ".comment-baseline.json"
PY_EXT = {".py"}
TS_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}

EXEMPT = re.compile(
    r"^(!/|-\*-)"
    r"|\bnoqa\b|\btype:\s*ignore\b|\bpragma\b|\bfmt:\s*(on|off|skip)\b"
    r"|\beslint-(disable|enable)|@ts-(expect-error|ignore|nocheck)|/\s*<reference\b"
    r"|^WORKAROUND: see (ADR-\d{4}|#\d+)\s*$"
)


def tracked_files() -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    return [ROOT / p for p in out.splitlines() if Path(p).suffix in PY_EXT | TS_EXT]


def py_comments(src: str) -> list[tuple[int, str]]:
    found = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.COMMENT:
                found.append((tok.start[0], tok.string[1:].strip()))
    except (tokenize.TokenError, SyntaxError):
        pass
    return found


def ts_comments(src: str) -> list[tuple[int, str]]:
    """A small scanner: skips strings and template literals, finds // and /* */.

    Regex literals are not recognised, so a `//` inside one is miscounted. That
    is harmless for a ratchet: the same scanner produces the baseline.
    """
    found: list[tuple[int, str]] = []
    i, line, n = 0, 1, len(src)
    while i < n:
        c = src[i]
        if c == "\n":
            line += 1
            i += 1
        elif c in "'\"`":
            q = c
            i += 1
            while i < n and src[i] != q:
                if src[i] == "\\":
                    i += 1
                elif src[i] == "\n":
                    line += 1
                    if q != "`":
                        break
                i += 1
            i += 1
        elif src.startswith("//", i):
            end = src.find("\n", i)
            end = n if end == -1 else end
            found.append((line, src[i + 2 : end].strip()))
            i = end
        elif src.startswith("/*", i):
            end = src.find("*/", i + 2)
            end = n if end == -1 else end
            for k, text in enumerate(src[i + 2 : end].split("\n")):
                text = text.strip().lstrip("*").strip()
                if text:
                    found.append((line + k, text))
            line += src.count("\n", i, end)
            i = end + 2
        else:
            i += 1
    return found


def comments(path: Path) -> list[tuple[int, str]]:
    src = path.read_text(encoding="utf-8", errors="replace")
    raw = py_comments(src) if path.suffix in PY_EXT else ts_comments(src)
    return [(ln, t) for ln, t in raw if t and not EXEMPT.search(t)]


def counts() -> dict[str, int]:
    result = {}
    for p in tracked_files():
        n = len(comments(p))
        if n:
            result[p.relative_to(ROOT).as_posix()] = n
    return dict(sorted(result.items()))


def blocks() -> list[dict]:
    """Group consecutive comment lines into blocks, with the code that follows."""
    out = []
    for p in tracked_files():
        cs = comments(p)
        if not cs:
            continue
        lines = p.read_text(encoding="utf-8", errors="replace").split("\n")
        group: list[tuple[int, str]] = []
        for item in cs + [(10**9, "")]:
            if group and item[0] != group[-1][0] + 1:
                start, end = group[0][0], group[-1][0]
                out.append(
                    {
                        "file": p.relative_to(ROOT).as_posix(),
                        "start": start,
                        "end": end,
                        "comment": "\n".join(t for _, t in group),
                        "code_before": "\n".join(lines[max(0, start - 4) : start - 1]),
                        "code_after": "\n".join(lines[end : end + 6]),
                    }
                )
                group = []
            group.append(item)
    return out


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "update":
        current = counts()
        BASELINE.write_text(json.dumps(current, indent=2) + "\n")
        print(f"baseline: {sum(current.values())} comment lines in {len(current)} files")
        return 0
    if cmd == "blocks":
        json.dump(blocks(), sys.stdout, indent=1)
        return 0
    if cmd != "check":
        print(__doc__)
        return 2
    base = json.loads(BASELINE.read_text()) if BASELINE.exists() else {}
    current = counts()
    grew = {f: (base.get(f, 0), n) for f, n in current.items() if n > base.get(f, 0)}
    if grew:
        print("Comment count went up (see docs/adr/0001-comment-policy.md):")
        for f, (old, new) in grew.items():
            print(f"  {f}: {old} -> {new}")
        print("Delete the comment, or move a decision into docs/adr/ and leave a")
        print("`WORKAROUND: see ADR-NNNN` pointer if the code is load-bearing.")
        return 1
    shrunk = sum(base.values()) - sum(current.values())
    if shrunk > 0:
        print(f"{shrunk} fewer comment lines than the baseline; run `update` to lock it in.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
