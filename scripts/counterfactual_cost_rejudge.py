"""COUNTERFACTUAL — re-judge the creation loop's crypto cells at a different
round-trip cost, with the loop's OWN gates and judge, writing to SCRATCH
trial pools so the counted-trials ledger (data/trials/kc4_pool.jsonl) is
never touched. Hussain, 2026-09-17: "if in a scenario, our kraken costs
were 33 bps, how many strategies would have been promoted to paper? look
at the ledger the creation loop appends to and come back with a
calculated answer" — and then the curve: "if we have a range for crypto
from different vendors from 33 to 200 bps, we need to understand at what
points the strategies' pass ratio goes down proportionally higher".

What "promoted to paper" means here: a cell whose candidate passes the
loop's full path at the counterfactual cost — toll gate, feasibility
window, edge screen, the two-attempt pilot, the eight G1 doors, SPA/KC4
— i.e. a row the loop would have written to bg_passes.jsonl. Only crypto
cells (the ones priced at the Kraken schedule) are re-judged.

The candidate set at a cost is every crypto cell whose recorded
dev-window capture per trip clears the toll gate at that cost, plus
every crypto cell the loop already judged (those cleared 160 bps, so
they clear anything lower).

Determinism: cached bars only (refresh=False), the loop's own seeds.
Parallel: one process per worker, each with its OWN scratch pool (the
trial registry is append-only per file); rows are gathered by the
parent. Outputs: artifacts/counterfactual/<tag>/rows.jsonl and
summary.json, published TOGETHER at the end and never over an earlier run's
(`gate_report.write_record_set`); the working files stay in the scratch run
`counterfactual/<tag>` outside the repository (CL-232, F66 second fold).

Usage:
  python scripts/counterfactual_cost_rejudge.py --cost-rt-bps 33 --tag rt33 --workers 32
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import re
import sys
import time
from multiprocessing import Pool

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import yaml                                                    # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated   # noqa: E402
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

TOLL = re.compile(r"toll gate: (-?[\d.]+)bps/trip < ([\d.]+)x cost (\d+)bps")

# ----------------------------------------------------------------- inputs

def _universe():
    u = yaml.safe_load((REPO / "config" / "instrument_universe.yaml").read_text(encoding="utf-8"))
    for extra in ("instrument_universe_synced.yaml", "instrument_universe_discovered.yaml"):
        from adaptive_apex.prospecting.universe_files import machine_path as _mp   # R-CL244-5: under data/
        p = _mp(extra, REPO)
        if p.exists():
            d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            for cls, specs in d.items():
                have = {s["symbol"] for s in u.get(cls, [])}
                for s in specs or []:
                    if s.get("symbol") not in have:
                        u.setdefault(cls, []).append(s)
    return {s["symbol"]: s for specs in u.values() for s in specs}


def candidate_cells(cost_rt_bps: float, effects):
    best = {}
    with open(REPO / "data" / "loop_state" / "bg_progress.jsonl", encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            m = TOLL.match(str(r.get("outcome", "")))
            if not m or int(m.group(3)) != 160:
                continue
            parts = str(r.get("cell", "")).split("|")
            if len(parts) < 3 or not parts[0].endswith(".CC"):
                continue
            iv = parts[2][1:] if parts[2].startswith("@") else "1d"
            key = (parts[0], parts[1], iv)
            best[key] = max(best.get(key, -1e9), float(m.group(1)))
    cells = {k for k, cap in best.items() if cap >= cost_rt_bps}
    fam_to_eff = {}
    for eff, fam in effects:
        fam_to_eff.setdefault(fam, eff)
    from adaptive_apex.governance import jsonl_rows as _jr  # CL-544: a crash's NUL tail is not a row
    _fail_path = REPO / "data" / "loop_state" / "bg_failures.jsonl"
    _got = _jr.read_rows(_fail_path)
    if not _got.exists:
        raise FileNotFoundError(2, "No such file or directory", str(_fail_path))
    _jr.tell(_got)
    for f in _got.rows:
        if not f["instrument"].endswith(".CC"):
            continue
        eff = fam_to_eff.get(f["family"])
        if eff:
            cells.add((f["instrument"], eff, str(f.get("interval") or "1d")))
    return sorted(cells)

# ----------------------------------------------------------------- worker

#: CL-118 (2026-10-07, research/R-CL118-rejudge-spawn-ids.md): the separator
#: between the three fields of a cell in its spawn id. No instrument, effect
#: or interval in the estate contains it, and `spawn_id` refuses one that does,
#: so the id is injective by construction rather than with high probability.
CELL_SEP = "|"


def spawn_id(tag: str, cell) -> str:
    """The re-judge's id for one cell's spawn: the run's tag and the cell
    itself, NAMED, so identical inputs give identical ids in any process.

    CL-118 (2026-10-07): it was ``CF-{tag}-{pid}-{abs(hash(cell)) % 10**8}``.
    Python salts ``hash()`` of a str per process, and the pid differs per
    worker, so the same cell got a different id on every run and two runs
    could not be joined on it. The ``CF-`` prefix stays: it is the run marker
    `adaptive_apex/research/pool_witness.py` attributes a leaked row by."""
    fields = [str(f) for f in cell]
    if len(fields) != 3 or any(CELL_SEP in f or not f.strip() for f in fields):
        raise ValueError(f"cell {cell!r} cannot be named injectively: it needs "
                         f"three non-blank fields, none containing {CELL_SEP!r}")
    return f"CF-{tag}-{CELL_SEP.join(fields)}"


_W = {}


def _fence_roots(scratch_dir: str):
    import tempfile
    return [scratch_dir, tempfile.gettempdir()]


#: The shortest series the re-judge hands the judge (`_one_cell_judged`'s
#: "short" outcome). The dial seed (F38 / CL-135) applies the same floor, so
#: it never measures a dial on a series no cell could be judged on.
MIN_SERIES_BARS = 504


def _seed_class_dials(lb, scratch_dir, cells, run_on) -> dict:
    """F38 / CL-135 (research/R-CL135-rejudge-dial-race.md): measure every
    class dial the cells will ask for in THIS process, before the pool
    starts, and write them into the scratch store every worker reads.
    Until this, the workers shared one empty scratch store and the judge
    measured each class's dial on whichever worker's cell arrived first, so
    scheduling chose the instrument the regime_lag door read.

    The instrument for each dial is chosen from the UNIVERSE in sorted order,
    never from the cells, so every cost point of the weekly curve, every
    sample and every worker count judges against the same dials. The loop's
    own statistic is used (`loop_sandbox.loop_dial_statistic`). The seed
    runs inside the write fence, in its coordination mode as each cell does,
    and a seed the fence refused anything seeds nothing, so every cell that
    needs a dial is refused rather than judged (`DIAL_UNSEEDED`)."""
    from adaptive_apex.research import loop_sandbox as sb
    from adaptive_apex.research import write_fence
    rule = ("first instrument of the class, in sorted universe order, with a "
            f"cached series of >= {MIN_SERIES_BARS} bars and regime labels; "
            "the loop's own statistic over the whole series")
    if getattr(lb, "DIALS", None) is None:
        return {"rule": rule, "dials": {}, "basis": {}, "unseeded": {},
                "store": None, "fence": None,
                "why": "the loop module binds no DIALS store; every cell needing a dial is refused"}
    store = sb.scratch_path_for(lb, "DIALS", scratch_dir)
    write_fence.arm(_fence_roots(str(scratch_dir)), coordination=True)
    fence = None
    try:
        from adaptive_apex.data_vendors.market_data import get_bars
        universe = _universe()

        def load(sym, iv):
            return get_bars(universe[sym], interval=iv, fetched_on=run_on, refresh=False)

        seed = sb.measure_class_dials(cells, sorted(universe), load,
                                      min_bars=MIN_SERIES_BARS)
        store.parent.mkdir(parents=True, exist_ok=True)
        from adaptive_apex.runtime import durable_replace as _dr
        _dr.write_text(store, json.dumps(seed["dials"], indent=1), encoding="utf-8")
        fence = write_fence.disarm()
    finally:
        if fence is None:
            write_fence.disarm()
    if not fence["hermetic"]:
        return {"rule": rule, "dials": {}, "basis": seed["basis"], "unseeded": seed["unseeded"],
                "store": str(store), "fence": {"hermetic": False,
                                               "refused": fence["refused"][:20],
                                               "unmediated": fence["unmediated"][:20]},
                "why": "the seed wrote outside its scratch; nothing is seeded"}
    return {"rule": rule, **seed, "store": str(store), "fence": {"hermetic": True}}


def _worker_dials(store, dials) -> dict:
    """F38 / CL-135: the dials a worker may judge with - the parent's seed
    when the worker's store holds exactly it, and none otherwise. The worker
    reads the store and never writes it."""
    from adaptive_apex.research import loop_sandbox as _sb
    held = dials is not None and _sb.read_class_dials(store) == dict(dials)
    return dict(dials) if held else {}


def _init_worker(scratch_dir: str, cost_rt_bps: float, tag: str, run_on: str,
                 dials=None):
    # CL-233 (F22 third fold, 2026-10-16): the worker's start-up runs inside
    # the write fence too - importing the loop and rebinding its paths must
    # write nothing live either. A start-up the fence refused anything leaves
    # the worker unproven, and an unproven worker judges nothing.
    from adaptive_apex.research import write_fence
    write_fence.arm(_fence_roots(scratch_dir), coordination=True)
    try:
        import loop_background as lb
        import run_specifications as rs
        from adaptive_apex.data_vendors.market_data import get_bars
        from adaptive_apex.runtime.regime_estimator import filtered_labels
        # I06 HC-PLANT-LEAK (2026-10-03): every path the loop binds under the
        # estate's data folder is moved into the scratch, not only the pool. Until
        # this the weekly run left the loop's progress, dial and live regime-lag
        # paths bound to the estate while it judged.
        from adaptive_apex.research.loop_sandbox import redirect_loop_paths
        from adaptive_apex.research import pool_witness as pw
        live_pool = str(lb.POOL)                      # the counted pool, before the move
        data_root = str(pathlib.Path(lb.REPO) / "data")
        redirect_loop_paths(lb, scratch_dir)
        lb.POOL = os.path.join(scratch_dir, f"scratch_pool_{os.getpid()}.jsonl")
        # CL-88 (2026-10-07, research/R-CL88-pool-witness.md): every write-capable
        # Python-level open of the live pool is refused in this worker, by file
        # identity, and the worker proves its isolation after every cell. An
        # unproven worker judges nothing - fail closed, never a verdict from a
        # sandbox that could not show it was one.
        pw.install_open_audit(live_pool)
        proof = pw.isolation_proof(lb, data_root, live_pool)
        pw.write_proof(scratch_dir, proof)
        _W.update(lb=lb, rs=rs, get_bars=get_bars, labels=filtered_labels,
                  universe=_universe(), cost=cost_rt_bps / 1e4, cost_bps=cost_rt_bps,
                  tag=tag, run_on=run_on, pool_ids=set(), eff_map=dict(lb.EFFECTS),
                  pw=pw, live_pool=live_pool, data_root=data_root, scratch_dir=scratch_dir,
                  proven=bool(proof["proven"]))
        # F38 / CL-135: the worker CHECKS the shared store holds exactly the
        # dials the parent seeded, and never writes it. A worker given no
        # dials, or whose store differs, judges no cell that needs one.
        _W["dials"] = _worker_dials(lb.DIALS, dials)
    finally:
        init_fence = write_fence.disarm()
    _W["init_fence"] = init_fence
    if not init_fence["hermetic"]:
        _W["proven"] = False


#: CL-233: the tally key for a cell whose run the write fence refused
#: anything (or that launched a child it cannot see). Its verdict is WITHHELD:
#: it is counted in neither `judged` nor `final_pass`, which are the only two
#: keys the cost-sensitivity readers take.
NOT_HERMETIC = "not_hermetic"

#: F38 / CL-135: the tally key for a cell whose class dial was not seeded
#: before the pool started. It is not judged: the judge would measure the dial
#: on this cell's series, and which cell got there first would be scheduling.
#: Counted in neither `judged` nor `final_pass`.
DIAL_UNSEEDED = "dial_unseeded"


def _one_cell(cell):
    """Returns (category, row_or_None). Categories mirror the loop's own
    outcomes so the tally reads like bg_progress. CL-88: the worker's
    isolation proof is re-written after every cell (its LAST state is what
    the run reads), and a worker that could not prove it judges nothing.

    CL-233 (F22 third fold, 2026-10-16): every cell is judged inside
    `research/write_fence.py`, armed on the scratch and the temp folder in
    its COORDINATION mode (the live market cache is read through its pair
    lock, a content-free sidecar). The sandbox and the pool witness name the
    stores they know; the fence refuses a write to ANY other, from any
    module - the shape CL-215 found in the no-op gate. A cell whose run was
    refused anything has its verdict withheld (`NOT_HERMETIC`), never
    counted: a verdict a live write might have shaped is not a measurement."""
    if not _W.get("proven"):
        why = ("the worker's start-up wrote outside its scratch"
               if not (_W.get("init_fence") or {}).get("hermetic", True) else
               "this worker could not show the live pool is out of its reach")
        return "errors", {"cell": list(cell), "error": f"ISOLATION NOT PROVEN: {why}; not judged"}
    from adaptive_apex.research import loop_sandbox as _sb
    if not _sb.dial_seeded(cell[0], cell[2], _W.get("dials") or {}):
        return DIAL_UNSEEDED, {"cell": list(cell), "error": (
            f"DIAL NOT SEEDED: class {_sb.dial_class_key(cell[0], cell[2])} has no dial "
            "measured before the pool; not judged")}
    from adaptive_apex.research import write_fence
    write_fence.arm(_fence_roots(_W["scratch_dir"]), coordination=True)
    fence = None
    try:
        cat, row = _one_cell_judged(cell)
        fence = write_fence.disarm()
        if not fence["hermetic"]:
            return NOT_HERMETIC, {"cell": list(cell), "verdict_withheld": cat,
                                  "fence_refused": fence["refused"][:20],
                                  "fence_unmediated": fence["unmediated"][:20]}
        return cat, row
    finally:
        if fence is None:
            write_fence.disarm()
        pw = _W["pw"]
        proof = pw.isolation_proof(_W["lb"], _W["data_root"], _W["live_pool"])
        pw.write_proof(_W["scratch_dir"], proof)
        _W["proven"] = bool(proof["proven"])


def _one_cell_judged(cell):
    sym, eff_name, iv = cell
    lb, rs = _W["lb"], _W["rs"]
    cost, run_on, tag = _W["cost"], _W["run_on"], _W["tag"]
    family = _W["eff_map"].get(eff_name)
    spec = _W["universe"].get(sym)
    if not family or not spec:
        return "no_data", None
    try:
        series = _W["get_bars"](spec, interval=iv, fetched_on=run_on, refresh=False)
    except Exception:
        return "no_data", None
    if not series or len(series) < MIN_SERIES_BARS:
        return "short", None
    labels = _W["labels"]([{"ts": d, "close": p} for d, p in series])
    if not labels:
        return "short", None
    candidate = rs.GRIDS[family][1]
    try:
        net = rs.single_returns({sym: series}, family, candidate, cost)
        dated = [(series[i][0], net[i - rs.WARMUP]) for i in range(rs.WARMUP, len(series))]
        dated = [(d, r) for d, r in dated if d in labels]
        dev_n = boundary_for_dated(dated).index
        fn = rs.SINGLE[family]
        pos, posmap, flips = 0, {}, 0
        for i in range(rs.WARMUP, len(series)):
            nxt = fn(series, i, candidate, pos)
            if nxt != pos:
                flips += 1
            pos = nxt
            posmap[i] = pos
        trips_bar = (flips / len(posmap)) if posmap else 0.0
        trips_bar = trips_bar or lb.TURNOVER.get(family, 0.02)
        need = lb.window_bars_for(minimum_trades=lb.MIN_TRADES, trips_per_bar=trips_bar)
        if need > dev_n:
            return "infeasible", None
        iidx = {d: i for i, (d, _) in enumerate(series)}
        gross_dev = 0.0
        for d, _ in dated[:dev_n]:
            i = iidx[d]
            if i > rs.WARMUP and posmap.get(i - 1):
                gross_dev += math.log(series[i][1] / series[i - 1][1])
        trips_dev = max(trips_bar * max(dev_n, 1) / 2, 1e-9)
        capture = gross_dev / trips_dev
        if capture < 1.0 * cost:
            return "toll", None
        on_r, off_r = [], []
        for d, _ in dated[:dev_n]:
            i = iidx[d]
            if i <= rs.WARMUP:
                continue
            r = math.log(series[i][1] / series[i - 1][1])
            (on_r if posmap.get(i - 1) else off_r).append(r)
        if len(on_r) < 2 or len(off_r) < 2 or not (sum(on_r) / len(on_r) > sum(off_r) / len(off_r)):
            return "screen_absent", None
        sid = spawn_id(tag, cell)                 # CL-118: named, never salted
        if eff_name == "faber_sma":
            shape, cite = "ma_cross", lb.FABER_HYP
        elif eff_name in lb.KU_HYPS:
            shape, _w, cite = lb.KU_HYPS[eff_name]
        else:
            eff = lb.known_knowns.by_name(eff_name)
            shape, cite = eff.shape, eff.citation
        strategy = lb.spawn(
            lb.POOL, strategy_id=sid, spawned_on=run_on, shape=shape,
            convention_cutoff="2026-08-25", instrument=sym, bar_size=iv,
            origin="mechanism-cited",
            origin_reference=(f"COUNTERFACTUAL re-judge at {_W['cost_bps']} bps rt "
                              f"(scratch pool, never counted); {cite}"),
            mechanism_stated=True, route="harness",   # F05: a scratch re-judge
            e_fields={**lb.E_COMMON, **lb.E_FIELDS[family]})
        pool_ids = _W["pool_ids"]
        pool_ids.add(sid)
        in_sample = dated[:dev_n]
        plabels = {d: labels[d] for d, _ in in_sample}
        trips = trips_bar
        outcome = None
        for attempt in ("apriori", "measured"):
            try:
                pilot = lb.run_pilot(lb.POOL, strategy=strategy,
                                     in_sample_returns=[r for _, r in in_sample],
                                     holdout_start_index=dev_n, minimum_trades=lb.MIN_TRADES,
                                     minimum_trades_provenance=lb.MIN_TRADES_BASIS,
                                     trips_per_bar=trips, regime_labels=plabels, run_on=run_on)
            except lb.PilotRefused:
                outcome = "refused"
                break
            if pilot.outcome == "continue":
                outcome = "continue"
                trips = pilot.completed_trades / pilot.window_bars
                break
            if attempt == "measured" or pilot.regimes_spanned < 2 or pilot.completed_trades == 0:
                outcome = "killed"
                break
            measured = pilot.completed_trades / pilot.window_bars
            sid2 = f"{sid}R"
            strategy = lb.respawn(lb.POOL, predecessor=strategy, new_strategy_id=sid2, spawned_on=run_on,
                                  origin_reference=strategy.origin_reference + f"; measured respawn {measured:.5f}")
            pool_ids.add(sid2)
            sid = sid2
            trips = measured
        if outcome == "refused":
            return "pilot_refused", None
        if outcome != "continue":
            return "pilot_killed", None
        final, row = lb.judge_survivor(
            sid, family, sym, series, labels, cost, trips, candidate, run_on,
            pool_ids, f"counterfactual cost {_W['cost_bps']} bps rt", interval=iv,
            bars_per_year=lb.BARS_PER_YEAR[iv])
        row["counterfactual_cost_rt_bps"] = _W["cost_bps"]
        row["eff_name"] = eff_name
        row["cell"] = list(cell)
        return ("final_pass" if final else "judged_fail"), row
    except Exception as exc:
        return "errors", {"cell": list(cell), "error": f"{type(exc).__name__}: {exc}"[:300]}

# ----------------------------------------------------------------- driver

def rejudge(cost_rt_bps: float, tag: str, limit, run_on: str, workers: int,
            sample_seed=None) -> dict:
    """`sample_seed` (build order line 12, 2026-09-19): with a limit, draw
    the cells as a SEEDED RANDOM SAMPLE of the candidate set rather than
    its alphabetical head — a weekly budget that always re-judged the
    same first N instruments would measure those instruments, not the
    cost. The seed rides on the summary. Without a seed the head is
    taken, as before (the recorded rt33_full run's behaviour).

    CL-232 (F66 second fold, 2026-10-14): the run's WORKING files - each
    worker's scratch pool, its isolation proof, the loop paths the sandbox
    redirects, the rows as they stream - live in a scratch directory outside
    the repository (`gate_report.ScratchRun`), emptied on entry under an OS
    lock, so a second live run of this tag refuses rather than clearing the
    first one's proofs. They used to live in the record folder and the last
    run's were unlinked at each start, so a committed folder read as record
    deletions. The RECORD - rows and summary - is published once, at the
    end, by `gate_report.write_record_set`; the summary's `record` key says
    whether it was published, completed, or left to an earlier record."""
    from adaptive_apex.governance import gate_report
    with gate_report.ScratchRun(f"counterfactual/{tag}") as work:
        return _rejudge_in(work, cost_rt_bps, tag, limit, run_on, workers, sample_seed)


def scratch_commitment(work, name: str, rows_text: str) -> dict:
    """What the record says about the working files it does not keep: the
    scratch run's name, the proof count, the pools' lines hashed as a SORTED
    multiset (so the figure depends on what the workers wrote, not on which
    pid wrote it or in what order), and the record's own rows hashed, so
    two runs whose rows differ can never write equal summaries. Sandve et
    al. (A, PLoS Comput Biol 2013, Rule 5) would keep the intermediates; the
    history here is that keeping them in the record folder destroyed them,
    so they are kept in scratch and the record commits to them."""
    import hashlib
    work = pathlib.Path(work)
    lines = []
    for p in sorted(work.rglob("scratch_pool*.jsonl")):
        lines.extend(l for l in p.read_bytes().splitlines() if l.strip())
    return {"scratch_run": name, "pool_lines": len(lines),
            "pool_lines_sorted_sha256": hashlib.sha256(b"\n".join(sorted(lines))).hexdigest(),
            "proofs": len(list(work.rglob("isolation_*.json"))),
            "rows_sha256": hashlib.sha256(rows_text.replace("\r\n", "\n").encode("utf-8")).hexdigest()}


def _rejudge_in(out_dir, cost_rt_bps, tag, limit, run_on, workers, sample_seed) -> dict:
    """`rejudge`'s body, working in the scratch directory `out_dir`."""
    import loop_background as lb
    from adaptive_apex.governance import gate_report
    out_dir = pathlib.Path(out_dir)
    record_dir = REPO / "artifacts" / "counterfactual" / tag
    cells = candidate_cells(cost_rt_bps, lb.EFFECTS)
    population = len(cells)
    if limit:
        if sample_seed is not None:
            import random
            cells = sorted(random.Random(int(sample_seed)).sample(
                cells, min(int(limit), len(cells))))
        else:
            cells = cells[:limit]
    tally = {"cells": len(cells), "no_data": 0, "short": 0, "infeasible": 0,
             "toll": 0, "screen_absent": 0, "pilot_refused": 0, "pilot_killed": 0,
             "judged_fail": 0, "final_pass": 0, "errors": 0, DIAL_UNSEEDED: 0, NOT_HERMETIC: 0}
    passes = []
    t0 = time.time()
    # F38 / CL-135: every class dial is measured HERE, once, before any worker
    # exists; the workers only read it.
    dial_seed = _seed_class_dials(lb, out_dir, cells, run_on)
    with open(out_dir / "rows.jsonl", "w", encoding="utf-8") as out, \
            Pool(workers, initializer=_init_worker,
                 initargs=(str(out_dir), cost_rt_bps, tag, run_on,
                           dial_seed["dials"])) as pool:
        # CL-118 (2026-10-07): `imap`, not `imap_unordered` - the rows and the
        # `passes` list come back in the cells' sorted order whatever finishes
        # first, so two identical runs write the same file and can be diffed
        # line by line. The workers still run in parallel; only the hand-back
        # waits on order.
        for n, (cat, row) in enumerate(pool.imap(_one_cell, cells, chunksize=1), 1):
            tally[cat] = tally.get(cat, 0) + 1
            if row:
                out.write(json.dumps(row, default=str) + "\n")
                out.flush()
            if cat == "final_pass":
                passes.append(row["cell"])
            if n % 50 == 0 or n == len(cells):
                print(f"[{tag}] {n}/{len(cells)} cells, {(time.time()-t0)/60:.1f} min, "
                      f"judged {tally['judged_fail']+tally['final_pass']} passes {tally['final_pass']}",
                      flush=True)
    tally["judged"] = tally["judged_fail"] + tally["final_pass"]
    summary = {"tag": tag, "cost_rt_bps": cost_rt_bps, "run_on": run_on, "workers": workers,
               "tally": tally, "passes": passes, "elapsed_s": round(time.time() - t0, 1),
               "candidate_population": population, "limit": limit,
               "sample_seed": sample_seed,
               "sampling": ("seeded random sample" if (limit and sample_seed is not None)
                            else "alphabetical head" if limit else "full population")}
    # F38 / CL-135: which dial each class was judged against, on what series,
    # and whether the store still held exactly the seed when the pool ended.
    if dial_seed["store"] is not None:
        from adaptive_apex.research import loop_sandbox as _sb
        dial_seed["store_held_at_end"] = (
            _sb.read_class_dials(dial_seed["store"]) == dial_seed["dials"])
        dial_seed["store"] = pathlib.Path(dial_seed["store"]).relative_to(out_dir).as_posix()
    summary["dials"] = dial_seed
    from adaptive_apex.research import pool_witness as pw
    summary["isolation"] = pw.combine_proofs(pw.read_proofs(out_dir))
    rows_text = (out_dir / "rows.jsonl").read_text(encoding="utf-8")
    summary["scratch"] = scratch_commitment(out_dir, f"counterfactual/{tag}", rows_text)
    text = json.dumps(summary, indent=1)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(out_dir / "summary.json", text, encoding="utf-8")
    # The rows and the summary are ONE record: published together, or left
    # whole to an earlier run's record with this run in scratch. Never one
    # run's rows beside another's summary, never rows without the summary
    # that says they ended.
    summary["record"] = {"dir": record_dir.relative_to(REPO).as_posix(),
                         **gate_report.write_record_set(
                             {"rows.jsonl": rows_text, "summary.json": text}, record_dir)}
    print(json.dumps(summary, indent=1))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cost-rt-bps", type=float, required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--run-on", default="2026-09-17")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--sample-seed", type=int, default=None,
                    help="with --limit: a seeded random sample of the candidates")
    a = ap.parse_args()
    rejudge(a.cost_rt_bps, a.tag, a.limit, a.run_on, a.workers, a.sample_seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
