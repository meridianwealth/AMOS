r"""MC gate for F10 `LOOP-COST-INPUT` (fault rows CL-06, CL-09, CL-17, CL-198 and
CL-152's engineering half). Research record; decides nothing; writes only under
`artifacts/f10_cost_input_2026-10-12/`.

    py -3.14 scripts/mc_f10_cost_input.py            # GREEN / RED, exit 0 / 1
    py -3.14 scripts/mc_f10_cost_input.py --reps 400

Every invariant is a claim the build makes about ITSELF, tested on the estate's
own stores and on planted worlds, and each has a PLANT that must go RED if the
invariant is real (research note `research/R-F10-loop-cost-input.md` §5).

  I1  REGISTRY FIRST. Over the whole merged universe, a member is charged from
      the registry IFF T2's own oracle prices it; none the oracle prices falls
      back. Plant: the pre-F10 route (block, else bucket constant) -> RED.
  I2  BUCKET-BLIND. The charged interim depends on what the instrument IS,
      never on the universe bucket it sits in. Plant: key on the bucket -> RED.
  I3  THE fx FLOOR IS A FLOOR. IBKR's published commission at the notional is
      <= every measured fx block and every registered fx cross. Plant: a block
      cheaper than the floor -> RED.
  I4  THE MATCHED INTERIM BEATS THE FLAT CONSTANT on the estate's own measured
      instruments, leave-one-out: it under-charges fewer of them than the flat
      class figure does. Reported at PEER_MIN 3 / 5 / 10. Plant: shuffle the
      peers' kinds -> no advantage.
  I5  THE PIPELINE, on `mc_f10_rulings`' seeded worlds over the CL-65 v2 cells:
      the F10 route (registry all-in at USD 1,000) funds FEWER uneconomic cells
      than today's class constants under both priors, and loses no more
      economic cells than the ideal deployed-size route plus a stated margin.
      Plant: charge every cell zero cost -> uneconomic funded rises.
  I6  CL-09. `r_volume_spike`'s positions are {0, 1} under ==, its exposure
      path is the OLD rule's `bool` path bar for bar, and the cost charged in
      `single_returns` equals 2 x the round trips `trades_for` counts (less one
      for a position still open at the end). Plant: the old countdown rule ->
      RED on the charge count.
  I7  CL-198 / CL-152. On the live stores the drift reader reads no registered
      instrument as ABSENT, and the three ISUS preview rows land inside the
      venue's band. Plants: a band moved off the registry -> DRIFT; two
      registry ids sharing a bare symbol -> AMBIGUOUS; a row with its raw
      response stripped -> UNMEASURED; `known_by` before the ISUS correction
      -> DRIFT against v2.
  I8  CL-06. `open_registration_needs` lists exactly the instruments T2 refused
      for ABSENT, one per instrument. Plant: register one of them on a scratch
      registry -> it drops out.

DETERMINISM: seeds fixed; no clock (dates are constants); two runs must print
the same sha1, which the verdict line names.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import sys
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

OUT = REPO / "artifacts" / "f10_cost_input_2026-10-12"
AS_OF = "2026-10-12"
SEED = 20261012

#: R-24 (addendum 549): every plant MUST alarm and its healthy twin, on the same
#: path, MUST stay quiet; fixed seeds are the ratchet, a fresh one the check.
R24 = {
    "red": [
        "I1 the pre-F10 route (block, else the bucket constant) mismatches T2's oracle",
        "I2 the pre-F10 bucket key prices one fx pair two ways by its bucket",
        "I3 a measured fx block halved below the published-commission floor",
        "I4 crypto imputed from fx peers under-charges more crypto than the matched rule",
        "I5 a zero-cost pipeline funds more uneconomic cells than the ideal route",
        "I6 the OLD countdown rule charges cost on bars that change no exposure",
        "I7 a band moved off the registry -> DRIFT; two ids for one bare symbol -> "
        "AMBIGUOUS; a stripped raw -> UNMEASURED; known_by before the correction -> DRIFT",
        "I8 a refused instrument registered on a scratch registry drops out of the needs",
    ],
    "green": [
        "I1-I8 the F10 route on the same universe, stores and seeded worlds holds",
    ],
    "same_path": ("each plant runs the identical function on the identical inputs "
                  "with one element changed: the route, the key, a block, a peer set, "
                  "the cost column, the rule, a preview row or the registry"),
    "seeds": {"fixed": [20261012, 1, 7],
              "fresh": "--seed with the run day as yyyymmdd (I5's worlds)"},
}


def _universe():
    import yaml
    from adaptive_apex.prospecting.creation_universe_sync import merge_universes
    u = yaml.safe_load((REPO / "config/instrument_universe.yaml").read_text(encoding="utf-8"))
    for p in ("data/prospecting/instrument_universe_synced.yaml",       # R-CL244-5: under data/
              "data/prospecting/instrument_universe_discovered.yaml"):
        f = REPO / p
        if f.exists():
            s = yaml.safe_load(f.read_text(encoding="utf-8"))
            if s:
                u = merge_universes(u, s)
    return u


# ----------------------------------------------------------------- I1 / I2
def i1_i2(lb, cc):
    from adaptive_apex.prospecting.cost_coverage import resolve_block_for_symbol
    from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial
    u = _universe()
    blocks = lb.cost_blocks_for(AS_OF)
    rows, mism_new, mism_old, by_kind_bucket = [], [], [], {}
    for bucket, specs in u.items():
        for spec in specs:
            sym, tv = spec["symbol"], spec.get("trade_via")
            px = 100.0                       # priceability only; I5 prices
            oracle = isinstance(resolve_cost_dial(instrument=sym, on=AS_OF,
                                                  notional_usd=1000.0,
                                                  share_price_usd=px), CostDial)
            rc = cc.registry_cost(sym, as_of=AS_OF, share_price_usd=px)
            route = resolve_block_for_symbol(blocks, symbol=sym, trade_via=tv)
            b = route.block
            old_src = (b["source"] if b is not None and b.get("round_trip") is not None
                       else "class_interim")
            old_rt = (b["round_trip"] if old_src != "class_interim"
                      else lb.CLASS_COST.get(bucket, lb.DEFAULT_COST))
            if rc.priced:
                new_src, new_rt = cc.REGISTRY, rc.round_trip
            elif b is not None and b.get("round_trip") is not None and b.get("source") != cc.REGISTRY:
                new_src = b["source"]
                new_rt = cc.block_round_trip(b, cc.cost_kind(sym, trade_via=tv),
                                             as_of=AS_OF)[0]
            else:
                k = cc.cost_kind(sym, trade_via=tv)
                new_src = "class_interim"
                new_rt = cc.kind_interim(k, symbol=sym, as_of=AS_OF,
                                         crypto_rt=lb.CLASS_COST["crypto"],
                                         equity_rt=lb.DEFAULT_COST,
                                         peers=cc.peer_round_trips(blocks, k, as_of=AS_OF)).round_trip
                by_kind_bucket.setdefault((k, bucket), set()).add(round(new_rt * 1e4, 6))
            if oracle != (new_src == cc.REGISTRY):
                mism_new.append(sym)
            if oracle != (old_src == cc.REGISTRY):
                mism_old.append(sym)
            rows.append({"sym": sym, "bucket": bucket, "oracle_priced": oracle,
                         "old": [old_src, round(old_rt * 1e4, 2)],
                         "new": [new_src, round(new_rt * 1e4, 2)]})
    priced = [r for r in rows if r["oracle_priced"]]
    # I2: within one kind, the interim may vary only through the symbol's own
    # fx floor (it is per-symbol) — never by bucket. Compare crypto/equity
    # interims across buckets.
    bucket_dependent = []
    for kind in ("crypto", "equity", "unknown", "commodity"):
        vals = {bk: v for (k, bk), v in by_kind_bucket.items() if k == kind}
        flat = set().union(*vals.values()) if vals else set()
        if len(flat) > 1:
            bucket_dependent.append({kind: {bk: sorted(v) for bk, v in vals.items()}})
    # plant: the pre-F10 bucket key — the same symbol in two buckets
    plant_bucket = (lb.CLASS_COST.get("forex", lb.DEFAULT_COST)
                    != lb.CLASS_COST.get("equities_singles", lb.DEFAULT_COST))
    moved = [r for r in rows if r["old"] != r["new"]]
    return {
        "universe": len(rows), "oracle_priced": len(priced),
        "priced_table": [{"sym": r["sym"], "bucket": r["bucket"], "before": r["old"],
                          "after": r["new"]} for r in priced],
        "I1_mismatch_after": mism_new, "I1_mismatch_before": mism_old,
        "I1_GREEN": not mism_new, "I1_plant_old_route_RED": bool(mism_old),
        "I2_bucket_dependent_interims": bucket_dependent,
        "I2_GREEN": not bucket_dependent,
        "I2_plant_bucket_key_RED": plant_bucket,
        "moved": len(moved),
        "moved_by_change": _tally((tuple(r["old"][:1]) + tuple(r["new"][:1]),
                                   r["bucket"]) for r in moved),
        "rows_sample": rows[:5],
    }


def _tally(items):
    out = {}
    for it in items:
        k = " | ".join(map(str, it))
        out[k] = out.get(k, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


# ----------------------------------------------------------------- I3 / I4
def i3_i4(lb, cc):
    from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial
    blocks = lb.cost_blocks_for(AS_OF)
    fx = {k: v for k, v in blocks.items()
          if isinstance(v, dict) and v.get("asset_class") == "forex"
          and v.get("source") == "venue_measurement" and v.get("round_trip") is not None}
    viol = []
    for k, v in fx.items():
        fl = cc.kind_interim("fx", symbol=k, as_of=AS_OF, crypto_rt=0.016,
                             equity_rt=0.001102).round_trip
        carried = cc.block_round_trip(v, "fx", as_of=AS_OF)[0]
        if fl > carried + 1e-12:
            viol.append((k, fl * 1e4, carried * 1e4))
    for x in ("CHFZAR.FOREX", "CHFSGD.FOREX", "MXNZAR.FOREX"):
        d = resolve_cost_dial(instrument=x, on=AS_OF, notional_usd=cc.CREATION_NOTIONAL_USD)
        fl = cc.kind_interim("fx", symbol=x, as_of=AS_OF, crypto_rt=0.016,
                             equity_rt=0.001102).round_trip
        if isinstance(d, CostDial) and fl * 1e4 > d.at_notional["total_round_trip_bps"] + 1e-9:
            viol.append((x, fl * 1e4, d.at_notional["total_round_trip_bps"]))
    plant_viol = 1 if (0.5 * min(cc.block_round_trip(v, "fx", as_of=AS_OF)[0] for v in fx.values())
                       < cc.kind_interim("fx", symbol="EURUSD.FOREX", as_of=AS_OF,
                                         crypto_rt=0.016, equity_rt=0.001102).round_trip) else 0
    # I4 leave-one-out over the measured population of each kind
    flat = {"crypto": lb.CLASS_COST["crypto"], "fx": lb.CLASS_COST["forex"]}
    loo = {}
    for kind in ("crypto", "fx"):
        pts = sorted((k, cc.block_round_trip(v, kind, as_of=AS_OF)[0])
                     for k, v in blocks.items()
                     if isinstance(v, dict) and v.get("source") == "venue_measurement"
                     and v.get("round_trip") is not None
                     and cc._BLOCK_CLASS_TO_KIND.get(str(v.get("asset_class"))) == kind)
        res = {"n": len(pts)}
        for pm in (3, 5, 10):
            under_m, under_f, err_m, err_f = 0, 0, [], []
            for i, (k, truth) in enumerate(pts):
                others = [x for j, (_, x) in enumerate(pts) if j != i]
                old = cc.PEER_MIN
                cc.PEER_MIN = pm
                try:
                    m = cc.kind_interim(kind, symbol=k if kind == "fx" else "X.CC",
                                        as_of=AS_OF, crypto_rt=lb.CLASS_COST["crypto"],
                                        equity_rt=lb.DEFAULT_COST, peers=others).round_trip
                finally:
                    cc.PEER_MIN = old
                under_m += m < truth
                under_f += flat[kind] < truth
                err_m.append(abs(math.log(m / truth)))
                err_f.append(abs(math.log(flat[kind] / truth)))
            res[f"peer_min_{pm}"] = {
                "matched_undercharges": under_m, "flat_undercharges": under_f,
                "matched_median_abs_log_err": round(statistics.median(err_m), 4) if err_m else None,
                "flat_median_abs_log_err": round(statistics.median(err_f), 4) if err_f else None}
        loo[kind] = res
    i4 = all(v["peer_min_5"]["matched_undercharges"] <= v["peer_min_5"]["flat_undercharges"]
             and (v["peer_min_5"]["matched_median_abs_log_err"] or 0)
             <= (v["peer_min_5"]["flat_median_abs_log_err"] or 0)
             for v in loo.values() if v["n"] >= 6)
    # plant: peers of the WRONG kind (crypto imputed from fx) — must lose its edge
    pts_c = [v["round_trip"] for v in blocks.values() if isinstance(v, dict)
             and v.get("source") == "venue_measurement" and v.get("asset_class") == "crypto"
             and v.get("round_trip") is not None]
    pts_f = [cc.block_round_trip(v, "fx", as_of=AS_OF)[0] for v in fx.values()]
    wrong = cc.kind_interim("crypto", symbol="X.CC", as_of=AS_OF,
                            crypto_rt=0.0, equity_rt=0.0, peers=pts_f).round_trip
    plant_shuffle_under = sum(wrong < t for t in pts_c)
    return {"fx_measured_blocks": len(fx), "I3_violations": viol, "I3_GREEN": not viol,
            "I3_plant_RED": bool(plant_viol), "I4_loo": loo, "I4_GREEN": i4,
            "I4_plant_wrong_kind_undercharges": plant_shuffle_under,
            "I4_plant_RED": plant_shuffle_under > loo["crypto"]["peer_min_5"]["matched_undercharges"]}


# ----------------------------------------------------------------- I5
def i5(cc, reps, seed=SEED):
    import mc_f10_rulings as fr
    import mc_portfolio_risk_thresholds as prt
    cfgs = fr.configs()
    cl65 = json.loads((REPO / "artifacts/cl65_sesoi_2026-10-09/result.json")
                      .read_text(encoding="utf-8"))
    gbpusd = float(cl65["gbpusd"]["value"])
    alone_usd = {s: g * gbpusd for s, g in cl65["sizes"]["alone_gbp"].items()}
    syms = sorted({cf["sym"] for cf in cfgs})
    px = {s: (prt.last_close(s) if s.endswith(".US") else None) for s in syms}
    #: The candidate notionals, FIXED BEFORE MEASURING (R1): the block
    #: convention (USD 1,000), two points inside the ratified framework's
    #: new-cell band (USD ~680-6,550), the ratified per-venue cap (GBP 10,000),
    #: and each instrument's own risk-only size ALONE (CL-65 v2's table).
    options = {"usd_1000": {s: 1000.0 for s in syms},
               "usd_2500": {s: 2500.0 for s in syms},
               "usd_5000": {s: 5000.0 for s in syms},
               "venue_cap_gbp10k": {s: 10000.0 * gbpusd for s in syms},
               "alone_size": alone_usd}
    cost_bps = {name: {s: cc.registry_cost(s, as_of=AS_OF, share_price_usd=px[s],
                                           notional_usd=n[s]).round_trip * 1e4
                       for s in syms} for name, n in options.items()}
    rng = np.random.default_rng(seed)
    W = fr.simulate(cfgs, reps, rng)
    per_cfg = len(fr.TRUTH_MULT) * len(fr.HOLDOUT_YEARS) * reps

    def col(table):
        return np.concatenate([np.full(per_cfg, table[cf["sym"]]) for cf in cfgs])

    routes = {"today": (W["c_today"], W["c_today"]),
              "ideal_deployed_size": (W["c"], W["c"]),
              "PLANT_zero_cost": (W["c"] * 0, W["c"] * 0)}
    for name in options:
        c = col(cost_bps[name])
        routes[name] = (c, c)
    out = {"n_worlds": int(len(W["mu"])), "gbpusd": gbpusd,
           "cost_bps_by_option": {k: {s: round(v, 2) for s, v in t.items()}
                                  for k, t in cost_bps.items()},
           "routes": {}}
    for name, (tc, jc) in routes.items():
        toll, funded = fr.pipeline(W, 1.0, toll_cost=tc, judge_cost=jc, recon=False)
        sc = fr.score(W, toll, funded)
        out["routes"][name] = {pn: fr.per_1000(sc["funded_by_truth_multiple"], pr)
                               for pn, pr in fr.PRIORS.items()}
    R = out["routes"]

    def passes(name):
        return all(
            R[name][pn]["uneconomic_funded"] <= R["today"][pn]["uneconomic_funded"]
            and R[name][pn]["economic_funded"]
            >= 0.95 * R["ideal_deployed_size"][pn]["economic_funded"]
            for pn in fr.PRIORS)

    out["rule"] = ("PRE-REGISTERED: adopt the MOST CONSERVATIVE option (highest "
                   "uneconomic-stopping) that keeps >= 95% of the ideal deployed-size "
                   "route's economic cells under BOTH priors and funds no more "
                   "uneconomic cells than today")
    out["option_passes"] = {n: passes(n) for n in options}
    ok_opts = [n for n in options if passes(n)]
    out["adopted"] = (min(ok_opts, key=lambda n: R[n]["null60"]["uneconomic_funded"])
                      if ok_opts else None)
    out["I5_GREEN"] = (out["adopted"] == ADOPTED_NOTIONAL_OPTION
                       and options[ADOPTED_NOTIONAL_OPTION]["AMD.US"] == cc.CREATION_NOTIONAL_USD)
    out["I5_note"] = (f"the build prices at {ADOPTED_NOTIONAL_OPTION!r}; GREEN only if "
                      "the pre-registered rule picks the same option")
    out["I5_plant_RED"] = all(R["PLANT_zero_cost"][pn]["uneconomic_funded"]
                              > R["ideal_deployed_size"][pn]["uneconomic_funded"]
                              for pn in fr.PRIORS)
    return out


#: What the build adopts — the gate is GREEN only if its own pre-registered
#: rule, run on the worlds, picks this same option.
ADOPTED_NOTIONAL_OPTION = "usd_5000"


# ----------------------------------------------------------------- I6
def _old_volume_spike(s, i, p, pos):
    """The PRE-F10 rule, verbatim in behaviour: the countdown IS the position."""
    import run_specifications as rs
    aux = rs.load_aux()
    mult, look, hold = p["mult"], p["look"], p["hold"]
    vol = aux.get(f"vol.{p['ticker']}")
    if not vol or i < look + 1:
        return 0
    d = s[i][0]
    v = vol.get(d)
    if v is None:
        return pos
    hist = [vol[s[j][0]] for j in range(i - look, i) if vol.get(s[j][0])]
    if len(hist) < look // 2:
        return 0
    avg = sum(hist) / len(hist)
    up = s[i][1] > s[i - 1][1]
    if not pos and up and avg > 0 and v >= mult * avg:
        return hold
    if pos:
        return pos - 1 if pos > 1 else 0
    return 0


def _walk(fn, s, p):
    pos, out = 0, []
    import run_specifications as rs
    for i in range(rs.WARMUP, len(s)):
        pos = fn(s, i, p, pos)
        out.append(pos)
    return out


def i6():
    import run_specifications as rs
    prices = rs.load_prices()
    tickers = [t for t in ("SPY", "BTC-USD", "QQQ") if t in prices]
    res, ok, plant_red = [], True, False
    for t in tickers:
        s = sorted(prices[t].items())
        for p in rs.GRIDS["volume_spike"][0]:
            new = _walk(rs.r_volume_spike, s, p)
            old = _walk(_old_volume_spike, s, p)
            vals_ok = all(x == 0 or x == 1 for x in new)
            path_ok = [bool(x) for x in new] == [bool(x) for x in old]
            charges = sum(1 for a, b in zip([0] + new[:-1], new) if a != b)
            charges_old = sum(1 for a, b in zip([0] + old[:-1], old) if a != b)
            trips = len(rs.trades_for({t: s}, t, "volume_spike", p, 0.0)[0])
            open_end = bool(new and new[-1])
            want = 2 * trips - (1 if open_end else 0)
            c_ok = charges == want
            ok &= vals_ok and path_ok and c_ok
            plant_red |= charges_old != want
            res.append({"t": t, "hold": p["hold"], "mult": p["mult"], "trips": trips,
                        "charges": charges, "charges_old_rule": charges_old,
                        "values_01": vals_ok, "path_identical": path_ok})
    return {"cases": res, "I6_GREEN": bool(ok and res), "I6_plant_old_rule_RED": plant_red,
            "cases_run": len(res)}


# ----------------------------------------------------------------- I7
def i7():
    import copy
    from adaptive_apex.execution import venue_fee_measure as v
    from adaptive_apex.execution.cost_registry import build_default_registry
    # CL-443 (2026-10-28, its own act): the gate is FIXED at AS_OF, so each
    # ledger is read as of it - the newest row on or before AS_OF per key, never
    # a later measurement judged against a known-by of AS_OF (AMD.US and
    # EURUSD.FOREX read false ABSENT from 2026-10-20 rows). The criterion is
    # unchanged; only the gate's own date is applied to its live read.
    _all_rows = v._rows
    v._rows = lambda path: [r for r in _all_rows(path)
                            if str(r.get("run_on") or "")[:10] <= AS_OF]
    try:
        rows = v.latest_measurements(str(REPO / "data" / "health"))
    finally:
        v._rows = _all_rows
    # I7 is a fixed historical comparison replay.  CL-553's production query
    # age is tested by mc_f10_late_inputs; do not turn these 2026-10-01 rows
    # into SKIPPED before exercising the join/units/known-by mechanism.
    live = v.drift_vs_registry(rows, on=AS_OF, max_age_days=None)
    reg_ids = {s.instrument_id for s in build_default_registry().schedules}
    false_absent = [x for x in live if x["status"] == "ABSENT"
                    and (x.get("registry_instrument") or x["instrument"]) in reg_ids]
    bare_absent = [x for x in live if x["status"] == "ABSENT"
                   and any(i.split(".")[0] == x["instrument"] for i in reg_ids)]
    isus = [x for x in live if x["instrument"] == "ISUS" and x.get("kind") == "fee"]
    isus_ok = len(isus) == 3 and all(x["status"] == "EQUAL" for x in isus)
    # plants
    prev = [r for r in rows if r.get("source") == "what-if preview" and r["instrument"] == "ISUS"]
    p1 = copy.deepcopy(prev[0])
    p1["raw"]["amount"]["commission"] = "3.00 ... 3.06 GBP"
    moved = v.drift_vs_registry([p1], on=AS_OF,
                                max_age_days=None)[0]["status"]
    p2 = copy.deepcopy(prev[0]); p2["raw"] = {}
    stripped = v.drift_vs_registry([p2], on=AS_OF,
                                   max_age_days=None)[0]["status"]
    early = v.drift_vs_registry([prev[0]], on="2026-10-05",
                                max_age_days=None)[0]
    from adaptive_apex.execution.cost_registry import CostRegistry
    reg = build_default_registry()
    amb = CostRegistry()
    for s in reg.schedules:
        amb.register(s)
    twin = copy.deepcopy(next(s for s in reg.schedules if s.instrument_id == "CHFZAR.FOREX"))
    twin.instrument_id = "CHFZAR.IDEALPRO"
    amb.register(twin)
    bare = next(r for r in rows if r["instrument"] == "CHFZAR")
    ambiguous = v.drift_vs_registry([bare], on=AS_OF, registry=amb,
                                    max_age_days=None)[0]["status"]
    return {"live_line": v.one_line(live), "false_absent": false_absent,
            "bare_symbols_read_absent": bare_absent, "isus_preview_rows": [
                (x["status"], x.get("schedule"), x.get("measured_band"),
                 x.get("registered_money")) for x in isus],
            "I7_GREEN": not false_absent and not bare_absent and isus_ok,
            "plants": {"band_moved": moved, "raw_stripped": stripped,
                       "known_by_before_correction": [early["status"], early.get("schedule")],
                       "two_ids_one_bare_symbol": ambiguous},
            "I7_plants_RED": (moved == "DRIFT" and stripped == "UNMEASURED"
                              and early["status"] == "DRIFT"
                              and ambiguous == "AMBIGUOUS")}


# ----------------------------------------------------------------- I8
#: CL-913 (F10, session A3, 2026-11-30): I8's OWN world. Until then the plant and
#: the invariant read the LIVE `data/tester/t2_status.json`: with no 'cost dial
#: ABSENT' refusal in the store (2026-11-20: 49 rows, 0 refusals) the plant could
#: not fire and `got == refused` held on two empty lists. These are the five
#: instruments T2 had refused for ABSENT in the gate's first record
#: (`artifacts/f10_cost_input_2026-10-12/result.json` at 9f8f39e2,
#: `t2_refused_absent`), derived from data, planted under a temporary root.
I8_WORLD_REFUSED = ("009150.KO", "ABBN.SW", "DPLM.LSE", "MCK.US", "PSO.US")


def _refused_absent(t2):
    """The instruments a T2 status file names as refused for 'cost dial ABSENT'."""
    return sorted({r["why"].split("for '")[1].split("'")[0]
                   for r in (t2.get("status") or {}).values()
                   if r.get("state") == "REFUSED" and "cost dial ABSENT" in str(r.get("why"))
                   and "for '" in str(r.get("why"))})


def i8_world_status(refused):
    """A T2 status file refusing each of `refused` for ABSENT, with a SECOND
    strategy on one of them (one entry per instrument is tested, not assumed), a
    refusal for another reason and a holding row (exactly is tested)."""
    st = {f"PLANT-{n}": {"state": "REFUSED", "why": f"cost dial ABSENT: no cost schedule "
                                                    f"for '{inst}' on any venue"}
          for n, inst in enumerate(refused)}
    if refused:
        st["PLANT-SECOND"] = dict(st[f"PLANT-{len(refused) - 1}"])
    st["PLANT-OTHER"] = {"state": "REFUSED",
                         "why": "data gate: series too short for 'EURUSD.FOREX'"}
    st["PLANT-HOLD"] = {"state": "HOLDING_AT_T1", "why": ""}
    return {"status": st}


def _i8_live(cc, root):
    """The live store, a separate leg: it reports what the store holds and fails
    only on a real disagreement (a T2-origin need no refusal stands behind); with
    no refusal in the store it is vacuous and SAYS so, deciding nothing."""
    f = Path(root) / "data" / "tester" / "t2_status.json"
    if not f.exists():
        return {"read": False, "refused": [], "t2_needs": [], "invented": [],
                "vacuous": True, "holds": None}
    refused = _refused_absent(json.loads(f.read_text(encoding="utf-8")))
    t2_needs = sorted(n["instrument"] for n in cc.open_registration_needs(on=AS_OF, root=str(root))
                      if "T2 refusal" in (n.get("origins") or []))
    invented = [x for x in t2_needs if x not in refused]
    return {"read": True, "refused": refused, "t2_needs": t2_needs, "invented": invented,
            "vacuous": not refused,
            "holds": (not invented) if (refused or invented) else None}


def i8(cc, world=I8_WORLD_REFUSED):
    import tempfile
    with tempfile.TemporaryDirectory(prefix="mc_f10_i8_") as td:
        (Path(td) / "data" / "tester").mkdir(parents=True)
        (Path(td) / "data" / "tester" / "t2_status.json").write_text(
            json.dumps(i8_world_status(tuple(world))), encoding="utf-8")
        w = _i8_world(cc, td)
    live = _i8_live(cc, REPO)
    return {"world": w, "live": live,
            "t2_refused_absent": w["t2_refused_absent"], "open_needs": w["open_needs"],
            "I8_GREEN": w["holds"] and live["holds"] is not False,
            "plant_registered_drops_out": w["plant_registered_drops_out"],
            "I8_plant_RED": w["plant_RED"]}


def _i8_world(cc, root):
    import copy
    from adaptive_apex.execution.cost_registry import CostRegistry, build_default_registry
    t2 = json.loads((Path(root) / "data/tester/t2_status.json").read_text(encoding="utf-8"))
    refused = _refused_absent(t2)
    needs = cc.open_registration_needs(on=AS_OF, root=str(root))
    got = sorted(n["instrument"] for n in needs)
    reg = build_default_registry()
    scratch = CostRegistry()
    for s in reg.schedules:
        scratch.register(s)
    for s in reg.corrections:
        scratch.register(s)
    # the CURRENT version (open-ended), never v1, which closed 2026-09-29 and
    # would make the plant price nothing — found by running it
    # CL-443 (2026-10-28): and the version COVERING AS_OF, never the newest -
    # v3 (effective 2026-10-19) covers nothing on AS_OF, so a plant copied from
    # it could not fire; the same trap the line above records for v1
    tmpl = copy.deepcopy(next(s for s in reg.schedules if s.instrument_id == "CHFZAR.FOREX"
                              and str(s.effective_from) <= AS_OF
                              and (s.effective_to is None or AS_OF < str(s.effective_to))))
    tmpl.instrument_id = refused[0] if refused else "NONE"
    tmpl.schedule_id = "PLANT_REGISTERED"
    scratch.register(tmpl)
    after = sorted(n["instrument"] for n in cc.open_registration_needs(
        on=AS_OF, root=str(root), registry=scratch))
    # CL-913: a world with no refusal holds on nothing; it is VACUOUS, never GREEN
    return {"t2_refused_absent": refused, "open_needs": got, "vacuous": not refused,
            "holds": bool(refused) and got == refused and len(got) == len(set(got)),
            "plant_registered_drops_out": refused[0] not in after if refused else None,
            "plant_RED": bool(refused) and refused[0] not in after}


# ----------------------------------------------------------------- stores
def missing_stores(blocks, fee_rows):
    """CL-913: the live stores I3, I4 and I7 cannot be measured without. A tree
    without them (a worktree) gets a stated UNMEASURED verdict, not a crash in
    `min()` of nothing, and never a GREEN."""
    miss = []
    if not any(isinstance(b, dict) and b.get("asset_class") == "forex"
               and b.get("source") == "venue_measurement" and b.get("round_trip") is not None
               for b in (blocks or {}).values()):
        miss.append("measured fx cost blocks (loop_background.cost_blocks_for: "
                    "data/prospecting/targeting_table.json, data/health/per_instrument_cost.jsonl)")
    if not fee_rows:
        miss.append("venue fee measurements (venue_fee_measure.latest_measurements: data/health)")
    return miss


# ----------------------------------------------------------------- main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--seed", type=int, default=SEED,
                    help="robustness only; the record of the gate is the default seed")
    a = ap.parse_args(argv)
    import loop_background as lb
    from adaptive_apex.research import cell_cost as cc
    from adaptive_apex.execution import venue_fee_measure as _v
    miss = missing_stores(lb.cost_blocks_for(AS_OF),
                          _v.latest_measurements(str(REPO / "data" / "health")))
    if miss:
        print(f"F10 GATE UNMEASURED: no verdict, the stores this gate measures are absent "
              f"under {REPO}: " + "; ".join(miss) + ". Run it where the live stores are.")
        return 1
    res = {"as_of": AS_OF, "seed": a.seed, "reps": a.reps,
           "creation_notional_usd": cc.CREATION_NOTIONAL_USD}
    res["I1_I2"] = i1_i2(lb, cc)
    res["I3_I4"] = i3_i4(lb, cc)
    res["I5"] = i5(cc, a.reps, a.seed)
    res["I6"] = i6()
    res["I7"] = i7()
    res["I8"] = i8(cc)
    greens = {"I1": res["I1_I2"]["I1_GREEN"], "I2": res["I1_I2"]["I2_GREEN"],
              "I3": res["I3_I4"]["I3_GREEN"], "I4": res["I3_I4"]["I4_GREEN"],
              "I5": res["I5"]["I5_GREEN"], "I6": res["I6"]["I6_GREEN"],
              "I7": res["I7"]["I7_GREEN"], "I8": res["I8"]["I8_GREEN"]}
    plants = {"I1": res["I1_I2"]["I1_plant_old_route_RED"],
              "I2": res["I1_I2"]["I2_plant_bucket_key_RED"],
              "I3": res["I3_I4"]["I3_plant_RED"], "I4": res["I3_I4"]["I4_plant_RED"],
              "I5": res["I5"]["I5_plant_RED"], "I6": res["I6"]["I6_plant_old_rule_RED"],
              "I7": res["I7"]["I7_plants_RED"], "I8": res["I8"]["I8_plant_RED"]}
    res["invariants"], res["plants_red"] = greens, plants
    body = json.dumps(res, sort_keys=True, default=str, indent=1)
    sha = hashlib.sha1(body.encode("utf-8")).hexdigest()[:12]
    # CL-205 (F66): a gate's record under artifacts/ is written through
    # `gate_report.write_record`, which never replaces a committed record
    # that says something else. No fallback write path: this commits after F66.
    from adaptive_apex.governance import gate_report as _gr
    _gr.write_record(body, OUT / "result.json")
    green = all(greens.values()) and all(plants.values())
    print(json.dumps({"invariants": greens, "plants_red": plants}, indent=1))
    print(f"F10 GATE {'GREEN' if green else 'RED'}: {sum(greens.values())} of "
          f"{len(greens)} invariants hold, {sum(plants.values())} of {len(plants)} "
          f"plants RED (all {len(plants)} plants ran); sha1 {sha}")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
