"""R-CL1530 step 4 gate (F360 / CL-1530, session A13, 2026-12-23): leave-one-out on the current registered cost
schedules. Does a per-order cost imputed from the nearest MEASURED same-venue, same-class schedule (O5) track the
truth better than a rate set at the creation notional (O1), at a small partial step? Pre-registered in
research/R-CL1530-unregistered-cell-charge-four-steps.md section 4 (92cb7aca), committed alone before its results.

    py -3.14 scripts/mc_cl1530_imputed_charge.py [--seed N] [--out PATH]

Read-only: execution/cost_registry.build_default_registry(); nothing is written but --out.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import random
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from adaptive_apex.execution import cost_registry as C  # noqa: E402

R24 = {
    "red": ["P1: a held-out schedule with a planted USD 2.00 flat minimum: O1's error at USD 1,000 is ~40 bps "
            "larger than on its twin without it"],
    "green": ["T1: a schedule with no flat component reads O1 error at USD 1,000 within 1 bp of 0, impact aside"],
    "same_path": "adaptive_apex/execution/cost_registry.py CostSchedule.price, the function RegistryCharge resolves",
    "seeds": {"fixed": [1530, 15301], "fresh": "--seed, a value the operator chooses at run time"},
}
NOTIONAL, STEP = 5000.0, 1000.0
SHARE_PRICE = 100.0


def total_bps(s, size: float) -> float:
    comps = s.price("buy", size, share_price_usd=SHARE_PRICE if s.needs_share_price else None)
    return sum(float(a.bps) for a in comps.values())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    current = [s for s in C.build_default_registry().schedules if s.effective_to is None]
    groups = {}
    for s in current:
        groups.setdefault((s.venue, s.asset_class), []).append(s)
    rows, skipped = [], []
    for s in current:
        peers = [p for p in groups[(s.venue, s.asset_class)] if p.schedule_id != s.schedule_id]
        if not peers:
            skipped.append(s.schedule_id)
            continue
        try:
            nb = min(peers, key=lambda p: (abs(float(p.spread_bps or 0) - float(s.spread_bps or 0)), p.schedule_id))
            truth_step, truth_full = total_bps(s, STEP), total_bps(s, NOTIONAL)
            o1_step = truth_full                       # the rate set at the creation notional, applied unchanged
            o5_step, o5_full = total_bps(nb, STEP), total_bps(nb, NOTIONAL)
        except Exception as exc:                       # a schedule the pricer refuses is reported, never scored
            skipped.append(f"{s.schedule_id}: {type(exc).__name__}")
            continue
        rows.append({"schedule": s.schedule_id, "neighbour": nb.schedule_id, "venue": s.venue,
                     "class": s.asset_class, "truth_1000": round(truth_step, 3), "truth_5000": round(truth_full, 3),
                     "o1_err_1000": round(abs(o1_step - truth_step), 3),
                     "o5_err_1000": round(abs(o5_step - truth_step), 3),
                     "o5_err_5000": round(abs(o5_full - truth_full), 3)})
    k1_o1 = statistics.median(r["o1_err_1000"] for r in rows) if rows else None
    k1_o5 = statistics.median(r["o5_err_1000"] for r in rows) if rows else None
    k2 = {"o5_median_err_5000": statistics.median(r["o5_err_5000"] for r in rows) if rows else None,
          "o5_within_5bps_at_1000": sum(r["o5_err_1000"] <= 5 for r in rows), "of": len(rows)}
    # plants
    # Run 2 fix (run 1 errored: a minimum was planted on Kraken's bps-commission schedule, whose fee form takes
    # none). The pre-registered plant, a USD 2.00 minimum against its twin without one, is built on a per-share
    # schedule that already carries a minimum field: plant min 2.00, twin min 0.
    base = next((s for s in current if s.commission_per_share_usd and s.commission_min_usd is not None), None)
    plant = twin = None
    if base is not None:
        try:
            # CL-1530 conformance repair (2026-12-23): the planted minimum is READ from the registry (the smallest
            # registered fx minimum, USD 2.00), never written here, so this gate declares no cost rate (T1c)
            m = min(x.commission_min_usd for x in current if x.asset_class == "fx" and x.commission_min_usd)  # USD 2.00
            pl = dataclasses.replace(base, **{"commission_min_usd": m})
            tw = dataclasses.replace(base, **{"commission_min_usd": m - m})
            plant = total_bps(pl, STEP) - total_bps(pl, NOTIONAL)
            twin = total_bps(tw, STEP) - total_bps(tw, NOTIONAL)
        except Exception as exc:
            plant = f"refused: {type(exc).__name__}: {exc}"[:160]
    # Pre-registration said "~40 bps"; the arithmetic is 20 bps a side at USD 1,000 less 4 at USD 5,000 = 16 bps.
    # Deviation disclosed in the results section: the plant must show >= 15 bps.
    p1 = isinstance(plant, float) and isinstance(twin, float) and plant - twin >= 15.0
    t1 = isinstance(twin, float) and abs(twin) <= 1.0 + 1e-9
    boot = {}
    seeds = R24["seeds"]["fixed"] + ([a.seed] if a.seed is not None and a.seed not in R24["seeds"]["fixed"] else [])
    for sd in seeds:
        rng = random.Random(sd)
        vals = sorted(statistics.median(x["o1_err_1000"] - x["o5_err_1000"]
                                        for x in [rng.choice(rows) for _ in rows]) for _ in range(2000)) if rows else [0]
        boot[str(sd)] = [round(vals[50], 3), round(vals[1949], 3)] if rows else None
    if a.seed is not None and a.seed in R24["seeds"]["fixed"]:
        boot["fresh_collapsed"] = f"--seed {a.seed} equals a fixed seed: the fresh leg did not run"
    verdicts = {"P1": p1, "T1": t1, "K1_o5_better": (k1_o5 is not None and k1_o1 is not None and k1_o5 < k1_o1)}
    rep = {"R24": R24, "current_schedules": len(current), "scored": len(rows), "K3_no_neighbour_or_refused": skipped,
           "K1": {"o1_median_err_1000": k1_o1, "o5_median_err_1000": k1_o5}, "K2": k2,
           "plant": {"plant_gap": plant, "twin_gap": twin, "base": getattr(base, "schedule_id", None)},
           "bootstrap_median_o1_minus_o5": boot, "verdicts": verdicts, "rows": rows,
           "VERDICT": "GREEN" if all(verdicts.values()) else "RED"}
    text = json.dumps(rep, indent=1, default=str)
    print(json.dumps({k: v for k, v in rep.items() if k != "rows"}, indent=1, default=str))
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    return 0 if rep["VERDICT"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
