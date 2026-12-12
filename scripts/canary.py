#!/usr/bin/env python3
"""The live canary: has a real source changed or broken since the golden cases
were recorded? Backend interpreter, and it hits the live sites:

    backend/.venv/bin/python scripts/canary.py [--report FILE] [--keep DIR]
                                               [--may-refuse HOST ...]

One pass, three checks:

* the `pytest -m live` tests: every source still answers and parses;
* drift from the golden cases: each case is recorded afresh into a temporary
  folder and its shape is compared with the committed expected.json (sources
  present, article counts in a sane range, fields still filled, hosts still
  answering). The committed recordings are never written;
* the price sources still agree with each other for each case.

Exit status 0 means nothing changed, 1 means the report names a source and
what changed. `--report` writes the report as Markdown as well as printing it;
`--keep` keeps the fresh recordings in DIR instead of deleting them.
`--may-refuse` names a host known to block the machine this runs on: its
HTTP 403 is listed in the report but does not fail the run. Any other answer
from that host is still judged.

The SEC source is left out: it needs a contact address and none is set here.
It runs nightly from .github/workflows/canary.yml. See ADR-0028.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
NO_KEYS = {"DSEEK": "", "STOCKY_SEC_CONTACT": "", "STOCKY_EMBED_MODEL": "",
           "STOCKY_SENTIMENT": "vader", "STOCKY_SCRAPE_IMPERSONATE": ""}

CORE_FIELDS = ("title", "url", "published_at", "source_domain", "source_type")
COUNT_FLOOR = 0.10
COUNT_CEILING = 5
COUNT_HEADROOM = 25
USUALLY_FILLED = 0.90
STILL_FILLED = 0.50
PRICE_AGREEMENT = 0.01
REFUSED = "HTTP 403"


@dataclass(frozen=True)
class Finding:
    check: str
    source: str
    what: str
    refused: bool = False


def count_range(recorded: int) -> tuple[int, int]:
    return int(recorded * COUNT_FLOOR), recorded * COUNT_CEILING + COUNT_HEADROOM


def _fill(articles: list[dict], field: str) -> float:
    return sum(1 for a in articles if a.get(field)) / len(articles)


def news_drift(recorded: dict[str, dict], fresh: dict[str, dict]) -> list[Finding]:
    """Both arguments map a case to its `news` block: source to articles."""
    findings = []
    silent: dict[str, list[str]] = {}
    for case, sources in recorded.items():
        for source, was in sources.items():
            now = fresh[case].get(source, [])
            low, high = count_range(len(was))
            if not now:
                silent.setdefault(source, []).append(case)
            if not low <= len(now) <= high:
                findings.append(Finding(f"drift/{case}", source,
                                        f"{len(now)} articles; the recording has {len(was)}, "
                                        f"sane range {low} to {high}"))
            if not now:
                continue
            for field in was[0]:
                core = field in CORE_FIELDS
                if not core and _fill(was, field) < USUALLY_FILLED:
                    continue
                if _fill(now, field) < (1.0 if core else STILL_FILLED):
                    findings.append(Finding(f"drift/{case}", source,
                                            f"`{field}` filled in {_fill(now, field):.0%} of articles; "
                                            f"the recording has {_fill(was, field):.0%}"))
    flagged = {f.source for f in findings}
    for source, cases in sorted(silent.items()):
        expected_in = [case for case, sources in recorded.items() if source in sources]
        if source not in flagged and cases == expected_in:
            findings.append(Finding("drift", source,
                                    f"no articles for any case ({', '.join(cases)}); "
                                    "the recording has some for each"))
    return findings


def price_drift(case: str, recorded: dict, fresh: dict) -> list[Finding]:
    findings = []
    for name, was in recorded.items():
        now = fresh.get(name)
        if was is None:
            continue
        if not now or not now.get("price") or now["price"] <= 0:
            findings.append(Finding(f"prices/{case}", name,
                                    f"no quote; the recording has {was['price']} {was['currency']}"))
            continue
        if now.get("currency") != was.get("currency"):
            findings.append(Finding(f"prices/{case}", name,
                                    f"currency is {now.get('currency')}; the recording has {was.get('currency')}"))
        if was.get("points") and not now.get("points"):
            findings.append(Finding(f"prices/{case}", name,
                                    f"no history bars; the recording has {was['points']}"))
    quoted = {name: q["price"] for name, q in fresh.items() if q and q.get("price") and q["price"] > 0}
    if len(quoted) >= 2:
        low, high = min(quoted.values()), max(quoted.values())
        if (high - low) / low > PRICE_AGREEMENT:
            findings.append(Finding(f"prices/{case}", " vs ".join(sorted(quoted)),
                                    f"disagree by {(high - low) / low:.1%} "
                                    f"(limit {PRICE_AGREEMENT:.0%}): {quoted}"))
    return findings


def _answers(entries: dict, statuses: dict[str, int | None]) -> dict[str, list[str]]:
    """Host to the outcome of each request made to it: `ok`, `HTTP 403` or `no response`.

    The client hands back nothing once it gives up on a refusal, so for those
    the outcome is the host's last status, from `statuses`.
    """
    hosts: dict[str, list[str]] = {}
    for key, entry in entries.items():
        host = urlsplit(json.loads(key)[0]).hostname or "?"
        status = entry["status"] if entry else statuses.get(host)
        outcome = ("ok" if entry and 200 <= status < 300
                   else f"HTTP {status}" if status and status >= 300 else "no response")
        hosts.setdefault(host, []).append(outcome)
    return hosts


def host_drift(case: str, recorded: dict, fresh: dict,
               statuses: dict[str, int | None] | None = None) -> list[Finding]:
    """`recorded` and `fresh` are cassette entries. A host that answered when the
    case was recorded and gives no good answer now is blocked, moved or down."""
    answered = {host for host, outcomes in _answers(recorded, {}).items() if "ok" in outcomes}
    findings = []
    for host, outcomes in sorted(_answers(fresh, statuses or {}).items()):
        if host in answered and "ok" not in outcomes:
            findings.append(Finding(f"hosts/{case}", host,
                                    f"{', '.join(sorted(set(outcomes)))} on all {len(outcomes)} "
                                    "requests; it answered when the case was recorded",
                                    refused=set(outcomes) == {REFUSED}))
    return findings


def set_aside(findings: list[Finding], may_refuse: set[str]) -> tuple[list[Finding], list[Finding]]:
    """Split off the refusals from hosts that are known to refuse this machine."""
    expected = [f for f in findings if f.refused and f.source in may_refuse]
    return [f for f in findings if f not in expected], expected


def live_test_findings(junit: Path) -> tuple[list[Finding], list[str]]:
    """Failures as findings, plus the names of the tests that were skipped.

    A test that reads several hosts records each bad one as a property, host to
    problem, and then each is a finding of its own.
    """
    findings, skipped = [], []
    for case in ET.parse(junit).getroot().iter("testcase"):
        name = case.get("name", "?")
        if case.find("skipped") is not None:
            skipped.append(name)
        hosts = {p.get("name"): p.get("value", "") for p in case.iter("property")}
        for tag in ("failure", "error"):
            node = case.find(tag)
            if node is not None and tag == "failure" and hosts:
                findings += [Finding("live tests", host, problem, refused=problem == REFUSED)
                             for host, problem in hosts.items()]
            elif node is not None:
                message = (node.get("message") or node.text or tag).strip().splitlines()[0]
                findings.append(Finding("live tests", name.removeprefix("test_"), message[:300]))
    return findings, skipped


def run_live_tests(folder: Path) -> tuple[list[Finding], list[str]]:
    junit = folder / "live.xml"
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-m", "live", "tests/test_live_sources.py", "-q",
         "-p", "no:cacheprovider", "-o", "addopts=", f"--junitxml={junit}"],
        cwd=BACKEND, env={**os.environ, **NO_KEYS}, capture_output=True, text=True,
    )
    if not junit.exists():
        tail = "\n".join((proc.stdout + proc.stderr).splitlines()[-15:])
        raise SystemExit(f"the live tests produced no report:\n{tail}")
    return live_test_findings(junit)


def record_fresh(case: str, folder: Path, get=None) -> tuple[dict, dict]:
    """Ask the live sources for one case, as `golden.py record` does, and store
    the responses under `folder`. Returns what the code made of them and the
    cassette entries."""
    from normalize import now_utc
    from services.http_client import scraper
    from tests import goldens

    folder = folder.resolve()
    if folder == goldens.GOLDEN or goldens.GOLDEN in folder.parents:
        raise ValueError(f"{folder} is inside the committed golden cases")
    frozen_at = now_utc()
    cassette = goldens.Cassette()
    with goldens.harness(cassette.recording(get or scraper.get), frozen_at):
        result = goldens.run(case)
    goldens.save(case, frozen_at, cassette, root=folder)
    (folder / case / "result.json").write_text(json.dumps(result, indent=1, sort_keys=True))
    return result, cassette.entries


def render(findings: list[Finding], seen: list[str], today: str,
           refused: list[Finding] | None = None) -> str:
    if findings:
        sources = sorted({f.source for f in findings})
        lines = [f"# Live canary: {len(sources)} source{'s' if len(sources) != 1 else ''} "
                 f"changed or broke ({today})", ""]
        for check in dict.fromkeys(f.check for f in findings):
            lines.append(f"## {check}")
            lines += [f"- **{f.source}**: {f.what}" for f in findings if f.check == check]
            lines.append("")
    elif refused:
        lines = [f"# Live canary: every source it could reach answers as recorded ({today})", ""]
    else:
        lines = [f"# Live canary: every source answers as recorded ({today})", ""]
    if refused:
        lines.append("## Refused this machine, so not checked")
        for host in sorted({f.source for f in refused}):
            checks = ", ".join(dict.fromkeys(f.check for f in refused if f.source == host))
            lines.append(f"- **{host}**: {REFUSED} ({checks})")
        lines.append("")
    lines += ["## What came back", *[f"- {line}" for line in seen], ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare the live sources with the golden cases.")
    parser.add_argument("--report", type=Path, help="also write the Markdown report here")
    parser.add_argument("--keep", type=Path, help="keep the fresh recordings in this folder")
    parser.add_argument("--may-refuse", action="append", default=[], metavar="HOST",
                        help="a host whose HTTP 403 is reported but does not fail the run; repeatable")
    args = parser.parse_args()
    may_refuse = set(args.may_refuse)

    sys.path.insert(0, str(BACKEND))
    os.chdir(BACKEND)
    os.environ.update(NO_KEYS)
    from services.http_client import scraper
    from tests import goldens

    with tempfile.TemporaryDirectory(prefix="canary-") as scratch:
        folder = args.keep.resolve() if args.keep else Path(scratch)
        folder.mkdir(parents=True, exist_ok=True)

        findings, skipped = run_live_tests(folder)
        failed, expected_refusals = set_aside(findings, may_refuse)
        seen = [f"live tests: {len(failed)} failed, {len(expected_refusals)} refused as expected, "
                f"skipped {', '.join(skipped) or 'none'}"]

        recorded_news, fresh_news = {}, {}
        late = []
        for case in goldens.CASES:
            expected = json.loads(goldens.expected_path(case).read_text(encoding="utf-8"))
            result, entries = record_fresh(case, folder)
            recorded_news[case], fresh_news[case] = expected["news"], result["news"]
            late += price_drift(case, expected["prices"], result["prices"])
            statuses = {s["host"]: s["last_status"] for s in scraper.stats()}
            late += host_drift(case, goldens.load(case)[1].entries, entries, statuses)
            counts = ", ".join(f"{s} {len(a)} (was {len(expected['news'].get(s, []))})"
                               for s, a in sorted(result["news"].items()))
            prices = ", ".join(f"{n} {q['price'] if q else 'none'}" for n, q in result["prices"].items())
            seen += [f"{case} news: {counts or 'nothing'}", f"{case} prices: {prices}"]
        findings += news_drift(recorded_news, fresh_news) + late

    findings, refused = set_aside(findings, may_refuse)
    report = render(findings, seen, datetime.now(timezone.utc).date().isoformat(), refused)
    print(report)
    if args.report:
        args.report.write_text(report, encoding="utf-8")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
