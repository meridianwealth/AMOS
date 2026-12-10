r"""R-CL1366-1 gate: step 3's recommendation (S-a' station averaged position, I-a' intraday unmeasured)
against the pre-registration in research/R-CL1366-1-companion-scope.md section 4 (commit 4c660210).

    py -3.14 scripts/mc_r_cl1366_1_companion_scope.py --out artifacts/mc_r_cl1366_1/run1.json

R24 = "R-CL1366-1 four-step gate: C1 parity, C2 cost, C3 object materiality, C4 intraday divisor"

Read-only over the estate: the live breadth cache is read in place and never written; its pass
record `refreshes.csv` is hashed before and after, and a run it moved under is marked so. The SHIPPED
`pit_companion` is loaded from the pre-registration's commit (git show 4c660210:...), so a build
landed later in the working tree cannot reach the point engine or the provider this gate reads. The
fractional engine is this gate's own copy of step 1's `averaged_engine`, never the build's.
Deterministic: no seed, no clock in a figure (wall time is recorded for C2 only).
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
import subprocess
import sys
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
for p in (HERE, HERE / "scripts"):
    sys.path.insert(0, str(p))

import run_specifications as rs  # noqa: E402
from adaptive_apex.research.stepping_view import StepView  # noqa: E402
from adaptive_apex.testing.averaged_position import position_path, rebalance  # noqa: E402

PREREG = "4c6602104e0bcd58ccf9b3520998696d29035a67"
FAMILIES = ("breakout", "ma_cross", "ma_crossover", "ts_momentum")
W2 = ("2019-01-02", "2026-12-08")
W3 = ("2025-06-17 17:30", "2026-12-09 21:00")
INTRADAY = ("breakout", "ts_momentum")
BARS_PER_DAY = 7
PARITY, BUDGET_S, MATERIAL, C3_NEED = 1e-12, 600.0, 0.01, 2


def shipped_companion():
    src = subprocess.run(["git", "-C", str(HERE), "show",
                          f"{PREREG}:adaptive_apex/research/pit_companion.py"],
                         capture_output=True, text=True, check=True, encoding="utf-8").stdout
    mod = types.ModuleType("pit_companion_at_prereg")
    mod.__file__ = "pit_companion_at_prereg.py"
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod, hashlib.sha256(src.encode("utf-8")).hexdigest()[:16]


def averaged_engine(pc, series, targets, start_bar, end_bar, *, delta, departed):
    equity, holding, booked, pending, pts = 1.0, 0.0, 0.0, None, []
    for t in range(start_bar, end_bar):
        px, prev = series[t][1], series[t - 1][1]
        if holding > 0:
            cash = equity - holding
            holding *= px / prev
            equity = cash + holding
        if pending is not None:
            equity, holding, _s, _v, _q = rebalance(equity, holding, pending, pc.COST_SIDE)
            booked = pending
        pending = None
        tgt = targets.get(series[t][0])
        if tgt is not None and tgt != booked:
            pending = float(tgt)
        pts.append(equity)
    if departed and holding > 0 and pts:
        pts[-1] = pts[-1] + holding * delta
    if not pts:
        return None
    rets = [pts[i] / pts[i - 1] - 1 for i in range(1, len(pts))]
    if len(rets) < pc.MIN_BARS:
        return None
    mu = sum(rets) / len(rets)
    v = sum((x - mu) ** 2 for x in rets) / (len(rets) - 1)
    return mu / math.sqrt(v) * math.sqrt(252) if v > 0 else None


def station(grid):
    keys = [",".join(f"{k}={g[k]}" for k in sorted(g)) for g in grid]
    return {"station": {"members": keys, "member_params": [dict(g) for g in grid],
                        "bets": [[k] for k in keys], "weighting": "members"}}


def rescale(g):
    return {k: (max(1, round(v / BARS_PER_DAY)) if isinstance(v, int) and not isinstance(v, bool)
                else v) for k, v in g.items()}


def population(pc, prov, family, params, ws, we, *, averaged, parity=None):
    from adaptive_apex.data_vendors import delisted_join as dj
    ws, we = ws[:10], we[:10]
    warm = rs.WARMUP
    roster = prov.roster(ws)
    departed = prov.departures(ws, we)
    allser = prov.all_series()
    joined = dj.join(roster, ws, lambda s: (None if not allser.get(s) else
                                             {"bars": len(allser[s]), "last": allser[s][-1][0]}))
    out = []
    fn = rs.SINGLE[family]
    for sym in [j.symbol for j in joined if j.outcome == dj.SERVED]:
        ser = allser[sym]
        dates = [d for d, _ in ser]
        sb = max(bisect.bisect_left(dates, ws), warm + 1)
        eb = bisect.bisect_right(dates, we)
        if eb - sb < pc.MIN_BARS + 2:
            continue
        cut, dep = ser[:eb], sym in departed
        if averaged:
            sh = averaged_engine(pc, cut, position_path(family, params, cut), sb, eb,
                                 delta=pc.DELTA, departed=dep)
        else:
            pos, p = [], 0
            for i in range(warm, len(cut)):
                p = fn(StepView(cut, i), i, dict(params), p)
                pos.append(p)
            sh, _, _ = pc.engine(cut, pos, sb, eb, warm=warm, delta=pc.DELTA, departed=dep)
            if parity is not None:
                tg = {cut[warm + k][0]: float(x) for k, x in enumerate(pos)}
                sh2 = averaged_engine(pc, cut, tg, sb, eb, delta=pc.DELTA, departed=dep)
                if (sh is None) != (sh2 is None):
                    parity["worst"] = float("inf")
                elif sh is not None:
                    parity["worst"] = max(parity["worst"], abs(sh - sh2))
                    parity["names"] += 1
        if sh is not None:
            out.append(sh)
    return (sum(out) / len(out)) if out else None, len(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    from adaptive_apex.data_vendors import breadth_pit_feed as bp
    from adaptive_apex.research import family_scope as fs
    pc, pc_sha = shipped_companion()
    rec = {"prereg": PREREG, "companion_source_sha256": pc_sha, "families": {}, "intraday": {}}
    cache = Path(bp.resolve(str(LIVE)))     # read in place, never written; pinned by its pass record
    rf = cache / "refreshes.csv"

    def pin():
        return hashlib.sha256(rf.read_bytes()).hexdigest()[:16] if rf.exists() else None
    rec["refreshes_sha256"] = pin()
    if True:
        prov = pc.CacheProvider(cache)
        rec["cache_last_date"] = prov.last_date()
        for fam in FAMILIES:
            conv = fs.cell_convention(rs, fam, "CHD.US", "1d", None)
            grid, cand = [dict(g) for g in conv.grid], dict(conv.candidate)
            par = {"worst": 0.0, "names": 0}
            for g in grid:
                population(pc, prov, fam, g, *W2, averaged=False, parity=par)
            t0 = time.perf_counter()
            sa, n = population(pc, prov, fam, station(grid), *W2, averaged=True)
            secs = time.perf_counter() - t0
            sc, _ = population(pc, prov, fam, cand, *W2, averaged=False)
            rec["families"][fam] = {"members": len(grid), "S_a": sa, "names": n, "S_a_seconds": round(secs, 1),
                                    "S_c": sc, "S_c_params": cand, "S_a_minus_S_c": (sa - sc) if None not in (sa, sc) else None,
                                    "parity_worst": par["worst"], "parity_names": par["names"]}
            print(fam, json.dumps(rec["families"][fam], default=str), flush=True)
        for fam in INTRADAY:
            grid = [dict(g) for g in fs.cell_convention(rs, fam, "CHD.US", "1h", None).grid]
            ib, _ = population(pc, prov, fam, station(grid), *W3, averaged=True)
            rg = []
            for g in grid:
                r = rescale(g)
                if r not in rg:
                    rg.append(r)
            ic, _ = population(pc, prov, fam, station(rg), *W3, averaged=True)
            rec["intraday"][fam] = {"I_b": ib, "I_c": ic, "I_c_grid": rg,
                                    "I_b_minus_I_c": (ib - ic) if None not in (ib, ic) else None}
            print("intraday", fam, json.dumps(rec["intraday"][fam], default=str), flush=True)
    rec["refreshes_sha256_after"] = pin()
    rec["cache_moved_during_run"] = rec["refreshes_sha256_after"] != rec["refreshes_sha256"]
    fam = rec["families"]
    c1 = all(v["parity_worst"] <= PARITY and v["parity_names"] > 0 for v in fam.values())
    c2 = {k: v["S_a_seconds"] <= BUDGET_S for k, v in fam.items()}
    c3n = sum(1 for v in fam.values() if v["S_a_minus_S_c"] is not None and abs(v["S_a_minus_S_c"]) >= MATERIAL)
    c4 = all(v["I_b_minus_I_c"] is not None and abs(v["I_b_minus_I_c"]) >= MATERIAL
             for v in rec["intraday"].values())
    rec["verdict"] = {"C1_parity": "PASS" if c1 else "FAIL",
                      "C2_cost": {k: ("PASS" if ok else "FAIL") for k, ok in c2.items()},
                      "C3_object_material": f"{'PASS' if c3n >= C3_NEED else 'FAIL'} ({c3n} of {len(fam)})",
                      "C4_intraday_divisor": "PASS" if c4 else "FAIL"}
    print("VERDICT", json.dumps(rec["verdict"]), flush=True)
    from adaptive_apex.governance.gate_report import write_record
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    write_record(json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
