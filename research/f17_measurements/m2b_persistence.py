"""M2b (F17 / CL-50): M2 made restartable and affordable. No result of M2 was ever seen
(both runs were killed by session restarts with an empty log), so these changes are
made blind to any result.

PRE-REGISTERED, as M2's docstring, with three changes stated here:
  * instruments per family 25, not 40 (cost: M2 did not finish in hours);
  * each series is cut to dates from 2004 on, since M2's scoring years begin 2006;
  * the cost is 20 bps round trip only; the zero-cost sensitivity is dropped.
Rules for year y+1, from years y-3..y-1 only: BOOK, ENS, REFIT (pooled argmax), TRIG
(REFIT only when the argmax beats BOOK by a one-sided paired t over instruments at
1.645). A rule "helps" only at paired t >= 1.96 over (family, year) with positive mean;
family-years overlap in their trailing windows, so that t is read as an upper bound.
One result file per family, so a killed run resumes.
"""
import collections
import concurrent.futures as cf
import json
import math
import os
import re
import sys

sys.path.insert(0, "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/scripts")

REPO = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
COST = 0.0020
YEARS = list(range(2006, 2026))
POOL = "C:/t/f17/m/kc4_pool.jsonl"
OUT = "C:/t/f17/m2b"
PER_FAMILY = 25


def tried():
    out = collections.defaultdict(set)
    for line in open(POOL, encoding="utf-8"):
        if '"sweep variant"' not in line:
            continue
        r = json.loads(line)
        ibs = (r.get("instrument_bar_size") or "").split()
        if r.get("family") and len(ibs) == 2 and ibs[1] == "1d":
            out[r["family"]].add(ibs[0])
    return {k: sorted(v) for k, v in out.items()}


def load(sym):
    from adaptive_apex.runtime.durable_replace import read_shared_text
    p = os.path.join(REPO, "data", "cache", sym.replace("/", "-").replace(".", "_") + "_daily.csv")
    if not os.path.exists(p):
        return None
    rows = []
    for ln in read_shared_text(p).splitlines()[1:]:
        try:
            d, v = ln.split(",")[:2]
            v = float(v)
        except ValueError:
            continue
        if v > 0 and d >= "2004":
            rows.append((d, v))
    return rows


def member_returns(rs, series, family, params):
    fn = rs.SINGLE[family]
    pos, held, out = 0, 0, {}
    for i in range(rs.WARMUP, len(series)):
        r = math.log(series[i][1] / series[i - 1][1])
        out[series[i][0]] = (r if pos else 0.0) - (COST / 2 if pos != held else 0.0)
        held = pos
        pos = fn(series, i, params, pos)
    return out


def sharpe(v):
    if len(v) < 200:
        return None
    m = sum(v) / len(v)
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))
    return m / sd if sd > 0 else 0.0


def tstat(d):
    d = [x for x in d if x is not None]
    if len(d) < 3:
        return None, (sum(d) / len(d) if d else 0.0), len(d)
    m = sum(d) / len(d)
    sd = math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1))
    return (m / (sd / math.sqrt(len(d))) if sd > 0 else None), m, len(d)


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
    score = {k: collections.defaultdict(dict) for k in keys + ["ENS"]}
    try:
        for s, ser in syms:
            rets = {k: member_returns(rs, ser, family, p) for p, k in zip(grid, keys)}
            rets["ENS"] = {d: sum(rets[k][d] for k in keys) / len(keys) for d in rets[keys[0]]}
            for k, rr in rets.items():
                by_y = collections.defaultdict(list)
                for d, x in rr.items():
                    by_y[int(d[:4])].append(x)
                for y, v in by_y.items():
                    sh = sharpe(v)
                    if sh is not None:
                        score[k][y][s] = sh
    except Exception as exc:  # a rule needing more than closes
        res["skipped"] = f"{type(exc).__name__}: {str(exc)[:100]}"
        json.dump(res, open(path, "w"))
        return family, res["skipped"]
    bk = json.dumps(book, sort_keys=True)

    def pooled(k, y):
        v = list(score[k][y].values())
        return sum(v) / len(v) if len(v) >= 8 else None

    rows = []
    for y in YEARS[3:]:
        trail = [y - 3, y - 2, y - 1]
        tr = {k: [pooled(k, t) for t in trail] for k in keys}
        tr = {k: v for k, v in tr.items() if all(x is not None for x in v)}
        if bk not in tr or pooled(bk, y) is None:
            continue
        arg = max(tr, key=lambda k: sum(tr[k]))
        pd = []
        for s, _ in syms:
            a = [score[arg][t].get(s) for t in trail]
            b = [score[bk][t].get(s) for t in trail]
            if None not in a and None not in b:
                pd.append(sum(a) / 3 - sum(b) / 3)
        t, _, _ = tstat(pd)
        trig = arg if (t is not None and t >= 1.645 and arg != bk) else bk
        nb = pooled(bk, y)
        rows.append({"year": y, "book": nb, "ens": pooled("ENS", y), "refit": pooled(arg, y),
                     "trig": pooled(trig, y), "refit_is_book": arg == bk, "trig_moved": trig != bk})
    res["rows"] = rows
    tmp = path + ".tmp"
    json.dump(res, open(tmp, "w"))
    os.replace(tmp, path)
    return family, f"{len(rows)} years"


def main():
    import run_specifications as rs
    os.makedirs(OUT, exist_ok=True)
    work = [(f, n) for f, n in sorted(tried().items()) if f in rs.SINGLE and f in rs.GRIDS]
    print("families", len(work), flush=True)
    with cf.ProcessPoolExecutor(max_workers=6) as ex:
        for fam, what in ex.map(one_family, work):
            print(fam, what, flush=True)
    diffs = collections.defaultdict(list)
    for f, _ in work:
        res = json.load(open(os.path.join(OUT, f + ".json")))
        for r in res.get("rows", []):
            for a in ("ens", "refit", "trig"):
                if r[a] is not None:
                    diffs[a].append(r[a] - r["book"])
                    diffs[a + ":" + f].append(r[a] - r["book"])
        if res.get("rows"):
            print(f, {a: tuple(round(x, 4) if x is not None else None for x in tstat(diffs[a + ":" + f])) for a in ("ens", "refit", "trig")},
                  "moved", sum(r["trig_moved"] for r in res["rows"]), "of", len(res["rows"]), flush=True)
        else:
            print(f, "skipped", res.get("skipped"), flush=True)
    print("OVERALL", {a: tuple(round(x, 4) if x is not None else None for x in tstat(diffs[a])) for a in ("ens", "refit", "trig")}, flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
