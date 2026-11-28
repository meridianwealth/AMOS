"""MC gate for F258 / R-CL949-1: does a PER-FAMILY planning value (PF, the
recommended PF-S on daily bars) read the data gate's regime cells better than
the cross-family minimum (SQ), and only because the families differ; and do
the two guards the recommendation owes (no can-test reading off daily bars, no
reading for run-start table entries) catch what they are for?

Pre-registered in research/R-CL949-gate-cell-planning-value.md, section
"4. Step 4a: pre-registration", commit d25873f7, before this file was written.
Every number below is that section's.

  S1  BASE: PF accuracy >= SQ accuracy + 0.10, every seed
  S2  BASE: SQ reads testable on <= 5% of rows, every seed
  S3  BASE: PF accuracy >= MED and >= ANY, every seed
  P-HOMOG  one rate for every family: S1 must FAIL, every seed
  P-BAR    1h, true rate x r, r log-uniform [1/30, 1]: S4 (PF false-testable
           share <= 0.20) must FAIL, every seed
  P-UNIT   six run-start entries halved: S5 (PF missed share on the six
           <= 0.20) must FAIL, every seed
  T1  stores, fresh sample: PF accuracy >= 0.80 and >= SQ + 0.10
  T2  stores: PF false-testable share <= 0.20
  T3  stores: families disagree in truth in >= 80% of cells

Run: py -3.14 scripts/mc_cl949_cell_planning.py --live <live tree> [--seed N ...] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "prereg": "research/R-CL949-gate-cell-planning-value.md section 4 (d25873f7)",
    "seeds": {"fixed": [9491, 94912], "fresh": [202611201]},
    "families": 24,
    "family_rate_loguniform": [0.0005, 0.3],
    "cells_per_seed": 120,
    "cell_bars_loguniform": [50, 20000],
    "cell_multiplier_lognormal_sd": 0.5,
    "table_error_lognormal_sd": 0.3,
    "min_trades": 30,
    "S1_margin": 0.10, "S2_sq_testable_ceiling": 0.05,
    "S4_false_testable_ceiling": 0.20, "P_BAR_r_loguniform": [1 / 30, 1.0],
    "S5_missed_ceiling": 0.20, "P_UNIT_families": 6,
    "T_seed": 202611201, "T_sample": 30, "T_step1_seed": 20261120,
    "T1_pf_floor": 0.80, "T1_margin": 0.10,
    "T2_false_testable_ceiling": 0.20, "T3_disagree_floor": 0.80,
}


def _logu(rng, lo, hi, size=None):
    return np.exp(rng.uniform(np.log(lo), np.log(hi), size))


def confusion(says, truth):
    says, truth = np.asarray(says, bool), np.asarray(truth, bool)
    tp = int((says & truth).sum()); fp = int((says & ~truth).sum())
    fn = int((~says & truth).sum()); tn = int((~says & ~truth).sum())
    n = tp + fp + fn + tn
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn, "n": n,
            "accuracy": (tp + tn) / n if n else None,
            "false_testable": fp / (fp + tn) if (fp + tn) else None,
            "missed": fn / (tp + fn) if (tp + fn) else None,
            "reads_testable": (tp + fp) / n if n else None}


def world(seed: int, kind: str) -> dict:
    rng = np.random.default_rng([seed, {"BASE": 0, "P-HOMOG": 1, "P-BAR": 2, "P-UNIT": 3}[kind]])
    F, C, m = R24["families"], R24["cells_per_seed"], R24["min_trades"]
    lo, hi = R24["family_rate_loguniform"]
    if kind == "P-HOMOG":
        rate = np.full(F, _logu(rng, lo, hi))
    else:
        rate = _logu(rng, lo, hi, F)
    prior = rate * np.exp(rng.normal(0, R24["table_error_lognormal_sd"], F))
    true_rate = rate.copy()
    if kind == "P-BAR":
        true_rate = rate * _logu(rng, *R24["P_BAR_r_loguniform"], F)
    unit_fams = np.zeros(F, bool)
    if kind == "P-UNIT":
        unit_fams[rng.choice(F, R24["P_UNIT_families"], replace=False)] = True
        prior = np.where(unit_fams, prior / 2.0, prior)
    bars = np.floor(_logu(rng, *R24["cell_bars_loguniform"], C)).astype(int)
    mult = np.exp(rng.normal(0, R24["cell_multiplier_lognormal_sd"], (C, F)))
    trips = rng.poisson(true_rate[None, :] * bars[:, None] * mult)
    truth = trips >= m
    B = bars[:, None] * np.ones((1, F))
    opts = {"SQ": np.full(F, prior.min()), "PF": prior,
            "ANY": np.full(F, prior.max()), "MED": np.full(F, float(np.median(prior)))}
    scored = {o: confusion((B * p[None, :] >= m).ravel(), truth.ravel()) for o, p in opts.items()}
    out = {"seed": seed, "kind": kind, "scored": scored,
           "cells_families_disagree": float(np.mean(
               [(0 < truth[c].sum() < F) for c in range(C)]))}
    if kind == "P-UNIT":
        out["PF_on_unit_families"] = confusion(
            (B[:, unit_fams] * prior[None, unit_fams] >= m).ravel(), truth[:, unit_fams].ravel())
        out["PF_S_guard_on_unit_families"] = "no reading (guard): vacuous"
    if kind == "P-BAR":
        out["PF_S_at_1h"] = "no can-test reading off daily bars: vacuous"
    return out


def judge(runs) -> dict:
    by = {k: [r for r in runs if r["kind"] == k] for k in ("BASE", "P-HOMOG", "P-BAR", "P-UNIT")}

    def s1(r):
        return r["scored"]["PF"]["accuracy"] >= r["scored"]["SQ"]["accuracy"] + R24["S1_margin"]

    base = by["BASE"]
    v = {
        "S1": all(s1(r) for r in base),
        "S2": all(r["scored"]["SQ"]["reads_testable"] <= R24["S2_sq_testable_ceiling"] for r in base),
        "S3": all(r["scored"]["PF"]["accuracy"] >= max(r["scored"]["MED"]["accuracy"],
                                                         r["scored"]["ANY"]["accuracy"]) for r in base),
        "P-HOMOG_turns_S1_red": all(not s1(r) for r in by["P-HOMOG"]),
        "P-BAR_turns_S4_red": all((r["scored"]["PF"]["false_testable"] or 0)
                                  > R24["S4_false_testable_ceiling"] for r in by["P-BAR"]),
        "P-UNIT_turns_S5_red": all((r["PF_on_unit_families"]["missed"] or 0)
                                   > R24["S5_missed_ceiling"] for r in by["P-UNIT"]),
    }
    v["S4_on_BASE_recorded"] = [r["scored"]["PF"]["false_testable"] for r in base]
    return v


def leg_t(live: str) -> dict:
    sys.path.insert(0, str(REPO / "scripts"))
    import scripts.run_specifications as rs
    import scripts.loop_background as lb
    from adaptive_apex.research.data_gate import completed_trips_prior
    from adaptive_apex.research.held_book import load_adjusted_series
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    from research.measure_cl949_cell_planning_value import run_leg
    livep = Path(live)
    fams = sorted(f for f in lb.TURNOVER if f in rs.SINGLE and f in rs.GRIDS)
    pf = {f: completed_trips_prior(lb.TURNOVER[f]) for f in fams}
    sq = lb.GATE_TRIPS_PER_BAR
    priors = {"SQ": lambda f: sq, "PF": lambda f: pf[f],
              "ANY": lambda f, m=max(pf.values()): m,
              "MED": lambda f, m=statistics.median(pf.values()): m}
    f198 = json.loads((REPO / "artifacts/f198_wiring/run1.json").read_text(encoding="utf-8"))
    basket = {c["instrument"] for c in f198["cells"]}
    store = json.loads((livep / "data/loop_state/bg_data_gate.json").read_text(encoding="utf-8"))
    daily = sorted({k.split("@")[0] for k in store["records"] if "@1d@" in k} - basket)
    step1 = set(random.Random(R24["T_step1_seed"]).sample(daily, min(30, len(daily))))
    pool = sorted(set(daily) - step1)
    sample = sorted(random.Random(R24["T_seed"]).sample(pool, min(R24["T_sample"], len(pool))))
    cache = livep / "data" / "cache"

    def load(sym):
        try:
            return load_adjusted_series(sym, cache)
        except Exception:                                              # noqa: BLE001
            return None
    L = run_leg("1d-fresh", sample, load, fams, priors, rs, lb, filtered_labels,
                lambda s: print(s, flush=True))
    pfs, sqs = L["scored"]["PF"], L["scored"]["SQ"]
    dis = L["cells_where_families_DISAGREE_in_truth"] / L["cells"] if L["cells"] else 0.0
    return {"sample": sample, "pool": len(pool), "leg": {k: v for k, v in L.items() if k != "per_cell"},
            "disagree_share": dis,
            "T1": (pfs["accuracy"] or 0) >= R24["T1_pf_floor"]
                  and (pfs["accuracy"] or 0) - (sqs["accuracy"] or 0) >= R24["T1_margin"],
            "T2": (pfs["false_testable_share_of_truly_untestable"] or 0) <= R24["T2_false_testable_ceiling"],
            "T3": dis >= R24["T3_disagree_floor"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seeds = a.seed or (R24["seeds"]["fixed"] + R24["seeds"]["fresh"])
    runs = [world(s, k) for s in seeds for k in ("BASE", "P-HOMOG", "P-BAR", "P-UNIT")]
    sv = judge(runs)
    t = leg_t(a.live)
    verdict = {**{k: v for k, v in sv.items() if not k.endswith("recorded")},
               "T1": t["T1"], "T2": t["T2"], "T3": t["T3"]}
    verdict["RECOMMENDATION_STANDS"] = all(v for k, v in verdict.items())
    doc = {"r24": R24, "seeds": seeds, "leg_s": {"runs": runs, "verdict": sv},
           "leg_t": t, "verdict": verdict}
    text = json.dumps(doc, indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    brief = [{"seed": r["seed"], "kind": r["kind"],
              **{o: round(r["scored"][o]["accuracy"], 3) for o in ("SQ", "PF", "MED", "ANY")},
              "PF_false": round(r["scored"]["PF"]["false_testable"] or 0, 3),
              **({"unit_missed": round(r["PF_on_unit_families"]["missed"] or 0, 3)}
                 if "PF_on_unit_families" in r else {})} for r in runs]
    print(json.dumps({"verdict": verdict, "runs": brief,
                      "T": {k: t["leg"]["scored"][k] for k in ("SQ", "PF")},
                      "disagree": t["disagree_share"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
