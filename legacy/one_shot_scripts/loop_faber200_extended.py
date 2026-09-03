"""The parked N=200 cells un-park: route 2 delivered the history their
pilots refused for lacking.

THE MECHANISM FINDING THIS ACTS ON (stated before any result)
==============================================================
BATCH-004's best row (S-CL-045, SMA-50 daily) passed every door except
the KC comparators — and failed those at 0.126x, because DAILY
re-evaluation at N=50 trades ~130 round trips against a 9x buy-and-hold.
The published mechanism (Faber 2007) lives at the SLOW parameterisation —
N=200 — whose measured turnover (0.0081 trips/bar on ISUS) derives a
3,704-bar pilot window. The old 3,688-bar dev could not hold it, the
pilot REFUSED (never shrank), and the cells parked with "source longer
history" named as their remedy. The extended series now hold ~6,100
(ISUS) and ~4,400 (EFA) dev bars: the parking reason is REMOVED, and
re-opening the cell is the remedy branch's own cycle, not a retry of a
settled question. IEF's N=200 cell already received its extended-window
test (S-CL-050, killed); BTC and VNQ have no extension or no screen —
each exclusion stated, none selected.

Chain per instrument: respawn citing the parked predecessor; pilot at
the predecessor's measured turnover; one further measured respawn on a
count-kill; park after (the standing rule).

Usage:
    python scripts/loop_faber200_extended.py --run-on 2026-08-28
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import scripts.run_specifications as rs                      # noqa: E402
import scripts.loop_first_pass as fp                         # noqa: E402
import scripts.loop_kk_queue as kq                           # noqa: E402
import scripts.loop_ku_pass as ku                            # noqa: E402
import scripts.loop_extended_pilots as ep                    # noqa: E402
from adaptive_apex.research.pilot_test import (              # noqa: E402
    PilotRefused, run_pilot)
from adaptive_apex.research.shape_family_map import bind     # noqa: E402
from adaptive_apex.research.spawn import (                   # noqa: E402
    SpawnedStrategy, respawn)
from adaptive_apex.research.trial_registry import read, resolve  # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
OUT = REPO / "data" / "forward" / "loop_faber200_extended.json"

#: (parked predecessor, instrument, predecessor's measured trips/bar)
CASES = (("S-CL-014", "ISUS", 11 / 1358), ("S-CL-039", "EFA", 28 / 1358))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()
    run_on = args.run_on
    pool_ids = {t.trial_id for t in read(POOL)}
    record = {"run_on": run_on, "cases": {}, "survivors": []}

    for pred_id, inst, trips0 in CASES:
        series = ep.load_extended(inst)
        labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
        cost = ep.ext_cost(inst, [d for d, _ in series]).round_trip_bps / 1e4
        net = rs.single_returns({inst: series}, "ma_cross", {"N": 200}, cost)
        dated = [(series[i][0], net[i - rs.WARMUP])
                 for i in range(rs.WARMUP, len(series))]
        dated = [(d, r) for d, r in dated if d in labels]
        dev_n = int(len(dated) * 0.75)
        in_sample = dated[:dev_n]
        plabels = {d: labels[d] for d, _ in in_sample}

        pred = SpawnedStrategy(
            strategy_id=pred_id, spawned_on=run_on,
            binding=bind("ma_cross",
                         convention_cutoff=fp.CONVENTION_CUTOFF),
            instrument=inst, bar_size="1d", origin="mechanism-cited",
            origin_reference=f"see the {pred_id} row in the pool",
            tier="known_unknown", w_form="flat",
            e_fields=ku.MA_E_FIELDS, has_silent_e_field=False,
            respawn_of=None)
        sid = kq._next_id(pool_ids)
        strategy = respawn(
            POOL, predecessor=pred, new_strategy_id=sid, spawned_on=run_on,
            e_fields=ku.MA_E_FIELDS,
            origin_reference=("Faber (2007), KU tier; the parked N=200 "
                              f"cell re-opened by route 2: {pred_id}'s "
                              "pilot refused for lack of history, the "
                              "extended series holds the derived window, "
                              "so the parking reason is removed — the "
                              "remedy branch's own cycle"))
        pool_ids.add(sid)
        crec = record["cases"].setdefault(sid, {"respawn_of": pred_id,
                                                "instrument": inst})
        trips = trips0
        for attempt in ("first", "measured"):
            try:
                pilot = run_pilot(
                    POOL, strategy=strategy,
                    in_sample_returns=[r for _, r in in_sample],
                    holdout_start_index=dev_n,
                    minimum_trades=fp.MIN_TRADES,
                    minimum_trades_provenance=fp.MIN_TRADES_BASIS,
                    trips_per_bar=trips, regime_labels=plabels,
                    run_on=run_on)
            except PilotRefused as exc:
                resolve(POOL, strategy.strategy_id,
                        result_summary=f"pilot REFUSED: {exc}."[:600],
                        date=run_on)
                crec[attempt] = "refused"
                break
            crec[attempt] = {"outcome": pilot.outcome,
                             "trades": pilot.completed_trades,
                             "window": pilot.window_bars}
            print(f"[{inst}] {strategy.strategy_id} pilot "
                  f"{pilot.outcome.upper()}: {pilot.reason[:95]}")
            if pilot.outcome == "continue":
                resolve(POOL, strategy.strategy_id,
                        result_summary=("pilot continue: "
                                        f"{pilot.reason}")[:600],
                        date=run_on)
                record["survivors"].append({
                    "strategy_id": strategy.strategy_id,
                    "instrument": inst,
                    "measured_trips_per_bar":
                        pilot.completed_trades / pilot.window_bars})
                break
            if attempt == "measured" or pilot.regimes_spanned < 2:
                resolve(POOL, strategy.strategy_id,
                        result_summary=(f"pilot kill: {pilot.reason}. "
                                        "PARKS.")[:600], date=run_on)
                break
            measured = pilot.completed_trades / pilot.window_bars
            resolve(POOL, strategy.strategy_id,
                    result_summary=(f"pilot kill: {pilot.reason}. "
                                    f"Respawned at {measured:.5f}.")[:600],
                    date=run_on)
            sid2 = kq._next_id(pool_ids)
            strategy = respawn(
                POOL, predecessor=strategy, new_strategy_id=sid2,
                spawned_on=run_on,
                origin_reference=(strategy.origin_reference
                                  + f"; measured respawn {measured:.5f}"))
            pool_ids.add(sid2)
            trips = measured

    OUT.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"survivors: {[s['strategy_id'] for s in record['survivors']]}")


if __name__ == "__main__":
    main()
