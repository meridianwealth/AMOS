"""Semi-empirical design campaign — the envelope on REAL market texture
with REGISTRY costs charged. The addendum-156 upgrade path, built.

What changed from `sim_envelope_campaign.py` (the synthetic control):

1. **Markets are bootstrap resamples of our own cached real series**
   (AMD, AAPL, BTC log returns, demeaned so the planted edge is the
   ONLY edge) via the estate's stationary bootstrap — fat tails and
   volatility clustering come along; Gaussian tameness does not.
   R1: derived from data — `data/cache/{AMD_US,AAPL_US,BTC-USD_CC}`.
2. **Strategies share a common market factor (50/50 with idio draws)**
   so crashes hit the book together — Longin–Solnik (2001, A) crisis
   correlation, previously a stated gap.
3. **Costs are charged on every size change** at the registry's
   per-side rates: 25 bps equity texture (ISUS interim schedule,
   UNMEASURED — stated), 80 bps crypto texture (Kraken v2). The
   oracle stays gross and frictionless — an upper bound on purpose.
4. **Edges are planted as target ANNUAL SHARPE** (same ladder as the
   synthetic control: 0.9/0.7/0.6 etc.), scaled to each generated
   path's own measured vol — so capture is comparable across textures.

Still true (T-R13): seeded, zero KC4 cost, distributions and
directions only, levels do not transfer, ladder lifted in-sim only.
Stated gaps: the paper evidence book is gross of costs (evidence
optimism, conservative to fix later); planted-constant edges remain
generous vs McLean–Pontiff decay; 10 seeds per scenario.

Usage:
    python scripts/sim_envelope_campaign2.py
"""

from __future__ import annotations

import csv
import json
import math
import pathlib
import random
import statistics
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research.drawdown_limit import calculate   # noqa: E402
from adaptive_apex.research.hansen_spa import (               # noqa: E402
    _stationary_bootstrap_indices)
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
RECOMPUTE = 21
BLOCK = 17.0            # Politis–White n^(1/3) at ~5-9k bars

# per-side costs from the registry's schedules (R1: primary source —
# execution/cost_registry.py; the equity figure is the ISUS interim
# schedule and is UNMEASURED, stated there and here)
COST_SIDE = {"equity": 0.0025, "crypto": 0.0080}

TEXTURES = {"amd": "AMD_US_daily.csv", "aapl": "AAPL_US_daily.csv",
            "btc": "BTC-USD_CC_daily.csv"}


def load_texture(fname):
    rows = list(csv.DictReader(
        open(REPO / "data" / "cache" / fname, encoding="utf-8")))
    px = [float(r["value"]) for r in rows if r.get("value")]
    rets = [math.log(px[i + 1] / px[i]) for i in range(len(px) - 1)]
    m = sum(rets) / len(rets)
    return [r - m for r in rets]          # demeaned: texture, not drift


# scenario -> (texture, cost class, [target ann Sharpe per strategy],
#              which are truly edged, per-strategy overrides)
SCENARIOS = {
    "golden":      ("aapl", "equity", [0.9, 0.7, 0.6], (0, 1, 2), {}),
    "bull_grind":  ("aapl", "equity", [0.9, 0.7, 0.6], (0, 1, 2),
                    {"vol_scale": 0.6}),
    "choppy":      ("btc", "crypto", [0.5, 0.4, 0.0], (0, 1), {}),
    "hostile":     ("amd", "equity", [0.5, 0.0, 0.7], (0,),
                    {"decays": {2: -0.2}}),
    "crash_prone": ("btc", "crypto", [0.7, 0.6, 0.5], (0, 1, 2), {}),
    "all_dead":    ("amd", "equity", [0.0, -0.1, -0.05], (), {}),
    "regime_flip": ("aapl", "equity", [0.9, 0.7, 0.6], (0, 1, 2),
                    {"flip": True}),
}


def draw(texture, rng, scale=1.0):
    idx = _stationary_bootstrap_indices(DAYS, BLOCK, rng)
    return [texture[i] * scale for i in idx]


def build_market(name, texture, rng):
    """Real-texture paths: common factor + idiosyncratic, edge planted
    as target Sharpe on each path's own measured vol."""
    _, _, sharpes, edged, opts = SCENARIOS[name]
    scale = opts.get("vol_scale", 1.0)
    common = draw(texture, rng, scale)
    rets, mus = {}, {}
    for j, s_target in enumerate(sharpes):
        idio = draw(texture, rng, scale)
        base = [0.5 * common[d] + 0.5 * idio[d] for d in range(DAYS)]
        sd = statistics.pstdev(base) or 1e-9
        mu = s_target * sd / math.sqrt(252)
        decay_mu = opts.get("decays", {}).get(j)
        out = []
        for d in range(DAYS):
            m = mu
            if opts.get("flip") and (d // 126) % 2 == 1:
                m = 0.0
            if decay_mu is not None and d >= 252:
                m = decay_mu * sd / math.sqrt(252)
            out.append(base[d] + m)
        key = "ABC"[j]
        rets[key] = out
        mus[key] = mu
    return rets, tuple("ABC"[j] for j in edged)


def run_once(name, seed, texture):
    rng = random.Random(seed)
    rets, edged = build_market(name, texture, rng)
    cost_side = COST_SIDE[SCENARIOS[name][1]]
    equity, peak, maxdd = 1000.0, 1000.0, 0.0
    costs_paid = 0.0
    book_rets, paper = [], []
    fwd = {k: [] for k in rets}
    eq_s = {k: 1.0 for k in rets}
    pk_s = {k: 1.0 for k in rets}
    dd_s = {k: 0.0 for k in rets}
    prev_w = {k: 0.0 for k in rets}
    cache = {"budget": 0.0,
             "limits": {k: FALLBACK_DD for k in rets}, "at": -99}
    breaker_wait, deployed_days = 0, 0
    t2_events = t3_events = 0
    target_vol = 0.010

    for d in range(DAYS):
        if d - cache["at"] >= RECOMPUTE:
            cache["budget"] = es_budget_fraction(paper)
            lims = {}
            for k in rets:
                try:
                    p95 = path_risk(fwd[k], seed=BASE_SEED).maxdd_p95
                    lims[k] = max(0.01, calculate(
                        fwd[k], bootstrap_p95=p95).binding_loss)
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
                     target_daily_vol=target_vol,
                     review_recorded=breaker_wait <= 0)]
        if tiers[0].action == "derisk":
            t2_events += 1
        if tiers[1].action == "halt_new":
            t3_events += 1
        mult = combined_multiplier(tiers)
        if breaker_wait > 0:
            breaker_wait -= 1

        weights = {k: sizes[k] * cache["budget"] * mult for k in rets}
        turnover = sum(abs(weights[k] - prev_w[k]) for k in rets)
        cost = turnover * cost_side
        costs_paid += cost * equity
        prev_w = weights
        if sum(weights.values()) > 0.05:
            deployed_days += 1

        day_ret = sum(weights[k] * rets[k][d] for k in rets) - cost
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
        if book_rets[-1] < -5 * target_vol:
            breaker_wait = 5

    oracle = 1000.0
    for d in range(DAYS):
        if edged:
            oracle *= 1 + sum(rets[k][d] for k in edged) / len(edged)
    return {"final": equity, "maxdd": maxdd, "oracle_final": oracle,
            "deployed_frac": deployed_days / DAYS,
            "costs_paid": costs_paid, "t2": t2_events, "t3": t3_events}


def main() -> None:
    textures = {k: load_texture(v) for k, v in TEXTURES.items()}
    results = {}
    for name, spec in SCENARIOS.items():
        tex = textures[spec[0]]
        runs = [run_once(name, BASE_SEED + i, tex) for i in range(SEEDS)]
        finals = sorted(r["final"] for r in runs)
        dds = sorted(r["maxdd"] for r in runs)
        captures = []
        for r in runs:
            op = r["oracle_final"] - 1000.0
            if op > 0:
                captures.append(max(0.0, r["final"] - 1000.0) / op)
        results[name] = {
            "final_median": round(statistics.median(finals), 2),
            "final_p10": round(finals[1], 2),
            "maxdd_median": round(statistics.median(dds), 4),
            "maxdd_worst": round(dds[-1], 4),
            "capture_median": (round(statistics.median(captures), 3)
                               if captures else None),
            "deployed_median": round(statistics.median(
                [r["deployed_frac"] for r in runs]), 3),
            "costs_median_gbp": round(statistics.median(
                [r["costs_paid"] for r in runs]), 2),
            "t2_median": statistics.median([r["t2"] for r in runs]),
            "t3_any": any(r["t3"] > 0 for r in runs),
        }
        r = results[name]
        print(f"{name:<12} median GBP {r['final_median']:>8.2f}  "
              f"p10 {r['final_p10']:>8.2f}  "
              f"maxDD {r['maxdd_median']:.1%} (worst "
              f"{r['maxdd_worst']:.1%})  capture {r['capture_median']}"
              f"  deployed {r['deployed_median']:.0%}  costs GBP "
              f"{r['costs_median_gbp']}", flush=True)

    out = {"seed_base": BASE_SEED, "seeds": SEEDS, "days": DAYS,
           "textures": TEXTURES, "cost_per_side": COST_SIDE,
           "t_r13": "semi-empirical design campaign; zero KC4 cost; "
                    "distributions and directions only; ladder lifted "
                    "in-sim; oracle gross and frictionless",
           "results": results}
    (REPO / "data" / "loop_state" / "sim_envelope_campaign2.json"
     ).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("\nwritten: data/loop_state/sim_envelope_campaign2.json")


if __name__ == "__main__":
    main()
