r"""R-CL1468-2 step 4 gate: is J5 read in a census window of the estate's heavy work at its 10x level?

F118 / CL-1468 (session A4, 2026-12-22). Pre-registered in `research/R-CL1468-2-j5-moving-level-four-steps.md` section 4
(bf201b6d) BEFORE this file existed; committed alone after it and run once as committed, overnight.

    py -3.14 scripts/mc_rcl1468_2_census_window.py [--hours 10] [--record artifacts/mc_rcl1468_2_census_window/run_2026-12-22.json]

The census is `research/cl1468/estate_census_sampler.py`'s `census()` (e406d02f), unchanged, with this gate's own process
tree excluded. The J5 arms are the shipped gate's own, 15 s each: `kill_trial.arm_contend_journal(d, 15.0, "defer")` and
`mc_cl351_cache_pair_journal.arm_shared(d, 15.0)`. Writes only with --record, through `gate_report.write_record`.

*Dated repair, 2026-12-23 (session A4), harness only; the pre-registration, H, the window, the arms and `decide` are
unchanged:* the first run (2026-12-22 19:19Z, 10 h) CRASHED in `decide` after its last sample and wrote no record:
`{**_summary(pairs)}` overwrote each trial's `"pairs"` list with its count, so `decide` iterated an int. By the
pre-registration's own rule that run is VOID. Repaired: the summary's count is `n_pairs` beside the list, and with
`--stream PATH` every census sample and every trial (its pairs included) is appended to a JSONL file as it happens, so a
crash can never again lose the night's evidence. Re-run once as repaired.

*Dated note, 2026-12-23 (session A4), no code change:* round 2 (05:35Z-15:25Z) read NO WINDOW, but its gate commit
86bb2c5c also carried its commit-message file, so `ask_readiness` G1 (a gate committed alone) does not admit it. This
line is committed ALONE, with no other file, and the same code runs once more as round 3; round 2 stays on the record
beside it (`research/R-CL1468-2-j5-moving-level-four-steps.md` section 6).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import shutil
import statistics
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": ["out-of-window controls at 1, 4 and 7 h read J5 whatever the census says: when they land on heavy work they "
            "must read below the in-window level (reported; the separation the census is for)"],
    "green": ["in-window trials: >= 90% of pooled pairs hold J5 (10x, nothing deferred) and geomean >= 12"],
    "same_path": ("every trial runs the SAME two shipped arms (kill_trial.arm_contend_journal 'defer' and "
                  "mc_cl351_cache_pair_journal.arm_shared), 15 s each, 10 pairs ABBA; trials differ only by WHEN they run"),
    "seeds": {"fixed": [1468], "fresh": "none: timed arms with no randomness; the schedule is the census's"},
}

PREREG = "bf201b6d (research/R-CL1468-2-j5-moving-level-four-steps.md section 4)"
H = 100.0            # heavy bound, percent CPU (a priori, section 4)
WINDOW = 5           # consecutive census samples at or under H
EVERY_S = 60.0
N_PAIRS = 10
SECS = 15.0
BAR = 10.0
CONTROLS_H = (1.0, 4.0, 7.0)


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _census(C):
    """The sampler's census with this gate's own process tree excluded."""
    import psutil
    mine = {os.getpid()} | {p.pid for p in psutil.Process().children(recursive=True)}
    real = psutil.process_iter

    def iter_(*a, **kw):
        return (p for p in real(*a, **kw) if p.pid not in mine)
    C.psutil.process_iter = iter_
    try:
        r = C.census()
    finally:
        C.psutil.process_iter = real
    r["heavy_cpu"] = round(sum(r["heavy_cpu_pct"].values()), 1)
    return r


def trial(m, K):
    pairs = []
    for i in range(N_PAIRS):
        d = tempfile.mkdtemp(prefix="rcl1468w-")
        try:
            if i % 2 == 0:
                b = K.arm_contend_journal(d, SECS, "defer")
                s = m.arm_shared(d, SECS)
            else:
                s = m.arm_shared(d, SECS)
                b = K.arm_contend_journal(d, SECS, "defer")
        finally:
            shutil.rmtree(d, ignore_errors=True)
        pairs.append({"shared": s["publishes"], "build": b["publishes"], "deferred": s["deferred"],
                      "ratio": round(s["publishes"] / max(1, b["publishes"]), 3)})
    return pairs


def _holds(p):
    return p["deferred"] == 0 and p["shared"] >= BAR * max(1, p["build"])


def _summary(pairs):
    """Counts beside a trial's pair list: `n_pairs`, never `pairs` (2026-12-23 repair: `pairs` clobbered the list)."""
    if not pairs:
        return {"n_pairs": 0, "share_holding": None, "geomean": None}
    return {"n_pairs": len(pairs), "share_holding": round(sum(_holds(p) for p in pairs) / len(pairs), 3),
            "geomean": round(math.exp(statistics.mean(math.log(max(p["ratio"], 1e-9)) for p in pairs)), 3)}


def decide(trials, census_log, hours):
    void = any(p["build"] == 0 for t in trials for p in t["pairs"])
    inw = [p for t in trials if t["kind"] == "window" for p in t["pairs"]]
    ctl = [p for t in trials if t["kind"] == "control" for p in t["pairs"]]
    n_win = sum(t["kind"] == "window" for t in trials)
    s_in, s_ctl = _summary(inw), _summary(ctl)
    first = next((t["at_h"] for t in trials if t["kind"] == "window"), None)
    under = sum(c["heavy_cpu"] <= H for c in census_log) / len(census_log) if census_log else None
    if void:
        verdict = "VOID: no verdict"
    elif n_win == 0:
        verdict = "NO WINDOW: O3 fails for want of a window; fall back to O1"
    elif n_win >= 2 and s_in["share_holding"] >= 0.9 and s_in["geomean"] >= 12.0:
        verdict = "O3 HOLDS: read J5 in a census window (to Hussain with H and the wait bound)"
    else:
        verdict = "O3 FAILS: windows came but J5 missed inside them; fall back to O1"
    return {"void": void, "windows": n_win, "in_window": s_in, "controls": s_ctl,
            "first_window_h": first, "share_census_under_H": None if under is None else round(under, 3),
            "census_samples": len(census_log), "hours": hours, "verdict": verdict}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--hours", type=float, default=10.0)
    ap.add_argument("--record", help="a NEW record under artifacts/ (gate_report.write_record)")
    ap.add_argument("--stream", help="append each census sample and trial to this JSONL as it happens (crash-safe)")
    a = ap.parse_args(argv)

    def stream(row):
        if a.stream:
            with open(a.stream, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
    m = _load("_mc_cl351", "scripts/mc_cl351_cache_pair_journal.py")
    C = _load("_census", "research/cl1468/estate_census_sampler.py")
    from adaptive_apex.runtime import kill_trial as K
    t0 = time.time()
    end = t0 + a.hours * 3600
    controls = [t0 + h * 3600 for h in CONTROLS_H]
    census_log, trials, run = [], [], 0
    while time.time() < end:
        s0 = time.time()
        c = _census(C)
        c["at_h"] = round((s0 - t0) / 3600, 3)
        census_log.append(c)
        stream({"row": "census", **c})
        run = run + 1 if c["heavy_cpu"] <= H else 0
        kind = None
        if controls and time.time() >= controls[0]:
            controls.pop(0)
            kind = "control"
        elif run >= WINDOW:
            kind = "window"
        if kind:
            at = round((time.time() - t0) / 3600, 3)
            pairs = trial(m, K)
            after = _census(C)
            t = {"kind": kind, "at_h": at, "census_before": c["heavy_cpu"], "census_after": after["heavy_cpu"],
                 "window_broken": kind == "window" and after["heavy_cpu"] > H, "pairs": pairs, **_summary(pairs)}
            trials.append(t)
            stream({"row": "trial", **t})
            print(json.dumps({k: v for k, v in t.items() if k != "pairs"}), flush=True)
            run = 0
            continue
        time.sleep(max(0.0, EVERY_S - (time.time() - s0)))
    out = {"gate": "mc_rcl1468_2_census_window", "R24": R24, "prereg": PREREG, "H": H, "window": WINDOW,
           "trials": trials, "census": census_log, **decide(trials, census_log, a.hours)}
    text = json.dumps(out, indent=1) + "\n"
    if a.record:
        from adaptive_apex.governance.gate_report import write_record
        print("record", write_record(text, a.record))
    print(json.dumps({k: out[k] for k in ("windows", "in_window", "controls", "first_window_h",
                                          "share_census_under_H", "void", "verdict")}, indent=1))
    ok = out["verdict"].startswith("O3 HOLDS")
    print(("GREEN" if ok else "RED") + f": {out['verdict']}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
