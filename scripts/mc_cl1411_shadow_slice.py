"""The gate of R-CL1411-1 (F330 / CL-1411, CL-1435; session A14, 2026-12-11).

Committed ALONE after its pre-registration, research/R-CL1411-1435-shadow-slice.md section 4 (54e0e307). Three
arms, six predictions, read there. It reads the live stores and writes nothing but its record.

  N  null churn: one challenger a tick (S1) against step 1's O3 counts (S2), comparator d at its ruled bar
  C  coverage: O1 (character sum) against O2 (tick ordinal), live replay and a planted patch
  B  the exploration slice's day count: the shipped measured_throughput against the run-stamp reading

Usage:
  py -3.14 scripts/mc_cl1411_shadow_slice.py --repo LIVE_TREE [--seeds 1411,20261211,14351211]
      [--worlds 2000] [--plant-charsum] [--plant-fallback] [--out artifacts/cl1411_shadow_slice/gate_run1.json]
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import prereg_feasibility as pf  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402
from adaptive_apex.prospecting.exploration_slice import (  # noqa: E402
    measured_throughput, slice_fraction)
from adaptive_apex.prospecting.focus_allocator import D_PROB, d_probability  # noqa: E402



def _step1():
    """Step 1's reader, loaded from its committed file (c52a71a5) when the gate runs."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "measure_cl1411_shadow_slice", ROOT / "research" / "measure_cl1411_shadow_slice.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


R24 = "research/R-CL1411-1435-shadow-slice.md section 4"
D_SINCE = "2026-11-17"
SINCE = "2026-09-18"
FROZEN_FRACTION = 0.0404
_PAIR = re.compile(r"shadow finds [^,]*, (\d+) passes in (\d+) attempts; "
                   r"weakest finds [^,]*, (\d+) passes in (\d+) attempts")


def challenge_pairs(ledger):
    """(shadow passes, attempts, weakest passes, attempts) from every d-era challenge with both counts."""
    out = []
    with open(ledger, encoding="utf-8") as fh:
        for line in fh:
            if '"SHADOW_CHALLENGE"' not in line:
                continue
            r = json.loads(line)
            if r.get("recorded_on", "") < D_SINCE:
                continue
            m = _PAIR.search(r.get("findings", ""))
            if m:
                out.append(tuple(int(x) for x in m.groups()))
    return out


def arm_n(pairs, o3_counts, seed, worlds):
    rng = random.Random(seed)
    rates = [(sp + wp) / (sa + wa) for sp, sa, wp, wa in pairs if sa + wa > 0]
    attempts = [a for sp, sa, wp, wa in pairs for a in (sa, wa) if a > 0]

    def draw(r):
        n = rng.choice(attempts)
        return rng.binomialvariate(n, r), n

    def tick(k, r):
        wp, wa = draw(r)
        for _ in range(k):
            sp, sa = draw(r)
            if d_probability(sp, sa, r, wp, wa, r) >= D_PROB:
                return True
        return False

    s1 = s2 = 0
    for _ in range(worlds):
        r = rng.choice(rates)
        s1 += tick(1, r)
        s2 += tick(rng.choice(o3_counts), r)
    r1, r2 = s1 / worlds, s2 / worlds
    p1 = (r2 >= 3 * r1) if r1 > 0 else (r2 > 0.05)
    return {"s1_null_promotion_rate": round(r1, 4), "s2_null_promotion_rate": round(r2, 4),
            "P1": p1, "P2": r1 <= 0.25}


def arm_c(ticks, seed, worlds, plant_charsum):
    live = {r: step1.evaluate(ticks, r, SINCE) for r in ("O1", "O2")}
    p3 = (len(live["O1"]["always_passive_never_challenged"]) == 10
          and len(live["O2"]["always_passive_never_challenged"]) == 0)
    ids = [t["tick"] for t in ticks if t["tick"] >= SINCE]
    rng = random.Random(seed)
    n = 35
    o2_rule = "O1" if plant_charsum else "O2"
    within, never_o1 = 0, 0
    for _ in range(worlds):
        pos = rng.randrange(n)
        rest = [f"p{i:02d}" for i in range(n)]

        def first(rule):
            for j, tid in enumerate(ids):
                t = {"tick": tid, "ordinal": j, "passive": rest, "looks": {}, "total": 0}
                if rest[pos] in step1.choose(t, rule):
                    return j
            return None
        f2 = first(o2_rule)
        within += f2 is not None and f2 < n
        never_o1 += first("O1") is None
    return {"live_never_challenged": {k: v["always_passive_never_challenged"] for k, v in live.items()},
            "o2_within_35_share": round(within / worlds, 4),
            "o1_never_share": round(never_o1 / worlds, 4),
            "P3": p3, "P4": within == worlds and never_o1 / worlds >= 0.20}


def run_stamp_throughput(path):
    days, visits, screened, no_t = set(), 0, 0, 0
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            row = json.loads(line)
            cell = row.get("cell", "")
            if "|@" in cell or not cell:
                continue
            t = row.get("t")
            if not t:
                no_t += 1
                continue
            days.add(t[:10])
            visits += 1
            if row.get("outcome", "").startswith(("screen:", "judged:", "pilot:")):
                screened += 1
    return {"days": len(days), "rows_without_t": no_t,
            "visits_per_day": visits / max(1, len(days)), "screen_reach": screened / max(1, visits)}


def shipped_days(path):
    days = set()
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            cell = json.loads(line).get("cell", "")
            if "|@" in cell or not cell:
                continue
            if cell.count("|") >= 3 and cell.split("|")[-1][:4].isdigit():
                days.add(cell.split("|")[-1][:10])
    return len(days)


def arm_b(progress, plant_fallback):
    shipped = dict(measured_throughput(progress))
    n_days = shipped_days(progress)
    stamp = run_stamp_throughput(progress)
    if plant_fallback:
        stamp = {"days": n_days, "rows_without_t": None, **shipped}
    frac = slice_fraction(visits_per_day=stamp["visits_per_day"], phase_days=21,
                          screen_reach=stamp["screen_reach"])
    return {"shipped": {"days_counted": n_days, **{k: round(v, 3) for k, v in shipped.items()}},
            "run_stamp": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in stamp.items()},
            "run_stamp_slice_fraction": round(frac, 4),
            "P5": n_days == 0 and shipped["visits_per_day"] > 10 * run_stamp_throughput(progress)["visits_per_day"],
            "P6": stamp["days"] >= 30 and (frac > 2 * FROZEN_FRACTION or frac < FROZEN_FRACTION / 2)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--seeds", default="1411,20261211,14351211")
    ap.add_argument("--worlds", type=int, default=2000)
    ap.add_argument("--plant-charsum", action="store_true")
    ap.add_argument("--plant-fallback", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    global step1
    step1 = _step1()
    repo = Path(a.repo)
    ledger = repo / "data" / "prospecting" / "fabric_ledger.jsonl"
    progress = repo / "data" / "loop_state" / "bg_progress.jsonl"
    pairs = challenge_pairs(ledger)
    ticks = step1.read_ticks(ledger)
    o3 = [len(step1.choose(t, "O3")) for t in ticks if t["tick"] >= SINCE and t["passive"]]
    feas = pf.require_inputs({"d_era_challenges": pf.times_entry(len(pairs)),
                              "allocating_ticks_since_0918": pf.times_entry(len(o3))})
    seeds = [int(s) for s in a.seeds.split(",")]
    b = arm_b(progress, a.plant_fallback)
    per_seed = {}
    for s in seeds:
        per_seed[s] = {"N": arm_n(pairs, o3, s, a.worlds),
                       "C": arm_c(ticks, s, min(a.worlds, 500), a.plant_charsum)}
    preds = {p: all(per_seed[s][arm][p] for s in seeds) for arm, ps in (("N", ("P1", "P2")),
                                                                     ("C", ("P3", "P4"))) for p in ps}
    preds.update({"P5": b["P5"], "P6": b["P6"]})
    rec = {"feasibility": feas, "R24": R24, "seeds": seeds, "worlds": a.worlds,
           "plants": {"charsum": a.plant_charsum, "fallback": a.plant_fallback},
           "inputs": {"d_era_challenge_pairs": len(pairs), "o3_counts_median": sorted(o3)[len(o3) // 2]},
           "per_seed": {str(k): v for k, v in per_seed.items()}, "B": b,
           "predictions": preds, "verdict": "GREEN" if all(preds.values()) else "RED"}
    text = json.dumps(rec, indent=1, default=str)
    print(text)
    if a.out:
        print(write_record(text + "\n", a.out))
    return 0 if rec["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
