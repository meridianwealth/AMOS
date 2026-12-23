"""List, and run, the one counted re-check each live LEGACY single-rule pass
owes at its first tradable price.

    py -3.14 scripts/run_convention_recheck.py --list [--root PATH]
    py -3.14 scripts/run_convention_recheck.py --run --as-of DATE [--limit N] [--only SID ...]

F03 / CL-814, R-CL814-1 RULED (A) (ledger note fbdf37fe under addendum 1348;
reader form 6fa7cedd). The selection and the T2 wait are
`adaptive_apex/research/convention_recheck.py`; `--list` judges NOTHING.

`--run` re-checks each owed pass ONCE, on the CL-520 runner's shape
(`scripts/run_bound_rejudge.py`): sandboxed loop paths, the counted spawn in
the LIVE KC4 pool before the judge reads the holdout, F70's station-one shim.
It differs in what the legacy records allow, PROVISIONAL R-CL814-2 (self-
resolved, A2, 2026-11-19; carried to the assistant with its break-test):

* **The legacy rows carry no consumed identity (F29), no charged cost, no
  judged object and no f28.** Measured on the live `bg_passes.jsonl`, all 13
  rows in scope. The judge is therefore the loop's own `judge_survivor` in
  its LEGACY configuration: the CANDIDATE object (the grid point the loop
  judged until 2026-10-20), the strategy's params FROZEN at T0
  (`data/tester/t0_frozen.jsonl`, never re-fitted), no walk-forward refit
  (`fold_select=None`, the holdout alone, as before CL-697), cost as a rate
  (`order_charge=None`), on the series and the registry cost as prepared
  today.
* **Two confounds remain, and both lean toward FAIL:** today's cost
  (registry figures moved since August and September) and today's KC4 pool
  (larger). A re-check that fails for either is a FALSE HOLD, never a false
  pass, because the re-check can only hold (the ruling's hold-only half).
* **The fill plan is fixed in code before the look:** the venue plan when it
  prices the REAL fill (the close plus a MEASURED delay); otherwise the worst
  of the executable conventions the series can price (the next close, and
  the venue plan's own), by holdout bar Sharpe with the frozen params
  (`convention_recheck.worst_convention`).
* **Counted:** the re-check is spawned in the live pool (`-CR` suffix) as the
  row's second look, as R-CL520-1 (3) counts its re-check. The decision is
  `BOUND_REJUDGE`'s kind (a counted later read of the same holdout).
* **The judged row is kept OFF the creation ledgers**, carried whole on this
  store's row: a computed pass on `bg_passes.jsonl` would read as a new
  creation pass to every reader that counts them, and the ruling adds none.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.research import convention_recheck as cr  # noqa: E402
from adaptive_apex.research import fill_convention as fc  # noqa: E402

#: Refusals no later run cures on the same bytes: recorded, so the pass waits
#: naming why. Any other refusal is reported and NOT recorded (asked again).
PERMANENT = ("NO_FROZEN_PARAMS", "NO_RULE", "NO_PASS_ROW", "TOO_SHORT",
             "NO_SPAWN_RECORD")
HOLDOUT_SHARE = 0.75


def frozen_params(root: Path) -> dict:
    """strategy_id -> its params as frozen at T0 (the first row wins)."""
    out = {}
    for r in cr._jsonl(root / "data" / "tester" / "t0_frozen.jsonl"):
        sid = str(r.get("strategy_id") or "")
        if sid and sid not in out and isinstance(r.get("params"), dict):
            out[sid] = dict(r["params"])
    return out


def listing(root: Path) -> dict:
    owed = cr.owed_at(root)
    return {"owed": owed, "store": "/".join(cr.STORE),
            "rechecks_on_store": len(cr.rechecks_at(root))}


def holdout_from(series, warmup: int) -> str:
    """The holdout's first date, as CL-476's live leg split it."""
    return series[warmup + int((len(series) - warmup) * HOLDOUT_SHARE)][0]


def readings(series, rule, params, plans: dict, cost: float, warmup: int,
             hold_from: str) -> dict:
    """convention -> holdout bar Sharpe under that plan, frozen params."""
    pos = fc.positions_for(rule, series, params, warmup)
    out = {}
    for conv, plan in plans.items():
        xs = [x for d, x in fc.executable_returns(series, pos, plan, cost, warmup)
              if d >= hold_from and x is not None]
        out[conv] = fc.bar_sharpe(xs) if len(xs) > 1 else None
    return out


def choose_plan(lb, sym, series, iv, as_of, rule, params, cost, warmup):
    """(plan, convention, why, real_fill_priced, readings) fixed BEFORE the look."""
    venue_plan = lb._judge_fill_plan(sym, series, iv, as_of)
    vconv = venue_plan.convention()
    if vconv == fc.CLOSE_PLUS_LATENCY:
        return venue_plan, vconv, ("the venue's MEASURED delay prices the real fill "
                                   "(close plus latency): no proxy is consulted"), True, {}
    closes = [c for _, c in series]
    plans = {fc.NEXT_CLOSE: fc.next_close_plan(
        closes, venue_class=fc.venue_class_for(sym), target=fc.NEXT_CLOSE,
        reason="CL-814 re-check: the next close, an executable proxy")}
    if vconv in cr.EXECUTABLE and vconv != fc.NEXT_CLOSE:
        plans[vconv] = venue_plan
    hold = holdout_from(series, warmup)
    got = readings(series, rule, params, plans, cost, warmup, hold)
    conv, why = cr.worst_convention(got)
    conv = conv or fc.NEXT_CLOSE
    return plans[conv], conv, why, False, {k: v for k, v in got.items()}


def select_only(owed, only):
    """(kept, not_owed): the owed passes named in `only`, in owed order, and the
    named ids that are not owed. `only` None keeps every owed pass. F14 / CL-984
    (r2), ledger addendum 1542: each re-check is a COUNTED trial, so a ruling
    naming some passes must not count the rest."""
    if only is None:
        return owed, []
    want = [str(x) for x in only]
    kept = [o for o in owed if str(o.get("strategy_id")) in want]
    have = {str(o.get("strategy_id")) for o in kept}
    return kept, [x for x in want if x not in have]


def run(as_of: str, *, root=None, limit: int = 0, lb=None, universe=None,
        owed=None, pool=None, frozen=None, only=None) -> list:
    """Re-check each owed pass once. Every keyword exists so the tests drive
    the SAME path against scratch stores; production passes none but `as_of`."""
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

    root = Path(root or ROOT)
    passes = cr.first_rows(cr._jsonl(root / "data" / "loop_state" / "bg_passes.jsonl"))
    owed = cr.owed_at(root) if owed is None else owed
    owed, not_owed = select_only(owed, only)
    frozen = frozen_params(root) if frozen is None else frozen
    live_pool = str(pool or lb.POOL)
    scratch = Path(tempfile.mkdtemp(prefix="cl814_recheck_"))
    redirect_loop_paths(lb, scratch)
    lb.POOL = live_pool                                    # COUNTED: the live pool
    lb.mark = lambda *a, **k: None
    # Station 1 SHIMMED (CL-215; the census in tests/test_f22_station_one_hermetic.py):
    # F70's one fail-closed shim, as CL-520's runner assigns it, so no park row
    # reaches a live store.
    prj._shim_gate(lb)
    lb._cg = lb._cg
    universe = universe if universe is not None else prj._universe()
    pool_ids = {t.trial_id for t in read_pool(live_pool)}
    store = root.joinpath(*cr.STORE)
    # A named pass that is not owed: reported, never run, recorded or counted.
    out = [{"strategy_id": x, "outcome": "NOT_OWED"} for x in not_owed]

    def record(o, outcome, extra):
        row = {"kind": cr.KIND, "strategy_id": o["strategy_id"],
               "instrument": o["instrument"], "interval": o["interval"],
               "family": o["family"], "run_on": as_of, "owed": o["why"],
               "ruling": cr.RULING, "version": cr.VERSION, "outcome": outcome,
               "provisional": "R-CL814-2 (legacy configuration of the judge)",
               "pair": "R-CL814-2 (A), ledger note d374390f",
               **extra}
        append_line(str(store), json.dumps(row, ensure_ascii=False, default=str))
        return row

    for o in owed:
        if limit and sum(1 for x in out if x["outcome"] not in (cr.REFUSED, "NOT_OWED")) >= limit:
            break
        sid, sym, fam = o["strategy_id"], o["instrument"], o["family"]
        iv = o.get("interval") or "1d"

        def refuse(code, why):
            if code in PERMANENT:
                record(o, cr.REFUSED, {"refusal": code, "why": why})
            out.append({"strategy_id": sid, "outcome": cr.REFUSED,
                        "refusal": code, "why": why})

        orig = passes.get(sid)
        if orig is None:
            refuse("NO_PASS_ROW", "the pass is not on the creation passes ledger")
            continue
        params = frozen.get(sid)
        if params is None:
            refuse("NO_FROZEN_PARAMS", "no params frozen at T0 for this strategy")
            continue
        rule = lb.rs.SINGLE.get(fam)
        if rule is None:
            refuse("NO_RULE", f"family {fam!r} has no single rule in the library")
            continue
        cls, spec = universe.get(sym, (None, None))
        if spec is None:
            refuse("NOT_IN_UNIVERSE", "not in the universe today")
            continue
        cell = lb.prepare_instrument(dict(spec, _iv=iv), cls=cls, args=prj._Args(),
                                     run_on=as_of, hunt_ivs={})
        if cell is None:
            refuse("NOT_PREPARED", "prepare_instrument refused the instrument today")
            continue
        series, cost = list(cell.series), float(cell.cost)
        warm = lb.rs.WARMUP
        if len(series) <= warm + 100:
            refuse("TOO_SHORT", f"{len(series)} bars, {warm + 100} needed")
            continue
        # the original's own shape and origin from its REGISTERED episode row
        # (CL-520's reader, one copy): the spawn's closed vocabulary admits
        # no invented shape
        from run_bound_rejudge import spawn_identity
        ident = spawn_identity(live_pool, sid)
        if ident is None:
            refuse("NO_SPAWN_RECORD", "the original's spawn record does not name its "
                                      "shape and origin in the pool")
            continue
        plan, conv, why, real, got = choose_plan(lb, sym, series, iv, as_of, rule,
                                                 params, cost, warm)
        labels = lb.filtered_labels([{"ts": d, "close": p} for d, p in series])

        def look(fill_plan, suffix, at, reads_before):
            """One COUNTED look: spawned in the live pool, then judged."""
            rid, n = sid + suffix, 2
            while rid in pool_ids:
                rid, n = f"{sid}{suffix}{n}", n + 1
            strategy = lb.spawn(
                live_pool, strategy_id=rid, spawned_on=as_of, shape=ident[0],
                convention_cutoff="2026-08-25", instrument=sym, bar_size=iv,
                # F05 / CL-80: derived, never lifted from the original's pre-L07 record
                origin=__import__("adaptive_apex.research.spawn", fromlist=["origin_for"]
                                  ).origin_for(ident[0], fam),
                origin_reference=(f"CL-814 re-check of {sid} at {at}, "
                                  f"R-CL814-1 and R-CL814-2 (A)"),
                mechanism_stated=True,
                # F17 / CL-1625: the §E fields of the params this look runs
                e_fields={**lb.E_COMMON, **lb.e_fields_for(fam, dict(params))},
                route="sweep", family=fam)
            pool_ids.add(strategy.strategy_id)
            dec = hd.HoldoutDecision(
                hd.BOUND_REJUDGE,
                (f"CL-814 re-check of {sid} at {at}, R-CL814-2 (A): a counted later "
                 "read of the same holdout, hold-only (a door of its legacy "
                 "judgement that flips at the fill WAITS at T2; the verdict of "
                 "record stays PASSED)"),
                verdict_of_record=True, verdict_of_record_on=orig.get("run_on"),
                reads_before=reads_before, counted_retries=0)
            try:
                xr = lb.cross_rule_pool(run_on=as_of, sym=sym, interval=iv,
                                        data_date=str(series[-1][0])[:10], series=series,
                                        labels=labels, cost=cost, family=fam,
                                        fill_plan=fill_plan)
            except Exception as exc:                              # noqa: BLE001
                from adaptive_apex.research import cross_rule_door as _xrd0
                xr = _xrd0.PoolUnavailable(f"{type(exc).__name__}: {str(exc)[:300]}")
            # F240 / CL-895: `trips=None`, so the judge measures the candidate's
            # COMPLETED round trips per bar over its own development span, the
            # unit its round-trip `cost` is charged in; ~~`lb.TURNOVER.get(fam,
            # 0.02)`~~ was a basket table in position flips, doubling `cost_sr`
            _final, row = lb.judge_survivor(
                strategy.strategy_id, fam, sym, series, labels, cost,
                None, dict(params), as_of, pool_ids,
                f"CL-814 re-check of {sid}", interval=iv, cross_rule=xr,
                bars_per_year=lb.BARS_PER_YEAR[iv], cost_basis=cell.cost_basis,
                prior_judgements=reads_before, prior_rows=[orig], discipline=dec,
                judged_object="candidate", fill_plan=fill_plan)
            return strategy.strategy_id, row

        # R-CL814-2 RULED (A) (ledger note d374390f): TWO counted looks, the
        # same day, judge and series: the decision close (the legacy fill,
        # `fill_plan=None`) first, then the worst executable fill. The pass
        # WAITS only when a door of its OWN legacy judgement flips between them.
        close_id, close_row = look(None, cr.SUFFIX_CLOSE, fc.SAME_CLOSE, 1)
        fill_id, row = look(plan, cr.SUFFIX, conv, 2)
        attributed, absent = cr.attribute(orig, close_row, row)
        res = cr.pair_outcome(attributed)
        computed = bool(hd.computed_final(row))
        rec = record(o, res, {
            "rechecked_as": fill_id, "rechecked_close_as": close_id,
            "convention": conv, "convention_why": why, "real_fill_priced": real,
            "readings": got, "params": params,
            "cost": {"round_trip": cost, "source": getattr(cell, "cost_source", None)},
            "attributed_doors": attributed, "absent_doors": absent,
            "legacy_doors": cr.legacy_doors(orig),
            "computed_pass": computed,
            "computed_pass_close": bool(hd.computed_final(close_row)),
            "kc4_pass": row.get("kc4_pass"), "kc4_spa_p": row.get("kc4_spa_p"),
            "judged": row, "judged_close": close_row})
        out.append({"strategy_id": sid, "outcome": res,
                    "rechecked_as": rec["rechecked_as"], "convention": conv,
                    "attributed_doors": attributed, "computed_pass": computed})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--list", action="store_true")
    g.add_argument("--run", action="store_true")
    ap.add_argument("--as-of", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--root", default=None)
    ap.add_argument("--only", action="append", default=None, metavar="SID",
                    help="re-check only this owed pass (repeatable); CL-984 (r2)")
    a = ap.parse_args(argv)
    root = Path(a.root) if a.root else ROOT
    if a.run:
        if not a.as_of:
            ap.error("--run needs --as-of (the re-check's trial date; no clock is read)")
        res = run(a.as_of, root=root, limit=a.limit, only=a.only)
        print(json.dumps({"ran": len(res), "results": res}, indent=1, default=str))
        return 0
    print(json.dumps(listing(root), indent=1, default=str)[:20000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
