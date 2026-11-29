"""S210 — trade S&P 500 addition flows. The first strategy with real power.

WHY THIS ONE, AND WHY IT NEEDED NO INSTRUMENT RULING
=====================================================
S210's instrument cell is the only one in the library (with S209) where the
SELECTION RULE itself is named rather than the category: *"any security
announced for S&P 500 addition."* The universe is a consequence of the rule,
so nothing is chosen here.

Its feasibility floor read *"Level 2, principally item 5 (PIT constituents — a
real, named adapter capability gap)"*. **That gap closed 2026-08-24.** The
reconstruction supplies the addition events; the price cache built for the
breadth rebuild supplies the prices.

**261 events over 2011-2026, 13-27 per year.** Every strategy tested before
this one rested on 2 to 9 trades. This is the first with a sample that can
carry a verdict rather than describe an episode.

THE RULE, AND WHAT IS LITERATURE AND WHAT IS NOT
=================================================
R1 — BASIS: **primary source cited**, with one substitution named.

  * *Primary.* The index effect — Shleifer (1986), Harris & Gurel (1986):
    additions to the S&P 500 rise into the effective date on forced index
    demand, and Chen, Noronha & Singal (2004) document the reversal after.
    The canonical trade is long from announcement to effective close.
  * *Substitution, stated.* **We hold EFFECTIVE dates, not ANNOUNCEMENT
    dates.** Wikipedia's change log records when a change took effect; S&P
    announces roughly five trading days earlier. So the pre-registered
    candidate enters at T-5 as a PROXY for the announcement and this is a
    proxy, not the event. The real announcement-based trade is S128, which
    stays untestable until announcement dates are sourced.
  * *Benchmark.* Returns are MARKET-ADJUSTED against the equal-weight
    point-in-time universe over the identical calendar days. An event study
    that reported raw returns would credit the strategy with whatever the
    market did while it happened to be long.

TRADEABILITY IS NOT MEASURABILITY, AND THE GAP IS STATED
=========================================================
The added securities are arbitrary S&P 500 constituents. **Apex cannot
Sharia-screen individual US equities** — the §4 ratio screen does not exist in
this codebase; only the §8 structural screen for crypto does. So an edge
measured here is not a tradeable edge for AMOS until per-name screening
exists. Measuring is not trading, and the run records the distinction rather
than implying clearance.

DETERMINISM
===========
No clock: `recorded_on` threaded, grid fixed and swept in full.

Usage:
    python scripts/backtest_s210_index_add.py --recorded-on 2026-08-24
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import subprocess
import sys
from dataclasses import dataclass

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import scripts.rebuild_breadth_pit as rb  # noqa: E402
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

DATA = REPO_ROOT / "data" / "backtests" / "s210"

#: US equities on IBKR. Measured live 2026-08-21: median half-spread 0.51bp
#: across a five-ETF basket plus IBKR's published 5bp commission. **Interim**
#: — one moment's snapshot, and spreads widen exactly when a forced-flow
#: event draws liquidity.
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

#: (entry offset, exit offset) in trading days relative to the effective date.
#: Negative enters before it.
GRID = ((-5, 0), (-5, 5), (-1, 5), (0, 5), (0, 21), (0, 63), (-5, 21))

#: **PRE-REGISTERED**, before any of these numbers were computed: the
#: canonical index-effect window, long from (proxied) announcement to the
#: effective close.
CANDIDATE = (-5, 0)

WINDOW_START, WINDOW_END = "2011-01-01", "2026-06-30"
MIN_BARS_BEFORE, MIN_BARS_AFTER = 25, 130


class InputAbsent(Exception):
    """A required input is missing."""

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


@dataclass(frozen=True)
class _Row:
    information_anchor: float
    resolved_at: float


def market_series(prices, m, dates):
    """Equal-weight PIT-universe log return per bar — the benchmark.

    Point-in-time, not today's roster: a benchmark carrying survivorship bias
    would understate the market and flatter every event studied against it.
    """
    out = {}
    for d, prev in zip(dates[1:], dates[:-1]):
        tot, n = 0.0, 0
        for t in m.members_on(d):
            s = prices.get(t)
            if not s:
                continue
            a, b = s.get(d), s.get(prev)
            if a and b and b > 0:
                tot += math.log(a / b)
                n += 1
        if n >= 50:
            out[d] = tot / n
    return out


def events(m, prices, dates):
    """(effective_date, ticker, index-into-dates) for every usable addition."""
    pos = {d: i for i, d in enumerate(dates)}
    out = []
    for c in sorted(m._changes, key=lambda c: (c.effective, c.added)):
        if not c.added or not (WINDOW_START <= c.effective <= WINDOW_END):
            continue
        s = prices.get(c.added)
        if not s:
            continue
        on = [d for d in dates if d >= c.effective and d in s]
        if not on:
            continue
        d0 = on[0]
        have = sorted(s)
        if sum(1 for x in have if x < d0) < MIN_BARS_BEFORE:
            continue
        if sum(1 for x in have if x > d0) < MIN_BARS_AFTER:
            continue
        out.append((d0, c.added, pos[d0]))
    return out


def event_returns(evts, prices, mkt, dates, entry_off, exit_off):
    """Market-adjusted log return per event, cost charged once per round trip."""
    cost = _round_trip() / 10_000
    out = []
    for d0, ticker, i in evts:
        a, b = i + entry_off, i + exit_off
        if a < 0 or b >= len(dates) or a >= b:
            continue
        s = prices[ticker]
        da, db = dates[a], dates[b]
        if da not in s or db not in s or s[da] <= 0:
            continue
        raw = math.log(s[db] / s[da])
        bench = sum(mkt.get(dates[k], 0.0) for k in range(a + 1, b + 1))
        out.append(raw - bench - cost)
    return out


def curve_stats(rets):
    """Return-per-maxDD over the event sequence, in event order."""
    lvl, curve = 1.0, [1.0]
    for r in rets:
        lvl *= math.exp(r)
        curve.append(lvl)
    peak, dd = curve[0], 0.0
    for v in curve:
        peak = max(peak, v)
        dd = max(dd, (peak - v) / peak if peak else 0.0)
    return ((curve[-1] - 1.0) / dd) if dd > 0 else None, curve[-1] - 1.0


def snapshot_hash(evts) -> str:
    h = hashlib.sha256()
    for d, t, _ in evts:
        h.update(f"{d}{t}".encode())
    return h.hexdigest()


def code_hash() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"],
                                       cwd=REPO_ROOT, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return "unknown"


def run(recorded_on: str) -> int:
    strategy = next(s for s in sl.strategies() if s.strategy_id == "S210")
    prices, m = rb.load_prices(), rb.membership()
    dates = sorted({d for s in prices.values() for d in s})
    dates = [d for d in dates if WINDOW_START <= d <= "2026-08-21"]
    mkt = market_series(prices, m, dates)
    _price_cost(dates, known_by=recorded_on)
    evts = events(m, prices, dates)
    if len(evts) < 30:
        raise InputAbsent(f"only {len(evts)} usable addition events")

    print(f"S210  S&P 500 addition flows")
    print(f"  window {dates[0]} .. {dates[-1]}   usable events {len(evts)}")
    print(f"  benchmark: equal-weight POINT-IN-TIME universe, same bars")
    print(f"  returns are MARKET-ADJUSTED; cost {_round_trip():.2f}bp round trip\n")

    evaluated = {}
    print(f"  {'entry':>6}{'exit':>6}{'n':>6}{'mean abn':>11}{'median':>10}"
          f"{'hit rate':>10}{'ret/maxDD':>11}{'total':>10}")
    for off in GRID:
        rets = event_returns(evts, prices, mkt, dates, *off)
        evaluated[f"e{off[0]}x{off[1]}"] = rets
        rpm, tot = curve_stats(rets)
        srt = sorted(rets)
        med = srt[len(srt) // 2]
        hit = sum(1 for r in rets if r > 0) / len(rets)
        mark = "  <- candidate" if off == CANDIDATE else ""
        print(f"  {off[0]:>6}{off[1]:>6}{len(rets):>6}{sum(rets)/len(rets):>10.2%}"
              f"{med:>10.2%}{hit:>10.1%}"
              f"{(rpm if rpm is None else round(rpm,2)):>11}{tot:>9.1%}{mark}")

    base_key = f"e{CANDIDATE[0]}x{CANDIDATE[1]}"
    base = evaluated[base_key]
    rpm, tot = curve_stats(base)

    # KC1: the benchmark is ALREADY subtracted, so a passive comparator earns
    # zero by construction. The floor is therefore stated against zero-excess
    # rather than against a buy-and-hold curve.
    print(f"\n  KC1: market-adjusted return-per-maxDD {None if rpm is None else round(rpm,3)}")
    print(f"       (the benchmark is subtracted per event, so a passive "
          f"comparator scores 0.0 by construction)")
    kc1_pass = bool(rpm is not None and rpm > 0 and tot > 0)

    n = len(base)
    mean = sum(base) / n
    sd = (sum((r - mean) ** 2 for r in base) / (n - 1)) ** 0.5
    t = mean / (sd / n ** 0.5) if sd > 0 else None
    print(f"  n={n}  mean {mean:.3%}  sd {sd:.3%}  t-stat "
          f"{None if t is None else round(t, 2)}")

    pool = {k: v for k, v in evaluated.items() if k != base_key}
    # Pool series differ in length across offsets; SPA needs equal spans, so
    # they are truncated to the shortest — stated, not silent.
    span = min(len(v) for v in list(pool.values()) + [base])
    spa = spa_test(candidate="S210", candidate_returns=base[:span],
                   pool_returns={k: v[:span] for k, v in pool.items()},
                   block_length=KC4_BLOCK_LENGTH, resamples=KC4_RESAMPLES,
                   seed=KC4_SEED)
    verdict = kc4_verdict(spa, alpha=KC4_SIGNIFICANCE_LEVEL)
    print(f"\n  KC4 (Hansen SPA vs zero excess, alpha={KC4_SIGNIFICANCE_LEVEL}, "
          f"pool={len(pool)}, span={span})")
    print(f"    p_consistent={spa.p_consistent:.4f}  verdict {verdict}")

    DATA.mkdir(parents=True, exist_ok=True)
    grid_cfg = {f"e{a}x{b}": (a, b) for a, b in GRID}
    collector = sweep(strategy_id="S210", run_id=f"S210-index-add-{recorded_on}",
                      configurations=grid_cfg,
                      evaluate=lambda p: evaluated[f"e{p[0]}x{p[1]}"])
    for i, r in enumerate(base):
        collector.observe(index=i, ret=r)
    collector.reserve_holdout([_Row(float(i), float(i + 1))
                               for i in range(n)], fraction=0.25)

    out = collector.to_output(
        walk_forward_steps=5, walk_forward_purge=5, walk_forward_embargo=5,
        kill_criteria_result={
            "kc1_ratio":
                f"KC1 {'PASS' if kc1_pass else 'FAIL'}: MARKET-ADJUSTED "
                f"return-per-maxDD {None if rpm is None else round(rpm,3)} over "
                f"{n} index-addition events, total excess {tot:.1%}, mean "
                f"{mean:.3%} per event, t={None if t is None else round(t,2)}. "
                f"The benchmark is the equal-weight POINT-IN-TIME universe "
                f"subtracted per event, so a passive comparator scores 0.0 and "
                f"the {KC1_MULTIPLE}x-of-comparator form does not apply; the "
                f"floor here is positive excess.",
            "kc2_ratio":
                f"KC2: hit rate "
                f"{sum(1 for r in base if r > 0)/n:.1%} over {n} events",
            "kc3_ratio":
                f"KC3: worst single event {min(base):.2%}, best {max(base):.2%}",
        })
    result, path = mr.run_and_record(
        out, recorded_on=recorded_on, window_start=dates[0],
        window_end=dates[-1], cost_model_version=_COST_BASIS.summary(),
        benchmark_version="equal-weight point-in-time S&P 500, market-adjusted",
        data_snapshot_hash=snapshot_hash(evts), code_hash=code_hash())
    print(f"\n  recorded -> {path}")
    print("\n  STATED GAP — MEASURABILITY IS NOT TRADEABILITY: the added names "
          "are arbitrary S&P 500 constituents and Apex cannot Sharia-screen "
          "individual US equities (no §4 ratio screen in this codebase). Any "
          "edge here is not cleared to trade.")
    return 0


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--recorded-on", required=True)
    args = ap.parse_args()
    try:
        return run(args.recorded_on)
    except InputAbsent as exc:
        print(f"S210 NOT RUN: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
