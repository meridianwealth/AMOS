"""The calibration run — the full judge over the strategies already measured.

**THE SPEC'S OWN STEP (`calibration_run_before_spawner`, v23):** *"run the
full judge over the 136 strategies already measured ... CALIBRATION, not a
batch — survivors become re-spawn candidates under new ids (R-CL-20); none
receives status passed from this run. Yields: judge validated on known
outcomes; first honest survival rate; the deflation hurdle the loop actually
faces."*

WHAT THIS RUN IS AND IS NOT
============================
**It is not a batch and cannot mint a `passed`.** These strategies were
screened, specified and measured BEFORE the judge existed; their data has been
seen; a pass here would be a pass on an exam whose answers were on the desk.
The record it writes says `CALIBRATION` on every row.

**It consumes no new trials.** Every strategy it judges is already in the KC4
pool (the addendum-102 backfill); the run re-reads recorded evidence and
recomputes verdicts. The one new registry entry is the RUN ITSELF, registered
prospectively as a held-out batch before any verdict is computed — the first
prospective row in the pool, which is worth something: the batch's question
("what does the judge say about the 136?") genuinely precedes its answer.

HOW EACH STRATEGY IS RECONSTRUCTED
===================================
From the same sources the measurement runner used, so nothing is invented:

* family, universe and candidate from the conviction register's own note and
  the family's pre-registered GRIDS entry;
* the return series from `run_specifications`' own rule implementations on the
  same price panel;
* the HELD-OUT WINDOW as the most-recent 25% of the date-ordered series —
  §46.9's fraction, applied exactly as the runner's own `walk_forward_score`
  applies it (`holdout_frac=0.25` by count over the dated returns).
  `holdout.partition` was read first and deliberately NOT used: its contract
  is the scenario corpus — observation rows carrying numeric
  `information_anchor`/`resolved_at` fields — and wrapping price dates to fit
  it would be using a module against its own refusals. The creation score is
  computed on the held-out slice ONLY (R-CL-23: "the per-period return series
  on the held-out window").

THE HONEST LIMITS, STATED ON EVERY ROW
=======================================
* **This holdout is not lab-unseen.** The 25% was reserved by convention, but
  these strategies' full histories were visible to the sessions that specified
  them. `holdout_is_lab_unseen: false` on every row; the first TRUE holdout
  arrives with the first spawned batch.
* **g1 is partial by construction.** The cost door is CANNOT_EVALUATE for
  every instrument (three schedules, open item #36); the regime-lag door needs
  per-strategy filtered/smoothed label runs this script does not perform (an
  estimator config change would be a counted trial — deliberately not spent
  here); KC2/KC3 are CANNOT_EVALUATE on basket shapes. The expected gate-1
  state is therefore CANNOT_EVALUATE almost everywhere, and **that is a
  finding about the estate's readiness, not a defect of the gate.**
* Families whose rule needs inputs beyond the price panel (event dates,
  breadth series) are reported SKIPPED with the reason, never approximated.

Usage:
    python scripts/calibration_run.py --recorded-on 2026-08-28 [--limit N]
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import scripts.run_specifications as rs                    # noqa: E402
from adaptive_apex.research.creation_score import (        # noqa: E402
    CreationScoreMisuse, compute)
from adaptive_apex.research.drawdown_limit import (        # noqa: E402
    DrawdownLimitMisuse, calculate)
from adaptive_apex.research.judge import (                 # noqa: E402
    G5Annotation, g3_persisted_fields, g3_predicted_retention,
    g4_correlation_to_book, g4_persisted_fields, judge)
from adaptive_apex.research.monte_carlo import path_risk   # noqa: E402
from adaptive_apex.research.parameter_plateau import (     # noqa: E402
    ParameterPlateauMisuse)
from adaptive_apex.research.parameter_plateau import evaluate as plateau_eval  # noqa: E402
from adaptive_apex.research.robustness_gate import assemble  # noqa: E402
from adaptive_apex.research.trial_clustering import cluster_trials  # noqa: E402
from adaptive_apex.research.trial_registry import (        # noqa: E402
    Trial, TrialType, count, read, register)

REPO = pathlib.Path(__file__).resolve().parents[1]
REGISTER = REPO / "data" / "conviction_register.json"
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
OUT = REPO / "data" / "calibration" / "judge_calibration.jsonl"

#: Monte Carlo seed for the drawdown envelope's bootstrap half.
#: R1 — BASIS: chosen a priori; any fixed value serves, and it is fixed so two
#: runs of this script produce identical rows.
SEED = 20260828


def _entries():
    reg = json.loads(REGISTER.read_text(encoding="utf-8"))["entries"]
    for e in reg:
        note = e.get("note") or ""
        fam = re.search(r"family=(\S+)", note)
        uni = re.search(r"universe=(\S+)", note)
        if fam and uni:
            yield e["strategy_id"], fam.group(1), uni.group(1).split("/")


def _returns_for(per, tickers, family, params):
    """Dated strategy returns on this universe, via the runner's own rules."""
    if len(tickers) == 1:
        return rs.dated_single(per, tickers[0], family, params, 0.0)
    # Equal-weight basket of per-asset runs, on shared dates — the same
    # composition the measurement runner used for SINGLE families on baskets.
    legs = []
    for t in tickers:
        try:
            legs.append(rs.dated_single(per, t, family, params, 0.0))
        except Exception:
            continue
    if not legs:
        return {}
    shared = set(legs[0])
    for leg in legs[1:]:
        shared &= set(leg)
    return {d: sum(leg[d] for leg in legs) / len(legs) for d in sorted(shared)}


def _grid_scores(per, tickers, family, grid):
    """Full-sample mean return per grid point, for the plateau door.

    These runs are the family's PRE-REGISTERED sweep — already counted in the
    pool via the measurements' own comparison counts — recomputed, not new
    searches: nothing is selected from them.
    """
    scores = []
    for params in grid:
        try:
            d = _returns_for(per, tickers, family, params)
        except Exception:
            continue
        if len(d) >= 60:
            values = list(d.values())
            scores.append((params, sum(values) / len(values)))
    return scores


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--recorded-on", required=True)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    prices = rs.load_prices()

    # The run itself is a trial: a held-out batch, registered PROSPECTIVELY —
    # before any verdict below is computed.
    batch_id = f"CALIBRATION-{args.recorded_on}"
    if batch_id not in {t.trial_id for t in read(POOL)}:
        register(POOL, Trial(
            trial_id=batch_id, date=args.recorded_on,
            trial_type=TrialType.HELD_OUT_BATCH,
            basis=("the calibration run the spec's "
                   "calibration_run_before_spawner step requires: the full "
                   "judge over the already-measured strategies. Registered "
                   "before any verdict was computed."),
            held_out_batch_id=batch_id))

    # The clustered effective count over the CURRENT pool, computed once for
    # the batch — R-CL-23's denominator. Trial return series for clustering
    # come from the per-strategy holdout slices collected below, so the count
    # reflects the strategies actually judged.
    rows = []
    series_for_clustering = {}
    skipped = []

    entries = list(_entries())
    if args.limit:
        entries = entries[:args.limit]

    for sid, family, tickers in entries:
        if family not in rs.GRIDS or family not in rs.SINGLE:
            skipped.append((sid, family, "no per-asset rule implementation "
                           "(cross-sectional or data-dependent family)"))
            continue
        grid, candidate = rs.GRIDS[family]
        try:
            per = rs.series_for(prices, tickers)
        except Exception as exc:
            skipped.append((sid, family, f"price panel: {exc}"))
            continue
        full = _returns_for(per, tickers, family, candidate)
        if len(full) < 400:
            skipped.append((sid, family,
                            f"{len(full)} dated returns — too short to "
                            "reserve a holdout worth judging"))
            continue

        dated = sorted(full.items())
        dev_n = int(len(dated) * 0.75)      # §46.9's 25%, per walk_forward_score
        dev = [v for _, v in dated[:dev_n]]
        held = [v for _, v in dated[dev_n:]]
        held_dates = [d for d, _ in dated[dev_n:]]
        if len(held) < 150:
            skipped.append((sid, family, f"holdout slice only {len(held)} bars"))
            continue
        series_for_clustering[sid] = dict(zip(held_dates, held))
        rows.append((sid, family, tickers, grid, candidate, per, dev, held,
                     dict(zip(held_dates, held))))

    clustered = cluster_trials(series_for_clustering) if (
        len(series_for_clustering) >= 2) else None
    effective_n = clustered.effective_trials if clustered else max(
        len(series_for_clustering), 1)

    # Sharpe variance across the judged pool, measured not defaulted.
    pool_sharpes = []
    for r in rows:
        held = r[7]
        m = sum(held) / len(held)
        var = sum((x - m) ** 2 for x in held) / (len(held) - 1)
        if var > 0:
            pool_sharpes.append(m / math.sqrt(var))
    if len(pool_sharpes) >= 2:
        ms = sum(pool_sharpes) / len(pool_sharpes)
        trial_sr_variance = sum((s - ms) ** 2 for s in pool_sharpes) / (
            len(pool_sharpes) - 1)
    else:
        trial_sr_variance = 0.0

    OUT.parent.mkdir(parents=True, exist_ok=True)
    verdict_counts = {}
    with OUT.open("w", encoding="utf-8") as fh:
        for sid, family, tickers, grid, candidate, per, dev, held, held_map in rows:
            record = {
                "kind": "CALIBRATION", "batch_id": batch_id,
                "recorded_on": args.recorded_on, "strategy_id": sid,
                "family": family, "universe": "/".join(tickers),
                "holdout_is_lab_unseen": False,
                "effective_trials": effective_n,
                "clustering_method": clustered.method if clustered else None,
            }
            # g1 — the doors this run can honestly evaluate.
            plateau_passed, plateau_reason = None, ""
            try:
                pv = plateau_eval(grid, candidate, _grid_scores(per, tickers, family, grid))
                plateau_passed, plateau_reason = pv.passed, pv.reason or (
                    f"{pv.axis_count} axes over {pv.parameter_count} params")
            except ParameterPlateauMisuse as exc:
                plateau_reason = str(exc)

            dd_reason, dd_limit, p95 = "", None, None
            try:
                risk = path_risk(dev, seed=SEED)
                p95 = risk.maxdd_p95
                dd_limit = calculate(dev, bootstrap_p95=p95).binding_loss
            except (DrawdownLimitMisuse, Exception) as exc:
                dd_reason = f"{type(exc).__name__}: {exc}"

            mintrl = None
            mintrl_reason = ""
            try:
                from adaptive_apex.research.deflated_sharpe import (
                    minimum_track_record_length)
                m = sum(held) / len(held)
                var = sum((x - m) ** 2 for x in held) / (len(held) - 1)
                sr = m / math.sqrt(var) if var > 0 else 0.0
                mintrl = minimum_track_record_length(
                    sharpe=sr, threshold=0.0, skewness=0.0, kurtosis=3.0)
            except Exception as exc:
                mintrl_reason = str(exc)

            g1 = assemble(
                observations=len(held), min_track_record=mintrl,
                mintrl_reason=mintrl_reason,
                plateau_passed=plateau_passed, plateau_reason=plateau_reason,
                median_lag_bars=None, median_hold_bars=None,
                lag_reason=("no per-strategy filtered/smoothed label run; an "
                            "estimator config would be a counted trial, "
                            "deliberately not spent in calibration"),
                resampled_p95_drawdown=p95, drawdown_limit=dd_limit,
                drawdown_reason=dd_reason,
                cost_sr_per_year=None, family_cost_ceiling=None,
                cost_reason=("CostScheduleAbsent for every instrument in this "
                             "universe; family ceilings unmeasured (open "
                             "item #36); no ceiling invented"),
                kc1_pass=None, kc1_ratio=None, kc2_pass=None, kc2_ratio=None,
                kc3_pass=None,
                kc_reason=("not recomputed in calibration: the standing KC "
                           "verdicts in post_test.jsonl remain the record"))

            g2 = g3 = None
            try:
                g2 = compute(held, effective_trials=effective_n,
                             trial_sr_variance=trial_sr_variance)
            except CreationScoreMisuse as exc:
                record["g2_refusal"] = str(exc)
            dev_m = sum(dev) / len(dev)
            held_m = sum(held) / len(held)
            g3 = g3_predicted_retention(in_sample_score=dev_m,
                                        out_of_sample_score=held_m)
            book = [(other, series_for_clustering[other], 1.0)
                    for other in series_for_clustering if other != sid]
            # item 14 S2 (addendum 308): the calibration book is the other
            # calibration series (as before); when there are none, the
            # ESTATE's held book stands in rather than an empty tuple.
            if not book:
                from adaptive_apex.research.held_book import load_held_book
                book, _hb_report = load_held_book(REPO)
            g4 = g4_correlation_to_book(held_map, held_book=book)

            verdict = None
            if g2 is not None:
                from adaptive_apex.research.held_book import fade_rate_for
                _fr, _fw = fade_rate_for(family, [])
                verdict = judge(g1=g1, g2=g2, g3=g3, g4=g4,
                                g5=G5Annotation(edge_class=family,
                                                historical_fade_rate=_fr,
                                                note=_fw))
            state = verdict.state.value if verdict else "CANNOT_EVALUATE"
            verdict_counts[state] = verdict_counts.get(state, 0) + 1
            record.update({
                "g1_state": g1.state.value,
                "g1_doors": {d.name: d.state.value for d in g1.doors},
                "g2_creation_score": g2.deflated_sharpe if g2 else None,
                "g2_haircut_sharpe": g2.haircut_sharpe if g2 else None,
                "g2_sharpe": g2.sharpe if g2 else None,
                "g3_predicted_retention": g3.predicted_retention,
                "g3_in_sample": g3_persisted_fields(g3)["g3_in_sample"],
                "g3_out_of_sample": g3_persisted_fields(g3)["g3_out_of_sample"],
                # F02 / CL-396 (2026-10-26): ~~"g4_shrunk_pairs":
                # g4.shrunk_pairs~~ named a field the record lost when
                # R-CL-25 removed the shrink (2026-09-03), so this line
                # raised AttributeError on the first judged cell. The one
                # shape `judge.g4_persisted_fields` defines replaces it.
                **g4_persisted_fields(g4),
                "judgement": state,
                "judgement_reason": verdict.reason if verdict else
                record.get("g2_refusal", ""),
                "note": ("CALIBRATION: no status is minted; a survivor is a "
                         "re-spawn candidate under a new id (R-CL-20)"),
            })
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"calibration run {batch_id}")
    print(f"  judged   {len(rows)}")
    print(f"  skipped  {len(skipped)}")
    print(f"  effective trials (clustered): {effective_n}"
          + (f" by {clustered.method}, {clustered.nominal_trials} nominal"
             if clustered else ""))
    print(f"  trial SR variance: {trial_sr_variance:.6f}")
    print(f"  verdicts: {verdict_counts}")
    print(f"  KC4 pool now: {count(POOL)} trials")
    print(f"  output: {OUT.relative_to(REPO)}")
    if skipped:
        print("  skip reasons (first 12):")
        for sid, fam, why in skipped[:12]:
            print(f"    {sid:<8} {fam:<18} {why}")


if __name__ == "__main__":
    main()
