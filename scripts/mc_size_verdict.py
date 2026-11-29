"""BREAK-TEST of the size-aware verdict proposals (2026-09-22, ledger
addendum 328). Seed 20260916. The question: is re-judging a strategy at
every size (approach A) better or worse than judging it once gross and
intersecting its BREAK-EVEN cost per trip with the venue's cost-by-size
curve (approach B), and does a confidence-bound form of B (B') close
whatever gap there is?

WORLD. A strategy makes n round trips on its holdout; each trip's gross
capture is r_i ~ N(C, s) bps (C the true capture per trip, s the trip
dispersion). The venue's cost at size k (USD) is
    cost(k) = rate + min_fee / k * 1e4 + spread          (bps a round trip)
— the registry's own shape (a rate, a per-order minimum, a spread). The
TRUTH at size k: the strategy is viable iff C > cost(k).
  A  (re-judge): net trips r_i - cost(k); pass iff the one-sided t-stat
     of the net mean exceeds Z (the judge's significance floor, 1.645).
  B  (break-even point): C_hat = mean(r); pass iff C_hat > cost(k).
  B' (break-even bound): pass iff C_hat - Z * s_hat / sqrt(n) > cost(k)
     — the same statistic as A, computed ONCE for every size.

ARMS, PRE-REGISTERED (written before the first run):
  1. B' == A on every (world, size): identical verdicts by construction
     of the statistic (a pin that the equivalence holds numerically).
  2. B disagrees with A where the point sits above cost and the bound
     below it: the disagreement rate is measured per size and must be
     LARGEST near the break-even (|C - cost(k)| small) and fall to zero
     far from it — the shape, not a threshold.
  3. THE WINDOW: for each world the viable size window recovered by B'
     is within one grid step of the true window at n = 200 trips in
     >= 95% of worlds; at n = 30 the bound is conservative (recovers a
     window inside the true one, never outside) in >= 95% of worlds.
  4. THE PILOT: with the registry's own minimum (USD 0.35 and 1% cap for
     US stocks; GBP 1 for LSE; USD 2 for fx) the window is EMPTY at the
     GBP 25 pilot for every capture below the 90th percentile of the
     estate's measured captures (equities 15m median 3.2 bps a trip,
     p90 8.2) — a measurement of what the pilot can and cannot judge.
  5. COST OF A: re-judging at G grid sizes costs G judge runs; B' costs
     one — recorded as the ratio (deterministic).
  6. THE SPEED LIMIT (added before the first run, after the real-data
     join showed the estate's own cost door — cost <= a third of gross,
     Carver's rule — failing 6 of 10 cells whose break-even exceeded the
     re-judge cost): the same three verdicts under the rule
     cost(k) <= C / 3, i.e. viable iff C - 3 cost(k) > 0. A_sl tests the
     mean of r_i - 3 cost(k); B'_sl uses the bound once. Pins: A_sl ==
     B'_sl everywhere; the speed-limit window is a strict subset of the
     break-even window in every world (cost margin, never wider); the
     pilot measurement repeated under it.
GREEN iff 1, 3 and 6 hold and 2 shows the stated shape; 4 and 5 are
measurements. Artifact: artifacts/mc_size_verdict.json.
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

SEED = 20260916
N_WORLDS = 4000
Z = 1.645
SIZES_USD = (33.0, 100.0, 330.0, 1000.0, 3300.0, 10000.0, 33000.0, 100000.0)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cost_curve(k: float, *, rate_bps: float, min_fee_usd: float, spread_bps: float,
               max_frac: float = 0.0) -> float:
    fee = min_fee_usd
    if max_frac > 0:
        fee = min(fee, max_frac * k)
    return rate_bps + fee / k * 1e4 * 2 + spread_bps * 2   # round trip: two legs


def verdicts(r: np.ndarray, costs: np.ndarray, margin: float = 1.0):
    """margin 1.0 = break-even (C > cost); 3.0 = the speed limit (C > 3 cost)."""
    n = r.shape[1]
    m = r.mean(axis=1)
    s = r.std(axis=1, ddof=1)
    se = s / math.sqrt(n)
    lower = m - Z * se
    A = np.zeros((len(r), len(costs)), dtype=bool)
    B = np.zeros_like(A)
    Bp = np.zeros_like(A)
    for j, c in enumerate(costs):
        net = r - margin * c
        t = net.mean(axis=1) / (net.std(axis=1, ddof=1) / math.sqrt(n))
        A[:, j] = t > Z
        B[:, j] = m > margin * c
        Bp[:, j] = lower > margin * c
    return A, B, Bp, m, lower


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    rng = np.random.default_rng(SEED)
    rep = {"seed": SEED, "worlds": N_WORLDS, "z": Z, "sizes_usd": SIZES_USD}
    curve = {"rate_bps": 0.75, "min_fee_usd": 0.35, "spread_bps": 0.16, "max_frac": 0.01}   # AMD on IBKR tiered
    costs = np.array([cost_curve(k, **curve) for k in SIZES_USD])
    rep["cost_curve_bps"] = dict(zip(map(str, SIZES_USD), map(float, costs)))
    # arms 1-3: worlds with C log-uniform in [1, 300] bps, s = 3C (trade dispersion), n in {30, 200}
    arm1_ok, arm2, arm3 = True, {}, {}
    for n in (30, 200):
        C = np.exp(rng.uniform(math.log(1.0), math.log(300.0), N_WORLDS))
        r = rng.normal(C[:, None], 3.0 * C[:, None], size=(N_WORLDS, n))
        A, B, Bp, m, lower = verdicts(r, costs)
        arm1_ok &= bool(np.array_equal(A, Bp))
        truth = C[:, None] > costs[None, :]
        dis = (A != B)
        # disagreement by distance to break-even, in units of the standard error
        dist = np.abs(C[:, None] - costs[None, :]) / (3.0 * C[:, None] / math.sqrt(n))
        bins = [0, 0.5, 1, 2, 4, 1e9]
        shape = []
        for lo, hi in zip(bins, bins[1:]):
            sel = (dist >= lo) & (dist < hi)
            shape.append({"se_from_breakeven": f"[{lo},{hi})", "n": int(sel.sum()),
                          "disagree_rate": float(dis[sel].mean()) if sel.any() else None})
        arm2[str(n)] = shape
        # window recovery: viable sizes are a suffix of the grid (cost falls with size)
        true_lo = np.array([next((j for j in range(len(costs)) if truth[w, j]), len(costs)) for w in range(N_WORLDS)])
        bp_lo = np.array([next((j for j in range(len(costs)) if Bp[w, j]), len(costs)) for w in range(N_WORLDS)])
        within_one = np.abs(bp_lo - true_lo) <= 1
        inside = bp_lo >= true_lo
        arm3[str(n)] = {"window_within_one_step": float(within_one.mean()),
                        "window_inside_truth": float(inside.mean()),
                        "false_viable_any_size": float(((Bp & ~truth).any(axis=1)).mean()),
                        "B_point_false_viable_any_size": float(((B & ~truth).any(axis=1)).mean())}
    rep["arm1_Bprime_equals_A"] = arm1_ok
    rep["arm2_disagreement_shape"] = arm2
    rep["arm3_window"] = arm3
    # arm 6: the speed limit
    arm6_ok, arm6 = True, {}
    for n in (30, 200):
        C = np.exp(rng.uniform(math.log(1.0), math.log(300.0), N_WORLDS))
        r = rng.normal(C[:, None], 3.0 * C[:, None], size=(N_WORLDS, n))
        A1, _, Bp1, _, _ = verdicts(r, costs, margin=1.0)
        A3, _, Bp3, _, _ = verdicts(r, costs, margin=3.0)
        arm6_ok &= bool(np.array_equal(A3, Bp3))
        subset = bool(np.all(Bp3 <= Bp1))          # every speed-limit pass is a break-even pass
        arm6_ok &= subset
        truth3 = C[:, None] > 3.0 * costs[None, :]
        arm6[str(n)] = {"A_sl_equals_Bprime_sl": bool(np.array_equal(A3, Bp3)),
                        "speed_limit_window_subset_of_breakeven": subset,
                        "viable_share_breakeven": float(Bp1.mean()),
                        "viable_share_speed_limit": float(Bp3.mean()),
                        "false_viable_any_size_sl": float(((Bp3 & ~truth3).any(axis=1)).mean())}
    rep["arm6_speed_limit"] = arm6
    # arm 4: the pilot, with the estate's measured captures
    pilot = {}
    for name, cv, caps in (
        ("US equity 15m (AMD curve)", curve, {"median": 3.2, "p90": 8.2}),
        ("LSE (GBP 1 min, 5 bps rate, 20 bps spread placeholder)",
         {"rate_bps": 10.0, "min_fee_usd": 1.30, "spread_bps": 20.0}, {"median": 3.2, "p90": 8.2}),
        ("fx (USD 2 min, 0.4 bps rate, 11.5 bps spread)",
         {"rate_bps": 0.4, "min_fee_usd": 2.0, "spread_bps": 11.51}, {"median": 0.7, "p90": 1.4}),
        ("crypto Kraken (160 bps rate, no minimum)",
         {"rate_bps": 160.0, "min_fee_usd": 0.0, "spread_bps": 0.0}, {"median": 6.6, "p90": 27.6}),
    ):
        row = {}
        for k in (33.0, 1000.0, 5000.0, 33000.0):
            c = cost_curve(k, **cv)
            row[str(k)] = {"cost_rt_bps": round(c, 2),
                           "median_capture_clears_breakeven": caps["median"] > c,
                           "p90_capture_clears_breakeven": caps["p90"] > c,
                           "median_capture_clears_speed_limit": caps["median"] > 3 * c,
                           "p90_capture_clears_speed_limit": caps["p90"] > 3 * c}
        pilot[name] = row
    rep["arm4_pilot"] = pilot
    rep["arm5_cost_ratio_A_over_Bprime"] = len(SIZES_USD)
    ok3 = all(v["window_within_one_step"] >= 0.95 for k, v in arm3.items() if k == "200") and \
        all(v["window_inside_truth"] >= 0.95 for k, v in arm3.items() if k == "30")
    shape_ok = all(s[0]["disagree_rate"] is not None and s[-1]["disagree_rate"] == 0.0
                   and s[0]["disagree_rate"] > s[2]["disagree_rate"] for s in arm2.values())
    rep["verdict"] = "GREEN" if (arm1_ok and ok3 and shape_ok and arm6_ok) else "RED"

    # WHY, named. The verdict was a single word inside a JSON dump, so this
    # gate read as an unexplained RED in an estate-wide sweep and stayed that
    # way. The criteria are PRE-REGISTERED and none of them moves here; this
    # reports which one failed and with what number, nothing else.
    why = []
    if not arm1_ok:
        why.append("arm1 B'=A: the size-aware verdict does not reproduce the "
                   "size-blind one where it should")
    if not ok3:
        for k, v in sorted(arm3.items()):
            if k == "200" and v["window_within_one_step"] < 0.95:
                why.append(f"arm3 n=200 window_within_one_step "
                           f"{v['window_within_one_step']:.3f} < 0.95 "
                           "(pre-registered)")
            if k == "30" and v["window_inside_truth"] < 0.95:
                why.append(f"arm3 n=30 window_inside_truth "
                           f"{v['window_inside_truth']:.5f} < 0.95 "
                           "(pre-registered)")
    if not shape_ok:
        for name, ser in sorted(arm2.items()):
            if ser[0]["disagree_rate"] is None:
                why.append(f"arm2 {name}: the nearest-breakeven bin has no "
                           "disagreement rate")
            elif ser[-1]["disagree_rate"] != 0.0:
                why.append(
                    f"arm2 {name}: the farthest bin "
                    f"{ser[-1]['se_from_breakeven']} disagrees at "
                    f"{ser[-1]['disagree_rate']:.6f} over n="
                    f"{ser[-1]['n']:,}, and the pre-registered shape asks for "
                    "EXACTLY 0.0 — an exact zero on a Monte Carlo rate, which "
                    "4,000 worlds cannot deliver. **Reported, not relaxed:** "
                    "the arm was written before the first run and R3 forbids "
                    "moving a check to suit a build. It is a candidate for "
                    "the pre-registration's own repair route (ARCH-06 "
                    "§46.3), which is a separate act with its own ruling")
            elif not (ser[0]["disagree_rate"] > ser[2]["disagree_rate"]):
                why.append(f"arm2 {name}: disagreement does not fall with "
                           "distance from breakeven")
    if not arm6_ok:
        why.append("arm6 speed limit: the A and B' speed-limit windows "
                   "disagree, or the speed-limit window is not a subset of "
                   "the break-even one")
    rep["why"] = why

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps(rep, indent=1, default=float),
                             os.path.join(ROOT, "artifacts", "mc_size_verdict.json"))
    print(json.dumps({k: v for k, v in rep.items() if k != "arm2_disagreement_shape"}, indent=1, default=float))
    print(json.dumps(rep["arm2_disagreement_shape"], indent=1))
    print()
    if rep["verdict"] == "GREEN":
        print(f"MC GREEN — seed {rep['seed']}, {rep['worlds']:,} worlds: "
              "arms 1, 3 and 6 hold and arm 2 shows the stated shape")
        return 0
    print(f"MC RED — seed {rep['seed']}, {rep['worlds']:,} worlds, "
          f"{len(why)} arm(s):")
    for w in why:
        print(f"  - {w}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
