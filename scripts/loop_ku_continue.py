"""KU pass continuation: resolve S-CL-014's refusal, re-parameterize to the
sweep's shortest MA, and run the BTC-USD leg the crash never reached.

S-CL-014 (ma_cross N=200 on ISUS, measured turnover 11/1358 = 0.0081) hit a
STRUCTURAL refusal: the window rule needs 3,704 bars and the development
window holds 3,688 — sixteen bars short. The pilot refused rather than
shrank (its own rule), consuming no pilot trial; the spawn trial is
resolved here with that outcome.

The count-based route forward is the addendum-125 precedent read in the
other direction: where trend's sweep had only LOWER-turnover members left
(park), ma_cross's sweep members N=50/100/150 all trade MORE than N=200 —
the cell is testable at a pre-registered parameterisation, so parking
without trying the sweep's shortest member would leave a testable cell
untested. S-CL-015 respawns at N=50 (the sweep's highest-turnover member,
chosen on count feasibility only, no performance consulted); a count-kill
there earns ONE measured-turnover respawn, and a further kill parks —
stated here before any pilot runs.

The BTC-USD leg runs the same chain from the screen.

Usage:
    python scripts/loop_ku_continue.py --run-on 2026-08-28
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
import scripts.loop_ku_pass as ku                            # noqa: E402
from adaptive_apex.research.edge_screen import (             # noqa: E402
    ScreenRecord, open_screen)
from adaptive_apex.research.pilot_test import (              # noqa: E402
    PilotRefused, cell_dev_unit, run_pilot)
from adaptive_apex.research.shape_family_map import bind     # noqa: E402
from adaptive_apex.research.spawn import (                   # noqa: E402
    SpawnedStrategy, origin_for, respawn)
from adaptive_apex.research.trial_registry import read, resolve  # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated   # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
OUT = REPO / "data" / "forward" / "loop_ku_continue.json"


def _fields_for(n):
    f = dict(ku.MA_E_FIELDS)
    f["E9_entry"] = (f"close > SMA({n}) (E15a ma_cross convention; sweep "
                     "member chosen on count feasibility)")
    f["E10_exit"] = f"close <= SMA({n}) — the same line, no separate stop"
    f["E12_lookback"] = (f"N={n} — the sweep's shortest (highest-turnover) "
                         "member, count-based re-parameterisation after the "
                         "N=200 window proved structurally infeasible at "
                         "measured turnover; not the convention's candidate, "
                         "stated as such")
    return f


def _pilot_chain(inst, cfg, base_strategy, params, run_on, pool_ids, rec):
    """Pilot at a-priori turnover; ONE measured respawn on count-kill;
    park after. Returns the surviving strategy id or None."""
    series = cfg["load"]()
    labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
    cost_basis = cfg["cost"]([d for d, _ in series])
    cost = cost_basis.round_trip_bps / 10_000
    net = rs.single_returns({inst: series}, ku.FAMILY, params, cost)
    dated = [(series[i][0], net[i - rs.WARMUP])
             for i in range(rs.WARMUP, len(series))]
    dated = [(d, r) for d, r in dated if d in labels]
    dev_n = boundary_for_dated(dated).index
    in_sample = dated[:dev_n]
    plabels = {d: labels[d] for d, _ in in_sample}

    # F240 / CL-895: the first attempt sized and every attempt counted in
    # COMPLETED round trips off this cell's development positions;
    # ~~`ku.TRIPS_APRIORI`~~ was the Phase 1 table in position flips
    dev_positions, dev_unit = cell_dev_unit(
        series, rs.SINGLE[ku.FAMILY], params, [d for d, _ in in_sample],
        warmup=rs.WARMUP)
    strategy, trips = base_strategy, dev_unit.trips_per_bar
    for attempt in ("a-priori", "measured"):
        try:
            pilot = run_pilot(
                POOL, strategy=strategy,
                in_sample_returns=[r for _, r in in_sample],
                holdout_start_index=dev_n, minimum_trades=fp.MIN_TRADES,
                minimum_trades_provenance=fp.MIN_TRADES_BASIS,
                trips_per_bar=trips, regime_labels=plabels, run_on=run_on,
                in_sample_positions=dev_positions)
        except PilotRefused as exc:
            resolve(POOL, strategy.strategy_id,
                    result_summary=(f"pilot REFUSED: {exc}. The cell parks "
                                    "(route 4)."), date=run_on)
            rec.setdefault("chain", []).append(
                {"strategy_id": strategy.strategy_id, "outcome": "refused"})
            print(f"[{inst}] {strategy.strategy_id} pilot REFUSED — parked")
            return None
        print(f"[{inst}] {strategy.strategy_id} pilot "
              f"{pilot.outcome.upper()}: {pilot.reason[:95]}")
        rec.setdefault("chain", []).append(
            {"strategy_id": strategy.strategy_id, "outcome": pilot.outcome,
             "trades": pilot.completed_trades,
             "window": pilot.window_bars})
        if pilot.outcome == "continue":
            resolve(POOL, strategy.strategy_id,
                    result_summary=f"pilot continue: {pilot.reason}"[:600],
                    date=run_on)
            return strategy.strategy_id
        if attempt == "measured" or pilot.regimes_spanned < 2:
            resolve(POOL, strategy.strategy_id,
                    result_summary=(f"pilot kill: {pilot.reason}. "
                                    f"{ku.FAMILY} PARKS on {inst} (route 4), "
                                    "stated before this pilot ran.")[:600],
                    date=run_on)
            return None
        measured = pilot.completed_trades / pilot.window_bars
        resolve(POOL, strategy.strategy_id,
                result_summary=(f"pilot kill: {pilot.reason}. Respawned at "
                                f"measured turnover {measured:.5f}.")[:600],
                date=run_on)
        sid2 = kq._next_id(pool_ids)
        strategy = respawn(
            POOL, predecessor=strategy, new_strategy_id=sid2,
            spawned_on=run_on,
            origin_reference=(strategy.origin_reference
                              + f"; measured-turnover respawn "
                                f"({measured:.5f} trips/bar from "
                                f"{strategy.strategy_id}-PILOT); park on a "
                                "second kill, stated first"))
        pool_ids.add(sid2)
        trips = measured
    return None


def main() -> None:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()
    run_on = args.run_on
    record = {"run_on": run_on, "instruments": {}}
    pool_ids = {t.trial_id for t in read(POOL)}
    survivors = []

    # ---- ISUS: resolve S-CL-014's refusal, re-parameterize to N=50 -------
    rec = record["instruments"].setdefault("ISUS", {})
    row_14 = next(t for t in read(POOL) if t.trial_id == "S-CL-014")
    if not row_14.is_resolved:
        resolve(POOL, "S-CL-014",
                result_summary=("pilot REFUSED, not killed: measured N=200 "
                                "turnover (11/1358 = 0.0081 trips/bar) "
                                "derives a 3,704-bar window against 3,688 "
                                "dev bars — structurally sixteen bars "
                                "short. No pilot trial consumed. The sweep's "
                                "shorter members trade MORE, so the cell "
                                "re-parameterises to N=50 (count-based) "
                                "rather than parking a testable cell."),
                date=run_on)
        print("S-CL-014 resolved: refused, re-parameterising to N=50")
    cfg_isus = next(c for c in fp.INSTRUMENTS if c["instrument"] == "ISUS")
    pred = SpawnedStrategy(
        strategy_id="S-CL-014", spawned_on=run_on,
        binding=bind("ma_cross", convention_cutoff=fp.CONVENTION_CUTOFF),
        instrument="ISUS", bar_size="1d",
        origin=origin_for("ma_cross"),     # F05 / CL-80: Faber is known-unknown
        origin_reference="see the S-CL-014 row in the pool",
        tier="known_unknown", w_form="flat",
        e_fields=ku.MA_E_FIELDS, has_silent_e_field=False,
        respawn_of="S-CL-013",
        route="sweep")      # F05: born by the hand-list sweep (creation_route)
    sid = kq._next_id(pool_ids)
    s15 = respawn(
        POOL, predecessor=pred, new_strategy_id=sid, spawned_on=run_on,
        e_fields=_fields_for(50),
        origin_reference=("Faber (2007) mechanism, KU tier; respawn of "
                          "S-CL-014 after its structural window refusal — "
                          "N=50 is the sweep's highest-turnover member, "
                          "chosen on count feasibility only"))
    pool_ids.add(sid)
    sv = _pilot_chain("ISUS", cfg_isus, s15, {"N": 50}, run_on, pool_ids,
                      rec)
    if sv:
        survivors.append((sv, "ISUS", 50))

    # ---- BTC-USD: the leg the crash never reached ------------------------
    rec = record["instruments"].setdefault("BTC-USD", {})
    cfg_btc = next(c for c in fp.INSTRUMENTS
                   if c["instrument"] == "BTC-USD")
    series = cfg_btc["load"]()
    labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
    screen_rec = ScreenRecord(
        instrument="BTC-USD 1d (proxy BTCUSDT)",
        position=ku.MA_E_FIELDS["E9_entry"], window_bars=200,
        direction="positive", shape="ma_cross", tier="known_unknown",
        hypothesis=ku.HYPOTHESIS)
    probe = (f"SCREEN-{screen_rec.instrument}-ma_cross-"
             f"{run_on}-01").upper()
    if probe in pool_ids:
        row = next(t for t in read(POOL) if t.trial_id == probe)
        rec["screen"] = {"trial_id": probe, "result": row.result_summary,
                         "reused": True}
        present = "edge present" in (row.result_summary or "")
    else:
        trial = open_screen(POOL, screen_rec, date=run_on)
        pool_ids.add(trial.trial_id)
        seq = kq._positions(series, ku.FAMILY, ku.CANDIDATE)
        idx = {d: i for i, (d, _) in enumerate(series)}
        gross = rs.single_returns({"BTC-USD": series}, ku.FAMILY,
                                  ku.CANDIDATE, 0.0)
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
        m_on, m_off = sum(on_r) / len(on_r), sum(off_r) / len(off_r)
        v_on = sum((x - m_on) ** 2 for x in on_r) / (len(on_r) - 1)
        v_off = sum((x - m_off) ** 2 for x in off_r) / (len(off_r) - 1)
        t = (m_on - m_off) / math.sqrt(v_on / len(on_r)
                                       + v_off / len(off_r))
        present = m_on > m_off
        result = (f"{'edge present' if present else 'edge absent'} in the "
                  f"hypothesised direction: above-SMA mean {m_on*1e4:.2f} "
                  f"bps/day (n={len(on_r)}) vs below {m_off*1e4:.2f} "
                  f"(n={len(off_r)}), Welch t={t:.2f}; dev window only")
        resolve(POOL, trial.trial_id, result_summary=result, date=run_on)
        rec["screen"] = {"trial_id": trial.trial_id, "result": result}
        print(f"[BTC-USD] {result[:110]}")
    if present:
        from adaptive_apex.research.spawn import spawn
        sid = kq._next_id(pool_ids)
        sb = spawn(
            POOL, strategy_id=sid, spawned_on=run_on, shape="ma_cross",
            convention_cutoff=fp.CONVENTION_CUTOFF, instrument="BTC-USD",
            bar_size="1d", origin=origin_for("ma_cross"),     # F05 / CL-80
            origin_reference=("Faber (2007), KU tier (grade B); screen "
                              + rec["screen"]["trial_id"]),
            mechanism_stated=True, route="sweep",     # F05 (creation_route)
            e_fields=ku.MA_E_FIELDS)
        pool_ids.add(sid)
        print(f"[BTC-USD] spawned {sid}")
        sv = _pilot_chain("BTC-USD", cfg_btc, sb, ku.CANDIDATE, run_on,
                          pool_ids, rec)
        if sv:
            survivors.append((sv, "BTC-USD", 200))

    record["survivors"] = [
        {"strategy_id": s, "instrument": i, "N": n} for s, i, n in survivors]
    OUT.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"\nsurvivors: {[s for s, _, _ in survivors]}")
    print(f"written: {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
