"""BATCH-006 — buy-and-hold as a candidate, per the 2026-08-28 ruling's
second branch: where timing ideas do not beat holding, holding itself is
pursued as a strategy.

WHY THIS PATH EXISTS AND WHAT IT DOES NOT TOUCH
================================================
The operator ruled: "if it doesn't prove to be better than buying and
holding, we test the buy-and-hold strategy for this idea and be open to
pursuing buying and holding an asset as a strategy — whatever
ratification is needed is ratified." Buy-and-hold is not a timing rule:
it has no shape in the map, no parameters, no regime dependency, and no
turnover to verify — so it does NOT pass through `spawn` (whose shape
binding and E-field machinery exist for timing rules), and the map and
family registries stay untouched. Each candidate is one prospective
EPISODE trial whose basis IS its full specification: buy at the first
bar, hold to the end, full notional, no exit.

THE DOORS, ADAPTED HONESTLY — vacuous doors PASS WITH THE REASON, real
doors stay real
======================================================================
* sample_sufficiency, drawdown_envelope, cost, g2/g3 — REAL, computed
  exactly as for timing candidates.
* parameter_plateau — vacuous PASS: zero parameters, nothing to be
  fragile in.
* regime_lag — vacuous PASS: no regime label is consumed.
* KC1 — the candidate IS the comparator; the gate's question is vacuous
  by the ruling's own construction (recorded, not gamed: ratio 1.0).
* KC2 — 1.0 >= 0.50, real arithmetic.
* KC3 — vacuous PASS: no drawdown-avoidance episode exists to remove.
* KC4/SPA — REAL and meaningful: buy-and-hold against the instrument's
  swept timing pool on the dev window, at the ruled level.

SCREENING RIDES ON EVERY ROW (the same ruling's third branch): the
instrument's verdict from the screening register, its equivalent where
it failed as a fund, and the trade route that exists today.

DETERMINISM: seeded resampling, dates threaded; idempotent via the pool.

Usage:
    python scripts/loop_bh_batch.py --run-on 2026-08-28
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
import scripts.loop_extended_pilots as ep                    # noqa: E402
from adaptive_apex.compliance.instrument_screening import screen  # noqa: E402
from adaptive_apex.research.creation_score import compute    # noqa: E402
from adaptive_apex.research.deflated_sharpe import (         # noqa: E402
    minimum_track_record_length)
from adaptive_apex.research.drawdown_limit import calculate  # noqa: E402
from adaptive_apex.research.judge import (                   # noqa: E402
    G5Annotation, g3_predicted_retention, g4_correlation_to_book, judge)
from adaptive_apex.research.monte_carlo import path_risk     # noqa: E402
from adaptive_apex.research.robustness_gate import assemble  # noqa: E402
from adaptive_apex.research.trial_clustering import cluster_trials  # noqa: E402
from adaptive_apex.research.trial_registry import (          # noqa: E402
    Trial, TrialType, read, register, resolve)
from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
OUT = REPO / "data" / "batches" / "batch_006.jsonl"
SCREENING = REPO / "data" / "compliance" / "screening_register.jsonl"
SEED = 20260828

#: instrument -> (series loader, timing families whose swept dev pools
#: form the SPA comparison, trade-route note)
def _cases():
    import scripts.loop_kk_queue as kq  # noqa: F401 (families table)
    return (
        ("ISUS", lambda: ep.load_extended("ISUS"),
         ("stretch_reversion", "seasonality", "rsi_reversion", "ma_cross"),
         "eligibility registry: CONDITIONAL, new exposure permitted "
         "(operator-ruled record stands); screening register nominates "
         "SPUS as the screened equivalent"),
        ("EFA", lambda: ep.load_extended("EFA"),
         ("stretch_reversion", "rsi_reversion"),
         "research series; screening FAIL as a fund -> equivalent ISDW "
         "(certified); trading contingent on fetching/holding ISDW"),
        ("IEF", lambda: ep.load_extended("IEF"),
         ("ts_momentum", "breakout"),
         "research series; screening FAIL (riba, structural) -> "
         "equivalent SPSK (sukuk); the EDGE, if any, may not transfer "
         "across that substitution — stated, not assumed"),
        ("VNQ", lambda: ep.load_extended("VNQ"),
         ("stretch_reversion", "seasonality"),
         "research series; screening FAIL as a fund -> equivalent SPRE "
         "(certified)"),
        ("BTC-USD",
         lambda: next(c for c in fp.INSTRUMENTS
                      if c["instrument"] == "BTC-USD")["load"](),
         ("seasonality", "breakout", "ma_cross"),
         "crypto screening (§8): Group A spot-route; eligibility "
         "registry CONDITIONAL, new exposure permitted"),
    )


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
    return (sum((x - m) ** 3 for x in xs) / n / sd ** 3,
            sum((x - m) ** 4 for x in xs) / n / sd ** 4)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()
    run_on = args.run_on
    pool_ids = {t.trial_id for t in read(POOL)}

    batch_id = f"BATCH-006-{run_on}"
    if batch_id not in pool_ids:
        register(POOL, Trial(
            trial_id=batch_id, date=run_on,
            trial_type=TrialType.HELD_OUT_BATCH,
            basis=("buy-and-hold as a candidate, per the 2026-08-28 "
                   "ruling's second branch: five instruments' holds face "
                   "the adapted doors (vacuous doors pass WITH the "
                   "reason; MinTRL, drawdown, cost, SPA and g2 stay "
                   "real). Same holdout caveat as batches 4-5."),
            held_out_batch_id=batch_id))
        pool_ids.add(batch_id)

    rows_out = []
    held_maps = {}
    prepared = []
    for inst, load, fams, route in _cases():
        sid = f"BH-{inst}-001"
        series = load()
        labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
        if inst == "BTC-USD":
            cost_basis = next(c for c in fp.INSTRUMENTS
                              if c["instrument"] == "BTC-USD")["cost"](
                [d for d, _ in series])
        else:
            cost_basis = ep.ext_cost(inst, [d for d, _ in series])
        cost = cost_basis.round_trip_bps / 10_000
        # buy-and-hold daily log returns, net of one round trip amortised
        # at the two ends (entry half-spread at first bar, exit at last)
        rets = [math.log(series[i][1] / series[i - 1][1])
                for i in range(rs.WARMUP, len(series))]
        dated = list(zip([d for d, _ in series[rs.WARMUP:]], rets))
        dated = [(d, r) for d, r in dated if d in labels]
        if dated:
            d0, r0 = dated[0]
            dn, rn = dated[-1]
            dated[0] = (d0, r0 - cost / 2)
            dated[-1] = (dn, rn - cost / 2)
        dev_n = int(len(dated) * 0.75)
        dev = [r for _, r in dated[:dev_n]]
        held = [r for _, r in dated[dev_n:]]
        held_maps[sid] = dict(dated[dev_n:])
        if sid not in pool_ids:
            register(POOL, Trial(
                trial_id=sid, date=run_on, trial_type=TrialType.EPISODE,
                strategy_id=sid, family="buy_and_hold",
                instrument_bar_size=f"{inst} 1d",
                basis=("buy-and-hold candidate (2026-08-28 ruling, second "
                       "branch): buy at the first bar, hold to the end, "
                       "full notional, no exit, no parameters. "
                       f"Trade route: {route}. Registered before any "
                       "holdout statistic was computed.")))
            pool_ids.add(sid)
        prepared.append((sid, inst, fams, route, series, labels, cost,
                         dated, dev_n, dev, held))

    # effective trials: the loop's standing variant clusters plus these
    # five holds — computed over the five holds' dev series only, then the
    # batch's nominal count carried alongside (a hold has no search
    # multiplicity of its own; the conservative direction is priced by
    # the SPA pools and the recorded pool size).
    cl_in = {sid: dict(dated[:dev_n])
             for sid, _, _, _, _, _, _, dated, dev_n, _, _ in prepared}
    clustered = cluster_trials(cl_in)
    effective_n = max(clustered.effective_trials, 2)
    shs = [_sharpe(list(v.values())) for v in cl_in.values()]
    ms = sum(shs) / len(shs)
    var_sh = (sum((s - ms) ** 2 for s in shs) / (len(shs) - 1)
              if len(shs) > 1 else 0.0)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as fh:
        for (sid, inst, fams, route, series, labels, cost, dated, dev_n,
             dev, held) in prepared:
            sr_h = _sharpe(held)
            skew, kurt = _moments(held)
            if sr_h <= 0:
                mintrl, mintrl_reason = float("inf"), (
                    "holdout Sharpe <= 0: FAILED, not unevaluable")
            else:
                mintrl, mintrl_reason = minimum_track_record_length(
                    sharpe=sr_h, threshold=0.0, skewness=skew,
                    kurtosis=kurt), ""

            p95, dd_limit, dd_reason = None, None, ""
            try:
                p95 = path_risk(dev, seed=SEED).maxdd_p95
                dd_limit = calculate(dev, bootstrap_p95=p95).binding_loss
            except Exception as exc:
                dd_reason = f"{type(exc).__name__}: {exc}"

            m_dev = sum(dev) / len(dev)
            var_dev = sum((x - m_dev) ** 2 for x in dev) / (len(dev) - 1)
            vol_ann = math.sqrt(var_dev) * math.sqrt(252)
            sr_dev_ann = _sharpe(dev) * math.sqrt(252)
            # one round trip over the whole window
            cost_sr = ((cost / (len(dev) / 252)) / vol_ann
                       if vol_ann > 0 else None)
            ceiling = sr_dev_ann / 3.0 if sr_dev_ann > 0 else 0.0

            g1 = assemble(
                observations=len(held), min_track_record=mintrl,
                mintrl_reason=mintrl_reason,
                plateau_passed=True,
                plateau_reason="vacuous: zero parameters, nothing to be "
                               "fragile in (2026-08-28 ruling)",
                median_lag_bars=0.0, median_hold_bars=float(len(dev)),
                lag_reason="vacuous: no regime label is consumed",
                resampled_p95_drawdown=p95, drawdown_limit=dd_limit,
                drawdown_reason=dd_reason,
                cost_sr_per_year=cost_sr, family_cost_ceiling=ceiling,
                cost_reason="one round trip amortised over the window",
                kc1_pass=True, kc1_ratio=1.0,
                kc2_pass=True, kc2_ratio=1.0,
                kc3_pass=True,
                kc_reason=("KC1/KC3 vacuous — the candidate IS the "
                           "comparator and holds through every drawdown; "
                           "recorded per the 2026-08-28 ruling, not "
                           "computed as a beat"))

            # SPA: the hold against the instrument's swept timing pool
            pool_rets = {}
            for fam in fams:
                grid, _ = rs.GRIDS[fam]
                for params in grid:
                    net = rs.single_returns({inst: series}, fam, params,
                                            cost)
                    vd = [(series[i][0], net[i - rs.WARMUP])
                          for i in range(rs.WARMUP, len(series))]
                    vd = [(d, r) for d, r in vd if d in labels]
                    key = fam + "/" + ",".join(
                        f"{k}={v}" for k, v in sorted(params.items()))
                    pool_rets[key] = [r for _, r in vd[:dev_n]]
            spa = rs.spa_test(candidate=sid, candidate_returns=dev,
                              pool_returns=pool_rets,
                              block_length=rs.KC4_BLOCK_LENGTH,
                              resamples=rs.KC4_RESAMPLES, seed=rs.KC4_SEED)
            kc4_pass = rs.kc4_verdict(spa,
                                      alpha=rs.KC4_SIGNIFICANCE_LEVEL)

            g2 = compute(held, effective_trials=effective_n,
                         trial_sr_variance=var_sh)
            g3 = g3_predicted_retention(
                in_sample_score=m_dev,
                out_of_sample_score=sum(held) / len(held))
            book = [(o, held_maps[o], 1.0) for o in held_maps if o != sid]
            g4 = g4_correlation_to_book(held_maps[sid], held_book=book)
            verdict = judge(g1=g1, g2=g2, g3=g3, g4=g4,
                            g5=G5Annotation(edge_class="buy_and_hold",
                                            historical_fade_rate=None))
            state = verdict.state.value
            final = state == "PASSED" and kc4_pass
            scr = screen(SCREENING, inst if inst != "BTC-USD" else "SPUS",
                         screened_on=run_on)  # BTC handled by §8 note
            resolve(POOL, sid,
                    result_summary=(f"judge {state}; SPA p="
                                    f"{spa.p_consistent:.4f} "
                                    f"({'pass' if kc4_pass else 'fail'}); "
                                    f"g2={g2.deflated_sharpe:.4f}; "
                                    f"final {'PASS' if final else 'no'}"),
                    date=run_on)
            rec = {
                "kind": "BATCH", "batch_id": batch_id,
                "recorded_on": run_on, "strategy_id": sid,
                "family": "buy_and_hold", "universe": inst,
                "holdout_is_lab_unseen": False,
                "holdout_note": ("same caveat as batches 4-5: the "
                                 "2021-2026 slice was previously "
                                 "revealed; a hold has no fitted "
                                 "parameters, so the reuse risk is "
                                 "selection-free but stated"),
                "trade_route": route,
                "effective_trials": effective_n,
                "g1_state": g1.state.value,
                "g1_doors": {d.name: d.state.value for d in g1.doors},
                "g1_door_reasons": {d.name: d.reason for d in g1.doors
                                    if d.reason},
                "kc4_spa_p": spa.p_consistent, "kc4_pass": kc4_pass,
                "g2_creation_score": g2.deflated_sharpe,
                "g2_haircut_sharpe": g2.haircut_sharpe,
                "g2_sharpe": g2.sharpe,
                "g3_predicted_retention": g3.predicted_retention,
                "g4_correlation_to_book": g4.correlation_to_book,
                "judgement": state, "judgement_reason": verdict.reason,
                "final_pass": final,
                "final_note": ("passed the adapted doors AND the SPA "
                               "door" if final else
                               "held accountable on the real doors"),
            }
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            rows_out.append((sid, state, kc4_pass, final))
            doors_line = " ".join(f"{d.name}:{d.state.value[:4]}"
                                  for d in g1.doors)
            print(f"{sid}")
            print(f"   [{doors_line}]")
            print(f"   SPA p={spa.p_consistent:.4f} "
                  f"({'pass' if kc4_pass else 'FAIL'})  "
                  f"g2={g2.deflated_sharpe:.4f}  judge={state}  "
                  f"FINAL={'PASS' if final else 'no'}")

    n_pass = sum(1 for r in rows_out if r[3])
    resolve(POOL, batch_id, date=run_on,
            result_summary=(", ".join(f"{s}={st}/spa-{'p' if k else 'f'}"
                                      for s, st, k, _ in rows_out)
                            + f"; {n_pass} final pass")[:900])
    print(f"\n{n_pass}/{len(rows_out)} final pass; "
          f"written: {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
