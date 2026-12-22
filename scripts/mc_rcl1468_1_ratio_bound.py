r"""R-CL1468-1 option (ii) gate: J5 read as the one-sided 95% lower bound of the ratio over N pairs, against 10x.

F118 / CL-1468 (session A4, 2026-12-22). RULED for a test by Hussain, `MILESTONE_LEDGER.md` addendum 1845 item (11),
"yes". Pre-registered in `research/R-CL1468-1-j5-on-a-shared-machine-four-steps.md` section 7 (8ac17dba) BEFORE this
file existed; committed alone after it and run once as committed.

    py -3.14 scripts/mc_rcl1468_1_ratio_bound.py [--record artifacts/mc_rcl1468_1_ratio_bound/run_2026-12-22.json]

The arms are the shipped gate's own, unchanged and 15 s each: `kill_trial.arm_contend_journal(d, 15.0, "defer")`
(CONTEND build) and `mc_cl351_cache_pair_journal.arm_shared(d, 15.0)` (SHARED), in ABBA order across pairs. The plant
slows the SHARED arm's writer to about half its rate: each `durable_replace.write_texts` call is followed by a sleep of
its own duration, patched for the SHARED arm only and restored after it. Writes only with --record, through
`gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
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
    "red": ["plant: the SHARED writer slowed to about half its rate (a sleep of each publish's own duration after it); "
            "all 4 plant trials must read the lower bound below 10"],
    "green": ["twin: all 4 trials on the machine as found read the lower bound at least 10 with nothing deferred"],
    "same_path": ("every trial runs the SAME two shipped arms (kill_trial.arm_contend_journal 'defer' and "
                  "mc_cl351_cache_pair_journal.arm_shared), 15 s each, 10 pairs in ABBA order; plant and twin differ "
                  "only by the writer's sleep"),
    "seeds": {"fixed": [1468], "fresh": "none: timed arms with no randomness; the order is fixed (ABBA pairs, "
              "trials twin, plant, plant, twin, twin, plant, plant, twin)"},
}

PREREG = "8ac17dba (research/R-CL1468-1-j5-on-a-shared-machine-four-steps.md section 7)"
N_PAIRS = 10
SECS = 15.0
BAR = 10.0
ORDER = ("twin", "plant", "plant", "twin", "twin", "plant", "plant", "twin")
# t(0.95, 9), one-sided: scipy.stats.t.ppf(0.95, 9) = 1.8331129326562368
T95_9 = 1.8331129326562368


def _cl351():
    spec = importlib.util.spec_from_file_location("_mc_cl351", REPO / "scripts" / "mc_cl351_cache_pair_journal.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def lower_bound(ratios) -> float:
    """exp(mean(ln r) - t(0.95, N-1) sd(ln r) / sqrt(N)); N must be N_PAIRS (the t value is fixed for it)."""
    if len(ratios) != N_PAIRS or min(ratios) <= 0:
        raise ValueError(f"lower_bound needs {N_PAIRS} positive ratios, got {ratios}")
    logs = [math.log(r) for r in ratios]
    return math.exp(statistics.mean(logs) - T95_9 * statistics.stdev(logs) / math.sqrt(N_PAIRS))


class _HalfRate:
    """The plant: every write_texts call is followed by a sleep of its own duration (about half the rate)."""

    def __init__(self, D):
        self.D, self.orig = D, D.write_texts

    def __enter__(self):
        orig = self.orig

        def slow(*a, **kw):
            t0 = time.perf_counter()
            r = orig(*a, **kw)
            time.sleep(time.perf_counter() - t0)
            return r
        self.D.write_texts = slow
        return self

    def __exit__(self, *exc):
        self.D.write_texts = self.orig
        return False


def _disk_ms(psutil):
    try:
        io = psutil.disk_io_counters()
        return io.read_time + io.write_time
    except Exception:                                   # noqa: BLE001 - a reading, never a stop
        return None


def one_trial(m, K, kind):
    import psutil
    from adaptive_apex.runtime import durable_replace as D
    pairs = []
    psutil.cpu_percent(interval=None)
    disk0, t0 = _disk_ms(psutil), time.perf_counter()
    for i in range(N_PAIRS):
        d = tempfile.mkdtemp(prefix="rcl1468ii-")
        try:
            def shared():
                if kind == "plant":
                    with _HalfRate(D):
                        return m.arm_shared(d, SECS)
                return m.arm_shared(d, SECS)
            if i % 2 == 0:
                build = K.arm_contend_journal(d, SECS, "defer")
                sh = shared()
            else:
                sh = shared()
                build = K.arm_contend_journal(d, SECS, "defer")
        finally:
            shutil.rmtree(d, ignore_errors=True)
        pairs.append({"shared": sh["publishes"], "build": build["publishes"], "deferred": sh["deferred"],
                      "ratio": round(sh["publishes"] / max(1, build["publishes"]), 3)})
    wall = time.perf_counter() - t0
    disk1 = _disk_ms(psutil)
    ratios = [p["ratio"] for p in pairs]
    lb = lower_bound(ratios) if min(ratios) > 0 else 0.0
    return {"kind": kind, "pairs": pairs, "lower_bound": round(lb, 3),
            "geomean": round(math.exp(statistics.mean(math.log(r) for r in ratios)), 3) if min(ratios) > 0 else 0.0,
            "single_pairs_below_10": sum(r < BAR for r in ratios),
            "deferred": sum(p["deferred"] for p in pairs),
            "busy_share": round(psutil.cpu_percent(interval=None) / 100.0, 3),
            "disk_busy_share": (None if disk0 is None or disk1 is None
                                else round((disk1 - disk0) / 1000.0 / wall, 3)),
            "seconds": round(wall, 1)}


def decide(trials):
    twin = [t for t in trials if t["kind"] == "twin"]
    plant = [t for t in trials if t["kind"] == "plant"]
    void = (any(p["build"] == 0 for t in trials for p in t["pairs"])
            or any(t["deferred"] for t in twin))
    plant_red = sum(t["lower_bound"] < BAR for t in plant) == len(plant) == 4
    twin_green = sum(t["lower_bound"] >= BAR and t["deferred"] == 0 for t in twin) == len(twin) == 4
    if void:
        verdict = "VOID: no verdict"
    elif not plant_red:
        verdict = "PLANT FAILED: no verdict"
    elif twin_green:
        verdict = "(ii) HOLDS: build J5 as the lower bound over 10 pairs, the 10x bar unchanged"
    else:
        verdict = "(ii) FAILS: the level moves on this machine as found; not built, back to Hussain"
    return {"void": void, "plant_red": plant_red, "twin_green": twin_green, "verdict": verdict,
            "twin_bounds": [t["lower_bound"] for t in twin], "plant_bounds": [t["lower_bound"] for t in plant],
            "single_pairs_below_10_twin": sum(t["single_pairs_below_10"] for t in twin)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--record", help="a NEW record under artifacts/ (gate_report.write_record)")
    a = ap.parse_args(argv)
    m = _cl351()
    from adaptive_apex.runtime import kill_trial as K
    trials = []
    for kind in ORDER:
        t = one_trial(m, K, kind)
        trials.append(t)
        print(json.dumps({k: v for k, v in t.items() if k != "pairs"}), flush=True)
    out = {"gate": "mc_rcl1468_1_ratio_bound", "R24": R24, "prereg": PREREG, "n_pairs": N_PAIRS, "secs": SECS,
           "trials": trials, **decide(trials)}
    text = json.dumps(out, indent=1) + "\n"
    if a.record:
        from adaptive_apex.governance.gate_report import write_record
        print("record", write_record(text, a.record))
    print(json.dumps({k: out[k] for k in ("twin_bounds", "plant_bounds", "single_pairs_below_10_twin",
                                          "void", "plant_red", "twin_green", "verdict")}, indent=1))
    ok = (not out["void"]) and out["plant_red"] and out["twin_green"]
    print(("GREEN" if ok else "RED") + f": {out['verdict']}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
