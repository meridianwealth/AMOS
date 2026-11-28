"""Design-simulation campaign — the dynamic envelope across ALL market
types, measuring CAPTURE alongside safety.

Operator-directed 2026-09-01: "while it's safe in noisy markets it's
also important that it's able to deploy strategies to capture the edge
it's designed to capture." T-R13 verbatim: seeded, logged, zero KC4
cost, levels do not transfer — directions and DISTRIBUTIONS only; the
§21 ladder is lifted in-sim.

SEVEN SCENARIOS × TEN SEEDS, each two trading years, three strategies:

  golden      three genuine edges (planted ann. Sharpe ~0.9/0.7/0.6)
  bull_grind  strong edges, low vol — maximum capture expected
  choppy      modest edges, high vol — partial deployment expected
  hostile     the original torture test (1 real, 1 noise, 1 decayer+crash)
  crash_prone genuine edges + repeated −5% shock days (fat tails)
  all_dead    zero and negative edges only — should deploy ~nothing
  regime_flip edges alternate on/off every 6 months — responsiveness

METRICS per scenario (distribution over seeds):
  final equity (median, p10) · max drawdown (median, worst) ·
  capture ratio = envelope profit / ORACLE profit (the oracle holds the
  truly-edged strategies, fully invested, with perfect knowledge —
  an upper bound nothing real attains) · deployed-time fraction ·
  Tier-2/Tier-3 event counts.

The engine and switches are the SHIPPED modules; the paper book feeds
the budget (the addendum-154 wiring rule); ruled limits recompute
monthly through the real R-CL-16 machinery.

Usage:
    python scripts/sim_envelope_campaign.py
"""

from __future__ import annotations

import json
import pathlib
import random
import statistics
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research.drawdown_limit import calculate   # noqa: E402
from adaptive_apex.research.monte_carlo import path_risk      # noqa: E402
from adaptive_apex.testing.dynamic_envelope import (          # noqa: E402
    drawdown_multiplier, es_budget_fraction, kelly_fraction)
from adaptive_apex.testing.risk_switches import (             # noqa: E402
    combined_multiplier, evaluate_circuit_breaker,
    evaluate_risk_tier)

BASE_SEED = 20260901
DAYS = 504
SEEDS = 10
FALLBACK_DD = 0.20
TARGET_VOL = 0.010
RECOMPUTE = 21


def scenario_returns(name, rng):
    def s(mu, sd):
        return [rng.gauss(mu, sd) for _ in range(DAYS)]

    if name == "golden":
        return {"A": s(0.00057, 0.010), "B": s(0.00044, 0.010),
                "C": s(0.00038, 0.010)}, ("A", "B", "C")
    if name == "bull_grind":
        return {"A": s(0.00050, 0.006), "B": s(0.00040, 0.006),
                "C": s(0.00035, 0.006)}, ("A", "B", "C")
    if name == "choppy":
        return {"A": s(0.00035, 0.018), "B": s(0.00030, 0.018),
                "C": s(0.00000, 0.018)}, ("A", "B")
    if name == "hostile":
        dec = [rng.gauss(0.00045, 0.012) if d < 252 else
               rng.gauss(-0.0002, 0.012) for d in range(DAYS)]
        dec[380] = -0.06
        return {"A": s(0.00035, 0.010), "B": s(0.0, 0.010),
                "C": dec}, ("A",)
    if name == "crash_prone":
        out = {"A": s(0.00050, 0.011), "B": s(0.00040, 0.011),
               "C": s(0.00035, 0.011)}
        for k in out:
            for d in range(60, DAYS, 90):
                out[k][d + rng.randrange(20)] = -0.05
        return out, ("A", "B", "C")
    if name == "all_dead":
        return {"A": s(0.0, 0.010), "B": s(-0.0002, 0.010),
                "C": s(-0.0001, 0.012)}, ()
    if name == "regime_flip":
        def flip(mu, sd):
            return [rng.gauss(mu if (d // 126) % 2 == 0 else 0.0, sd)
                    for d in range(DAYS)]
        return {"A": flip(0.0006, 0.010), "B": flip(0.0005, 0.010),
                "C": flip(0.0004, 0.010)}, ("A", "B", "C")
    raise ValueError(name)


def run_once(name, seed):
    rng = random.Random(seed)
    rets, edged = scenario_returns(name, rng)
    equity, peak = 1000.0, 1000.0
    maxdd = 0.0
    book_rets, paper = [], []
    fwd = {k: [] for k in rets}
    eq_s = {k: 1.0 for k in rets}
    pk_s = {k: 1.0 for k in rets}
    dd_s = {k: 0.0 for k in rets}
    cache = {"budget": 0.0,
             "limits": {k: FALLBACK_DD for k in rets}, "at": -99}
    breaker_wait, deployed_days = 0, 0
    t2_events = t3_events = 0

    for d in range(DAYS):
        if d - cache["at"] >= RECOMPUTE:
            cache["budget"] = es_budget_fraction(paper)
            lims = {}
            for k in rets:
                try:
                    p95 = path_risk(fwd[k], seed=BASE_SEED).maxdd_p95
                    lims[k] = calculate(fwd[k],
                                        bootstrap_p95=p95).binding_loss
                except Exception:
                    lims[k] = FALLBACK_DD
            cache["limits"] = lims
            cache["at"] = d
        sizes = {}
        for k in rets:
            kf = kelly_fraction(fwd[k]) or 0.0
            dm = drawdown_multiplier(current_drawdown=dd_s[k],
                                     ruled_limit=cache["limits"][k])
            sizes[k] = min(kf * dm, 1.0)
        total = sum(sizes.values())
        if total > 1.0:
            sizes = {k: v / total for k, v in sizes.items()}

        book_dd = 1.0 - equity / peak
        tiers = [evaluate_risk_tier(book_drawdown=book_dd,
                                    ruled_dd_limit=FALLBACK_DD,
                                    es_used_fraction=min(total, 1.0)),
                 evaluate_circuit_breaker(
                     day_return=book_rets[-1] if book_rets else 0.0,
                     target_daily_vol=TARGET_VOL,
                     review_recorded=breaker_wait <= 0)]
        if tiers[0].action == "derisk":
            t2_events += 1
        if tiers[1].action == "halt_new":
            t3_events += 1
        mult = combined_multiplier(tiers)
        if breaker_wait > 0:
            breaker_wait -= 1

        exposure = cache["budget"] * mult * min(total, 1.0)
        if exposure > 0.05:
            deployed_days += 1
        day_ret = sum(sizes[k] * rets[k][d] for k in rets) \
            * cache["budget"] * mult
        equity *= 1 + day_ret
        peak = max(peak, equity)
        maxdd = max(maxdd, 1.0 - equity / peak)
        book_rets.append(day_ret)
        paper.append(sum(rets[k][d] for k in rets) / len(rets))
        for k in rets:
            fwd[k].append(rets[k][d])
            eq_s[k] *= 1 + rets[k][d]
            pk_s[k] = max(pk_s[k], eq_s[k])
            dd_s[k] = 1.0 - eq_s[k] / pk_s[k]
        if book_rets[-1] < -5 * TARGET_VOL:
            breaker_wait = 5

    # the oracle: perfect foresight, fully invested in the truly-edged
    oracle = 1000.0
    for d in range(DAYS):
        if edged:
            oracle *= 1 + sum(rets[k][d] for k in edged) / len(edged)
    return {"final": equity, "maxdd": maxdd,
            "oracle_final": oracle,
            "deployed_frac": deployed_days / DAYS,
            "t2": t2_events, "t3": t3_events}


def main() -> None:
    scenarios = ("golden", "bull_grind", "choppy", "hostile",
                 "crash_prone", "all_dead", "regime_flip")
    results = {}
    for name in scenarios:
        runs = [run_once(name, BASE_SEED + i) for i in range(SEEDS)]
        finals = sorted(r["final"] for r in runs)
        dds = sorted(r["maxdd"] for r in runs)
        captures = []
        for r in runs:
            o_profit = r["oracle_final"] - 1000.0
            if o_profit > 0:
                captures.append(max(0.0, r["final"] - 1000.0) / o_profit)
        results[name] = {
            "final_median": round(statistics.median(finals), 2),
            "final_p10": round(finals[1], 2),
            "maxdd_median": round(statistics.median(dds), 4),
            "maxdd_worst": round(dds[-1], 4),
            "capture_median": (round(statistics.median(captures), 3)
                               if captures else None),
            "deployed_median": round(statistics.median(
                [r["deployed_frac"] for r in runs]), 3),
            "t2_median": statistics.median([r["t2"] for r in runs]),
            "t3_any": any(r["t3"] > 0 for r in runs),
        }
        r = results[name]
        print(f"{name:<12} median GBP {r['final_median']:>8.2f}  "
              f"p10 {r['final_p10']:>8.2f}  maxDD {r['maxdd_median']:.1%}"
              f" (worst {r['maxdd_worst']:.1%})  capture "
              f"{r['capture_median']}  deployed {r['deployed_median']:.0%}"
              f"  T2 {r['t2_median']}", flush=True)

    out = {"seed_base": BASE_SEED, "seeds": SEEDS, "days": DAYS,
           "t_r13": "design campaign; zero KC4 cost; distributions and "
                    "directions only; ladder lifted in-sim",
           "results": results}
    (REPO / "data" / "loop_state" / "sim_envelope_campaign.json"
     ).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("\nwritten: data/loop_state/sim_envelope_campaign.json")


if __name__ == "__main__":
    main()
