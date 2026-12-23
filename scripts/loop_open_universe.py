"""The widened universe: six effect families over EFA, GSG, IEF, VNQ —
edge-finding first, screening at nomination (addendum 127's ruling).

WHY THESE MARKETS ARE DIFFERENT FROM THE FIRST SEVEN FAILURES
==============================================================
Every prior candidate failed KC1 against a comparator that went nearly
straight up. The four research series admitted by the operator's ruling
are the OTHER kind of market: commodities (GSG) fell or ranged for a
decade, bonds (IEF) ranged, property (VNQ) crashed twice, foreign
equities (EFA) trended far less than the S&P. KC1's bar — 1.25x
buy-and-hold per unit drawdown — is beatable precisely where holding was
painful. That is a statement about the COMPARATOR, made before any
screen runs, not about any strategy's prospects.

WHAT RUNS, AND WHAT DOES NOT
=============================
Per instrument: the KK queue's five single-instrument effects (trend,
value, seasonality, short-term reversal, breakout — each confirming its
inventory entry) and the KU tier's Faber SMA hypothesis. carry (pairs)
is deferred — the pair space over six instruments is large and each pair
is a counted trial; it runs after the singles say which instruments hold
any edge at all. low_volatility (no off-sample on singles) and VRP (SPEC
SILENT) stay skipped for their standing reasons.

Every screen/spawn/pilot is a counted trial. Count-kills earn ONE
measured-turnover respawn (addendum 125's rule), a second kill parks the
cell — stated here before any pilot runs. Trading anything that later
passes the judge is contingent on Sharia screening of its nominated
equivalent (addendum 127's table), named in each instrument's provenance.

Usage:
    python scripts/loop_open_universe.py --run-on 2026-08-28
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
from adaptive_apex.research import known_knowns              # noqa: E402
from adaptive_apex.research.backtest_costs import price_window  # noqa: E402
from adaptive_apex.research.edge_screen import (             # noqa: E402
    ScreenRecord, open_screen)
from adaptive_apex.research.pilot_test import (              # noqa: E402
    PilotRefused, cell_dev_unit, run_pilot)
from adaptive_apex.research.spawn import origin_for, respawn, spawn  # noqa: E402
from adaptive_apex.research.trial_registry import read, resolve  # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402
import math                                                  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated   # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
OUT = REPO / "data" / "forward" / "loop_open_universe.json"

NOMINATED = {
    "EFA": "iShares MSCI World Islamic (ISDW) or equivalent screened "
           "world-equity UCITS",
    "IEF": "SP Funds Dow Jones Global Sukuk (SPSK) or equivalent sukuk "
           "fund — IEF itself is interest-bearing and un-screenable",
    "GSG": "physically-backed precious-metal ETCs (allocated gold "
           "SGLN/PHAU) — GSG's futures form typically fails screening",
    "VNQ": "SP Funds S&P Global REIT Sharia (SPRE)",
}


def _mk_cfg(ticker):
    return {
        "instrument": ticker, "venue": "ibkr", "bar_size": "1d",
        "proxy": None, "fields": ["close"],
        "load": lambda t=ticker: rs.series_for(rs.load_prices(), [t])[t],
        "cost": lambda dates, known_by=None: price_window(
            instrument_id="SPY", venue_id="ibkr",
            account_class="retail_spot", dates=dates, size_usd=10_000.0,
            interim_per_side_bps=rs.INTERIM_PER_SIDE_BPS,
            interim_basis=rs.INTERIM_BASIS, known_by=known_by),
        "provenance": (
            f"vendor daily closes for {ticker} 2006-2026, single "
            "continuously-listed instrument, survivorship-free (no index "
            "reconstruction); RESEARCH SERIES under the addendum-127 "
            "ruling — trading contingent on Sharia screening of the "
            f"nominated equivalent: {NOMINATED[ticker]}; declared, not "
            "inferred"),
    }


INSTRUMENTS = tuple(_mk_cfg(t) for t in ("EFA", "GSG", "IEF", "VNQ"))

# The two families the KK-queue table lacks, added with their ~~Phase 1~~
# turnovers and convention E-fields so kq._screen_single can run them.
# ~~0.0176, 0.0221~~ (Phase-1 run starts; F260 / CL-965, R-CL955-1,
# 2026-12-04): re-measured in flips per bar on the ETF basket, equal to
# loop_background.TURNOVER (held by tests/test_cl965_turnover_remeasure.py).
kq.TURNOVER.setdefault("ts_momentum", 0.0250)
kq.TURNOVER.setdefault("ma_cross", 0.0339)
kq.E_FIELDS.setdefault("ts_momentum", {
    "E9_entry": "trailing 252-bar return > 0 (E15a ts_momentum convention)",
    "E10_exit": "trailing 252-bar return <= 0 (same convention, same line)",
    "E12_lookback": "N=252 — the convention's candidate; sweep "
                    "pre-registered, not run here",
})
kq.E_FIELDS.setdefault("ma_cross", dict(ku.MA_E_FIELDS))

KK_EFFECTS = ("trend", "value", "seasonality", "short_term_reversal",
              "breakout")
FAM_OF = {"trend": "ts_momentum", "value": "stretch_reversion",
          "seasonality": "seasonality",
          "short_term_reversal": "rsi_reversion", "breakout": "breakout"}


def _measured_respawns(record, run_on, pool_ids):
    """Count-kills earn one measured-turnover respawn; park after."""
    from adaptive_apex.research.shape_family_map import bind
    from adaptive_apex.research.spawn import SpawnedStrategy
    out = []
    for eff, insts in record["effects"].items():
        fam = FAM_OF.get(eff, "ma_cross")
        for inst, rec in insts.items():
            p = rec.get("pilot")
            sid = rec.get("spawn", {}).get("strategy_id")
            if not p or not sid or p.get("outcome") != "kill":
                continue
            if (p["completed_trades"] >= fp.MIN_TRADES
                    or p["regimes_spanned"] < 2):
                continue
            trips = p["completed_trades"] / p["window_bars"]
            cfg = next(c for c in INSTRUMENTS if c["instrument"] == inst)
            series = cfg["load"]()
            labels = filtered_labels(
                [{"ts": d, "close": px} for d, px in series])
            cost = cfg["cost"]([d for d, _ in series],
                               known_by=run_on).round_trip_bps / 1e4   # CL-222
            # F17 / CL-1625: the convention in force on the run day, not the book
            import scripts.loop_background as lb
            params = lb.spawn_candidate(fam, inst, "1d", run_on)
            net = rs.single_returns({inst: series}, fam, params, cost)
            dated = [(series[i][0], net[i - rs.WARMUP])
                     for i in range(rs.WARMUP, len(series))]
            dated = [(d, r) for d, r in dated if d in labels]
            dev_n = boundary_for_dated(dated).index
            in_sample = dated[:dev_n]
            pred = SpawnedStrategy(
                strategy_id=sid, spawned_on=run_on,
                binding=bind(next(e.shape for e in known_knowns.INVENTORY
                                  if e.name == eff)
                             if eff in KK_EFFECTS else "ma_cross",
                             convention_cutoff=fp.CONVENTION_CUTOFF),
                instrument=inst, bar_size="1d",
                origin=origin_for(next(e.shape for e in known_knowns.INVENTORY
                                       if e.name == eff)
                                  if eff in KK_EFFECTS else "ma_cross"),  # CL-80
                origin_reference=f"see the {sid} row in the pool",
                tier="known_known" if eff in KK_EFFECTS
                else "known_unknown",
                w_form="flat",
                e_fields={**kq.E_COMMON, **kq.e_fields_for(fam, params)},
                has_silent_e_field=False, respawn_of=None,
                route="sweep")      # F05: born by the sweep (creation_route)
            sid2 = kq._next_id(pool_ids)
            s2 = respawn(
                POOL, predecessor=pred, new_strategy_id=sid2,
                spawned_on=run_on,
                origin_reference=(f"measured-turnover respawn of {sid} "
                                  f"({trips:.5f} trips/bar from "
                                  f"{sid}-PILOT); park on a second kill, "
                                  "stated first"))
            pool_ids.add(sid2)
            try:
                pilot = run_pilot(
                    POOL, strategy=s2,
                    in_sample_returns=[r for _, r in in_sample],
                    holdout_start_index=dev_n,
                    minimum_trades=fp.MIN_TRADES,
                    minimum_trades_provenance=fp.MIN_TRADES_BASIS,
                    trips_per_bar=trips,
                    regime_labels={d: labels[d] for d, _ in in_sample},
                    run_on=run_on,
                    # F240 / CL-895: `trips` is the predecessor's round-trip
                    # rate, so the unit stands; the count is off positions
                    in_sample_positions=cell_dev_unit(
                        series, rs.SINGLE[fam], params,
                        [d for d, _ in in_sample], warmup=rs.WARMUP)[0])
            except PilotRefused as exc:
                resolve(POOL, sid2,
                        result_summary=f"pilot REFUSED: {exc}. Parked."[:600],
                        date=run_on)
                rec["respawn"] = {"strategy_id": sid2, "outcome": "refused"}
                continue
            fate = (f"pilot {pilot.outcome}: {pilot.reason}"
                    + ("" if pilot.outcome == "continue"
                       else f". Second count-kill: {fam} PARKS on {inst}."))
            resolve(POOL, sid2, result_summary=fate[:600], date=run_on)
            rec["respawn"] = {"strategy_id": sid2,
                              "outcome": pilot.outcome,
                              "trades": pilot.completed_trades,
                              "window": pilot.window_bars,
                              "trips": round(trips, 5)}
            print(f"   respawn {sid2} ({fam}/{inst}) "
                  f"{pilot.outcome.upper()}: {pilot.reason[:80]}")
            if pilot.outcome == "continue":
                out.append((sid2, fam, inst, trips))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()
    record = {"run_on": args.run_on, "effects": {}}
    pool_ids = {t.trial_id for t in read(POOL)}
    survivors = []

    for eff_name in KK_EFFECTS:
        effect = known_knowns.by_name(eff_name)
        erec = record["effects"].setdefault(eff_name, {})
        print(f"[{eff_name}] -> {FAM_OF[eff_name]}")
        for cfg in INSTRUMENTS:
            rec = erec.setdefault(cfg["instrument"], {})
            # F17 / CL-1625: the convention in force on the run day, not the book
            import scripts.loop_background as lb
            kq._screen_single(cfg, effect, FAM_OF[eff_name],
                              lb.spawn_candidate(FAM_OF[eff_name], cfg["instrument"],
                                                 cfg.get("bar_size") or "1d", args.run_on),
                              args.run_on, pool_ids, rec)
            p = rec.get("pilot")
            if p and p.get("outcome") == "continue":
                survivors.append((rec["spawn"]["strategy_id"],
                                  FAM_OF[eff_name], cfg["instrument"],
                                  p["completed_trades"] / p["window_bars"]))

    # KU: Faber SMA on each new instrument
    erec = record["effects"].setdefault("faber_sma", {})
    print("[faber_sma] KU tier -> ma_cross")
    for cfg in INSTRUMENTS:
        inst = cfg["instrument"]
        rec = erec.setdefault(inst, {})
        series = cfg["load"]()
        labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
        screen_rec = ScreenRecord(
            instrument=f"{inst} 1d", position=ku.MA_E_FIELDS["E9_entry"],
            window_bars=200, direction="positive", shape="ma_cross",
            tier="known_unknown", hypothesis=ku.HYPOTHESIS)
        probe = (f"SCREEN-{screen_rec.instrument}-ma_cross-"
                 f"{args.run_on}-01").upper()
        if probe in pool_ids:
            row = next(t for t in read(POOL) if t.trial_id == probe)
            rec["screen"] = {"trial_id": probe,
                             "result": row.result_summary, "reused": True}
            present = "edge present" in (row.result_summary or "")
        else:
            trial = open_screen(POOL, screen_rec, date=args.run_on)
            pool_ids.add(trial.trial_id)
            seq = kq._positions(series, "ma_cross", {"N": 200})
            idx = {d: i for i, (d, _) in enumerate(series)}
            gross = rs.single_returns({inst: series}, "ma_cross",
                                      {"N": 200}, 0.0)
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
            m_on = sum(on_r) / len(on_r) if on_r else 0.0
            m_off = sum(off_r) / len(off_r) if off_r else 0.0
            present = bool(on_r) and bool(off_r) and m_on > m_off
            result = (f"{'edge present' if present else 'edge absent'} in "
                      f"the hypothesised direction: above-SMA "
                      f"{m_on * 1e4:.2f} bps/day (n={len(on_r)}) vs below "
                      f"{m_off * 1e4:.2f} (n={len(off_r)}); dev only")
            resolve(POOL, trial.trial_id, result_summary=result,
                    date=args.run_on)
            rec["screen"] = {"trial_id": trial.trial_id, "result": result}
            print(f"   [{inst}] {result[:100]}")
        if not present:
            continue
        sid = kq._next_id(pool_ids)
        s = spawn(POOL, strategy_id=sid, spawned_on=args.run_on,
                  shape="ma_cross", convention_cutoff=fp.CONVENTION_CUTOFF,
                  instrument=inst, bar_size="1d",
                  origin=origin_for("ma_cross"),     # F05 / CL-80
                  origin_reference=("Faber (2007), KU tier (grade B); "
                                    f"screen {rec['screen']['trial_id']}"),
                  mechanism_stated=True, route="sweep",   # F05 (creation_route)
                  e_fields=ku.MA_E_FIELDS)
        pool_ids.add(sid)
        cost = cfg["cost"]([d for d, _ in series],
                           known_by=args.run_on).round_trip_bps / 1e4    # CL-222
        net = rs.single_returns({inst: series}, "ma_cross", {"N": 200},
                                cost)
        dated = [(series[i][0], net[i - rs.WARMUP])
                 for i in range(rs.WARMUP, len(series))]
        dated = [(d, r) for d, r in dated if d in labels]
        dev_n = boundary_for_dated(dated).index
        in_sample = dated[:dev_n]
        # F240 / CL-895: sized and counted in COMPLETED round trips off this
        # cell's development positions; ~~`trips_per_bar=kq.TURNOVER[
        # "ma_cross"]`~~ was a basket table in position flips, two per trip
        from adaptive_apex.research.pilot_test import cell_dev_unit
        dev_positions, dev_unit = cell_dev_unit(
            series, rs.SINGLE["ma_cross"], {"N": 200},
            [d for d, _ in in_sample], warmup=rs.WARMUP)
        pilot = run_pilot(
            POOL, strategy=s, in_sample_returns=[r for _, r in in_sample],
            holdout_start_index=dev_n, minimum_trades=fp.MIN_TRADES,
            minimum_trades_provenance=fp.MIN_TRADES_BASIS,
            trips_per_bar=dev_unit.trips_per_bar,
            regime_labels={d: labels[d] for d, _ in in_sample},
            run_on=args.run_on, in_sample_positions=dev_positions)
        resolve(POOL, sid,
                result_summary=f"pilot {pilot.outcome}: {pilot.reason}"[:600],
                date=args.run_on)
        rec["spawn"] = {"strategy_id": sid}
        rec["pilot"] = {"outcome": pilot.outcome,
                        "completed_trades": pilot.completed_trades,
                        "regimes_spanned": pilot.regimes_spanned,
                        "window_bars": pilot.window_bars}
        print(f"   [{inst}] {sid} pilot {pilot.outcome.upper()}: "
              f"{pilot.reason[:85]}")
        if pilot.outcome == "continue":
            survivors.append((sid, "ma_cross", inst,
                              pilot.completed_trades / pilot.window_bars))

    print("\n-- measured respawns for count-kills --")
    survivors += _measured_respawns(record, args.run_on, pool_ids)

    record["survivors"] = [
        {"strategy_id": s, "family": f, "instrument": i,
         "measured_trips_per_bar": round(t, 5)}
        for s, f, i, t in survivors]
    OUT.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"\nsurvivors ({len(survivors)}): "
          f"{[s for s, _, _, _ in survivors]}")
    print(f"written: {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
