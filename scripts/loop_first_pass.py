"""The creation loop's first live pass: gate -> budget -> KK -> screen ->
spawn -> pilot, walked over the eligible universe in a-priori order.

THE ORDER IS FIXED BEFORE ANY RESULT (R1)
==========================================
* **Effect — the known-knowns queue's FIRST entry, in queue order:** trend
  (Moskowitz, Ooi & Pedersen 2012, grade A). Order-of-list, so what is
  confirmed first carries no information about any result.
* **Instruments — the eligibility registry's records, in registry order:**
  ISUS, SPUS, BTC-USD — the only three instruments with records permitting
  new exposure. The order was fixed by reading the registry BEFORE any
  statistic was computed; each instrument's screen is its own counted trial.
* **Progression rule — the effect's PUBLISHED direction, a sign check:**
  the pass spawns on an instrument only if the on-signal mean exceeds the
  off-signal mean in the development window. Chosen a priori; NOT a
  significance threshold, because no threshold is ruled.

EVERY NUMBER'S BASIS
=====================
* Parameters: the E15a `ts_momentum` convention — entry trailing N-bar
  return > 0, exit <= 0, candidate N=252 (cutoff 2026-08-25). The sweep
  {63,126,189,252} is pre-registered and NOT run: every swept variant would
  be its own counted trial.
* Family turnover ~~0.0176 trips/bar: the Phase 1 measurement (addendum 99),~~
  *(F260 / CL-965, 2026-12-04: 0.0176 was a Phase-1 run-start figure;
  re-measured as 0.0250 position flips per bar on addendum 99's ETF basket,
  R-CL955-1)*
  measured on the session-market universe; for BTC-USD it is the same
  A-PRIORI estimate, declared as such — the pilot verifies the ACTUAL count,
  which is R-CL-22's division of labour.
* Minimum trades 30: chosen a priori — the CLT rule of thumb, grade B/C
  practitioner literature (addendum 99's finding); the grade-A alternative
  (MinTRL, R-CL-15) needs realised moments and binds at gate 1 door 1.
* Costs: resolved through `price_window` against the cost registry. ISUS
  carries the runner's measured interim; BTC-USD's pre-schedule history is
  priced at the MOST CONSERVATIVE registered Kraken schedule (v2, 80
  bps/side) as a declared interim — the registry cannot price 2017-2026-05,
  and R1's rule for the unmeasured is the conservative option.
* Holdout: the runner's convention, most recent 25% by count. The screen
  sees only the development window — the holdout is the judge's one honest
  look and this script never reads it.

TRIALS AND IDEMPOTENCY
=======================
Each screen, each spawn and each pilot is one prospective trial in the real
pool. Re-running the script on the same date re-registers NOTHING: a screen
whose trial id already exists is reported from the pool and skipped — the
pool is the memory, not the process.

DETERMINISM
===========
No clock (dates are arguments; epoch stamps convert by fixed UTC rule), no
randomness, no network.

Usage:
    python scripts/loop_first_pass.py --run-on 2026-08-28
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
import sys
from datetime import date as _date
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import scripts.run_specifications as rs                      # noqa: E402
from adaptive_apex.compliance.eligibility_registry import (  # noqa: E402
    EligibilityAbsent, build_default_registry)
from adaptive_apex.research import known_knowns              # noqa: E402
from adaptive_apex.research.backtest_costs import price_window  # noqa: E402
from adaptive_apex.research.data_gate import evaluate as gate_evaluate  # noqa: E402
from adaptive_apex.research.data_gate import completed_trips_prior  # F254 / CL-937  # noqa: E402
from adaptive_apex.research.edge_screen import (             # noqa: E402
    ScreenRecord, open_screen)
from adaptive_apex.research.pilot_test import run_pilot      # noqa: E402
from adaptive_apex.research.spawn import spawn               # noqa: E402
from adaptive_apex.research.spawn import origin_for  # noqa: E402  (F05 / CL-80)
from adaptive_apex.research.tier_budget import opening_split  # noqa: E402
from adaptive_apex.research.trial_registry import read, resolve  # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated   # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
OUT = REPO / "data" / "forward" / "loop_first_pass.json"

FAMILY = "ts_momentum"
CANDIDATE = {"N": 252}
CONVENTION_CUTOFF = "2026-08-25"
#: ~~`0.0176  # ts_momentum's position FLIPS per bar (Phase 1)`~~ was Phase-1
#: run starts, halved a second time below (CL-965). F260 / R-CL955-1: re-measured
#: in flips on the ETF basket (scripts/measure_turnover_table.py, 2026-12-04),
#: equal to loop_background.TURNOVER["ts_momentum"] (held by test_cl965).
TRIPS_PER_BAR = 0.0250          # ts_momentum's position FLIPS per bar, ETF basket
#: F254 / CL-937: the data gate's prior in COMPLETED round trips per bar, the
#: flips figure above through the gate's one conversion (two flips per trip).
GATE_TRIPS_PER_BAR = completed_trips_prior(TRIPS_PER_BAR)
MIN_TRADES = 30
MIN_TRADES_BASIS = (
    "chosen a priori: the 30-trade CLT rule of thumb — grade B/C "
    "practitioner literature per addendum 99; the grade-A alternative "
    "(MinTRL, R-CL-15) needs realised moments and binds at gate 1 door 1, "
    "not ex ante")


#: F70 / CL-784: the archive, and the whole series NAMED (never spliced) when it is refused.
BTC_ARCHIVE = REPO / "data" / "BTCUSDT_1d_full.csv"
BTC_WHOLE = "data/cache/BTC-USD_CC_daily.csv (EODHD BTC-USD.CC, another feed)"


def _load_btc(path=None):
    """The BTC archive, through the continuous-calendar check (F70 / CL-784).

    Six loop scripts load BTC through this one function. Until 2026-12-02 the
    archive had no bar for 2025-11, and they read it as whole: a 31-day move
    became one bar (the 44 trials it fed are named in
    `artifacts/cl784_btc_archive_hole/fed_trials.json`). The month is restored
    from the archive's own vendor; `require_continuous` refuses the next hole
    and names each run. A return across a hole is never computed."""
    from adaptive_apex.series import provenance as _pv
    path = BTC_ARCHIVE if path is None else path
    _pv.require_continuous(path, alternate=BTC_WHOLE)
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    series = []
    for r in rows:
        day = datetime.fromtimestamp(int(r["ts"]), tz=timezone.utc).date()
        series.append((day.isoformat(), float(r["close"])))
    return series


#: The eligible universe, in registry order, fixed before any result.
INSTRUMENTS = (
    {
        "instrument": "ISUS", "venue": "ibkr", "bar_size": "1d",
        "proxy": "SPY", "fields": ["close"],
        "load": lambda: rs.series_for(rs.load_prices(), ["SPY"])["SPY"],
        "cost": lambda dates, known_by=None: price_window(
            instrument_id="SPY", venue_id="ibkr",
            account_class="retail_spot", dates=dates, size_usd=10_000.0,
            interim_per_side_bps=rs.INTERIM_PER_SIDE_BPS,
            interim_basis=rs.INTERIM_BASIS, known_by=known_by),
        "provenance": (
            "vendor daily closes for SPY 2006-2026, single "
            "continuously-listed instrument, survivorship-free (no index "
            "reconstruction, no membership join); research proxy for ISUS — "
            "both track the S&P 500, ISUS is the accumulating UCITS "
            "wrapper; declared, not inferred"),
    },
    {
        "instrument": "SPUS", "venue": "ibkr", "bar_size": "1d",
        "proxy": None, "fields": [],
        "load": lambda: [],
        "cost": None,
        "provenance": (
            "no price series is held for SPUS; this provenance declares the "
            "ABSENCE — no vendor feed has been sourced for it (remedy "
            "route 2), and an empty series is submitted so the gate says so "
            "on the record rather than the instrument being skipped "
            "silently"),
    },
    {
        "instrument": "BTC-USD", "venue": "kraken", "bar_size": "1d",
        "proxy": "BTCUSDT", "fields": ["open", "high", "low", "close"],
        "load": _load_btc,
        "cost": lambda dates, known_by=None: price_window(
            instrument_id="BTC-USD", venue_id="kraken", known_by=known_by,
            account_class="retail_spot", dates=dates, size_usd=10_000.0,
            interim_per_side_bps=80.0,
            interim_basis=(
                "most conservative registered Kraken schedule (v2, 80 "
                "bps/side taker) applied as declared interim to "
                "pre-schedule history the registry deliberately refuses "
                "to price; R1's rule for the unmeasured is the "
                "conservative option")),
        "provenance": (
            "Binance BTCUSDT daily klines 2017-2026, consolidated with "
            "schema-v2 provenance sidecar (open-stamped UTC bars; the "
            "2025-11 hole restored from the same vendor 2026-12-02, F70 / "
            "CL-784, and a hole is refused at load); research proxy for "
            "Kraken BTC-USD; single asset, "
            "survivorship-free; declared, not inferred"),
    },
)


def _screen_and_maybe_spawn(cfg, effect, run_on, pool_ids, record):
    name = cfg["instrument"]
    rec = record["instruments"].setdefault(name, {})

    # ---- eligibility, resolved by the caller as the gate requires --------
    reg = build_default_registry()
    try:
        answer = reg.resolve(asset_id=name, venue=cfg["venue"],
                             as_of=_date.fromisoformat(run_on))
        tradeable = bool(answer.may_open_new)
    except EligibilityAbsent:
        tradeable = None

    # ---- station 1: the data gate ----------------------------------------
    series = cfg["load"]()
    closes = {d: px for d, px in series}
    labels = (filtered_labels([{"ts": d, "close": px} for d, px in series])
              if series else {})
    verdict = gate_evaluate(
        instrument=name, dated_closes=closes, fields_present=cfg["fields"],
        bar_size=cfg["bar_size"], provenance=cfg["provenance"],
        tradeable=tradeable, regime_labels=labels,
        family_trips_per_bar=GATE_TRIPS_PER_BAR,  # F254 / CL-937
        minimum_trades_per_cell=MIN_TRADES,
        minimum_trades_provenance=MIN_TRADES_BASIS)
    rec["data_gate"] = {
        "ready": verdict.ready,
        "waivers": [c.name for c in verdict.waivers],
        "untestable_cells": [c.label for c in verdict.untestable_cells]}
    print(f"[{name}] gate ready={verdict.ready} "
          f"waivers={[c.name for c in verdict.waivers]} "
          f"cannot-test={[c.label for c in verdict.untestable_cells]}")
    if not verdict.ready:
        hard = [f"{c.name}: {c.measured}" for c in verdict.checks
                if not c.met and not c.waiver]
        rec["data_gate"]["hard_failures"] = hard
        rec["data_gate"]["remedy_routes"] = list(verdict.remedy_routes)
        print(f"   NOT READY — {hard}; nothing counted, next instrument")
        return None

    # ---- station 4: the edge screen — registered, then computed ----------
    # development window only, label-covered bars only (F62 / CL-96: computed
    # BEFORE the screen, so the screen states the span it reads)
    idx = {d: i for i, (d, _) in enumerate(series)}
    strat_rets = rs.single_returns({name: series}, FAMILY, CANDIDATE, 0.0)
    dated = [(series[i][0], strat_rets[i - rs.WARMUP])
             for i in range(rs.WARMUP, len(series))]
    dated = [(d, r) for d, r in dated if d in labels]
    dev_n = boundary_for_dated(dated).index
    n_lb = CANDIDATE["N"]
    screen_rec = ScreenRecord(
        instrument=f"{name} {cfg['bar_size']}"
                   + (f" (proxy {cfg['proxy']})" if cfg["proxy"] else ""),
        position="long while the trailing 252-bar return is positive, "
                 "flat otherwise (E15a ts_momentum convention)",
        window_bars=n_lb, direction="positive", shape=effect.shape,
        tier="known_known", effect=effect.name, development_bars=dev_n)
    probe_id = (f"SCREEN-{screen_rec.instrument}-{screen_rec.shape}-"
                f"{run_on}-01").upper()
    if probe_id in pool_ids:
        row = next(t for t in read(POOL) if t.trial_id == probe_id)
        rec["edge_screen"] = {"trial_id": probe_id,
                              "result": row.result_summary,
                              "reused": True}
        print(f"   screen {probe_id} already in the pool; its answer "
              "stands, not re-asked")
        return None if "edge absent" in (row.result_summary or "") else "?"

    screen_trial = open_screen(POOL, screen_rec, date=run_on)
    print(f"   screen {screen_trial.trial_id} registered PROSPECTIVELY")

    dev_dates = [d for d, _ in dated[:dev_n]]

    on_r, off_r = [], []
    for d in dev_dates:
        i = idx[d]
        if i < n_lb + 1:
            continue
        signal = series[i - 1][1] > series[i - 1 - n_lb][1]
        r = math.log(series[i][1] / series[i - 1][1])
        (on_r if signal else off_r).append(r)
    mean_on = sum(on_r) / len(on_r)
    mean_off = sum(off_r) / len(off_r)
    var_on = sum((x - mean_on) ** 2 for x in on_r) / (len(on_r) - 1)
    var_off = sum((x - mean_off) ** 2 for x in off_r) / (len(off_r) - 1)
    welch_t = ((mean_on - mean_off)
               / math.sqrt(var_on / len(on_r) + var_off / len(off_r)))
    present = mean_on > mean_off
    screen_result = (
        f"{'edge present' if present else 'edge absent'} in the published "
        f"direction: on-signal mean {mean_on * 1e4:.2f} bps/day "
        f"(n={len(on_r)}), off-signal {mean_off * 1e4:.2f} bps/day "
        f"(n={len(off_r)}), Welch t={welch_t:.2f}; development window only, "
        f"{len(dev_dates)} bars; no significance threshold is ruled, the "
        "sign decides progression")
    resolve(POOL, screen_trial.trial_id, result_summary=screen_result,
            date=run_on)
    rec["edge_screen"] = {"trial_id": screen_trial.trial_id,
                          "result": screen_result}
    print(f"   resolved: {screen_result}")
    if not present:
        return None

    # ---- station 5: spawn ------------------------------------------------
    seq = 1 + sum(1 for t in pool_ids if t.startswith("S-CL-"))
    strategy = spawn(
        POOL, strategy_id=f"S-CL-{seq:03d}", spawned_on=run_on,
        shape=effect.shape, convention_cutoff=CONVENTION_CUTOFF,
        instrument=name, bar_size=cfg["bar_size"],
        origin=origin_for(effect.shape),     # F05 / CL-80
        origin_reference=(f"{effect.citation}; screen "
                          f"{screen_trial.trial_id}"),
        mechanism_stated=True,
        route="sweep",      # F05: the fixed hand-list sweep (creation_route)
        e_fields={
            "E9_entry": "trailing 252-bar return > 0 "
                        "(E15a ts_momentum convention)",
            "E10_exit": "trailing 252-bar return <= 0 (same convention, "
                        "same line — no separate stop)",
            "E11_holding": "while the entry condition holds; re-evaluated "
                           "each daily bar",
            "E12_lookback": "N=252 bars — the convention's candidate; the "
                            "pre-registered sweep {63,126,189,252} is NOT "
                            "run in this pass",
            "E13_sizing": "full notional long/flat (the library runner's "
                          "single-instrument convention; w_form flat per "
                          "R-CL-09)",
            "E14_benchmark": "holding the instrument — a long/flat timing "
                             "rule is decided against HOLD, not cash "
                             "(strategy-run-order, measured on S023)",
        })
    rec["spawn"] = {"strategy_id": strategy.strategy_id,
                    "family": strategy.binding.family,
                    "tier": strategy.tier}
    print(f"   spawned {strategy.strategy_id} "
          f"({strategy.binding.shape} -> {strategy.binding.family}, "
          f"tier {strategy.tier}); trial registered")

    # ---- station 6: the pilot, net of resolved cost ----------------------
    cost_basis = cfg["cost"]([d for d, _ in series], known_by=run_on)  # CL-222
    cost = cost_basis.round_trip_bps / 10_000
    net = rs.single_returns({name: series}, FAMILY, CANDIDATE, cost)
    dated_net = [(series[i][0], net[i - rs.WARMUP])
                 for i in range(rs.WARMUP, len(series))]
    dated_net = [(d, r) for d, r in dated_net if d in labels]
    dev_n = boundary_for_dated(dated_net).index
    in_sample = dated_net[:dev_n]
    # F240 / CL-895: the pilot sized and counted in COMPLETED round trips off
    # this cell's own development positions (F198's unit); ~~`trips_per_bar=
    # TRIPS_PER_BAR`~~ was the Phase 1 table in position flips, two per trip
    from adaptive_apex.research.pilot_test import cell_dev_unit
    dev_positions, dev_unit = cell_dev_unit(
        series, rs.SINGLE[FAMILY], CANDIDATE, [d for d, _ in in_sample],
        warmup=rs.WARMUP)
    pilot = run_pilot(
        POOL, strategy=strategy,
        in_sample_returns=[r for _, r in in_sample],
        holdout_start_index=dev_n, minimum_trades=MIN_TRADES,
        minimum_trades_provenance=MIN_TRADES_BASIS,
        trips_per_bar=dev_unit.trips_per_bar,
        regime_labels={d: labels[d] for d, _ in in_sample}, run_on=run_on,
        in_sample_positions=dev_positions)
    rec["pilot"] = {
        "outcome": pilot.outcome, "window_bars": pilot.window_bars,
        "completed_trades": pilot.completed_trades,
        "regimes_spanned": pilot.regimes_spanned,
        "pilot_sharpe": pilot.pilot_sharpe,
        "pilot_net_return": pilot.pilot_net_return,
        "cost_summary": cost_basis.summary()}
    print(f"   pilot {pilot.outcome.upper()}: {pilot.reason}")
    print(f"   cost: {cost_basis.summary()[:160]}")
    return strategy


def main() -> None:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()
    record = {"run_on": args.run_on, "instruments": {}}

    split = opening_split()
    effect = known_knowns.INVENTORY[0]
    record["tier_budget"] = split
    record["effect"] = {"name": effect.name, "grade": effect.grade,
                        "citation": effect.citation}
    print(f"[budget] opening split {split} — first try is KK's")
    print(f"[queue]  first entry: {effect.name} (grade {effect.grade}) "
          f"-> shape {effect.shape}")

    pool_ids = {t.trial_id for t in read(POOL)}
    for cfg in INSTRUMENTS:
        _screen_and_maybe_spawn(cfg, effect, args.run_on, pool_ids, record)

    OUT.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"\nwritten: {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
