"""S-CL-002: the count-kill's ruled continuation — the sweep's shortest
lookback, respawned under a new id, one new counted trial plus its pilot.

WHY THIS RESPAWN, AND WHY IT IS NOT P-HACKING
==============================================
S-CL-001 (trend on BTC-USD, N=252) was killed by its pilot on the FIRST of
the two defined violations: 11 completed trades against the 30 minimum. The
kill consulted the TRADE COUNT only — the pilot's performance fields exist
but no progression decision here reads them. The adjustment is
count-feasibility: N=63 is the SHORTEST lookback in the E15a ts_momentum
convention's pre-registered sweep {63,126,189,252}, and the shortest
lookback is the highest-turnover member — the one change that addresses a
trade-count shortfall, taken from a grid frozen before any of this ran.

R-CL-22 is followed to the letter: the change arrives as a NEW spawn under
a NEW id via `respawn`, citing S-CL-001 (R-CL-20), costing one new counted
trial. The predecessor is reconstructed from its registered record — the
pool row is the memory; reconstruction registers nothing.

If this pilot also kills, the family parks on this instrument (the data
gate's remedy route 4) and the queue moves on — a second count-kill would
say the family's testable turnover on BTC does not reach the minimum at any
pre-registered lookback this history can hold.

All other numbers carry their basis from `loop_first_pass.py` unchanged:
turnover 0.0176 a-priori from the Phase 1 measurement (the pilot verifies
the actual), minimum 30 chosen a priori, cost the conservative declared
interim, holdout the runner's 25%-by-count, FILTERED labels only.

Usage:
    python scripts/loop_second_try.py --run-on 2026-08-28
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import scripts.run_specifications as rs                      # noqa: E402
import scripts.loop_first_pass as fp                         # noqa: E402
from adaptive_apex.research.pilot_test import run_pilot      # noqa: E402
from adaptive_apex.research.shape_family_map import bind     # noqa: E402
from adaptive_apex.research.spawn import (                   # noqa: E402
    SpawnedStrategy, respawn)
from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
OUT = REPO / "data" / "forward" / "loop_second_try.json"

NEW_N = 63  # the pre-registered sweep's shortest member — count-based choice


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()

    btc = next(c for c in fp.INSTRUMENTS if c["instrument"] == "BTC-USD")

    # The predecessor, reconstructed from its registered record — the pool
    # row is the memory; nothing is registered by rebuilding the object.
    predecessor = SpawnedStrategy(
        strategy_id="S-CL-001", spawned_on="2026-08-28",
        binding=bind("trend", convention_cutoff=fp.CONVENTION_CUTOFF),
        instrument="BTC-USD", bar_size="1d", origin="mechanism-cited",
        origin_reference=("Moskowitz, Ooi & Pedersen (2012), 'Time Series "
                          "Momentum', JFE; screen SCREEN-BTC-USD 1D (PROXY "
                          "BTCUSDT)-TREND-2026-08-28-01"),
        tier="known_known", w_form="flat",
        e_fields={}, has_silent_e_field=False, respawn_of=None)

    strategy = respawn(
        POOL, predecessor=predecessor, new_strategy_id="S-CL-002",
        spawned_on=args.run_on,
        origin_reference=(predecessor.origin_reference
                          + "; respawn of S-CL-001 after its pilot's "
                            "trade-count kill (11 < 30) — count-based "
                            "adjustment to the sweep's shortest lookback, "
                            "no performance consulted"),
        e_fields={
            "E9_entry": f"trailing {NEW_N}-bar return > 0 (E15a ts_momentum "
                        "convention; sweep member, not the candidate)",
            "E10_exit": f"trailing {NEW_N}-bar return <= 0 (same line)",
            "E11_holding": "while the entry condition holds; re-evaluated "
                           "each daily bar",
            "E12_lookback": f"N={NEW_N} bars — the SHORTEST member of the "
                            "pre-registered sweep {63,126,189,252}, chosen "
                            "on trade-count feasibility after S-CL-001's "
                            "pilot kill; not the convention's candidate, "
                            "and stated as such",
            "E13_sizing": "full notional long/flat (runner convention; "
                          "w_form flat per R-CL-09)",
            "E14_benchmark": "holding the instrument — long/flat decides "
                             "against HOLD, not cash",
        })
    print(f"respawned {strategy.strategy_id} (cites "
          f"{strategy.respawn_of}); trial registered")

    series = btc["load"]()
    labels = filtered_labels([{"ts": d, "close": px} for d, px in series])
    cost_basis = btc["cost"]([d for d, _ in series])
    cost = cost_basis.round_trip_bps / 10_000
    net = rs.single_returns({"BTC-USD": series}, fp.FAMILY, {"N": NEW_N},
                            cost)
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
        trips_per_bar=fp.TRIPS_PER_BAR,
        regime_labels={d: labels[d] for d, _ in in_sample},
        run_on=args.run_on)
    print(f"pilot {pilot.outcome.upper()}: {pilot.reason}")

    OUT.write_text(json.dumps({
        "run_on": args.run_on, "strategy_id": strategy.strategy_id,
        "respawn_of": strategy.respawn_of, "lookback": NEW_N,
        "pilot": {"outcome": pilot.outcome,
                  "window_bars": pilot.window_bars,
                  "completed_trades": pilot.completed_trades,
                  "regimes_spanned": pilot.regimes_spanned,
                  "pilot_sharpe": pilot.pilot_sharpe,
                  "pilot_net_return": pilot.pilot_net_return,
                  "cost_summary": cost_basis.summary()},
    }, indent=2), encoding="utf-8")
    print(f"written: {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
