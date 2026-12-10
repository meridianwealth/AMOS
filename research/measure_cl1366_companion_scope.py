r"""CL-1366 / R-CL1366-1 step 1: each option for the companion's object, broken ALONE on our stores.

    py -3.14 research/measure_cl1366_companion_scope.py --out research/measure_cl1366_companion_scope.out.json

Read-only over the estate. It copies the live tree's point-in-time breadth cache
(`breadth_pit_feed.resolve(live root)`) to a temporary folder first, so the bytes measured are
pinned (the copy's `refreshes.csv` sha256 is recorded), and writes only --out.

The two live rows the register row names are the cases (bg_failures.jsonl, 2026-12-09/10):
  D  S-BG-34718 ts_momentum CHD.US 1d, the station {N=63,126,189,252}, 2017-12-13..2026-12-08
  H  S-BG-34769 ma_cross GLD.US 1h, the station {N=50,100,150,200,250}, '2025-06-17 17:30'..'2026-12-09 21:00'

Options measured (ruling 12, A15's question in the R10 judge report, group 4, row 40):
  station:  S-a the averaged position p-bar itself, traded on the fractional engine (prototype here,
            `averaged_engine`); S-b each member as a point (the shipped `pit_companion.compute`);
            S-c the cited point (the cell's convention candidate, the shipped compute)
  intraday: I-a not computed (no figure); I-b the daily cache over the window's DATES with the bar
            params unchanged; I-c the daily cache with each member's N rescaled by BARS_PER_DAY
Invariant I1 (the prototype is the 0/1 engine on a 0/1 path): every member's point path is run
through `averaged_engine` too and must equal `pit_companion.engine` to 1e-12 per name.
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
for p in (HERE, HERE / "scripts"):
    sys.path.insert(0, str(p))

import run_specifications as rs  # noqa: E402
from adaptive_apex.research import pit_companion as pc  # noqa: E402
from adaptive_apex.research.stepping_view import StepView  # noqa: E402
from adaptive_apex.testing.averaged_position import position_path, rebalance  # noqa: E402

#: chosen a priori: a US regular session 09:30-16:00 ET stamped hourly on the half hour plus the
#: close is 7 bars (the live row's own stamps end on '21:00', 16:00 EST). I-c only.
BARS_PER_DAY = 7


def station(members):
    keys = [f"N={n}" for n in members]
    return {"station": {"members": keys, "member_params": [{"N": n} for n in members],
                        "bets": [[k] for k in keys], "weighting": "members"}}


CASES = {
    "D": dict(sid="S-BG-34718", family="ts_momentum", instrument="CHD.US", bar="1d",
              ws="2017-12-13", we="2026-12-08", params=station([126, 189, 252, 63])),
    "H": dict(sid="S-BG-34769", family="ma_cross", instrument="GLD.US", bar="1h",
              ws="2025-06-17 17:30", we="2026-12-09 21:00",
              params={"station": {"members": ["N=100", "N=150", "N=200", "N=250", "N=50"],
                                  "member_params": [{"N": 100}, {"N": 150}, {"N": 200},
                                                    {"N": 250}, {"N": 50}],
                                  "bets": [["N=100"], ["N=150"], ["N=200", "N=250"], ["N=50"]],
                                  "weighting": "members"}}),
}


def averaged_engine(series, targets, start_bar, end_bar, *, delta, departed):
    """(Sharpe, net, n) over [start_bar, end_bar) for a FRACTIONAL target path: the target decided
    at bar t's close is traded at bar t+1's close (`t1_paper.step_paper_averaged`'s one-bar delay),
    each order through `averaged_position.rebalance` at the companion's COST_SIDE; a departed
    member's final equity point loses `delta` on the HELD value only."""
    import math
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
        return None, None, 0
    rets = [pts[i] / pts[i - 1] - 1 for i in range(1, len(pts))]
    if len(rets) < pc.MIN_BARS:
        return None, pts[-1] - 1.0, len(rets)
    mu = sum(rets) / len(rets)
    v = sum((x - mu) ** 2 for x in rets) / (len(rets) - 1)
    return (mu / math.sqrt(v) * math.sqrt(252) if v > 0 else None), pts[-1] - 1.0, len(rets)


def population(provider, family, params, ws, we, *, averaged):
    """The population figure over the daily cache, by DATE (the window's first 10 characters)."""
    from adaptive_apex.data_vendors import delisted_join as dj
    ws, we = ws[:10], we[:10]
    warm = rs.WARMUP
    roster = provider.roster(ws)
    departed = provider.departures(ws, we)
    allser = provider.all_series()
    joined = dj.join(roster, ws, lambda s: (None if not allser.get(s) else
                                             {"bars": len(allser[s]), "last": allser[s][-1][0]}))
    served = [j.symbol for j in joined if j.outcome == dj.SERVED]
    sh_all, i1_worst, i1_n = [], 0.0, 0
    fn = rs.SINGLE[family]
    for sym in served:
        ser = allser[sym]
        dates = [d for d, _ in ser]
        sb = max(bisect.bisect_left(dates, ws), warm + 1)
        eb = bisect.bisect_right(dates, we)
        if eb - sb < pc.MIN_BARS + 2:
            continue
        cut = ser[:eb]
        dep = sym in departed
        if averaged:
            sh, _, _ = averaged_engine(cut, position_path(family, params, cut), sb, eb,
                                       delta=pc.DELTA, departed=dep)
        else:
            pos, p = [], 0
            for i in range(warm, len(cut)):
                p = fn(StepView(cut, i), i, dict(params), p)
                pos.append(p)
            sh, _, _ = pc.engine(cut, pos, sb, eb, warm=warm, delta=pc.DELTA, departed=dep)
            # I1: the fractional prototype on this 0/1 path
            tg = {cut[warm + k][0]: float(x) for k, x in enumerate(pos)}
            sh2, _, _ = averaged_engine(cut, tg, sb, eb, delta=pc.DELTA, departed=dep)
            if sh is not None and sh2 is not None:
                i1_worst = max(i1_worst, abs(sh - sh2))
                i1_n += 1
            elif (sh is None) != (sh2 is None):
                i1_worst = float("inf")
        if sh is not None:
            sh_all.append(sh)
    mean = sum(sh_all) / len(sh_all) if sh_all else None
    return {"members": len(roster), "served": len(served), "averaged": len(sh_all),
            "population_mean_sharpe": mean, "i1_worst_abs": (None if averaged else i1_worst),
            "i1_names": (None if averaged else i1_n)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--cases", default="D,H")
    a = ap.parse_args(argv)
    from adaptive_apex.data_vendors import breadth_pit_feed as bp
    from adaptive_apex.research import family_scope as fs
    src = Path(bp.resolve(str(LIVE)))
    out = {"source": str(src), "bars_per_day": BARS_PER_DAY, "cases": {}}
    with tempfile.TemporaryDirectory(prefix="cl1366_") as td:
        cache = Path(td) / "breadth_pit"
        shutil.copytree(src, cache)
        rf = cache / "refreshes.csv"
        out["refreshes_sha256"] = (hashlib.sha256(rf.read_bytes()).hexdigest()[:16]
                                   if rf.exists() else None)
        prov = pc.CacheProvider(cache)
        out["cache_last_date"] = prov.last_date()
        for name in a.cases.split(","):
            c = CASES[name]
            fam, params = c["family"], c["params"]
            rec = {k: v for k, v in c.items() if k != "params"}
            rec["station"] = params["station"]["member_params"]
            # the shipped companion, as the live row called it
            t0 = time.perf_counter()
            rec["shipped"] = {k: v for k, v in pc.compute(fam, params, c["ws"], c["we"], prov).items()
                              if k in ("state", "reason", "population_mean_sharpe")}
            rec["shipped"]["seconds"] = round(time.perf_counter() - t0, 1)
            t0 = time.perf_counter()
            rec["S_a_averaged"] = population(prov, fam, params, c["ws"], c["we"], averaged=True)
            rec["S_a_averaged"]["seconds"] = round(time.perf_counter() - t0, 1)
            rec["S_b_members"] = {}
            for mp in params["station"]["member_params"]:
                t0 = time.perf_counter()
                r = population(prov, fam, mp, c["ws"], c["we"], averaged=False)
                r["seconds"] = round(time.perf_counter() - t0, 1)
                rec["S_b_members"][f"N={mp['N']}"] = r
            ms = [r["population_mean_sharpe"] for r in rec["S_b_members"].values()
                  if r["population_mean_sharpe"] is not None]
            rec["S_b_mean_of_member_means"] = sum(ms) / len(ms) if ms else None
            cand = dict(fs.cell_convention(rs, fam, c["instrument"], c["bar"], None).candidate)
            t0 = time.perf_counter()
            rec["S_c_cited_point"] = dict(population(prov, fam, cand, c["ws"], c["we"],
                                                     averaged=False), params=cand)
            rec["S_c_cited_point"]["seconds"] = round(time.perf_counter() - t0, 1)
            if c["bar"] != "1d":
                resc = station(sorted({max(1, round(m["N"] / BARS_PER_DAY))
                                       for m in params["station"]["member_params"]}))
                t0 = time.perf_counter()
                rec["I_c_rescaled"] = dict(population(prov, fam, resc, c["ws"], c["we"],
                                                      averaged=True),
                                           members=resc["station"]["member_params"])
                rec["I_c_rescaled"]["seconds"] = round(time.perf_counter() - t0, 1)
            out["cases"][name] = rec
            print(name, json.dumps(rec, default=str)[:1500], flush=True)
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
