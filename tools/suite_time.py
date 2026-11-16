r"""Which tests a change owes, and where the suite's time goes (F139 / CL-554).

    py -3.14 tools/suite_time.py select --base SHA [--head HEAD] [--run] [-n 8]
    py -3.14 tools/suite_time.py select --paths a.py b.py [--run] [-n 8]
    py -3.14 tools/suite_time.py focused --base SHA | --paths a.py b.py [--scanners] [--run] [-n 12]
    py -3.14 tools/suite_time.py slow [--top 25] [--by-file]

`select` prints the closure set of `adaptive_apex/governance/test_select.py`,
with its version; `--run` runs it in parallel and prints collected and passed.
This is what `FIX_DRILL.md` step 18 owes a build. `slow` reads the durations
store every controller session writes (`adaptive_apex/governance/test_durations.py`).

*(Dated addition, 2026-11-13, F140 / CL-706, session A9:)* `focused` is what a BUILDER runs before landing,
by Hussain's ruling (ledger note under addendum 1184, "RECOMMENDATION TAKEN", FIX_DRILL.md's dated rule of
the same day): the changed tests themselves and `test_select.direct` of each changed path, the tests ONE
step away. No closure is taken; the close's check T still runs the closure and stays the full gate.
`--scanners` adds the tests that scan a changed file's folder (`governance/test_scanners.py`, CL-677),
which a NEW `scripts/mc_*.py` turns red at the close if no one runs them; it is off by default, as the
ruled set does not name it. The run prints its counts labelled `focused`, the label the hand-off owes.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import test_durations as TD  # noqa: E402
from adaptive_apex.governance import test_select as TS  # noqa: E402


def changed_since(base: str, head: str) -> list:
    r = subprocess.run(["git", "diff", "--name-only", base, head], cwd=str(REPO), capture_output=True,
                       text=True, env=git_env.scrubbed())
    if r.returncode != 0:
        raise SystemExit(f"git diff failed: {r.stderr.strip()}")
    return [x for x in r.stdout.splitlines() if x.strip()]


FOCUSED_LABEL = "focused"


def focused(paths, root=REPO, *, scanners: bool = False) -> dict:
    """The builder's set (CL-706): each changed test, `test_select.direct` of every changed path, and with
    `scanners` the tests that scan a changed file's folder. Paths that do not exist (a deletion) are still
    read for the tests that name them."""
    paths = [str(p).replace("\\", "/") for p in paths]
    tests = set(TS.direct(paths, TS.index_for(str(root))))
    tests |= {p for p in paths if p.startswith("tests/") and p.endswith(".py") and (Path(root) / p).is_file()}
    scan = []
    if scanners:
        from adaptive_apex.governance import test_scanners as TSC
        scan = sorted(set(TSC.scanners(paths, str(root))) - tests)
        tests |= set(scan)
    return {"label": FOCUSED_LABEL, "version": TS.VERSION, "changed": sorted(paths),
            "tests": sorted(tests), "scanners": scan}


def run_focused(paths, *, scanners: bool, run: bool, n: int) -> int:
    r = focused(paths, scanners=scanners)
    print(f"{r['label']} ({r['version']} direct{', with scanners' if scanners else ''}): "
          f"{len(r['tests'])} test file(s) for {len(r['changed'])} changed path(s)")
    if not run:
        for t in r["tests"]:
            print("  " + t)
        return 0
    if not r["tests"]:
        print("  nothing to run")
        return 0
    argv = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-n", str(n),
            "--dist", "worksteal", "-rfE", *r["tests"]]
    rc = subprocess.run(argv, cwd=str(REPO), env=git_env.scrubbed()).returncode
    print(f"the counts above are {r['label']}: report them as \"{r['label']}: N collected, M passed\", "
          "never as a closure set (FIX_DRILL.md, the dated rule of 2026-11-13)")
    return rc


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select")
    s.add_argument("--base")
    s.add_argument("--head", default="HEAD")
    s.add_argument("--paths", nargs="*")
    s.add_argument("--run", action="store_true")
    s.add_argument("-n", type=int, default=8)
    f = sub.add_parser("focused")
    f.add_argument("--base")
    f.add_argument("--head", default="HEAD")
    f.add_argument("--paths", nargs="*")
    f.add_argument("--scanners", action="store_true")
    f.add_argument("--run", action="store_true")
    f.add_argument("-n", type=int, default=12)
    w = sub.add_parser("slow")
    w.add_argument("--top", type=int, default=25)
    w.add_argument("--by-file", action="store_true")
    a = ap.parse_args()
    if a.cmd == "slow":
        rows = TD.read()
        print(f"{len(rows)} session row(s) in {TD.record_path()}")
        for x in TD.slowest(rows, a.top, by_file=a.by_file):
            print(f"  {x['s']:>9.1f} s  {x['id']}  (workers {x.get('workers')})")
        return 0
    paths = a.paths if a.paths else (changed_since(a.base, a.head) if a.base else None)
    if not paths:
        ap.error("give --base or --paths")
    if a.cmd == "focused":
        return run_focused(paths, scanners=a.scanners, run=a.run, n=a.n)
    r = TS.select(paths, REPO)
    print(f"{r['version']}: {len(r['tests'])} of {r['of']} test file(s) for {len(r['changed'])} changed path(s)")
    if r["whole_suite"]:
        print("  the whole suite, because of: " + ", ".join(r["whole_suite"]))
    if r["unreached"]:
        print("  no test reaches: " + ", ".join(r["unreached"]))
    if not a.run:
        for t in r["tests"]:
            print("  " + t)
        return 0
    if not r["tests"]:
        print("  nothing to run")
        return 0
    argv = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-n", str(a.n),
            "--dist", "worksteal", "-rfE", *r["tests"]]
    return subprocess.run(argv, cwd=str(REPO), env=git_env.scrubbed()).returncode


if __name__ == "__main__":
    raise SystemExit(main())
