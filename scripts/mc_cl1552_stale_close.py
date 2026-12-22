r"""CL-1552 gate: round 5d's stale-close identity, WIDE (as built at BASE: a session's trailing print
equal to ANY price of the session before) against NARROW (equal to the session before's LAST print,
`misplaced_prints`' identity since CL-1549), and the BUILT module once it exists.

    py -3.14 scripts/mc_cl1552_stale_close.py --seed 20270501 --out artifacts/mc_cl1552/run1.json
    py -3.14 scripts/mc_cl1552_stale_close.py --seed 20270501 --plant wide --out ...   (must RED G1)
    py -3.14 scripts/mc_cl1552_stale_close.py --seed 20270501 --plant no_skip --out ... (must RED G2)

Worlds (planted here, per seed N_WORLDS of each kind x NOISE x FACTORS): a raw intraday walk on a
0.01 tick grid, BPD bars per session, the record at session D with factor f (raw x f from D), and
the witness = the adjusted daily close (the TRUE close, never a stale print):
  healthy   nothing planted;
  mid       the close of D-1 (or of D) revisits a MID-session print of the session before - an
            ordinary trade (Harris 1991; Brownlees & Gallo 2006);
  stale     the last print of D-1 (or of D) IS the session before's last print reported again,
            and the true close is the bar before it - a stale print (VWDRY.US 2021-05-07 19:30).
Criteria (the candidate arm, default NARROW):
  G1 reach    in `mid` worlds the candidate's reading equals the reading with no stale-close skip
              at all (NO_SKIP) in every world where neither D's nor D-1's close repeats the LAST
              print of the session before (those, a coincidence the narrow identity cannot tell
              from a stale print - its stated limit - are counted and reported, not scored);
  G2 stale    in `stale` worlds the candidate returns (None, None) in every world (round 5d as
              ruled: no step across an unobserved close);
  G3 healthy  in `healthy` worlds, wherever WIDE reads (not (None, None)), the candidate's reading
              is WIDE's, in every world: nothing WIDE decides moves;
  G4 f70      scripts/mc_f70_data_acts.py with LOCATED_STEP on and the candidate's round 5d,
              seed --seed: every invariant True (S7 is the world that forced round 5d);
  G5 live     the live cache (read-only), step on: no record HEAD (step off) decides moves, no
              step application leaves a seam on the served series, and the candidate applies at
              least what WIDE applies.
"""
from __future__ import annotations

import argparse
import inspect
import json
import math
import random
import sys
from pathlib import Path

R24 = {
    "red": ["wide: round 5d's identity as built at HEAD (any price of the session before) must read G1 RED",
            "no_skip: round 5d's stale-close skip removed must read G2 RED"],
    "green": ["narrow / built: the identity matching only the session before's last print must read "
              "G1-G5 GREEN"],
    "same_path": "split_adjust.witness_step from its own source; each arm substitutes only the identity line",
    "seeds": {"fixed": [1], "fresh": "pre-registered: 20270501, 20270502"},
}

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scripts"))
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
BPD = 7
SESSIONS = 40
D = 30
N_WORLDS = 200
NOISE = (0.0005, 0.002, 0.008)
FACTORS = (0.5, 0.909091, 0.98)
_OLD = "any(abs(v[k] - x) <= 1e-9 * abs(x) for x in prev)"
_NEW = "any(abs(v[k] - x) <= 1e-9 * abs(x) for x in prev[-1:])"


def variants(sa):
    """WIDE and NARROW witness_step, each from BASE's source by one substitution (or none), and
    the module's own as BUILT. A plant arm replaces the candidate."""
    src = inspect.getsource(sa.witness_step)
    out = {"built": sa.witness_step}
    for name, text in (("wide", src.replace(_NEW, _OLD)), ("narrow", src.replace(_OLD, _NEW)),
                       ("no_skip", src.replace(_OLD, "False").replace(_NEW, "False"))):
        ns = dict(vars(sa))
        exec(compile(text, f"witness_step_{name}", "exec"), ns)
        out[name] = ns["witness_step"]
    return out


def world(rng, kind, f, sigma, where):
    dates = [f"2025-{1 + (k // BPD) // 28:02d}-{1 + (k // BPD) % 28:02d} {13 + k % BPD:02d}:30"
             for k in range(SESSIONS * BPD)]
    p, px = 100.0, []
    for k in range(len(dates)):
        p *= math.exp(rng.gauss(0.0, sigma))
        px.append(round(p * (f if k >= D * BPD else 1.0), 2))
    clean = list(px)
    if kind == "mid":
        # an ordinary trade: the close takes a MID-session print of the session before (never its
        # last) within 3 x sigma x sqrt(BPD) of the true close - an equal price on the tick grid,
        # not a jump; where D's own session has none (D's level is the factor away), D-1's close
        for s in ((D, D - 1) if where == "on" else (D - 1,)):
            last, lo = (s + 1) * BPD - 1, (s - 1) * BPD
            tol = 3.0 * sigma * math.sqrt(BPD) * px[last]
            cands = [x for x in px[lo:lo + BPD - 1]
                     if x != px[lo + BPD - 1] and abs(x - px[last]) <= tol]
            if cands:
                px[last] = min(cands, key=lambda x: abs(x - px[last]))
                break
        else:
            return None
    true_close = {}
    for d, v in zip(dates, px):
        true_close[d[:10]] = v
    if kind == "stale":
        s = D - 1 if where == "pre" else D
        last = (s + 1) * BPD - 1
        true_close[dates[last][:10]] = px[last - 1]
        px[last] = px[s * BPD - 1]
    days = sorted(true_close)
    wit = {d: (true_close[d] * f if k < D else true_close[d]) for k, d in enumerate(days)}
    cl = {}
    for d, v in zip(dates, clean):
        cl[d[:10]] = v
    clean_wit = {d: (cl[d] * f if k < D else cl[d]) for k, d in enumerate(days)}
    return dates, px, wit, days[D], clean, clean_wit


def last_repeat(dates, px, eff):
    """Whether D's or D-1's trailing print repeats (to 1e-9) the LAST print of the session before
    it - a stale print by the narrow identity, planted or by coincidence on the tick grid."""
    by = {}
    for d, p in zip(dates, px):
        by.setdefault(d[:10], []).append(p)
    days = sorted(by)
    i = days.index(eff)
    return any(abs(by[days[j]][-1] - by[days[j - 1]][-1]) <= 1e-9 * abs(by[days[j - 1]][-1])
               for j in (i - 1, i))


def planted(seed, ws, cand):
    rng = random.Random(f"{seed}|cl1552")
    cells = []
    for f in FACTORS:
        e = math.log(f)
        for sigma in NOISE:
            c = {"f": f, "sigma": sigma, "mid": 0, "mid_changed": 0, "mid_head_refused": 0, "mid_unplanted": 0,
                 "mid_last_coincidence": 0,
                 "stale": 0, "stale_read": 0, "healthy": 0, "healthy_moved": 0, "healthy_read": 0}
            for n in range(N_WORLDS):
                where = "on" if n % 2 else "pre"
                for kind in ("healthy", "mid", "stale"):
                    w = world(rng, kind, f, sigma, where)
                    if w is None:
                        c["mid_unplanted"] += 1
                        continue
                    dates, px, wit, eff, clean, clean_wit = w
                    r = cand(dates, px, wit, eff, e)
                    c[kind] += 1
                    if kind == "mid":
                        if last_repeat(dates, px, eff):
                            c["mid_last_coincidence"] += 1      # the narrow identity's stated limit
                        elif r != ws["no_skip"](dates, px, wit, eff, e):
                            c["mid_changed"] += 1
                        c["mid_head_refused"] += ws["wide"](dates, px, wit, eff, e) == (None, None)
                    elif kind == "stale":
                        c["stale_read"] += r != (None, None)
                    else:
                        rw = ws["wide"](dates, px, wit, eff, e)
                        c["healthy_moved"] += rw != (None, None) and r != rw
                        c["healthy_read"] += r[0] is not None
            cells.append(c)
    return cells


def f70(seed, sa, cand):
    from adaptive_apex.data_vendors import market_data as md
    md.NON_US_ADJUSTED_DEFAULT = False      # gate 3's own pin (3d1b48df)
    keep = sa.witness_step, sa.LOCATED_STEP
    sa.witness_step, sa.LOCATED_STEP = cand, True
    try:
        import mc_f70_data_acts as g
        return g.run(seed)["ok"]
    finally:
        sa.witness_step, sa.LOCATED_STEP = keep


def live(sa, ws, cand):
    from adaptive_apex.data_vendors import market_data as md, split_records as sr
    md.CACHE = LIVE / "data" / "cache"
    sr.SPLITS_DIR = md.CACHE / "splits"
    keep = sa.witness_step
    out = {"series": 0, "records": 0, "moved": [], "seam_left": [], "applied_wide": 0, "applied_cand": 0,
           "differ": []}
    try:
        for sp in sorted(sr.SPLITS_DIR.glob("*_splits.csv")):
            safe = sp.name[:-len("_splits.csv")]
            sym = safe[: safe.rfind("_")] + "." + safe[safe.rfind("_") + 1:]
            if not sr.applies_to(sym):
                continue
            _, recs = sr.records_for(sym)
            if not recs:
                continue
            for iv in ("1h", "15m"):
                p = md.CACHE / f"{safe}_{iv}.csv"
                if not p.exists():
                    continue
                raw = md._read_cached(p, lambda rr: [(x["date"], float(x["value"])) for x in rr])
                w = sr.adjusted_daily_witness(sym, raw)
                if not raw or not w:
                    continue
                out["series"] += 1
                sa.witness_step = keep
                h = sa.adjust(sym, raw, recs, witness=w, located_step=False)
                sa.witness_step = ws["wide"]
                aw = sa.adjust(sym, raw, recs, witness=w, located_step=True)
                sa.witness_step = cand
                ac = sa.adjust(sym, raw, recs, witness=w, located_step=True)
                for hr, rw, rc in zip(h.readings, aw.readings, ac.readings):
                    out["records"] += 1
                    out["applied_wide"] += rw.by == sa.BY_WITNESS_STEP and rw.verdict == sa.APPLIED
                    step = rc.by == sa.BY_WITNESS_STEP and rc.verdict == sa.APPLIED
                    out["applied_cand"] += step
                    if not sa._consulted(hr) and (hr.verdict, hr.bar) != (rc.verdict, rc.bar):
                        out["moved"].append([sym, iv, hr.effective_date, hr.verdict, rc.verdict])
                    if (rw.verdict, rw.bar, rw.by) != (rc.verdict, rc.bar, rc.by):
                        out["differ"].append([sym, iv, rc.effective_date, rw.verdict, rc.verdict])
                    if step:
                        last = {}
                        for t, v in ac.series:
                            last[t[:10]] = v
                        days = sorted(x for x in last if (w.get(x) or 0) > 0)
                        i = days.index(rc.bar[:10])
                        st = (math.log(last[days[i]] / w[days[i]])
                              - math.log(last[days[i - 1]] / w[days[i - 1]]))
                        e = math.log(next(x for x in recs if x.effective_date == rc.effective_date).factor)
                        if abs(st) > sa.WITNESS_TOL * abs(e):
                            out["seam_left"].append([sym, iv, rc.effective_date, round(st, 6)])
    finally:
        sa.witness_step = keep
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--arm", default="narrow", choices=("narrow", "built"))
    ap.add_argument("--plant", choices=("wide", "no_skip"))
    ap.add_argument("--no-live", action="store_true")
    a = ap.parse_args(argv)
    from adaptive_apex.series import split_adjust as sa
    from adaptive_apex.governance import prereg_feasibility as PF
    ws = variants(sa)
    arm = a.plant or a.arm
    cand = ws[arm]
    worlds = len(FACTORS) * len(NOISE) * N_WORLDS
    feas = PF.require_inputs({"mid": PF.times_entry(worlds), "stale": PF.times_entry(worlds),
                              "healthy": PF.times_entry(worlds), "f70_seed": PF.times_entry(1)})
    cells = planted(a.seed, ws, cand)
    lv = None if a.no_live else live(sa, ws, cand)
    ok70 = f70(a.seed, sa, cand)
    v = {"G1_reach": all(c["mid_changed"] == 0 for c in cells),
         "G2_stale": all(c["stale_read"] == 0 for c in cells),
         "G3_healthy": all(c["healthy_moved"] == 0 for c in cells),
         "G4_f70": all(ok70.values())}
    if lv is not None:
        v["G5_live"] = (not lv["moved"] and not lv["seam_left"]
                        and lv["applied_cand"] >= lv["applied_wide"])
    rec = {"r24": R24, "seed": a.seed, "arm": arm, "plant": a.plant, "n_worlds": N_WORLDS,
           "feasibility": feas, "cells": cells, "f70_ok": ok70, "live": lv,
           "verdict": {k: "PASS" if x else "FAIL" for k, x in v.items()}}
    print("VERDICT", json.dumps(rec["verdict"]), "arm", arm, "seed", a.seed, flush=True)
    from adaptive_apex.governance.gate_report import write_record
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    write_record(json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n", a.out)
    return 0 if all(v.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
