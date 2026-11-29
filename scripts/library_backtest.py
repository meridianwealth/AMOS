"""Run a library strategy against its RULED basket, through the estate's own
measurement apparatus, and RECORD the outcome — kill or otherwise.

**WHY THIS SCRIPT EXISTS, AND WHAT IT REFUSES TO DO.**

On 2026-08-21 S076 was "tested" against fifteen Islamic ETFs that happened to
be on disk. Its scorecard cell `Feasibility 1 — exact instrument(s)` had said,
since 2026-07-31 and under Hussain's ruling, *"basket = S096's basket
(SPY/EFA/IEF/GSG/VNQ), ADOPTED"*. The measurement that followed was not a weak
result for S076; **it was not a result for S076 at all.**

So this script takes the basket FROM THE LIBRARY and refuses to run against a
strategy whose basket is unresolved. A universe chosen by the tester is the
tester's opinion, not the record's.

**IT ALSO REFUSES TO REPORT ONE CONFIGURATION.** Every rule here is swept over
a grid and every configuration is kept, winners and losers, because that is
what `pbo` and `deflated_t_stat` need in order to deflate for the search. A
single-configuration run cannot be overfit by selection and cannot be shown
not to have been either.

DETERMINISM
===========
No clock in any decision path — `recorded_on` is threaded by the caller. No
randomness anywhere. The grid is fixed and sorted.

Usage:
    python scripts/library_backtest.py S207 --recorded-on 2026-08-21
    python scripts/library_backtest.py --all --recorded-on 2026-08-21
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import pathlib
import subprocess
import sys
from dataclasses import dataclass

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.research import measurement_runner as mr  # noqa: E402
from adaptive_apex.research.backtest_costs import price_window  # noqa: E402
from adaptive_apex.research.evidence_collector import (  # noqa: E402
    EvidenceCollector, sweep,
)
from adaptive_apex.research import strategy_library as sl  # noqa: E402
from adaptive_apex.research.hansen_spa import (  # noqa: E402
    KC4_BLOCK_LENGTH, KC4_RESAMPLES, KC4_SEED,
    KC4_SIGNIFICANCE_LEVEL, kc4_verdict, spa_test,
)
from adaptive_apex.strategy_testing.kill_criteria import (  # noqa: E402
    KC1_MULTIPLE, evaluate_kill_criteria,
)
from adaptive_apex.research.stepping_view import StepView as _StepView  # F199 / CL-851 (a)  # noqa: E402

#: KC4's SPA parameters. **PRE-REGISTERED HERE, before any candidate's score
#: was known to this script**, and chosen on published convention rather than
#: on anything measured: 5-period expected block length for daily data,
#: 10,000 resamples so the smallest reportable p-value is 1e-4, and a fixed
#: seed so a run is reproducible.
#:
#: **THE LEVEL IS NOT AMONG THEM.** R-KILL-2 leaves the significance level
#: unruled and `spa_test` renders no verdict; these are the parameters needed
#: to COMPUTE the p-value, not to judge it.
#:
#: `k` is not a parameter either: the pool is the sweep's own configurations,
#: whose series this script records. R-KILL-2's blocker — *"most of the 45 do
#: not regenerate"* — is historical, and does not bind a run that keeps its
#: own pool.
#: ~~pre-registered here~~ — **RULED 2026-08-22 by R-KILL-4** and now
#: read from `hansen_spa` so there is one source for the figures.
SPA_BLOCK_LENGTH = KC4_BLOCK_LENGTH
SPA_RESAMPLES = KC4_RESAMPLES
SPA_SEED = KC4_SEED

#: Measured live from IBKR's Client Portal Gateway on 2026-08-21: median
#: half-spread 0.51bp across the basket (SPY 0.13, EFA 0.92, VNQ 1.02,
#: IEF 1.08, GSG 2.95 full-spread) plus IBKR's published 5bp commission.
#:
#: **INTERIM, and the sample is the reason.** Eleven snapshots over roughly
#: forty seconds, four of five instruments returning an identical spread on
#: every one — which reads like a static or delayed feed rather than live
#: streaming. It is a real measurement where `Roll` gave a fabricated one
#: (Roll put SPY at 38.6bp/side against a true ~0.13), but it is one moment,
#: and spreads widen exactly when a trend strategy exits.
#: **COST IS RESOLVED THROUGH `cost_registry` WHERE IT CAN BE (R-002).**
#: ~~ROUND_TRIP_BPS = 11.02~~ — struck 2026-08-25. This script declared its own
#: constant while CLAUDE.md names the registry "the single source". Two sources
#: for one fact is the defect the registry was rebuilt to remove.
#:
#: **THE REGISTRY HAS NO US-EQUITY SCHEDULE AT ALL**, so coverage here is
#: ZERO and the run says so rather than implying a resolved figure. Registering
#: one would mean inventing IBKR's historical fee schedule, which is worse than
#: an interim that declares itself.
INTERIM_PER_SIDE_BPS = 5.51
INTERIM_BASIS = ("IBKR_US_EQUITY@interim-2026-08-21: median half-spread 0.51bp "
                 "measured live across the basket plus IBKR's published 5bp "
                 "commission. ONE MOMENT's snapshot - eleven readings over "
                 "~40 seconds, four of five instruments identical on every "
                 "one, which reads like a static feed; and spreads widen "
                 "exactly when a trend strategy exits")
COST_MODEL_VERSION = "IBKR_US_EQUITY@interim-2026-08-21 (11.02bp round trip)"

#: Portfolio-level KC1 for always-invested strategies.
PORTFOLIO_KC1 = {}

BASKET_CSV = REPO_ROOT / "artifacts" / "gtaa5_basket_prices_raw.csv"

#: The parameter grids. Fixed, sorted, and swept in full.
GRIDS = {
    "donchian": [(e, x) for e in (10, 20, 40, 60) for x in (5, 10, 20, 40)
                 if x <= e],
    #: S096 is Faber's rule on its own clock: a 10-MONTH MA over MONTH-END
    #: closes. A 200-day daily approximation is a different rule that happens
    #: to look similar, and testing it as Faber's would be testing a strategy
    #: as something it is not.
    "faber_monthly": [(n,) for n in (6, 8, 10, 12, 14)],
    "stretch": [(n, k) for n in (20, 50, 100) for k in (5, 10, 15)],
    "erc": [(n,) for n in (20, 60, 120, 250)],
}

#: The widest lookback in any grid. Every configuration starts here so all
#: trials cover identical bars — `pbo`'s own precondition, and it refuses
#: rather than comparing windows.
WARMUP = 250


class BasketAbsent(Exception):
    """The ruled basket is not in the price file."""

_COST_BASIS = None


def _price_cost(dates, instrument_id="SPY", known_by=None) -> None:
    """Resolve this run's cost through the registry. **Called once.**

    The registry holds NO US-equity schedule, so this resolves nothing and
    counts every bar as assumed. That zero is the honest output: it names the
    gap instead of implying a figure came from the single source.
    """
    global _COST_BASIS
    _COST_BASIS = price_window(
        instrument_id=instrument_id, venue_id="ibkr",
        account_class="retail_spot", dates=dates, size_usd=10_000.0,
        interim_per_side_bps=INTERIM_PER_SIDE_BPS,
        interim_basis=INTERIM_BASIS,
        known_by=known_by)                                # CL-222


def _round_trip() -> float:
    """Round-trip bps. **Raises before pricing** — a figure available
    beforehand would be the default this replaced."""
    if _COST_BASIS is None:
        raise RuntimeError(
            "cost has not been resolved for this run; call _price_cost(dates) "
            "before any cost site reads a rate")
    return _COST_BASIS.round_trip_bps


def load_basket() -> tuple:
    rows, head = {}, None
    with BASKET_CSV.open(newline="", encoding="utf-8") as f:
        rd = csv.reader(f)
        head = next(rd)[1:]
        for r in rd:
            rows[r[0]] = {c: (float(v) if v else None)
                          for c, v in zip(head, r[1:])}
    return rows, head, sorted(rows)


@dataclass(frozen=True)
class Row:
    """A holdout row. Both anchors, because they differ by design: the signal
    is actionable on one bar and earns its return on the next."""
    information_anchor: float
    resolved_at: float


# ── the rules ────────────────────────────────────────────────────────────
#
# Each returns a POSITION (0 or 1) per bar for one asset. Portfolio and cost
# handling is shared, so a rule cannot quietly account for cost differently
# from its siblings.

def rule_donchian(series, i, entry_n, exit_n, pos):
    hi = max(p for _, p in series[i - entry_n:i])
    lo = min(p for _, p in series[i - exit_n:i])
    p = series[i][1]
    if not pos and p > hi:
        return 1
    if pos and p < lo:
        return 0
    return pos


def month_ends(series):
    """Indices of the last bar in each calendar month."""
    out, prev = [], None
    for i, (d, _) in enumerate(series):
        key = d[:7]
        if prev is not None and key != prev:
            out.append(i - 1)
        prev = key
    return out


def rule_faber_monthly(series, i, n, pos, _ends=None):
    """S096: hold while the month-end close is above its own 10-month MA.

    Evaluated ONLY on month ends; between them the position is held. That is
    the rule's actual turnover, and a daily re-evaluation would invent
    trades Faber's rule never makes.
    """
    ends = _ends if _ends is not None else month_ends(series)
    if i not in ends:
        return pos
    prior = [e for e in ends if e <= i][-(n + 1):]
    if len(prior) <= n:
        return pos
    ma = sum(series[e][1] for e in prior[:-1]) / n
    return 1 if series[i][1] > ma else 0


def inverse_vol_weights(rows, tickers, dates, i_by_t, n):
    """S207: weights inversely proportional to trailing realised volatility,
    normalised to sum to one. **This is a WEIGHT rule, not a position rule**,
    which is why it does not go through `RULES` — forcing it into the binary
    shape would have made risk parity into a timing strategy, which is
    precisely what S207 is defined AGAINST ("weighted by inverse historical
    volatility rather than binary MA-timing")."""
    import statistics as _st
    vols = {}
    for t, (series, i) in i_by_t.items():
        if i is None or i < n + 1:
            continue
        w = [math.log(series[j][1] / series[j - 1][1])
             for j in range(i - n + 1, i + 1)]
        sd = _st.pstdev(w)
        if sd > 0:
            vols[t] = 1.0 / sd
    total = sum(vols.values())
    return {t: v / total for t, v in vols.items()} if total else {}


def rule_stretch(series, i, n, k, pos):
    """MAF04: buy when price is stretched BELOW its MA by k percent; exit at
    the MA. Mean reversion, so the entry and exit are asymmetric by design."""
    ma = sum(p for _, p in series[i - n:i]) / n
    p = series[i][1]
    if not pos and p < ma * (1 - k / 100.0):
        return 1
    if pos and p >= ma:
        return 0
    return pos


RULES = {"donchian": rule_donchian, "faber_monthly": rule_faber_monthly,
         "stretch": rule_stretch}


def positions(series, rule, params):
    """Position per bar index, from WARMUP onward."""
    fn = RULES[rule]
    out, pos = {}, 0
    for i in range(WARMUP, len(series)):
        pos = fn(_StepView(series, i), i, *params, pos)
        out[i] = pos
    return out


def trades_from(series, pos_by_bar, cost_side):
    """Closed-trade ledger in `kill_criteria`'s own shape, cost carried on
    the fill leg it belongs to — never applied twice."""
    trades, entry_bar = [], None
    for i in sorted(pos_by_bar):
        p = pos_by_bar[i]
        if p and entry_bar is None:
            entry_bar = i
        elif not p and entry_bar is not None:
            trades.append({
                "entry_bar_index": entry_bar,
                "exit_bar_index": i,
                "entry_fill_price": series[entry_bar][1] * (1 + cost_side),
                "exit_fill_price": series[i][1] * (1 - cost_side),
            })
            entry_bar = None
    return trades


def erc_returns(rows, tickers, dates, n):
    """S207: monthly-rebalanced inverse-vol portfolio, always invested."""
    per = {t: [(d, rows[d][t]) for d in dates if rows[d].get(t)]
           for t in tickers}
    idx = {t: {d: i for i, (d, _) in enumerate(s)} for t, s in per.items()}
    ends = set(month_ends(per[tickers[0]]))
    cost, weights, out = _round_trip() / 10_000, {}, []
    n_bars = max(len(s) for s in per.values())
    for i in range(WARMUP, n_bars):
        day = 0.0
        for t, w in weights.items():
            s = per[t]
            if i < len(s) and i > 0:
                day += w * math.log(s[i][1] / s[i - 1][1])
        if i in ends:
            new = inverse_vol_weights(
                rows, tickers, dates,
                {t: (per[t], i if i < len(per[t]) else None) for t in tickers}, n)
            turnover = sum(abs(new.get(t, 0) - weights.get(t, 0))
                           for t in set(new) | set(weights))
            day -= turnover * cost / 2
            weights = new
        out.append(day)
    return out


def portfolio_returns(rows, tickers, dates, rule, params):
    """Equal-weight across the basket. Cost charged on the bar position
    changes, which is the bar it is actually paid."""
    cost = _round_trip() / 10_000
    per = {}
    for t in tickers:
        s = [(d, rows[d][t]) for d in dates if rows[d].get(t)]
        if len(s) <= WARMUP:
            continue
        per[t] = (s, positions(s, rule, params))
    out = []
    n_bars = max((len(s) for s, _ in per.values()), default=0)
    for i in range(WARMUP, n_bars):
        day, n = 0.0, 0
        for t, (s, pos) in per.items():
            if i >= len(s) or i - 1 < 0:
                continue
            held = pos.get(i - 1, 0)
            r = math.log(s[i][1] / s[i - 1][1]) if held else 0.0
            if pos.get(i, 0) != held:
                r -= cost / 2
            day += r
            n += 1
        if n:
            out.append(day / n)
    return out


def basket_of(strategy) -> list:
    """The RULED instruments, parsed from the library cell. Never guessed."""
    if not strategy.instruments_ruled:
        raise BasketAbsent(
            f"{strategy.strategy_id}: Feasibility 1 records no RESOLVED "
            "basket. Choosing one here would substitute the tester's "
            "universe for the record's, which is the error this script "
            "exists to prevent.")
    text = str(strategy.instruments)
    known = ["SPY", "EFA", "IEF", "GSG", "VNQ"]
    found = [t for t in known if t in text]
    if not found:
        raise BasketAbsent(
            f"{strategy.strategy_id}: basket is RESOLVED but names no "
            f"instrument this script holds prices for — {text[:120]}")
    return found


def snapshot_hash() -> str:
    return hashlib.sha256(BASKET_CSV.read_bytes()).hexdigest()


def code_hash() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT,
            text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return "unknown"


def run_spa(sid, evaluated, base_key):
    """KC4 on the sweep's own pool. **The pool is series, never a count.**

    `evaluated` is config_id -> return series, built ONCE in `run_one` and
    shared with the sweep. `EvidenceCollector.trials` drops the config id in
    its public accessor, and reaching into its privates to recover one would
    couple this script to the collector's internals.
    """
    pool = {k: v for k, v in evaluated.items() if k != base_key}
    if base_key not in evaluated or not pool:
        return None
    return spa_test(candidate=sid, candidate_returns=evaluated[base_key],
                    pool_returns=pool, block_length=SPA_BLOCK_LENGTH,
                    resamples=SPA_RESAMPLES, seed=SPA_SEED)


def run_one(strategy, rule, grid_name, recorded_on: str) -> dict:
    rows, head, dates = load_basket()
    tickers = basket_of(strategy)
    grid = {f"{grid_name}{i}": p for i, p in enumerate(GRIDS[grid_name])}
    sid, run_id = strategy.strategy_id, f"{strategy.strategy_id}-gtaa5-{recorded_on}"

    if rule == "erc":
        def _eval(p):
            return erc_returns(rows, tickers, dates, *p)
    else:
        def _eval(p):
            return portfolio_returns(rows, tickers, dates, rule, p)

    # Evaluated ONCE, then shared: the sweep records every configuration and
    # SPA deflates against the same pool. Two evaluations would risk the two
    # disagreeing about what was compared.
    _price_cost(dates, known_by=recorded_on)
    evaluated = {k: _eval(v) for k, v in sorted(grid.items())}
    collector = sweep(strategy_id=sid, run_id=run_id, configurations=grid,
                      evaluate=lambda p: evaluated[
                          next(k for k, v in grid.items() if v == p)])

    base_params = CANDIDATE[strategy.strategy_id]
    base_key = next(k for k, v in grid.items() if v == base_params)
    base = evaluated[base_key]
    for i, r in enumerate(base):
        collector.observe(index=i, ret=r)
    collector.reserve_holdout(
        [Row(float(i), float(i + 1)) for i in range(len(base))], fraction=0.25)

    kc_rows, cost_side = [], _round_trip() / 20_000

    if rule == "erc":
        # **NO TRADE LEDGER EXISTS FOR AN ALWAYS-INVESTED STRATEGY.** The
        # first draft borrowed `faber_monthly`'s ledger to fill this in,
        # which produced a KC1 for a rule S207 does not run — a WRONG number
        # rather than a missing one, and the worse of the two. KC1 is
        # return-per-maxDD, so it is computed on the portfolio curve against
        # an equal-weight buy-and-hold of the same basket over the same bars.
        def _rpm(rets):
            curve, lvl = [1.0], 1.0
            for r in rets:
                lvl *= math.exp(r)
                curve.append(lvl)
            peak, dd = curve[0], 0.0
            for v in curve:
                peak = max(peak, v)
                dd = max(dd, (peak - v) / peak if peak else 0.0)
            return ((curve[-1] - 1.0) / dd) if dd > 0 else None

        eq = []
        per = {t: [(d, rows[d][t]) for d in dates if rows[d].get(t)]
               for t in tickers}
        n_bars = max(len(v) for v in per.values())
        for i in range(WARMUP, n_bars):
            day, n = 0.0, 0
            for t in tickers:
                sr = per[t]
                if 0 < i < len(sr):
                    day += math.log(sr[i][1] / sr[i - 1][1]); n += 1
            if n:
                eq.append(day / n)
        strat_rpm, bh_rpm = _rpm(base), _rpm(eq)
        ratio = (strat_rpm / bh_rpm) if (strat_rpm and bh_rpm and bh_rpm > 0) else None
        print(f"  KC1 (portfolio vs equal-weight B&H): strat r/DD="
              f"{None if strat_rpm is None else round(strat_rpm, 2)} "
              f"bh={None if bh_rpm is None else round(bh_rpm, 2)} "
              f"ratio={None if ratio is None else round(ratio, 3)} "
              f"pass={bool(ratio and ratio >= KC1_MULTIPLE)}")
        PORTFOLIO_KC1[sid] = (strat_rpm, bh_rpm, ratio)

    # **KC5 IS NOT EVALUATED FOR A PORTFOLIO-CONSTRUCTION STRATEGY, and that
    # is reported rather than failed.** KC5 asks whether an edge survives
    # across a universe of assets. S207's edge IS the weighting ACROSS the
    # basket — applied to one asset, inverse-vol weighting reduces to holding
    # that asset, so a per-asset verdict compares buy-and-hold with itself.
    # Recording those degenerate verdicts would produce "KC5 FAIL: 0 of 3
    # votes", which reads as evidence against the strategy when it is only
    # evidence that the criterion does not apply in this shape.
    for t in (tickers if rule != "erc" else []):
        s = [(d, rows[d][t]) for d in dates if rows[d].get(t)]
        dated = {d: math.log(s[i][1] / s[i - 1][1])
                 for i, (d, _) in enumerate(s) if i}
        kc = evaluate_kill_criteria(
            candidate=t, validator_asset=tickers[0],
            trades=trades_from(s, positions(s, rule, base_params), cost_side),
            closes=[p for _, p in s])
        kc_rows.append((t, kc))
        collector.record_asset(asset=t, cleared_kc1=bool(kc.kc1_pass),
                               returns=dated, history_length=len(dated))

    if not kc_rows:
        pk = PORTFOLIO_KC1.get(sid, (None, None, None))
        out = collector.to_output(
            walk_forward_steps=5, walk_forward_purge=5, walk_forward_embargo=5,
            kill_criteria_result={
                "kc1_ratio":
                    f"KC1 {'PASS' if (pk[2] and pk[2] >= KC1_MULTIPLE) else 'FAIL'}: "
                    f"portfolio return-per-maxDD {None if pk[0] is None else round(pk[0], 2)} "
                    f"vs equal-weight buy-and-hold {None if pk[1] is None else round(pk[1], 2)}"
                    f" = {None if pk[2] is None else round(pk[2], 3)}x "
                    f"against the {KC1_MULTIPLE}x floor. Measured on the "
                    f"PORTFOLIO curve: an always-invested weighted strategy "
                    f"has no closed-trade ledger.",
                "kc2_ratio": "KC2 not evaluated: no trade ledger",
                "kc3_ratio":
                    "KC3 not evaluated: no closed-trade ledger to remove an "
                    "episode from",
            })
        result, path = mr.run_and_record(
            out, recorded_on=recorded_on,
            window_start=dates[0], window_end=dates[-1],
            cost_model_version=_COST_BASIS.summary(),
            benchmark_version=f"equal-weight buy-and-hold {'/'.join(tickers)}",
            data_snapshot_hash=snapshot_hash(), code_hash=code_hash())
        return {"result": result, "path": path, "kc": [],
                "params": base_params, "tickers": tickers,
                "spa": run_spa(sid, evaluated, base_key)}

    primary = kc_rows[0][1]
    out = collector.to_output(
        walk_forward_steps=5, walk_forward_purge=5, walk_forward_embargo=5,
        kill_criteria_result={
            "kc1_ratio":
                f"KC1 {'PASS' if primary.kc1_pass else 'FAIL'}: ratio "
                f"{primary.kc1_ratio if primary.kc1_ratio is None else round(primary.kc1_ratio, 3)}"
                f" vs {KC1_MULTIPLE}x floor, per-asset "
                + ", ".join(f"{t}={None if k.kc1_ratio is None else round(k.kc1_ratio, 2)}"
                            for t, k in kc_rows),
            "kc2_ratio":
                f"KC2 {'PASS' if primary.kc2_pass else 'FAIL'}: ratio "
                f"{primary.kc2_ratio if primary.kc2_ratio is None else round(primary.kc2_ratio, 3)}",
            "kc3_ratio":
                (f"KC3 {'PASS' if primary.kc3_pass else 'FAIL'}"
                 if primary.kc3_evaluated else
                 "KC3 not evaluated: no drawdown-avoidance episode found"),
        })

    result, path = mr.run_and_record(
        out, recorded_on=recorded_on,
        window_start=dates[0], window_end=dates[-1],
        cost_model_version=_COST_BASIS.summary(),
        benchmark_version=f"buy-and-hold {'/'.join(tickers)}, same window",
        data_snapshot_hash=snapshot_hash(), code_hash=code_hash())
    return {"result": result, "path": path, "kc": kc_rows,
            "params": base_params, "tickers": tickers,
            "spa": run_spa(sid, evaluated, base_key)}


#: The PRE-REGISTERED configuration each strategy is judged on — its own
#: classic parameterisation, fixed before the sweep runs. Taking the grid's
#: middle element (as the first draft did) makes the candidate an artefact of
#: how the grid was written.
CANDIDATE = {
    "S076": (20, 10),    # classic Donchian 20/10
    "S096": (10,),       # Faber's 10-month MA, from the paper
    "MAF04": (50, 10),   # 50-bar MA, 10% stretch
    "S207": (60,),       # 60-bar trailing vol for the inverse-vol weights
}

#: strategy_id -> (rule, grid). Each mapping is the SPEC's own mechanism,
#: not a nearest-fit: S096 is Faber's 10-month MA timing rule, MAF05 is the
#: same MA read as support, MAF04 is stretch-below-MA mean reversion.
PLAN = {
    "S076": ("donchian", "donchian"),
    "S096": ("faber_monthly", "faber_monthly"),
    "S207": ("erc", "erc"),
    # MAF05 — "MA as dynamic support/resistance; buy bounces off the MA in
    # uptrend" — is DELIBERATELY ABSENT. A "bounce" needs a touch tolerance,
    # a confirmation and an uptrend definition, none of which its spec gives,
    # and on 2026-08-21 it was first run as an exact copy of S096's rule.
    # That produced byte-identical results for two different strategies,
    # which is this script's own stated failure mode. It stays unmapped until
    # its mechanism is specified rather than inferred.
    "MAF04": ("stretch", "stretch"),
}


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("strategy_id", nargs="?")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--recorded-on", required=True)
    args = ap.parse_args()

    by_id = {s.strategy_id: s for s in sl.strategies()}
    targets = sorted(PLAN) if args.all else [args.strategy_id]

    for sid in targets:
        if sid not in PLAN:
            print(f"{sid}: no rule mapping in PLAN — skipped, deliberately: "
                  "guessing a mechanism is how a strategy gets tested as "
                  "something it is not.")
            continue
        rule, grid = PLAN[sid]
        print("=" * 72)
        try:
            got = run_one(by_id[sid], rule, grid, args.recorded_on)
        except BasketAbsent as exc:
            print(f"{sid}: {exc}")
            continue
        res = got["result"]
        print(f"{sid}  basket={'/'.join(got['tickers'])}  params={got['params']}")
        print(f"  {res.coverage}")
        for t, kc in got["kc"]:
            ratio = None if kc.kc1_ratio is None else round(kc.kc1_ratio, 2)
            print(f"    {t:<4} KC1 ratio={ratio}  pass={kc.kc1_pass}")
        for k in ("deflated_t_stat", "pbo", "kc5_cross_asset", "edge_decay"):
            if k in res.measured:
                print(f"  {k}: {res.measured[k]}")
        spa = got.get("spa")
        if spa is None:
            print("  KC4/SPA: not run: the sweep produced no comparable pool")
        else:
            passed = kc4_verdict(spa, alpha=KC4_SIGNIFICANCE_LEVEL)
            print(f"  KC4/SPA: {'PASS' if passed else 'FAIL'} "
                  f"p_consistent={spa.p_consistent:.4f} vs alpha="
                  f"{KC4_SIGNIFICANCE_LEVEL} (R-KILL-4) | pool={spa.pool_size}"
                  f" statistic={spa.statistic:.3f}")
        print(f"  recorded -> {got['path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
