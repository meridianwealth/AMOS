"""Route 2 taken: all twelve extendable pilot survivors respawned onto
inception-to-date windows, re-piloted. No candidate is selected on seen
results — GSG and BTC rows are excluded only because no earlier data
EXISTS for them (stated, not chosen).

Each respawn cites its predecessor (R-CL-20); the change is the WINDOW
(R-CL-22): dev and holdout re-derive from the inception-to-date series
fetched under addendum 128 (EODHD adjusted closes, overlap-verified at
0.0000% divergence). The a-priori turnover for each pilot is the
PREDECESSOR'S OWN MEASURED value — the best estimate the estate holds —
and a count-kill earns one further measured respawn, park after (the
standing rule).

The honesty flag is decided here, before any judgment: every extended
holdout ends 2026 and therefore CONTAINS the 2021-2026 slice batches 1-3
already revealed; the seen fraction is recorded per instrument and rides
into batch 4's rows.

Usage:
    python scripts/loop_extended_pilots.py --run-on 2026-08-28
"""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import scripts.run_specifications as rs                      # noqa: E402
import scripts.loop_first_pass as fp                         # noqa: E402
import scripts.loop_kk_queue as kq                           # noqa: E402
import scripts.loop_open_universe as ou                      # noqa: E402
from adaptive_apex.research.backtest_costs import price_window  # noqa: E402
from adaptive_apex.research.pilot_test import (              # noqa: E402
    PilotRefused, run_pilot)
from adaptive_apex.research.shape_family_map import bind     # noqa: E402
from adaptive_apex.research.spawn import (                   # noqa: E402
    SpawnedStrategy, origin_for, respawn)
from adaptive_apex.research.trial_registry import read, resolve  # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated   # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
EXT = REPO / "data" / "panel_extended"
OUT = REPO / "data" / "forward" / "loop_extended_pilots.json"

#: research series per instrument key (ISUS's research proxy is SPY).
SERIES_FILE = {"ISUS": "SPY", "EFA": "EFA", "IEF": "IEF", "VNQ": "VNQ"}

#: (predecessor, family, shape, instrument, params, predecessor's measured
#:  trips/bar)
CASES = (
    ("S-CL-008", "stretch_reversion", "stretch", "ISUS", None, 32 / 1740),
    ("S-CL-009", "seasonality", "calendar", "ISUS", None, 30 / 644),
    ("S-CL-011", "rsi_reversion", "oscillator_extreme", "ISUS", None,
     30 / 2572),
    ("S-CL-015", "ma_cross", "ma_cross", "ISUS", {"N": 50}, 33 / 1358),
    ("S-CL-022", "stretch_reversion", "stretch", "EFA", None, 33 / 1450),
    ("S-CL-026", "rsi_reversion", "oscillator_extreme", "EFA", None,
     33 / 2400),
    ("S-CL-034", "ts_momentum", "trend", "IEF", None, 33 / 3197),
    ("S-CL-038", "breakout", "breakout", "IEF", None, 31 / 1385),
    ("S-CL-040", "ma_cross", "ma_cross", "IEF", None, 33 / 1940),
    ("S-CL-035", "stretch_reversion", "stretch", "VNQ", None, 33 / 1612),
    ("S-CL-036", "seasonality", "calendar", "VNQ", None, 30 / 644),
    ("S-CL-037", "rsi_reversion", "oscillator_extreme", "VNQ", None,
     30 / 2572),
)


def load_extended(inst):
    ticker = SERIES_FILE[inst]
    rows = list(csv.DictReader(
        open(EXT / f"{ticker}_eod_adjusted.csv", encoding="utf-8")))
    return [(r["date"], float(r["adjusted_close"])) for r in rows]


def ext_cost(inst, dates, known_by=None):
    if inst == "ISUS":
        cfg = next(c for c in fp.INSTRUMENTS if c["instrument"] == "ISUS")
        return cfg["cost"](dates, known_by=known_by)
    return price_window(
        instrument_id="SPY", venue_id="ibkr", account_class="retail_spot",
        dates=dates, size_usd=10_000.0,
        interim_per_side_bps=rs.INTERIM_PER_SIDE_BPS,
        interim_basis=rs.INTERIM_BASIS, known_by=known_by)      # CL-222


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()
    run_on = args.run_on
    pool_ids = {t.trial_id for t in read(POOL)}
    record = {"run_on": run_on, "cases": {}, "survivors": []}

    # per-instrument prep, and the seen-fraction of each extended holdout
    prep = {}
    for inst in {c[3] for c in CASES}:
        series = load_extended(inst)
        labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
        cost = ext_cost(inst, [d for d, _ in series], run_on).round_trip_bps / 1e4
        prep[inst] = (series, labels, cost)
        # dated length on the OLD panel determined the revealed window start
        n_ext = len([1 for d, _ in series if d in labels])
        record.setdefault("holdout_notes", {})[inst] = (
            f"extended series {series[0][0]}..{series[-1][0]}; holdout = "
            f"most recent 25% of {n_ext} label-covered bars; the 2021-2026 "
            "slice inside it was revealed by batches 1-3 "
            "(holdout_is_lab_unseen false, fraction stated in batch 4)")

    for pred_id, family, shape, inst, params, trips0 in CASES:
        # F17 / CL-1625: a case without params runs the convention in force on the run day
        if not params:
            import scripts.loop_background as lb
            params = lb.spawn_candidate(family, inst, "1d", run_on)
        series, labels, cost = prep[inst]
        net = rs.single_returns({inst: series}, family, params, cost)
        dated = [(series[i][0], net[i - rs.WARMUP])
                 for i in range(rs.WARMUP, len(series))]
        dated = [(d, r) for d, r in dated if d in labels]
        dev_n = boundary_for_dated(dated).index
        in_sample = dated[:dev_n]
        plabels = {d: labels[d] for d, _ in in_sample}
        # F05 / CL-80: the origin is derived from the inventory, the tier from it.
        _origin = origin_for(shape)
        tier = ("known_known" if _origin == "mechanism-cited" else "known_unknown")
        pred = SpawnedStrategy(
            strategy_id=pred_id, spawned_on=run_on,
            binding=bind(shape, convention_cutoff=fp.CONVENTION_CUTOFF),
            instrument=inst, bar_size="1d", origin=_origin,
            origin_reference=f"see the {pred_id} row in the pool",
            tier=tier, w_form="flat",
            e_fields={**kq.E_COMMON, **kq.e_fields_for(family, params)},
            has_silent_e_field=False, respawn_of=None,
            route="sweep")      # F05: born by the sweep (creation_route)
        sid = kq._next_id(pool_ids)
        strategy = respawn(
            POOL, predecessor=pred, new_strategy_id=sid, spawned_on=run_on,
            origin_reference=(f"respawn of {pred_id} onto the inception-to-"
                              f"date series (route 2, addendum 128): the "
                              "window changes, nothing else; a-priori "
                              f"turnover = predecessor's measured "
                              f"{trips0:.5f}"))
        pool_ids.add(sid)
        crec = record["cases"].setdefault(sid, {"respawn_of": pred_id,
                                                "family": family,
                                                "instrument": inst})
        trips = trips0
        # F240 / CL-895: `trips0` is already a round-trip rate (the
        # predecessor's pilot count), so the window's unit stands; the pilot
        # now COUNTS off this cell's development positions (F198 / CL-38),
        # never off net-return runs (measured 0.73x to 2.15x off, L01)
        from adaptive_apex.research.pilot_test import cell_dev_unit
        dev_positions, _dev_unit = cell_dev_unit(
            series, rs.SINGLE[family], params, [d for d, _ in in_sample],
            warmup=rs.WARMUP)
        survived = None
        for attempt in ("first", "measured"):
            try:
                pilot = run_pilot(
                    POOL, strategy=strategy,
                    in_sample_returns=[r for _, r in in_sample],
                    holdout_start_index=dev_n,
                    minimum_trades=fp.MIN_TRADES,
                    minimum_trades_provenance=fp.MIN_TRADES_BASIS,
                    trips_per_bar=trips, regime_labels=plabels,
                    run_on=run_on, in_sample_positions=dev_positions)
            except PilotRefused as exc:
                resolve(POOL, strategy.strategy_id,
                        result_summary=f"pilot REFUSED: {exc}. Parked."[:600],
                        date=run_on)
                crec[attempt] = "refused"
                break
            crec[attempt] = {"outcome": pilot.outcome,
                             "trades": pilot.completed_trades,
                             "window": pilot.window_bars}
            if pilot.outcome == "continue":
                resolve(POOL, strategy.strategy_id,
                        result_summary=("pilot continue: "
                                        f"{pilot.reason}")[:600],
                        date=run_on)
                survived = (strategy.strategy_id, family, inst,
                            pilot.completed_trades / pilot.window_bars,
                            params)
                break
            if attempt == "measured" or pilot.regimes_spanned < 2:
                resolve(POOL, strategy.strategy_id,
                        result_summary=(f"pilot kill: {pilot.reason}. "
                                        "PARKS (route 4).")[:600],
                        date=run_on)
                break
            measured = pilot.completed_trades / pilot.window_bars
            resolve(POOL, strategy.strategy_id,
                    result_summary=(f"pilot kill: {pilot.reason}. Respawned "
                                    f"at measured {measured:.5f}.")[:600],
                    date=run_on)
            sid2 = kq._next_id(pool_ids)
            strategy = respawn(
                POOL, predecessor=strategy, new_strategy_id=sid2,
                spawned_on=run_on,
                origin_reference=(strategy.origin_reference
                                  + f"; measured respawn {measured:.5f}"))
            pool_ids.add(sid2)
            trips = measured
        tag = survived[0] if survived else "-"
        print(f"{pred_id} -> {sid}{'' if not survived else ''} "
              f"({family}/{inst}): "
              f"{'SURVIVES as ' + tag if survived else 'parked/killed'}")
        if survived:
            record["survivors"].append({
                "strategy_id": survived[0], "family": family,
                "instrument": inst,
                "measured_trips_per_bar": round(survived[3], 6),
                "params": survived[4]})

    OUT.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"\nsurvivors: {[s['strategy_id'] for s in record['survivors']]}")
    print(f"written: {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
