"""S054 — crisis capitulation trigger. Buy ISUS when >=2 of 3 stress readings fire.

WHAT IS RULED, AND BY WHOM
===========================
Hussain, 2026-07-31, Section G, RESOLVED. Three triggers; **>=2 of 3** buys,
and the traded instrument is FIXED regardless of which two fired:

  T1  VIX > 40                        FRED VIXCLS
  T2  ICE BofA US High Yield OAS > 800bps   FRED BAMLH0A0HYM2
  T3  > 80% of the S&P 500 PIT universe below its 200-day MA,
      computed in-house from EODHD OHLCV

Traded instrument: **ISUS** (REVISED 2026-07-31, superseding SPUS, same basis
as S023). The tester chooses none of this.

**T2 CANNOT BE OBTAINED AND THE RUN SAYS SO RATHER THAN SUBSTITUTING.**
FRED's keyless `fredgraph.csv` serves 793 rows from 2023-08-25 for
BAMLH0A0HYM2 whatever window is requested — `cosd` and `coed` are ignored for
this series, while VIXCLS honours them and returns 7,732 rows to 1997. The
ICE BofA family appears to be licence-restricted on the public endpoint. The
authenticated FRED API needs a free key nobody has registered.

Swapping in a different credit series would change the ruled strategy: the
800bps threshold is calibrated to HY OAS, and Baa spreads (~2%) would never
reach it. That is a governance call and is surfaced, not taken.

**WHAT THE MISSING TRIGGER CAN AND CANNOT DO, BOUNDED WITHOUT THE DATA.**
T2 can only fire the rule by pairing with T1 or T3, so the strategy can never
fire outside their union. That union is the CEILING and it needs no credit
data to compute. This run reports both the measured episode count and the
ceiling, so a reader knows the size of the hole rather than guessing at it.

THE EXIT IS CONSTRUCTED, NOT RULED
===================================
R1 — BASIS: the spec is a *capitulation trigger* and names no exit. The
holding period is therefore a swept parameter, with 126 bars pre-registered
as the candidate for consistency with S023's run. No part of the exit is
Hussain's ruling or a cited source.

DETERMINISM
===========
No clock in any decision path — `recorded_on` is threaded. Grid fixed and
swept in full.

Usage:
    python scripts/backtest_s054_crisis.py --recorded-on 2026-08-24
"""

from __future__ import annotations

import argparse
import csv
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

from adaptive_apex.data_vendors.fred_adapter import (  # noqa: E402
    FredError, fetch_series,
)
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

DATA = REPO_ROOT / "data" / "backtests" / "s054"
#: **THE EXTENDED SERIES, NOT THE 2015 ONE.** Same instrument, same vendor,
#: verified byte-identical over 2,928 overlapping bars; only the requested
#: start moved. The 2015 file discards the August 2011 crisis, which is a
#: THIRD of this strategy's firing episodes.
ISUS_CSV = (REPO_ROOT / "data" / "backtests" / "s023"
            / "isus_daily_from2010.csv")
PARTICIPATION = REPO_ROOT / "artifacts" / "_s054_participation.json"

#: The ruled thresholds. Hussain, 2026-07-31, Section G. Not tuned here, and
#: deliberately not swept: they are the strategy's definition, and sweeping a
#: ruled threshold would be testing a different strategy and calling it S054.
VIX_EXTREME = 40.0
HY_OAS_EXTREME_BPS = 800.0
BELOW_200DMA_EXTREME = 0.80
TRIGGERS_REQUIRED = 2

HOLD_GRID = (21, 63, 126, 252)
CANDIDATE_HOLD = 126

#: ISUS/IBKR interim, UNMEASURED — same schedule and same caveat as S023's
#: run. One real fill at GBP 77 notional where a flat commission dominates.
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

#: **THE BAR AN EPISODE-DRIVEN STRATEGY HAS TO CLEAR TO BE SCORED AT ALL.**
#: R1 — BASIS: chosen a priori, and stated because it decides the outcome
#: here. KC2 is a return floor over closed trades and KC3 removes the largest
#: drawdown-avoidance episode and re-measures; with fewer than five
#: independent episodes, KC3 deletes 20%+ of the evidence by construction and
#: KC1 is a description of whichever crisis dominates. Five is not a
#: distributional claim — it is the point below which the kill criteria stop
#: measuring the strategy and start measuring one event.
MIN_EPISODES_TO_SCORE = 5

#: Two firing days belong to the same episode if fewer than this many bars
#: separate them. A crisis is not thirty independent signals.
EPISODE_GAP_BARS = 30


class InputAbsent(Exception):
    """A required input is missing or is not the ruled one."""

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


@dataclass(frozen=True)
class _Row:
    information_anchor: float
    resolved_at: float


def load_isus() -> dict:
    out = {}
    with ISUS_CSV.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            out[row["date"]] = float(row["adjusted_close"])
    return out


def load_participation() -> dict:
    if not PARTICIPATION.exists():
        raise InputAbsent(
            "the %-below-200dMA series is absent. Build it from the PIT "
            "universe: scripts/rebuild_breadth_pit.py --fetch --emit, then "
            "the participation step. It is trigger 3 and cannot be "
            "substituted with a current-roster figure without reinstating "
            "survivorship bias.")
    return json.loads(PARTICIPATION.read_text(encoding="utf-8"))


def load_vix(start: str) -> dict:
    return fetch_series("VIXCLS", observation_start=start).observations


def try_load_hy_oas(start: str):
    """T2, or an explicit None with the reason. **Never a substitute.**"""
    try:
        s = fetch_series("BAMLH0A0HYM2", observation_start=start)
        return s.observations, None
    except FredError as exc:
        return None, str(exc)


def episodes(fire_days, order) -> list:
    pos = {d: i for i, d in enumerate(order)}
    out = []
    for d in sorted(fire_days):
        if out and pos[d] - pos[out[-1][-1]] <= EPISODE_GAP_BARS:
            out[-1].append(d)
        else:
            out.append([d])
    return out


def returns_for(dates, closes, fire, hold) -> list:
    cost, out, until = _round_trip() / 10_000, [], -1
    pos = {}
    for i, d in enumerate(dates):
        if i and dates[i - 1] in fire:      # one-bar lag: signal is EOD
            until = max(until, i + hold)
        pos[i] = 1 if i <= until else 0
    for i in range(1, len(dates)):
        held = pos.get(i - 1, 0)
        r = math.log(closes[dates[i]] / closes[dates[i - 1]]) if held else 0.0
        if pos.get(i, 0) != held:
            r -= cost / 2
        out.append(r)
    return out, pos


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
    for i in range(len(dates)):
        if pos.get(i) and entry is None:
            entry = i
        elif not pos.get(i) and entry is not None:
            trades.append({"entry_bar_index": entry, "exit_bar_index": i,
                           "entry_fill_price": closes[dates[entry]] * (1 + cost_side),
                           "exit_fill_price": closes[dates[i]] * (1 - cost_side)})
            entry = None
    return trades


def snapshot_hash() -> str:
    h = hashlib.sha256()
    for p in (ISUS_CSV, PARTICIPATION):
        h.update(p.read_bytes())
    return h.hexdigest()


def code_hash() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"],
                                       cwd=REPO_ROOT, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return "unknown"


def run(recorded_on: str) -> int:
    strategy = next(s for s in sl.strategies() if s.strategy_id == "S054")
    if not strategy.instruments_ruled:
        raise InputAbsent("S054: no RESOLVED instrument cell")

    part, isus = load_participation(), load_isus()
    dates = sorted(d for d in part if d in isus)
    if not dates:
        raise InputAbsent("no overlap between ISUS and the participation series")
    _price_cost(dates, known_by=recorded_on)
    vix = load_vix(dates[0])
    oas, oas_reason = try_load_hy_oas(dates[0])

    t1 = {d for d in dates if vix.get(d, 0.0) > VIX_EXTREME}
    t3 = {d for d in dates if part[d] > BELOW_200DMA_EXTREME}
    t2 = ({d for d in dates if oas.get(d, 0.0) * 100.0 > HY_OAS_EXTREME_BPS}
          if oas else set())

    available = [("T1 VIX>40", t1), ("T3 >80% below 200dMA", t3)]
    if oas:
        available.insert(1, ("T2 HY OAS>800bps", t2))

    fire = {d for d in dates
            if sum(d in s for _, s in available) >= TRIGGERS_REQUIRED}
    eps = episodes(fire, dates)
    ceiling = episodes(t1 | t2 | t3, dates)

    print(f"S054  ISUS x crisis triggers")
    print(f"  bars {len(dates)}  {dates[0]} -> {dates[-1]}  "
          f"({len(dates)/252:.1f} years)")
    for label, s in available:
        print(f"    {label:24} {len(s):>4} days in "
              f"{len(episodes(s, dates)):>2} episodes")
    if oas is None:
        print(f"    T2 HY OAS>800bps         UNAVAILABLE — NOT SUBSTITUTED")
        print(f"      {oas_reason[:150]}")
    print(f"\n  >={TRIGGERS_REQUIRED}-of-3 FIRES: {len(fire)} days in "
          f"{len(eps)} episodes")
    for e in eps:
        print(f"      {e[0]} .. {e[-1]}  ({len(e)} days)")
    print(f"  CEILING with T2 firing on every day of every other trigger's "
          f"episode: {len(ceiling)} episodes")

    # ── the gate ────────────────────────────────────────────────────────────
    if len(eps) < MIN_EPISODES_TO_SCORE:
        print(f"\n  NOT SCOREABLE: {len(eps)} independent episodes against a "
              f"floor of {MIN_EPISODES_TO_SCORE}.")
        print("  KC1 would describe whichever crisis dominates; KC3 removes "
              "the largest episode and would delete a third of the evidence.")
        print(f"  **The ceiling is {len(ceiling)} episodes, so obtaining T2 "
              f"{'would not' if len(ceiling) < MIN_EPISODES_TO_SCORE else 'MIGHT'} "
              "lift it over the floor.**")

    print("\n  DESCRIPTIVE ONLY — not a verdict:")
    print(f"  {'hold':>6}{'trades':>8}{'ret/maxDD':>12}{'total':>10}"
          f"{'worst trade':>13}")
    cost_side = _round_trip() / 20_000
    evaluated = {}
    for hold in HOLD_GRID:
        rets, pos = returns_for(dates, isus, fire, hold)
        evaluated[f"hold{hold}"] = rets
        tr = trades_from(dates, isus, pos, cost_side)
        pnl = [t["exit_fill_price"] / t["entry_fill_price"] - 1 for t in tr]
        print(f"  {hold:>6}{len(tr):>8}"
              f"{_r(return_per_maxdd(rets)):>12}"
              f"{(math.prod(1+p for p in pnl)-1 if pnl else 0):>9.1%}"
              f"{(min(pnl) if pnl else 0):>13.1%}")
    bh = [math.log(isus[dates[i]] / isus[dates[i-1]])
          for i in range(1, len(dates))]
    print(f"  buy-and-hold ISUS same window: ret/maxDD "
          f"{_r(return_per_maxdd(bh))}  total "
          f"{isus[dates[-1]]/isus[dates[0]]-1:.1%}")

    # ── record ──────────────────────────────────────────────────────────────
    DATA.mkdir(parents=True, exist_ok=True)
    run_id = f"S054-crisis-{recorded_on}"
    grid = {f"hold{n}": (n,) for n in HOLD_GRID}
    collector = sweep(strategy_id="S054", run_id=run_id, configurations=grid,
                      evaluate=lambda p: evaluated[f"hold{p[0]}"])
    base = evaluated[f"hold{CANDIDATE_HOLD}"]
    for i, r in enumerate(base):
        collector.observe(index=i, ret=r)
    collector.reserve_holdout([_Row(float(i), float(i + 1))
                               for i in range(len(base))], fraction=0.25)

    not_scoreable = (
        f"NOT SCOREABLE: {len(eps)} independent firing episodes over "
        f"{len(dates)/252:.1f} years against a floor of "
        f"{MIN_EPISODES_TO_SCORE} ({', '.join(e[0] for e in eps)}). "
        f"Every kill criterion would describe one crisis. The CEILING — the "
        f"most T2 could add, bounded without the credit data because T2 can "
        f"only fire by pairing with T1 or T3 — is {len(ceiling)} episodes. "
        f"T2 (BAMLH0A0HYM2) is unobtainable on FRED's keyless endpoint and "
        f"was NOT substituted: the 800bps threshold is calibrated to HY OAS "
        f"and a Baa-spread stand-in would never reach it, so a swap would "
        f"change the ruled strategy. This is a DECLINE ON EVIDENCE, not a "
        f"kill on performance: the strategy has not been shown to fail.")

    out = collector.to_output(
        walk_forward_steps=5, walk_forward_purge=5, walk_forward_embargo=5,
        kill_criteria_result={
            "kc1_ratio": not_scoreable,
            "kc2_ratio": f"KC2 not evaluated — {len(eps)} episodes",
            "kc3_ratio": (f"KC3 not evaluated: removing the largest of "
                          f"{len(eps)} episodes deletes "
                          f"{1/len(eps):.0%} of the evidence"),
        })
    result, path = mr.run_and_record(
        out, recorded_on=recorded_on, window_start=dates[0],
        window_end=dates[-1], cost_model_version=_COST_BASIS.summary(),
        benchmark_version="buy-and-hold ISUS, same window",
        data_snapshot_hash=snapshot_hash(), code_hash=code_hash())
    print(f"\n  recorded -> {path}")
    return 0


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
        print(f"S054 NOT RUN: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
