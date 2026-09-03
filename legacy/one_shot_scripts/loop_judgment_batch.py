"""BATCH-001 — the loop's first spawned batch faces the full judge.

THE ONE HONEST LOOK, SPENT DELIBERATELY
========================================
The batch trial is registered PROSPECTIVELY before any holdout statistic
exists. Screens and pilots saw the development window only; this script is
the first reader of the held-out 25% for S-CL-008..012. Two of the five sit
on instruments the calibration's panel never held (BTC-USD), and the ISUS
rows' holdout overlaps price history earlier sessions computed on — each
row carries `holdout_is_lab_unseen` honestly per-candidate rather than as a
batch-wide claim.

WHAT EACH DOOR GETS, AND WHERE ITS NUMBER COMES FROM (R1)
==========================================================
* **MinTRL** — holdout observations against the minimum track record from
  the holdout's own Sharpe and measured moments (Bailey-LdP, R-CL-15). A
  non-positive holdout Sharpe fails the door (no length attains the
  confidence), stated rather than smuggled through CANNOT_EVALUATE.
* **Plateau** — the family's pre-registered grid on the DEV window only.
  Every non-candidate variant is a counted SWEEP_VARIANT trial, registered
  before its score is computed (the candidate's own run was counted by its
  spawn). Holdout never enters a sweep.
* **Regime lag** — the measured dial per instrument class (session-market:
  0 bars, addendum 120; 24/7: measured in this act as one counted
  estimator-config trial, R-CL-19) against the strategy's own median dev
  holding episode.
* **Drawdown** — trade-order resampling p95 (seeded) against the triple
  penance limit, both computed on dev.
* **Cost** — the first batch where this door is EVALUABLE: both
  instruments carry registered schedules. Cost drag in SR/yr = measured
  dev turnover x round-trip cost, annualised over dev volatility. The
  ceiling is the spec's own door text: one third of pre-cost dev SR
  (Carver, grade B — the spec's stated default, declared, not invented).
* **KC1-KC3** — `kill_criteria`'s ratified implementations on the dev
  slice, comparator = holding the instrument. KC4 is the Hansen SPA
  p-value against the family's swept pool (R-KILL-1's level, the runner's
  own constants); KC5 remains a pre-registered criterion, noted.
* **g2** — R-CL-23 verbatim: DSR of the held-out return series, deflated
  against the clustered effective trial count — the batch's variant dev
  series clustered by the registry's own `cluster_trials`, SR variance
  measured across the same series.
* **g3/g4** — recorded (thresholds unruled): dev-vs-holdout retention;
  correlation to the book = the other batch members' holdout series.

A strategy is reported PASSED only where the judge passes AND the SPA
verdict at the ruled level does not refute it — the R1 ruling names KC4 a
door even though the assembled gate predates the slot, so it binds here at
reporting rather than being dropped.

DETERMINISM: seeded resampling, dates threaded, no network.

Usage:
    python scripts/loop_judgment_batch.py --run-on 2026-08-28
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
from adaptive_apex.research.creation_score import (          # noqa: E402
    CreationScoreMisuse, compute)
from adaptive_apex.research.deflated_sharpe import (         # noqa: E402
    minimum_track_record_length)
from adaptive_apex.research.drawdown_limit import calculate  # noqa: E402
from adaptive_apex.research.judge import (                   # noqa: E402
    G5Annotation, g3_predicted_retention, g4_correlation_to_book, judge)
from adaptive_apex.research.monte_carlo import path_risk     # noqa: E402
from adaptive_apex.research.parameter_plateau import (       # noqa: E402
    ParameterPlateauMisuse)
from adaptive_apex.research.parameter_plateau import evaluate as plateau_eval  # noqa: E402
from adaptive_apex.research.regime_lag import measure_lag    # noqa: E402
from adaptive_apex.research.robustness_gate import assemble  # noqa: E402
from adaptive_apex.research.trial_clustering import cluster_trials  # noqa: E402
from adaptive_apex.research.trial_registry import (          # noqa: E402
    Trial, TrialType, read, register, resolve)
from adaptive_apex.runtime.regime_estimator import (         # noqa: E402
    filtered_labels, smoothed_labels)
from adaptive_apex.strategy_testing.kill_criteria import (   # noqa: E402
    evaluate_kill_criteria)

REPO = pathlib.Path(__file__).resolve().parents[1]
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
OUT = REPO / "data" / "batches" / "batch_001.jsonl"
DIAL_FILE = REPO / "data" / "forward" / "regime_lag_dial.json"

#: Seed for the drawdown bootstrap. R1 — chosen a priori; fixed so two runs
#: of this script produce identical rows.
SEED = 20260828

#: (strategy_id, family, instrument, measured trips/bar from its pilot,
#:  candidate params — None means the family convention's candidate)
CANDIDATES = (
    ("S-CL-008", "stretch_reversion", "ISUS", 25 / 1450, None),
    ("S-CL-009", "seasonality", "ISUS", 29 / 622, None),
    ("S-CL-010", "seasonality", "BTC-USD", 21 / 622, None),
    ("S-CL-011", "rsi_reversion", "ISUS", 28 / 2400, None),
    ("S-CL-012", "breakout", "BTC-USD", 24 / 1108, None),
)

#: BATCH-002 — the KU tier's pilot survivors. N=50 is a sweep member, not
#: the convention candidate; the plateau and SPA judge it as the point it
#: is. The measured turnovers come from each strategy's own pilot trial.
CANDIDATES_2 = (
    ("S-CL-015", "ma_cross", "ISUS", 33 / 1358, {"N": 50}),
    ("S-CL-019", "ma_cross", "BTC-USD", 30 / 1698, {"N": 50}),
)

#: BATCH-003 — the open-universe pilot survivors (addendum 127's ruling).
#: Measured turnovers from each strategy's own pilot trial.
CANDIDATES_3 = (
    ("S-CL-022", "stretch_reversion", "EFA", 33 / 1450, None),
    ("S-CL-024", "seasonality", "GSG", 31 / 622, None),
    ("S-CL-026", "rsi_reversion", "EFA", 33 / 2400, None),
    ("S-CL-028", "breakout", "GSG", 37 / 1108, None),
    ("S-CL-031", "ma_cross", "GSG", 41 / 1358, None),
    ("S-CL-034", "ts_momentum", "IEF", 33 / 3197, None),
    ("S-CL-035", "stretch_reversion", "VNQ", 33 / 1612, None),
    ("S-CL-036", "seasonality", "VNQ", 30 / 644, None),
    ("S-CL-037", "rsi_reversion", "VNQ", 30 / 2572, None),
    ("S-CL-038", "breakout", "IEF", 31 / 1385, None),
    ("S-CL-040", "ma_cross", "IEF", 33 / 1940, None),
)

#: BATCH-004 — the extended-window respawns (route 2, addendum 128). All
#: holdouts contain the already-revealed 2021-2026 slice; every row is
#: flagged holdout_is_lab_unseen: false with the note, and any pass is a
#: pass-with-stated-caveat for the operator's ruling, minted nowhere.
CANDIDATES_4 = (
    ("S-CL-041", "stretch_reversion", "ISUS", 0.021446, None),
    ("S-CL-042", "seasonality", "ISUS", 0.048137, None),
    ("S-CL-044", "rsi_reversion", "ISUS", 0.01165, None),
    ("S-CL-045", "ma_cross", "ISUS", 0.034818, {"N": 50}),
    ("S-CL-046", "stretch_reversion", "EFA", 0.023503, None),
    ("S-CL-047", "rsi_reversion", "EFA", 0.015124, None),
    ("S-CL-048", "ts_momentum", "IEF", 0.011008, None),
    ("S-CL-049", "breakout", "IEF", 0.026846, None),
    ("S-CL-052", "stretch_reversion", "VNQ", 0.020464, None),
    ("S-CL-053", "seasonality", "VNQ", 0.048137, None),
)

#: BATCH-005 — the re-opened N=200 cell (route 2 removed its parking
#: reason): Faber's convention candidate on the inception-to-date S&P.
CANDIDATES_5 = (
    ("S-CL-056", "ma_cross", "ISUS", 51 / 3704, None),
)

#: For later batches the R-CL-23 denominator clusters over EVERY variant
#: series the loop's search has computed — the search continued across
#: batches, and a denominator that forgot the earlier looks would
#: understate the hurdle.
_BATCH1_KEYS = (("stretch_reversion", "ISUS"), ("seasonality", "ISUS"),
                ("seasonality", "BTC-USD"), ("rsi_reversion", "ISUS"),
                ("breakout", "BTC-USD"))
_BATCH2_KEYS = (("ma_cross", "ISUS"), ("ma_cross", "BTC-USD"))
CLUSTER_ALSO = {
    "2": _BATCH1_KEYS,
    "3": _BATCH1_KEYS + _BATCH2_KEYS,
    "5": (("stretch_reversion", "ISUS"), ("seasonality", "ISUS"),
          ("rsi_reversion", "ISUS"), ("stretch_reversion", "EFA"),
          ("rsi_reversion", "EFA"), ("ts_momentum", "IEF"),
          ("breakout", "IEF"), ("stretch_reversion", "VNQ"),
          ("seasonality", "VNQ")),
}


def _median(xs):
    s = sorted(xs)
    n = len(s)
    return None if not n else (s[n // 2] if n % 2 else
                               (s[n // 2 - 1] + s[n // 2]) / 2)


def _sharpe(xs):
    m = sum(xs) / len(xs)
    var = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
    return (m / math.sqrt(var)) if var > 0 else 0.0


def _moments(xs):
    n = len(xs)
    m = sum(xs) / n
    var = sum((x - m) ** 2 for x in xs) / n
    if var == 0:
        return 0.0, 3.0
    sd = math.sqrt(var)
    skew = sum((x - m) ** 3 for x in xs) / n / sd ** 3
    kurt = sum((x - m) ** 4 for x in xs) / n / sd ** 4
    return skew, kurt


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--batch", default="1", choices=("1", "2", "3", "4", "5"))
    args = ap.parse_args()
    run_on = args.run_on
    candidates = {"1": CANDIDATES, "2": CANDIDATES_2,
                  "3": CANDIDATES_3, "4": CANDIDATES_4,
                  "5": CANDIDATES_5}[args.batch]
    global OUT
    OUT = REPO / "data" / "batches" / f"batch_00{args.batch}.jsonl"
    pool_ids = {t.trial_id for t in read(POOL)}

    # ---- the batch, registered before the holdout is seen -----------------
    batch_id = f"BATCH-00{args.batch}-{run_on}"
    if batch_id not in pool_ids:
        register(POOL, Trial(
            trial_id=batch_id, date=run_on,
            trial_type=TrialType.HELD_OUT_BATCH,
            basis=({"1": "the loop's first spawned batch: S-CL-008..012 "
                         "face the full judge.",
                    "2": "the KU tier's pilot survivors (S-CL-015, "
                         "S-CL-019, Faber SMA timing at the sweep's N=50) "
                         "face the full judge.",
                    "3": "the open-universe pilot survivors (addendum 127 "
                         "ruling): eleven candidates across EFA/GSG/IEF/"
                         "VNQ face the full judge; trading contingent on "
                         "Sharia screening of each nominated equivalent.",
                    "4": "the extended-window respawns (route 2, addendum "
                         "128): ten candidates on inception-to-date "
                         "series. EVERY holdout contains the 2021-2026 "
                         "slice batches 1-3 revealed; no row claims a "
                         "lab-unseen holdout, and any pass is put to the "
                         "operator with that caveat, minted nowhere.",
                    "5": "the re-opened N=200 cell: Faber's convention "
                         "candidate on the inception-to-date S&P, whose "
                         "pilot the short window once refused (route 2 "
                         "removed the parking reason). Same holdout "
                         "caveat as batch 4."
                    }[args.batch]
                   + " Screens and pilots saw the dev window only; this "
                   "batch reads the held-out 25%. Registered before any "
                   "holdout statistic was computed."),
            held_out_batch_id=batch_id))
        pool_ids.add(batch_id)

    # ---- instrument prep --------------------------------------------------
    import scripts.loop_open_universe as ou
    needed = ({inst for _, _, inst, _, _ in candidates}
              | {i for _, i in CLUSTER_ALSO.get(args.batch, ())})
    if args.batch in ("4", "5"):
        # extended inception-to-date series (route 2, addendum 128)
        import scripts.loop_extended_pilots as ep
        cfgs = {inst: {
            "instrument": inst, "bar_size": "1d",
            "load": (lambda i=inst: ep.load_extended(i)),
            "cost": (lambda dates, i=inst: ep.ext_cost(i, dates)),
        } for inst in needed}
    else:
        all_cfgs = list(fp.INSTRUMENTS) + list(ou.INSTRUMENTS)
        cfgs = {c["instrument"]: c for c in all_cfgs
                if c["instrument"] in needed}
    data = {}
    for name, cfg in cfgs.items():
        series = cfg["load"]()
        labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
        cost_basis = cfg["cost"]([d for d, _ in series])
        data[name] = {"series": series, "labels": labels,
                      "cost": cost_basis.round_trip_bps / 10_000,
                      "cost_summary": cost_basis.summary()}

    # ---- the 24/7 regime-lag dial: one counted estimator-config trial ----
    dial = json.loads(DIAL_FILE.read_text(encoding="utf-8"))
    session_dial = dial["regime_lag_dial_bars"]
    class_dial = {inst: session_dial for inst in cfgs}
    if "BTC-USD" not in cfgs:
        dial_247_id = None
    else:
        dial_247_id = f"ESTIMATOR-CONFIG-247-DAILY-{run_on}"
    if dial_247_id and dial_247_id not in pool_ids:
        register(POOL, Trial(
            trial_id=dial_247_id, date=run_on,
            trial_type=TrialType.ESTIMATOR_CONFIG,
            instrument_bar_size="24/7 class, 1d (BTC-USD)",
            basis=("R-CL-19: one estimator config per instrument class, "
                   "counted. Config = registered defaults (vol_quantile "
                   "0.70, min_history 252), daily bars, 24/7 class — the "
                   "same unchanged config as the session-class measurement "
                   "(addendum 120). Registered before any label was "
                   "computed for this measurement.")))
        pool_ids.add(dial_247_id)
    if dial_247_id:
        btc_window = [{"ts": d, "close": p}
                      for d, p in data["BTC-USD"]["series"]]
        lag_m = measure_lag(filtered_labels(btc_window),
                            smoothed_labels(btc_window))
        dial_247 = lag_m.median_lag
        dial_row = next(t for t in read(POOL) if t.trial_id == dial_247_id)
        if not dial_row.is_resolved:
            resolve(POOL, dial_247_id, date=run_on,
                    result_summary=(f"24/7-class dial = {dial_247} bars "
                                    f"median (mean {lag_m.mean_lag:.2f}, "
                                    f"worst {lag_m.worst_lag}, "
                                    f"{lag_m.unresolved} unresolved of "
                                    f"{lag_m.transitions} transitions) on "
                                    "BTC-USD daily"))
        class_dial["BTC-USD"] = dial_247

    # ---- sweeps: dev window only, every non-candidate variant counted ----
    resolved_ids = {t.trial_id for t in read(POOL) if t.is_resolved}
    sweeps = {}          # (family, inst) -> list[(params, dev_series_dict)]
    sweep_keys = [(family, inst, cparams)
                  for _, family, inst, _, cparams in candidates]
    sweep_keys += [(family, inst, None)
                   for family, inst in CLUSTER_ALSO.get(args.batch, ())]
    for family, inst, cparams in sweep_keys:
        key = (family, inst)
        if key in sweeps:
            continue
        grid, conv_candidate = rs.GRIDS[family]
        candidate = cparams or conv_candidate
        series = data[inst]["series"]
        labels = data[inst]["labels"]
        variants = []
        for params in grid:
            vid = (f"SWEEP-{family}-{inst}-"
                   + "-".join(f"{k}{v}" for k, v in sorted(params.items()))
                   + ("-EXT" if args.batch in ("4", "5") else "")
                   + f"-{run_on}").upper()
            is_candidate = params == candidate
            if not is_candidate and vid not in pool_ids:
                register(POOL, Trial(
                    trial_id=vid, date=run_on,
                    trial_type=TrialType.SWEEP_VARIANT,
                    family=family, instrument_bar_size=f"{inst} 1d",
                    basis=(f"pre-registered E15a sweep member {params} of "
                           f"{family} on {inst}, run on the DEV window only "
                           f"for {batch_id}'s plateau door and SPA pool; "
                           "registered before its score was computed")))
                pool_ids.add(vid)
            net = rs.single_returns({inst: series}, family, params,
                                    data[inst]["cost"])
            dated = [(series[i][0], net[i - rs.WARMUP])
                     for i in range(rs.WARMUP, len(series))]
            dated = [(d, r) for d, r in dated if d in labels]
            dev_n = int(len(dated) * 0.75)
            dev_map = dict(dated[:dev_n])
            if not is_candidate and vid not in resolved_ids:
                vals = list(dev_map.values())
                resolve(POOL, vid, date=run_on,
                        result_summary=(f"dev mean {sum(vals)/len(vals)*1e4:.2f} "
                                        f"bps/bar, dev Sharpe "
                                        f"{_sharpe(vals):.4f} over "
                                        f"{len(vals)} bars"))
            variants.append((params, dated, dev_n))
        sweeps[key] = variants

    # ---- R-CL-23's denominator: cluster the variant dev series ------------
    cluster_input = {}
    dev_sharpes = []
    for (family, inst), variants in sweeps.items():
        for params, dated, dev_n in variants:
            vid = f"{family}/{inst}/" + ",".join(
                f"{k}={v}" for k, v in sorted(params.items()))
            dev_map = dict(dated[:dev_n])
            cluster_input[vid] = dev_map
            dev_sharpes.append(_sharpe(list(dev_map.values())))
    clustered = cluster_trials(cluster_input)
    effective_n = clustered.effective_trials
    ms = sum(dev_sharpes) / len(dev_sharpes)
    trial_sr_variance = sum((s - ms) ** 2 for s in dev_sharpes) / (
        len(dev_sharpes) - 1)

    # ---- per-candidate judgment ------------------------------------------
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows, held_maps = [], {}
    for sid, family, inst, trips, cparams in candidates:
        grid, conv_candidate = rs.GRIDS[family]
        candidate = cparams or conv_candidate
        series = data[inst]["series"]
        labels = data[inst]["labels"]
        cost = data[inst]["cost"]
        cand = next(v for v in sweeps[(family, inst)] if v[0] == candidate)
        _, dated, dev_n = cand
        dev = [r for _, r in dated[:dev_n]]
        held = [r for _, r in dated[dev_n:]]
        held_maps[sid] = dict(dated[dev_n:])
        rows.append((sid, family, inst, trips, candidate, grid, series,
                     labels, cost, dated, dev_n, dev, held))

    verdicts = {}
    with OUT.open("w", encoding="utf-8") as fh:
        for (sid, family, inst, trips, candidate, grid, series, labels,
             cost, dated, dev_n, dev, held) in rows:
            # MinTRL — holdout SR and measured moments
            sr_h = _sharpe(held)
            skew, kurt = _moments(held)
            mintrl, mintrl_reason = None, ""
            if sr_h <= 0:
                mintrl = float("inf")
                mintrl_reason = ("holdout Sharpe <= 0: no track record "
                                 "length attains the confidence — FAILED, "
                                 "not unevaluable")
            else:
                try:
                    mintrl = minimum_track_record_length(
                        sharpe=sr_h, threshold=0.0,
                        skewness=skew, kurtosis=kurt)
                except Exception as exc:
                    mintrl_reason = str(exc)

            # plateau — dev grid scores
            plateau_passed, plateau_reason = None, ""
            scores = []
            for params, vdated, vdev_n in sweeps[(family, inst)]:
                vals = [r for _, r in vdated[:vdev_n]]
                if len(vals) >= 60:
                    scores.append((params, sum(vals) / len(vals)))
            try:
                pv = plateau_eval(grid, candidate, scores)
                plateau_passed = pv.passed
                plateau_reason = pv.reason or (
                    f"{pv.axis_count} axes over {pv.parameter_count} params")
            except ParameterPlateauMisuse as exc:
                plateau_reason = str(exc)

            # regime lag vs median holding episode (dev positions)
            fn = rs.SINGLE[family]
            pos, episodes, run = 0, [], 0
            dev_end_date = dated[dev_n - 1][0]
            for i in range(rs.WARMUP, len(series)):
                if series[i][0] > dev_end_date:
                    break
                pos_next = fn(series, i, candidate, pos)
                if pos_next:
                    run += 1
                elif run:
                    episodes.append(run)
                    run = 0
                pos = pos_next
            if run:
                episodes.append(run)
            med_hold = _median(episodes)

            # drawdown envelope (dev)
            p95, dd_limit, dd_reason = None, None, ""
            try:
                risk = path_risk(dev, seed=SEED)
                p95 = risk.maxdd_p95
                dd_limit = calculate(dev, bootstrap_p95=p95).binding_loss
            except Exception as exc:
                dd_reason = f"{type(exc).__name__}: {exc}"

            # cost door — the first evaluable batch
            m_dev = sum(dev) / len(dev)
            var_dev = sum((x - m_dev) ** 2 for x in dev) / (len(dev) - 1)
            vol_ann = math.sqrt(var_dev) * math.sqrt(252)
            gross = rs.single_returns({inst: series}, family, candidate, 0.0)
            gdated = [(series[i][0], gross[i - rs.WARMUP])
                      for i in range(rs.WARMUP, len(series))]
            gdev = [r for d, r in gdated if d in labels][:dev_n]
            sr_gross_ann = _sharpe(gdev) * math.sqrt(252)
            cost_sr = (trips * 252 * cost) / vol_ann if vol_ann > 0 else None
            ceiling = sr_gross_ann / 3.0 if sr_gross_ann > 0 else 0.0

            # KC1-KC3 on the dev slice
            dev_end_i = next(i for i, (d, _) in enumerate(series)
                             if d == dev_end_date) + 1
            dev_series = {inst: series[:dev_end_i]}
            trades, closes = rs.trades_for(dev_series, inst, family,
                                           candidate, cost)
            kc = evaluate_kill_criteria(
                candidate=sid, validator_asset=inst, trades=trades,
                closes=closes,
                kc4_note="Hansen SPA against the family's swept pool, "
                         "recorded on this row",
                kc5_note="pre-registered criterion, not a computation "
                         "(kill_criteria.py's own statement)")

            g1 = assemble(
                observations=len(held), min_track_record=mintrl,
                mintrl_reason=mintrl_reason,
                plateau_passed=plateau_passed, plateau_reason=plateau_reason,
                median_lag_bars=class_dial[inst], median_hold_bars=med_hold,
                lag_reason="", resampled_p95_drawdown=p95,
                drawdown_limit=dd_limit, drawdown_reason=dd_reason,
                cost_sr_per_year=cost_sr, family_cost_ceiling=ceiling,
                cost_reason=("ceiling = pre-cost dev SR / 3 — the spec's "
                             "own door text (Carver, grade B), the stated "
                             "default"),
                kc1_pass=kc.kc1_pass, kc1_ratio=kc.kc1_ratio,
                kc2_pass=kc.kc2_pass, kc2_ratio=kc.kc2_ratio,
                kc3_pass=kc.kc3_pass if kc.kc3_evaluated else None,
                kc_reason="" if kc.kc3_evaluated else "KC3 not evaluated")

            # KC4 — Hansen SPA against the family's swept dev pool
            pool_rets = {}
            for params, vdated, vdev_n in sweeps[(family, inst)]:
                if params == candidate:
                    continue
                vid = ",".join(f"{k}={v}"
                               for k, v in sorted(params.items()))
                pool_rets[vid] = [r for _, r in vdated[:vdev_n]]
            spa = rs.spa_test(
                candidate=sid, candidate_returns=dev,
                pool_returns=pool_rets,
                block_length=rs.KC4_BLOCK_LENGTH,
                resamples=rs.KC4_RESAMPLES, seed=rs.KC4_SEED)
            kc4_pass = rs.kc4_verdict(spa, alpha=rs.KC4_SIGNIFICANCE_LEVEL)

            # g2/g3/g4/g5 and the judge
            g2, g2_refusal = None, ""
            try:
                g2 = compute(held, effective_trials=effective_n,
                             trial_sr_variance=trial_sr_variance)
            except CreationScoreMisuse as exc:
                g2_refusal = str(exc)
            g3 = g3_predicted_retention(
                in_sample_score=m_dev,
                out_of_sample_score=sum(held) / len(held))
            book = [(o, held_maps[o], 1.0) for o in held_maps if o != sid]
            g4 = g4_correlation_to_book(held_maps[sid], held_book=book)
            from adaptive_apex.research.robustness_gate import DoorState
            can_judge = (g2 is not None
                         or g1.state is not DoorState.PASSED)
            verdict = judge(g1=g1, g2=g2, g3=g3, g4=g4,
                            g5=G5Annotation(edge_class=family,
                                            historical_fade_rate=None)) \
                if can_judge else None
            state = verdict.state.value if verdict else "CANNOT_EVALUATE"
            final = state == "PASSED" and kc4_pass
            verdicts[sid] = (state, kc4_pass, final)

            record = {
                "kind": "BATCH", "batch_id": batch_id, "recorded_on": run_on,
                "strategy_id": sid, "family": family, "universe": inst,
                "holdout_is_lab_unseen": (inst == "BTC-USD"
                                          and args.batch not in ("4", "5")),
                "holdout_note": (
                    "EXTENDED WINDOW (route 2): the holdout's 2021-2026 "
                    "slice was revealed by batches 1-3; any pass carries "
                    "this caveat to the operator"
                    if args.batch in ("4", "5")
                    else "BTC-USD never entered the calibration panel"
                    if inst == "BTC-USD" else
                    "ISUS proxy price history overlapped earlier "
                    "full-sample measurements; the loop's own process "
                    "never read this slice"),
                "effective_trials": effective_n,
                "clustering_method": clustered.method,
                "trial_sr_variance": trial_sr_variance,
                "g1_state": g1.state.value,
                "g1_doors": {d.name: d.state.value for d in g1.doors},
                "g1_door_reasons": {d.name: d.reason for d in g1.doors
                                    if d.reason},
                "kc4_spa_p": spa.p_consistent, "kc4_pass": kc4_pass,
                "g2_creation_score": g2.deflated_sharpe if g2 else None,
                "g2_haircut_sharpe": g2.haircut_sharpe if g2 else None,
                "g2_sharpe": g2.sharpe if g2 else None,
                "g2_refusal": g2_refusal or None,
                "g3_predicted_retention": g3.predicted_retention,
                "g4_correlation_to_book": g4.correlation_to_book,
                "g4_shrunk_pairs": g4.shrunk_pairs,
                "judgement": state,
                "judgement_reason": (verdict.reason if verdict else
                                     g2_refusal),
                "final_pass": final,
                "final_note": ("passed the judge AND the SPA door at the "
                               "ruled level" if final else
                               "the R1 ruling names KC4 a door; a judge "
                               "pass with a failing SPA is not reported "
                               "as passed"),
                "cost_summary": data[inst]["cost_summary"][:200],
            }
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            doors_line = " ".join(
                f"{d.name}:{d.state.value[:4]}" for d in g1.doors)
            print(f"{sid} {family}/{inst}")
            print(f"   g1={g1.state.value}  [{doors_line}]")
            print(f"   SPA p={spa.p_consistent:.4f} ({'pass' if kc4_pass else 'FAIL'})  "
                  f"g2={record['g2_creation_score']}  "
                  f"judge={state}  FINAL={'PASS' if final else 'no'}")

    n_pass = sum(1 for v in verdicts.values() if v[2])
    batch_row = next(t for t in read(POOL) if t.trial_id == batch_id)
    if batch_row.is_resolved:
        print(f"\nbatch {batch_id} already resolved; re-run under the "
              "2026-08-28 KC1 amendment recomputes the rows only — the "
              "pool's first answer stands as history")
        print(f"{n_pass}/{len(rows)} final pass under the amended rule; "
              f"written: {OUT.relative_to(REPO)}")
        return
    resolve(POOL, batch_id, date=run_on,
            result_summary=(f"{len(rows)} judged: "
                            + ", ".join(f"{s}={v[0]}/spa-{'p' if v[1] else 'f'}"
                                        for s, v in verdicts.items())
                            + f"; {n_pass} final pass"))
    print(f"\nbatch resolved; {n_pass}/{len(rows)} final pass; "
          f"effective trials {effective_n} ({clustered.method}, "
          f"{clustered.nominal_trials} nominal)")
    print(f"written: {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
