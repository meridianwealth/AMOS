"""List, and run, the re-runs CL-520 owes: every judged row priced on a delay
that a measured or derived figure has superseded, by kind.

    py -3.14 scripts/run_bound_rejudge.py --list [--root PATH]
    py -3.14 scripts/run_bound_rejudge.py --run --as-of DATE [--limit N]

F153 / CL-520 (RULED, notes under addenda 1148 and 1155). The selection is
`adaptive_apex/research/rejudge_bound.py`'s; `--list` reads the live stores
(`data/loop_state/bg_passes.jsonl`, `bg_failures.jsonl`, the execution-delay
record and the bar loop's tick store) and judges NOTHING.

`--run` re-judges each target ONCE, as F70's counted pre-sample re-judgement
does (`scripts/run_presample_rejudge.py`), with three differences, each the
ruling's:

1. **The SAME consumed window.** The instrument is prepared by the loop's own
   `prepare_instrument`, then cut to the bars the original row consumed, and
   the cut is hashed by F29's own `fingerprint_rows`; a digest that does not
   reproduce the original's is REFUSED by name (RESTATED) and recorded, never
   judged on other bytes.
2. **ONLY the delay changes.** The cost is the original row's charged cost
   (its `cost.round_trip_bps`), the candidate the family's convention, the
   judged object the station, the shape and origin the original's own spawn
   record, the F28 capture the original's (gross capture on the same dev
   window is the same number). The fill plan is the loop's own
   `_judge_fill_plan`, which now reads the measured delay or the derived
   bound. A point object is REFUSED: its pilot-measured trip rate is not
   recorded, and every row the loop judges since addendum 814 is a station.
3. **The discipline is `BOUND_REJUDGE`**, so 642's clamp holds: a FAIL of
   record stays FAILED whatever the judge computes, and a PASS of record may
   be taken away. The re-run is spawned in the LIVE pool before the judge
   reads the holdout, so it is counted.

Its outcomes, by `rejudge_bound.outcome`, are one row each on
`data/loop_state/bg_rejudge_bound.jsonl` (the forward judge turns a RETIRE
into the stage record's one retire event), the re-run's judged row on the
failures or passes ledger as the judge wrote it, and, for a failed cell whose
re-run COMPUTED a pass, one T1 admission record
(`adaptive_apex/testing/reentry.py`), which T1's intake verifies against the
ledgers before it admits anything.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.research import rejudge_bound as rb  # noqa: E402


def _jsonl(p: Path) -> list:
    """A row store through the estate's one crash-tolerant reader (CL-544)."""
    from adaptive_apex.governance import jsonl_rows
    return jsonl_rows.rows(p)


def listing(root: Path, as_of=None) -> dict:
    ls = root / "data" / "loop_state"
    # F235 / CL-869: derived from the order journal at this read, never the
    # hand-run snapshot; `as_of` None dates it by the journal's newest stamp
    from adaptive_apex.runtime import execution_delay as _ed
    rec = _ed.reading(root / "data" / "live", as_of=as_of)
    figures = {}

    def fig(v):
        if v not in figures:
            figures[v] = rb.figure_now(v, rec, root)
        return figures[v]
    done = {r.get("key") for r in _jsonl(root.joinpath(*rb.STORE))}
    passes, failures = _jsonl(ls / "bg_passes.jsonl"), _jsonl(ls / "bg_failures.jsonl")
    from adaptive_apex.research import fill_convention as fc
    bound_priced = {
        "passes": sum(1 for r in passes if fc.priced_under_bound(r)),
        "failures_a_priori": sum(1 for r in failures if fc.priced_under_bound(r)
                                 and rb.basis_kind(rb._plan(r).get("latency_basis")) == rb.A_PRIORI)}
    t = rb.targets(passes, failures, fig, done=done)
    return {"targets": t, "bound_priced": bound_priced,
            "figures": {v: {"seconds": f.seconds, "kind": f.kind, "n": f.n,
                            "basis": f.basis[:200]} for v, f in figures.items()}}


#: Refusals that no later run can cure: recorded with the target's key, so
#: the same figure never re-asks. A refusal not listed here (the instrument
#: could not be prepared today) is reported and NOT recorded, so it is asked
#: again on the next run.
PERMANENT = ("RESTATED", "POINT_OBJECT", "NO_VERDICT_OF_RECORD", "NO_ORIGINAL_ROW",
             "NO_SPAWN_RECORD")
SUFFIX = "-RB"


def _cell_rows(passes, failures, inst, family, interval):
    return [r for r in list(passes) + list(failures)
            if (r.get("instrument"), r.get("family"), r.get("interval"))
            == (inst, family, interval)]


def _first(rows, sid):
    return next((r for r in rows if str(r.get("strategy_id")) == str(sid)), None)


def same_window(series, original_row):
    """(the series cut to the original's consumed bars, None) or (None, why)."""
    from adaptive_apex.series.fingerprint import fingerprint_rows
    c = ((original_row.get("data") or {}).get("consumed") or {})
    first, bars, want = c.get("first"), c.get("bars"), c.get("digest")
    if not (first and bars and want):
        return None, "the original row records no consumed identity (F29)"
    i0 = next((i for i, row in enumerate(series) if str(row[0])[:10] == str(first)), None)
    if i0 is None:
        return None, f"the series no longer holds the original's first day {first}"
    cut = list(series[i0:i0 + int(bars)])
    got = fingerprint_rows(cut).compact()["digest"] if len(cut) == int(bars) else None
    if got != want:
        return None, (f"the bars from {first} no longer reproduce the consumed digest "
                      f"{want} (read {got}, {len(cut)} of {bars} bars): the vendor "
                      "restated or the series respanned")
    return cut, None


_SHAPE = re.compile(r"spawned from shape '([^']+)'")
_ORIGIN = re.compile(r"origin ([a-z][a-z-]*):")


def spawn_identity(pool_path, sid):
    """(shape, origin) from the original's own REGISTERED episode row, or None."""
    from adaptive_apex.research.trial_registry import read as read_pool
    for t in read_pool(pool_path):
        if t.trial_id == sid:
            sm, om = _SHAPE.search(t.basis or ""), _ORIGIN.search(t.basis or "")
            return (sm.group(1), om.group(1)) if sm and om else None
    return None


def _station_one_shim(lb, prj):
    """F70's shim (`run_presample_rejudge._shim_gate`), returned so the caller
    assigns it in its own text. One shim, not a copy."""
    prj._shim_gate(lb)
    return lb._cg


def run(as_of: str, *, root=None, limit: int = 0, lb=None, universe=None,
        targets=None, pool=None) -> list:
    """Re-judge each owed target once. Every keyword exists so the gate and
    the tests drive the SAME path against scratch stores; production passes
    none but `as_of`."""
    import tempfile
    if str(ROOT / "scripts") not in sys.path:
        sys.path.insert(0, str(ROOT / "scripts"))
    if lb is None:
        import loop_background as lb                      # noqa: F811
    import run_presample_rejudge as prj
    from adaptive_apex.governance.locked_append import append_line
    from adaptive_apex.research import holdout_discipline as hd
    from adaptive_apex.research.loop_sandbox import redirect_loop_paths
    from adaptive_apex.research.trial_registry import read as read_pool
    from adaptive_apex.testing import reentry as re_

    root = Path(root or ROOT)
    ls = root / "data" / "loop_state"
    passes, failures = _jsonl(ls / "bg_passes.jsonl"), _jsonl(ls / "bg_failures.jsonl")
    if targets is None:
        targets = listing(root)["targets"]
    live_pool = str(pool or lb.POOL)
    scratch = Path(tempfile.mkdtemp(prefix="cl520_rerun_"))
    redirect_loop_paths(lb, scratch)
    lb.POOL = live_pool                                    # COUNTED: the live pool
    lb.mark = lambda *a, **k: None
    # Station 1 SHIMMED (CL-215; the census in tests/test_f22_station_one_hermetic.py):
    # F70's one fail-closed shim, assigned here so no park row reaches a live store.
    lb._cg = _station_one_shim(lb, prj)
    universe = universe if universe is not None else prj._universe()
    pool_ids = {t.trial_id for t in read_pool(live_pool)}
    store = root.joinpath(*rb.STORE)
    adm_store = root.joinpath(*re_.STORE)
    out = []

    def record(t, outcome, extra):
        row = {"key": t["key"], "kind": t["kind"], "strategy_id": t["strategy_id"],
               "instrument": t["instrument"], "interval": t["interval"],
               "family": t["family"], "run_on": as_of, "ruling": rb.RULING,
               "version": rb.VERSION, "outcome": outcome,
               "before": t["before"], "figure": t["figure"], **extra}
        append_line(str(store), json.dumps(row, ensure_ascii=False, default=str))

    for t in targets:
        if limit and sum(1 for o in out if o["outcome"] != "REFUSED") >= limit:
            break
        sym, family, iv = t["instrument"], t["family"], t.get("interval") or "1d"
        orig = _first(failures if t["kind"] == rb.REENTRY else passes, t["strategy_id"])

        def refuse(code, why, permanent=True):
            if permanent and code in PERMANENT:
                record(t, "REFUSED", {"refusal": code, "why": why})
            out.append({"key": t["key"], "strategy_id": t["strategy_id"],
                        "kind": t["kind"], "outcome": "REFUSED", "refusal": code,
                        "why": why})

        if orig is None:
            refuse("NO_ORIGINAL_ROW", "the targeted row is not on its ledger")
            continue
        obj = orig.get("judged_object")
        if not (isinstance(obj, dict) and obj.get("kind") == "station"):
            refuse("POINT_OBJECT", "a point object's pilot-measured trip rate is not "
                                   "recorded, so its judgement cannot be reproduced")
            continue
        ident = spawn_identity(live_pool, t["strategy_id"])
        if ident is None:
            refuse("NO_SPAWN_RECORD", "the original's spawn record does not name its "
                                      "shape and origin in the pool")
            continue
        cell_rows = _cell_rows(passes, failures, sym, family, iv)
        dec = hd.bound_rejudge_decision(
            hd.read_prior(cell_rows), of_strategy=t["strategy_id"], kind=t["kind"],
            figure_basis=str(t["figure"].get("basis") or ""))
        if not dec.may_judge:
            refuse("NO_VERDICT_OF_RECORD", dec.reason)
            continue
        cost_rec = orig.get("cost") or {}
        # the EXACT float the judge charged: the station record carries it;
        # `round_trip_bps` is rounded to two places, and rebuilding the cost
        # from it moved `cost_speed_limit` in its last digit (gate I2, trial 1)
        cost = float(((orig.get("judged_object") or {}).get("cost"))
                     or float(cost_rec.get("round_trip_bps") or 0.0) / 1e4)
        if cost <= 0:
            refuse("NO_COST", "the original row records no charged cost", permanent=False)
            continue
        cls, spec = universe.get(sym, (None, None))
        if spec is None:
            refuse("NOT_IN_UNIVERSE", "not in the universe today", permanent=False)
            continue
        cell = lb.prepare_instrument(dict(spec, _iv=iv), cls=cls, args=prj._Args(),
                                     run_on=as_of, hunt_ivs={})
        if cell is None:
            refuse("NOT_PREPARED", "prepare_instrument refused the instrument today",
                   permanent=False)
            continue
        series, why = same_window(list(cell.series), orig)
        if series is None:
            refuse("RESTATED", why)
            continue
        labels = lb.filtered_labels([{"ts": d, "close": p} for d, p in series])
        # F17 / CL-1624, CL-1625: the version in force on the day the judge sweeps (`as_of`),
        # with the cell's scope, so the candidate is always in the judge's own grid
        candidate = lb.spawn_candidate(family, sym, iv, as_of)
        sid, n = t["strategy_id"] + SUFFIX, 2
        while sid in pool_ids:
            sid, n = f"{t['strategy_id']}{SUFFIX}{n}", n + 1
        strategy = lb.spawn(
            live_pool, strategy_id=sid, spawned_on=as_of, shape=ident[0],
            convention_cutoff="2026-08-25", instrument=sym, bar_size=iv,
            # F05 / CL-80: derived, never lifted from the original's pre-L07 record
            origin=__import__("adaptive_apex.research.spawn", fromlist=["origin_for"]
                              ).origin_for(ident[0], family),
            origin_reference=(f"CL-520 {t['kind']} re-run of {t['strategy_id']} on "
                              "its consumed window, only the delay changed ("
                              + str(t["figure"].get("basis"))[:120] + ")"),
            mechanism_stated=True, e_fields={**lb.E_COMMON, **lb.e_fields_for(family, candidate)},
            route=str(orig.get("route") or "sweep"), family=family)
        pool_ids.add(strategy.strategy_id)
        plan = lb._judge_fill_plan(sym, series, iv, as_of)
        try:
            xr = lb.cross_rule_pool(run_on=as_of, sym=sym, interval=iv,
                                    data_date=str(series[-1][0])[:10], series=series,
                                    labels=labels, cost=cost, family=family,
                                    fill_plan=plan)
        except Exception as exc:                                  # noqa: BLE001
            from adaptive_apex.research import cross_rule_door as _xrd0
            xr = _xrd0.PoolUnavailable(f"{type(exc).__name__}: {str(exc)[:300]}")
        # F240 / CL-895: `trips=None`. Under `judged_object="station"` the
        # judge reads the station's own turnover (`round_trips_per_bar`), and
        # under any other object it measures the candidate's completed round
        # trips over its development span; ~~`lb.TURNOVER.get(family,
        # 0.02)`~~ (a flips table) was overridden here, so no verdict moves,
        # and no later change of the judged object can read flips as trips.
        final, row = lb.judge_survivor(
            strategy.strategy_id, family, sym, series, labels, cost,
            None, candidate, as_of, pool_ids,
            f"CL-520 {t['kind']} re-run of {t['strategy_id']}", interval=iv,
            cross_rule=xr, bars_per_year=lb.BARS_PER_YEAR[iv],
            capture_per_trip_bps=(orig.get("f28") or {}).get("cost_dial_bps"),
            cost_basis=cost_rec.get("basis"), prior_judgements=dec.reads_before,
            prior_rows=cell_rows, discipline=dec, judged_object="station",
            fill_plan=plan)
        row["cost"] = dict(cost_rec)
        row["route"] = strategy.route
        row["bound_rejudge"] = {"of": t["strategy_id"], "kind": t["kind"],
                                "key": t["key"], "rule": rb.RULING,
                                "cost": "the original's charged cost, unchanged"}
        led = ls / ("bg_passes.jsonl" if final else "bg_failures.jsonl")
        append_line(str(led), json.dumps(row, ensure_ascii=False))
        computed = bool(hd.computed_final(row))
        res = rb.outcome(t["kind"], computed)
        rp = rb._plan(row)
        record(t, res, {"rejudged_as": strategy.strategy_id, "final_pass": bool(final),
                        "computed_pass": computed,
                        "after": {"latency_s": rp.get("latency_s"),
                                  "latency_basis": str(rp.get("latency_basis") or "")[:300]},
                        "doors": row.get("g1_doors"), "kc4_pass": row.get("kc4_pass")})
        if res == rb.REENTER_T1:
            adm = re_.admission_record(rerun_row=row, original_row=orig, key=t["key"],
                                       run_on=as_of, figure=t["figure"])
            append_line(str(adm_store), json.dumps(adm, ensure_ascii=False, default=str))
        out.append({"key": t["key"], "strategy_id": t["strategy_id"], "kind": t["kind"],
                    "outcome": res, "rejudged_as": strategy.strategy_id,
                    "final_pass": bool(final), "computed_pass": computed})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--list", action="store_true")
    g.add_argument("--run", action="store_true")
    ap.add_argument("--as-of", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--root", default=None)
    a = ap.parse_args(argv)
    root = Path(a.root) if a.root else ROOT
    if a.run:
        if not a.as_of:
            ap.error("--run needs --as-of (the re-run's trial date; no clock is read)")
        res = run(a.as_of, root=root, limit=a.limit)
        print(json.dumps({"ran": len(res), "results": res}, indent=1, default=str))
        return 0
    out = listing(root)
    print(json.dumps({"owed": len(out["targets"]), **out}, indent=1, default=str)[:20000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
