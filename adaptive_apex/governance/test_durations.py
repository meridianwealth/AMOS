"""Per-test timing, written by every pytest controller session (F139 / CL-554).

THE GAP. Nothing stored how long a test took: `sealed_suite._pytest` keeps a
run's `seconds`, `promotion.gate_record` keeps status and counts, and every run
passes `-p no:cacheprovider`, so which tests are slow could not be read, and the
next round of cuts could not be measured (research/R-SUITE-TIME-modular-tests-one-runner.md
§1, §6). One row per session goes beside `data/governance/repo_watch.jsonl`.

THE ROW. A per-FILE rollup of every test (count and seconds), and each test at
or above `SLOW_S` by node id. A test's time is its setup, call and teardown
summed BY NODE ID, because xdist delivers those reports interleaved across
workers, so order means nothing (pytest's own junitxml fix for issue #1064 takes
the same route). `SLOW_S` is chosen a priori: a full run would otherwise write
11,000 ids a session, and a test under a second is not the next cut.

**LIMITS.** The times are wall time under whatever load the machine had, so a
row compares with a row of the same `workers` on a quiet machine, never across
loads. A test under `SLOW_S` is visible only through its file's total. It never
raises: a recorder must not break the run it records.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional

RECORD_REL = "data/governance/test_durations.jsonl"
#: Chosen a priori (see the docstring): the threshold for keeping a node id.
SLOW_S = 1.0


def record_path(live=None) -> Path:
    from adaptive_apex.governance import git_env
    return Path(live if live is not None else git_env.live_repo()) / RECORD_REL


#: F140 / CL-706 part 3 (2026-11-16, session A9): THE PER-COMMIT BASELINE. Ruled under addendum 1184
#: ("RECOMMENDATION TAKEN", its (3)); research/R-CL706-per-commit-baseline.md. The row also keeps which
#: tests FAILED, whether the tree WAS its commit (`clean`) and whether the session ran whole files
#: (`whole_files`), so `baseline_at` can say "at commit C, test X was red in k of n clean runs" without
#: running it again. It never changes a verdict: the close does not read it, and only an exact-node fault
#: row excuses a red (R-F91-7).
#: Chosen a priori: a run with more failures than this is broken wholesale and answers nothing per test;
#: the row then says how many and that the list was cut.
FAILED_CAP = 500
#: The live-store junctions (`release.JUNCTIONS`), whose files are not the commit's code, and the lock
#: files the estate's writers leave beside any record.
_NOT_CODE_DIRS = ("data/", "artifacts/")
_NOT_CODE_SUFFIXES = (".lock", ".rwlock")
RED, NOT_RED, UNKNOWN, UNRECORDED = "RED", "NOT_RED", "UNKNOWN", "UNRECORDED"


class Collector:
    """Seconds by node id, from pytest's phase reports in any order; and the ids that failed."""

    def __init__(self) -> None:
        self.seconds: Dict[str, float] = {}
        self.failed: set = set()

    def add(self, nodeid: str, duration, failed: bool = False) -> None:
        self.seconds[nodeid] = self.seconds.get(nodeid, 0.0) + float(duration or 0.0)
        if failed:                       # any phase: a setup error or a teardown failure is a red too
            self.failed.add(nodeid)

    def row(self, *, t: float, wall_s: Optional[float], commit: Optional[str],
            workers, lane: Optional[str], slow_s: float = SLOW_S,
            clean: Optional[bool] = None, whole_files: Optional[bool] = None,
            failed_cap: int = FAILED_CAP) -> dict:
        files: Dict[str, dict] = {}
        slow: Dict[str, float] = {}
        for nid, s in sorted(self.seconds.items()):
            f = files.setdefault(nid.split("::", 1)[0], {"n": 0, "s": 0.0})
            f["n"] += 1
            f["s"] = round(f["s"] + s, 3)
            if s >= slow_s:
                slow[nid] = round(s, 3)
        return {"t": t, "commit": commit, "workers": workers, "lane": lane,
                "wall_s": None if wall_s is None else round(wall_s, 1),
                "tests": len(self.seconds),
                "total_s": round(sum(self.seconds.values()), 1),
                "files": files, "slow": slow, "slow_s": slow_s,
                "failed": sorted(self.failed)[:failed_cap], "failed_n": len(self.failed),
                "failed_cut": len(self.failed) > failed_cap,
                "clean": clean, "whole_files": whole_files}


def write(row: dict, path=None) -> bool:
    """Append one row. Never raises; False says it did not land."""
    try:
        from adaptive_apex.governance import locked_append
        p = Path(path) if path is not None else record_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        locked_append.append_line(p, json.dumps(row, sort_keys=True))
        return True
    except Exception:                                   # noqa: BLE001
        return False


def read(path=None) -> List[dict]:
    p = Path(path) if path is not None else record_path()
    if not p.is_file():
        return []
    out = []
    with p.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict):
                out.append(r)
    return out


def head_commit(run: Optional[Callable] = None) -> Optional[str]:
    """The tree's HEAD through the estate's git environment, or None."""
    import subprocess
    try:
        from adaptive_apex.governance import git_env
        r = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                           env=git_env.scrubbed())
        return r.stdout.strip() or None
    except Exception:                                   # noqa: BLE001
        return None


def tree_clean(porcelain: Optional[Iterable[str]]) -> bool:
    """Pure: is a tree exactly its commit, read from `git status --porcelain` lines? Entries under the
    live-store junctions and lock files do not count; any other entry, tracked or untracked, does. None
    (git could not answer) is never clean: a missing record costs less than a wrong one."""
    if porcelain is None:
        return False
    for ln in porcelain:
        p = ln[3:].strip().strip('"').replace("\\", "/") if len(ln) > 3 else ""
        if " -> " in p:
            p = p.split(" -> ", 1)[1]
        if not p or p.startswith(_NOT_CODE_DIRS) or p.endswith(_NOT_CODE_SUFFIXES):
            continue
        return False
    return True


def porcelain_now(run: Optional[Callable] = None) -> Optional[List[str]]:
    """This tree's `git status --porcelain` lines, or None. Never raises."""
    import subprocess
    try:
        from adaptive_apex.governance import git_env
        r = (run or subprocess.run)(["git", "status", "--porcelain", "--untracked-files=all"],
                                    capture_output=True, text=True, env=git_env.scrubbed())
        return None if r.returncode != 0 else [x for x in r.stdout.splitlines() if x.strip()]
    except Exception:                                   # noqa: BLE001
        return None


def whole_files(args: Iterable[str], *, keyword: Optional[str] = None, markexpr: Optional[str] = None,
                deselect: Optional[Iterable[str]] = None, lf: bool = False) -> bool:
    """Pure: did the session run whole files? Node ids, `-k`, `-m`, `--deselect` and `--lf` each
    select part of a file, and then a test absent from the failures may simply not have run."""
    if keyword or markexpr or lf or list(deselect or []):
        return False
    return not any("::" in str(a) for a in args)


def baseline_at(rows: Iterable[dict], commit: str, nodes: Iterable[str]) -> Dict[str, dict]:
    """Pure: each node's reading at `commit` from the CLEAN rows of that exact commit.

      RED         listed failed in k of the n clean rows that ran its file (k >= 1)
      NOT_RED     its file ran in whole-file clean rows and it failed in none of them
      UNKNOWN     clean rows exist at the commit, but none can vouch for it (its file did not run, the
                  run was partial, or the failure list was cut)
      UNRECORDED  no clean row of this commit exists (rows before CL-706 carry no `clean`)

    A red is reported as k of n, never as one verdict: a recorded red can be a flake (Luo et al. 2014)."""
    mine = [r for r in rows if r.get("commit") == commit and r.get("clean") is True]
    out: Dict[str, dict] = {}
    for n in nodes:
        f = n.split("::", 1)[0]
        red, vouch, times = 0, 0, []
        for r in mine:
            listed = n in set(r.get("failed") or [])
            if listed:
                red += 1
                vouch += 1
                times.append(r.get("t"))
            elif f in (r.get("files") or {}) and r.get("whole_files") is True and not r.get("failed_cut"):
                vouch += 1
                times.append(r.get("t"))
        verdict = (UNRECORDED if not mine else RED if red else NOT_RED if vouch else UNKNOWN)
        out[n] = {"verdict": verdict, "red": red, "of": vouch, "clean_rows": len(mine), "t": times}
    return out


def slowest(rows: Iterable[dict], n: int = 25, *, by_file: bool = False) -> List[dict]:
    """The newest reading per test (or file), slowest first."""
    newest: Dict[str, dict] = {}
    for r in rows:
        if by_file:
            for k, v in (r.get("files") or {}).items():
                newest[k] = {"id": k, "s": v.get("s"), "n": v.get("n"), "workers": r.get("workers")}
        else:
            for k, s in (r.get("slow") or {}).items():
                newest[k] = {"id": k, "s": s, "workers": r.get("workers")}
    return sorted(newest.values(), key=lambda x: -(x["s"] or 0.0))[:n]
