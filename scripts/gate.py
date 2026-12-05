#!/usr/bin/env python3
"""The gate: does this tree still hold to fast, accurate, free and lightweight?

    python3 scripts/gate.py            # static checks only, under a second
    python3 scripts/gate.py --full     # plus tests, frontend build and benchmarks
    python3 scripts/gate.py update     # tighten budgets to what the tree measures now
    python3 scripts/gate.py measure    # print the current measurements as JSON

Exit status 0 means every check passed. Budgets live in `.budgets.json`.

Every number is a ratchet. `update` only ever tightens one, or fills in one
that is missing; it never loosens. Loosening a budget, or adding a host, a
credential or a dependency to the allow-lists, is a hand edit to
`.budgets.json` and a decision for a person, not for the agent whose change
tripped the gate. The gate compares `.budgets.json` with the last commit and
fails if it got looser; a person approves one by committing with
GATE_ALLOW_LOOSEN=1 set.

`--full` needs the backend virtualenv (backend/.venv), frontend/node_modules
and a Postgres 18 test database, which it wipes: STOCKY_TEST_DSN, or
stocky_test on localhost:5432 or 127.0.0.1:5433. A missing prerequisite is a
failure, never a skip: a gate that quietly checks less is not a gate.

Speed and memory budgets are per platform, because a ratio measured on one
machine says nothing about another. On a platform with no baseline in
`.budgets.json` (a CI runner) those metrics are measured and reported but not
judged; every other check still applies. A platform that has a baseline cannot
lose it without tripping the comparison with the last commit.

The labelled headline pairs in backend/tests/golden/dedup_pairs.json are held
the same way as the budgets: a pair may be added, but none removed or moved to
the other label, and the floors beside them only tighten.
"""

from __future__ import annotations

import ast
import gzip
import json
import os
import platform
import re
import socket
import subprocess
import sys
import tempfile
import tomllib
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
BUDGETS = ROOT / ".budgets.json"
PAIRS = "backend/tests/golden/dedup_pairs.json"
PLATFORM = platform.system().lower()
TEST_DSNS = [
    "postgresql://postgres@localhost:5432/stocky_test",
    "postgresql://postgres@127.0.0.1:5433/stocky_test",
]

NO_KEYS = {
    "DSEEK": "",
    "STOCKY_SEC_CONTACT": "",
    "STOCKY_EMBED_MODEL": "",
    "STOCKY_SENTIMENT": "vader",
    "STOCKY_SCRAPE_IMPERSONATE": "",
}

LOOPBACK = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}
URL_HOST = re.compile(r"https?://([A-Za-z0-9][A-Za-z0-9.-]*\.[A-Za-z]{2,}|localhost|\d+\.\d+\.\d+\.\d+)")
ENV_READ = re.compile(
    r"""(?:getenv|_flag|_int|_float|environ\.get)\(\s*["']([A-Z][A-Z0-9_]*)["']"""
    r"""|environ\[\s*["']([A-Z][A-Z0-9_]*)["']"""
)
CREDENTIAL_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|PASSWD|AUTH|CREDENTIAL|API")


@dataclass(frozen=True)
class Metric:
    key: str
    goal: str
    label: str
    direction: str
    tolerance: float = 0.0
    unit: str = ""
    per_platform: bool = False
    full: bool = False


METRICS = [
    Metric("backend_required_deps", "lightweight", "backend required dependencies", "max"),
    Metric("backend_locked_packages", "lightweight", "backend packages in a default install", "max"),
    Metric("frontend_runtime_deps", "lightweight", "frontend runtime dependencies", "max"),
    Metric("bundle_initial_gzip_kb", "lightweight", "frontend first-load bundle", "max", 0.02, " kB gz", full=True),
    Metric("bundle_total_gzip_kb", "lightweight", "frontend total bundle", "max", 0.02, " kB gz", full=True),
    Metric("idle_rss_mb", "lightweight", "API memory after import", "max", 0.10, " MB", per_platform=True, full=True),
    Metric("backend_tests_passed", "accurate", "backend tests passing", "min", full=True),
    Metric("backend_tests_skipped", "accurate", "backend tests skipped", "max", full=True),
    Metric("frontend_tests_passed", "accurate", "frontend tests passing", "min", full=True),
    Metric("frontend_type_errors", "accurate", "frontend type errors", "max", full=True),
    Metric("dedup_600_ratio", "fast", "dedup of 600 articles", "max", 0.20, "x cal", per_platform=True, full=True),
    Metric("sentiment_600_ratio", "fast", "sentiment of 600 headlines", "max", 0.20, "x cal", per_platform=True, full=True),
    Metric("import_ratio", "fast", "API import time", "max", 0.30, "x cal", per_platform=True, full=True),
    Metric("ingest_600_ratio", "fast", "ingest of 600 articles into Postgres", "max", 0.25, "x cal", per_platform=True, full=True),
    Metric("api_news_feed_ratio", "fast", "GET /news", "max", 0.25, "x cal", per_platform=True, full=True),
    Metric("api_news_trending_ratio", "fast", "GET /news/trending", "max", 0.25, "x cal", per_platform=True, full=True),
    Metric("api_prices_ratio", "fast", "GET /stocks/{s}/prices", "max", 0.25, "x cal", per_platform=True, full=True),
    Metric("api_stock_graph_ratio", "fast", "GET /graphs/stock/{s}", "max", 0.25, "x cal", per_platform=True, full=True),
]


@dataclass
class Result:
    goal: str
    label: str
    ok: bool
    detail: str


class Blocked(Exception):
    """A prerequisite for a check is missing. Reported as a failure."""


def load_budgets() -> dict:
    if not BUDGETS.exists():
        return {"rules": {}, "ratchets": {}, "perf": {}}
    data = json.loads(BUDGETS.read_text())
    for section in ("rules", "ratchets", "perf"):
        data.setdefault(section, {})
    return data


def budget_for(budgets: dict, metric: Metric):
    if metric.per_platform:
        return budgets["perf"].get(PLATFORM, {}).get(metric.key)
    return budgets["ratchets"].get(metric.key)


def set_budget(budgets: dict, metric: Metric, value) -> None:
    if metric.per_platform:
        budgets["perf"].setdefault(PLATFORM, {})[metric.key] = value
    else:
        budgets["ratchets"][metric.key] = value


def source_files(*roots: str, suffixes: tuple[str, ...]) -> list[Path]:
    """Tracked files plus untracked ones git would add, so a new file is
    checked before it is ever staged."""
    out = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard", "--", *roots],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    files = []
    for line in out.splitlines():
        path = ROOT / line
        if path.suffix in suffixes and path.is_file():
            files.append(path)
    return files


def is_test_file(path: Path) -> bool:
    rel = path.relative_to(ROOT).as_posix()
    return "/tests/" in rel or "/test/" in rel or ".test." in path.name


def backend_sources() -> list[Path]:
    return [p for p in source_files("backend", suffixes=(".py",)) if not is_test_file(p)]


def frontend_sources() -> list[Path]:
    files = source_files("frontend/src", "frontend/index.html",
                         suffixes=(".ts", ".tsx", ".js", ".jsx", ".html"))
    return [p for p in files if not is_test_file(p)]


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def normalise_package(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def required_dependencies() -> list[str]:
    project = tomllib.loads((BACKEND / "pyproject.toml").read_text())["project"]
    return [normalise_package(re.split(r"[\s\[(<>=!~;]", dep, maxsplit=1)[0])
            for dep in project.get("dependencies", [])]


def locked_default_packages() -> list[str]:
    lock = tomllib.loads((BACKEND / "poetry.lock").read_text())
    return sorted(
        normalise_package(pkg["name"])
        for pkg in lock.get("package", [])
        if "main" in pkg.get("groups", ["main"]) and not pkg.get("optional", False)
    )


def measure_static() -> dict:
    package = json.loads((FRONTEND / "package.json").read_text())
    return {
        "backend_required_deps": len(required_dependencies()),
        "backend_locked_packages": len(locked_default_packages()),
        "frontend_runtime_deps": len(package.get("dependencies", {})),
    }


def check_banned_packages(rules: dict) -> Result:
    banned = {normalise_package(p) for p in rules.get("banned_default_packages", [])}
    present = sorted(banned & (set(locked_default_packages()) | set(required_dependencies())))
    return Result(
        "lightweight", "no heavy package in a default install", not present,
        f"in the default install: {', '.join(present)}; make it an opt-in extra (ADR-0004)"
        if present else f"{len(banned)} banned, none present",
    )


def module_level_imports(tree: ast.AST) -> list[tuple[int, str]]:
    found = []

    def visit(node: ast.AST) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                continue
            if isinstance(child, ast.Import):
                found.extend((child.lineno, alias.name.split(".")[0]) for alias in child.names)
            elif isinstance(child, ast.ImportFrom) and child.module and not child.level:
                found.append((child.lineno, child.module.split(".")[0]))
            visit(child)

    visit(tree)
    return found


def check_lazy_imports(rules: dict) -> Result:
    lazy = set(rules.get("lazy_only_modules", []))
    offenders = []
    for path in backend_sources():
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            offenders.append(f"{rel(path)}: does not parse ({exc.msg})")
            continue
        offenders.extend(
            f"{rel(path)}:{line} imports {name} at module level"
            for line, name in module_level_imports(tree) if name in lazy
        )
    return Result(
        "lightweight", "optional and heavy modules imported lazily", not offenders,
        "; ".join(offenders) + "; import inside the function that needs it"
        if offenders else f"{len(lazy)} modules, all imported inside functions",
    )


def hosts_in(files: list[Path]) -> dict[str, str]:
    seen: dict[str, str] = {}
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in URL_HOST.finditer(text):
            host = match.group(1).lower().rstrip(".")
            if host not in LOOPBACK and not host.startswith("127."):
                seen.setdefault(host, rel(path))
    return seen


def check_hosts(rules: dict) -> Result:
    allowed = {h.lower() for h in rules.get("allowed_hosts", [])}
    seen = hosts_in(backend_sources() + frontend_sources())
    new = {h: where for h, where in seen.items() if h not in allowed}
    return Result(
        "free", "every outbound host is on the allow-list", not new,
        "not on the allow-list: " + ", ".join(f"{h} ({w})" for h, w in sorted(new.items()))
        + "; a new source is a person's call (free? keyless? terms?)"
        if new else f"{len(seen)} hosts in code, all allowed",
    )


def env_names() -> dict[str, str]:
    names: dict[str, str] = {}
    for path in backend_sources():
        for match in ENV_READ.finditer(path.read_text(encoding="utf-8", errors="replace")):
            names.setdefault(match.group(1) or match.group(2), rel(path))
    return names


def check_credentials(rules: dict) -> Result:
    optional = set(rules.get("optional_credentials", []))
    suspects = {
        name: where for name, where in env_names().items()
        if name not in optional
        and (not name.startswith("STOCKY_") or CREDENTIAL_NAME.search(name.removeprefix("STOCKY_")))
    }
    return Result(
        "free", "no credential beyond the optional ones", not suspects,
        "unlisted setting that looks like a credential: "
        + ", ".join(f"{n} ({w})" for n, w in sorted(suspects.items()))
        + "; the app must run without it"
        if suspects else f"optional only: {', '.join(sorted(optional)) or 'none'}",
    )


GROW_ONLY_LISTS = ("banned_default_packages", "lazy_only_modules")
SHRINK_ONLY_LISTS = ("allowed_hosts", "optional_credentials")


def committed_budgets() -> dict | None:
    proc = subprocess.run(["git", "show", "HEAD:.budgets.json"], cwd=ROOT, capture_output=True, text=True)
    if proc.returncode != 0:
        return None
    data = json.loads(proc.stdout)
    for section in ("rules", "ratchets", "perf"):
        data.setdefault(section, {})
    return data


def loosened(budgets: dict, base: dict) -> list[str]:
    out = []
    for metric in METRICS:
        if metric.per_platform:
            pairs = [(f"perf.{plat}.{metric.key}", values.get(metric.key), budgets["perf"].get(plat, {}).get(metric.key))
                     for plat, values in base["perf"].items()]
        else:
            pairs = [(metric.key, base["ratchets"].get(metric.key), budgets["ratchets"].get(metric.key))]
        for name, was, now in pairs:
            if was is None:
                continue
            if now is None:
                out.append(f"{name} removed")
            elif (now > was) if metric.direction == "max" else (now < was):
                out.append(f"{name} {fmt(was)} -> {fmt(now)}")
    for key in GROW_ONLY_LISTS:
        gone = set(base["rules"].get(key, [])) - set(budgets["rules"].get(key, []))
        out.extend(f"{key} lost {item}" for item in sorted(gone))
    for key in SHRINK_ONLY_LISTS:
        added = set(budgets["rules"].get(key, [])) - set(base["rules"].get(key, []))
        out.extend(f"{key} gained {item}" for item in sorted(added))
    return out


def check_not_loosened(budgets: dict) -> Result:
    label = "budgets no looser than the last commit"
    base = committed_budgets()
    if base is None:
        return Result("all", label, True, ".budgets.json is not committed yet, nothing to compare")
    changes = loosened(budgets, base)
    if changes and os.getenv("GATE_ALLOW_LOOSEN") == "1":
        return Result("all", label, True, "loosened with GATE_ALLOW_LOOSEN=1: " + "; ".join(changes))
    return Result(
        "all", label, not changes,
        "; ".join(changes) + "; only a person may do this, by committing with GATE_ALLOW_LOOSEN=1"
        if changes else "matches or tightens HEAD",
    )


def weakened_labels(now: dict, was: dict) -> list[str]:
    out = []
    for label in ("same", "different"):
        kept = {tuple(pair) for pair in now.get(label, [])}
        gone = [pair for pair in was.get(label, []) if tuple(pair) not in kept]
        out.extend(f"'{label}' pair removed or relabelled: {pair[1]!r} / {pair[2]!r}" for pair in gone)
    floors, old = now.get("floors", {}), was.get("floors", {})
    if "recall" in old and floors.get("recall", 0) < old["recall"]:
        out.append(f"recall floor {old['recall']:g} -> {floors.get('recall', 0):g}")
    if "max_false_merges" in old and floors.get("max_false_merges", float("inf")) > old["max_false_merges"]:
        out.append(f"max_false_merges {old['max_false_merges']} -> {floors.get('max_false_merges', 'unset')}")
    return out


def check_golden_labels() -> Result:
    label = "labelled dedup pairs and floors no weaker than the last commit"
    proc = subprocess.run(["git", "show", f"HEAD:{PAIRS}"], cwd=ROOT, capture_output=True, text=True)
    if proc.returncode != 0:
        return Result("accurate", label, True, "not committed yet, nothing to compare")
    was = json.loads(proc.stdout)
    path = ROOT / PAIRS
    if not path.is_file():
        return Result("accurate", label, False, f"{PAIRS} was deleted")
    try:
        now = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return Result("accurate", label, False, f"{PAIRS} is not valid JSON: {exc}")
    changes = weakened_labels(now, was)
    if changes and os.getenv("GATE_ALLOW_LOOSEN") == "1":
        return Result("accurate", label, True, "weakened with GATE_ALLOW_LOOSEN=1: " + "; ".join(changes))
    pairs = sum(len(now.get(k, [])) for k in ("same", "different"))
    return Result(
        "accurate", label, not changes,
        "; ".join(changes) + "; only a person may do this, by committing with GATE_ALLOW_LOOSEN=1"
        if changes else f"{pairs} pairs, matches or tightens HEAD",
    )


def run(cmd: list[str], cwd: Path, env: dict | None = None, timeout: int = 900) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise Blocked(f"`{' '.join(cmd[:3])} ...` did not finish in {timeout}s") from exc
    except FileNotFoundError as exc:
        raise Blocked(f"{cmd[0]} not found") from exc


def backend_python() -> Path:
    override = os.getenv("STOCKY_GATE_PYTHON")
    candidates = [Path(override)] if override else [
        BACKEND / ".venv" / "bin" / "python",
        BACKEND / ".venv" / "Scripts" / "python.exe",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise Blocked("no backend interpreter; create backend/.venv or set STOCKY_GATE_PYTHON")


def tail(text: str, lines: int = 12) -> str:
    return "\n".join(text.strip().splitlines()[-lines:])


def require_postgres() -> str:
    """The test database: STOCKY_TEST_DSN if set, else the first default that answers."""
    override = os.getenv("STOCKY_TEST_DSN")
    tried = []
    for dsn in [override] if override else TEST_DSNS:
        parts = urlsplit(dsn)
        host, port = parts.hostname or "localhost", parts.port or 5432
        try:
            socket.create_connection((host, port), timeout=3).close()
            return dsn
        except OSError:
            tried.append(f"{host}:{port}")
    raise Blocked(f"no test Postgres at {' or '.join(tried)}; start one or set STOCKY_TEST_DSN")


def measure_backend_tests() -> tuple[dict, list[Result]]:
    python = backend_python()
    dsn = require_postgres()
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "junit.xml"
        env = {**os.environ, **NO_KEYS, "STOCKY_TEST_DSN": dsn,
               "PYTHONPATH": str(ROOT / "scripts"), "PYTHONDONTWRITEBYTECODE": "1"}
        proc = run(
            [str(python), "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no_network",
             "-o", "addopts=", f"--junitxml={report}"],
            cwd=BACKEND, env=env,
        )
        if not report.exists():
            raise Blocked("pytest produced no report:\n" + tail(proc.stdout + proc.stderr))
        suite = ET.parse(report).getroot()
        suite = suite if suite.tag == "testsuite" else suite.find("testsuite")
        total, failures, errors, skipped = (
            int(suite.get(k, 0)) for k in ("tests", "failures", "errors", "skipped")
        )
    broken = failures + errors
    results = [
        Result("accurate", "backend suite green with no keys set and no network",
               proc.returncode == 0 and not broken,
               f"{total - broken - skipped} passed" if proc.returncode == 0 and not broken
               else f"{broken} failed or errored\n{tail(proc.stdout)}"),
    ]
    return {"backend_tests_passed": total - broken - skipped, "backend_tests_skipped": skipped}, results


def require_node_modules() -> None:
    if not (FRONTEND / "node_modules").is_dir():
        raise Blocked("frontend/node_modules missing; run `npm install` in frontend/")


def measure_frontend_tests() -> tuple[dict, list[Result]]:
    require_node_modules()
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "vitest.json"
        proc = run(["npx", "vitest", "run", "--reporter=json", f"--outputFile={report}"], cwd=FRONTEND)
        if not report.exists():
            raise Blocked("vitest produced no report:\n" + tail(proc.stdout + proc.stderr))
        data = json.loads(report.read_text())
    failed = data.get("numFailedTests", 0) + data.get("numFailedTestSuites", 0)
    idle = data.get("numPendingTests", 0) + data.get("numTodoTests", 0)
    results = [
        Result("accurate", "frontend suite green", proc.returncode == 0 and not failed,
               f"{data.get('numPassedTests', 0)} passed" if proc.returncode == 0 and not failed
               else f"{failed} failed\n{tail(proc.stdout + proc.stderr)}"),
        Result("accurate", "no skipped or todo frontend tests", idle == 0,
               "none" if idle == 0 else f"{idle} skipped or todo"),
    ]
    return {"frontend_tests_passed": data.get("numPassedTests", 0)}, results


def measure_frontend_static() -> tuple[dict, list[Result]]:
    require_node_modules()
    lint = run(["npx", "eslint", "."], cwd=FRONTEND)
    types = run(["npx", "tsc", "--noEmit", "-p", "tsconfig.app.json"], cwd=FRONTEND)
    type_errors = len(re.findall(r"error TS\d+", types.stdout + types.stderr))
    if types.returncode != 0 and type_errors == 0:
        raise Blocked("tsc failed without reporting errors:\n" + tail(types.stdout + types.stderr))
    results = [
        Result("accurate", "frontend lint clean", lint.returncode == 0,
               "eslint passed" if lint.returncode == 0 else tail(lint.stdout + lint.stderr)),
    ]
    return {"frontend_type_errors": type_errors}, results


def gzip_kb(path: Path) -> float:
    return len(gzip.compress(path.read_bytes(), compresslevel=9, mtime=0)) / 1024


def measure_bundle() -> tuple[dict, list[Result]]:
    require_node_modules()
    env = {**os.environ, "VITE_API_URL": "http://127.0.0.1:5000"}
    proc = run(["npx", "vite", "build"], cwd=FRONTEND, env=env)
    dist = FRONTEND / "dist"
    if proc.returncode != 0 or not (dist / "index.html").exists():
        return {}, [Result("lightweight", "frontend builds", False, tail(proc.stdout + proc.stderr))]
    assets = [p for p in (dist / "assets").iterdir() if p.suffix in (".js", ".css")]
    html = (dist / "index.html").read_text()
    initial = [p for p in assets if p.name in html]
    return {
        "bundle_initial_gzip_kb": round(sum(map(gzip_kb, initial)) + gzip_kb(dist / "index.html"), 1),
        "bundle_total_gzip_kb": round(sum(map(gzip_kb, assets)) + gzip_kb(dist / "index.html"), 1),
    }, [Result("lightweight", "frontend builds", True, f"{len(assets)} assets")]


def measure_bench() -> tuple[dict, list[Result]]:
    proc = run([str(backend_python()), str(ROOT / "scripts" / "bench.py"), "--db", require_postgres()],
               cwd=ROOT, env={**os.environ, **NO_KEYS})
    if proc.returncode != 0:
        raise Blocked("bench.py failed:\n" + tail(proc.stdout + proc.stderr))
    data = json.loads(proc.stdout.strip().splitlines()[-1])
    eager = data.pop("loaded_eagerly")
    results = [
        Result("lightweight", "importing the API loads no optional module", not eager,
               "loaded at import: " + ", ".join(eager) if eager else "none loaded"),
    ]
    return data, results


FULL_STEPS = [
    ("accurate", "backend tests", measure_backend_tests),
    ("accurate", "frontend tests", measure_frontend_tests),
    ("accurate", "frontend lint and types", measure_frontend_static),
    ("lightweight", "frontend bundle", measure_bundle),
    ("fast", "benchmarks", measure_bench),
]


def collect(full: bool, budgets: dict) -> tuple[dict, list[Result]]:
    rules = budgets["rules"]
    measured = measure_static()
    results = [
        check_not_loosened(budgets),
        check_banned_packages(rules),
        check_lazy_imports(rules),
        check_hosts(rules),
        check_credentials(rules),
        check_golden_labels(),
    ]
    if full:
        for goal, label, step in FULL_STEPS:
            try:
                values, extra = step()
            except Blocked as exc:
                results.append(Result(goal, label, False, f"BLOCKED: {exc}"))
                continue
            measured.update(values)
            results.extend(extra)
    return measured, results


def fmt(value) -> str:
    return f"{value:g}" if isinstance(value, float) else str(value)


def judge(metric: Metric, value, budget, has_baseline: bool = True) -> Result:
    if value is None:
        return Result(metric.goal, metric.label, False, "not measured (see the BLOCKED line above)")
    shown = f"{fmt(value)}{metric.unit}"
    if metric.per_platform and not has_baseline:
        return Result(metric.goal, metric.label, True,
                      f"{shown}, not judged: .budgets.json has no baseline for {PLATFORM}")
    if budget is None:
        where = f"perf.{PLATFORM}" if metric.per_platform else "ratchets"
        return Result(metric.goal, metric.label, False,
                      f"{shown}, no budget in {where}; run `gate.py update` and commit .budgets.json")
    if metric.direction == "max":
        limit = budget * (1 + metric.tolerance)
        ok = value <= limit
        slack = f" (+{metric.tolerance:.0%} noise allowance)" if metric.tolerance else ""
        return Result(metric.goal, metric.label, ok, f"{shown}, budget {fmt(budget)}{metric.unit}{slack}")
    return Result(metric.goal, metric.label, value >= budget,
                  f"{shown}, floor {fmt(budget)}{metric.unit}")


def tightened(metric: Metric, value, budget):
    """The new budget, or None to leave it alone. Never looser than before."""
    if budget is None:
        return value
    if metric.direction == "min":
        return value if value > budget else None
    if metric.tolerance:
        return value if value < budget * (1 - metric.tolerance) else None
    return value if value < budget else None


def report(results: list[Result]) -> int:
    order = {"all": 0, "fast": 1, "accurate": 2, "free": 3, "lightweight": 4}
    results = sorted(results, key=lambda r: order.get(r.goal, 9))
    width = max(len(r.label) for r in results)
    for r in results:
        first, *rest = r.detail.split("\n")
        print(f"{'PASS' if r.ok else 'FAIL'}  {r.goal:<11}  {r.label:<{width}}  {first}")
        for line in rest:
            print(f"      {line}")
    failed = [r for r in results if not r.ok]
    print()
    if failed:
        print(f"GATE FAILED: {len(failed)} of {len(results)} checks.")
        print("Fix the change. Do not edit .budgets.json to make it pass; raising a")
        print("budget or widening an allow-list is a decision for a person.")
        return 1
    print(f"GATE PASSED: {len(results)} checks.")
    return 0


def cmd_check(full: bool) -> int:
    budgets = load_budgets()
    measured, results = collect(full, budgets)
    for metric in METRICS:
        if metric.full and not full:
            continue
        results.append(judge(metric, measured.get(metric.key), budget_for(budgets, metric),
                             has_baseline=bool(budgets["perf"].get(PLATFORM))))
    return report(results)


def cmd_update() -> int:
    budgets = load_budgets()
    measured, results = collect(True, budgets)
    blocked = [r for r in results if not r.ok]
    if blocked:
        report(results)
        print("Nothing written: budgets are only taken from a tree where every rule passes.")
        return 1
    changes = []
    for metric in METRICS:
        value, old = measured.get(metric.key), budget_for(budgets, metric)
        if value is None:
            continue
        new = tightened(metric, value, old)
        if new is not None and new != old:
            set_budget(budgets, metric, new)
            changes.append(f"  {metric.key}: {fmt(old) if old is not None else 'unset'} -> {fmt(new)}")
    if not changes:
        print("Budgets already as tight as the tree.")
        return 0
    BUDGETS.write_text(json.dumps(budgets, indent=2) + "\n")
    print("Tightened .budgets.json:")
    print("\n".join(changes))
    return 0


def main() -> int:
    args = sys.argv[1:]
    if args == ["update"]:
        return cmd_update()
    if args in (["measure"], ["measure", "--full"]):
        measured, _ = collect("--full" in args, load_budgets())
        print(json.dumps(measured, indent=2))
        return 0
    if args in ([], ["check"], ["--full"], ["check", "--full"]):
        return cmd_check("--full" in args)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
