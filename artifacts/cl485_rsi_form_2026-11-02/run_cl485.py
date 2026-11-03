"""CL-485 measurement: Wilder vs Cutler RSI on the development window, through
the shipped single_returns. Read-only on the repo; writes only beside itself.
Follows preregistration.md (hash in prereg_sha1.txt, taken before this ran)."""
import json, math, os, sys, hashlib
from multiprocessing import Pool

REPO = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, REPO)
os.chdir(REPO)

COST = {"equity": 0.0020, "fx": 0.0005, "crypto": 0.0050}


def cells():
    insts = set()
    for p in ("data/loop_state/bg_failures.jsonl", "data/loop_state/bg_passes.jsonl"):
        for ln in open(p, encoding="utf-8"):
            if '"rsi_reversion"' not in ln:
                continue
            r = json.loads(ln)
            if r.get("family") == "rsi_reversion" and r.get("interval") == "1d" and r.get("instrument"):
                insts.add(r["instrument"])
    return sorted(insts)


def cls_of(sym):
    from adaptive_apex.data_vendors.routing import asset_class_of
    c = str(asset_class_of(sym)).lower()
    for k in ("equity", "fx", "crypto"):
        if k in c:
            return k
    if "forex" in c:
        return "fx"
    return c


def wilder_array(s, n):
    out = [None] * len(s)
    if len(s) <= n:
        return out
    ag = sum(max(s[j][1] - s[j - 1][1], 0.0) for j in range(1, n + 1)) / n
    al = sum(max(s[j - 1][1] - s[j][1], 0.0) for j in range(1, n + 1)) / n
    def val(a, b):
        return 100.0 if b == 0 else 100.0 - 100.0 / (1.0 + a / b)
    out[n] = val(ag, al)
    for j in range(n + 1, len(s)):
        d = s[j][1] - s[j - 1][1]
        ag = (ag * (n - 1) + max(d, 0.0)) / n
        al = (al * (n - 1) + max(-d, 0.0)) / n
        out[j] = val(ag, al)
    return out


def cutler_rsi(s, i, n):
    if i < n:
        return None
    g = l = 0.0
    for j in range(i - n + 1, i + 1):
        d = s[j][1] - s[j - 1][1]
        g += max(d, 0.0); l += max(-d, 0.0)
    if l == 0:
        return 100.0
    return 100.0 - 100.0 / (1.0 + (g / n) / (l / n))


def run_inst(sym):
    import scripts.run_specifications as rs
    from adaptive_apex.research.family_scope import read_closes
    from adaptive_apex.research.holdout import boundary_for_dated
    s = read_closes(os.path.join(REPO, "data", "cache", f"{sym.replace('.', '_')}_daily.csv"))
    if len(s) < 2:
        return {"sym": sym, "skip": "no cache"}
    b = boundary_for_dated(s, fraction=0.25).index
    dev = s[:b]                                   # NO holdout bar is ever loaded
    if b - rs.WARMUP < 1000:
        return {"sym": sym, "skip": f"{b - rs.WARMUP} dev bars"}
    cls = cls_of(sym)
    cost = COST.get(cls, 0.0020)
    dates = [dev[i][0] for i in range(rs.WARMUP, len(dev))]
    W = {}

    def r_rsi_wilder(ss, i, p, pos):
        arr = W[p["n"]]
        if i < p["n"] + 1:
            return 0
        rsi = arr[i]
        if not pos and rsi < p["lower"]:
            return 1
        if pos and rsi > p["upper"]:
            return 0
        return pos

    for n in (7, 14, 21):
        W[n] = wilder_array(dev, n)
    # verify the precomputed Wilder against the shipped _wilder_rsi on sampled bars
    maxdiff = 0.0
    for n in (2, 7, 14, 21):
        arr = wilder_array(dev, n) if n == 2 else W[n]
        for i in range(rs.WARMUP, len(dev), 97):
            maxdiff = max(maxdiff, abs(arr[i] - rs._wilder_rsi(dev, i, n)))
    rs.SINGLE["_w_rsi"] = r_rsi_wilder
    out = {"sym": sym, "cls": cls, "cost": cost, "dev_bars": len(dates),
           "first": dates[0], "last": dates[-1], "wilder_maxdiff": maxdiff, "cells": []}

    def positions(fn, p):
        pos, seq = 0, []
        for i in range(rs.WARMUP, len(dev)):
            pos = fn(dev, i, p, pos)
            seq.append(pos)
        return seq

    def cell(family_key, fn_c, fn_w, p, fam):
        res = {"family": fam, "params": p}
        for arm, key, fn in (("C", fn_c[0], fn_c[1]), ("W", fn_w[0], fn_w[1])):
            pos = positions(fn, p)
            net = rs.single_returns({sym: dev}, key, p, cost)
            gross = rs.single_returns({sym: dev}, key, p, 0.0)
            ent = sum(1 for k in range(1, len(pos)) if pos[k] and not pos[k - 1]) + (1 if pos and pos[0] else 0)
            res[arm] = {"net": net, "gross": gross, "trades": ent, "held": sum(pos), "pos": pos}
        pc, pw = res["C"].pop("pos"), res["W"].pop("pos")
        res["disagree"] = sum(1 for a, b2 in zip(pc, pw) if a != b2) / len(pc)
        return res

    for p in rs.GRIDS["rsi_reversion"][0]:
        out["cells"].append(cell("rsi_reversion", ("rsi_reversion", rs.r_rsi),
                                 ("_w_rsi", r_rsi_wilder), p, "rsi_reversion"))
    if cls == "equity":
        shipped_w = rs._wilder_rsi
        def r2_cutler(ss, i, p, pos):
            rs._wilder_rsi = cutler_rsi
            try:
                return shipped_w.__globals__["r_rsi2_trend"](ss, i, p, pos)
            finally:
                rs._wilder_rsi = shipped_w
        rs.SINGLE["_c_rsi2"] = r2_cutler
        for p in rs.GRIDS["rsi2_trend"][0]:
            out["cells"].append(cell("rsi2_trend", ("_c_rsi2", r2_cutler),
                                     ("rsi2_trend", rs.r_rsi2_trend), p, "rsi2_trend"))
    out["dates"] = dates
    return out


if __name__ == "__main__":
    pre = open(os.path.join(HERE, "preregistration.md"), "rb").read().replace(b"\r\n", b"\n")
    h = hashlib.sha1(pre).hexdigest()
    rec = open(os.path.join(HERE, "prereg_sha1.txt")).read().strip()
    assert h == rec, ("preregistration moved since it was hashed", h, rec)
    syms = cells()
    print(len(syms), "instruments", flush=True)
    with Pool(14) as pool:
        res = pool.map(run_inst, syms, chunksize=1)
    with open(os.path.join(HERE, "raw.json"), "w") as fh:
        json.dump(res, fh)
    print("done", sum(1 for r in res if "skip" not in r), "kept")
