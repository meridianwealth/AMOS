"""Design simulation — the dynamic envelope managing GBP 1,000.

T-R13 applies verbatim: logged with its seed and parameters, ZERO KC4
cost, and levels do NOT transfer to real instruments — directions only.
The §21 ladder is lifted INSIDE THE SIMULATION ONLY (as if a Micro
ceiling were ruled) so the envelope's behaviour is visible; in the real
estate the ceiling is currently zero.

Planted truth (seed 20260901): three strategies over ~2 trading years —
* GENUINE : a real edge (~0.55 ann. Sharpe planted);
* NOISE   : exactly zero edge (the false-sizing residual on display);
* DECAYER : a real edge for year one, then the edge dies; a −6% crash
            day is planted at day 380 to exercise the circuit breaker;
            an operational parity fault is injected at day 470 to
            exercise Tier 1.

Every sizing, de-risk and halt below comes from the SHIPPED modules
(`dynamic_envelope`, `risk_switches`) — the sim contains no second
implementation of anything.
"""

from __future__ import annotations

import json
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research.drawdown_limit import (       # noqa: E402
    DrawdownLimitMisuse, calculate)
from adaptive_apex.research.monte_carlo import path_risk  # noqa: E402
from adaptive_apex.testing.dynamic_envelope import (      # noqa: E402
    drawdown_multiplier, es_budget_fraction, kelly_fraction)
from adaptive_apex.testing.risk_switches import (         # noqa: E402
    combined_multiplier, evaluate_circuit_breaker, evaluate_risk_tier,
    trip_operational)

SEED = 20260901
START_GBP = 1000.0
DAYS = 504
FALLBACK_DD_LIMIT = 0.20   # only until R-CL-16 can calculate (n>=60)


def ruled_limit(fwd_returns, seed):
    """The REAL R-CL-16 machinery per strategy where it can compute;
    the fallback stands in below the resampler's own floor."""
    try:
        p95 = path_risk(list(fwd_returns), seed=seed).maxdd_p95
        return calculate(list(fwd_returns),
                         bootstrap_p95=p95).binding_loss
    except Exception:
        return FALLBACK_DD_LIMIT
TARGET_DAILY_VOL = 0.010   # book target vol for the breaker's sigma


def main() -> None:
    rng = random.Random(SEED)
    # planted per-strategy daily returns
    genuine = [rng.gauss(0.00035, 0.010) for _ in range(DAYS)]
    noise = [rng.gauss(0.0, 0.010) for _ in range(DAYS)]
    decayer = [rng.gauss(0.00045, 0.012) if d < 252 else
               rng.gauss(-0.0002, 0.012) for d in range(DAYS)]
    decayer[380] = -0.06          # the planted crash day

    equity, peak = START_GBP, START_GBP
    book_rets, events, stages = [], [], []
    paper_rets = []   # the T1 evidence book: equal-weight paper returns
                      # (the sim's first run proved a live-only feed
                      # deadlocks at zero — the wiring note in the
                      # engine's docstring is that finding)
    fwd = {"GENUINE": [], "NOISE": [], "DECAYER": []}
    rets = {"GENUINE": genuine, "NOISE": noise, "DECAYER": decayer}
    dd_strat = {k: 0.0 for k in rets}
    peak_strat = {k: 1.0 for k in rets}
    eq_strat = {k: 1.0 for k in rets}
    breaker_wait = 0
    killed = False
    # ruled computations cached at a monthly cadence (21 bars) — the
    # sim's first run took thousands of 10k-path resamples; monthly is
    # also the operationally realistic recomputation rhythm (T-R6's own
    # review cadence)
    cache = {"budget": 0.0, "limits": {k: FALLBACK_DD_LIMIT
                                       for k in rets}, "at": -99}

    def snap(day, label):
        sizes = {}
        for k in rets:
            kf = kelly_fraction(fwd[k])
            if kf is None:
                sizes[k] = None
            else:
                dm = drawdown_multiplier(current_drawdown=dd_strat[k],
                                         ruled_limit=cache["limits"][k])
                sizes[k] = round(min(kf * dm, 1.0), 3)
        stages.append({"day": day, "label": label,
                       "equity_gbp": round(equity, 2),
                       "budget_fraction": cache["budget"],
                       "sizes": sizes})

    snap(0, "Stage 0 — admission: no forward history")

    for d in range(DAYS):
        if killed:
            book_rets.append(0.0)
            continue
        # engine inputs from FORWARD EVIDENCE: the paper book, with
        # the ruled computations refreshed monthly
        if d - cache["at"] >= 21:
            cache["budget"] = es_budget_fraction(paper_rets)
            cache["limits"] = {k: ruled_limit(fwd[k], SEED)
                               for k in rets}
            cache["at"] = d
        budget = cache["budget"]
        sizes = {}
        for k in rets:
            kf = kelly_fraction(fwd[k])
            dm = drawdown_multiplier(current_drawdown=dd_strat[k],
                                     ruled_limit=cache["limits"][k])
            sizes[k] = min((kf or 0.0) * dm, 1.0)
        total = sum(sizes.values())
        if total > 1.0:
            sizes = {k: v / total for k, v in sizes.items()}

        book_dd = 1.0 - equity / peak
        tiers = [evaluate_risk_tier(book_drawdown=book_dd,
                                    ruled_dd_limit=FALLBACK_DD_LIMIT,
                                    es_used_fraction=min(total, 1.0)),
                 evaluate_circuit_breaker(
                     day_return=book_rets[-1] if book_rets else 0.0,
                     target_daily_vol=TARGET_DAILY_VOL,
                     review_recorded=breaker_wait <= 0)]
        mult = combined_multiplier(tiers)
        for t in tiers:
            if t.action != "none" and t.multiplier < 1.0:
                if not events or events[-1]["reason"] != t.reason:
                    events.append({"day": d, "tier": t.tier,
                                   "reason": t.reason})
        if breaker_wait > 0:
            breaker_wait -= 1     # the operator's review, simulated

        # the day happens
        day_ret = sum(sizes[k] * rets[k][d] for k in rets) \
            * budget * mult
        equity *= (1 + day_ret)
        peak = max(peak, equity)
        book_rets.append(day_ret)
        paper_rets.append(sum(rets[k][d] for k in rets) / len(rets))
        for k in rets:
            fwd[k].append(rets[k][d])
            eq_strat[k] *= (1 + rets[k][d])
            peak_strat[k] = max(peak_strat[k], eq_strat[k])
            dd_strat[k] = 1.0 - eq_strat[k] / peak_strat[k]

        if book_rets and book_rets[-1] < -5 * TARGET_DAILY_VOL:
            breaker_wait = 5      # five days until the review lands

        if d == 469:              # the planted operational fault
            s = trip_operational(
                "parity_defect",
                detail="planted: a signal flipped on recomputation",
                kill_switch_path=REPO / "data" / "loop_state" /
                "sim_kill_switch.json")
            events.append({"day": d, "tier": 1, "reason": s.reason})
            killed = True

        if d in (29, 100, 260, 385, 470, DAYS - 1):
            labels = {29: "Stage 1 — the evidence floor (day 30)",
                      100: "Stage 2 — normal operation",
                      260: "Stage 3 — the decayer's edge has died",
                      385: "Stage 4 — after the planted crash day",
                      470: "Stage 5 — after the operational kill",
                      DAYS - 1: "Stage 6 — final accounting"}
            snap(d + 1, labels[d])

    out = {"seed": SEED, "params": {"start_gbp": START_GBP,
                                    "days": DAYS,
                                    "ruled_dd_limit": "R-CL-16 calculated per strategy; 0.20 fallback below n=60",
                                    "target_daily_vol": TARGET_DAILY_VOL},
           "t_r13": "design simulation; zero KC4 cost; levels do not "
                    "transfer — directions only; ladder lifted in-sim",
           "stages": stages, "events": events[:30],
           "final_equity_gbp": round(equity, 2)}
    path = REPO / "data" / "loop_state" / "sim_envelope_1000.json"
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    for s in stages:
        print(f"{s['label']}: GBP {s['equity_gbp']:.2f}  "
              f"budget={s['budget_fraction']}  sizes={s['sizes']}")
    print(f"\nevents ({len(events)}):")
    for e in events[:12]:
        print(f"  day {e['day']:>3}  T{e['tier']}  {e['reason'][:90]}")
    print(f"\nfinal: GBP {equity:.2f}")


if __name__ == "__main__":
    main()
