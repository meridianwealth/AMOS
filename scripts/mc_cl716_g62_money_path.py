"""CL-716 / F181: WHERE should G6-2 gate money? Options 1, 2 and 3 on the real decision rule.

    py -3.14 scripts/mc_cl716_g62_money_path.py [--seeds 716 1203 20261116] [--out PATH]

The fault (vault 05-build/open-items.md, CL-716): ARCH-06 section 43's G6-2 bound
is computed as ruled (CL-704, a single look over the first G62_WINDOW_BARS = 1,260
forward bars) but gates nothing. `scheduler.allocate` has no production caller and
`promotion_judge.t2_promotion_gate` tests no returns (T-R11).

What reaches money TODAY (read 2026-11-16 at 4016f166): real orders go out only at
the t2-envelope-v1 pilot (GBP 25 per strategy, <= 40 concurrent, GBP 1,000
ceiling; `data/tester/t2_envelope_v1.json`, addendum 183). `scripts/t2_live_run.py`
sizes the framework book but "Nothing here places an order". The ramp above the
pilot, `t2_live_gate.next_ramp_step` (T-R6: 25/50/100% of target, monthly, on cost
evidence only), has no production caller. So nothing is above the pilot today.

THE OPTIONS
O0     STATUS QUO, AS DESIGNED: the pilot from T2 (no G6-2). If the ramp were wired as
       written, a holder would step to scale on cost evidence alone: 3 monthly steps,
       so at bar 63 after the pilot. G6-2 is never asked.
O1/O2  G6-2 GATES THE PILOT: option 1 (the allocator on the money path, as built under
       CL-704) and option 2 (a G6-2 leg in the T2 gate) make the same money decision,
       because no bound exists before the window closes. No pilot and no scale until
       bar 1,260, and then only if G6-2 is met. Option 2 also re-opens T-R11.
O3     G6-2 GATES SCALE: the pilot from T2 inside the ruled envelope, without G6-2;
       anything above the pilot only once G6-2 is met at the window close.
O3v    O3, and a holder whose window closes with G6-2 unmet leaves its pilot slot at
       bar 1,260.

R24, PRE-REGISTERED 2026-11-16 before the first run (session A3, wt-A3)
World (a priori, unless named): daily returns, sd 1%, H = 1,512 bars (the window
plus one year). The nulls have annual Sharpe 0 and -0.25 (the drag sensitivity
CL-666 used). The real edges have annual Sharpe 0.56 and 0.90, the re-entrants'
range derived from data in research/R-CL666-reentrant-time-limit.md (Research
table). Tails are normal and t(3) scaled to unit variance. N = 4,000 nulls and
2,000 real per cell per seed. Seeds 716 and 1203 are fixed; 20261116 is fresh.
The decision rule is the BUILT one: `evidence_sizing.G62_WINDOW_BARS`,
`evidence_sizing.Z_95`, a single look at the window close. Leg A checks that the
vectorised arithmetic agrees with the built
`evidence_sizing` -> `eligibility_from_evidence` path on 200 paths per tail.

CRITERIA
K1 AGREEMENT: zero disagreements between the vectorised rule and the built path in
   leg A, both tails. Otherwise the run is void.
K2 O3 IS SAFE AT SCALE: the per-null share reaching scale by bar H is <= 0.025
   (Wilson upper bound) at zero drag, both tails, every seed.
K3 THE PLANT: O0 must BREACH K2, because every holder scales on cost alone. It is
   the hazard O3 exists for. If O0 holds K2, the harness is wrong.
K4 WHAT O1/O2 COST: the delay to first money for real edges (bars), O1 against O3,
   and the share of real edges reaching scale by H. Reported, with no bar: the
   options take the same G6-2 decision, so they differ only in the pilot.
K5 WHAT O3 EXPOSES: the realised pilot P&L of nulls in GBP (pilot GBP 25 x the sum
   of returns while held): the median and the 5th percentile per strategy, and
   pilot-years per null, O3 against O3v. Reported. The book bound is the envelope's
   GBP 1,000 ceiling by construction.
RECOMMEND O3 iff K1 and K3 hold and K2 holds at every cell. Then O3v iff it lowers
null pilot-years without moving any real edge's scale decision. That holds by
construction, because a real edge that fails G6-2 never scales under O3 either, so
O3v costs only its pilot measurement after the window. That cost is reported, not
gated.

TRIAL 1 (run 2026-11-16 at 61fa17a6, record artifacts/cl716/mc_cl716_2026-11-16.json)
STANDS AS RED. K1 held (0 disagreements) and K3 held (O0 scales every null). K2
failed: the zero-drag null cells read 0.0208 to 0.0257, with Wilson upper bounds
0.0256 to 0.0311. The criterion was mis-specified, not the option. A test whose size
is exactly the nominal 0.025 has its point estimate at 0.025, so its upper bound
exceeds 0.025 at any finite N. No G6-2 arm could meet K2, including the ruled
single look itself.

TRIAL 2, PRE-REGISTERED 2026-11-16 after trial 1 and before its own run. It is a
NEW, COUNTED trial, not an amendment. Run with `--trial 2`.
* K2 is replaced by K2', CL-666's CONTROL form: at zero drag, both tails, every
  seed, O3's null-to-scale Wilson LOWER bound is <= 0.025 (no evidence the size
  exceeds the nominal). And O3's scale decision equals O1/O2's in every cell, path
  for path (one rule, one look).
* Unchanged: the world, N, the seeds, K1, K3, K4, K5 and RECOMMEND (with K2' read
  for K2).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path  # noqa: F401

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.testing.evidence_sizing import (  # noqa: E402
    G62_WINDOW_BARS, Z_95, evidence_sizing)
from adaptive_apex.testing.scheduler import eligibility_from_evidence  # noqa: E402

W = G62_WINDOW_BARS
H = W + 252
SD = 0.01
PILOT_GBP = 25.0          # t2-envelope-v1, addendum 183
RAMP_BARS = 3 * 21        # T-R6: three monthly steps, a priori 21 bars a month
NULL_SR = (0.0, -0.25)
REAL_SR = (0.56, 0.90)
N_NULL, N_REAL = 4000, 2000


def draw(rng, n, tail, sr_annual):
    mu = sr_annual / math.sqrt(252) * SD
    if tail == "normal":
        z = rng.standard_normal((n, H))
    else:
        z = rng.standard_t(3, (n, H)) / math.sqrt(3.0)
    return z * SD + mu


def g62_met(r):
    """The single look: mean - Z_95 * sd / sqrt(W) > 0 over the first W bars."""
    x = r[:, :W]
    return (x.mean(1) - Z_95 * x.std(1, ddof=1) / math.sqrt(W)) > 0


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h


def leg_a(rng):
    bad = 0
    for tail in ("normal", "t3"):
        for sr in (0.0, 0.90):
            r = draw(rng, 50, tail, sr)
            mine = g62_met(r)
            for i in range(r.shape[0]):
                built, _ = eligibility_from_evidence(evidence_sizing(list(r[i])).as_record())
                early, _ = eligibility_from_evidence(evidence_sizing(list(r[i, :W - 1])).as_record())
                bad += int(built != bool(mine[i])) + int(early)
    return bad


def arms(r):
    met = g62_met(r)
    n = r.shape[0]
    held_all = np.full(n, H)
    out = {}
    # (scales, scale_bar, pilot_start, pilot_end)
    out["O0"] = (np.ones(n, bool), np.full(n, RAMP_BARS), np.zeros(n, int), held_all)
    out["O1/O2"] = (met, np.where(met, W, -1), np.where(met, W, -1), np.where(met, H, -1))
    out["O3"] = (met, np.where(met, W, -1), np.zeros(n, int), held_all)
    out["O3v"] = (met, np.where(met, W, -1), np.zeros(n, int), np.where(met, H, W))
    return out


def pilot_pnl(r, start, end):
    cs = np.concatenate([np.zeros((r.shape[0], 1)), np.cumsum(r, 1)], 1)
    idx = np.arange(r.shape[0])
    s = np.clip(start, 0, H)
    e = np.clip(end, 0, H)
    pnl = np.where(start >= 0, cs[idx, e] - cs[idx, s], 0.0) * PILOT_GBP
    years = np.where(start >= 0, (e - s) / 252.0, 0.0)
    return pnl, years


def run(seed):
    rng = np.random.default_rng([seed, 716])
    cells = []
    same = True
    for tail in ("normal", "t3"):
        for kind, srs, n in (("null", NULL_SR, N_NULL), ("real", REAL_SR, N_REAL)):
            for sr in srs:
                r = draw(rng, n, tail, sr)
                ar = arms(r)
                same = same and bool(np.array_equal(ar["O3"][0], ar["O1/O2"][0]))
                for arm, (scales, sbar, ps, pe) in ar.items():
                    k = int(scales.sum())
                    p, lo, hi = wilson(k, n)
                    pnl, yrs = pilot_pnl(r, ps, pe)
                    first = ps[ps >= 0]
                    cells.append({
                        "tail": tail, "kind": kind, "sr": sr, "arm": arm, "n": n,
                        "scale_share": p, "scale_lo": lo, "scale_hi": hi,
                        "scale_bar_median": float(np.median(sbar[sbar >= 0])) if k else None,
                        "first_money_bar_median": float(np.median(first)) if first.size else None,
                        "with_money_share": float((ps >= 0).mean()),
                        "pilot_pnl_gbp_median": float(np.median(pnl)),
                        "pilot_pnl_gbp_p05": float(np.percentile(pnl, 5)),
                        "pilot_years_mean": float(yrs.mean()),
                    })
    return {"seed": seed, "cells": cells, "same_scale_decision": same}


def verdict(rows, disagreements, trial=1):
    k1 = disagreements == 0
    nulls0 = [c for row in rows for c in row["cells"]
              if c["arm"] == "O3" and c["kind"] == "null" and c["sr"] == 0.0]
    if trial == 1:
        k2 = all(c["scale_hi"] <= 0.025 for c in nulls0)
    else:
        k2 = (all(c["scale_lo"] <= 0.025 for c in nulls0)
              and all(row.get("same_scale_decision", False) for row in rows))
    k3 = all(c["scale_hi"] > 0.025 for row in rows for c in row["cells"]
             if c["arm"] == "O0" and c["kind"] == "null")
    return {"K1": k1, "K2": k2, "K3_plant_red": k3, "recommend_O3": k1 and k2 and k3}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="*", default=[716, 1203, 20261116])
    ap.add_argument("--out", default="")
    ap.add_argument("--trial", type=int, choices=(1, 2), default=1)
    a = ap.parse_args(argv)
    dis = leg_a(np.random.default_rng([a.seeds[0], 1]))
    print(f"leg A: built-path disagreements = {dis}")
    rows = [run(s) for s in a.seeds]
    for row in rows:
        print(f"seed {row['seed']}")
        for c in row["cells"]:
            sb = c["scale_bar_median"]
            fm = c["first_money_bar_median"]
            print(f"  {c['tail']:6s} {c['kind']:4s} SR {c['sr']:+.2f} {c['arm']:6s} "
                  f"scale {c['scale_share']:.4f} [{c['scale_lo']:.4f},{c['scale_hi']:.4f}] "
                  f"at {sb if sb is None else int(sb)}  money {c['with_money_share']:.3f} "
                  f"from {fm if fm is None else int(fm)}  pilot GBP med {c['pilot_pnl_gbp_median']:+.2f} "
                  f"p05 {c['pilot_pnl_gbp_p05']:+.2f}  yrs {c['pilot_years_mean']:.2f}")
    v = verdict(rows, dis, trial=a.trial)
    v["trial"] = a.trial
    print(json.dumps(v))
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"verdict": v, "leg_a_disagreements": dis,
                                 "rows": rows}, indent=1), a.out)
    print("GREEN" if v["recommend_O3"] else "RED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
