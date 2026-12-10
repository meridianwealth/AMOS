"""R-CL1103 / CL-1104 / CL-1390 step-1 measurement (F140, session A12, 2026-12-10).

Which tests READ the estate, which of them went red on a peer's close, and what selecting them costs.

    py -3.14 research/measure_r_cl1103.py run   OUT [pytest args...]   # the suite under an audit hook
    py -3.14 research/measure_r_cl1103.py report OUT [--close-runs DIR]  # aggregate, cross-read, print JSON

`run` writes a pytest plugin to OUT and runs pytest with it: per test FILE, every repo path the test OPENS and
every repo directory it LISTS (`os.listdir`, `os.scandir`, `glob.glob`; `Path.rglob` goes through `os.scandir`),
recorded by `sys.addaudithook` between the item's setup and the next item. Paths under `.git/`, `data/` and
`__pycache__` are dropped. What happens at collection (module import) is not attributed to a test. A test that
reads through a child process is not seen (LIMIT, stated).

`report` reads every worker's record, counts each test's estate reads (the tracked `.py` under adaptive_apex,
scripts and tools, by `git ls-files`), reads the durations store (`governance/test_durations.slowest`, by file)
and, with `--close-runs`, every "BAD T ... [red at HEAD" line of the close record. No clock, no randomness.
"""
from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOTS = ("adaptive_apex", "scripts", "tools")

PLUGIN = r'''
import os, sys, json
_ROOT = os.path.abspath(os.getcwd()).replace("\\", "/") + "/"
_RL = _ROOT.lower()
_OUT = os.environ["ESTATE_READS_OUT"]
_cur = [None]
_open, _list = {}, {}
def _rel(p):
    try:
        p = os.fsdecode(p)
    except Exception:
        return None
    q = os.path.abspath(p).replace("\\", "/")
    if not q.lower().startswith(_RL):
        return None
    r = q[len(_ROOT):]
    return None if r.startswith((".git/", "data/")) or "__pycache__" in r else r
def _hook(ev, args):
    t = _cur[0]
    if t is None:
        return
    if ev == "open":
        p = args[0]
        if isinstance(p, (str, bytes, os.PathLike)):
            r = _rel(p)
            if r:
                _open.setdefault(t, set()).add(r)
    elif ev in ("os.listdir", "os.scandir", "glob.glob"):
        p = args[0] if args else "."
        if isinstance(p, (str, bytes, os.PathLike)):
            r = _rel(p)
            if r is not None:
                _list.setdefault(t, set()).add(r.rstrip("/") or ".")
def pytest_configure(config):
    sys.addaudithook(_hook)
def pytest_runtest_setup(item):
    _cur[0] = item.nodeid.split("::")[0]
def pytest_unconfigure(config):
    _cur[0] = None
    with open(os.path.join(_OUT, f"r{os.getpid()}.json"), "w") as fh:
        json.dump({"open": {k: sorted(v) for k, v in _open.items()},
                   "list": {k: sorted(v) for k, v in _list.items()}}, fh)
'''


def run(out: str, args) -> int:
    o = Path(out)
    (o / "plug").mkdir(parents=True, exist_ok=True)
    (o / "plug" / "estate_reads2.py").write_text(PLUGIN, encoding="utf-8")
    env = dict(os.environ, ESTATE_READS_OUT=str(o), PYTHONPATH=str(o / "plug"), AMOS_NO_LIVE_CLAUDE="1")
    argv = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "estate_reads2", *args]
    return subprocess.run(argv, cwd=str(REPO), env=env).returncode


def estate() -> set:
    names = subprocess.run(["git", "ls-files", *ROOTS], cwd=str(REPO), capture_output=True, text=True).stdout.split()
    return {n for n in names if n.endswith(".py")}


def report(out: str, close_runs=None) -> dict:
    opened, listed = {}, {}
    for f in glob.glob(os.path.join(out, "r*.json")):
        d = json.load(open(f, encoding="utf-8"))
        for k, v in d.get("open", {}).items():
            opened.setdefault(k, set()).update(v)
        for k, v in d.get("list", {}).items():
            listed.setdefault(k, set()).update(v)
    est = estate()
    sys.path.insert(0, str(REPO))
    from adaptive_apex.governance import test_durations as TD
    secs = {r["id"]: r["s"] for r in TD.slowest(TD.read(), n=10 ** 6, by_file=True)}
    tests = sorted(set(opened) | set(listed))
    rows = {t: {"estate_reads": len(opened.get(t, set()) & est),
                "lists": sorted(d for d in listed.get(t, set()) if d.split("/")[0] in ROOTS + ("tests",)),
                "s": secs.get(t)} for t in tests}
    reds = {}
    if close_runs:
        pat = re.compile(r"BAD T .*?selection: (tests/[\w]+\.py)::[^\[]*\[red at HEAD")
        for f in sorted(glob.glob(os.path.join(close_runs, "*-run*.txt"))):
            for line in open(f, encoding="utf-8", errors="replace"):
                for t in pat.findall(line):
                    reds[t] = reds.get(t, 0) + 1
    wide = {t: r for t, r in rows.items() if r["estate_reads"] >= 0.25 * len(est) or r["lists"]}
    return {"estate_py": len(est), "tests_recorded": len(tests), "wide_or_listing": len(wide),
            "wide_seconds": round(sum((r["s"] or 0) for r in wide.values()), 1),
            "close_reds": {t: {"n": n, "recorded": t in rows, "estate_reads": rows.get(t, {}).get("estate_reads"),
                               "lists": rows.get(t, {}).get("lists")} for t, n in sorted(reds.items())},
            "rows": wide}


if __name__ == "__main__":
    if sys.argv[1] == "run":
        sys.exit(run(sys.argv[2], sys.argv[3:]))
    cr = sys.argv[sys.argv.index("--close-runs") + 1] if "--close-runs" in sys.argv else None
    print(json.dumps(report(sys.argv[2], cr), indent=1))
