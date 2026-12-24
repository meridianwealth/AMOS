r"""R-CL1186-1 gate (F352 / CL-1186, session A8, 2026-12-24): the policies pre-registered in
research/R-CL1186-1-partial-base-four-steps.md section 9 (commit ad77b7f0), run as written.

    py -3.14 scripts/mc_r_cl1186_1_partial_base.py [--fresh N]

Prints one JSON object to stdout and writes nothing. Exit 0 only when every gating criterion (C1-C4) holds
on every seed. Every policy reads the same synthetic world through the repo's own
`adaptive_apex.governance.suite_compare.compare`; the policies differ only in the guard in front of it.
No wall clock is read in any decision (S8); the fresh seed is drawn once and printed.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adaptive_apex.governance import suite_compare as SC  # noqa: E402

R24 = {
    "red": ["K0: today's comparison reads PASS on a partial base with GREEN items (UNMEASURED >= 55/60, f >= 0.01) "
            "and misses a regression in its unreported part (MISSED >= 55/60, f <= 0.5)",
            "K2(0): refuses a healthy base whose reference drifted by +1 (REFUSED >= 55/60)",
            "K2(10): passes a base short by one item (UNMEASURED >= 55/60)",
            "K4(0.84), K4(0.90): refuse a healthy release that grew 25% (REFUSED >= 55/60); K4(0.84) passes a base "
            "at 0.999 or all-but-one (UNMEASURED >= 55/60)"],
    "green": ["K3': MISSED = 0 and UNMEASURED = 0 in every truncated cell; REFUSED = 0 in H-clean, H-drift-minus, "
              "H-grow, H-ids; H-reg FAIL 60/60"],
    "same_path": "one suite_compare.compare(base_reported, cand_reported) per world; K3', K2(t), K4(r) are guards "
                 "placed before that one call over the same world, K0 is the call alone",
    "seeds": {"fixed": [1186, 20261224], "fresh": "a 32-bit integer drawn from the OS at run time"},
    "PREREG": "ad77b7f0, amended for round 2 by 5f05c0f4 (worlds only)",
}

NS = (500, 5000, 15000)
FS = (0.0007, 0.01, 0.5, 0.9, 0.999, "all-but-one")
REGS = ("none", "reported", "unreported")
WORLDS = 60
BLIND, GROW, GROW_H, IDVAR = 0.01, 0.10, 0.25, 0.02
POLICIES = ("K0", "K3'", "K2(0)", "K2(1)", "K2(10)", "K4(0.84)", "K4(0.90)")


def world(rng, n, *, trunc_side=None, f=None, reg="none", grow=GROW, drift=0, idvar_side=None):
    base_ids = [f"b{i}" for i in range(n)]
    new_ids = [f"c{i}" for i in range(int(round(grow * n)))]
    blind = set(rng.choice(n, size=max(1, int(round(BLIND * n))), replace=False).tolist())
    base = {k: (SC.FAILED if i in blind else SC.GREEN) for i, k in enumerate(base_ids)}
    cand = dict(base)
    cand.update({k: SC.GREEN for k in new_ids})
    enum = {"base": set(base), "candidate": set(cand)}
    rep = {"base": dict(base), "candidate": dict(cand)}
    unreported = set()
    if trunc_side:
        side = rep[trunc_side]
        ids = list(side)
        # round 2 (amendment 5f05c0f4): a truncated side reports 1 .. size-1 items
        keep_n = len(ids) - 1 if f == "all-but-one" else min(len(ids) - 1, max(1, int(np.floor(f * len(ids)))))
        keep = set(rng.choice(len(ids), size=keep_n, replace=False).tolist())
        unreported = {k for i, k in enumerate(ids) if i not in keep}
        rep[trunc_side] = {k: v for k, v in side.items() if k not in unreported}
    if reg != "none":
        green = [k for k in base_ids if base[k] == SC.GREEN]
        if trunc_side and reg == "reported":
            pool = [k for k in green if k not in unreported]
        elif trunc_side and reg == "unreported":
            pool = [k for k in green if k in unreported]
        else:
            pool = green
        if not pool:
            return None
        r = pool[int(rng.integers(len(pool)))]
        if r in rep["candidate"]:
            rep["candidate"][r] = SC.FAILED
    if idvar_side:
        ids = sorted(enum[idvar_side])
        m = max(1, int(round(IDVAR * len(ids))))
        pick = set(rng.choice(len(ids), size=m, replace=False).tolist())
        enum[idvar_side] = {(k + "[x]" if i in pick else k) for i, k in enumerate(ids)}
    ref = n + drift
    # round 2 (amendment 5f05c0f4): the truth is read from the world, never from the cell
    return {"rep": rep, "enum": enum, "ref": ref, "reg": reg != "none", "trunc": bool(unreported)}


def verdicts(w):
    k0 = SC.compare(w["rep"]["base"], w["rep"]["candidate"])["status"]
    nb, nc = len(w["rep"]["base"]), len(w["rep"]["candidate"])
    short = nb < len(w["enum"]["base"]) or nc < len(w["enum"]["candidate"])
    out = {"K0": k0, "K3'": "INCOMPLETE" if short else k0}
    for t in (0, 1, 10):
        out[f"K2({t})"] = "INCOMPLETE" if nb < w["ref"] - t else k0
    for r in (0.84, 0.90):
        out[f"K4({r:.2f})"] = "INCOMPLETE" if (nc == 0 or nb / nc < r) else k0
    return out


def cells():
    for n in NS:
        for side in ("base", "candidate"):
            for f in FS:
                for reg in REGS:
                    yield f"T({side},{f},{reg})|n={n}", dict(n=n, trunc_side=side, f=f, reg=reg)
        yield f"H-clean|n={n}", dict(n=n)
        yield f"H-reg|n={n}", dict(n=n, reg="any")
        yield f"H-drift-minus|n={n}", dict(n=n, drift=1)
        yield f"H-grow|n={n}", dict(n=n, grow=GROW_H)
        yield f"H-ids|n={n}", dict(n=n, idvar_side="base")


def run_seed(seed):
    res = {}
    for ci, (name, kw) in enumerate(cells()):
        rng = np.random.default_rng([seed, ci])
        cnt = {p: {"MISSED": 0, "UNMEASURED": 0, "REFUSED": 0, "FAIL": 0, "INCOMPLETE": 0} for p in POLICIES}
        made = 0
        miss_counts = []
        for _ in range(WORLDS):
            w = world(rng, **kw)
            if w is None:
                continue
            made += 1
            v = verdicts(w)
            if kw.get("trunc_side") == "candidate" and not w["reg"]:
                c = SC.compare(w["rep"]["base"], w["rep"]["candidate"])
                miss_counts.append(sum(1 for x in c["regressions"] if x["candidate"] == SC.MISSING))
            for p in POLICIES:
                s = v[p]
                cnt[p]["FAIL"] += s == SC.FAIL
                cnt[p]["INCOMPLETE"] += s == "INCOMPLETE"
                if s == SC.PASS and w["reg"]:
                    cnt[p]["MISSED"] += 1
                if s == SC.PASS and w["trunc"]:
                    cnt[p]["UNMEASURED"] += 1
                if not w["trunc"] and not w["reg"] and s != SC.PASS:
                    cnt[p]["REFUSED"] += 1
        res[name] = {"worlds": made, "counts": cnt,
                     **({"k0_missing_regressions_mean": float(np.mean(miss_counts))} if miss_counts else {})}
    return res


def criteria(res):
    def cellsof(prefix):
        return {k: v for k, v in res.items() if k.startswith(prefix)}
    c = {}
    k3 = "K3'"
    c["C1"] = (all(v["counts"][k3]["MISSED"] == 0 and v["counts"][k3]["UNMEASURED"] == 0
                   for v in cellsof("T(").values())
               and all(v["counts"][k3]["REFUSED"] == 0 for k, v in res.items()
                       if k.split("|")[0] in ("H-clean", "H-drift-minus", "H-grow", "H-ids"))
               and all(v["counts"][k3]["FAIL"] == WORLDS for v in cellsof("H-reg").values()))
    c2 = []
    for k, v in cellsof("T(base,").items():
        f = k.split(",")[1]
        fv = 1.0 if f == "all-but-one" else float(f)
        if k.startswith("T(base,") and k.split(",")[2].startswith("none") and fv >= 0.01:
            c2.append(v["counts"]["K0"]["UNMEASURED"] >= 55)
        if k.split(",")[2].startswith("unreported") and fv <= 0.5:
            c2.append(v["counts"]["K0"]["MISSED"] >= 55)
    c["C2"] = bool(c2) and all(c2)
    c["C3"] = (all(v["counts"]["K2(0)"]["REFUSED"] >= 55 for v in cellsof("H-drift-minus").values())
               and all(v["counts"]["K2(10)"]["UNMEASURED"] >= 55 for v in cellsof("T(base,all-but-one,none)").values()))
    c["C4"] = (all(v["counts"][p]["REFUSED"] >= 55 for v in cellsof("H-grow").values() for p in ("K4(0.84)", "K4(0.90)"))
               and all(v["counts"]["K4(0.84)"]["UNMEASURED"] >= 55
                       for k, v in res.items() if k.startswith(("T(base,0.999,none)", "T(base,all-but-one,none)"))))
    return c


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int)
    a = ap.parse_args(argv)
    fresh = a.fresh if a.fresh is not None else int.from_bytes(os.urandom(4), "little")
    seeds = list(R24["seeds"]["fixed"]) + [fresh]
    runs = []
    for s in seeds:
        res = run_seed(s)
        runs.append({"seed": s, "criteria": criteria(res), "cells": res})
    ok = all(all(r["criteria"].values()) for r in runs)
    print(json.dumps({"gate": "mc_r_cl1186_1_partial_base", "prereg": R24["PREREG"], "seeds": seeds,
                      "fresh_seed": fresh, "runs": runs, "verdict": "GREEN" if ok else "RED"}, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
