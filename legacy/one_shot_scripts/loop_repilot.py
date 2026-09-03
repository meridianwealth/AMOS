"""The measured-turnover respawns: five near-misses re-piloted with each
instrument's OWN turnover, park on a second kill. Ten counted trials.

THE FINDING THIS ACTS ON
=========================
Every spawn of the KK queue died on the pilot's trade-count door, most by a
hair (29/30, 28/30, 25/30, 24/30, 21/30). The cause is systematic, not
strategic: the window rule sizes from the FAMILY turnover measured on the
session-market universe (Phase 1), and each pilot then MEASURED this
instrument's actual turnover lower — so every window came out a few trades
short. The pilots did their job: the a-priori estimate is now replaced by
an instrument-level measurement, cited to the pilot trial that made it.

WHY A RESPAWN AND NOT A RE-RUN
===============================
R-CL-22 names the WINDOW among the things whose change is a new spawn under
a new id, and the pilot window is derived from the turnover estimate — so
the corrected estimate arrives as a respawn citing its predecessor
(R-CL-20), one counted trial each, plus the new pilot's own trial. Nothing
about the strategy's rule changes; the E-fields carry forward verbatim.

THE MEASURED TURNOVERS (each = completed trades / window bars of the
predecessor's pilot, the pilot trial being the citation):

    S-CL-003 stretch ISUS      25 / 1450 = 0.01724
    S-CL-004 seasonality ISUS  29 /  622 = 0.04662
    S-CL-005 seasonality BTC   21 /  622 = 0.03376
    S-CL-006 rsi ISUS          28 / 2400 = 0.01167
    S-CL-007 breakout BTC      24 / 1108 = 0.02166

THE PARK RULE, STATED BEFORE ANY PILOT RUNS: a second count-kill parks the
(family, instrument) cell — remedy route 4, shortfall recorded, budget
elsewhere. The measured estimate centres the expected count exactly on the
minimum, so some of these will die again; that is the rule deciding, not a
number chosen to pass.

DETERMINISM: no clock, no randomness, no network.

Usage:
    python scripts/loop_repilot.py --run-on 2026-08-28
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
from adaptive_apex.research.pilot_test import run_pilot      # noqa: E402
from adaptive_apex.research.shape_family_map import bind     # noqa: E402
from adaptive_apex.research.spawn import (                   # noqa: E402
    SpawnedStrategy, respawn)
from adaptive_apex.research.trial_registry import read, resolve  # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
OUT = REPO / "data" / "forward" / "loop_repilot.json"

#: (predecessor, family, shape, instrument, measured trades, window bars)
CASES = (
    ("S-CL-003", "stretch_reversion", "stretch", "ISUS", 25, 1450),
    ("S-CL-004", "seasonality", "calendar", "ISUS", 29, 622),
    ("S-CL-005", "seasonality", "calendar", "BTC-USD", 21, 622),
    ("S-CL-006", "rsi_reversion", "oscillator_extreme", "ISUS", 28, 2400),
    ("S-CL-007", "breakout", "breakout", "BTC-USD", 24, 1108),
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()
    record = {"run_on": args.run_on, "respawns": {}}
    pool_ids = {t.trial_id for t in read(POOL)}

    for pred_id, family, shape, inst, trades, window in CASES:
        trips = trades / window
        basis = (f"derived from data: {trades} completed trades over the "
                 f"{window}-bar pilot window of {pred_id} (trial "
                 f"{pred_id}-PILOT) — this instrument's own measured "
                 "turnover, replacing the session-universe family estimate")
        cfg = next(c for c in fp.INSTRUMENTS if c["instrument"] == inst)
        series = cfg["load"]()
        labels = filtered_labels(
            [{"ts": d, "close": px} for d, px in series])
        params = rs.GRIDS[family][1]

        predecessor = SpawnedStrategy(
            strategy_id=pred_id, spawned_on=args.run_on,
            binding=bind(shape, convention_cutoff=fp.CONVENTION_CUTOFF),
            instrument=inst, bar_size="1d", origin="mechanism-cited",
            origin_reference=f"see the {pred_id} row in the pool",
            tier="known_known", w_form="flat",
            e_fields={**kq.E_COMMON, **kq.E_FIELDS[family]},
            has_silent_e_field=False, respawn_of=None)
        sid = kq._next_id(pool_ids)
        strategy = respawn(
            POOL, predecessor=predecessor, new_strategy_id=sid,
            spawned_on=args.run_on,
            origin_reference=(
                f"respawn of {pred_id} after its trade-count kill "
                f"({trades} < 30): the pilot WINDOW re-derives from the "
                "instrument's measured turnover (R-CL-22 counts a window "
                f"change as a new spawn). {basis}"))
        pool_ids.add(sid)

        cost_basis = cfg["cost"]([d for d, _ in series])
        net = rs.single_returns({inst: series}, family, params,
                                cost_basis.round_trip_bps / 10_000)
        dated = [(series[i][0], net[i - rs.WARMUP])
                 for i in range(rs.WARMUP, len(series))]
        dated = [(d, r) for d, r in dated if d in labels]
        dev_n = int(len(dated) * 0.75)
        in_sample = dated[:dev_n]
        pilot = run_pilot(
            POOL, strategy=strategy,
            in_sample_returns=[r for _, r in in_sample],
            holdout_start_index=dev_n, minimum_trades=fp.MIN_TRADES,
            minimum_trades_provenance=fp.MIN_TRADES_BASIS,
            trips_per_bar=trips,
            regime_labels={d: labels[d] for d, _ in in_sample},
            run_on=args.run_on)
        fate = (f"pilot {pilot.outcome}: {pilot.reason}"
                + ("" if pilot.outcome == "continue" else
                   f". Second count-kill: {family} PARKS on {inst} "
                   "(route 4), stated before this pilot ran."))
        resolve(POOL, sid, result_summary=fate[:600], date=args.run_on)
        record["respawns"][sid] = {
            "respawn_of": pred_id, "family": family, "instrument": inst,
            "measured_trips_per_bar": round(trips, 5),
            "pilot": {"outcome": pilot.outcome,
                      "window_bars": pilot.window_bars,
                      "completed_trades": pilot.completed_trades,
                      "regimes_spanned": pilot.regimes_spanned,
                      "pilot_sharpe": pilot.pilot_sharpe,
                      "pilot_net_return": pilot.pilot_net_return}}
        print(f"{sid} (re: {pred_id} {family}/{inst}) pilot "
              f"{pilot.outcome.upper()}: {pilot.reason[:100]}")

    OUT.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"\nwritten: {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
