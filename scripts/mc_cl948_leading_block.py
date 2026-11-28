"""F03 / CL-948 (and CL-941's vacuous C2): does B1C find a leading block of
1-20 bars on a wrong basis without neutralising genuine starts? B1C against
SCAN (its one-bar case, CL-941's rule), NONE and the ALL20 plant.

    py -3.14 scripts/mc_cl948_leading_block.py [--seed N] [--worlds 20000]

PRE-REGISTERED in research/R-CL948-leading-block.md, "Step 4 -
pre-registration" (9b5b236a), before this file was written. The base, the
genuine starts, the planted blocks, the rules, the metrics, criteria C1-C3,
the plants and the decision rule are that section's. Two readings the
section leaves open are fixed HERE, before any result, and named:
  * a planted world counts as CAUGHT only when the rule flags the exact
    planted block length (a wrong length neutralises the wrong bars);
    "flagged at any length" is reported beside it;
  * where several jumps qualify, B1C takes the LARGEST (as the step-1 scan
    did).
Reads the live cache READ-ONLY through `live_root`; an absent cache is
UNMEASURED (exit 2). Prints to stdout only and writes no file.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import math
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

FIXED_SEEDS = (948, 5127, 20261120)
P_PREVALENCE = 7 / 433
MAX_BLOCK = 20
JUMP = math.log(2.0)
MULT = 5.0
NEXT = 4
GAP_DAYS = 7
START_STEP = 250
WINDOW = 80
Z95 = 1.959963984540054

R24 = {
    "red": ["NONE fails C1", "SCAN fails C1 overall (blocks longer than one bar)",
            "ALL20 fails C2 (neutralises every genuine start)"],
    "green": ["on planted L=1 worlds whose first gap is <= 7 days, B1C's flag equals SCAN's"],
    "same_path": "simulate()",
    "seeds": {"fixed": [948, 5127, 20261120], "fresh": "--seed"},
}


def wilson(k: int, n: int):
    if n == 0:
        return (float("nan"), float("nan"), float("nan"))
    p = k / n
    d = 1 + Z95 ** 2 / n
    c = (p + Z95 ** 2 / (2 * n)) / d
    h = Z95 * math.sqrt(p * (1 - p) / n + Z95 ** 2 / (4 * n * n)) / d
    return (p, c - h, c + h)


def _days(a: str, b: str) -> int:
    return (datetime.date.fromisoformat(b[:10]) - datetime.date.fromisoformat(a[:10])).days


def b1c(dates, closes, max_block: int = MAX_BLOCK) -> int:
    """The block length B1C flags (bars 0..L-1), or 0."""
    r = [math.log(closes[k + 1] / closes[k]) for k in range(len(closes) - 1)]
    best, best_j = 0, 0.0
    for i in range(1, max_block + 1):
        if i + NEXT > len(r):
            break
        j = r[i - 1]
        inside = max((abs(x) for x in r[:i - 1]), default=0.0)
        nxt = max(abs(x) for x in r[i:i + NEXT])
        if (abs(j) > JUMP and abs(j) > MULT * inside and abs(j) > MULT * nxt
                and _days(dates[i - 1], dates[i]) <= GAP_DAYS and abs(j) > abs(best_j)):
            best, best_j = i, j
    return best


def scan(dates, closes) -> int:
    return b1c(dates, closes, max_block=1)


def rule(name, dates, closes) -> int:
    if name == "B1C":
        return b1c(dates, closes)
    if name == "SCAN":
        return scan(dates, closes)
    if name == "ALL20":
        return MAX_BLOCK
    return 0


RULES = ("B1C", "SCAN", "NONE", "ALL20")


def load(cache: Path) -> list:
    """[(name, dates, closes)] for every series CL-941's loader admits."""
    import mc_cl941_first_bar as g941
    admitted = {n for n, _c in g941.first_bars(cache)}
    out = []
    for name in sorted(admitted):
        p = cache / name
        dates, closes = [], []
        with open(p, encoding="utf-8") as fh:
            rd = csv.DictReader(fh)
            col = None
            for row in rd:
                if col is None:
                    col = "adjusted_close" if "adjusted_close" in row else "close"
                try:
                    v = float(row[col])
                except (TypeError, ValueError):
                    continue
                dates.append(row.get("date") or "")
                closes.append(v)
        out.append((name, dates, closes))
    return out


def genuine_starts(series: list) -> list:
    """[(name, start, dates window, closes window)] cut from mid-history."""
    out = []
    for name, d, c in series:
        s = START_STEP
        while s + WINDOW <= len(c):
            wc, wd = c[s:s + WINDOW], d[s:s + WINDOW]
            if all(v > 0 for v in wc) and all(wd):
                out.append((name, s, wd, wc))
            s += START_STEP
    return out


def real_side(starts: list) -> dict:
    out = {}
    for k in RULES:
        n = hit = 0
        err = 0.0
        for _name, _s, wd, wc in starts:
            L = rule(k, wd, wc)
            n += 1
            if L:
                hit += 1
                err += abs(math.log(wc[L] / wc[0]))
        out[k] = {"n": n, "false": hit, "err": err / n if n else float("nan")}
    return out


def simulate(starts: list, seed: int, worlds: int) -> dict:
    rng = random.Random(f"cl948|{seed}")
    out = {k: {"n4": 0, "hit4": 0, "any4": 0, "n4_l1": 0, "hit4_l1": 0, "n4_lm": 0,
               "hit4_lm": 0, "err": 0.0} for k in RULES}
    green_n = green_ok = 0
    for _ in range(worlds):
        _name, _s, wd, wc = starts[rng.randrange(len(starts))]
        L = rng.randint(1, MAX_BLOCK)
        F = math.exp(rng.uniform(math.log(1.5), math.log(1000.0)))
        up = rng.random() < 0.5
        f = F if up else 1.0 / F
        cc = [v * f if k < L else v for k, v in enumerate(wc)]
        got = {k: rule(k, wd, cc) for k in RULES}
        for k in RULES:
            o = out[k]
            caught = got[k] == L
            if F >= 4:
                o["n4"] += 1
                o["hit4"] += caught
                o["any4"] += bool(got[k])
                if L == 1:
                    o["n4_l1"] += 1
                    o["hit4_l1"] += caught
                else:
                    o["n4_lm"] += 1
                    o["hit4_lm"] += caught
            o["err"] += 0.0 if caught else abs(math.log(F))
        if L == 1 and _days(wd[0], wd[1]) <= GAP_DAYS:
            green_n += 1
            green_ok += bool(got["B1C"]) == bool(got["SCAN"])
    for k in RULES:
        out[k]["err"] /= worlds
    out["_green"] = (green_ok, green_n)
    return out


def _fmt(t):
    return f"{t[0]:.4f} [{t[1]:.4f}, {t[2]:.4f}]"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None, help="one fresh seed, not a fixed one")
    ap.add_argument("--worlds", type=int, default=20000)
    args = ap.parse_args(argv)
    seeds = list(FIXED_SEEDS)
    if args.seed is not None:
        if args.seed in FIXED_SEEDS:
            ap.error("a fresh seed equal to a fixed seed is no fresh seed")
        seeds.append(args.seed)
    from adaptive_apex.governance.live_root import live_root
    cache = Path(live_root(ROOT)) / "data" / "cache"
    series = load(cache) if cache.is_dir() else []
    starts = genuine_starts(series)
    if not starts:
        print(f"UNMEASURED: no usable daily series under {cache}")
        return 2
    print(f"R-CL948 gate (pre-registration 9b5b236a): {len(series)} series, "
          f"{len(starts)} genuine starts; worlds {args.worlds}; seeds {seeds}")
    rs = real_side(starts)
    for k in RULES:
        r = rs[k]
        print(f"  genuine starts {k:5s} false neutralisation {_fmt(wilson(r['false'], r['n']))} "
              f"({r['false']} of {r['n']}); mean erased |ln| {r['err']:.5f}")
    c1 = c3 = True
    c2 = rs["B1C"]["false"] / rs["B1C"]["n"] <= 0.01
    scan_bar = rs["SCAN"]["false"] / rs["SCAN"]["n"] <= 0.01
    red_none = red_scan = True
    red_all = rs["ALL20"]["false"] / rs["ALL20"]["n"] > 0.01
    green = True
    fails = []
    if not c2:
        fails.append(f"C2: B1C flags {rs['B1C']['false']} of {rs['B1C']['n']} genuine starts")
    for seed in seeds:
        sim = simulate(starts, seed, args.worlds)
        print(f"\nseed {seed}:")
        mix = {}
        for k in RULES:
            o = sim[k]
            mix[k] = P_PREVALENCE * o["err"] + (1 - P_PREVALENCE) * rs[k]["err"]
            print(f"  {k:5s} recall F>=4 {_fmt(wilson(o['hit4'], o['n4']))}  "
                  f"L=1 {_fmt(wilson(o['hit4_l1'], o['n4_l1']))}  L>=2 {_fmt(wilson(o['hit4_lm'], o['n4_lm']))}  "
                  f"flagged at any length {o['any4'] / o['n4']:.4f}  mixture error {mix[k]:.5f}")
        rec = sim["B1C"]["hit4"] / sim["B1C"]["n4"]
        if rec < 0.95:
            c1 = False
            fails.append(f"C1 seed {seed}: B1C recall {rec:.4f}")
        if not (mix["B1C"] <= mix["SCAN"] and mix["B1C"] <= mix["NONE"]):
            c3 = False
            fails.append(f"C3 seed {seed}: B1C {mix['B1C']:.5f} vs SCAN {mix['SCAN']:.5f}, NONE {mix['NONE']:.5f}")
        if sim["NONE"]["hit4"] / sim["NONE"]["n4"] >= 0.95:
            red_none = False
        if sim["SCAN"]["hit4"] / sim["SCAN"]["n4"] >= 0.95:
            red_scan = False
        gok, gn = sim["_green"]
        print(f"  GREEN twin: B1C's flag equals SCAN's on {gok} of {gn} L=1 worlds")
        if gok != gn:
            green = False
    print("\nB1C criteria:", {"C1": c1, "C2": c2, "C3": c3})
    for f in fails:
        print("  FAIL", f)
    print("CL-941 (SCAN on genuine starts, against its own 0.01 bar):",
          "MEETS" if scan_bar else "FAILS",
          f"({rs['SCAN']['false']} of {rs['SCAN']['n']})")
    print("plants:", {"RED NONE fails C1": red_none, "RED SCAN fails C1": red_scan,
                      "RED ALL20 fails C2": red_all, "GREEN B1C==SCAN at L=1": green})
    print("VERDICT:", "B1C MEETS C1-C3" if (c1 and c2 and c3) else
          "B1C FAILS " + ", ".join(k for k, v in (("C1", c1), ("C2", c2), ("C3", c3)) if not v))
    print("PLANTS:", "OK" if (red_none and red_scan and red_all and green) else "A PLANT DID NOT BEHAVE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
