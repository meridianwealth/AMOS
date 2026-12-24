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

*(Dated addition, 2026-11-20, F234 / CL-837, session A12:)* a session's worktree runs the HERMETIC lane, so
`focused --run` and `select --run` there deselected, by name, every live-state test in their own selection
(`tests/live_state_tests.json`) and printed counts that read clean; two such pins landed red (CL-823, CL-819).
Both verbs now read what their run's lane dropped from the run's own lane report and run exactly those, read-only,
in the sealed live lane on a snapshot of this tree (`adaptive_apex/governance/live_lane_check.py`), printing a
second count labelled `live lane`. A red is read once more at the unchanged commit and labelled as this change's
or as carried. `--no-live` declines the leg and names every node it did not run. Without `--run` the list names
the live-state nodes of the set. Research: research/R-CL837-live-lane-before-landing.md.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import live_lane_check as LLC  # noqa: E402
from adaptive_apex.governance import pytest_launch as PL  # noqa: E402
from adaptive_apex.governance import suite_lanes as LN  # noqa: E402
from adaptive_apex.governance import test_durations as TD  # noqa: E402
from adaptive_apex.governance import test_select as TS  # noqa: E402


def changed_since(base: str, head: str) -> list:
    r = subprocess.run(["git", "diff", "--name-only", base, head], cwd=str(REPO), capture_output=True,
                       text=True, env=git_env.scrubbed())
    if r.returncode != 0:
        raise SystemExit(f"git diff failed: {r.stderr.strip()}")
    return [x for x in r.stdout.splitlines() if x.strip()]


FOCUSED_LABEL = "focused"
LIVE_LABEL = "live lane"
#: The variable the conftest writes its lane report to (`sealed_suite.LANE_REPORT_ENV`).
LANE_REPORT_ENV = "AMOS_SUITE_LANE_REPORT"


# ------------------------------------------------------------ F234 / CL-837: the live-lane leg
def dropped_live(report_path, manifest):
    """The live-state node ids this run's LANE deselected, from the conftest's own lane report
    (`suite_lanes.write_report`). None when the run wrote no readable report: unknown, never "none"."""
    import json
    try:
        rep = json.loads(Path(report_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(rep, dict):
        return None
    return [n for n in (rep.get("deselected_names") or []) if LN.lane_of(str(n), manifest) == LN.LIVE]


def owed_live(dropped, tests, manifest) -> list:
    """What the live leg owes: what the run's lane dropped; where that is unknown, every declared
    live-state node of the selection, because an unread report must not read as nothing dropped."""
    return LLC.live_nodes(tests, manifest) if dropped is None else sorted(dropped)


def hermetic_rc(rc: int, dropped) -> int:
    """pytest exits 5 when it ran no test. That is this run's lane at work, not a failure, when the
    lane dropped live-state tests which the live leg then runs (F155 / CL-648's reading, for a builder)."""
    return 0 if (rc == 5 and dropped) else rc


def run_selection(tests, n: int):
    """One pytest run of `tests` in this tree's lane, by file; returns (exit, the live-state nodes
    its lane dropped, or None when unknown)."""
    import tempfile
    manifest = LN.load(REPO)
    with tempfile.TemporaryDirectory(prefix="amos_suite_time_lane_") as d, PL.by_file(tests) as sel:
        report = Path(d) / "lane.json"
        argv = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-n", str(n),
                "--dist", "worksteal", "-rfE", *sel]             # F241 / CL-899: by file, any selection size
        env = git_env.scrubbed()
        env[LANE_REPORT_ENV] = str(report)
        rc = subprocess.run(argv, cwd=str(REPO), env=env).returncode
        return rc, dropped_live(report, manifest)


def _live_run(tests, base):
    return LLC.run(REPO, tests, base=base)


def live_leg(nodes, *, base, no_live: bool, run=_live_run) -> int:
    """Run the live-state `nodes` a selection's lane dropped, in the sealed live lane, and print the
    counts labelled `live lane`. Returns 0 only when every one ran and none is red."""
    nodes = sorted(nodes)
    if not nodes:
        return 0
    if no_live:
        print(f"{LIVE_LABEL}: NOT RUN (--no-live): {len(nodes)} live-state test(s) of this set were deselected "
              "by this tree's lane and run nowhere before landing; name them in the hand-off as not run:")
        for x in nodes:
            print("  " + x)
        return 0
    print(f"{LIVE_LABEL}: {len(nodes)} live-state test(s) of this set were deselected by this tree's lane; running "
          "them read-only in the sealed live lane on a snapshot of this tree (about a minute to export)", flush=True)
    r = run(nodes, base)
    c = r.get("counts") or {}
    if r["verdict"] == LLC.INCOMPLETE and not c:
        print(f"{LIVE_LABEL}: INCOMPLETE, the lane did not finish; nothing here is a pass")
        if r.get("tail"):
            print(r["tail"])
        return 2
    extra = "".join(f", {c.get(k, 0)} {k}" for k in ("failed", "error", "skipped") if c.get(k))
    print(f"{LIVE_LABEL}: {c.get('collected', 0)} collected, {c.get('passed', 0)} passed{extra} "
          f"(sealed, read-only, snapshot {str(r.get('commit'))[:12]}, {r.get('seconds')} s)")
    for x, why in (r.get("skipped") or {}).items():
        print(f"  SKIPPED, so it checked nothing: {x}: {why}")
    for x in r.get("not_run") or []:
        print(f"  NOT RUN though declared live-state: {x}")
    against = str(r.get("against") or "")[:12]
    for x, v in (r.get("red") or {}).items():
        where = f" (at {against}: {v.get('before') or 'not there'})" if against else " (nothing to compare with)"
        print(f"  {v['label']}{where}: {x}: {v['message']}")
    if r.get("left"):
        print(f"  work folder NOT removed: {r['left']}")
    print(f"report these as \"{LIVE_LABEL}: N collected, M passed\", beside the other count, never inside it")
    return 0 if r["verdict"] == LLC.GREEN else (3 if r["verdict"] == LLC.RED else 2)


#: F140 / CL-706 follow-up (RULED by Hussain, "okay approve as recommended", ledger 24e394f9): the tests that
#: read EVERYTHING a standing loop reaches. They are added whenever a changed path is in some loop's reach,
#: because no import edge and no folder scan selects them for the file that slips a reader into the loops
#: (research/R-CL706-scanners-or-loop-census.md: --scanners selected test_cl544 for none of three slips).
LOOP_CENSUS = ("tests/test_cl544_nul_tail_readers.py", "tests/test_f98_store_writes.py",
               "tests/test_cl731_loop_reach.py")


#: F140 / CL-1091 (session A12, 2026-12-05): the ESTATE-WIDE store-write censuses, each with the census's OWN
#: file walk ("module:function", called with the repo root). A census here is added to the focused set whenever
#: its walk reads a changed path. The loop censuses above read `daemon_manager.LOOPS` only, so a bare append in a
#: file outside every loop (867cf91e, scripts/run_health_checker.py) was selected by nothing and turned HEAD red.
#: The trigger is the census's own walk, not a folder list, so it cannot drift from what the census reads.
STORE_CENSUS = {"tests/test_f200_append_census.py": "adaptive_apex.governance.append_census:files"}


def _walker(spec: str):
    import importlib
    mod, _, fn = spec.partition(":")
    return getattr(importlib.import_module(mod), fn)


def store_census_hits(paths, root=REPO) -> dict:
    """{census test: [the changed paths its own walk reads]}, for the censuses in STORE_CENSUS whose test exists."""
    paths = sorted({str(p).replace("\\", "/") for p in paths})
    out = {}
    for test, spec in STORE_CENSUS.items():
        if not (Path(root) / test).is_file():
            continue
        walked = set(_walker(spec)(Path(root)))
        hit = [p for p in paths if p in walked]
        if hit:
            out[test] = hit
    return out


#: F140 / CL-1390 (session A7, 2026-12-24, research/R-CL1390-decline-tripwire-in-focused.md): the tests whose
#: own walk is a CAPABILITY SURFACE ("module:function", called with the repo root), added to the focused set
#: when a changed path is on that surface or, for a deletion, in a folder the walk reads. The decline tripwire
#: fires on any module arriving in or leaving `runtime/`, `execution/` or `data_vendors/`; it was reached only
#: by `--scanners` (off by default), so arrivals landed green and red-ed peers' closes (CL-904, CL-1380,
#: CL-1599). Kept apart from STORE_CENSUS so CL-1091's census and its gate read exactly what they read.
SURFACE_CENSUS = {"tests/test_decline_staleness.py": "adaptive_apex.scenarios.decline_staleness:surface_paths"}


def surface_census_hits(paths, root=REPO) -> dict:
    """{surface test: [the changed paths on its surface]}, for the tests in SURFACE_CENSUS that exist. A path
    not on disk (a deletion) hits when the walk reads another file of the same suffix in its folder."""
    paths = sorted({str(p).replace("\\", "/") for p in paths})
    out = {}
    for test, spec in SURFACE_CENSUS.items():
        if not (Path(root) / test).is_file():
            continue
        walked = set(_walker(spec)(Path(root)))
        folders = {(w.rpartition("/")[0], Path(w).suffix) for w in walked}
        hit = [p for p in paths if p in walked or (not (Path(root) / p).exists()
                                                    and (p.rpartition("/")[0], Path(p).suffix) in folders
                                                    and Path(p).name != "__init__.py")]
        if hit:
            out[test] = hit
    return out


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
    census (`LOOP_CENSUS`) when a changed path is in a standing loop's reach, each estate-wide store-write census
    (`STORE_CENSUS`, CL-1091) whose own file walk reads a changed path, each surface tripwire
    (`SURFACE_CENSUS`, CL-1390) whose own walk a changed path is on, and with `scanners` the tests
    that scan a changed file's folder. Paths that do not exist (a deletion) are still read for the tests that
    name them. `reach` is the loops' reach; None measures it."""
    paths = [str(p).replace("\\", "/") for p in paths]
    tests = set(TS.direct(paths, TS.index_for(str(root))))
    tests |= {p for p in paths if p.startswith("tests/") and p.endswith(".py") and (Path(root) / p).is_file()}
    reach = loop_reach_files(root) if reach is None else set(reach)
    in_reach = sorted(p for p in paths if p in reach)
    if in_reach:
        tests |= {t for t in LOOP_CENSUS if (Path(root) / t).is_file()}
    store = store_census_hits(paths, root)      # CL-1091: the estate-wide censuses whose own walk reads a path
    tests |= set(store)
    surface = surface_census_hits(paths, root)  # CL-1390: the tests whose own walk is a capability surface
    tests |= set(surface)
    scan = []
    if scanners:
        from adaptive_apex.governance import test_scanners as TSC
        scan = sorted(set(TSC.scanners(paths, str(root))) - tests)
        tests |= set(scan)
    return {"label": FOCUSED_LABEL, "version": TS.VERSION, "changed": sorted(paths),
            "tests": sorted(tests), "scanners": scan, "loop_census": in_reach, "store_census": store,
            "surface_census": surface,
            # F234 / CL-837: the declared live-state nodes of the set, which a worktree's lane deselects
            "live": LLC.live_nodes(tests, LN.load(root))}


def _name_live(live) -> None:
    if live:
        print(f"  {len(live)} live-state test(s) in this set ({LN.MANIFEST.as_posix()}): a worktree's lane deselects "
              "them, and --run runs them read-only in the sealed live lane (F234 / CL-837)")


def run_focused(paths, *, scanners: bool, run: bool, n: int, base=None, no_live: bool = False) -> int:
    r = focused(paths, scanners=scanners)
    print(f"{r['label']} ({r['version']} direct{', with scanners' if scanners else ''}): "
          f"{len(r['tests'])} test file(s) for {len(r['changed'])} changed path(s)")
    if r["loop_census"]:
        print(f"  loop census added (CL-706, 24e394f9): {', '.join(r['loop_census'])} in a standing loop's reach")
    for t, hit in r["store_census"].items():
        print(f"  store-write census added (CL-1091): {t}, whose own walk reads {', '.join(hit)}")
    for t, hit in r.get("surface_census", {}).items():
        print(f"  surface tripwire added (CL-1390): {t}, whose own walk covers {', '.join(hit)}")
    if not run:
        for t in r["tests"]:
            print("  " + t)
        _name_live(r["live"])
        return 0
    if not r["tests"]:
        print("  nothing to run")
        return 0
    rc, dropped = run_selection(r["tests"], n)
    print(f"the counts above are {r['label']}: report them as \"{r['label']}: N collected, M passed\", "
          "never as a closure set (FIX_DRILL.md, the dated rule of 2026-11-13)")
    owed = owed_live(dropped, r["tests"], LN.load(REPO))
    return max(hermetic_rc(rc, owed), live_leg(owed, base=base, no_live=no_live))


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
    for p_ in (s, f):
        p_.add_argument("--no-live", action="store_true",
                        help="F234 / CL-837: do not run the live-state tests this tree's lane deselects; name them")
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
        return run_focused(paths, scanners=a.scanners, run=a.run, n=a.n, base=a.base, no_live=a.no_live)
    r = TS.select(paths, REPO)
    print(f"{r['version']}: {len(r['tests'])} of {r['of']} test file(s) for {len(r['changed'])} changed path(s)")
    if r["whole_suite"]:
        print("  the whole suite, because of: " + ", ".join(r["whole_suite"]))
    if r["unreached"]:
        print("  no test reaches: " + ", ".join(r["unreached"]))
    manifest = LN.load(REPO)
    if not a.run:
        for t in r["tests"]:
            print("  " + t)
        _name_live(LLC.live_nodes(r["tests"], manifest))
        return 0
    if not r["tests"]:
        print("  nothing to run")
        return 0
    rc, dropped = run_selection(r["tests"], a.n)
    owed = owed_live(dropped, r["tests"], manifest)
    return max(hermetic_rc(rc, owed), live_leg(owed, base=a.base, no_live=a.no_live))


if __name__ == "__main__":
    raise SystemExit(main())
