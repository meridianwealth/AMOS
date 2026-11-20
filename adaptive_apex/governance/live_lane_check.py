r"""The LIVE-LANE tests of a selection, run BEFORE landing, on the bytes that will land — F234 / CL-837 (2026-11-20).

THE GAP, NAMED BEFORE THE BUILD (R3). A session builds in its own worktree
(ARCH-06 §28.F), and a worktree carries no link onto the live stores, so
`conftest.py` runs it in the hermetic lane and deselects, by name, every test
`tests/live_state_tests.json` declares. `tools/suite_time.py` `focused --run` and
`select --run` are what a builder runs before landing, and both ran there. A
live-state test in the builder's OWN selection was therefore dropped, the counts
read clean, and the first run to see it was the nightly promotion's live lane.
Measured (`research/R-CL837-live-lane-before-landing.md`): d6118f40 landed
`test_cost_coverage`'s registered-count pin red (CL-823) and 243d1fb3 landed the
CLAUDE.md audit red (CL-819); each node WAS in its builder's focused set, and 99
of the last 300 commits' focused sets hold at least one live-state node.

WHAT THIS DOES. Nothing new is built between the bytes and a verdict:
  1. `gate_copy.snapshot(tree)` — the tree's working state, tracked edits and
     untracked files, as one unreferenced commit on its HEAD (no ref moves);
  2. `sealed_suite.run(live, commit, lanes=("live",), select=<the files>)` — the
     promotion's own live lane, limited to the selected files: an export of that
     commit whose `data/` and `artifacts/` are junctions onto the live tree, every
     store write refused, over a committed copy of the vault;
  3. on a red, the red files are read once more at the unchanged commit (the
     tree's HEAD when the tree is dirty, else the `base` the caller names), and
     each red is labelled `NEW` (passes or is absent there) or `CARRIED` (red
     there too). With nothing to compare against it is `UNATTRIBUTED`.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The row asks that a touched
live-lane test be run before landing. This also says whose a red is, so a peer's
carried red is not read as the builder's; it names a SKIP with its reason (a
live-state test that skips in the live lane checked nothing) and never counts it
as a pass; it reads INCOMPLETE, never green, when the lane did not finish or a
declared node did not run; and it runs on uncommitted bytes, so the reading is of
what will land and not of what last landed.

WHAT IT NEVER DOES. It writes no live store (the lane's store guard and write
fence refuse), moves no ref, records no verdict anywhere a close or a promotion
reads, and clears nothing: a label is a reading, and every red stays a red.

LIMITS, STATED. The live lane reads stores the loops are writing, so two runs can
differ (`sealed_suite`'s own limit); the comparison run is seconds later, not the
same instant. The selection is the caller's: a live-state test the selection does
not hold is not run here, and the nightly promotion's whole live lane stays the
backstop. Each run exports the commit (about a minute, measured in the note). A
run that is KILLED leaves its export in the temp folder with its junctions; they
are links, and `remove_work` never deletes through one.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Mapping, Optional

from adaptive_apex.governance import git_env
from adaptive_apex.governance import suite_lanes as LN

GREEN, RED, INCOMPLETE, NOTHING = "GREEN", "RED", "INCOMPLETE", "NOTHING TO RUN"
#: A red's label: what the same node read at the unchanged commit.
NEW, CARRIED, UNATTRIBUTED = "RED WITH THIS CHANGE", "RED BEFORE THIS CHANGE TOO", "UNATTRIBUTED"
_REDS = ("failed", "error")
WORK_PREFIX = "amos-live-lane-"
#: Above this many selected files the lane runs in a pool. Chosen a priori: one process
#: starts in about 2 s (measured, the note), and a pool's start-up costs more than that
#: for a handful of files. Not in a decision path.
POOL_ABOVE_FILES = 8
POOL_WORKERS = 8


def _posix(p) -> str:
    return str(p).replace("\\", "/")


def files_of(tests: Iterable[str]) -> List[str]:
    return sorted({_posix(t).split("::", 1)[0] for t in tests})


def live_nodes(tests: Iterable[str], manifest: Mapping[str, dict]) -> List[str]:
    """The declared live-state node ids in the FILES `tests` names. The file is the
    unit, as it is for the selector (`test_select`'s LIMITS)."""
    fs = set(files_of(tests))
    return sorted(k for k in manifest if k.split("::", 1)[0] in fs)


def _head(tree) -> str:
    return subprocess.run(["git", "-C", str(tree), "rev-parse", "--verify", "HEAD^{commit}"],
                          capture_output=True, text=True, env=git_env.scrubbed()).stdout.strip()


def _resolve(tree, commit: str) -> Optional[str]:
    r = subprocess.run(["git", "-C", str(tree), "rev-parse", "--verify", f"{commit}^{{commit}}"],
                       capture_output=True, text=True, env=git_env.scrubbed())
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def remove_work(work) -> Optional[str]:
    """Remove a work folder this module made. None when it is gone, else WHY it is not.
    Nothing is removed while any link is left under it: the sealed runner unlinks its
    junctions itself, and one it could not unlink reaches the live stores."""
    from adaptive_apex.governance import scratch
    from adaptive_apex.governance import worktrees as WT
    w = Path(work)
    if not w.exists():
        return None
    links = WT.links_in(w)
    if links:
        return f"{len(links)} link(s) left under {w}, first {links[0]}; nothing removed"
    left = scratch.remove_tree(w)
    return None if not left else f"{len(left)} path(s) left under {w}, first {left[0]}"


def _outcomes(lane: Mapping) -> Dict[str, dict]:
    """{node: {outcome, message}} for every node the lane kept."""
    kept = list((lane.get("report") or {}).get("kept_names") or [])
    bad = dict(lane.get("not_passed") or {})
    out = {n: {"outcome": "passed", "message": ""} for n in kept}
    out.update({n: dict(v) for n, v in bad.items()})
    return out


def _covered(declared: str, ran: Iterable[str]) -> bool:
    return any(n == declared or n.split("[", 1)[0] == declared for n in ran)


def run(tree, tests: Iterable[str], *, base: Optional[str] = None, live=None, work=None,
        workers: Optional[int] = None, timeout: Optional[float] = 1800.0, keep: bool = False,
        manifest: Optional[Mapping[str, dict]] = None,
        sealed: Optional[Callable[..., dict]] = None, snapshot: Optional[Callable] = None,
        head: Optional[Callable] = None, resolve: Optional[Callable] = None,
        cleanup: Optional[Callable] = None) -> dict:
    """Run the live-state tests in the files `tests` names, on a snapshot of `tree`.

    Returns {verdict, commit, head, against, nodes, counts, outcomes, red, skipped,
    not_run, seconds, work, left}. `sealed`, `snapshot`, `head`, `resolve` and `cleanup`
    are the seams a test stands in for; the defaults are the estate's own."""
    tree = Path(tree)
    manifest = LN.load(tree) if manifest is None else manifest
    nodes = live_nodes(tests, manifest)
    rec: Dict[str, object] = {"verdict": NOTHING, "nodes": nodes, "commit": None, "head": None, "against": None,
                              "counts": {}, "outcomes": {}, "red": {}, "skipped": {}, "not_run": [],
                              "seconds": 0.0, "work": None, "left": None}
    if not nodes:
        return rec
    if sealed is None:
        from adaptive_apex.governance import sealed_suite as SS
        sealed = SS.run
    if snapshot is None:
        from adaptive_apex.governance import gate_copy as GC
        snapshot = GC.snapshot
    if live is None:
        from adaptive_apex.governance import live_root as LR
        live = LR.live_root(tree)
    head_ = (head or _head)(tree)
    commit = snapshot(tree)
    files = files_of(nodes)
    made = work is None
    work = Path(work) if work is not None else Path(tempfile.mkdtemp(prefix=WORK_PREFIX))
    w = workers if workers is not None else (POOL_WORKERS if len(files) > POOL_ABOVE_FILES else 1)
    rec.update(commit=commit, head=head_, work=str(work))
    try:
        first = sealed(live, commit, work=work / "change", lanes=(LN.LIVE,), workers=w, select=files,
                       timeout=timeout, keep=keep)
        lane = (first.get("lanes") or {}).get(LN.LIVE) or {}
        rec["seconds"] = float((lane.get("run") or {}).get("seconds") or 0.0)
        if lane.get("status") != "RAN":
            rec["verdict"] = INCOMPLETE
            rec["tail"] = str((lane.get("run") or {}).get("tail") or "")[-1500:]
            return rec
        oc = _outcomes(lane)
        rec["outcomes"] = oc
        rec["counts"] = {k: sum(1 for v in oc.values() if v["outcome"] == k)
                         for k in ("passed", "failed", "error", "skipped")}
        rec["counts"]["collected"] = len(oc)
        rec["skipped"] = {n: v["message"] for n, v in sorted(oc.items()) if v["outcome"] == "skipped"}
        rec["not_run"] = [n for n in nodes if not _covered(n, oc)]
        reds = {n: v for n, v in sorted(oc.items()) if v["outcome"] in _REDS}
        if reds:
            against = head_ if commit != head_ else ((resolve or _resolve)(tree, base) if base else None)
            if against == commit:
                against = None
            there: Optional[Dict[str, dict]] = None
            if against:
                second = sealed(live, against, work=work / "before", lanes=(LN.LIVE,), workers=1,
                                select=files_of(reds), timeout=timeout, keep=keep)
                lane2 = (second.get("lanes") or {}).get(LN.LIVE) or {}
                if lane2.get("status") == "RAN":
                    there = _outcomes(lane2)
                    rec["against"] = against
            for n, v in reds.items():
                if there is None:
                    label, was = UNATTRIBUTED, None
                else:
                    was = (there.get(n) or {}).get("outcome")
                    label = CARRIED if was in _REDS else NEW
                rec["red"][n] = {"outcome": v["outcome"], "message": v["message"], "label": label, "before": was}
        rec["verdict"] = RED if reds else (INCOMPLETE if rec["not_run"] or not oc else GREEN)
        return rec
    finally:
        if not keep and (made or cleanup is not None):
            rec["left"] = (cleanup or remove_work)(work)
