"""BREAK-TEST of the cost-wiring proposal P1-P6 (2026-10-08) — research only.

Writes NOTHING outside `artifacts/cost_wiring_2026-10-08/`. The creation
loop's judge runs inside the estate's sandbox (`research/loop_sandbox.py`
redirect + `research/pool_witness.py` open-audit and isolation proof), exactly
as `scripts/counterfactual_cost_rejudge.py` does; no live store, ledger or
vault file is opened for writing.

Parts
  rejudge  the 14 distinct passing cells of data/loop_state/bg_passes.jsonl,
           re-run through toll -> screen -> pilot -> judge_survivor at
           (a) the constant the loop's own cost route gives the symbol (control),
           (b) the registry's resolve() round trip at order q = W x w, w = 1,
               W in {GBP 1k, 10k, 50k}, GBP->USD 1.30, as_of 2026-10-08.
  mc       Monte Carlo of four hurdle forms against planted truth.
  gaps     universe ABSENT count under P2 and its effect on creation throughput.

Determinism: cached bars only (refresh=False), the loop's own seeds, fixed
numpy seeds in the MC, imap (ordered) hand-back.

R1 provenance of every figure chosen here:
  GBP->USD 1.30    the registry's own ISUS v2 conversion (GBP 1.00 -> USD 1.30,
                   rounded up; CLAUDE.md 2026-09-21 note) - chosen a priori.
  w = 1            a single-instrument strategy holds one position at full
                   weight - chosen a priori; any w < 1 makes cost per unit WORSE.
  REG_AS_OF        2026-10-08, the day of this test; FX schedules open
                   2026-09-11 and US equities 2026-09-22, so no earlier date
                   prices them at all (see gap G-DATE).
  share price      the cell's last cached (adjusted) close at its data date.

Usage: py -3.14 scripts/mc_cost_wiring_proposal.py --part rejudge --workers 14
       py -3.14 scripts/mc_cost_wiring_proposal.py --part mc
       py -3.14 scripts/mc_cost_wiring_proposal.py --part gaps
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import sys
from datetime import date
from multiprocessing import Pool

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

OUT = REPO / "artifacts" / "cost_wiring_2026-10-08"
REG_AS_OF = date(2026, 10, 8)
GBPUSD = 1.30
CAPITALS_GBP = (1_000.0, 10_000.0, 50_000.0)

#: (symbol, effect, family, data date of the newest pass of that cell, venue)
CELLS = [
    ("AMD.US", "breakout", "breakout", "2026-08-31", "ibkr"),
    ("AMD.US", "faber_sma", "ma_cross", "2026-09-01", "ibkr"),
    ("CHFSGD.FOREX", "value", "stretch_reversion", "2026-09-09", "ibkr"),
    ("CHFZAR.FOREX", "value", "stretch_reversion", "2026-10-02", "ibkr"),
    ("MXNZAR.FOREX", "value", "stretch_reversion", "2026-10-01", "ibkr"),
    ("MXNZAR.FOREX", "stoch_rsi", "stoch_rsi", "2026-10-01", "ibkr"),
    ("ABBN.SW", "faber_sma", "ma_cross", "2026-09-30", "ibkr"),
    ("009150.KO", "breakout", "breakout", "2026-09-18", "ibkr"),
    ("AIQUY.US", "divergence", "divergence", "2026-09-17", "ibkr"),
    ("ATEYY.US", "macd", "macd", "2026-09-17", "ibkr"),
    ("CHRW.US", "short_term_reversal", "rsi_reversion", "2026-09-18", "ibkr"),
    ("DPLM.LSE", "ma_crossover", "ma_crossover", "2026-09-18", "ibkr"),
    ("MCK.US", "stoch_rsi", "stoch_rsi", "2026-09-22", "ibkr"),
    ("PSO.US", "value", "stretch_reversion", "2026-09-24", "ibkr"),
]


# ------------------------------------------------------------------ universe
def universe_with_class():
    import yaml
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
    out = {}
    for cls, specs in u.items():
        for s in specs:
            out.setdefault(s["symbol"], []).append((cls, s))
    return out


# ------------------------------------------------------------------ registry
def rt_bps(reg, sym, venue, size_usd, price=None, as_of=REG_AS_OF):
    """Round trip from resolve(): BUY + SELL_TO_CLOSE at size_usd. Returns
    (bps, None) or (None, reason) - never a default."""
    from adaptive_apex.execution.cost_registry import CostScheduleAbsent, CostRegistryMisuse
    try:
        tot = 0.0
        for side in ("BUY", "SELL_TO_CLOSE"):
            tot += reg.resolve(instrument_id=sym, venue_id=venue, account_class="retail_spot",
                               side=side, size_usd=size_usd, as_of_timestamp=as_of,
                               share_price_usd=price).total_bps
        return tot, None
    except (CostScheduleAbsent, CostRegistryMisuse) as exc:
        return None, f"{type(exc).__name__}: {str(exc)[:120]}"


def q_star_usd(reg, sym, venue, edge_bps, price=None):
    """The minimum economic ORDER size: smallest q whose round trip <= edge.
    Bisection on resolve() itself, so per-share / min / max / flat forms are
    all honoured without re-implementing any of them (P1's q* = 2F/(e - p)
    is the special case of a flat fee plus a rate)."""
    lo, hi = 1.0, 1e8
    c_hi, why = rt_bps(reg, sym, venue, hi, price)
    if c_hi is None:
        return None, why
    if c_hi > edge_bps:
        return float("inf"), f"never economic: {c_hi:.2f} bps at USD 1e8 > edge {edge_bps:.2f}"
    for _ in range(80):
        mid = math.sqrt(lo * hi)
        c, _ = rt_bps(reg, sym, venue, mid, price)
        if c <= edge_bps:
            hi = mid
        else:
            lo = mid
    return hi, ""


def recorded_cost(lb, sym, data_date, specs):
    """The figure the loop's OWN route gives this symbol today (block, else
    class constant) - computed in the parent BEFORE any redirect."""
    from adaptive_apex.prospecting.cost_coverage import resolve_block_for_symbol
    out = []
    for cls, spec in specs:
        route = resolve_block_for_symbol(lb.cost_blocks_for(data_date), symbol=sym,
                                         trade_via=spec.get("trade_via"))
        blk = route.block
        if blk is not None and blk.get("round_trip") is not None:
            out.append((cls, float(blk["round_trip"]), blk.get("source")))
        else:
            out.append((cls, lb.CLASS_COST.get(cls, lb.DEFAULT_COST), "class_interim"))
    return out


# ------------------------------------------------------------------ worker
_W = {}


def _init_worker(scratch_root: str):
    import loop_background as lb
    import run_specifications as rs
    from adaptive_apex.data_vendors.market_data import get_bars
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    from adaptive_apex.research.loop_sandbox import redirect_loop_paths, live_paths_left
    from adaptive_apex.research import pool_witness as pw
    scratch = os.path.join(scratch_root, f"w_{os.getpid()}")
    os.makedirs(scratch, exist_ok=True)
    live_pool = str(lb.POOL)
    data_root = str(pathlib.Path(lb.REPO) / "data")
    redirect_loop_paths(lb, scratch)
    lb.POOL = os.path.join(scratch, "scratch_pool.jsonl")
    pw.install_open_audit(live_pool)
    proof = pw.isolation_proof(lb, data_root, live_pool)
    pw.write_proof(scratch, proof)
    _W.update(lb=lb, rs=rs, get_bars=get_bars, labels=filtered_labels, pw=pw,
              live_pool=live_pool, data_root=data_root, scratch=scratch,
              proven=bool(proof["proven"]) and not live_paths_left(lb, data_root))


def _task(task):
    if not _W.get("proven"):
        return {**task, "outcome": "errors", "error": "ISOLATION NOT PROVEN"}
    try:
        return _judge(task)
    except Exception as exc:  # noqa: BLE001
        return {**task, "outcome": "errors", "error": f"{type(exc).__name__}: {exc}"[:300]}
    finally:
        pw = _W["pw"]
        proof = pw.isolation_proof(_W["lb"], _W["data_root"], _W["live_pool"])
        pw.write_proof(_W["scratch"], proof)
        _W["proven"] = bool(proof["proven"])


def _judge(task):
    from adaptive_apex.research.holdout import boundary_for_dated
    lb, rs = _W["lb"], _W["rs"]
    sym, eff_name, family, ddate = task["sym"], task["eff"], task["family"], task["data_date"]
    cost = task["cost_rt_bps"] / 1e4
    spec = task["spec"]
    series = _W["get_bars"](spec, interval="1d", fetched_on=ddate, refresh=False)
    series = [(d, p) for d, p in series if d <= ddate]
    if task.get("from_date"):
        series = [(d, p) for d, p in series if d >= task["from_date"]]
    res = {**task, "bars": len(series)}
    res.pop("spec", None)
    if len(series) < 504:
        return {**res, "outcome": "short"}
    labels = _W["labels"]([{"ts": d, "close": p} for d, p in series])
    candidate = rs.GRIDS[family][1]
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
    min_trades, min_basis = lb.min_trades_for(family)
    iidx = {d: i for i, (d, _) in enumerate(series)}
    gross_dev, on_r, off_r = 0.0, [], []
    for d, _ in dated[:dev_n]:
        i = iidx[d]
        if i <= rs.WARMUP:
            continue
        r = math.log(series[i][1] / series[i - 1][1])
        if posmap.get(i - 1):
            gross_dev += r
            on_r.append(r)
        else:
            off_r.append(r)
    trips_dev = max(trips_bar * max(dev_n, 1) / 2, 1e-9)
    capture = gross_dev / trips_dev
    # cost-free descriptors for the hurdle arithmetic (dev window, gross)
    gross = rs.single_returns({sym: series}, family, candidate, 0.0)
    gd = [r for (d, _), r in zip([(series[i][0], 0) for i in range(rs.WARMUP, len(series))], gross)
          if d in labels][:dev_n]
    mg = sum(gd) / len(gd)
    sg = math.sqrt(sum((x - mg) ** 2 for x in gd) / (len(gd) - 1))
    res.update(capture_bps=capture * 1e4, trips_per_year=trips_bar / 2 * 252,
               gross_sr_dev=(mg / sg * math.sqrt(252)) if sg > 0 else None,
               vol_ann_strategy=sg * math.sqrt(252), dev_n=dev_n,
               last_price=series[-1][1])
    need = lb.window_bars_for(minimum_trades=min_trades, trips_per_bar=trips_bar)
    if need > dev_n:
        return {**res, "outcome": "infeasible"}
    if capture < 1.0 * cost:
        return {**res, "outcome": "toll"}
    if len(on_r) < 2 or len(off_r) < 2 or not (sum(on_r) / len(on_r) > sum(off_r) / len(off_r)):
        return {**res, "outcome": "screen_absent"}
    sid = f"CW-{task['label']}-{sym}-{eff_name}"
    if eff_name == "faber_sma":
        shape, cite = "ma_cross", lb.FABER_HYP
    elif eff_name in lb.KU_HYPS:
        shape, _w, cite = lb.KU_HYPS[eff_name]
    else:
        eff = lb.known_knowns.by_name(eff_name)
        shape, cite = eff.shape, eff.citation
    pool_ids = set()
    strategy = lb.spawn(lb.POOL, strategy_id=sid, spawned_on=ddate, shape=shape,
                        convention_cutoff="2026-08-25", instrument=sym, bar_size="1d",
                        origin="mechanism-cited",
                        origin_reference=f"COST-WIRING BREAK-TEST {task['label']} (scratch); {cite}",
                        mechanism_stated=True, route="harness",   # F05 (creation_route)
                        e_fields={**lb.E_COMMON, **lb.E_FIELDS[family]})
    pool_ids.add(sid)
    in_sample = dated[:dev_n]
    plabels = {d: labels[d] for d, _ in in_sample}
    trips, outcome = trips_bar, None
    for attempt in ("apriori", "measured"):
        try:
            pilot = lb.run_pilot(lb.POOL, strategy=strategy,
                                 in_sample_returns=[r for _, r in in_sample],
                                 holdout_start_index=dev_n, minimum_trades=min_trades,
                                 minimum_trades_provenance=min_basis,
                                 trips_per_bar=trips, regime_labels=plabels, run_on=ddate)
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
        sid2 = sid + "R"
        strategy = lb.respawn(lb.POOL, predecessor=strategy, new_strategy_id=sid2,
                              spawned_on=ddate,
                              origin_reference=strategy.origin_reference + f"; respawn {measured:.5f}")
        pool_ids.add(sid2)
        sid, trips = sid2, measured
    if outcome != "continue":
        return {**res, "outcome": "pilot_" + str(outcome)}
    final, row = lb.judge_survivor(sid, family, sym, series, labels, cost, trips, candidate,
                                   ddate, pool_ids, f"cost-wiring break-test {task['label']}",
                                   interval="1d", bars_per_year=252,
                                   capture_per_trip_bps=capture * 1e4,
                                   cost_basis=f"break-test {task['label']} {task['cost_rt_bps']:.2f}bps")
    doors = row.get("g1_doors", {})
    return {**res, "outcome": "final_pass" if final else "judged_fail", "final": bool(final),
            "judgement": row.get("judgement"), "failed_doors": sorted(k for k, v in doors.items() if v != "PASSED"),
            "kc4_p": row.get("kc4_spa_p"), "kc4_pass": row.get("kc4_pass"),
            "cost_door": row.get("g1_door_values", {}).get("cost_speed_limit")}


def part_rejudge(workers: int):
    import loop_background as lb
    from adaptive_apex.execution.cost_registry import build_default_registry
    from adaptive_apex.data_vendors.market_data import get_bars
    reg = build_default_registry()
    uni = universe_with_class()
    tasks, meta = [], []
    for sym, eff, fam, ddate, venue in CELLS:
        specs = uni[sym]
        spec = specs[0][1]
        rec = recorded_cost(lb, sym, ddate, specs)
        series = get_bars(spec, interval="1d", fetched_on=ddate, refresh=False)
        px = [p for d, p in series if d <= ddate][-1]
        price = px if sym.endswith(".US") else None
        m = {"sym": sym, "eff": eff, "family": fam, "data_date": ddate, "recorded": rec,
             "price": px, "real_rt_bps": {}}
        base = {"sym": sym, "eff": eff, "family": fam, "data_date": ddate, "spec": spec}
        rec_cost = max(c for _, c, _ in rec)                 # the dearer of a double-keyed symbol
        tasks.append({**base, "label": "recorded", "cost_rt_bps": rec_cost * 1e4})
        if sym == "MXNZAR.FOREX":
            tasks.append({**base, "label": "recorded_clean_window", "cost_rt_bps": rec_cost * 1e4,
                          "from_date": "2025-05-02"})
        for W in CAPITALS_GBP:
            q = W * GBPUSD
            c, why = rt_bps(reg, sym, venue, q, price)
            m["real_rt_bps"][int(W)] = c if c is not None else why
            if c is not None:
                tasks.append({**base, "label": f"real_{int(W)}", "cost_rt_bps": c})
        meta.append(m)
    # CL-232 (F66 second fold, 2026-10-14): the sandbox is WORKING files, so it lives
    # outside the repository; under the record folder a commit swept it and the next
    # run's unlink read as record deletions.
    from adaptive_apex.governance import gate_report
    scratch = gate_report.ScratchRun("cost_wiring_2026-10-08/sandbox").start()
    rows = []
    with Pool(workers, initializer=_init_worker, initargs=(str(scratch),)) as pool:
        for r in pool.imap(_task, tasks, chunksize=1):
            rows.append(r)
            print(json.dumps({k: r.get(k) for k in ("sym", "eff", "label", "cost_rt_bps", "outcome",
                                                    "failed_doors", "kc4_p", "error")}), flush=True)
    # q* and hurdle per cell, from the cost-free descriptors of any run
    for m in meta:
        d = next((r for r in rows if r["sym"] == m["sym"] and r["eff"] == m["eff"]
                  and r.get("capture_bps") is not None and r["label"] != "recorded_clean_window"), None)
        if d is None:
            continue
        price = m["price"] if m["sym"].endswith(".US") else None
        qs, why = q_star_usd(reg, m["sym"], "ibkr", d["capture_bps"], price)
        m["capture_bps"] = d["capture_bps"]
        m["trips_per_year"] = d["trips_per_year"]
        m["gross_sr_dev"] = d["gross_sr_dev"]
        m["q_star_usd"] = qs if qs is not None else why
        m["q_star_gbp"] = (qs / GBPUSD) if isinstance(qs, float) and math.isfinite(qs) else None
        m["sharpe_cost_term"] = {}
        for W in CAPITALS_GBP:
            c = m["real_rt_bps"][int(W)]
            if isinstance(c, float) and d["vol_ann_strategy"]:
                m["sharpe_cost_term"][int(W)] = (c / 1e4) * d["trips_per_year"] / d["vol_ann_strategy"]
    from adaptive_apex.research import pool_witness as pw
    proofs = [pw.combine_proofs(pw.read_proofs(p)) for p in scratch.iterdir() if p.is_dir()]
    out = {"as_of_registry": str(REG_AS_OF), "gbpusd": GBPUSD, "weight": 1.0,
           "meta": meta, "rows": rows,
           "isolation_all_proven": all(p.get("proven") for p in proofs), "isolation": proofs}
    (OUT / "rejudge.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print("isolation proven:", out["isolation_all_proven"])


# ------------------------------------------------------------------ MC
def part_mc(n_worlds: int = 20000, seed: int = 20261008, noise: float = 1.0, tag: str = "mc", spread_err: float = 0.0):
    """Planted strategies with a KNOWN per-trade gross edge. Truth:
         REAL      = true gross edge per trip > 0 at the cheapest pilot size
                     (i.e. e - c_RT(q_50k) > 0: the edge exists net of the
                     cheapest cost this book could face)
         ECONOMIC(W) = true net Sharpe at capital W >= SESOI.
       Each rule sees an ESTIMATED edge (noise from a finite dev sample) and
       its own idea of cost. Measured: false kills of real-and-economic
       edges, false passes of uneconomic ones, per rule, per capital.

       Cost truth is a stylised schedule per venue (stated, a priori, shaped
       on the registry's own forms - resolve() is not called per world for
       speed; the shapes are pinned to its outputs in `pins`):
         kraken   rate 80 bps/side taker, no flat              (registry v2)
         ibkr_fx  ~0.2 bps + USD 2 min per side + spread s/2 (s in 11..30)
         ibkr_us  USD 0.0067/share incl venue (min 0.35) + ~3 bps spread
         ibkr_uk  5 bps + GBP1 (USD 1.30) min + 20 bps spread placeholder
                  + 50 bps stamp duty BUY on a UK single share
    """
    import numpy as np
    rng = np.random.default_rng(seed)
    SESOI = 0.30          # net annual Sharpe; a PLACEHOLDER for the figure CL-65 owes Hussain
    venues = ["kraken", "ibkr_fx", "ibkr_us", "ibkr_uk"]

    def c_rt(venue, q_usd, spread, price):
        if venue == "kraken":
            return 160.0
        if venue == "ibkr_fx":
            side = max(2.0, 0.00002 * q_usd) / q_usd * 1e4 + spread / 2
            return 2 * side
        if venue == "ibkr_us":
            sh = q_usd / price
            comm = min(max(0.35, 0.0035 * sh), 0.01 * q_usd) + 0.0032 * sh
            return 2 * (comm / q_usd * 1e4 + spread / 2) + 0.206
        if venue == "ibkr_uk":
            side = max(1.30, 0.0005 * q_usd) / q_usd * 1e4 + spread / 2
            return 2 * side + 50.0
        raise ValueError(venue)

    TODAY_CONST = {"kraken": 160.0, "ibkr_fx": 4.0, "ibkr_us": 11.02, "ibkr_uk": 11.02}
    FLAT_GBP = {"kraken": 0.0, "ibkr_fx": 1.0, "ibkr_us": 1.0, "ibkr_uk": 1.0}  # budget_estimator's map (fx/us inherit ibkr GBP1)
    rows = []
    for _ in range(n_worlds):
        v = venues[rng.integers(len(venues))]
        spread = {"kraken": 0.0, "ibkr_fx": rng.uniform(11, 30), "ibkr_us": rng.uniform(2, 8),
                  "ibkr_uk": 20.0}[v]
        price = rng.uniform(5, 300)
        N = rng.choice([4, 12, 26, 52, 104])          # round trips a year
        sigma = rng.choice([0.08, 0.15, 0.30, 0.70])   # strategy vol (annual)
        e_true = rng.normal(0.0, 1.0) * 60.0 + rng.uniform(-10, 120)   # bps gross per trip
        n_trips_dev = max(30, int(N * 5))              # five-year dev window
        per_trip_sd = sigma / math.sqrt(N) * 1e4        # bps
        e_hat = e_true + noise * rng.normal() * per_trip_sd / math.sqrt(n_trips_dev)
        row = {"venue": v, "N": int(N), "sigma": float(sigma), "e_true": float(e_true)}
        q50 = 50_000 * GBPUSD
        # spread_err: the TRUE spread differs from the registry's interim figure
        # by a factor in [1/(1+err), 1+err] (the interim spreads are UNMEASURED)
        s_true = spread * math.exp(rng.uniform(-1, 1) * math.log1p(spread_err)) if spread_err else spread
        row["real"] = e_true - c_rt(v, q50, s_true, price) > 0
        for W in CAPITALS_GBP:
            q = W * GBPUSD
            c = c_rt(v, q, spread, price)
            net_sr = (e_true - c_rt(v, q, s_true, price)) / 1e4 * N / sigma
            row[f"econ_{int(W)}"] = net_sr >= SESOI
            # rule A: today's constant
            ca = TODAY_CONST[v]
            row[f"A_{int(W)}"] = (e_hat - ca) / 1e4 * N / sigma >= SESOI
            # rule B: flat-fee floor (budget_estimator.cost_floor_gbp) + constant
            side = ca / 2
            floor = 25.0 if FLAT_GBP[v] == 0 else max(25.0, FLAT_GBP[v] / (side / 1e4))
            row[f"B_{int(W)}"] = row[f"A_{int(W)}"] and (W >= floor)
            # rule C: P5 size-aware hurdle, one gate at actual capital
            row[f"C_{int(W)}"] = (e_hat - c) / 1e4 * N / sigma >= SESOI
            # rule D: P3 two gates: backtest at cheapest pilot size (real?), forward at W (economic?)
            c50 = c_rt(v, q50, spread, price)
            row[f"Dreal_{int(W)}"] = (e_hat - c50) > 0      # gate 1 leans to power: edge > 0 net
            row[f"D_{int(W)}"] = row[f"Dreal_{int(W)}"] and row[f"C_{int(W)}"]
        rows.append(row)
    summary = {}
    for rule in ("A", "B", "C", "D"):
        for W in CAPITALS_GBP:
            k, e = f"{rule}_{int(W)}", f"econ_{int(W)}"
            econ = [r for r in rows if r[e]]
            unecon = [r for r in rows if not r[e]]
            summary[k] = {
                "false_kill_of_economic": round(sum(not r[k] for r in econ) / max(len(econ), 1), 4),
                "false_pass_of_uneconomic": round(sum(r[k] for r in unecon) / max(len(unecon), 1), 4),
                "n_econ": len(econ), "n_unecon": len(unecon)}
    # D's gate 1 as a REAL-edge detector: kills of real edges
    real = [r for r in rows if r["real"]]
    summary["D_gate1_false_kill_of_real"] = round(sum(not r["Dreal_1000"] for r in real) / len(real), 4)
    summary["D_gate1_pass_of_not_real"] = round(
        sum(r["Dreal_1000"] for r in rows if not r["real"]) / max(1, sum(not r["real"] for r in rows)), 4)
    # real-not-economic at 1k recorded by D (the "waiting" class)
    summary["D_real_not_economic_at_1k_share"] = round(
        sum(r["Dreal_1000"] and not r["D_1000"] for r in rows) / len(rows), 4)
    # by venue for rule A and C at 1k (where the constants hide costs)
    byv = {}
    for v in venues:
        sub = [r for r in rows if r["venue"] == v]
        un = [r for r in sub if not r["econ_1000"]]
        ec = [r for r in sub if r["econ_1000"]]
        byv[v] = {rr: {"fp": round(sum(r[f"{rr}_1000"] for r in un) / max(len(un), 1), 4),
                       "fk": round(sum(not r[f"{rr}_1000"] for r in ec) / max(len(ec), 1), 4)}
                  for rr in ("A", "B", "C", "D")}
    summary["by_venue_at_1k"] = byv
    plants = plant_checks(c_rt)
    out = {"seed": seed, "n_worlds": n_worlds, "noise": noise, "SESOI_placeholder": SESOI,
           "summary": summary, "plants": plants}
    (OUT / f"{tag}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


def plant_checks(c_rt):
    """Two plants that must go the stated colour.
    P-FX: an FX cross at GBP 1k whose true round trip is ~81 bps; edge 30 bps/trip.
          Today's rule (4 bps constant) PASSES it -> RED for today's rule.
          P1/P2 price it at resolve() (registry CHFSGD at USD 1,300) -> refused -> GREEN.
    P-TIER: a Kraken strategy whose OWN projected volume (52 trips x GBP 10k)
          would clear the USD 2,500 rung; if the tier is fed back the cost falls
          160 -> 120 and a 140 bps edge passes. P4 must refuse: the tier is the
          MEASURED account rung (fee_ladder via resolve()), never the projection.
    """
    from adaptive_apex.execution.cost_registry import build_default_registry
    reg = build_default_registry()
    out = {}
    real_fx, _ = rt_bps(reg, "CHFSGD.FOREX", "ibkr", 1_000 * GBPUSD)
    edge = 30.0
    today_pass = edge > 4.0
    p1_pass = real_fx is not None and edge > real_fx
    out["P-FX"] = {"registry_rt_bps_at_1k": real_fx, "edge_bps": edge,
                   "today_rule_passes": today_pass, "p1_passes": p1_pass,
                   "today_rule_colour": "RED" if today_pass else "GREEN(unexpected)",
                   "p1_colour": "GREEN" if not p1_pass else "RED"}
    # tier: resolve() keys the rung on the account's MEASURED volume as known_by,
    # so a caller has no argument through which a projection can enter.
    import inspect
    params = set(inspect.signature(reg.resolve).parameters)
    kr, _ = rt_bps(reg, "BTC-USD", "kraken", 10_000 * GBPUSD)
    projected_monthly_usd = 52 / 12 * 10_000 * GBPUSD * 2
    circular_cost = 120.0 if projected_monthly_usd >= 2500 else 160.0
    out["P-TIER"] = {"resolve_params": sorted(params),
                     "no_volume_argument": not any("volume" in p or "tier" in p for p in params),
                     "registry_rt_bps_btc_10k": kr, "projected_monthly_usd": projected_monthly_usd,
                     "circular_cost_bps": circular_cost, "edge_bps": 140.0,
                     "circular_rule_passes": 140.0 > circular_cost,
                     "p4_passes": kr is not None and 140.0 > kr,
                     "p4_colour": "GREEN" if (kr is not None and not 140.0 > kr) else "RED"}
    # the colour also depends on the measured rung: a fee-state row at the next
    # rung WOULD lower kr legitimately - that is a measurement, not a projection.
    return out


# ------------------------------------------------------------------ gaps
def part_gaps():
    import collections
    from adaptive_apex.execution.cost_registry import build_default_registry
    import loop_background as lb
    from adaptive_apex.prospecting.cost_coverage import resolve_block_for_symbol
    reg = build_default_registry()
    registered = {s.instrument_id for s in reg.schedules}
    uni = universe_with_class()
    blocks = lb.cost_blocks_for(str(REG_AS_OF))
    status = {}
    for sym, specs in uni.items():
        if sym in registered or sym.replace(".CC", "") in registered:
            status[sym] = "REGISTRY"
            continue
        route = resolve_block_for_symbol(blocks, symbol=sym, trade_via=specs[0][1].get("trade_via"))
        b = route.block
        if b is not None and b.get("round_trip") is not None:
            status[sym] = "MEASURED:" + str(b.get("source"))
        else:
            status[sym] = "ABSENT"
    by = collections.Counter(v.split(":")[0] for v in status.values())
    by_cls = collections.defaultdict(collections.Counter)
    for sym, specs in uni.items():
        by_cls[specs[0][0]][status[sym].split(":")[0]] += 1
    mis_keyed = sorted(s for s, specs in uni.items() if s.endswith(".FOREX")
                       and any(c == "equities_singles" for c, _ in specs))
    # throughput: progress rows per instrument status (judged / pilot-reached / passes)
    judged = collections.Counter()
    reached = collections.Counter()
    with open(REPO / "data" / "loop_state" / "bg_progress.jsonl", encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            sym = str(r.get("cell", "")).split("|")[0]
            st = status.get(sym, "UNIVERSE_GONE").split(":")[0]
            o = str(r.get("outcome", ""))
            if o.startswith("judged"):
                judged[st] += 1
            if o.startswith("judged") or o.startswith("pilot"):
                reached[st] += 1
    passes = collections.Counter()
    for line in open(REPO / "data" / "loop_state" / "bg_passes.jsonl", encoding="utf-8"):
        r = json.loads(line)
        passes[status.get(r["instrument"], "UNIVERSE_GONE").split(":")[0]] += 1
    out = {"universe": len(uni), "status_counts": dict(by),
           "by_class": {k: dict(v) for k, v in by_cls.items()},
           "forex_mis_keyed_under_equities_singles": len(mis_keyed),
           "mis_keyed_sample": mis_keyed[:8],
           "registered_ids": sorted(registered),
           "judged_cells_by_status": dict(judged), "pilot_reached_by_status": dict(reached),
           "pass_rows_by_status": dict(passes)}
    (OUT / "gaps.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=("rejudge", "mc", "gaps"), required=True)
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    {"rejudge": lambda: part_rejudge(a.workers), "mc": lambda: (part_mc(), part_mc(noise=0.0, tag="mc_noise_free"), part_mc(noise=0.0, tag="mc_spread_err", spread_err=1.0)), "gaps": part_gaps}[a.part]()


if __name__ == "__main__":
    main()
