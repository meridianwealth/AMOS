"""The KK queue, walked to the end: effects 2-8 screened, spawned where
present, piloted where spawned — and skipped with the reason where a step
is derivably unable to advance.

THE DISCIPLINE ON TRIAL SPEND
==============================
Every screen, spawn and pilot is a counted trial that raises the deflation
hurdle for every future candidate. So a look is only spent where it can
advance:

* **volatility_risk_premium** — no trial: maps to `threshold_macro`, which
  carries NO convention (SPEC SILENT); a screen that cannot spawn is a look
  bought for nothing.
* **low_volatility** — no trial: on a single long-only instrument the
  vol-scaled position never goes flat, so the on/off presence screen has no
  off-sample and the pilot's round-trip count is structurally zero. The
  published effect is CROSS-SECTIONAL (low-vol ranks across a universe) and
  waits for a universe wider than two eligible instruments.
* **A pilot whose window cannot fit is refused before the spawn**, not
  after: window = ceil(30 / family turnover) is deterministic, so where it
  exceeds the instrument's development bars the (effect, instrument) cell
  is recorded infeasible and neither screen nor spawn is spent — the data
  gate's cannot-test logic applied one station later.

THE ORDER IS THE QUEUE'S ORDER; the instruments are the eligible pair in
registry order (ISUS via SPY proxy, BTC-USD via Binance proxy; SPUS parked
NOT READY at 0 bars since the first pass). Progression on an instrument is
the effect's published direction as a sign check — no significance
threshold is ruled, so none is invented. No automatic respawns: a kill is
recorded and the queue moves on; respawns are separate, reasoned acts.

EVERY NUMBER'S BASIS
=====================
* Candidates: each family's E15a convention (cutoff 2026-08-25; `ratio`
  ruled 2026-08-26) as carried by the library runner's own `GRIDS` — the
  same pre-registered parameterisations the calibration ran.
* Family turnover: the Phase 1 measurement (addendum 99) — stretch 0.0207,
  seasonality 0.0483, rsi 0.0125, breakout 0.0271 trips/bar; for BTC these
  are declared a-priori estimates the pilot verifies. `ratio` was never
  measured (the family postdates Phase 1): its turnover is measured INSIDE
  the registered screen trial and cited to it.
* carry -> ratio rotation, legs (ISUS, BTC-USD) — the only eligible pair;
  the known-knowns entry's own note applies: long-only forbids the classic
  carry construction, what is testable is a rotation, and a result is not
  evidence about published carry. Regime labels for the pair are the
  shorter-history leg's (BTC-USD) — it bounds the shared window; declared,
  chosen a priori.
* Costs: ISUS at the runner's measured interim; BTC-USD and the pair at
  the most conservative registered Kraken schedule (80 bps/side) as
  declared interim. Screens are gross — presence, not P&L.
* Holdout: the runner's 25%-by-count; screens see the development window
  only.

DETERMINISM: no clock, no randomness, no network; idempotent against the
pool (an existing screen trial id is reported, never re-registered).

Usage:
    python scripts/loop_kk_queue.py --run-on 2026-08-28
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
from adaptive_apex.research import known_knowns              # noqa: E402
from adaptive_apex.research.data_gate import evaluate as gate_evaluate  # noqa: E402
from adaptive_apex.research.data_gate import completed_trips_prior  # F254 / CL-937  # noqa: E402
from adaptive_apex.research.edge_screen import (             # noqa: E402
    ScreenRecord, open_screen)
from adaptive_apex.research.pilot_test import (              # noqa: E402
    cell_dev_unit, run_pilot, window_bars_for)
from adaptive_apex.research.spawn import spawn               # noqa: E402
from adaptive_apex.research.spawn import origin_for  # noqa: E402  (F05 / CL-80)
from adaptive_apex.research.trial_registry import read, resolve  # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated   # noqa: E402
from adaptive_apex.research.stepping_view import StepView as _StepView  # F199 / CL-851 (a)

REPO = pathlib.Path(__file__).resolve().parents[1]
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
OUT = REPO / "data" / "forward" / "loop_kk_queue.json"

# ~~`{"stretch_reversion": 0.0207, "seasonality": 0.0483, "rsi_reversion":
# 0.0125, "breakout": 0.0271}`~~ *(F260 / CL-965, R-CL955-1 RULED, ledger
# addendum 1609, 2026-12-04:)* those were Phase-1 RUN STARTS, which the
# `completed_trips_prior` call below halved a second time. Re-measured in
# position FLIPS per bar on the same ETF basket; the same figures as
# `loop_background.TURNOVER`, which tests/test_cl965_turnover_remeasure.py
# holds this copy to.
TURNOVER = {  # flips per bar, addendum 99's ETF basket; a-priori for BTC, declared
    "stretch_reversion": 0.0383, "seasonality": 0.0954,
    "rsi_reversion": 0.0205, "breakout": 0.0478,
}
TURNOVER_BASIS = ("derived from data: position flips per bar of each "
                  "family's GRID candidate on addendum 99's ETF basket, "
                  "re-measured 2026-12-04 by scripts/measure_turnover_table.py "
                  "(R-CL955-1); an a-priori estimate for BTC-USD, verified by "
                  "the pilot")

#: Per-family E-field text, each line the E15a convention's own words.
E_FIELDS = {
    "stretch_reversion": {
        "E9_entry": "close < SMA(20) - 2.0 sd (E15a stretch convention)",
        "E10_exit": "close >= SMA(20) — reversion to the mean line",
        "E12_lookback": "N=20 bars, k=2.0 — the convention's candidate; "
                        "sweep pre-registered, not run",
    },
    "seasonality": {
        "E9_entry": "the last trading day of each calendar month, decided at "
                    "the close before it (E15a calendar convention; "
                    "Lakonishok & Smidt 1988; F89, CL-299)",
        "E10_exit": "after the d-th trading day of the new month",
        "E12_lookback": "d=3 — the convention's candidate; sweep "
                        "pre-registered, not run",
    },
    "rsi_reversion": {
        "E9_entry": "Wilder RSI(14) < 30 (E15a convention; Wilder 1978 "
                    "smoothing, which is the point)",
        "E10_exit": "Wilder RSI(14) > 70",
        "E12_lookback": "n=14, bands 30/70 — the convention's candidate; "
                        "sweep pre-registered, not run",
    },
    "breakout": {
        "E9_entry": "close >= highest close of prior 20 bars (E15a "
                    "breakout convention; Donchian/Turtle System 1)",
        "E10_exit": "close <= lowest close of prior 10 bars",
        "E12_lookback": "N=20, M=10 — the convention's candidate; sweep "
                        "pre-registered, not run",
    },
    "ratio": {
        "E9_entry": "hold the cheap leg: 252-bar log-ratio z <= -2.0 "
                    "rotates to leg A, z >= +2.0 to leg B (E15a ratio "
                    "convention, ruled 2026-08-26; Gatev 2006 distance "
                    "method as long-only rotation)",
        "E10_exit": "hysteresis — the held leg is kept between thresholds; "
                    "rotation IS the exit",
        "E12_lookback": "look=252, entry z=2.0 — the convention's "
                        "candidate; sweep pre-registered, not run",
    },
}
def e_fields_for(family: str, candidate) -> dict:
    """F17 / CL-1625: the family's §E fields AS RUN at `candidate`: this module's book
    (`E_FIELDS`) with a ruled form's statement over it (`loop_background.ruled_form`,
    F67 / R-CL1131-1), so a spawn on a ruled convention version never records the
    book's rule as its own. The one reading of `E_FIELDS` here and in the scripts that
    borrow it (`loop_open_universe`, `loop_extended_pilots`)."""
    import scripts.loop_background as lb
    return {**E_FIELDS.get(family, {}), **(lb.ruled_form(family, candidate) or {})}


E_COMMON = {
    "E11_holding": "while the entry condition holds; re-evaluated each "
                   "daily bar",
    "E13_sizing": "full notional long/flat (runner convention; w_form flat "
                  "per R-CL-09)",
    "E14_benchmark": "holding the instrument — long/flat decides against "
                     "HOLD, not cash (strategy-run-order, measured on S023)",
}


def _positions(series, family, params):
    fn = rs.SINGLE[family]
    pos, seq = 0, {}
    for i in range(rs.WARMUP, len(series)):
        pos = fn(_StepView(series, i), i, params, pos)
        seq[i] = pos
    return seq


def _next_id(pool_ids):
    return f"S-CL-{1 + sum(1 for t in pool_ids if t.startswith('S-CL-') and '-PILOT' not in t):03d}"


def _screen_single(cfg, effect, family, params, run_on, pool_ids, rec):
    """One (effect, instrument): screen -> maybe spawn -> pilot."""
    name = cfg["instrument"]
    series = cfg["load"]()
    labels = filtered_labels([{"ts": d, "close": px} for d, px in series])
    verdict = gate_evaluate(
        instrument=name, dated_closes={d: p for d, p in series},
        fields_present=cfg["fields"], bar_size=cfg["bar_size"],
        provenance=cfg["provenance"], tradeable=True, regime_labels=labels,
        # F254 / CL-937: ~~`TURNOVER[family]`~~ is flips per bar, two per
        # completed trip; the gate counts completed round trips
        family_trips_per_bar=completed_trips_prior(TURNOVER[family]),
        minimum_trades_per_cell=fp.MIN_TRADES,
        minimum_trades_provenance=fp.MIN_TRADES_BASIS)
    rec["gate"] = {"ready": verdict.ready,
                   "cannot_test": [c.label for c in verdict.untestable_cells]}
    if not verdict.ready:
        rec["skipped"] = "gate not ready"
        return

    # pilot-window feasibility BEFORE any look is spent
    dated_gross = None
    strat = rs.single_returns({name: series}, family, params, 0.0)
    dated_gross = [(series[i][0], strat[i - rs.WARMUP])
                   for i in range(rs.WARMUP, len(series))]
    dated_gross = [(d, r) for d, r in dated_gross if d in labels]
    dev_n = boundary_for_dated(dated_gross).index
    # F240 / CL-895: the window in COMPLETED round trips off this cell's
    # development positions (F198's unit); ~~`trips_per_bar=TURNOVER[family]`~~
    # was the Phase 1 table in position flips, two per round trip. A rule that
    # completes no trip there sizes no window: skipped ex ante, as infeasible.
    dev_positions, dev_unit = cell_dev_unit(
        series, rs.SINGLE[family], params,
        [d for d, _ in dated_gross[:dev_n]], warmup=rs.WARMUP)
    if not dev_unit.completed:
        rec["skipped"] = ("no completed round trip in the development span: "
                          "no pilot window can count one (F240 / CL-895)")
        print(f"   [{name}] SKIP — {rec['skipped']}")
        return
    need = window_bars_for(minimum_trades=fp.MIN_TRADES,
                           trips_per_bar=dev_unit.trips_per_bar)
    if need > dev_n:
        rec["skipped"] = (f"pilot window infeasible: {need} bars needed "
                          f"before the holdout, {dev_n} held — derivable "
                          "ex ante, so neither screen nor spawn is spent; "
                          "remedy routes are the data gate's")
        print(f"   [{name}] SKIP — {rec['skipped']}")
        return

    screen_rec = ScreenRecord(
        instrument=f"{name} {cfg['bar_size']}"
                   + (f" (proxy {cfg['proxy']})" if cfg["proxy"] else ""),
        position=e_fields_for(family, params)["E9_entry"],
        window_bars=int(params.get("N") or params.get("n")
                        or params.get("d") or params.get("look") or 1),
        direction="positive", shape=effect.shape, tier="known_known",
        effect=effect.name,
        development_bars=dev_n)    # F62 / CL-96: the span the screen reads
    probe = (f"SCREEN-{screen_rec.instrument}-{screen_rec.shape}-"
             f"{run_on}-01").upper()
    if probe in pool_ids:
        row = next(t for t in read(POOL) if t.trial_id == probe)
        rec["screen"] = {"trial_id": probe, "result": row.result_summary,
                         "reused": True}
        print(f"   [{name}] screen already in pool; answer stands")
        return
    trial = open_screen(POOL, screen_rec, date=run_on)
    pool_ids.add(trial.trial_id)

    # presence: held vs not-held next-bar return, dev window only
    seq = _positions(series, family, params)
    idx = {d: i for i, (d, _) in enumerate(series)}
    on_r, off_r = [], []
    for d, _ in dated_gross[:dev_n]:
        i = idx[d]
        if i <= rs.WARMUP:
            continue
        r = math.log(series[i][1] / series[i - 1][1])
        (on_r if seq.get(i - 1) else off_r).append(r)
    if len(on_r) < 2 or len(off_r) < 2:
        result = (f"screen undecidable: {len(on_r)} on-signal / "
                  f"{len(off_r)} off-signal bars — one side has no sample")
        present = False
    else:
        m_on, m_off = sum(on_r) / len(on_r), sum(off_r) / len(off_r)
        v_on = sum((x - m_on) ** 2 for x in on_r) / (len(on_r) - 1)
        v_off = sum((x - m_off) ** 2 for x in off_r) / (len(off_r) - 1)
        t = ((m_on - m_off) / math.sqrt(v_on / len(on_r)
                                        + v_off / len(off_r))
             if v_on + v_off > 0 else 0.0)
        present = m_on > m_off
        result = (f"{'edge present' if present else 'edge absent'} in the "
                  f"published direction: on-signal {m_on * 1e4:.2f} bps/day "
                  f"(n={len(on_r)}) vs off-signal {m_off * 1e4:.2f} "
                  f"(n={len(off_r)}), Welch t={t:.2f}; dev window only; "
                  "sign decides, no threshold is ruled")
    resolve(POOL, trial.trial_id, result_summary=result, date=run_on)
    rec["screen"] = {"trial_id": trial.trial_id, "result": result}
    print(f"   [{name}] {result[:110]}")
    if not present:
        return

    sid = _next_id(pool_ids)
    strategy = spawn(
        POOL, strategy_id=sid, spawned_on=run_on, shape=effect.shape,
        convention_cutoff=("2026-08-26" if family == "ratio"
                          else fp.CONVENTION_CUTOFF),
        instrument=name, bar_size=cfg["bar_size"],
        origin=origin_for(effect.shape),     # F05 / CL-80
        origin_reference=f"{effect.citation}; screen {trial.trial_id}",
        mechanism_stated=True, route="sweep",     # F05 (creation_route)
        e_fields={**E_COMMON, **e_fields_for(family, params)})
    pool_ids.add(sid)
    print(f"   [{name}] spawned {sid} ({effect.shape} -> {family})")

    cost_basis = cfg["cost"]([d for d, _ in series])
    net = rs.single_returns({name: series}, family, params,
                            cost_basis.round_trip_bps / 10_000)
    dated_net = [(series[i][0], net[i - rs.WARMUP])
                 for i in range(rs.WARMUP, len(series))]
    dated_net = [(d, r) for d, r in dated_net if d in labels]
    dev_n = boundary_for_dated(dated_net).index
    in_sample = dated_net[:dev_n]
    pilot = run_pilot(
        POOL, strategy=strategy,
        in_sample_returns=[r for _, r in in_sample],
        holdout_start_index=dev_n, minimum_trades=fp.MIN_TRADES,
        minimum_trades_provenance=fp.MIN_TRADES_BASIS,
        trips_per_bar=dev_unit.trips_per_bar,
        regime_labels={d: labels[d] for d, _ in in_sample}, run_on=run_on,
        # F240 / CL-895: counted off positions; the net and gross streams
        # carry the same labelled dates, so `in_sample` aligns with them
        in_sample_positions=dev_positions)
    rec["spawn"] = {"strategy_id": sid}
    rec["pilot"] = {"outcome": pilot.outcome,
                    "completed_trades": pilot.completed_trades,
                    "regimes_spanned": pilot.regimes_spanned,
                    "window_bars": pilot.window_bars,
                    "pilot_sharpe": pilot.pilot_sharpe,
                    "pilot_net_return": pilot.pilot_net_return}
    print(f"   [{name}] pilot {pilot.outcome.upper()}: {pilot.reason[:110]}")
    resolve(POOL, sid,
            result_summary=(f"pilot {pilot.outcome}: {pilot.reason}"[:600]),
            date=run_on)


def _pair_dev_end(bars, labels):
    """F62 / CL-185: the pair's development boundary as a DATE, on the boundary
    owner's input (`holdout.boundary_for_dated` over the label-filtered bars
    from WARMUP, the same sequence the pair's pilot splits below), never over
    the raw common dates. The raw split sat 63 bars earlier than the pilot's
    on 2026-11-19 (2024-02-27 against 2024-05-28), so the screen's walk and
    the pilot read two different development windows."""
    keys = [bars[j] for j in range(rs.WARMUP, len(bars)) if bars[j] in labels]
    return boundary_for_dated([(d, 0.0) for d in keys]).boundary_label


def _screen_carry(effects_rec, effect, run_on, pool_ids):
    """carry -> ratio rotation on the one eligible pair (ISUS, BTC-USD)."""
    rec = effects_rec.setdefault("ISUS/BTC-USD", {})
    isus = next(c for c in fp.INSTRUMENTS if c["instrument"] == "ISUS")
    btc = next(c for c in fp.INSTRUMENTS if c["instrument"] == "BTC-USD")
    a, b = isus["load"](), btc["load"]()
    per = {"ISUS": a, "BTC-USD": b}
    params = {"look": 252, "entry": 2.0, "legs": ("ISUS", "BTC-USD")}
    labels = filtered_labels([{"ts": d, "close": px} for d, px in b])

    screen_rec = ScreenRecord(
        instrument="ISUS/BTC-USD 1d (proxies SPY, BTCUSDT)",
        position=e_fields_for("ratio", None)["E9_entry"], window_bars=252,
        direction="positive", shape=effect.shape, tier="known_known",
        effect=effect.name)
    probe = (f"SCREEN-{screen_rec.instrument}-{screen_rec.shape}-"
             f"{run_on}-01").upper()
    if probe in pool_ids:
        row = next(t for t in read(POOL) if t.trial_id == probe)
        rec["screen"] = {"trial_id": probe, "result": row.result_summary,
                         "reused": True}
        print("   [pair] screen already in pool; answer stands")
        return
    trial = open_screen(POOL, screen_rec, date=run_on)
    pool_ids.add(trial.trial_id)

    # held-leg walk (the convention's own rule) for chosen-vs-unchosen and
    # for the family's turnover, measured inside this registered trial
    idx = {t: {d: i for i, (d, _) in enumerate(s)} for t, s in per.items()}
    bars = sorted(set(idx["ISUS"]) & set(idx["BTC-USD"]))
    held, switches, held_bars = None, 0, 0
    chosen_r, other_r = [], []
    dev_end = _pair_dev_end(bars, labels)
    for j in range(rs.WARMUP, len(bars)):
        d, prev = bars[j], bars[j - 1]
        if d >= dev_end:
            break                   # the holdout starts here (CL-185)
        if j < params["look"]:
            continue
        hist = []
        for k in range(j - params["look"], j):
            pa = per["ISUS"][idx["ISUS"][bars[k]]][1]
            pb = per["BTC-USD"][idx["BTC-USD"][bars[k]]][1]
            if pa > 0 and pb > 0:
                hist.append(math.log(pa / pb))
        if len(hist) < params["look"] // 2:
            continue
        mu = sum(hist) / len(hist)
        sd = (sum((x - mu) ** 2 for x in hist) / (len(hist) - 1)) ** 0.5
        pa = per["ISUS"][idx["ISUS"][d]][1]
        pb = per["BTC-USD"][idx["BTC-USD"][d]][1]
        if sd <= 0:
            continue
        z = (math.log(pa / pb) - mu) / sd
        new = held
        if z <= -params["entry"]:
            new = "ISUS"
        elif z >= params["entry"]:
            new = "BTC-USD"
        if new != held and held is not None:
            switches += 1
        held = new
        if held is None:
            continue
        held_bars += 1
        unheld = "BTC-USD" if held == "ISUS" else "ISUS"
        for leg, sink in ((held, chosen_r), (unheld, other_r)):
            i0, i1 = idx[leg].get(prev), idx[leg].get(d)
            if i0 is not None and i1 is not None:
                sink.append(math.log(per[leg][i1][1] / per[leg][i0][1]))
    trips = switches / held_bars if held_bars else 0.0
    if len(chosen_r) < 2:
        result = ("screen undecidable: the 252-bar z never crossed the "
                  f"2.0 entry in the dev window ({held_bars} held bars); "
                  "the rotation issued no signal to test")
        present = False
    else:
        m_c = sum(chosen_r) / len(chosen_r)
        m_o = sum(other_r) / len(other_r)
        present = m_c > m_o
        result = (f"{'edge present' if present else 'edge absent'}: chosen "
                  f"leg {m_c * 1e4:.2f} bps/day vs unchosen "
                  f"{m_o * 1e4:.2f} over {held_bars} held dev bars; "
                  f"measured turnover {trips:.5f} trips/bar (measured "
                  "inside this trial); long-only rotation, NOT evidence "
                  "about published carry (the entry's own caveat)")
    resolve(POOL, trial.trial_id, result_summary=result, date=run_on)
    rec["screen"] = {"trial_id": trial.trial_id, "result": result,
                     "measured_trips_per_bar": trips}
    print(f"   [pair] {result[:120]}")
    if not present:
        return

    need = window_bars_for(minimum_trades=fp.MIN_TRADES,
                           trips_per_bar=max(trips, 1e-9))
    rot = rs.ratio_rotation(per, params,
                            2 * 80.0 / 10_000)  # worse leg's interim, stated
    dated = [(bars[j], rot[j - rs.WARMUP])
             for j in range(rs.WARMUP, len(bars)) if j - rs.WARMUP < len(rot)]
    dated = [(d, r) for d, r in dated if d in labels]
    dev_n = boundary_for_dated(dated).index
    if need > dev_n:
        rec["skipped_spawn"] = (
            f"pilot window infeasible at the MEASURED turnover: {need} bars "
            f"needed, {dev_n} held; no spawn is spent on a pilot that must "
            "refuse (remedy routes are the data gate's)")
        print(f"   [pair] {rec['skipped_spawn'][:110]}")
        return
    sid = _next_id(pool_ids)
    strategy = spawn(
        POOL, strategy_id=sid, spawned_on=run_on, shape=effect.shape,
        convention_cutoff="2026-08-26", instrument="ISUS/BTC-USD",
        bar_size="1d", origin=origin_for(effect.shape),     # F05 / CL-80
        origin_reference=f"{effect.citation}; screen {trial.trial_id}",
        mechanism_stated=True, route="sweep",     # F05 (creation_route)
        e_fields={**E_COMMON, **e_fields_for("ratio", None)})
    pool_ids.add(sid)
    in_sample = dated[:dev_n]
    pilot = run_pilot(
        POOL, strategy=strategy,
        in_sample_returns=[r for _, r in in_sample],
        holdout_start_index=dev_n, minimum_trades=fp.MIN_TRADES,
        minimum_trades_provenance=fp.MIN_TRADES_BASIS,
        trips_per_bar=trips,
        regime_labels={d: labels[d] for d, _ in in_sample}, run_on=run_on)
    rec["spawn"] = {"strategy_id": sid}
    rec["pilot"] = {"outcome": pilot.outcome,
                    "completed_trades": pilot.completed_trades,
                    "regimes_spanned": pilot.regimes_spanned,
                    "window_bars": pilot.window_bars,
                    "pilot_sharpe": pilot.pilot_sharpe,
                    "pilot_net_return": pilot.pilot_net_return}
    print(f"   [pair] spawned {sid}; pilot {pilot.outcome.upper()}: "
          f"{pilot.reason[:100]}")
    resolve(POOL, sid,
            result_summary=f"pilot {pilot.outcome}: {pilot.reason}"[:600],
            date=run_on)


def main() -> None:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()
    record = {"run_on": args.run_on, "effects": {}}
    pool_ids = {t.trial_id for t in read(POOL)}
    singles = [c for c in fp.INSTRUMENTS
               if c["instrument"] in ("ISUS", "BTC-USD")]
    fam_of = {"value": "stretch_reversion", "seasonality": "seasonality",
              "short_term_reversal": "rsi_reversion", "breakout": "breakout"}

    for effect in known_knowns.INVENTORY[1:]:
        erec = record["effects"].setdefault(effect.name, {})
        print(f"[{effect.name}] grade {effect.grade} -> shape {effect.shape}")
        if effect.name == "volatility_risk_premium":
            erec["skipped"] = ("SPEC SILENT: threshold_macro carries no "
                               "convention; a screen that cannot spawn is a "
                               "look bought for nothing — no trial spent")
            print(f"   SKIP — {erec['skipped'][:100]}")
            continue
        if effect.name == "low_volatility":
            erec["skipped"] = (
                "single-instrument long-only vol scaling never goes flat: "
                "no off-sample for the presence screen, zero round trips "
                "for the pilot — the published effect is cross-sectional "
                "and waits for a wider eligible universe; no trial spent")
            print(f"   SKIP — {erec['skipped'][:100]}")
            continue
        if effect.name == "carry":
            _screen_carry(erec, effect, args.run_on, pool_ids)
            continue
        family = fam_of[effect.name]
        for cfg in singles:
            rec = erec.setdefault(cfg["instrument"], {})
            # F17 / CL-1624, CL-1625: the convention IN FORCE on the run day for this
            # cell, never the book's `rs.GRIDS[family][1]` once a version is ruled
            import scripts.loop_background as lb
            params = lb.spawn_candidate(family, cfg["instrument"], cfg["bar_size"],
                                        args.run_on)
            _screen_single(cfg, effect, family, params, args.run_on,
                           pool_ids, rec)

    OUT.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"\nwritten: {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
