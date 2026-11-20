r"""Which tests a change owes, and where the suite's time goes (F139 / CL-554).

    py -3.14 tools/suite_time.py select --base SHA [--head HEAD] [--run] [-n 8]
    py -3.14 tools/suite_time.py select --paths a.py b.py [--run] [-n 8]
    py -3.14 tools/suite_time.py focused --base SHA | --paths a.py b.py [--scanners] [--run] [-n 12]
    py -3.14 tools/suite_time.py slow [--top 25] [--by-file]
    py -3.14 tools/suite_time.py baseline [--commit SHA] NODE [NODE ...] [--run]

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

*(Dated addition, 2026-11-16, F140 / CL-706 part 3, session A9:)* `baseline` answers "was this test red at
the commit I built on?" from the record, without running it: every controller session's row now keeps its
failing ids and whether its tree WAS its commit (`governance/test_durations.py`, `baseline_at`). A red reads
as k of n clean runs. `--run` runs the unrecorded tests' whole files, and only in a clean tree at that
commit, so the run becomes the baseline for every later reader. The close never reads it
(research/R-CL706-per-commit-baseline.md).
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import pytest_launch as PL  # noqa: E402
from adaptive_apex.governance import test_durations as TD  # noqa: E402
from adaptive_apex.governance import test_select as TS  # noqa: E402


def changed_since(base: str, head: str) -> list:
    r = subprocess.run(["git", "diff", "--name-only", base, head], cwd=str(REPO), capture_output=True,
                       text=True, env=git_env.scrubbed())
    if r.returncode != 0:
        raise SystemExit(f"git diff failed: {r.stderr.strip()}")
    return [x for x in r.stdout.splitlines() if x.strip()]


FOCUSED_LABEL = "focused"


#: F140 / CL-706 follow-up (RULED by Hussain, "okay approve as recommended", ledger 24e394f9): the tests that
#: read EVERYTHING a standing loop reaches. They are added whenever a changed path is in some loop's reach,
#: because no import edge and no folder scan selects them for the file that slips a reader into the loops
#: (research/R-CL706-scanners-or-loop-census.md: --scanners selected test_cl544 for none of three slips).
LOOP_CENSUS = ("tests/test_cl544_nul_tail_readers.py", "tests/test_f98_store_writes.py",
               "tests/test_cl731_loop_reach.py")


def loop_reach_files(root=REPO) -> set:
    """Every repo file any standing loop reaches, by the census's own walker (about a minute)."""
    from adaptive_apex.governance import store_write_census as SWC
    out: set = set()
    for _name, script in SWC.loop_scripts(Path(root)).items():
        files, _ = SWC.loop_reach(script, Path(root))
        out |= set(files)
    return out


def focused(paths, root=REPO, *, scanners: bool = False, reach=None) -> dict:
    """The builder's set (CL-706): each changed test, `test_select.direct` of every changed path, the loop
    census (`LOOP_CENSUS`) when a changed path is in a standing loop's reach, and with `scanners` the tests
    that scan a changed file's folder. Paths that do not exist (a deletion) are still read for the tests that
    name them. `reach` is the loops' reach; None measures it."""
    paths = [str(p).replace("\\", "/") for p in paths]
    tests = set(TS.direct(paths, TS.index_for(str(root))))
    tests |= {p for p in paths if p.startswith("tests/") and p.endswith(".py") and (Path(root) / p).is_file()}
    reach = loop_reach_files(root) if reach is None else set(reach)
    in_reach = sorted(p for p in paths if p in reach)
    if in_reach:
        tests |= {t for t in LOOP_CENSUS if (Path(root) / t).is_file()}
    scan = []
    if scanners:
        from adaptive_apex.governance import test_scanners as TSC
        scan = sorted(set(TSC.scanners(paths, str(root))) - tests)
        tests |= set(scan)
    return {"label": FOCUSED_LABEL, "version": TS.VERSION, "changed": sorted(paths),
            "tests": sorted(tests), "scanners": scan, "loop_census": in_reach}


def run_focused(paths, *, scanners: bool, run: bool, n: int) -> int:
    r = focused(paths, scanners=scanners)
    print(f"{r['label']} ({r['version']} direct{', with scanners' if scanners else ''}): "
          f"{len(r['tests'])} test file(s) for {len(r['changed'])} changed path(s)")
    if r["loop_census"]:
        print(f"  loop census added (CL-706, 24e394f9): {', '.join(r['loop_census'])} in a standing loop's reach")
    if not run:
        for t in r["tests"]:
            print("  " + t)
        return 0
    if not r["tests"]:
        print("  nothing to run")
        return 0
    with PL.by_file(r["tests"]) as sel:        # F241 / CL-899: by file, any selection size
        argv = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-n", str(n),
                "--dist", "worksteal", "-rfE", *sel]
        rc = subprocess.run(argv, cwd=str(REPO), env=git_env.scrubbed()).returncode
    print(f"the counts above are {r['label']}: report them as \"{r['label']}: N collected, M passed\", "
          "never as a closure set (FIX_DRILL.md, the dated rule of 2026-11-13)")
    return rc


def run_baseline(commit: str, nodes, *, run: bool, rows=None) -> int:
    """CL-706 part 3: each node's reading at `commit` from the record, k of n clean runs. `--run` runs the
    nodes that read UNRECORDED or UNKNOWN, ONLY in a tree that is exactly that commit, so the run is recorded
    for every later reader; elsewhere it refuses and says why."""
    full = subprocess.run(["git", "rev-parse", commit], cwd=str(REPO), capture_output=True, text=True,
                          env=git_env.scrubbed()).stdout.strip() or commit
    got = TD.baseline_at(TD.read() if rows is None else rows, full, nodes)
    print(f"baseline at {full[:12]} (CL-706; a red is k of n clean runs, never a verdict; the close does not read this)")
    for n, b in got.items():
        print(f"  {b['verdict']:<10} {b['red']} of {b['of']}  {n}")
    want = [n for n, b in got.items() if b["verdict"] in (TD.UNRECORDED, TD.UNKNOWN)]
    if not run or not want:
        return 0
    head = TD.head_commit()
    if head != full or not TD.tree_clean(TD.porcelain_now()):
        print(f"  NOT RUN: this tree is {'not at ' + full[:12] if head != full else 'not clean'}; "
              "run it in a clean tree at that commit, so the run is a baseline")
        return 2
    # whole FILES: a node-id run is partial and could only ever vouch for its reds (`whole_files`)
    files = sorted({n.split("::", 1)[0] for n in want})
    with PL.by_file(files) as sel:             # F241 / CL-899: by file, any selection size
        argv = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE", *sel]
        return subprocess.run(argv, cwd=str(REPO), env=git_env.scrubbed()).returncode


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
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
    bl = sub.add_parser("baseline")
    bl.add_argument("--commit", default="HEAD")
    bl.add_argument("nodes", nargs="+")
    bl.add_argument("--run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "baseline":
        return run_baseline(a.commit, a.nodes, run=a.run)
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
    with PL.by_file(r["tests"]) as sel:        # F241 / CL-899: by file, any selection size
        argv = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-n", str(a.n),
                "--dist", "worksteal", "-rfE", *sel]
        return subprocess.run(argv, cwd=str(REPO), env=git_env.scrubbed()).returncode


if __name__ == "__main__":
    raise SystemExit(main())
