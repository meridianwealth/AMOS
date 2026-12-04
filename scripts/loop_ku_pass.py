"""The KU tier's first hypothesis: Faber's SMA timing, screened, spawned,
piloted — with the count-respawn rule carried from the KK pass.

WHY THIS HYPOTHESIS, AND WHY IT IS KU AND NOT KK
=================================================
BATCH-001 failed 0/5, and the two binding doors were MinTRL and KC1-KC3 —
no long/flat rule beat 1.25x buy-and-hold per unit drawdown on assets in
secular bulls. The KK queue is exhausted for the eligible universe, so the
tier budget's next lane is known_unknown (35%): mechanism stated before
test.

The hypothesis (written here, BEFORE the test, as the tier requires):
**Faber (2007), 'A Quantitative Approach to Tactical Asset Allocation' —
a slow moving-average filter on a broad risk asset sidesteps PROLONGED
drawdowns, because major bear markets develop gradually below trend. The
mechanism is crash avoidance, not day-level return prediction — which is
precisely the shape of edge KC1 rewards (return per unit of max drawdown)
and the KK trend entry could not deliver.** It is KU, not KK, because the
inventory's trend entry screens as the `trend` shape (MOP's sign rule) and
confirming Faber with that citation would be a shape mismatch the screen
refuses; this is a distinct mechanism with practitioner-grade (B) evidence,
so it enters as a hypothesis, not a confirmation.

Parameters are E15a's `ma_cross` convention: entry close > SMA(N), exit
close <= SMA(N) (same line, no separate stop), candidate N=200 daily — the
convention's own note applies: 200 is the conventional daily analogue of
Faber's 10-month figure, chosen a priori, not his parameter.

Family turnover 0.0221 trips/bar (Phase 1, session universe) sizes the
pilots a-priori; the count-respawn rule from addendum 125 is carried
verbatim — a count-kill respawns ONCE at the instrument's own measured
turnover, and a second kill parks the cell (stated here, before any pilot).

DETERMINISM: no clock, no randomness, no network; idempotent via the pool.

Usage:
    python scripts/loop_ku_pass.py --run-on 2026-08-28
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import scripts.run_specifications as rs                      # noqa: E402
import scripts.loop_first_pass as fp                         # noqa: E402
import scripts.loop_kk_queue as kq                           # noqa: E402
from adaptive_apex.research.edge_screen import (             # noqa: E402
    ScreenRecord, open_screen)
from adaptive_apex.research.pilot_test import run_pilot      # noqa: E402
from adaptive_apex.research.spawn import origin_for, spawn, respawn  # noqa: E402
from adaptive_apex.research.trial_registry import read, resolve  # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated   # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
OUT = REPO / "data" / "forward" / "loop_ku_pass.json"

FAMILY = "ma_cross"
CANDIDATE = {"N": 200}
TRIPS_APRIORI = 0.0221   # Phase 1 family measurement (addendum 99)
HYPOTHESIS = (
    "Faber (2007): a slow moving-average filter on a broad risk asset "
    "sidesteps prolonged drawdowns because major bear markets develop "
    "gradually below trend; the mechanism is crash avoidance, which is the "
    "edge shape KC1 rewards (return per unit max drawdown), not day-level "
    "return prediction")

MA_E_FIELDS = {
    "E9_entry": "close > SMA(200) (E15a ma_cross convention; the daily "
                "analogue of Faber 2007's 10-month SMA, chosen a priori "
                "and stated as such)",
    "E10_exit": "close <= SMA(200) — the same line, no separate stop",
    "E11_holding": "while the entry condition holds; re-evaluated each "
                   "daily bar",
    "E12_lookback": "N=200 — the convention's candidate; sweep "
                    "{50,100,150,200,250} pre-registered, not run here",
    "E13_sizing": "full notional long/flat (runner convention; w_form flat "
                  "per R-CL-09)",
    "E14_benchmark": "holding the instrument — long/flat decides against "
                     "HOLD, not cash",
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()
    run_on = args.run_on
    record = {"run_on": run_on, "hypothesis": HYPOTHESIS, "instruments": {}}
    pool_ids = {t.trial_id for t in read(POOL)}

    for inst in ("ISUS", "BTC-USD"):
        cfg = next(c for c in fp.INSTRUMENTS if c["instrument"] == inst)
        rec = record["instruments"].setdefault(inst, {})
        series = cfg["load"]()
        labels = filtered_labels([{"ts": d, "close": p} for d, p in series])

        # ---- KU screen: hypothesis registered before the look -------------
        screen_rec = ScreenRecord(
            instrument=f"{inst} 1d (proxy {cfg['proxy']})",
            position=MA_E_FIELDS["E9_entry"], window_bars=200,
            direction="positive", shape="ma_cross", tier="known_unknown",
            hypothesis=HYPOTHESIS)
        probe = (f"SCREEN-{screen_rec.instrument}-ma_cross-"
                 f"{run_on}-01").upper()
        if probe in pool_ids:
            row = next(t for t in read(POOL) if t.trial_id == probe)
            rec["screen"] = {"trial_id": probe,
                             "result": row.result_summary, "reused": True}
            present = "edge present" in (row.result_summary or "")
        else:
            trial = open_screen(POOL, screen_rec, date=run_on)
            pool_ids.add(trial.trial_id)
            seq = kq._positions(series, FAMILY, CANDIDATE)
            idx = {d: i for i, (d, _) in enumerate(series)}
            gross = rs.single_returns({inst: series}, FAMILY, CANDIDATE, 0.0)
            dated = [(series[i][0], gross[i - rs.WARMUP])
                     for i in range(rs.WARMUP, len(series))]
            dated = [(d, r) for d, r in dated if d in labels]
            dev_n = boundary_for_dated(dated).index
            on_r, off_r = [], []
            for d, _ in dated[:dev_n]:
                i = idx[d]
                if i <= rs.WARMUP:
                    continue
                r = math.log(series[i][1] / series[i - 1][1])
                (on_r if seq.get(i - 1) else off_r).append(r)
            m_on = sum(on_r) / len(on_r)
            m_off = sum(off_r) / len(off_r)
            v_on = sum((x - m_on) ** 2 for x in on_r) / (len(on_r) - 1)
            v_off = sum((x - m_off) ** 2 for x in off_r) / (len(off_r) - 1)
            t = (m_on - m_off) / math.sqrt(v_on / len(on_r)
                                           + v_off / len(off_r))
            present = m_on > m_off
            result = (f"{'edge present' if present else 'edge absent'} in "
                      f"the hypothesised direction: above-SMA mean "
                      f"{m_on * 1e4:.2f} bps/day (n={len(on_r)}) vs below "
                      f"{m_off * 1e4:.2f} (n={len(off_r)}), Welch t={t:.2f}; "
                      "dev window only; sign decides, no threshold ruled")
            resolve(POOL, trial.trial_id, result_summary=result, date=run_on)
            rec["screen"] = {"trial_id": trial.trial_id, "result": result}
            print(f"[{inst}] {result[:115]}")
        if not present:
            continue

        # ---- spawn + pilot, count-respawn rule carried --------------------
        sid = kq._next_id(pool_ids)
        strategy = spawn(
            POOL, strategy_id=sid, spawned_on=run_on, shape="ma_cross",
            convention_cutoff=fp.CONVENTION_CUTOFF, instrument=inst,
            bar_size="1d", origin=origin_for("ma_cross"),     # F05 / CL-80
            origin_reference=("Faber (2007), 'A Quantitative Approach to "
                              "Tactical Asset Allocation', Journal of "
                              "Wealth Management (grade B, practitioner-"
                              f"published, widely replicated); screen "
                              f"{rec['screen']['trial_id']}"),
            mechanism_stated=True, route="sweep",     # F05 (creation_route)
            e_fields=MA_E_FIELDS)
        pool_ids.add(sid)
        print(f"[{inst}] spawned {sid}")

        cost_basis = cfg["cost"]([d for d, _ in series])
        cost = cost_basis.round_trip_bps / 10_000
        net = rs.single_returns({inst: series}, FAMILY, CANDIDATE, cost)
        dated_net = [(series[i][0], net[i - rs.WARMUP])
                     for i in range(rs.WARMUP, len(series))]
        dated_net = [(d, r) for d, r in dated_net if d in labels]
        dev_n = boundary_for_dated(dated_net).index
        in_sample = dated_net[:dev_n]
        plabels = {d: labels[d] for d, _ in in_sample}

        # F240 / CL-895: sized and counted in COMPLETED round trips off this
        # cell's development positions; ~~`trips_per_bar=TRIPS_APRIORI`~~ was
        # the Phase 1 table in position flips, two per round trip
        from adaptive_apex.research.pilot_test import cell_dev_unit
        dev_positions, dev_unit = cell_dev_unit(
            series, rs.SINGLE[FAMILY], CANDIDATE, [d for d, _ in in_sample],
            warmup=rs.WARMUP)
        pilot = run_pilot(
            POOL, strategy=strategy,
            in_sample_returns=[r for _, r in in_sample],
            holdout_start_index=dev_n, minimum_trades=fp.MIN_TRADES,
            minimum_trades_provenance=fp.MIN_TRADES_BASIS,
            trips_per_bar=dev_unit.trips_per_bar, regime_labels=plabels,
            run_on=run_on, in_sample_positions=dev_positions)
        print(f"[{inst}] pilot {pilot.outcome.upper()}: {pilot.reason[:100]}")
        outcome = {"strategy_id": sid, "outcome": pilot.outcome,
                   "trades": pilot.completed_trades,
                   "window": pilot.window_bars}
        resolve(POOL, sid,
                result_summary=f"pilot {pilot.outcome}: {pilot.reason}"[:600],
                date=run_on)

        if (pilot.outcome == "kill"
                and pilot.completed_trades < fp.MIN_TRADES
                and pilot.regimes_spanned >= 2):
            trips = pilot.completed_trades / pilot.window_bars
            sid2 = kq._next_id(pool_ids)
            strategy2 = respawn(
                POOL, predecessor=strategy, new_strategy_id=sid2,
                spawned_on=run_on,
                origin_reference=(strategy.origin_reference
                                  + f"; respawn of {sid} after its "
                                    f"trade-count kill "
                                    f"({pilot.completed_trades} < 30): the "
                                    "pilot window re-derives from the "
                                    "instrument's measured turnover "
                                    f"({trips:.5f} trips/bar, from trial "
                                    f"{sid}-PILOT); park on a second kill, "
                                    "stated before this pilot ran"))
            pool_ids.add(sid2)
            pilot2 = run_pilot(
                POOL, strategy=strategy2,
                in_sample_returns=[r for _, r in in_sample],
                holdout_start_index=dev_n, minimum_trades=fp.MIN_TRADES,
                minimum_trades_provenance=fp.MIN_TRADES_BASIS,
                trips_per_bar=trips, regime_labels=plabels, run_on=run_on,
                in_sample_positions=dev_positions)
            print(f"[{inst}] respawn {sid2} pilot "
                  f"{pilot2.outcome.upper()}: {pilot2.reason[:90]}")
            fate = (f"pilot {pilot2.outcome}: {pilot2.reason}"
                    + ("" if pilot2.outcome == "continue" else
                       f". Second count-kill: {FAMILY} PARKS on {inst} "
                       "(route 4)."))
            resolve(POOL, sid2, result_summary=fate[:600], date=run_on)
            outcome["respawn"] = {
                "strategy_id": sid2, "outcome": pilot2.outcome,
                "trades": pilot2.completed_trades,
                "measured_trips_per_bar": round(trips, 5)}
        rec["pilot_chain"] = outcome

    OUT.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"\nwritten: {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
