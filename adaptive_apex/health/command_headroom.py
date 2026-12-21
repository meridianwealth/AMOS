"""F120 / CL-1476 — a run-room command's duration, read against its own limit, before the limit is the first warning.

THE GAP, NAMED BEFORE THE BUILD (R3). `runtime/command_executor.py` runs each COMMAND_MAP runner under its
`timeout_s` and writes the run's `dur_s` beside it, and nothing compared the two. CMD-006 (Export the pack) got 120 s
when its emit took about 3 s (2026-09-19). On 2026-12-21 `build_l` took 61.3 s alone and one live emit took about
141 s. The run store holds two timed runs in three months, because the button is almost never pressed. So the first
anyone would learn of the overrun is a failed export, or, as with CL-1342, a red on someone else's close.

WHAT IT READS (research/R-CL1476-command-headroom.md, R-CL1476-1, PROVISIONAL):
  * THE EMIT, ALL DAY. Every standing emitter runs `render_l`, which is the work CMD-006 runs as a child.
    L.json's `meta.emitted_at` is stamped at the START of `build_l`, and the file's mtime is its replace, so the
    difference is that emit's wall time. `sample_emit` (one health-watcher cycle, five minutes) records each new
    seq ONCE, with the release the standing loops run: a sample means nothing without the code that produced it.
  * EVERY RUNNER, from the run store: each terminal run's `dur_s` against its own `timeout_s`, and any run the
    executor filed as timed out.

THE LINE, `WARN_FRACTION`: a third of the limit. Basis: ledger addendum 984 ruled "each budget is THREE times its
recorded measurement" for release-gate budgets. Read backwards, a measurement past a third of its limit has less
than the ruled margin. Extending it from gate budgets to run-room limits is the provisional half of R-CL1476-1.
No external source sets a fraction (the note's section 2). The WORST sample is graded, not the median: the button
meets whatever load is current.

THE RECEIPT, `HC.command.headroom`:
  * RED when a graded worst reaches its limit, or a run timed out;
  * AMBER when a graded worst is past a third of its limit;
  * GREEN otherwise;
  * SKIPPED (UNMEASURED) with nothing to grade.
Born in SHADOW (H68). It files and never pages: a duration is a cause, not a symptom (SRE ch. 6), and the button's
own failure is filed loudly already.

WHAT IT DOES NOT DO. It does not cure the emit's growth, which is a separate cure. It does not see an emitter that
never emits. A run timed out in the run store reads RED until the store forgets it: runs carry no release. A sample
under a release other than the current one is listed and never graded.
"""
from __future__ import annotations

import json
import os
import time
from typing import Dict, Iterable, List, Optional, Tuple

from .ledger import CheckReceipt

QUESTION = "HC.command.headroom"
COMPONENT = (50, "Harness itself")
#: a third of the limit: addendum 984's 3x budget rule read backwards, extended to run-room limits (R-CL1476-1,
#: PROVISIONAL, research/R-CL1476-command-headroom.md section 3)
WARN_FRACTION = 1 / 3
#: under a SUBFOLDER of data/health, so the store-liveness census (top level only) learns no cadence from it
STORE_REL = os.path.join("data", "health", "command_headroom", "emit_times.jsonl")
EMIT_CMD = "CMD-006"
TIMED_OUT = "timed out after"


def emit_wall(meta: dict, mtime: float) -> Optional[float]:
    """mtime minus `meta.emitted_at` (local time, as `build_l` writes it). None when either is missing or the
    difference is negative."""
    try:
        at = meta.get("emitted_at") if isinstance(meta, dict) else None
        if not at or mtime is None:
            return None
        wall = round(float(mtime) - time.mktime(time.strptime(str(at), "%Y-%m-%dT%H:%M:%S")), 3)
        return wall if wall >= 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def _rows(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip().strip("\x00")
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue                                  # a torn row is skipped, never graded
            if isinstance(row, dict):
                out.append(row)
    return out


def current_release(live: str) -> Optional[dict]:
    """{release_id, commit} of the release the standing loops run, from `releases/current/RELEASE.json` beside the
    live tree; None when there is none."""
    try:
        from adaptive_apex.governance.live_root import current_release as _cur
        d = _cur(live)
        if d is None:
            return None
        with open(os.path.join(str(d), "RELEASE.json"), encoding="utf-8") as fh:
            rel = json.load(fh)
        return {"release_id": rel.get("release_id"), "commit": rel.get("commit")}
    except Exception:                                      # noqa: BLE001 - no release is said, never raised
        return None


def sample_emit(live: str, charter_root: str, observed_at: str, *, release: Optional[dict] = None) -> bool:
    """One watcher cycle's act: record the last emit's wall time, once per seq. True on an append. Never raises."""
    try:
        lp = os.path.join(charter_root, "state", "L.json")
        if not os.path.exists(lp):
            return False
        mtime = os.path.getmtime(lp)
        with open(lp, encoding="utf-8") as fh:
            meta = json.load(fh).get("meta")
        if not isinstance(meta, dict) or meta.get("seq") is None:
            return False
        wall = emit_wall(meta, mtime)
        if wall is None:
            return False
        store = os.path.join(live, STORE_REL)
        if any(r.get("seq") == meta["seq"] and r.get("emitted_at") == meta.get("emitted_at") for r in _rows(store)):
            return False
        rel = release if release is not None else (current_release(live) or {})
        row = {"seq": meta["seq"], "emitted_at": meta.get("emitted_at"),
               "written_at": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(mtime)), "wall_s": wall,
               "release_id": rel.get("release_id"), "commit": rel.get("commit"), "observed_at": observed_at}
        os.makedirs(os.path.dirname(store), exist_ok=True)
        from adaptive_apex.governance.locked_append import open_append
        with open_append(store, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
            fh.flush()
        return True
    except Exception:                                      # noqa: BLE001 - the watcher's own work comes first
        return False


def _limit(v) -> Optional[float]:
    lim = getattr(v, "timeout_s", v)
    try:
        lim = float(lim)
    except (TypeError, ValueError):
        return None
    return lim if lim > 0 else None


def grade(samples: Iterable[dict], runs: Iterable[dict], command_map: Dict[str, object],
          release_id: Optional[str]) -> Tuple[str, str, List[dict]]:
    """PURE. (outcome, line, rows): the worst emit under `release_id` for CMD-006, and the worst terminal run per
    runner, each against its own limit. `command_map` maps a command to a Runner or to its limit in seconds."""
    samples, runs = list(samples), list(runs)
    limits = {k: _limit(v) for k, v in command_map.items()}
    rows: List[dict] = []
    for s in samples:
        rows.append({"cmd": EMIT_CMD, "source": "emit", "seq": s.get("seq"), "wall_s": s.get("wall_s"),
                     "release_id": s.get("release_id"), "graded": s.get("release_id") == release_id})
    graded: List[Tuple[str, str, float, int, float]] = []          # (cmd, source, worst, n, limit)
    w = [s["wall_s"] for s in samples if s.get("release_id") == release_id and s.get("wall_s") is not None]
    if w and limits.get(EMIT_CMD):
        graded.append((EMIT_CMD, f"emit under {release_id}", max(w), len(w), limits[EMIT_CMD]))
    timeouts = []
    for cmd, lim in limits.items():
        mine = [r for r in runs if r.get("cmd") == cmd]
        timeouts += [cmd for r in mine if str(r.get("detail") or "").startswith(TIMED_OUT)]
        d = [r["dur_s"] for r in mine if r.get("dur_s") is not None]
        if d and lim:
            graded.append((cmd, "runs", max(d), len(d), lim))
    parts = [f"{cmd} {src}: worst {x:g} s of {lim:g} s (N={n}, line {lim * WARN_FRACTION:.1f} s, "
             f"margin {lim - x:+.1f} s)" for cmd, src, x, n, lim in graded]
    parts += [f"{cmd}: a run TIMED OUT" for cmd in sorted(set(timeouts))]
    skipped = [r for r in rows if not r["graded"]]
    if skipped:
        parts.append(f"{len(skipped)} emit sample(s) under another release listed, not graded")
    if not graded and not timeouts:
        return "SKIPPED", "UNMEASURED: no emit sample under the current release and no timed run", rows
    if timeouts or any(x >= lim for _, _, x, _, lim in graded):
        outcome = "RED"
    elif any(x > lim * WARN_FRACTION for _, _, x, _, lim in graded):
        outcome = "AMBER"
    else:
        outcome = "GREEN"
    return outcome, "; ".join(parts), rows


def _receipt(run_on: str, outcome: str, note: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def headroom_receipt(run_on: str, live: str = ".", shadow: bool = False, *, release_id: Optional[str] = None,
                     runs: Optional[List[dict]] = None, command_map: Optional[dict] = None
                     ) -> Tuple[CheckReceipt, str]:
    """The nightly's receipt and its report line. Never raises."""
    store = os.path.join(live, STORE_REL)
    note = f"samples {store}; run store data/runs/runs.jsonl; line {WARN_FRACTION:.3f} of each limit"
    try:
        if command_map is None:
            from adaptive_apex.runtime.command_executor import COMMAND_MAP as command_map
        if release_id is None:
            release_id = (current_release(live) or {}).get("release_id")
        if runs is None:
            runs = [r for r in _rows(os.path.join(live, "data", "runs", "runs.jsonl")) if "dur_s" in r]
        outcome, line, _ = grade(_rows(store), runs, command_map, release_id)
    except Exception as exc:                               # noqa: BLE001 - a question never takes the nightly down
        line = f"unreadable: {type(exc).__name__}: {str(exc)[:200]}"
        return _receipt(run_on, "ERROR", note, line), line
    detail = line
    if shadow and outcome in ("AMBER", "RED"):
        outcome, detail = "SKIPPED", (f"SHADOW — not adopted by the detector gate, so not raised; it would read "
                                      f"{outcome}: {line}")
    return _receipt(run_on, outcome, note, detail), line
