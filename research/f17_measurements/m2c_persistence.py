"""M2c (F17 / CL-50): M2b's data, with two additions fixed BEFORE this run and after
M2b's result (REFIT t -2.53, TRIG t -1.54 and 57 moves in 275 family-years, ENS t -3.57):

  STN     the station's own object: the averaged POSITION over the grid, gross
          p*r, cost c/2*|dp| (addendum 814's CL-326), not M2b's ENS, which charged
          every member's own turnover and so was the overcharge CL-326 ruled out.
  YEAR3   a move only on data since the convention's last use, at least 5 calendar
          years, when the pooled argmax beats the current convention by a paired t
          over YEARS of 3.0. Over-years because M2b's paired-over-instruments t fired
          2.1 times a decade, its instruments being dependent. 3.0 chosen a priori:
          near a one-sided 0.05 Bonferroni for about 5 members at df 4 to 10.

Same instruments, cost, years as M2b. A rule "helps" only at paired t >= 1.96 with a
positive mean over (family, year). YEAR3 is usable as a SHADOW proposal rule iff it moves
at most 1 time per family-decade and its mean is not below BOOK by more than 2 SE.
"""
import collections
import concurrent.futures as cf
import json
import math
import os
import sys

sys.path.insert(0, "C:/t/f17")
sys.path.insert(0, "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/scripts")
from m2b_persistence import COST, PER_FAMILY, YEARS, load, sharpe, tried, tstat  # noqa: E402

OUT = "C:/t/f17/m2c"


def positions(rs, series, family, params):
    fn = rs.SINGLE[family]
    pos, out = 0, []
    for i in range(rs.WARMUP, len(series)):
        out.append(pos)
        pos = fn(series, i, params, pos)
    return out


def one_family(args):
    family, names = args
    path = os.path.join(OUT, family + ".json")
    if os.path.exists(path):
        return family, "cached"
    import run_specifications as rs
    grid, book = rs.GRIDS[family]
    syms = []
    for s in names:
        ser = load(s)
        if ser and len(ser) >= 1500:
            syms.append((s, ser))
        if len(syms) >= PER_FAMILY:
            break
    res = {"family": family, "instruments": len(syms), "members": len(grid)}
    if len(syms) < 8:
        res["skipped"] = "fewer than 8 instruments"
        json.dump(res, open(path, "w"))
        return family, res["skipped"]
    keys = [json.dumps(p, sort_keys=True) for p in grid]
    score = {k: collections.defaultdict(dict) for k in keys + ["STN"]}
    for s, ser in syms:
        pos = {k: positions(rs, ser, family, p) for p, k in zip(grid, keys)}
        n = len(ser) - rs.WARMUP
        by = {k: collections.defaultdict(list) for k in keys + ["STN"]}
        for j in range(n):
            i = rs.WARMUP + j
            r = math.log(ser[i][1] / ser[i - 1][1])
            y = int(ser[i][0][:4])
            pbar = pbar_prev = 0.0
            for k in keys:
                now, was = pos[k][j], pos[k][j - 1] if j else 0
                by[k][y].append((r if now else 0.0) - (COST / 2 if now != was else 0.0))
                pbar += 1.0 if now else 0.0
                pbar_prev += 1.0 if was else 0.0
            pbar, pbar_prev = pbar / len(keys), pbar_prev / len(keys)
            by["STN"][y].append(pbar * r - COST / 2 * abs(pbar - pbar_prev))
        for k, yrs in by.items():
            for y, v in yrs.items():
                sh = sharpe(v)
                if sh is not None:
                    score[k][y][s] = sh
    res["pooled"] = {k: {str(y): (sum(d.values()) / len(d)) for y, d in score[k].items() if len(d) >= 8}
                     for k in keys + ["STN"]}
    res["book"] = json.dumps(book, sort_keys=True)
    tmp = path + ".tmp"
    json.dump(res, open(tmp, "w"))
    os.replace(tmp, path)
    return family, "ok"


def main():
    import run_specifications as rs
    os.makedirs(OUT, exist_ok=True)
    work = [(f, n) for f, n in sorted(tried().items()) if f in rs.SINGLE and f in rs.GRIDS]
    with cf.ProcessPoolExecutor(max_workers=6) as ex:
        for fam, what in ex.map(one_family, work):
            print(fam, what, flush=True)
    diffs = collections.defaultdict(list)
    moves = fy = 0
    for f, _ in work:
        res = json.load(open(os.path.join(OUT, f + ".json")))
        if "pooled" not in res:
            print(f, "skipped", res.get("skipped"), flush=True)
            continue
        P, book = res["pooled"], res["book"]
        keys = [k for k in P if k != "STN"]
        cur, last = book, 2006
        fam_moves = 0
        for y in YEARS[3:]:
            sy = str(y)
            if sy not in P[book]:
                continue
            fy += 1
            ys = [str(t) for t in range(last, y)]
            live = [k for k in keys if all(t in P[k] for t in ys)]
            if len(ys) >= 5 and cur in live:
                arg = max(live, key=lambda k: sum(P[k][t] for t in ys))
                if arg != cur:
                    t, _, _ = tstat([P[arg][q] - P[cur][q] for q in ys])
                    if t is not None and t >= 3.0:
                        cur, last, fam_moves = arg, y, fam_moves + 1
            base = P[book][sy]
            if sy in P["STN"]:
                diffs["STN"].append(P["STN"][sy] - base)
                diffs["STN:" + f].append(P["STN"][sy] - base)
            if sy in P[cur]:
                diffs["YEAR3"].append(P[cur][sy] - base)
        moves += fam_moves
        print(f, "STN", tuple(None if x is None else round(x, 4) for x in tstat(diffs["STN:" + f])), "YEAR3 moves", fam_moves, flush=True)
    print("OVERALL", {a: tuple(None if x is None else round(x, 4) for x in tstat(diffs[a])) for a in ("STN", "YEAR3")},
          "moves", moves, "family-years", fy, "per decade", round(10 * moves / max(fy, 1), 3), flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
