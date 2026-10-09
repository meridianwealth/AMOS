r"""CL-41 — the TIERED park: is "worth the data" a signal or a noise-chaser?

    py -3.14 scripts/mc_cl41_tiered_park.py [--seed 20261009] [--reps 2000]

RESEARCH RECORD. Nothing in the estate imports this file and no decision path
reads its artifact (`artifacts/cl41_tiered_park_2026-10-09/`). It does NOT
read the milestone readout or its store: `tests/test_f53_milestone_score.py`
forbids any undeclared reader of that readout, so the milestone proxy below
reads the record measure 3 itself reads (`data/tester/t2_status.json`).

Hussain, verbatim, on CL-41's park line: *"the park line. can we do it so
that its tiered to how well the strategy performs, if we've come across a
strategy or a couple of strategies worth the data, then it should be flagged
as an immediate fix required as it gets us closer to our milestone"*.

The criterion, the worlds and every verdict bar were fixed BEFORE this ran,
in `artifacts/cl41_tiered_park_2026-10-09/preregistration.md`; the script
refuses to run if that file's sha1 differs from PREREG_SHA1.

THE GAP (R3), NAMED: a parked or SHORT cell carries no priority. CL-39
sub-ruling 7 (addendum 665) binds every WAITING ON DATA state to surface as
ONE open item carrying its opportunity cost; nothing yet says which gap is
WORTH fixing first. The proposal tiers candidates by evidence from outside
the cell (a family pass elsewhere) or from its own judged record (a SHORT
near-pass), and lets that decide only the ORDER of fetches, never a verdict.

Seeded, deterministic, no clock read; RUN_ON is a constant.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import pathlib
import sys
from collections import Counter, OrderedDict, defaultdict

import numpy as np
from scipy.stats import norm

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.mc_cl41_required_depth as P  # noqa: E402  (the CL-41 prototype)
from adaptive_apex.research.sufficiency_attribution import (  # noqa: E402
    NEVER, SHORT, SUFFICIENT, read_row)

RUN_ON = "2026-10-09"
OUT = REPO / "artifacts" / "cl41_tiered_park_2026-10-09"
PREREG = OUT / "preregistration.md"
PREREG_SHA1 = "28fb0f63b3ce9aae28625c9b4c392c9d9d02993a"
STATE = REPO / "data" / "loop_state"

Z = norm.ppf(0.95)                 # the door's one-sided 0.95 (R-CL-15)
NEAR_PRIMARY = 4.0                 # preregistered: CALENDAR_BANDS' second band
NEAR_SWEEP = (1.5, 2.0, 4.0, 10.0, math.inf)
PARK_CEILING = 1.5                 # the CL-41 prototype's proposed ceiling
PARK_SPAN = P.holdout_years_for(PARK_CEILING, 0.5) / P.HOLDOUT_FRACTION   # 4.81y
REGISTERED_RETRY_SR = 1.0          # preregistered: block sized at SR 1.0, 50%
FRESH_YEARS = P.holdout_years_for(REGISTERED_RETRY_SR, 0.5)              # 2.71y
Q0 = 0.08                          # a priori, near the estate's 5.8-12%
Q1S = (0.08, 0.3, 0.6)
DRIFT_TAU = 0.1                    # WD only, post-hoc (see one_rep)
BUDGETS = (10, 25, 50, 100)
#: addendum 665: the four MXNZAR pass rows are VOID; the series is invalid
#: before 2025-05-02, so no MXNZAR cell is a data-gap candidate (route 5).
VOID_SIDS = {"S-BG-7900", "S-BG-7903", "S-BG-17968", "S-BG-17971"}
VOID_INSTRUMENTS = {"MXNZAR.FOREX"}


def log(msg, _buf=[]):
    print(msg, flush=True)
    _buf.append(msg)
    return _buf


def _parse(v):
    if isinstance(v, str):
        try:
            return ast.literal_eval(v)
        except Exception:
            return {}
    return v or {}


def venue_of(sym):
    return "kraken" if sym.endswith(".CC") else "ibkr"


# ================================================================ the estate
def judged_cells():
    """Every judged cell, keyed (instrument, family, interval): the verdict of
    record is its FIRST read (CL-140 (a)); its door reading is that read's
    record, or — where the first read predates door records (C8b) — the
    earliest later read that carries one, flagged as a proxy (re-reads saw a
    median of 2 days' new data, addendum 643)."""
    rows = []
    for f in ("bg_failures.jsonl", "bg_passes.jsonl"):
        for ln in open(STATE / f, encoding="utf-8"):
            if not ln.strip():
                continue
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            r["g1_doors"] = _parse(r.get("g1_doors"))
            r["g1_door_values"] = _parse(r.get("g1_door_values"))
            r["interval"] = r.get("interval") or "1d"
            rows.append(r)
    rows.sort(key=lambda r: (r["run_on"], r["strategy_id"]))
    cells = OrderedDict()
    for r in rows:
        k = (r["instrument"], r["family"], r["interval"])
        c = cells.setdefault(k, {"first": r, "recorded": None, "passed": False,
                                 "void": False})
        if r.get("final_pass"):
            if r["strategy_id"] in VOID_SIDS:
                c["void"] = True
            else:
                c["passed"] = True
        if c["recorded"] is None and read_row(r).reading in (NEVER, SHORT, SUFFICIENT):
            c["recorded"] = r
    return cells


def near_pass(r, near=NEAR_PRIMARY, others_allowed=0):
    """Clause (ii): SHORT, at most `others_allowed` other g1 doors FAILED,
    KC4 passed, and the calendar multiple at most `near`."""
    rd = read_row(r)
    if rd.reading != SHORT:
        return False
    others = [d for d, v in r["g1_doors"].items()
              if v == "FAILED" and d != "sample_sufficiency"]
    kc4_ok = bool(r.get("kc4_pass"))
    n_other = len(others) + (0 if kc4_ok else 1)
    return n_other <= others_allowed and rd.calendar_multiple <= near


def screening_states():
    """Per-instrument screening state, read as CL-39's Part E reads it
    (`scripts/mc_cl39_data_gate_breaktest.py` `classify_screening`, copied
    in its 10 lines rather than importing a 1,000-line script)."""
    try:
        import yaml
        from adaptive_apex.prospecting.creation_universe_sync import merge_universes
        ld = lambda n: yaml.safe_load(open(REPO / "config" / n, encoding="utf-8"))
        uni = merge_universes(merge_universes(ld("instrument_universe.yaml"),
                                              ld("instrument_universe_synced.yaml")),
                              ld("instrument_universe_discovered.yaml"))
    except Exception as exc:          # stated, never silent
        return {"_error": f"{type(exc).__name__}: {exc}"[:160]}

    def cls(s):
        s = str(s or "")
        u = s.upper()
        if not s or s == "None":
            return "NO_RECORD"
        if "UNREVIEWED" in u or "NO FUNCTION SCREEN" in u:
            return "UNREVIEWED_ADMITTED"
        if "NEEDS_LOOKTHROUGH" in u:
            return "NEEDS_LOOKTHROUGH"
        if "FAIL" in u:
            return "FAIL"
        if "PASS" in u or "DJIM MEMBER" in u or "SHARIAH" in u or "AUTO-ADMITTED" in u:
            return "PASS"
        return "OTHER"
    out = {}
    for _c, rows in uni.items():
        for r in rows:
            out[r.get("symbol")] = cls(r.get("screening"))
    return out


def paper_pools():
    """(family, venue) -> pooled paper n, from the T2 status record — the
    record measure 3 ("repeatable paper outcome") reads; NOT its readout."""
    t2 = json.loads((REPO / "data" / "tester" / "t2_status.json").read_text(encoding="utf-8"))
    pools = {}
    for sid, s in (t2.get("status") or {}).items():
        pk = (s.get("pool") or {}).get("pool_key")
        if pk and len(pk) == 2:
            n = int((s.get("pool") or {}).get("pooled_n") or 0)
            pools[tuple(pk)] = max(pools.get(tuple(pk), 0), n)
    return pools, t2.get("as_of")


def estate(res):
    log("== E. today's stores")
    cells = judged_cells()
    passes = {k for k, c in cells.items() if c["passed"]}
    void = {k for k, c in cells.items() if c["void"]}
    fam_pass = defaultdict(set)
    fam_venue_pass = defaultdict(set)
    for (sym, fam, iv) in passes:
        fam_pass[fam].add((sym, iv))
        fam_venue_pass[(fam, venue_of(sym))].add((sym, iv))
    log(f"   judged cells {len(cells)}; non-void passes {len(passes)} "
        f"({sorted({k[1] for k in passes})}); void pass cells {len(void)}")
    rec = Counter()
    for k, c in cells.items():
        if c["passed"]:
            rec["PASS"] += 1
            continue
        r = c["recorded"]
        rd = read_row(r).reading if r is not None else "UNRECORDED"
        rec[rd + ("" if r is None or r is c["first"] else "(proxy)")] += 1
    log(f"   verdict-of-record door readings (non-pass): {dict(rec)}")
    res["estate_readings"] = dict(rec)

    # ---- family concentration of POSITIVE holdouts (calibration statistic)
    pos = defaultdict(lambda: [0, 0])
    for (sym, fam, iv), c in cells.items():
        if sym in VOID_INSTRUMENTS:
            continue
        if c["passed"]:
            pos[fam][0] += 1
            pos[fam][1] += 1
            continue
        r = c["recorded"]
        if r is None:
            continue
        rd = read_row(r).reading
        pos[fam][1] += 1
        pos[fam][0] += rd in (SHORT, SUFFICIENT)
    disp = dispersion([v[0] for v in pos.values()], [v[1] for v in pos.values()])
    res["estate_family_dispersion"] = {"dispersion": round(disp, 2),
                                       "families": {f: v for f, v in sorted(pos.items())}}
    log(f"   family dispersion of positive-holdout share: {disp:.2f} "
        f"(1.0 = homogeneous); per family {dict(sorted(pos.items()))}")

    # ---- candidates
    spans = P.census_spans()
    effmap = P.effect_family_map()
    prog = P.progress_cells(effmap)
    outcomes = defaultdict(list)
    for sym, fam, iv, cell, o in prog:
        outcomes[(sym, fam, iv)].append(o)
    prof = json.loads((REPO / "artifacts" / "cl41_required_depth_2026-10-09" /
                       "result.json").read_text())["family_profiles"]
    cand = {}
    for k, os_ in outcomes.items():
        sym, fam, iv = k
        if k in passes or k in void or sym in VOID_INSTRUMENTS:
            continue
        sp = spans.get((sym, iv))
        infeasible = "infeasible window ex ante" in os_
        spent = any(P.is_trial(o) for o in os_)
        if infeasible or (spent and sp and sp["years"] < PARK_SPAN):
            why = "pilot" if infeasible else "depth"
            if why == "depth":
                cost = PARK_SPAN - sp["years"]
            else:
                pf = prof.get(f"{fam}@{iv}") or prof.get(f"{fam}@1d") or {}
                bpy = sp["bpy"] if sp else 252
                d3 = (P.MIN_TRADES / pf["tpb_med"] / bpy / 0.75) if pf.get("tpb_med") else None
                cost = None if d3 is None or not sp else max(d3 - sp["years"], 0.0)
            cand[k] = {"kind": "C-PARK-" + why, "cost": cost, "near": False,
                       "near_by": {}, "mult": None, "shortfall_y": None}
    n_park = len(cand)
    for k, c in cells.items():
        sym, fam, iv = k
        if c["passed"] or c["void"] or sym in VOID_INSTRUMENTS:
            continue
        r = c["recorded"]
        if r is None or read_row(r).reading != SHORT:
            continue
        rd = read_row(r)
        sp = spans.get((sym, iv))
        bpy = sp["bpy"] if sp else {"1d": 252, "4h": 1512, "1h": 6048, "15m": 24192,
                                    "8h": 756}.get(iv, 252)
        hy = rd.observations / bpy
        short_y = (rd.calendar_multiple - 1.0) * hy
        e = cand.setdefault(k, {"kind": "C-SHORT", "cost": short_y})
        e.update(kind=("C-SHORT" if e["kind"] == "C-SHORT" else e["kind"] + "+C-SHORT"),
                 cost=short_y, mult=rd.calendar_multiple, shortfall_y=short_y,
                 hold_y=hy, proxy=(r is not c["first"]),
                 near=near_pass(r),
                 near_by={f"{n}|{o}": near_pass(r, n, o) for n in NEAR_SWEEP for o in (0, 1)},
                 sid=r["strategy_id"])
    kinds = Counter(v["kind"] for v in cand.values())
    log(f"   candidates {len(cand)}: {dict(kinds)} (parked {n_park})")
    pools, pools_asof = paper_pools()
    scr = screening_states()
    tier = Counter()
    rows = []
    for k, v in cand.items():
        sym, fam, iv = k
        sib = any(x != (sym, iv) for x in fam_pass.get(fam, ()))
        sib_v = any(x != (sym, iv) for x in fam_venue_pass.get((fam, venue_of(sym)), ()))
        t1 = v["near"] or sib
        v.update(sib=sib, sib_venue=sib_v, tier=1 if t1 else 2,
                 pool_n=pools.get((fam, venue_of(sym))), screening=scr.get(sym, "NOT_IN_MERGED"))
        tier[("T1" if t1 else "T2", "own" if v["near"] else "-", "sib" if sib else "-")] += 1
        rows.append((k, v))
    res["estate_candidates"] = {"n": len(cand), "kinds": dict(kinds),
                                "tiers": {"|".join(t): n for t, n in sorted(tier.items())}}
    log(f"   tiers (tier, own clause, sibling clause): {dict(sorted(tier.items()))}")
    t1 = [(k, v) for k, v in rows if v["tier"] == 1]
    log(f"   TIER 1 total {len(t1)}: clause (ii) {sum(1 for _, v in t1 if v['near'])}, "
        f"clause (i) {sum(1 for _, v in t1 if v['sib'])}; with (i) narrowed to same venue: "
        f"{sum(1 for _, v in rows if v['near'] or v['sib_venue'])}")
    # sensitivity of clause (ii) on the estate (B5)
    sweep = {}
    for n in NEAR_SWEEP:
        for o in (0, 1):
            sweep[f"near<={n}|others_failed<={o}"] = sum(
                1 for _, v in rows if v.get("near_by", {}).get(f"{n}|{o}"))
    res["estate_near_sweep"] = sweep
    log(f"   clause (ii) count by near threshold: {sweep}")
    # the clause (ii) list by name, in milestone-proxy order
    own = sorted([(k, v) for k, v in rows if v["near"]],
                 key=lambda kv: (-(kv[1]["pool_n"] or -1), kv[1]["cost"]))
    res["estate_clause_ii"] = []
    for (sym, fam, iv), v in own:
        t_obs = Z / math.sqrt(v["mult"])
        sr_obs = t_obs / math.sqrt(v["hold_y"])
        sp = spans.get((sym, iv)) or {}
        try:
            first_bar = P._first_last(P.CACHE / sp["file"])[0][:10] if sp else None
        except Exception:
            first_bar = None
        d = {"cell": f"{sym}|{fam}|{iv}", "sid": v["sid"], "calendar_multiple": round(v["mult"], 2),
             "observed_holdout_sr_ann": round(sr_obs, 3),
             "fresh_block_power_at_observed_sr": round(P.door_power(sr_obs, FRESH_YEARS), 3),
             "new_calendar_years_for_50pct_at_observed_sr": round(P.holdout_years_for(sr_obs, 0.5), 1),
             "cache_first_bar": first_bar, "span_years": round(sp.get("years", float("nan")), 1),
             "holdout_years": round(v["hold_y"], 2), "shortfall_years": round(v["shortfall_y"], 2),
             "registered_block_years": round(FRESH_YEARS, 2),
             "sibling_pass": v["sib"], "pool_n": v["pool_n"], "screening": v["screening"],
             "door_record_is_proxy": v["proxy"]}
        res["estate_clause_ii"].append(d)
        log(f"     (ii) {d['cell']:42s} x{d['calendar_multiple']:<5} hold {d['holdout_years']:5.2f}y "
            f"short {d['shortfall_years']:5.2f}y SRobs {sr_obs:.2f} fresh-power {d['fresh_block_power_at_observed_sr']:.2f} "
            f"cache from {first_bar} ({d['span_years']}y)  sib {str(v['sib'])[0]}  pool {v['pool_n']}  "
            f"{v['screening']}{'  proxy' if v['proxy'] else ''}")
    by_fam = Counter(k[1] for k, _ in own)
    res["estate_clause_ii_by_family"] = dict(by_fam)
    log(f"   clause (ii) by family: {dict(by_fam)}")
    # screening (CL-39 sub-ruling 2: a FAIL instrument gets no creation budget)
    nf = [(k, v) for k, v in rows if v["screening"] != "FAIL"]
    res["estate_tier1_excl_FAIL"] = {
        "tier1": sum(1 for _, v in nf if v["near"] or v["sib"]),
        "tier1_sibling_same_venue": sum(1 for _, v in nf if v["near"] or v["sib_venue"]),
        "clause_ii": sum(1 for _, v in nf if v["near"])}
    log(f"   tier 1 with FAIL-screened excluded: {res['estate_tier1_excl_FAIL']}")
    # the paper pools the milestone proxy reads still count VOID evidence
    t2 = json.loads((REPO / "data" / "tester" / "t2_status.json").read_text(encoding="utf-8"))
    void_in_pool = {sid: (s.get("pool") or {}).get("pool_key") for sid, s in
                    (t2.get("status") or {}).items() if sid in VOID_SIDS}
    res["void_strategies_in_paper_pools"] = void_in_pool
    log(f"   VOID strategies still counted in paper pools: {void_in_pool}")
    # clause (i) in milestone order: by (family, venue) pool
    by_pool = Counter()
    for (sym, fam, iv), v in rows:
        if v["sib"]:
            by_pool[(fam, venue_of(sym), v["pool_n"])] += 1
    res["estate_clause_i_by_pool"] = {f"{f}|{ve}|pool_n={n}": c for (f, ve, n), c in
                                      sorted(by_pool.items(), key=lambda x: (-(x[0][2] or -1), -x[1]))}
    log(f"   clause (i) cells by (family, venue, paper pool n) [pools as of {pools_asof}]: "
        f"{res['estate_clause_i_by_pool']}")
    # B6 on the estate: own shortfall vs the registered MinTRL-sized block
    sh = [v["shortfall_y"] for _, v in own]
    res["B6_estate"] = {"clause_ii_cells": len(sh),
                        "own_shortfall_below_registered_block": sum(1 for x in sh if x < FRESH_YEARS),
                        "registered_block_years": round(FRESH_YEARS, 2),
                        "passed_cells_among_candidates": sum(1 for k in cand if k in passes)}
    log(f"   B6: passed cells among candidates {res['B6_estate']['passed_cells_among_candidates']}; "
        f"clause (ii) cells whose own shortfall is SMALLER than the registered {FRESH_YEARS:.2f}y "
        f"block: {res['B6_estate']['own_shortfall_below_registered_block']} of {len(sh)}")
    scr_c = Counter(v["screening"] for _, v in t1)
    res["estate_tier1_screening"] = dict(scr_c)
    log(f"   tier-1 screening states: {dict(scr_c)}")
    # what the sim needs from the estate
    fam_sizes = Counter(k[1] for k in outcomes if not k[0] in VOID_INSTRUMENTS)
    hold_pool = []
    for k, os_ in outcomes.items():
        sp = spans.get((k[0], k[2]))
        if sp and any(P.is_trial(o) for o in os_):
            hold_pool.append(sp["years"] * P.HOLDOUT_FRACTION)
    pass_rate = len(passes) / max(len(cells), 1)
    return {"fam_sizes": fam_sizes, "hold_pool": np.array(hold_pool),
            "dispersion": disp, "pass_rate": pass_rate}


def dispersion(k, n):
    k, n = np.asarray(k, float), np.asarray(n, float)
    m = n > 0
    k, n = k[m], n[m]
    p = k.sum() / n.sum()
    if p <= 0 or p >= 1 or len(n) < 2:
        return float("nan")
    return float(((k - n * p) ** 2 / (n * p * (1 - p))).sum() / (len(n) - 1))


# ================================================================ planted worlds
def make_world(rng, kind, fam_idx, n_fam):
    n = len(fam_idx)
    s = np.zeros(n)
    n_edge = int(round(0.01 * n))
    if kind == "W0":
        return s
    if kind == "WS":
        idx = rng.choice(n, n_edge, replace=False)
        s[idx] = rng.uniform(0.5, 1.5, n_edge)
        return s
    live = rng.choice(n_fam, 3, replace=False)   # WF, WW and the post-hoc WD
    pool = np.flatnonzero(np.isin(fam_idx, live))
    idx = rng.choice(pool, min(n_edge, len(pool)), replace=False)
    lo, hi = (0.5, 1.5) if kind == "WF" else (0.2, 0.5)
    s[idx] = rng.uniform(lo, hi, len(idx))
    return s


def one_rep(rng, kind, q1, fam_idx, n_fam, hold_pool, near=NEAR_PRIMARY):
    n = len(fam_idx)
    s = make_world(rng, kind, fam_idx, n_fam)
    edge = s > 0
    H = rng.choice(hold_pool, n)
    parked = H * 4 < PARK_SPAN
    # WD (POST-HOC, not preregistered): a family-level DRIFT the door sees and
    # which is not an edge (e.g. a long bias on rising instruments) — added
    # because the estate's family dispersion lies outside every preregistered
    # world. tau 0.1 is chosen (after a 50-rep smoke at 0.2 read 10-38) to land near the estate's dispersion.
    drift = np.zeros(n)
    if kind == "WD":
        drift = rng.normal(0.0, DRIFT_TAU, n_fam)[fam_idx]
    shat = s + drift + rng.standard_normal(n) / np.sqrt(H)
    t = shat * np.sqrt(H)
    others = rng.random(n) < np.where(edge, q1, Q0)
    judged = ~parked
    door = t >= Z
    passed = judged & door & others
    short = judged & (shat > 0) & ~door
    with np.errstate(divide="ignore"):
        mult = np.where(short, (Z / np.maximum(t, 1e-9)) ** 2, np.inf)
    near_ok = short & others & (mult <= near)
    fam_has_pass = np.zeros(n_fam, bool)
    fam_has_pass[np.unique(fam_idx[passed])] = True
    pass_count = np.bincount(fam_idx[passed], minlength=n_fam)
    # "a pass on a DIFFERENT cell": a passed cell is never a candidate, so any
    # pass in the family is a different cell
    sib = fam_has_pass[fam_idx]
    cand = (short | parked) & ~passed
    cost = np.where(short, (mult - 1) * H, np.maximum(PARK_SPAN - 4 * H, 0))
    return dict(s=s, drift=drift, edge=edge, H=H, parked=parked, shat=shat, t=t, others=others,
                passed=passed, short=short, mult=mult, near=near_ok, sib=sib,
                cand=cand, cost=cost, judged=judged, pass_count=pass_count)


def order(w, how, rng):
    c = np.flatnonzero(w["cand"])
    cost = w["cost"][c]
    if how == "RANDOM":
        return c[rng.permutation(len(c))]
    if how == "COST":
        return c[np.argsort(cost, kind="stable")]
    if how == "ORACLE":
        return c[np.lexsort((cost, ~w["edge"][c]))]
    if how == "TIERED":
        t1 = w["near"][c] | w["sib"][c]
        pool = w["sib"][c]            # milestone proxy: the family already has a pool
        return c[np.lexsort((cost, ~pool, ~t1))]
    if how == "OWN_ONLY":
        return c[np.lexsort((cost, ~w["near"][c]))]
    if how == "SIBLING_ONLY":
        return c[np.lexsort((cost, ~w["sib"][c]))]
    if how == "TIERED_OWN_FIRST":
        t1 = w["near"][c] | w["sib"][c]
        return c[np.lexsort((cost, ~w["near"][c], ~t1))]
    raise ValueError(how)


ORDERS = ("TIERED", "TIERED_OWN_FIRST", "OWN_ONLY", "SIBLING_ONLY", "RANDOM", "COST", "ORACLE")


def fresh_looks(rng, w, idx, z, rerun=False):
    """A fresh look: the door on a block of FRESH_YEARS not used to select;
    a near-pass already passed its other doors on its own record, every other
    candidate must pass them too (independently, same q)."""
    s = w["s"][idx] + w["drift"][idx]
    t = (s + rng.standard_normal(len(idx)) / math.sqrt(FRESH_YEARS)) * math.sqrt(FRESH_YEARS)
    door = t >= z
    need_others = ~w["near"][idx] | rerun
    oth = rng.random(len(idx)) < np.where(w["edge"][idx], w["_q1"], Q0)
    ok = door & (oth | ~need_others)
    return ok & w["edge"][idx], ok & ~w["edge"][idx]


def simulate(res, est, reps, seed):
    log("== S. planted worlds (preregistered; calibration reported, not fitted)")
    fams = sorted(est["fam_sizes"])
    n_total = 6000
    weights = np.array([est["fam_sizes"][f] for f in fams], float)
    weights /= weights.sum()
    rng0 = np.random.default_rng(seed)
    fam_idx = np.sort(rng0.choice(len(fams), n_total, p=weights))
    out = OrderedDict()
    for kind in ("W0", "WS", "WF", "WW", "WD"):
        for q1 in Q1S:
            if kind == "W0" and q1 != Q1S[0]:
                continue
            rng = np.random.default_rng([seed, hash_kind(kind), int(q1 * 100)])
            acc = defaultdict(list)
            for rep in range(reps):
                w = one_rep(rng, kind, q1, fam_idx, len(fams), est["hold_pool"])
                w["_q1"] = q1
                c = w["cand"]
                acc["pass_rate_judged"].append(w["passed"].sum() / max(w["judged"].sum(), 1))
                pos_k = np.bincount(fam_idx[w["judged"]], weights=(w["shat"] > 0)[w["judged"]],
                                    minlength=len(fams))
                pos_n = np.bincount(fam_idx[w["judged"]], minlength=len(fams))
                acc["dispersion"].append(dispersion(pos_k, pos_n))
                base = w["edge"][c].mean() if c.any() else np.nan
                acc["base_rate"].append(base)
                acc["n_cand"].append(c.sum())
                for name, sel in (("own", w["near"] & c), ("sib", w["sib"] & c),
                                  ("tier1", (w["near"] | w["sib"]) & c),
                                  ("tier2", c & ~(w["near"] | w["sib"]))):
                    acc[f"n_{name}"].append(sel.sum())
                    acc[f"hit_{name}"].append(w["edge"][sel].sum())
                acc["n_edge_cand"].append(w["edge"][c].sum())
                ords = {how: order(w, how, rng) for how in ORDERS}
                for B in BUDGETS:
                    for how in ORDERS:
                        idx = ords[how][:B]
                        zb = norm.ppf(1 - 0.05 / B)
                        for tag, z, rr in (("uncounted", Z, False), ("counted", zb, False),
                                           ("counted_rerun", zb, True)):
                            tp, fp = fresh_looks(rng, w, idx, z, rr)
                            acc[f"B{B}|{how}|{tag}|tp"].append(tp.sum())
                            acc[f"B{B}|{how}|{tag}|fp"].append(fp.sum())
                if kind == "WF" and q1 == 0.3:
                    for nr in NEAR_SWEEP:
                        for oa in (0, 1):
                            # widen clause (ii): allow `oa` failed other doors —
                            # modelled as the other doors being waived
                            sel = w["short"] & (w["mult"] <= nr) & (w["others"] | (oa >= 1)) & c
                            acc[f"near|{nr}|{oa}|n"].append(sel.sum())
                            acc[f"near|{nr}|{oa}|hit"].append(w["edge"][sel].sum())
            out[f"{kind}|q1={q1}"] = summarise(acc, kind, q1)
    res["worlds"] = out
    return out


def hash_kind(kind):
    return int(hashlib.sha1(kind.encode()).hexdigest()[:6], 16)


def summarise(acc, kind, q1):
    m = lambda k: float(np.nanmean(acc[k]))
    se = lambda k: float(np.nanstd(acc[k]) / math.sqrt(max(len(acc[k]), 1)))
    base = m("n_edge_cand") / max(m("n_cand"), 1e-12)
    d = {"pass_rate_judged": round(m("pass_rate_judged"), 5),
         "dispersion_q025_q975": [round(float(np.nanpercentile(acc["dispersion"], q)), 2)
                                  for q in (2.5, 97.5)],
         "candidates": round(m("n_cand"), 1), "edges_among_candidates": round(m("n_edge_cand"), 2),
         "base_rate": round(base, 5)}
    for name in ("own", "sib", "tier1", "tier2"):
        n, h = m(f"n_{name}"), m(f"hit_{name}")
        prec = h / n if n > 0 else float("nan")
        d[name] = {"n": round(n, 1), "edges": round(h, 2), "precision": round(prec, 4),
                   "lift": round(prec / base, 2) if base > 0 and n > 0 else None,
                   "share_of_candidate_edges": round(h / m("n_edge_cand"), 3)
                   if m("n_edge_cand") > 0 else None}
    bud = {}
    for k in acc:
        if k.startswith("B") and k.endswith("|tp"):
            B, how, tag, _ = k.split("|")
            fpk = k[:-3] + "|fp"
            bud[f"{B}|{how}|{tag}"] = {"tp": round(m(k), 3), "tp_se": round(se(k), 3),
                                       "fp": round(m(fpk), 3),
                                       "p_any_fp": round(float(np.mean(np.array(acc[fpk]) > 0)), 3)}
    d["budget"] = bud
    nr = {}
    for k in acc:
        if k.startswith("near|") and k.endswith("|n"):
            _, a, b, _ = k.split("|")
            n, h = m(k), m(k[:-2] + "|hit")
            nr[f"near<={a}|others_failed<={b}"] = {"n": round(n, 1), "edges": round(h, 2),
                                                   "lift": round(h / n / base, 2) if n and base else None}
    if nr:
        d["near_sweep"] = nr
    return d


# ================================================================ holdout reuse (B3)
def reuse(res, est, reps, seed):
    log("== B3. holdout reuse: false pass of a NULL tier-1 (near-pass) cell, by design")
    rng = np.random.default_rng([seed, 3])
    n = reps * 50
    H = rng.choice(est["hold_pool"][est["hold_pool"] * 4 >= PARK_SPAN], n)
    k, rho = 8, 0.5
    D = 3 * H
    # k correlated null configs; dev means (annual) ~ N(0, 1/D), corr rho
    common = rng.standard_normal(n)
    dev = (math.sqrt(rho) * common[:, None] + math.sqrt(1 - rho) * rng.standard_normal((n, k)))
    dev = dev / np.sqrt(D)[:, None]
    j = dev.argmax(1)
    mD = dev[np.arange(n), j]
    sH = rng.standard_normal(n) / np.sqrt(H)          # the chosen config's holdout mean
    t = sH * np.sqrt(H)
    sel = (sH > 0) & (t < Z) & ((Z / np.maximum(t, 1e-9)) ** 2 <= NEAR_PRIMARY)
    H, D, mD, sH, t = H[sel], D[sel], mD[sel], sH[sel], t[sel]
    m = len(H)
    mult = (Z / t) ** 2
    short_y = (mult - 1) * H
    out = OrderedDict(selected_null_cells=int(m))
    # J-REUSE: extend the read holdout by its own shortfall, re-read the whole
    E = short_y
    new = rng.standard_normal(m) / np.sqrt(E)
    comb = (sH * H + new * E) / (H + E)
    out["J_REUSE_extend_by_own_shortfall"] = float(np.mean(comb * np.sqrt(H + E) >= Z))
    # J-REUSE at the registered block instead of the shortfall
    E2 = np.full(m, FRESH_YEARS)
    new2 = rng.standard_normal(m) / np.sqrt(E2)
    comb2 = (sH * H + new2 * E2) / (H + E2)
    out["J_REUSE_extend_by_registered_block"] = float(np.mean(comb2 * np.sqrt(H + E2) >= Z))
    # J-COUNT: prepend M backward years, recut the boundary at 75% BY COUNT:
    # the new holdout = old holdout + the last 0.25M years of OLD development,
    # where the chosen config was SELECTED; M sized so the holdout grows by the
    # shortfall (0.25M = shortfall), capped at the development span
    L = np.minimum(short_y, D)
    seg = mD + rng.standard_normal(m) * np.sqrt(np.maximum(1 / L - 1 / D, 0))
    comb3 = (sH * H + seg * L) / (H + L)
    out["J_COUNT_backward_recut_by_count"] = float(np.mean(comb3 * np.sqrt(H + L) >= Z))
    out["J_COUNT_share_of_new_holdout_that_was_development_q50"] = float(np.median(L / (H + L)))
    # J-RECUT-DATE: boundary fixed by date, backward years go to development,
    # the grid is RE-FIT and the SAME holdout is re-read (addendum 642 forbids
    # this turning a fail into a pass; measured to show why)
    newcfg = rng.integers(0, k, m)
    same = newcfg == 0               # the re-fit picks the same config 1/k of the time
    other_h = math.sqrt(rho) * sH + math.sqrt(1 - rho) * rng.standard_normal(m) / np.sqrt(H)
    sh2 = np.where(same, sH, other_h)
    out["J_DATE_refit_reread_same_holdout"] = float(np.mean(sh2 * np.sqrt(H) >= Z))
    # F: fresh block, registered size, nothing reused
    f = rng.standard_normal(m) / math.sqrt(FRESH_YEARS)
    out["F_fresh_registered_block"] = float(np.mean(f * math.sqrt(FRESH_YEARS) >= Z))
    # P: pre-sample block, config frozen, boundary fixed by date: independent
    p = rng.standard_normal(m) / math.sqrt(FRESH_YEARS)
    out["P_presample_frozen_config"] = float(np.mean(p * math.sqrt(FRESH_YEARS) >= Z))
    res["B3_reuse"] = {k2: (round(v, 4) if isinstance(v, float) else v) for k2, v in out.items()}
    for k2, v in res["B3_reuse"].items():
        log(f"   {k2:55s} {v}")
    return res["B3_reuse"]


# ================================================================ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261009)
    ap.add_argument("--reps", type=int, default=2000)
    a = ap.parse_args()
    got = hashlib.sha1(PREREG.read_bytes()).hexdigest()
    if got != PREREG_SHA1:
        raise SystemExit(f"preregistration changed: sha1 {got} != {PREREG_SHA1}; refusing")
    res = OrderedDict(seed=a.seed, reps=a.reps, run_on=RUN_ON, prereg_sha1=got,
                      status="RESEARCH RECORD — no decision path reads it",
                      fresh_block_years=round(FRESH_YEARS, 3), park_span_years=round(PARK_SPAN, 3))
    log(f"preregistration sha1 {got} (matches)")
    est = estate(res)
    res["estate_pass_rate_per_judged_cell"] = round(est["pass_rate"], 5)
    worlds = simulate(res, est, a.reps, a.seed)
    rb3 = reuse(res, est, a.reps, a.seed)

    # ---------------- the preregistered verdict bars
    V = OrderedDict()
    log("== V. verdict bars (fixed in the preregistration)")
    for kind in ("WF", "WS", "WW", "W0", "WD"):
        for q1 in Q1S:
            key = f"{kind}|q1={q1}"
            if key not in worlds:
                continue
            w = worlds[key]
            log(f"   {key:12s} pass/judged {w['pass_rate_judged']:.4f} disp95 {w['dispersion_q025_q975']} "
                f"cand {w['candidates']:.0f} edges {w['edges_among_candidates']:.1f} | "
                f"own n {w['own']['n']:.1f} lift {w['own']['lift']} | sib n {w['sib']['n']:.0f} "
                f"lift {w['sib']['lift']} | tier1 n {w['tier1']['n']:.0f} lift {w['tier1']['lift']} "
                f"share {w['tier1']['share_of_candidate_edges']}")
    own_wf = worlds["WF|q1=0.3"]["own"]["lift"] or 0
    own_ws = worlds["WS|q1=0.3"]["own"]["lift"] or 0
    V["FAIL_B1_clause_ii"] = own_wf < 1.5 or own_ws < 1.5
    V["B1_clause_i_chases_noise_in_WS"] = (worlds["WS|q1=0.3"]["sib"]["lift"] or 0) < 1.25
    b2 = {}
    for kind in ("WF", "WS"):
        w = worlds[f"{kind}|q1=0.3"]["budget"]
        for B in BUDGETS:
            for how in ("TIERED", "TIERED_OWN_FIRST"):
                t, r = w[f"B{B}|{how}|counted"], w[f"B{B}|RANDOM|counted"]
                worse = t["tp"] + 1.96 * math.hypot(t["tp_se"], r["tp_se"]) < r["tp"]
                b2[f"{kind}|B{B}|{how}"] = worse
    V["FAIL_B2_TIERED"] = any(v for k, v in b2.items() if k.endswith("|TIERED"))
    V["FAIL_B2_TIERED_OWN_FIRST"] = any(v for k, v in b2.items() if k.endswith("OWN_FIRST"))
    V["B2_detail_worse_than_random"] = b2
    V["FAIL_B3"] = {k: v > 0.06 for k, v in rb3.items() if isinstance(v, float)
                    and not k.startswith("J_COUNT_share")}
    b4 = {}
    for key in ("W0|q1=0.08", "WF|q1=0.3"):
        for B in BUDGETS:
            for tag in ("uncounted", "counted"):
                b4[f"{key}|B{B}|TIERED|{tag}"] = worlds[key]["budget"][f"B{B}|TIERED|{tag}"]["p_any_fp"]
    V["B4_p_any_null_confirmed"] = b4
    V["FAIL_B4_uncounted"] = any(v > 0.05 for k, v in b4.items() if k.endswith("uncounted"))
    V["FAIL_B4_counted"] = any(v > 0.05 for k, v in b4.items() if k.endswith("|counted"))
    sw = res["estate_near_sweep"]
    seq = [sw[f"near<={n}|others_failed<=0"] for n in NEAR_SWEEP]
    V["B5_estate_counts_by_near"] = seq
    V["B5_FRAGILE"] = any((max(a2, 1) / max(b, 1)) > 3 or (max(b, 1) / max(a2, 1)) > 3
                          for a2, b in zip(seq, seq[1:]))
    V["FAIL_B6_primary"] = False      # the primary design sizes at the registered SR, by construction
    V["B6_estate"] = res["B6_estate"]
    res["verdicts"] = V
    for k, v in V.items():
        if not isinstance(v, dict):
            log(f"   {k}: {v}")
    log(f"   FAIL_B3 per design: {V['FAIL_B3']}")
    log(f"   B4 P(any null confirmed): {b4}")
    # budget table for the note
    for key in ("WF|q1=0.3", "WS|q1=0.3", "WF|q1=0.08", "W0|q1=0.08", "WW|q1=0.3", "WD|q1=0.3"):
        w = worlds[key]["budget"]
        for B in (25, 100):
            line2 = "  ".join(f"{how} {w[f'B{B}|{how}|counted_rerun']['tp']:.2f}/{w[f'B{B}|{how}|counted_rerun']['fp']:.2f}"
                              for how in ORDERS)
            log(f"   budget {key} B{B} counted+rerun tp/fp: {line2}")
            line = "  ".join(f"{how} {w[f'B{B}|{how}|counted']['tp']:.2f}/{w[f'B{B}|{how}|counted']['fp']:.2f}"
                             for how in ORDERS)
            log(f"   budget {key} B{B} counted tp/fp: {line}")
    if "near_sweep" in worlds["WF|q1=0.3"]:
        log(f"   B5 sim WF q1 0.3 near sweep: {worlds['WF|q1=0.3']['near_sweep']}")
    OUT.mkdir(parents=True, exist_ok=True)
    body = json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    (OUT / "result.json").write_text(body, encoding="utf-8")
    (OUT / "stdout.txt").write_text("\n".join(log("done")), encoding="utf-8")
    print("result sha1", hashlib.sha1(body.encode()).hexdigest())


if __name__ == "__main__":
    main()
