"""The cost-sensitivity counterfactual as a STANDING WEEKLY MEASUREMENT —
build order line 12 (item 10), 2026-09-19. Library: research/cost_
sensitivity.py; runner: scripts/counterfactual_cost_rejudge.py (its
gates, its judge, its scratch pools — nothing here re-judges anything).

One run:
  1. digest data/trials/kc4_pool.jsonl (before);
  2. the TOLL leg for every class — exact, from bg_progress;
  3. the JUDGED leg for crypto — a SEEDED sample per ruled grid point,
     sized from MEASURED throughput inside --budget-seconds (the rt33_full
     run: 1,240 judged in 10,656 s on 32 workers); skipped by --dry-run;
  4. ONE summary: artifacts/counterfactual/<run_on>/summary.json, and the
     latest copy at data/health/cost_sensitivity_latest.json for the
     nightly line — a new L key is a CR (item 10's text), so artifact +
     health file only until one is signed;
  5. digest the pool (after) — a changed digest is exit 2 and a RED
     summary, never silence.

Cadence: boundary (H16's pattern) — weekly; under daemon_manager as the
`cost_sensitivity` loop with --continuous --interval-seconds 604800.
Clock reads in continuous mode are orchestration (which run day to
stamp), never a decision input; --run-on is threaded through everything.

Usage:
  python scripts/cost_sensitivity_weekly.py --run-on 2026-09-19 --dry-run
  python scripts/cost_sensitivity_weekly.py --run-on 2026-09-19 --budget-seconds 7200 --workers 8
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.research import cost_sensitivity as cs          # noqa: E402

POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
PROGRESS = REPO / "data" / "loop_state" / "bg_progress.jsonl"
LATEST = REPO / "data" / "health" / "cost_sensitivity_latest.json"
THROUGHPUT_REF = REPO / "artifacts" / "counterfactual" / "rt33_full" / "summary.json"
#: Weekly compute budget for the judged leg. CHOSEN A PRIORI, UNRULED:
#: two hours — the toll leg is instant, and at measured throughput this
#: buys ~80 judged cells per grid point on 8 workers; the summary says
#: which points that leaves CENSORED.
DEFAULT_BUDGET_S = 2 * 3600
SAMPLE_SEED = 20260916


def registry_round_trips(run_on: str) -> dict:
    """Per-class registry round trips as of the run day, through the ONE
    resolver (testing/cost_dial). Crypto: BTC-USD at Kraken. fx: the
    median of the registered crosses (each has its own; one class figure
    is needed to ladder from — median, stated). equity: ISUS at IBKR, the
    only registered equity-class schedule (an ETF; stated)."""
    from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial
    out, basis = {}, {}
    def _d(inst):
        d = resolve_cost_dial(instrument=inst, on=run_on, notional_usd=1000.0)
        return d.dial_bps if isinstance(d, CostDial) else None
    out["crypto"] = _d("BTC-USD.CC")
    basis["crypto"] = "BTC-USD/kraken schedule as of the run day (cost_dial)"
    fx = [v for v in (_d("CHFSGD.FOREX"), _d("CHFZAR.FOREX"), _d("MXNZAR.FOREX")) if v is not None]
    out["fx"] = sorted(fx)[len(fx) // 2] if fx else None
    basis["fx"] = "median of the three registered fx-cross round trips (cost_dial)"
    out["equity"] = _d("ISUS")
    basis["equity"] = "ISUS/ibkr interim — the only registered equity-class schedule (an ETF)"
    return {"by_class": out, "basis": basis}


def measured_throughput(workers: int) -> dict:
    """Judged cells per second at `workers`, from the newest recorded full
    run. A priori fallback labelled as such."""
    if THROUGHPUT_REF.exists():
        s = json.loads(THROUGHPUT_REF.read_text(encoding="utf-8"))
        j = int((s.get("tally") or {}).get("judged") or 0)
        el = float(s.get("elapsed_s") or 0)
        w = int(s.get("workers") or 1)
        if j and el:
            per_worker = j / el / w
            return {"judged_per_s": per_worker * workers,
                    "basis": f"measured: {j} judged in {el} s on {w} workers "
                             f"({THROUGHPUT_REF.relative_to(REPO)}), scaled to {workers}"}
    return {"judged_per_s": 0.0036 * workers,
            "basis": "a priori 0.0036 judged/s/worker (no recorded full run), UNRULED"}


def run_once(*, run_on: str, budget_s: float, workers: int, dry_run: bool,
             sample_seed: int, rejudge=None) -> dict:
    # CL-88: the pool's complete-line prefix is marked before; after, the
    # witness proves it intact and attributes every row appended meanwhile.
    from adaptive_apex.research import pool_witness as pw
    pool_before = pw.mark(POOL)
    sha_before = pool_before.prefix_sha256 if pool_before.exists else None
    isolations = []
    with PROGRESS.open(encoding="utf-8") as fh:
        fold = cs.fold_toll_rows(fh)
    # Judged cells (they cleared the toll and leave no toll row), keyed
    # with the cost the loop priced their class at; and the loop's OWN
    # judged pass rate as the censoring reference (derived from data).
    cleared_at = {c: (cs.dominant_loop_cost(p) or 0.0)
                  for c, p in fold["loop_priced_at_bps"].items()}
    lines = []
    n_pass = n_fail = 0
    for name in ("bg_failures.jsonl", "bg_passes.jsonl"):
        p = PROGRESS.parent / name
        if p.exists():
            rows = [l for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
            lines.extend(rows)
            if name.startswith("bg_passes"):
                n_pass = len(rows)
            else:
                n_fail = len(rows)
    judged_fold = cs.fold_judged_rows(lines, cleared_at_by_class=cleared_at)
    ref_rate = (n_pass / (n_pass + n_fail)) if (n_pass + n_fail) else None
    ref_basis = (f"the loop's own judged pass rate: {n_pass} passes / "
                 f"{n_pass + n_fail} judged (bg_passes + bg_failures), derived")
    reg = registry_round_trips(run_on)
    grid = cs.class_grid("crypto", reg["by_class"].get("crypto"))["grid_bps"]
    sample = {"seed": sample_seed, "budget_s": budget_s, "workers": workers,
              "dry_run": dry_run, "points": []}
    if not dry_run:
        tp = measured_throughput(workers)
        per_point = int(budget_s * tp["judged_per_s"] / max(1, len(grid)))
        sample["throughput"] = tp
        sample["cells_per_point"] = per_point
        rj = rejudge
        if rj is None:
            from counterfactual_cost_rejudge import rejudge as rj
        t0 = time.time()
        if per_point < 1:
            # A limit of 0 would be read by the runner as "no limit" and
            # re-judge the FULL population — the opposite of a budget.
            sample["skipped"] = (f"budget {budget_s}s buys < 1 judged cell per "
                                 f"grid point at {tp['judged_per_s']:.4f} judged/s; "
                                 "judged leg not run")
            grid = []
        for cost in grid:
            if time.time() - t0 > budget_s:
                sample["points"].append({"cost_rt_bps": cost, "skipped": "budget exhausted"})
                continue
            s = rj(float(cost), f"{run_on}/rt{int(cost)}", per_point, run_on, workers,
                   sample_seed)
            isolations.append(s.get("isolation"))
            # CL-232 (F66 second fold): the re-judge publishes its record
            # whole or leaves an EARLIER run's whole. The judged leg below
            # reads the record folder, so a point whose record was not this
            # run's says so here, instead of this run's counts sitting beside
            # an earlier run's rows.
            sample["points"].append({"cost_rt_bps": cost, "judged": s["tally"].get("judged"),
                                     "final_pass": s["tally"].get("final_pass"),
                                     "elapsed_s": s.get("elapsed_s"),
                                     "record": (s.get("record") or {}).get("status")})
    judged = cs.read_judged_artifacts(REPO, run_on=run_on)
    sha_after = cs.sha256_of(POOL)
    if isolations:
        # every re-judge call must carry a proof, and every proof must hold;
        # a call that returned none (an older runner) is not a proof
        isolation = {"points": len(isolations),
                     "workers": sum(int((i or {}).get("workers") or 0) for i in isolations),
                     "proven": all(bool((i or {}).get("proven")) for i in isolations),
                     "unproven_points": sum(1 for i in isolations if not (i or {}).get("proven"))}
    else:
        isolation = {"points": 0, "workers": 0, "proven": True,
                     "basis": "no re-judge ran (dry run, or the budget bought no cell); "
                              "this process only reads the pool"}
    witness = pw.witness(POOL, pool_before, isolation=isolation)
    summary = cs.summarise(run_on=run_on, fold=fold, registry_rt_by_class=reg["by_class"],
                           judged_by_cost=judged, toll_multiple=cs.DEFAULT_TOLL_MULTIPLE,
                           pool_sha_before=sha_before, pool_sha_after=sha_after,
                           sample=sample, judged_fold=judged_fold,
                           reference_pass_rate=ref_rate, reference_basis=ref_basis,
                           pool_witness=witness)
    summary["registry_basis"] = reg["basis"]
    from adaptive_apex.governance.live_root import release_id_here
    summary["release"] = release_id_here()  # CL-244, addendum 717 ruling 1: every record row carries the release id
    # CL-232 (F66 second fold, 2026-10-14): the dated summary is a RECORD in
    # the same append-only folder. It was written in place on every run, so
    # a second run of one day (a restart, a retry) rewrote a committed one.
    # A differing run now goes to scratch and the first record stands; the
    # latest copy below is the live store and is still replaced.
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(summary, indent=1),
                             REPO / "artifacts" / "counterfactual" / run_on / "summary.json")
    LATEST.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(LATEST, json.dumps(summary, indent=1), encoding="utf-8")
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--budget-seconds", type=float, default=DEFAULT_BUDGET_S)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--dry-run", action="store_true", help="toll leg only; no re-judge")
    ap.add_argument("--sample-seed", type=int, default=SAMPLE_SEED)
    ap.add_argument("--continuous", action="store_true")
    ap.add_argument("--interval-seconds", type=int, default=7 * 24 * 3600)
    a = ap.parse_args(argv)
    run_on = a.run_on
    while True:
        s = run_once(run_on=run_on, budget_s=a.budget_seconds, workers=a.workers,
                     dry_run=a.dry_run, sample_seed=a.sample_seed)
        print(cs.one_line(s), flush=True)
        if not s["kc4_pool"]["untouched"]:
            print("RED: kc4_pool.jsonl digest changed during the run", flush=True)
            return 2
        if not a.continuous:
            return 0
        time.sleep(a.interval_seconds)
        import datetime as _dt                       # orchestration only
        run_on = _dt.date.today().isoformat()


if __name__ == "__main__":
    raise SystemExit(main())
