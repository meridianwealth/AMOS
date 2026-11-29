"""S023 — Zweig breadth thrust on ISUS, over SURVIVORSHIP-FREE breadth.

**WHY THIS IS A SEPARATE SCRIPT AND NOT A `PLAN` ENTRY.** `library_backtest.py`
sweeps rules whose signal comes from the traded instrument's own price, across
a USD basket, at one cost model. S023 is none of those: the signal comes from
an EXTERNAL series (S&P 500 advance/decline breadth), the traded instrument is
a single GBP-denominated UCITS ETF on IBKR, and the cost model is ISUS's
interim schedule rather than the US-equity 11.02bp figure. Bolting a
foreign-signal path onto that script would make every existing run's data path
conditional on a strategy it does not run.

WHAT IT TRADES, AND ON WHOSE RULING
====================================
Instrument: **ISUS** (iShares MSCI USA Islamic UCITS ETF, GBP share class,
conid 59731455). RULED by Hussain 2026-07-31, superseding SPUS, which is
structurally ineligible from this UK IBKR account — a live order attempt
confirmed it. The tester does not choose this.

Signal universe: **S&P 500 point-in-time membership.** The library's
`Feasibility 3` floor held S023 at Level 2 on exactly one blocker —
*"PIT-derived breadth data, point_in_time_constituents not built... a real
engineering gap"*. Closed 2026-08-24.

**IT REFUSES THE BIASED SERIES OUTRIGHT.** The superseded
`sp500_breadth_daily.csv` is computed over today's roster applied backwards
and is retained only as evidence. Reading it here would re-run the strategy on
the defect the rebuild removed, so the path is not a default — it is not
reachable.

THE RULE, AND WHAT IS ZWEIG'S AND WHAT IS NOT
==============================================
R1 — BASIS: **primary source cited**, with one substitution and one
construction, both named.

  * *Primary.* Martin Zweig, *Winning on Wall Street* (1986): a 10-day EMA of
    advances/(advances+declines) travelling from below **0.40** to above
    **0.615** within **10 trading days**. Thresholds and span are his.
  * *Substitution, stated.* Zweig defines the indicator on **NYSE** breadth.
    This measures **S&P 500** breadth — a narrower, large-cap universe that
    advances and declines less evenly. His thresholds are not transplanted
    without loss and are not re-fitted here either; re-fitting them on the
    same data that scores the result is the overfit this apparatus exists to
    deflate.
  * *Construction, stated.* **Zweig's indicator has no exit.** He measured
    forward returns 6 and 12 months after a thrust; he did not specify a sell
    rule. So the holding period is a PARAMETER, swept, with 126 bars (~6
    months) pre-registered as the candidate because it is the shorter of the
    two horizons he reported. The exit is this script's construction, and no
    part of it is Zweig's.

DETERMINISM
===========
No clock in any decision path — `recorded_on` is threaded. No randomness; the
grid is fixed and sorted and swept in full, winners and losers kept.

Usage:
    python scripts/backtest_s023_breadth.py --recorded-on 2026-08-24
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
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.research import measurement_runner as mr  # noqa: E402
from adaptive_apex.research.backtest_costs import price_window  # noqa: E402
from adaptive_apex.research import strategy_library as sl  # noqa: E402
from adaptive_apex.research.evidence_collector import sweep  # noqa: E402
from adaptive_apex.research.hansen_spa import (  # noqa: E402
    KC4_BLOCK_LENGTH, KC4_RESAMPLES, KC4_SEED, KC4_SIGNIFICANCE_LEVEL,
    kc4_verdict, spa_test,
)
from adaptive_apex.strategy_testing.kill_criteria import (  # noqa: E402
    KC1_MULTIPLE, evaluate_kill_criteria,
)

DATA = REPO_ROOT / "data" / "backtests" / "s023"
BREADTH_PIT = DATA / "sp500_breadth_daily_pit.csv"
#: **THE EXTENDED SERIES.** Same instrument and vendor, byte-identical over
#: 2,928 overlapping bars; only the requested start moved, 2015 -> 2010. The
#: breadth series now reaches the membership horizon at 2011, and pairing it
#: with a price file that starts in 2015 would throw away four years of the
#: signal for no reason but when the file was first pulled.
ISUS = DATA / "isus_daily_from2010.csv"

#: ISUS/IBKR, schedule v1 — **INTERIM and UNMEASURED, and that is the
#: headline rather than a footnote.** One real fill exists (2026-08-05) at £77
#: notional, where IBKR's flat £3/side commission dominates and the schedule's
#: fixed-bps shape is only correct at one notional. The 11.02bp round trip
#: measured for US equities is NOT used: ISUS is LSE-listed in GBP and
#: substituting a US figure for it would be a silent cost swap of exactly the
#: kind `cost_registry` was rebuilt to prevent.
#: **COST IS RESOLVED THROUGH `cost_registry`, NOT DECLARED HERE (R-002).**
#: ~~ROUND_TRIP_BPS = 50.0~~ — struck 2026-08-25. This script carried its own
#: constant, hand-matched to the registry's ISUS schedule: correct on the day
#: and structurally unable to stay correct, which is the second-source defect
#: the registry exists to remove.
#:
#: **THE REGISTRY CANNOT PRICE MOST OF THIS WINDOW, AND THAT IS NOW COUNTED.**
#: Measured 2026-08-25: 16 of 3,582 bars resolve (0.45%); ISUS/ibkr is
#: registered only from 2026-07-31 and the run starts in 2011. The rest fall
#: back to the DECLARED interim below and are reported as assumed. Inventing
#: historical schedules to close the gap would put fabricated fee history into
#: the one place the estate trusts.
INTERIM_PER_SIDE_BPS = 25.0
INTERIM_BASIS = ("ISUS_IBKR@v1 interim, UNMEASURED: one real fill (2026-08-05) "
                 "at GBP 77 notional where a flat GBP 3/side commission "
                 "dominates, so a fixed-bps shape is correct at one notional")
COST_MODEL_VERSION = "ISUS_IBKR@v1 (interim, UNMEASURED, 25bp/side)"

#: Zweig's own parameters. Fixed before the sweep runs.
LOWER, UPPER, WINDOW, EMA_SPAN = 0.40, 0.615, 10, 10

#: The swept grid: holding period, the one part of the rule Zweig left open.
#: 63/126/189/252 bars ≈ 3/6/9/12 months, spanning the two horizons he
#: reported.
HOLD_GRID = (63, 126, 189, 252)

#: **THE PRE-REGISTERED CANDIDATE.** 126 bars, the shorter of Zweig's two
#: reported horizons — chosen before any of these numbers were computed.
CANDIDATE_HOLD = 126

#: Bars of breadth history consumed before the first signal may fire, so
#: every configuration is scored over identical bars — `pbo`'s precondition.
WARMUP = 252


class InputAbsent(Exception):
    """A required series is missing, or is the superseded biased one."""

#: Set once per run by `_price_cost`, so every cost site reads ONE resolved
#: figure rather than each re-resolving and possibly disagreeing.
_COST_BASIS = None


def _price_cost(dates, known_by=None) -> None:
    """Resolve this run's cost through the registry. **Called once.**"""
    global _COST_BASIS
    _COST_BASIS = price_window(
        instrument_id="ISUS", venue_id="ibkr", account_class="retail_spot",
        dates=dates, size_usd=10_000.0,
        interim_per_side_bps=INTERIM_PER_SIDE_BPS,
        interim_basis=INTERIM_BASIS,
        known_by=known_by)                                # CL-222


def _round_trip() -> float:
    """Round-trip bps for this run. **Raises before pricing**, deliberately:
    a cost read before the window was priced would be a default."""
    if _COST_BASIS is None:
        raise InputAbsent(
            "cost has not been resolved for this run. `_price_cost(dates)` "
            "must run before any cost site reads a rate — a figure available "
            "beforehand would be a default, which is what this replaced.")
    return _COST_BASIS.round_trip_bps


def load_breadth() -> list:
    """(date, ratio) from the POINT-IN-TIME series. Never the biased one."""
    if not BREADTH_PIT.exists():
        raise InputAbsent(
            f"{BREADTH_PIT.name} is absent. The superseded "
            "`sp500_breadth_daily.csv` is NOT a fallback: it is computed over "
            "today's roster applied backwards and is retained as evidence of "
            "the defect, not as an input. Run "
            "`scripts/rebuild_breadth_pit.py --fetch --emit`.")
    out = []
    with BREADTH_PIT.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            out.append((row["date"], float(row["ratio"])))
    return out


def load_isus() -> list:
    """(date, adjusted_close). Adjusted, because ISUS distributes."""
    out = []
    with ISUS.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            out.append((row["date"], float(row["adjusted_close"])))
    return out


def ema(values, span):
    k, out, cur = 2.0 / (span + 1), [], None
    for v in values:
        cur = v if cur is None else v * k + cur * (1 - k)
        out.append(cur)
    return out


def thrust_bars(ratios) -> set:
    """Indices where a Zweig thrust COMPLETES.

    Armed when the EMA sits below `LOWER`; fires when it exceeds `UPPER`
    within `WINDOW` bars of the most recent arming. Re-arming is required
    between signals, so a series that simply stays high fires once, not
    every bar.
    """
    smoothed, hits, armed = ema(ratios, EMA_SPAN), set(), None
    for i, v in enumerate(smoothed):
        if v < LOWER:
            armed = i
        elif armed is not None and v > UPPER and i - armed <= WINDOW:
            hits.add(i)
            armed = None
    return hits


def align(breadth, prices) -> tuple:
    """Bars where BOTH series report, with the signal lagged one bar.

    **THE LAG IS THE POINT.** Breadth for date D is computed from D's closes,
    so it is not knowable until D closes. Entering at D's close would be
    trading on a number that did not exist when the order was placed. The
    position therefore opens on D+1.
    """
    by_date = dict(breadth)
    dates = [d for d, _ in prices if d in by_date]
    return dates, [by_date[d] for d in dates], \
        {d: p for d, p in prices if d in by_date}


def positions_for(dates, ratios, hold) -> dict:
    """bar index -> 0/1. Long for `hold` bars after a thrust; overlapping
    signals EXTEND the hold rather than stacking a second unit."""
    hits, out, until = thrust_bars(ratios), {}, -1
    for i in range(len(dates)):
        if i >= WARMUP and (i - 1) in hits:      # one-bar lag; see `align`
            until = max(until, i + hold)
        out[i] = 1 if i <= until else 0
    return out


def strategy_returns(dates, closes, pos) -> list:
    """Log returns from WARMUP, cost charged on the bar the position turns."""
    cost, out = _round_trip() / 10_000, []
    for i in range(WARMUP, len(dates)):
        held = pos.get(i - 1, 0)
        r = math.log(closes[dates[i]] / closes[dates[i - 1]]) if held else 0.0
        if pos.get(i, 0) != held:
            r -= cost / 2
        out.append(r)
    return out


def buy_hold_returns(dates, closes) -> list:
    return [math.log(closes[dates[i]] / closes[dates[i - 1]])
            for i in range(WARMUP, len(dates))]


def return_per_maxdd(rets):
    curve, lvl = [1.0], 1.0
    for r in rets:
        lvl *= math.exp(r)
        curve.append(lvl)
    peak, dd = curve[0], 0.0
    for v in curve:
        peak = max(peak, v)
        dd = max(dd, (peak - v) / peak if peak else 0.0)
    return ((curve[-1] - 1.0) / dd) if dd > 0 else None


def trades_from(dates, closes, pos, cost_side) -> list:
    trades, entry = [], None
    for i in sorted(pos):
        if i < WARMUP:
            continue
        p = pos[i]
        if p and entry is None:
            entry = i
        elif not p and entry is not None:
            trades.append({
                "entry_bar_index": entry,
                "exit_bar_index": i,
                "entry_fill_price": closes[dates[entry]] * (1 + cost_side),
                "exit_fill_price": closes[dates[i]] * (1 - cost_side),
            })
            entry = None
    return trades


def snapshot_hash() -> str:
    h = hashlib.sha256()
    for p in (BREADTH_PIT, ISUS):
        h.update(p.read_bytes())
    return h.hexdigest()


def code_hash() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT,
            text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return "unknown"


def run(recorded_on: str) -> int:
    strategy = next(s for s in sl.strategies() if s.strategy_id == "S023")
    if not strategy.instruments_ruled:
        raise InputAbsent(
            "S023: Feasibility 1 records no RESOLVED instrument. Choosing "
            "one here would substitute the tester's universe for the "
            "record's.")

    dates, ratios, closes = align(load_breadth(), load_isus())
    if len(dates) <= WARMUP + 60:
        raise InputAbsent(
            f"only {len(dates)} overlapping bars — too few to score")

    _price_cost(dates, known_by=recorded_on)
    hits = sorted(i for i in thrust_bars(ratios) if i >= WARMUP)
    print(f"S023  ISUS x S&P500 PIT breadth")
    print(f"  bars {len(dates)}  {dates[0]} -> {dates[-1]}")
    print(f"  thrusts after warmup: {len(hits)}  "
          f"{[dates[i] for i in hits][:6]}{' ...' if len(hits) > 6 else ''}")
    if not hits:
        print("  NO SIGNAL FIRES. Not scored — a rule that never trades has "
              "no return series to judge, and recording one would report "
              "buy-and-hold as the strategy.")
        return 1

    grid = {f"hold{n}": (n,) for n in HOLD_GRID}
    evaluated = {k: strategy_returns(dates, closes,
                                     positions_for(dates, ratios, v[0]))
                 for k, v in sorted(grid.items())}

    # **THE RUN ID CARRIES THE BENCHMARK AND THE PLUMBING FIX**, because
    # two runs on one day under one id are indistinguishable in an
    # append-only ledger. The 2026-08-24 runs tagged plain
    # `S023-breadth-pit` are superseded: one scored KC4 against the
    # default CASH benchmark, and both dropped KC1 on the key-name defect.
    run_id = f"S023-breadth-pit-vs-bh-{recorded_on}"
    collector = sweep(strategy_id="S023", run_id=run_id, configurations=grid,
                      evaluate=lambda p: evaluated[
                          next(k for k, v in grid.items() if v == p)])

    base_key = f"hold{CANDIDATE_HOLD}"
    base = evaluated[base_key]
    for i, r in enumerate(base):
        collector.observe(index=i, ret=r)

    bh = buy_hold_returns(dates, closes)
    strat_rpm, bh_rpm = return_per_maxdd(base), return_per_maxdd(bh)
    ratio = (strat_rpm / bh_rpm) if (strat_rpm and bh_rpm and bh_rpm > 0) else None

    print(f"\n  candidate: hold={CANDIDATE_HOLD} bars (pre-registered)")
    print(f"  KC1 return-per-maxDD  strat={_r(strat_rpm)}  "
          f"buy&hold ISUS={_r(bh_rpm)}  ratio={_r(ratio, 3)}  "
          f"floor={KC1_MULTIPLE}x  "
          f"pass={bool(ratio and ratio >= KC1_MULTIPLE)}")

    cost_side = _round_trip() / 20_000
    trades = trades_from(dates, closes, positions_for(dates, ratios,
                                                      CANDIDATE_HOLD),
                         cost_side)
    kc = evaluate_kill_criteria(
        candidate="ISUS", validator_asset="ISUS",
        trades=trades, closes=[closes[d] for d in dates])
    print(f"  closed trades: {len(trades)}")
    print(f"  KC2 ratio={_r(kc.kc2_ratio, 3)} pass={kc.kc2_pass}")
    print(f"  KC3 {'evaluated' if kc.kc3_evaluated else 'NOT evaluated'}"
          f"{'' if not kc.kc3_evaluated else f' pass={kc.kc3_pass}'}")

    print("\n  full grid:")
    for k in sorted(evaluated, key=lambda x: int(x[4:])):
        r = return_per_maxdd(evaluated[k])
        print(f"    {k:<9} return-per-maxDD {_r(r)}"
              f"{'   <- candidate' if k == base_key else ''}")

    pool = {k: v for k, v in evaluated.items() if k != base_key}
    # **THE BENCHMARK IS BUY-AND-HOLD, NOT THE DEFAULT CASH, AND THE FIRST
    # RUN OF THIS SCRIPT GOT IT WRONG.** `spa_test` defaults
    # `benchmark_returns` to a zero series, so the null reads "no model beats
    # holding cash". Run that way this script printed KC4 p=0.0295 (superior)
    # directly beneath KC1 FAIL at 0.19x — two true statements answering two
    # different questions, side by side, reading as a contradiction.
    #
    # S023 is a long-only timing rule on ONE instrument. The question that
    # decides it is whether timing beats holding, which is the question KC1
    # asks. KC4 asks it too, deflated for the four configurations swept.
    spa = spa_test(candidate="S023", candidate_returns=base,
                   pool_returns=pool, benchmark_returns=bh,
                   block_length=KC4_BLOCK_LENGTH,
                   resamples=KC4_RESAMPLES, seed=KC4_SEED)
    verdict = kc4_verdict(spa, alpha=KC4_SIGNIFICANCE_LEVEL)
    print(f"\n  KC4 (Hansen SPA vs BUY-AND-HOLD ISUS, R-KILL-4: "
          f"alpha={KC4_SIGNIFICANCE_LEVEL}, "
          f"k=every configuration compared, pool={len(pool)})")
    print(f"    p_consistent={spa.p_consistent:.4f}  "
          f"p_lower={spa.p_lower:.4f}  p_upper={spa.p_upper:.4f}")
    print(f"    verdict: {verdict}")

    collector.record_asset(
        asset="ISUS", cleared_kc1=bool(ratio and ratio >= KC1_MULTIPLE),
        returns={dates[WARMUP + i]: r for i, r in enumerate(base)},
        history_length=len(base))
    collector.reserve_holdout(
        [_Row(float(i), float(i + 1)) for i in range(len(base))],
        fraction=0.25)

    out = collector.to_output(
        walk_forward_steps=5, walk_forward_purge=5, walk_forward_embargo=5,
        kill_criteria_result={
            # **THE KEYS ARE `kc*_ratio`, WHICH THE RUNNER READS; THE OUTPUT
            # NAMES ARE `kc*_return_per_maxdd`, WHICH IT WRITES.** Passing
            # the output names in silently drops the verdict and the record
            # then reads "no kill_criteria result supplied for this run" —
            # indistinguishable from a run that never computed KC1.
            "kc1_ratio":
                f"KC1 {'PASS' if (ratio and ratio >= KC1_MULTIPLE) else 'FAIL'}: "
                f"return-per-maxDD {_r(strat_rpm)} vs buy-and-hold ISUS "
                f"{_r(bh_rpm)} = {_r(ratio, 3)}x against the "
                f"{KC1_MULTIPLE}x floor.",
            "kc2_ratio":
                f"KC2 {'PASS' if kc.kc2_pass else 'FAIL'}: ratio "
                f"{_r(kc.kc2_ratio, 3)} over {len(trades)} closed trades",
            "kc3_ratio":
                (f"KC3 {'PASS' if kc.kc3_pass else 'FAIL'}"
                 if kc.kc3_evaluated else
                 "KC3 not evaluated: no drawdown-avoidance episode found"),
            # KC4 HAS NO RESERVED FIELD in `post_test_record.MEASURED_FIELDS`,
            # which predates R-KILL-1 ruling SPA as its method. This key is
            # accepted and DROPPED by the runner; the verdict is carried in
            # the artifact and the ledger instead. Recorded here so the gap
            # is visible at the site rather than inferred from an absence.
            "kc4_ratio":
                f"KC4 {'PASS' if verdict else 'FAIL'}: Hansen SPA vs "
                f"BUY-AND-HOLD ISUS (not the default cash benchmark — a "
                f"long-only timing rule is decided against holding), "
                f"p_consistent={spa.p_consistent:.4f} against alpha="
                f"{KC4_SIGNIFICANCE_LEVEL} (R-KILL-4), pool={len(pool)} "
                f"configurations, block={KC4_BLOCK_LENGTH}, "
                f"resamples={KC4_RESAMPLES}, seed={KC4_SEED}.",
        })

    result, path = mr.run_and_record(
        out, recorded_on=recorded_on,
        window_start=dates[WARMUP], window_end=dates[-1],
        cost_model_version=_COST_BASIS.summary(),
        benchmark_version="buy-and-hold ISUS, same window",
        data_snapshot_hash=snapshot_hash(), code_hash=code_hash())
    print(f"\n  recorded -> {path}")
    return 0


@dataclass(frozen=True)
class _Row:
    """A holdout row. Both anchors, because they differ by design: the signal
    is actionable on one bar and earns its return on the next. The field
    NAMES matter — `holdout.partition` asks for them by name and refuses a
    row that cannot answer, rather than raising on a comparison later."""
    information_anchor: float
    resolved_at: float


def _r(v, nd=2):
    return None if v is None else round(v, nd)


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--recorded-on", required=True)
    args = ap.parse_args()
    try:
        return run(args.recorded_on)
    except InputAbsent as exc:
        print(f"S023 NOT RUN: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
