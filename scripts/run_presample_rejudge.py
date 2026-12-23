"""Run CL-41 (i)'s pre-sample re-judgement — the loop's own judge, counted.

F70 `DATA-GAP-OPEN-ITEMS` (CL-212). The library is
`adaptive_apex/research/presample_rejudge.py`, which says what is selected and
why; this is the wiring that touches the loop module and the live stores.

    py -3.14 scripts/run_presample_rejudge.py --as-of 2026-10-13 --list
    py -3.14 scripts/run_presample_rejudge.py --as-of 2026-10-13 --run

`--list` reads the stores and blocks and judges NOTHING (no statistic of any
block is computed). `--run` judges each runnable target ONCE, and every one
is a counted look:

1. the loop module's data paths are redirected to a scratch folder
   (`research/loop_sandbox.redirect_loop_paths`), so `prepare_instrument`'s
   and the judge's side writes land there — EXCEPT the trial pool, which is
   pointed back at the LIVE pool, so the spawn and the held-out batch are
   registered where every deflation reads them, before any block statistic;
2. the charged cost is `prepare_instrument`'s own cell for the instrument
   today (station 1's glue replaced for the call by a fail-closed shim, so no
   live park row is written; the loop's inline checks still run);
3. `judge_survivor` runs on the block with the family's fixed candidate, the
   block's own labels and trips, and `PRESAMPLE_RETRY` as the discipline;
4. the row is appended to the LIVE `bg_failures.jsonl` or `bg_passes.jsonl`
   (locked append), with the charged cost, the block and the original id, and
   a pass the order edge cannot price records its registration need, exactly
   as the loop does.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.research import presample_rejudge as pr      # noqa: E402
from adaptive_apex.series import presample as ps                 # noqa: E402


def _universe():
    """The loop's merged universe, by the loop's own precedence: the hand
    file senior, then the synced file, then discovery (`main()`)."""
    import yaml
    from adaptive_apex.prospecting.creation_universe_sync import merge_universes
    u = yaml.safe_load((REPO / "config" / "instrument_universe.yaml").read_text(
        encoding="utf-8"))
    for extra in ("instrument_universe_synced.yaml",
                  "instrument_universe_discovered.yaml"):
        from adaptive_apex.prospecting.universe_files import machine_path as _mp   # R-CL244-5: under data/
        p = _mp(extra, REPO)
        if p.exists():
            d = yaml.safe_load(p.read_text(encoding="utf-8"))
            if d:
                u = merge_universes(u, d)
    out = {}
    for cls, specs in (u or {}).items():
        for s in specs or []:
            out.setdefault(s.get("symbol"), (cls, s))
    return out


def _blocks(targets_syms):
    return {s: ps.read_block(s) for s in targets_syms}


def _seams(blocks):
    """CL-285: each block against the loop series as it is NOW."""
    return {s: ps.seam_for(b) for s, b in blocks.items() if b is not None}


def list_targets(as_of: str) -> list:
    from adaptive_apex.research import data_gaps as gaps
    from adaptive_apex.research import required_depth as rd
    fails = list(rd.read_jsonl(str(REPO / pr.FAILURES)))
    syms = {f["instrument"] for f in gaps._sufficiency_failures(fails)}
    blocks = _blocks(syms)
    return pr.targets(str(REPO), blocks=blocks, seams=_seams(blocks))


class _Args:
    continuous = False


def _shim_gate(lb):
    """Station 1's glue for the sandboxed `prepare_instrument` call: report a
    context error, so the loop runs its own pre-F03 inline refusals and
    writes no park row to the live store (the park ledger's path is not one
    `redirect_loop_paths` can move)."""
    import types
    from adaptive_apex.research import creation_gate as cg
    shim = types.SimpleNamespace(
        gate_instrument=lambda **kw: cg.InstrumentGate(
            kw.get("series") or [], None, None, None, None, ("close",),
            error="F70 pre-sample re-judge: station 1 not consulted for the "
                  "cost read (the loop's inline checks ran)"),
        park_history=lambda **kw: None,
        refresh_gaps=lambda *a, **kw: None,
        gate_cell=lambda **kw: None)
    lb._cg = shim


_UNSET = object()


def run(as_of: str, *, limit: int = 0, targets=None, pool=None, passes=None,
        failures=None, state_dir=None, progress=None, universe=None,
        lb=None) -> list:
    """Judge each runnable target once. Every keyword exists so the gate and
    the tests drive the SAME path against scratch stores; production passes
    none of them.

    CL-661 (F22, 2026-11-11): the loop's scratch is the RUN's. It is made
    under the temp folder for the run and removed when the run ends, however
    it ends, and the loop module's rebinding (its paths, POOL, mark and the
    station-1 shim) is undone, so a run leaves the module and the temp folder
    as it found them. Before, every call (the test, the gate, a production
    run) left one ``f70_presample_*`` folder behind: 542 were counted on
    2026-11-11 and nothing read or removed them."""
    if lb is None:
        import loop_background as lb
    from adaptive_apex.research.loop_sandbox import redirect_loop_paths
    # the module's own bindings, as objects (the redirect's record holds
    # strings, and a Path must come back a Path)
    bound = dict(vars(lb))
    saved = {name: getattr(lb, name, _UNSET) for name in ("POOL", "mark", "_cg")}
    with tempfile.TemporaryDirectory(prefix="f70_presample_",
                                     ignore_cleanup_errors=True) as scratch:
        moved = redirect_loop_paths(lb, pathlib.Path(scratch))
        try:
            return _run(as_of, lb, limit=limit, targets=targets, pool=pool,
                        passes=passes, failures=failures, state_dir=state_dir,
                        progress=progress, universe=universe)
        finally:
            for name in moved:
                setattr(lb, name, bound[name])
            for name, value in saved.items():
                if value is _UNSET:
                    if hasattr(lb, name):
                        delattr(lb, name)
                else:
                    setattr(lb, name, value)


def _run(as_of, lb, *, limit, targets, pool, passes, failures, state_dir,
         progress, universe) -> list:
    """The body of `run`, inside the run's own scratch."""
    from adaptive_apex.governance.locked_append import append_line
    from adaptive_apex.research import cell_cost as ccm
    from adaptive_apex.research import required_depth as rd
    from adaptive_apex.research.trial_registry import read as read_pool

    live_pool = str(pool or lb.POOL)
    live_passes = pathlib.Path(passes or REPO / pr.PASSES)
    live_failures = pathlib.Path(failures or REPO / pr.FAILURES)
    needs_dir = pathlib.Path(state_dir or REPO / "data" / "loop_state")
    lb.POOL = live_pool                            # COUNTED: the live pool
    lb.mark = lambda *a, **k: None
    _shim_gate(lb)
    universe = universe if universe is not None else _universe()
    if progress is None:
        progress = list(rd.read_jsonl(str(REPO / "data" / "loop_state" / "bg_progress.jsonl")))
    pool_ids = {t.trial_id for t in read_pool(live_pool)}
    out = []
    for t in (targets if targets is not None else list_targets(as_of)):
        if t["skip"]:
            out.append({**_brief(t), "result": "SKIPPED", "why": t["skip"]})
            continue
        if limit and sum(1 for o in out if o["result"] in ("PASS", "FAIL")) >= limit:
            break
        sym, family, blk = t["instrument"], t["family"], t["block"]
        dec = pr.decision_for(t)
        if not dec.may_judge:
            out.append({**_brief(t), "result": "REFUSED", "why": dec.reason})
            continue
        cls, spec = universe.get(sym, (None, None))
        if spec is None:
            out.append({**_brief(t), "result": "REFUSED", "why": "not in the universe"})
            continue
        cell = lb.prepare_instrument(spec, cls=cls, args=_Args(), run_on=as_of, hunt_ivs={})
        if cell is None:
            out.append({**_brief(t), "result": "REFUSED",
                        "why": "prepare_instrument refused the instrument today"})
            continue
        eff = pr.effect_for(progress, instrument=sym, family=family,
                            effects=dict(lb.EFFECTS))
        if eff is None:
            out.append({**_brief(t), "result": "REFUSED",
                        "why": "the original cell's effect is not recoverable"})
            continue
        series = list(blk.series)
        labels = lb.filtered_labels([{"ts": d, "close": p} for d, p in series])
        # F67 (R-CL1131-1, addendum 1926): the convention IN FORCE for the cell, as the loop's judge
        # sweeps it; ~~`lb.rs.GRIDS[family][1]`~~ (the book) was not in a ruled version's sweep, and
        # `judge_survivor` raised StopIteration looking for it.
        from adaptive_apex.research import family_scope as _fs
        candidate = _fs.cell_convention(lb.rs, family, sym, "1d", lb._conventions()).candidate
        # F240 / CL-895: completed round trips per bar over the block's
        # development span; ~~`lb.TURNOVER.get(family, 0.02)`~~ (flips) no
        # longer fills a zero
        trips = pr.fixed_rule_trips(series, lb.rs.SINGLE[family], candidate,
                                    lb.rs.WARMUP, labels)
        if eff == "faber_sma":
            shape, cite = "ma_cross", lb.FABER_HYP
        elif eff in lb.KU_HYPS:
            shape, _w, cite = lb.KU_HYPS[eff]
        else:
            k = lb.known_knowns.by_name(eff)
            shape, cite = k.shape, k.citation
        sid = t["strategy_id"] + pr.SUFFIX
        strategy = lb.spawn(
            live_pool, strategy_id=sid, spawned_on=as_of, shape=shape,
            convention_cutoff="2026-08-25", instrument=sym, bar_size="1d",
            origin=__import__("adaptive_apex.research.spawn", fromlist=["origin_for"]
                              ).origin_for(shape, family),     # F05 / CL-80
            origin_reference=(f"CL-41 (i) frozen pre-sample re-judgement of "
                              f"{t['strategy_id']} on {blk.first}..{blk.last} "
                              f"(boundary {blk.boundary}); {cite}"),
            mechanism_stated=True, e_fields={**lb.E_COMMON, **lb.e_fields_for(family, candidate)},
            # F05: a counted re-judgement of a SWEEP-born cell on its pre-sample
            # block; the birth route is the original's (creation_route).
            route="sweep",
            family=family)
        pool_ids.add(strategy.strategy_id)
        final, row = lb.judge_survivor(
            strategy.strategy_id, family, sym, series, labels, cell.cost, trips,
            candidate, as_of, pool_ids,
            f"CL-41 (i) pre-sample re-judgement of {t['strategy_id']}",
            interval="1d", bars_per_year=lb.BARS_PER_YEAR["1d"],
            cost_basis=cell.cost_basis, prior_judgements=len(t["prior_rows"]),
            discipline=dec,
            # CL-476 (R-CL476-1): a counted look is a NEW judgement, priced at
            # the venue-executable fill like the loop's own
            fill_plan=lb._judge_fill_plan(sym, series, "1d", as_of))
        row["cost"] = ccm.cost_record(cost=cell.cost, source=cell.cost_source,
                                      basis=cell.cost_basis)
        row["presample"] = {**blk.as_dict(), "rejudge_of": t["strategy_id"],
                            "rule": "CL-41 (i), addendum 665; F70",
                            # CL-285: the seam this look stood on, as read
                            # against the loop series at judge time.
                            "seam": (t["seam"].as_dict() if t.get("seam") is not None
                                     else None),
                            "effective_boundary": (
                                t["seam"].effective_boundary if t.get("seam") is not None
                                else blk.boundary)}
        line = json.dumps(row, ensure_ascii=False)
        append_line(str(live_passes if final else live_failures), line)
        if final:
            need = ccm.registration_need(
                run_on=as_of, instrument=sym, interval="1d",
                strategy_id=strategy.strategy_id, family=family,
                source=cell.cost_source, basis=cell.cost_basis)
            if need is not None:
                append_line(str(needs_dir / ccm.REGISTRATION_NEEDS_BASENAME),
                            json.dumps(need, ensure_ascii=False))
        out.append({**_brief(t), "result": "PASS" if final else "FAIL",
                    "rejudged_as": strategy.strategy_id,
                    "doors": row.get("g1_doors"), "kc4_pass": row.get("kc4_pass"),
                    "cost_bps": round(cell.cost * 1e4, 2), "cost_source": cell.cost_source})
    return out


def _brief(t) -> dict:
    b = t["block"]
    s = t.get("seam")
    return {"strategy_id": t["strategy_id"], "instrument": t["instrument"],
            "family": t["family"], "near_miss": t["near_miss"],
            "block": b.as_dict() if b is not None else None,
            "seam": s.as_dict() if s is not None else None}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--list", action="store_true")
    g.add_argument("--run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.list:
        res = [{**_brief(t), "result": "WOULD_RUN" if not t["skip"] else "SKIP",
                "why": t["skip"]} for t in list_targets(a.as_of)]
    else:
        res = run(a.as_of, limit=a.limit)
    for r in res:
        b = r.get("block") or {}
        s = r.get("seam") or {}
        print(f"{r['result']:9} {r['strategy_id']:14} {r['family']:18} {r['instrument']:12} "
              f"block {b.get('first')}..{b.get('last')} ({b.get('years')}y, {b.get('state')}"
              f"{', seam ' + s['verdict'] if s else ''})"
              + (f" — {r.get('why')}" if r.get("why") else "")
              + (f" doors {r.get('doors')}" if r.get("doors") else ""))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
