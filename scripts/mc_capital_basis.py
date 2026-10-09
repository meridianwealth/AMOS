r"""What should capital be TIED TO? — a research simulation for the rulings
sitting of 2026-10-09 (Hussain: "deployment should be tied to the strategies'
performance in terms of risk to reward ratios, winrate and other kpis ... I
need you to research on what capital gets tied to in trading systems").

    py -3.14 scripts/mc_capital_basis.py

RESEARCH RECORD ONLY. Nothing in the estate reads its output; it decides no
gate and moves no figure (HALT class 7: no new number in a decision path).

THREE PARTS, all seeded and deterministic:

  A. ALLOCATION RULES UNDER SMALL N. A planted population of strategies (half
     with no true edge) is gated on a backtest sample, then sized by five
     rules — the win-rate x reward:risk Kelly (f = p - q/b), a win-rate/RR
     screen at a fixed risk, plug-in mean/variance quarter-Kelly, the
     estate's evidence-shrunk quarter-Kelly (`testing/evidence_sizing.py`,
     CALLED, not restated) and an edge-blind volatility target — on the SAME
     sample (a reused holdout) and on a FRESH forward sample. Scored against
     the truth: capital placed on no-edge strategies, growth against the
     oracle quarter-Kelly, and how often a bet has NEGATIVE true growth.
  B. COST AGAINST SIZE, from the registry itself (`build_default_registry`,
     resolved as of 2026-10-09, buy + sell-to-close) — the U-shape every
     capacity analysis rests on: flat minimums make small tickets dear,
     measured impact (where registered) makes large ones dear.
  C. THE CIRCULARITY (cost depends on size, size on measured edge, measured
     edge on cost) settled the way capacity studies settle it: measure the
     GROSS per-trade edge, price net(A) from the registry at each notional,
     and iterate A <- min(cap, f(net(A)) x bankroll) from the venue minimum.

STATED, A PRIORI (grade E): the population (win rate U(0.30,0.70); true
expectancy 50% in U(-0.10,0] R and 50% in U(0,0.30] R; win sizes and losses
lognormal sigma 0.5, losses capped at 2R); the backtest gate (mean > 0 and
t > 1.0, deliberately loose — addendum 624 leans to power); the 1%-risk
constant of the screen and the vol target (common practitioner convention,
grade C, used as a comparator only); the trade counts swept.
"""
from __future__ import annotations

import json
import math
import sys
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing.evidence_sizing import _evidence_sizing  # noqa: E402

SEED = 20261009
OUT = REPO / "artifacts" / "capital_basis_2026-10-09"
N_CAND = 2000
NS = (5, 10, 20, 30, 60, 120)
TRUTH_DRAWS = 4000
F_GRID = np.linspace(0.0, 0.45, 181)
RISK_CONST = 0.01


# ---------------------------------------------------------------- part A
def draw_trades(rng, p, b, n):
    win = rng.random(n) < p
    w = b * rng.lognormal(-0.125, 0.5, n)          # mean of lognormal = 1
    l = np.minimum(rng.lognormal(-0.125, 0.5, n), 2.0)
    return np.where(win, w, -l)


def growth(r, f):
    x = 1.0 + f * r
    if np.any(x <= 0):
        return -np.inf
    return float(np.mean(np.log(x)))


def rules(sample):
    n = len(sample)
    m = float(sample.mean())
    v = float(sample.var(ddof=1)) if n > 1 else 0.0
    wins, losses = sample[sample > 0], sample[sample <= 0]
    p = len(wins) / n
    out = {}
    if len(wins) and len(losses):
        bhat = float(wins.mean()) / float(-losses.mean())
        out["winrate_rr_kelly"] = max(0.0, 0.25 * (p - (1 - p) / bhat))
        out["winrate_rr_screen"] = RISK_CONST if (p > 0.5 and bhat > 1.0) or (p * bhat - (1 - p) > 0) else 0.0
    elif len(wins):                                  # no losses seen: the KPI reads perfect
        out["winrate_rr_kelly"] = 0.25 * 1.0
        out["winrate_rr_screen"] = RISK_CONST
    else:
        out["winrate_rr_kelly"] = 0.0
        out["winrate_rr_screen"] = 0.0
    out["plugin_quarter_kelly"] = max(0.0, 0.25 * m / v) if v > 0 else 0.0
    es = _evidence_sizing(list(sample), floor=2)     # the estate's own, floor moved to see the curve
    out["estate_shrunk_kelly"] = es.sized_fraction if es.status == "SIZED" else 0.0
    out["estate_shrunk_kelly_floor30"] = out["estate_shrunk_kelly"] if n >= 30 else 0.0
    sd = math.sqrt(v) if v > 0 else 1.0
    out["vol_target_edge_blind"] = RISK_CONST / sd
    # every rule capped where the truth grid ends (no rule may bet past 0.45)
    return {k: min(x, 0.45) for k, x in out.items()}


def part_a(rng):
    res = {}
    pop = []
    for _ in range(N_CAND):
        p = rng.uniform(0.30, 0.70)
        e = rng.uniform(-0.10, 0.0) if rng.random() < 0.5 else rng.uniform(0.0, 0.30)
        b = (e + (1 - p)) / p
        truth = draw_trades(rng, p, b, TRUTH_DRAWS)
        x = 1.0 + np.outer(F_GRID, truth)
        g = np.where((x > 0).all(axis=1), np.log(np.clip(x, 1e-300, None)).mean(axis=1), -np.inf)
        full = float(F_GRID[int(np.argmax(g))])
        pop.append((p, b, truth, full, float(truth.mean())))
    for n in NS:
        cell = {}
        for arm in ("reused_sample", "fresh_forward"):
            acc = {}
            passed = 0
            for (p, b, truth, full, mu) in pop:
                bt = draw_trades(rng, p, b, n)
                sd = bt.std(ddof=1) if n > 1 else 0
                t = bt.mean() / (sd / math.sqrt(n)) if sd > 0 else 0.0
                if not (bt.mean() > 0 and t > 1.0):
                    continue
                passed += 1
                sample = bt if arm == "reused_sample" else draw_trades(rng, p, b, n)
                fs = rules(sample)
                f_or = 0.25 * full if mu > 0 else 0.0
                g_or = growth(truth, f_or)
                for k, f in fs.items():
                    a = acc.setdefault(k, {"cap": 0.0, "cap_noedge": 0.0, "g": 0.0,
                                           "g_or": 0.0, "neg": 0, "over2k": 0})
                    a["cap"] += f
                    a["cap_noedge"] += f if mu <= 0 else 0.0
                    gg = growth(truth, f)
                    a["g"] += gg
                    a["g_or"] += g_or
                    a["neg"] += int(gg < 0)
                    a["over2k"] += int(mu > 0 and f > 2 * full)
            cell[arm] = {"passed": passed, "rules": {
                k: {"share_of_capital_on_no_edge": round(a["cap_noedge"] / a["cap"], 3) if a["cap"] else None,
                    "growth_vs_oracle_quarter": round(a["g"] / a["g_or"], 3) if a["g_or"] else None,
                    "share_of_bets_negative_true_growth": round(a["neg"] / passed, 3),
                    "share_of_bets_past_2x_kelly": round(a["over2k"] / passed, 3),
                    "mean_fraction": round(a["cap"] / passed, 4)}
                for k, a in acc.items()}}
        res[str(n)] = cell
        print(f"n={n}: done", flush=True)
    return res


# ---------------------------------------------------------------- part B
SIZES = (25, 100, 500, 1_000, 2_500, 5_000, 10_000, 25_000, 50_000)
INSTRUMENTS = (("BTC-USD", "kraken", None), ("XRP-USD", "kraken", None),
               ("ISUS", "ibkr", None), ("CHFSGD.FOREX", "ibkr", None),
               ("MXNZAR.FOREX", "ibkr", None), ("AMD.US", "ibkr", 150.0))
AS_OF = date(2026, 10, 9)


def round_trip_bps(reg, inst, venue, size, px):
    tot = 0.0
    for side in ("BUY", "SELL_TO_CLOSE"):
        est = reg.resolve(instrument_id=inst, venue_id=venue,
                          account_class="retail_spot", side=side,
                          size_usd=float(size), as_of_timestamp=AS_OF,
                          share_price_usd=px)
        tot += est.total_bps
    return tot


def part_b():
    from adaptive_apex.execution.cost_registry import build_default_registry
    reg = build_default_registry()
    out = {}
    for inst, venue, px in INSTRUMENTS:
        row = {}
        for s in SIZES:
            try:
                row[str(s)] = round(round_trip_bps(reg, inst, venue, s, px), 2)
            except Exception as exc:                  # a refusal is a reading
                row[str(s)] = f"REFUSED: {type(exc).__name__}"
        out[f"{inst}@{venue}" + (f" (share price {px} USD, a priori)" if px else "")] = row
    return out, reg


# ---------------------------------------------------------------- part C
def _series(mean, sd, n):
    half = n // 2
    dev = sd * math.sqrt((n - 1) / n)
    out = [mean + dev] * half + [mean - dev] * (n - half)
    if n % 2:
        out[-1] = mean * n - sum(out[:-1])
    return out


def part_c(reg):
    """Gross per-trade edge g (fraction of notional), per-trade sd s, n trades.
    net(A) = g - rt_cost(A); the size the evidence would give at notional A is
    S(A) = min(B, f(net(A)) x B). Two ways to settle the circularity:
      * ITERATE FROM THE PILOT: A <- S(A) from the venue minimum. On a venue
        with a flat minimum this can stick at the pilot: the pilot's own cost
        makes the edge read negative, so the size never grows (the TRAP).
      * GRID FIXED POINT: evaluate S over a notional grid and take the
        largest A with S(A) >= A (self-consistent: the evidence at that
        size's own cost supports at least that size)."""
    grid = [25.0 * (1.25 ** k) for k in range(0, 40)]
    cases = []
    for inst, venue, px in (("XRP-USD", "kraken", None), ("ISUS", "ibkr", None),
                            ("CHFSGD.FOREX", "ibkr", None)):
        for g_bps in (100.0, 250.0, 500.0):
            for bank in (1_000, 10_000, 50_000):
                s, n = 0.04, 60                         # 4% per-trade sd, 60 trades: a priori

                def S(a):
                    c = round_trip_bps(reg, inst, venue, a, px) / 1e4
                    es = _evidence_sizing(_series(g_bps / 1e4 - c, s, n))
                    f = es.sized_fraction if es.status == "SIZED" else 0.0
                    return min(bank, f * bank)
                a = 25.0
                for _ in range(40):
                    a_new = max(25.0, S(a))
                    if abs(a_new - a) < 0.01:
                        break
                    a = a_new
                iterate_from_pilot = round(a, 2) if S(a) >= 25.0 else "NOT VIABLE (stuck at pilot)"
                ok = [x for x in grid if x <= bank and S(x) >= x]
                fixed = round(max(ok), 2) if ok else None
                cases.append({"instrument": inst, "venue": venue,
                              "gross_edge_bps_per_round_trip": g_bps, "bankroll": bank,
                              "iterate_from_pilot": iterate_from_pilot,
                              "grid_fixed_point": fixed if fixed else "NOT VIABLE at any size <= bankroll",
                              "smallest_self_consistent": round(min(ok), 2) if ok else None,
                              "net_bps_at_fixed_point": (round(g_bps - round_trip_bps(reg, inst, venue, fixed, px), 1)
                                                         if fixed else None)})
    return cases


def main() -> int:
    rng = np.random.default_rng(SEED)
    OUT.mkdir(parents=True, exist_ok=True)
    b, reg = part_b()
    c = part_c(reg)
    a = part_a(rng)
    rec = {"seed": SEED, "status": "RESEARCH RECORD — no decision path reads it",
           "A_allocation_rules_small_n": a, "B_round_trip_bps_by_notional_usd": b,
           "C_fixed_point_size": c}
    (OUT / "mc_capital_basis.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(json.dumps(b, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
