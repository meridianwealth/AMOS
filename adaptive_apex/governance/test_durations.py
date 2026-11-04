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


class Collector:
    """Seconds by node id, from pytest's phase reports in any order."""

    def __init__(self) -> None:
        self.seconds: Dict[str, float] = {}

    def add(self, nodeid: str, duration) -> None:
        self.seconds[nodeid] = self.seconds.get(nodeid, 0.0) + float(duration or 0.0)

    def row(self, *, t: float, wall_s: Optional[float], commit: Optional[str],
            workers, lane: Optional[str], slow_s: float = SLOW_S) -> dict:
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
                "files": files, "slow": slow, "slow_s": slow_s}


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
