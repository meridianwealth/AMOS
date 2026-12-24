"""R-CL1468-3 step 4 (F118 / CL-1468, session A4): does the bar (O3 in rounds 1-2, O1 from round 3), J5 re-based on what the estate needs, stay quiet on the
healthy build and go red on both plants of the fix undone, on fresh repetitions on the busy machine?

Pre-registered in research/R-CL1468-3-j5-absolute-bar-four-steps.md section 4 (commit 42ea6eca), before this file
existed. A TRIAL BESIDE J5, never J5: scripts/mc_cl351_cache_pair_journal.py is imported, not edited, and decides
nothing here.

Arms, imported unedited, 15 s each: SHARED = mc_cl351_cache_pair_journal.arm_shared (the build);
P1 = kill_trial.arm_contend_journal(..., "defer") (the readers back to plain); P2 = the same arm, "in_place" (R-F98-2's
fallback). For the run only, durable_replace.write_texts and locked_append.pair_lock are wrapped to read each publish's
result code and latency (lock wait + write); nothing else is touched.

Round 3 (section 4c) scores O1: deferred 0, fell back 0, publishes >= 1, slowest publish <= 90 s. Rounds 1-2 scored
O3 on one arm in one repetition: deferred 0, fell back 0, publishes >= 1, slowest publish <= 90 s, and publishes >=
1.5 x max(1, P1's publishes in that repetition). Writes only with --record, through gate_report.write_record.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import random
import sys
import tempfile
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

R24 = {
    "red": ["P1, the readers back to plain (kill_trial.arm_contend_journal 'defer'): RED on the bar in every repetition",
            "P2, the in-place fallback (kill_trial.arm_contend_journal 'in_place'): RED on the bar in every repetition"],
    "green": ["SHARED, the build (mc_cl351_cache_pair_journal.arm_shared): QUIET on the bar in every repetition"],
    "same_path": ("all three arms publish the same 120,000-row cache pair under pair_lock through "
                  "durable_replace.write_texts, 15 s each, in one repetition; only the readers' open and if_refused "
                  "differ, and every arm is scored by the same bar from the same wrapped result codes"),
    "seeds": {"fixed": [1468], "fresh": "--seed N, any integer (reorders the arms in each repetition)"},
}
PREREG = ("e1057069 (research/R-CL1468-3-j5-absolute-bar-four-steps.md section 4c, O1; rounds 1-2 tested O3 under "
          "42ea6eca and 1ca5729a; the J5 file under test pinned at blob 294203ca)")
LAT_MAX_S = 90.0     # 900 s cross-asset cadence / 10, margin chosen a priori (section 3.1)
REL_MIN = None       # O1 (section 4c): no relative clause; O3's 1.5x misfired at 0.613x in round 2 (section 6)
BAR = "O1"
REPS = 30
SECS = 15.0
FIXED_SEED = 1468

from adaptive_apex.governance import locked_append as L  # noqa: E402
from adaptive_apex.runtime import durable_replace as D  # noqa: E402
from adaptive_apex.runtime import kill_trial as K  # noqa: E402
import mc_cl351_cache_pair_journal as G  # noqa: E402

_REAL_WT, _REAL_LOCK = D.write_texts, L.pair_lock
_tl = threading.local()
_pubs: list = []


def _timed_write(pairs, *a, **kw):
    t0 = time.perf_counter()
    r = _REAL_WT(pairs, *a, **kw)
    if kw.get("if_refused") is not None:      # the arms' writers; each arm's seeding write passes none
        _pubs.append((getattr(_tl, "wait", 0.0) + time.perf_counter() - t0, r))
    return r


@contextlib.contextmanager
def _timed_lock(path, *a, **kw):
    t0 = time.perf_counter()
    with _REAL_LOCK(path, *a, **kw):
        _tl.wait = time.perf_counter() - t0
        yield


def _arm_reading(pubs, busy):
    landed = [lat for lat, r in pubs if r != D.DEFERRED]
    return {"publishes": len(pubs), "deferred": sum(r == D.DEFERRED for _, r in pubs),
            "fell_back": sum(r == D.FELL_BACK_IN_PLACE for _, r in pubs),
            "slowest_s": round(max(landed), 4) if landed else None, "busy_share": busy}


def o3(arm: dict, ref_publishes: int) -> list:
    """The clauses of the bar (BAR) this arm MISSES (empty = QUIET)."""
    miss = []
    if arm["deferred"]:
        miss.append("deferred")
    if arm["fell_back"]:
        miss.append("fell_back")
    if arm["publishes"] < 1:
        miss.append("no_publish")
    if arm["slowest_s"] is None or arm["slowest_s"] > LAT_MAX_S:
        miss.append("slowest")
    if REL_MIN is not None and arm["publishes"] < REL_MIN * max(1, ref_publishes):
        miss.append("relative")
    return miss


def one_rep(seed, rep, ps):
    d = tempfile.mkdtemp(prefix="rcl1468-3-")
    arms = {"SHARED": lambda: G.arm_shared(d, SECS),
            "P1": lambda: K.arm_contend_journal(d, SECS, "defer"),
            "P2": lambda: K.arm_contend_journal(d, SECS, "in_place")}
    order = list(arms)
    random.Random(seed + rep).shuffle(order)
    out = {"rep": rep, "order": order}
    for name in order:
        _pubs.clear()
        if ps is not None:
            ps.cpu_percent(interval=None)
        arms[name]()
        busy = round(ps.cpu_percent(interval=None) / 100.0, 3) if ps is not None else None
        out[name] = _arm_reading(list(_pubs), busy)
    ref = out["P1"]["publishes"]
    for name in arms:
        out[name]["ratio"] = round(out[name]["publishes"] / max(1, ref), 3)
        out[name]["misses"] = o3(out[name], ref)
    out["at_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    return out


def decide(rows) -> dict:
    if any(r["P1"]["publishes"] == 0 for r in rows) or len(rows) != REPS:
        return {"verdict": "VOID", "why": "a repetition with no P1 publish, or the run short"}
    quiet = {a: sum(not r[a]["misses"] for r in rows) for a in ("SHARED", "P1", "P2")}
    holds = quiet["SHARED"] == REPS and quiet["P1"] == 0 and quiet["P2"] == 0
    rep = {}
    for a in ("SHARED", "P1", "P2"):
        ratios = sorted(r[a]["ratio"] for r in rows)
        slow = [r[a]["slowest_s"] for r in rows if r[a]["slowest_s"] is not None]
        rep[a] = {"quiet": quiet[a], "red": REPS - quiet[a], "ratio_min": ratios[0],
                  "ratio_median": ratios[len(ratios) // 2], "slowest_s": max(slow) if slow else None,
                  "deferred": sum(r[a]["deferred"] for r in rows), "fell_back": sum(r[a]["fell_back"] for r in rows),
                  "misses": sorted({m for r in rows for m in r[a]["misses"]})}
    return {"verdict": f"{BAR} HOLDS" if holds else f"{BAR} FAILS", "per_arm": rep}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed", type=int, default=FIXED_SEED)
    ap.add_argument("--record", help="a NEW record under artifacts/ (gate_report.write_record)")
    a = ap.parse_args(argv)
    try:
        import psutil
    except Exception:                                   # noqa: BLE001 - a reading, never a stop
        psutil = None
    rows = []
    D.write_texts, L.pair_lock = _timed_write, _timed_lock
    try:
        for rep in range(REPS):
            r = one_rep(a.seed, rep, psutil)
            rows.append(r)
            print(json.dumps(r, sort_keys=True), flush=True)
    finally:
        D.write_texts, L.pair_lock = _REAL_WT, _REAL_LOCK
    dec = decide(rows)
    out = {"gate": "mc_rcl1468_3_j5_absolute", "R24": R24, "prereg": PREREG, "seed": a.seed, "reps": REPS,
           "secs": SECS, "lat_max_s": LAT_MAX_S, "rel_min": REL_MIN, "rows": rows, **dec}
    text = json.dumps(out, indent=1, sort_keys=True) + "\n"
    print(json.dumps(dec, sort_keys=True))
    if a.record:
        from adaptive_apex.governance.gate_report import write_record
        print("record", write_record(text, a.record))
    return 0 if dec["verdict"] == f"{BAR} HOLDS" else 1


if __name__ == "__main__":
    sys.exit(main())
