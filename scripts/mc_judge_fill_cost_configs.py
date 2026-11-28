"""BREAK-TEST WITH THE REAL JUDGE: four configurations of cost annualisation
and fill timing, through `loop_background.judge_survivor` on cached series.

  A  today, unchanged.
  B  cost-door annualisation fixed only: the judge's vol uses the SAME bars
     per year as its cost and Sharpe, and bars per year are per asset class
     (equities 6.5h x 252, FX 24h x 5d x 52, crypto 24/7).
  C  delay-aware fills only: every P&L leg fills at the first 15m price at
     least 15 minutes after the signal bar's close (the finest cached grid),
     and reversion families pay one extra spread per round trip (bid-ask
     bounce: a bar-close print after a down move sits at the bid).
  D  B and C together.

SANDBOX. Reuses `scripts/counterfactual_cost_rejudge.py`'s worker initialiser,
which moves every path the loop binds under data/ into a scratch folder
(`adaptive_apex/research/loop_sandbox.py`) and installs the CL-88 pool
witness that refuses any write-open of the live trial pool. Nothing in the
loop's source is edited: B is a source transform of `judge_survivor`
compiled in-process into the loop module's own namespace (one literal,
`math.sqrt(252)` -> `math.sqrt(bars_per_year)`), C is an in-process wrapper
over `run_specifications.single_returns` / `trades_for`.

Determinism: cached bars only (refresh=False), the loop's own seeds, a seeded
sample, ordered hand-back (imap). The `_ema` cache is cleared before every
cell so the result cannot depend on worker scheduling (see the EMA part).

Usage:
  py -3.14 scripts/mc_judge_fill_cost_configs.py --part judge --workers 12
  py -3.14 scripts/mc_judge_fill_cost_configs.py --part ema
"""
from __future__ import annotations

import argparse
import bisect
import collections
import gc
import inspect
import json
import math
import os
import pathlib
import random
import sys
import textwrap
import time
from datetime import datetime
from multiprocessing import Pool

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

OUT = REPO / "artifacts" / "data_requirements_2026-10-08" / "judge_configs"
SEED = 20261008
INTERVALS = ("15m", "1h", "4h", "8h", "1d")
#: B's bars per year, per class and interval. CHOSEN A PRIORI from the
#: trading calendar named in the brief: equities 6.5h x 252 sessions, FX
#: 24h x 5d x 52 weeks, crypto 24h x 365.
HOURS = {"eq": 6.5 * 252, "fx": 24 * 5 * 52, "cc": 24 * 365}
DAYS = {"eq": 252, "fx": 260, "cc": 365}
PER_HOUR = {"15m": 4, "1h": 1, "4h": 0.25, "8h": 0.125}
#: reversion = the loop's own shapes "stretch" and "oscillator_extreme"
#: (read from loop_background.KU_HYPS / known_knowns at run time).
REVERSION_SHAPES = ("stretch", "oscillator_extreme")


def class_of(sym: str) -> str:
    return "cc" if sym.endswith(".CC") else "fx" if sym.endswith(".FOREX") else "eq"


def bpy_b(cls: str, iv: str) -> float:
    return DAYS[cls] if iv == "1d" else HOURS[cls] * PER_HOUR[iv]


def _mins(ts: str) -> int:
    fmt = "%Y-%m-%d %H:%M" if " " in ts else "%Y-%m-%d"
    return int(datetime.strptime(ts, fmt).timestamp() // 60)


# ------------------------------------------------------------- sample
def build_sample(per_stratum: int, seed: int):
    import loop_background as lb
    import counterfactual_cost_rejudge as crr
    uni = crr._universe()
    fam_to_eff = {}
    for eff, fam in lb.EFFECTS:
        fam_to_eff.setdefault(fam, eff)
    judged = collections.defaultdict(set)
    with open(REPO / "data" / "loop_state" / "bg_progress.jsonl", encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not str(r.get("outcome", "")).startswith("judged"):
                continue
            parts = str(r.get("cell", "")).split("|")
            if len(parts) < 2:
                continue
            iv = parts[2][1:] if len(parts) > 2 and parts[2].startswith("@") else "1d"
            sym, eff = parts[0], parts[1]
            if sym not in uni or iv not in INTERVALS:
                continue
            if not (REPO / "data" / "cache" / f"{sym.replace('.', '_')}_15m.csv").exists():
                continue
            judged[(iv, class_of(sym))].add((sym, eff, iv))
    rng = random.Random(seed)
    cells = []
    for key in sorted(judged):
        pool = sorted(judged[key])
        rng.shuffle(pool)
        by_fam = collections.defaultdict(list)
        for c in pool:
            by_fam[c[1]].append(c)
        fams = sorted(by_fam)
        rng.shuffle(fams)
        pick = []
        while len(pick) < per_stratum and any(by_fam.values()):
            for f in fams:
                if by_fam[f] and len(pick) < per_stratum:
                    pick.append(by_fam[f].pop(0))
        cells += [(c, "sample") for c in pick]
    passing = set()
    with open(REPO / "data" / "loop_state" / "bg_passes.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                passing.add((r["instrument"], fam_to_eff[r["family"]], r.get("interval") or "1d"))
    have = {c for c, _ in cells}
    for c in sorted(passing):
        if c in have:
            cells = [(x, "pass+sample" if x == c else t) for x, t in cells]
        else:
            cells.append((c, "pass"))
    return cells, {f"{k[0]}|{k[1]}": len(v) for k, v in sorted(judged.items())}, sorted(passing)


# ------------------------------------------------------------- worker
_W = {}
_DELTA = {"map": None}
FORCE = os.environ.get("JC_FORCE_JUDGE") == "1"


def _patched_judge(lb):
    """B: judge_survivor with the vol annualised by the bars_per_year it is
    handed, compiled into the loop module's own globals (so POOL, STATE and
    every redirected path resolve exactly as the original's do)."""
    src = textwrap.dedent(inspect.getsource(lb.judge_survivor))
    old = "vol_ann = math.sqrt(v_dev) * math.sqrt(252)"
    assert src.count(old) == 1, "the judge's vol line moved; refusing to guess"
    src = src.replace(old, "vol_ann = math.sqrt(v_dev) * math.sqrt(bars_per_year)")
    ns = {}
    exec(compile(src, "<judge_survivor:B>", "exec"), lb.__dict__, ns)
    return ns["judge_survivor"]


def _install_fill_wrappers(rs):
    orig_sr, orig_tf = rs.single_returns, rs.trades_for

    def single_returns(per, family, params, cost):
        dm = _DELTA["map"]
        if dm is None:
            return orig_sr(per, family, params, cost)
        fn = rs.SINGLE[family]
        positions, n_bars = {}, max(len(s) for s in per.values())
        for t, s in per.items():
            pos, seq = 0, {}
            for i in range(rs.WARMUP, len(s)):
                pos = fn(s, i, params, pos)
                seq[i] = pos
            positions[t] = seq
        out = []
        for i in range(rs.WARMUP, n_bars):
            day, k = 0.0, 0
            for t, s in per.items():
                if i >= len(s) or i < 1:
                    continue
                held = positions[t].get(i - 1, 0)
                r = (math.log(s[i][1] / s[i - 1][1]) + dm.get(s[i][0], 0.0)
                     - dm.get(s[i - 1][0], 0.0)) if held else 0.0
                if positions[t].get(i, 0) != held:
                    r -= cost / 2
                day += r
                k += 1
            if k:
                out.append(day / k)
        return out

    def trades_for(per, ticker, family, params, cost):
        dm = _DELTA["map"]
        trades, closes = orig_tf(per, ticker, family, params, cost)
        if dm is None:
            return trades, closes
        s = per[ticker]
        for t in trades:
            for leg, sign in (("entry", 1), ("exit", -1)):
                i = t[f"{leg}_bar_index"]
                t[f"{leg}_fill_price"] = (s[i][1] * math.exp(dm.get(s[i][0], 0.0))
                                          * (1 + sign * cost / 2))
        return trades, closes

    rs.single_returns, rs.trades_for = single_returns, trades_for


def _digest(xs):
    import hashlib
    import struct
    xs = list(xs)
    return hashlib.sha256(struct.pack(f"{len(xs)}d", *xs)).hexdigest()


def _install_memo(lb, rs):
    """SPA and path_risk are seeded and pure in their inputs, and A/B (and
    C/D) hand them identical returns: compute once, reuse. A memo hit is a
    byte-identical input, so the verdict cannot change by it."""
    spa0, pr0 = rs.spa_test, lb.path_risk
    memo = {}

    def spa_test(*, candidate, candidate_returns, pool_returns, block_length, resamples, seed):
        # the candidate's NAME is a label (B/D carry their own trial id);
        # the bootstrap reads only the returns, the pool, the block and the seed
        key = ("spa", _digest(candidate_returns),
               tuple((k, _digest(v)) for k, v in sorted(pool_returns.items())),
               block_length, resamples, seed)
        if key not in memo:
            memo[key] = spa0(candidate=candidate, candidate_returns=candidate_returns,
                             pool_returns=pool_returns, block_length=block_length,
                             resamples=resamples, seed=seed)
        return memo[key]

    def path_risk(returns, *a, **k):
        key = ("pr", _digest(returns), a, tuple(sorted(k.items())))
        if key not in memo:
            memo[key] = pr0(returns, *a, **k)
        return memo[key]

    rs.spa_test, lb.path_risk = spa_test, path_risk
    return memo


def _init(scratch_dir, run_on):
    import counterfactual_cost_rejudge as crr
    crr._init_worker(scratch_dir, 0.0, "JC", run_on)   # sandbox + CL-88 witness
    W = crr._W
    lb, rs = W["lb"], W["rs"]
    _install_fill_wrappers(rs)
    memo = _install_memo(lb, rs)
    from adaptive_apex.prospecting.cost_coverage import (band_from_block,
                                                         resolve_block_for_symbol)
    from adaptive_apex.execution.spread_estimate import roll_spread_bps
    import yaml
    uni = yaml.safe_load((REPO / "config" / "instrument_universe.yaml").read_text(encoding="utf-8"))
    cls_name = {}
    for cname, rows in (uni or {}).items():
        for r in rows or []:
            if isinstance(r, dict) and r.get("symbol"):
                cls_name[r["symbol"]] = cname
    shapes = {}
    for eff, fam in lb.EFFECTS:
        if eff == "faber_sma":
            shapes[eff] = "ma_cross"
        elif eff in lb.KU_HYPS:
            shapes[eff] = lb.KU_HYPS[eff][0]
        else:
            shapes[eff] = lb.known_knowns.by_name(eff).shape
    _W.update(W=W, crr=crr, lb=lb, rs=rs, judge_A=lb.judge_survivor,
              judge_B=_patched_judge(lb), blocks=lb.cost_blocks_for(run_on),
              band_from_block=band_from_block, resolve=resolve_block_for_symbol,
              roll=roll_spread_bps, cls_name=cls_name, shapes=shapes, run_on=run_on,
              scratch=scratch_dir, force=FORCE, memo=memo)


def _cost_for(sym, spec):
    lb = _W["lb"]
    blk = _W["resolve"](_W["blocks"], symbol=sym, trade_via=spec.get("trade_via")).block
    if blk is not None and blk.get("round_trip") is not None:
        return float(blk["round_trip"]), "block:" + str(blk["source"]), blk
    cname = _W["cls_name"].get(sym) or ("forex" if sym.endswith(".FOREX") else
                                        "crypto" if sym.endswith(".CC") else None)
    return lb.CLASS_COST.get(cname, lb.DEFAULT_COST), f"class_interim:{cname}", None


def _spread_rt(blk, fine):
    """One full spread, as a round-trip fraction. Crypto: the published
    block's round trip less its two taker legs (the venue's own book).
    Elsewhere: the estate's Roll estimator on the last 2,000 15m closes
    (the estimator the registry's US-equity spreads were derived with)."""
    if blk is not None and blk.get("round_trip_bps") is not None:
        tier = str(blk.get("tier", ""))
        try:
            fee = float(tier.split("taker")[1].split("bps")[0])
            return max(float(blk["round_trip_bps"]) - 2 * fee, 0.0) / 1e4, "block book"
        except (IndexError, ValueError):
            pass
    closes = [v for _, v in fine[-2000:]]
    if len(closes) >= 4:
        bps, _ = _W["roll"](closes)
        return bps / 1e4, "Roll on 15m closes"
    return 0.0, "none"


def _delta_map(series, iv, fine):
    """date -> log(fill / signal close): fill = the first 15m close at least
    15 minutes after the signal bar's close. 4h/8h are hourly[k-1::k], so
    their close is the last hourly bar's close (stamp + 60)."""
    fm = [_mins(t) for t, _ in fine]
    span = {"15m": 15, "1h": 60, "4h": 60, "8h": 60, "1d": 1440}[iv]
    dm, covered, exact = {}, 0, 0
    for d, c in series:
        close_t = _mins(d) + span if iv != "1d" else _mins(d) + 1440
        j = bisect.bisect_left(fm, close_t) - 1
        if j < 0 or j + 1 >= len(fm) or fm[j] < close_t - span:
            continue
        if fm[j + 1] - fm[j] > 4 * 1440:
            continue
        dm[d] = math.log(fine[j + 1][1] / fine[j][1])
        covered += 1
        if abs(fine[j][1] - c) <= 1e-9 * max(c, 1.0):
            exact += 1
    return dm, {"covered": covered, "bars": len(series), "close_matches_fine": exact}


def _pipeline(sym, eff, family, iv, series, labels, cost, band, dm, tag, run_on, force=False):
    """The loop's cell path after preparation: toll (with the R6 band),
    screen, spawn, two-attempt pilot. Returns (stage, trips, candidate)."""
    lb, rs, crr = _W["lb"], _W["rs"], _W["crr"]
    _DELTA["map"] = dm
    dmg = dm or {}
    candidate = rs.GRIDS[family][1]
    net = rs.single_returns({sym: series}, family, candidate, cost)
    dated = [(series[i][0], net[i - rs.WARMUP]) for i in range(rs.WARMUP, len(series))]
    dated = [(d, r) for d, r in dated if d in labels]
    dev_n = crr.boundary_for_dated(dated).index
    fn = rs.SINGLE[family]
    pos, posmap, flips = 0, {}, 0
    for i in range(rs.WARMUP, len(series)):
        nxt = fn(series, i, candidate, pos)
        flips += nxt != pos
        pos = nxt
        posmap[i] = pos
    trips_bar = (flips / len(posmap)) if posmap else 0.0
    trips_bar = trips_bar or lb.TURNOVER.get(family, 0.02)
    min_trades, min_basis = lb.min_trades_for(family)
    pool_ids = _W["W"]["pool_ids"]
    if eff == "faber_sma":
        shape, cite = "ma_cross", lb.FABER_HYP
    elif eff in lb.KU_HYPS:
        shape, _w, cite = lb.KU_HYPS[eff]
    else:
        e = lb.known_knowns.by_name(eff)
        shape, cite = e.shape, e.citation

    def _spawn(sid):
        st = lb.spawn(lb.POOL, strategy_id=sid, spawned_on=run_on, shape=shape,
                      convention_cutoff="2026-08-25", instrument=sym, bar_size=iv,
                      origin="mechanism-cited",
                      origin_reference=f"JUDGE-CONFIG break-test (scratch pool); {cite}",
                      mechanism_stated=True, route="harness",   # F05 (creation_route)
                      e_fields={**lb.E_COMMON, **lb.E_FIELDS[family]})
        pool_ids.add(sid)
        return st

    info = {}

    def _exit(stage):
        if not force:
            return stage, None, candidate, info
        sid = crr.spawn_id(tag + "F", (sym, eff, iv))
        if sid not in pool_ids:
            _spawn(sid)
        return "forced:" + stage, (sid, trips_bar), candidate, info
    if lb.window_bars_for(minimum_trades=min_trades, trips_per_bar=trips_bar) > dev_n:
        return _exit("infeasible")
    iidx = {d: i for i, (d, _) in enumerate(series)}

    def rr(i):
        return (math.log(series[i][1] / series[i - 1][1]) + dmg.get(series[i][0], 0.0)
                - dmg.get(series[i - 1][0], 0.0))
    gross_dev = sum(rr(iidx[d]) for d, _ in dated[:dev_n]
                    if iidx[d] > rs.WARMUP and posmap.get(iidx[d] - 1))
    capture = gross_dev / max(trips_bar * max(dev_n, 1) / 2, 1e-9)
    info.update(capture_bps=round(capture * 1e4, 2), trips_bar=trips_bar)
    if band is not None:
        from adaptive_apex.research.cost_abstain import cost_verdict
        if cost_verdict(edge_bps=capture * 1e4, band=band).not_sure:
            return _exit("cost_abstain")
    if capture < 1.0 * cost:
        return _exit("toll")
    on_r, off_r = [], []
    for d, _ in dated[:dev_n]:
        i = iidx[d]
        if i > rs.WARMUP:
            (on_r if posmap.get(i - 1) else off_r).append(rr(i))
    if len(on_r) < 2 or len(off_r) < 2 or not (sum(on_r) / len(on_r) > sum(off_r) / len(off_r)):
        return _exit("screen_absent")
    sid = crr.spawn_id(tag, (sym, eff, iv))
    strategy = _spawn(sid)
    in_sample = dated[:dev_n]
    plabels = {d: labels[d] for d, _ in in_sample}
    trips = trips_bar
    for attempt in ("apriori", "measured"):
        try:
            pilot = lb.run_pilot(lb.POOL, strategy=strategy,
                                 in_sample_returns=[r for _, r in in_sample],
                                 holdout_start_index=dev_n, minimum_trades=min_trades,
                                 minimum_trades_provenance=min_basis,
                                 trips_per_bar=trips, regime_labels=plabels, run_on=run_on)
        except lb.PilotRefused:
            return _exit("pilot_refused")
        if pilot.outcome == "continue":
            return "judge", (sid, pilot.completed_trades / pilot.window_bars), candidate, info
        if attempt == "measured" or pilot.regimes_spanned < 2 or pilot.completed_trades == 0:
            return _exit("pilot_killed")
        measured = pilot.completed_trades / pilot.window_bars
        sid = sid + "R"
        strategy = lb.respawn(lb.POOL, predecessor=strategy, new_strategy_id=sid,
                              spawned_on=run_on,
                              origin_reference=strategy.origin_reference + f"; measured respawn {measured:.5f}")
        pool_ids.add(sid)
        trips = measured
    return _exit("pilot_killed")


def _summ(row):
    doors = row.get("g1_doors", {})
    return {"judgement": row.get("judgement"), "final": bool(row.get("final_pass")),
            "g1_state": row.get("g1_state"),
            "failed_doors": sorted(k for k, v in doors.items() if v == "FAILED"),
            "cannot_doors": sorted(k for k, v in doors.items() if v == "CANNOT_EVALUATE"),
            "kc4_pass": row.get("kc4_pass"), "kc4_p": row.get("kc4_spa_p"),
            "cost_door": {k: (row.get("g1_door_values") or {}).get("cost_speed_limit", {}).get(k)
                          for k in ("value", "threshold")}}


def _clear_ema(rs):
    if not _W.get("no_clear"):
        rs._ema.__defaults__[0].clear()


def _one(item, configs="ABCD"):
    (sym, eff, iv), origin = item
    W, lb, rs = _W["W"], _W["lb"], _W["rs"]
    if not W.get("proven"):
        return {"cell": [sym, eff, iv], "error": "ISOLATION NOT PROVEN"}
    out = {"cell": [sym, eff, iv], "origin": origin, "class": class_of(sym)}
    _W["memo"].clear()
    try:
        _clear_ema(rs)
        family = dict(lb.EFFECTS).get(eff)
        spec = W["universe"].get(sym)
        run_on = _W["run_on"]
        series = W["get_bars"](spec, interval=iv, fetched_on=run_on, refresh=False)
        if sym in lb.TRUNCATE:
            series = [x for x in series if x[0] >= lb.TRUNCATE[sym]]
        fine = W["get_bars"](spec, interval="15m", fetched_on=run_on, refresh=False)
        if not series or len(series) < 504:
            out["stage"] = "short"
            return out
        labels = W["labels"]([{"ts": d, "close": p} for d, p in series])
        cost, csrc, blk = _cost_for(sym, spec)
        band = _W["band_from_block"](blk) if blk is not None else None
        cls = class_of(sym)
        dm, cov = _delta_map(series, iv, fine)
        rev = _W["shapes"].get(eff) in REVERSION_SHAPES
        spread, ssrc = _spread_rt(blk, fine) if rev else (0.0, "not reversion")
        out.update(family=family, cost_rt_bps=cost * 1e4, cost_source=csrc, bars=len(series),
                   delay_coverage=cov, reversion=rev, spread_rt_bps=round(spread * 1e4, 2),
                   spread_source=ssrc, bpy_A=lb.BARS_PER_YEAR[iv], bpy_B=bpy_b(cls, iv))
        for fill, dmap, c in (("close", None, cost), ("delay", dm, cost + spread)):
            if fill == "delay" and not set(configs) & set("CD"):
                continue
            _clear_ema(rs)
            try:
                stage, got, cand, info = _pipeline(sym, eff, family, iv, series, labels, c,
                                                   band, dmap, f"JC{fill}", run_on,
                                                   force=_W.get("force", False))
                for fixed, cfg in ((False, "A" if fill == "close" else "C"),
                                   (True, "B" if fill == "close" else "D")):
                    if cfg not in configs:
                        continue
                    rec = {"stage": stage, **info}
                    if stage == "judge" or stage.startswith("forced:"):
                        sid, trips = got
                        judge = _W["judge_B"] if fixed else _W["judge_A"]
                        bpy = bpy_b(cls, iv) if fixed else lb.BARS_PER_YEAR[iv]
                        _DELTA["map"] = dmap
                        # the F25 ledger is in-memory (RunningScoreLedger) and
                        # refuses a second initialisation of one strategy id;
                        # each configuration is a separate counterfactual judgement
                        lb._F25_LEDGER = type(lb._F25_LEDGER)()
                        _clear_ema(rs)
                        # B / D are separate trials (the registry refuses a second
                        # resolution of one batch id, rightly): own id per config
                        if fixed:
                            sid = f"{sid}-{cfg}"
                        final, row = judge(sid, family, sym, series, labels, c, trips, cand,
                                           run_on, W["pool_ids"], f"judge-config {cfg}",
                                           interval=iv, bars_per_year=bpy,
                                           capture_per_trip_bps=info.get("capture_bps"))
                        rec.update(_summ(row))
                    out[cfg] = rec
            finally:
                _DELTA["map"] = None
    except Exception as exc:                       # noqa: BLE001
        import traceback
        out["error"] = f"{type(exc).__name__}: {exc}"[:300]
        out["traceback"] = traceback.format_exc()[-1200:]
    finally:
        pw = W["pw"]
        proof = pw.isolation_proof(lb, W["data_root"], W["live_pool"])
        pw.write_proof(_W["scratch"], proof)
        W["proven"] = bool(proof["proven"])
    return out


# ------------------------------------------------------------- driver
def verdict(rec, forced=False):
    """Live path: a screened cell reads SCREENED. forced=True: the judge's
    own verdict whatever the screens said."""
    if rec is None:
        return "ERROR"
    if rec.get("stage") != "judge" and not (forced and "judgement" in rec):
        return "SCREENED:" + rec.get("stage", "?")
    if rec.get("final"):
        return "PASSED"
    j = rec.get("judgement")
    return "CANNOT_EVALUATE" if j == "CANNOT_EVALUATE" else "FAILED"


def tabulate(rows, forced=False):
    t = {}
    for r in rows:
        if "error" in r and "A" not in r:
            continue
        iv = r["cell"][2]
        for cfg in "ABCD":
            rec = r.get(cfg)
            v = verdict(rec, forced)
            key = f"{cfg}|{iv}"
            d = t.setdefault(key, {"PASSED": 0, "FAILED": 0, "CANNOT_EVALUATE": 0,
                                   "screened": collections.Counter(), "doors": collections.Counter(),
                                   "kc4_fail": 0, "flip_in": 0, "flip_out": 0})
            if v.startswith("SCREENED"):
                d["screened"][v.split(":")[1]] += 1
            elif v in d:
                d[v] += 1
            if rec and "judgement" in rec and (forced or rec.get("stage") == "judge"):
                for x in rec.get("failed_doors", []):
                    d["doors"][x] += 1
                if rec.get("kc4_pass") is False:
                    d["kc4_fail"] += 1
            a = verdict(r.get("A"), forced) == "PASSED"
            if v == "PASSED" and not a:
                d["flip_in"] += 1
            if a and v != "PASSED":
                d["flip_out"] += 1
    return {k: {**v, "screened": dict(v["screened"]), "doors": dict(v["doors"])}
            for k, v in sorted(t.items())}


def run_judge(args):
    OUT.mkdir(parents=True, exist_ok=True)
    # CL-232 (F66 second fold, 2026-10-14): the sandbox is WORKING files, so it lives
    # outside the repository; under the record folder a commit swept it and the next
    # run's unlink read as record deletions.
    from adaptive_apex.governance import gate_report
    scratch = gate_report.ScratchRun("data_requirements_2026-10-08/judge_configs/scratch").start()
    cells, strata, passing = build_sample(args.per_stratum, args.seed)
    if args.limit:
        cells = cells[:args.limit]
    def _size(c):
        f = REPO / "data" / "cache" / f"{c[0][0].replace('.', '_')}_{'1h' if c[0][2] in ('4h', '8h') else c[0][2] if c[0][2] != '1d' else 'daily'}.csv"
        return -(f.stat().st_size if f.exists() else 0)
    order = sorted(range(len(cells)), key=lambda k: (_size(cells[k]), k))
    t0 = time.time()
    rows = []
    with Pool(args.workers, initializer=_init, initargs=(str(scratch), args.recorded_on)) as pool, \
            open(OUT / "rows.jsonl", "w", encoding="utf-8") as fh:
        for n, r in enumerate(pool.imap(_one, [cells[k] for k in order], chunksize=1), 1):
            rows.append(r)
            fh.write(json.dumps(r, default=str) + "\n")
            fh.flush()
            if n % 10 == 0 or n == len(cells):
                print(f"{n}/{len(cells)} {(time.time()-t0)/60:.1f} min", flush=True)
    pos = {tuple(c): k for k, (c, _) in enumerate(cells)}
    rows.sort(key=lambda r: pos[tuple(r["cell"])])
    (OUT / "rows.jsonl").write_text("".join(json.dumps(r, default=str) + chr(10) for r in rows),
                                    encoding="utf-8")

    def _flood(forced):
        out = []
        for r in rows:
            if verdict(r.get("B"), forced) == "PASSED" and verdict(r.get("A"), forced) != "PASSED":
                out.append({"cell": r["cell"], "D": verdict(r.get("D"), forced),
                            "C": verdict(r.get("C"), forced),
                            "D_failed_doors": (r.get("D") or {}).get("failed_doors"),
                            "D_kc4": (r.get("D") or {}).get("kc4_pass")})
        return out
    flood = {"live_path": _flood(False), "forced_judge": _flood(True)}
    pass_cells = {tuple(p) for p in passing}
    pass_rows = [{"cell": r["cell"], **{c: verdict(r.get(c)) for c in "ABCD"},
                  **{c + "_forced": verdict(r.get(c), True) for c in "ABCD"}}
                 for r in rows if tuple(r["cell"]) in pass_cells]
    from adaptive_apex.research import pool_witness as pw
    summary = {"recorded_on": args.recorded_on, "seed": args.seed, "per_stratum": args.per_stratum,
               "cells": len(cells), "judged_population_by_stratum": strata,
               "errors": [r for r in rows if "error" in r],
               "force_judge": os.environ.get("JC_FORCE_JUDGE") == "1",
               "table_live_path": tabulate(rows), "table_forced_judge": tabulate(rows, True),
               "flood_B_new_passes": flood,
               "currently_passing_cells": pass_rows,
               "isolation": pw.combine_proofs(pw.read_proofs(scratch)),
               "elapsed_min": round((time.time() - t0) / 60, 1)}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("cells", "flood_B_new_passes", "isolation")},
                     indent=1, default=str)[:4000])


# ------------------------------------------------------------- EMA part
def run_ema(args):
    """Is `_ema`'s (id(s), n) cache ever stale in the loop's own call pattern?
    Replays it: per instrument, a fresh series list (as `get_bars` returns),
    every macd / ema-crossover candidate walked bar by bar, then the judge's
    `trades_for` on `series[:dev_end_i]` (a fresh slice per call). Every
    `_ema` return is compared with a cache-free recomputation."""
    import run_specifications as rs
    import loop_background as lb
    import counterfactual_cost_rejudge as crr
    from adaptive_apex.data_vendors.market_data import get_bars
    uni = crr._universe()
    real_ema = rs._ema
    cache = real_ema.__defaults__[0]
    stats = collections.Counter()
    examples = []
    cur = {"tag": None}
    truth_cache = {}

    def truth(s, n):
        key = (cur["tag"], n, len(s), s[0][0], s[-1][0])
        if key not in truth_cache:
            vals = [None] * len(s)
            if len(s) >= n:
                vals[n - 1] = sum(v for _, v in s[:n]) / n
                a = 2.0 / (n + 1.0)
                for j in range(n, len(s)):
                    vals[j] = a * s[j][1] + (1 - a) * vals[j - 1]
            truth_cache[key] = vals
        return truth_cache[key]

    def checked(s, i, n, cache=cache):
        got = real_ema(s, i, n)
        want = truth(s, n)[i] if i < len(s) else None
        stats["calls"] += 1
        if (got is None) != (want is None) or (got is not None and abs(got - want) > 1e-9 * abs(want)):
            stats["stale"] += 1
            if len(examples) < 8:
                examples.append({"where": cur["tag"], "i": i, "n": n, "got": got, "want": want})
        return got

    rs._ema = checked
    rng = random.Random(args.seed)
    syms = sorted(s for s in uni if (REPO / "data" / "cache" / f"{s.replace('.', '_')}_1h.csv").exists())
    syms = sorted(rng.sample(syms, min(args.ema_symbols, len(syms))))
    ema_fams = [("macd", p) for p in rs.GRIDS["macd"][0]] + \
               [("ma_crossover", p) for p in rs.GRIDS["ma_crossover"][0] if p.get("mode") == "ema"]
    per_iv = collections.Counter()
    for iv in ("1d", "4h", "1h"):
        for sym in syms:
            try:
                series = get_bars(uni[sym], interval=iv, fetched_on=args.recorded_on, refresh=False)
            except Exception:
                continue
            if not series or len(series) < 504:
                continue
            series = series[-3000:] if iv != "1d" else series   # bounded, a fresh list
            before = stats["stale"]
            for fam, p in ema_fams:
                fn = rs.SINGLE[fam]
                cur["tag"] = f"{sym}@{iv} full {fam} {p}"
                pos = 0
                for i in range(rs.WARMUP, len(series)):
                    pos = fn(series, i, p, pos)
                for cut in (len(series) * 2 // 3, len(series) // 2):
                    cur["tag"] = f"{sym}@{iv} slice[:{cut}] {fam} {p}"
                    rs.trades_for({sym: series[:cut]}, sym, fam, p, 0.001)
            per_iv[iv] += stats["stale"] - before
            del series
            gc.collect()
    rs._ema = real_ema
    res = {"symbols": len(syms), "families": [f"{f} {p}" for f, p in ema_fams],
           "calls": stats["calls"], "stale": stats["stale"], "stale_by_interval": dict(per_iv),
           "examples": examples, "cache_entries_end": len(cache),
           "cache_source": inspect.getsource(real_ema).split('"""')[-1].strip()}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ema_cache_test.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "cache_source"}, indent=1, default=str))


def run_ema_judge(args):
    """The REAL judge, sequentially, in ONE process, cache never cleared:
    every cell whose family calls `_ema` (macd, ma_crossover), across the
    five intervals, through the loop's cell path and `judge_survivor`. The
    `_ema` cache is instrumented: an ID COLLISION is a call whose key is
    already cached from a list with a different first bar; a STALE return is
    a value that differs from a cache-free recomputation."""
    # CL-232 (F66 second fold, 2026-10-14): the sandbox is WORKING files, so it lives
    # outside the repository; under the record folder a commit swept it and the next
    # run's unlink read as record deletions.
    from adaptive_apex.governance import gate_report
    scratch = gate_report.ScratchRun("data_requirements_2026-10-08/judge_configs/scratch_ema").start()
    _init(str(scratch), args.recorded_on)
    rs = _W["rs"]
    real = rs._ema
    cache = real.__defaults__[0]
    owner, st, ex = {}, collections.Counter(), []

    truth = {}

    def checked(s, i, n):
        key = (id(s), n)
        fp = (s[0][0], s[0][1])
        if key in cache and owner.get(key, fp) != fp:
            st["collision_calls"] += 1          # id reused by a DIFFERENT series
        got = real(s, i, n)
        if len(cache[key]) == len(s):
            owner[key] = fp
        ck = (n, len(s), s[0][0], s[-1][0], s[0][1], s[-1][1])
        vals = truth.get(ck)
        if vals is None:                         # cache-free, once per content
            vals = [None] * len(s)
            if len(s) >= n:
                vals[n - 1] = sum(x for _, x in s[:n]) / n
                a = 2.0 / (n + 1.0)
                for j in range(n, len(s)):
                    vals[j] = a * s[j][1] + (1 - a) * vals[j - 1]
            truth[ck] = vals
        want = vals[i] if i < len(s) else None
        st["checked"] += 1
        if (got is None) != (want is None) or (got is not None and abs(got - want) > 1e-9 * abs(want)):
            st["stale"] += 1
            if len(ex) < 8:
                ex.append({"cell": st.get("cell"), "i": i, "n": n, "got": got, "want": want})
        return got

    rs._ema = checked
    cells, _, _ = build_sample(args.per_stratum, args.seed)
    fam = {e: f for e, f in _W["lb"].EFFECTS}
    cheap = ("1d", "8h", "4h")
    target = [c for c, _ in cells if fam.get(c[1]) in ("macd", "ma_crossover") and c[2] in cheap]
    # widen: every judged macd / ma_crossover cell in the sample strata, seeded
    import loop_background as lb
    extra = []
    with open(REPO / "data" / "loop_state" / "bg_progress.jsonl", encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            p = str(r.get("cell", "")).split("|")
            if str(r.get("outcome", "")).startswith("judged") and len(p) >= 2 and \
                    fam.get(p[1]) in ("macd", "ma_crossover"):
                iv = p[2][1:] if len(p) > 2 and p[2].startswith("@") else "1d"
                extra.append((p[0], p[1], iv))
    extra = sorted(set(e for e in extra if e[2] in cheap) - set(target))
    random.Random(args.seed).shuffle(extra)
    target += extra[:args.ema_symbols]
    per = []
    for c in target:
        st["cell"] = "|".join(c)
        truth.clear()
        before = (st["stale"], st["collision_calls"])
        r = _one_nocl((c, "ema"))
        per.append({"cell": c, "stale": st["stale"] - before[0],
                    "collisions": st["collision_calls"] - before[1],
                    "reached_judge": (r.get("A") or {}).get("stage") == "judge",
                    "A": verdict(r.get("A")), "error": r.get("error")})
    rs._ema = real
    res = {"cells": len(target), "judged": sum(p["reached_judge"] for p in per),
           "checked_values": st["checked"], "stale": st["stale"],
           "collision_calls": st["collision_calls"], "examples": ex, "per_cell": per}
    (OUT / "ema_judge_test.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "per_cell"}, indent=1, default=str))


def _one_nocl(item):
    """`_one` with the per-cell cache clear switched off, A only."""
    _W["no_clear"] = True
    try:
        return _one(item, configs="A")
    finally:
        _W["no_clear"] = False


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--part", choices=("judge", "ema", "ema-judge"), required=True)
    ap.add_argument("--recorded-on", default="2026-10-08")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--per-stratum", type=int, default=7)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--force-judge", action="store_true",
                    help="also hand every screened cell to the judge (recorded as forced:<stage>)")
    ap.add_argument("--ema-symbols", type=int, default=40)
    a = ap.parse_args()
    if a.force_judge:
        os.environ["JC_FORCE_JUDGE"] = "1"
        global FORCE
        FORCE = True
    {"judge": run_judge, "ema": run_ema, "ema-judge": run_ema_judge}[a.part](a)


if __name__ == "__main__":
    main()
