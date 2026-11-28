"""F03 / CL-941: does SCAN find a junk first bar in a cached daily series without
neutralising real first days? SCAN against MAD1 (the outlier policy's band run
one-sided), ALL and NONE, on our own series with planted junk.

    py -3.14 scripts/mc_cl941_first_bar.py [--seed N] [--worlds 20000]

PRE-REGISTERED in research/R-CL941-junk-first-bar.md, "Step 4 -
pre-registration" (48f446bd), before this file was written. The base, the
planted junk, the rules, the metrics, criteria C1-C3, the plants and the
decision rule are that section's; nothing here may differ from it. Reads the
live cache READ-ONLY through `live_root` (a worktree's data/ is empty); an
absent cache is UNMEASURED (exit 2). Prints to stdout only and writes no file.
"""

from __future__ import annotations

import argparse
import csv
import glob
import math
import os
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FIXED_SEEDS = (941, 4132, 20261120)
P_PREVALENCE = 6 / 433
Z95 = 1.959963984540054
RULES = ("SCAN", "MAD1", "ALL", "NONE")

R24 = {
    "red": ["NONE fails C1 (recall 0 on planted junk)",
            "ALL fails C2 (false neutralisation 1.0 on the real set)"],
    "green": ["SCAN's recall on planted F >= 50 is 1.0"],
    "same_path": "simulate()",
    "seeds": {"fixed": [941, 4132, 20261120], "fresh": "--seed"},
}


def wilson(k: int, n: int):
    if n == 0:
        return (float("nan"), float("nan"), float("nan"))
    p = k / n
    d = 1 + Z95 ** 2 / n
    c = (p + Z95 ** 2 / (2 * n)) / d
    h = Z95 * math.sqrt(p * (1 - p) / n + Z95 ** 2 / (4 * n * n)) / d
    return (p, c - h, c + h)


def first_bars(cache_dir: Path) -> list:
    """[(name, [first 60 positive closes])] for every usable daily series."""
    out = []
    files = sorted(glob.glob(str(cache_dir / "*_ohlcv.csv")) + glob.glob(str(cache_dir / "*_daily.csv")))
    for p in files:
        try:
            with open(p, encoding="utf-8") as fh:
                rd = csv.DictReader(fh)
                vals, col = [], None
                for row in rd:
                    if col is None:
                        col = ("adjusted_close" if "adjusted_close" in row
                               else "close" if "close" in row else "")
                    if not col:
                        break
                    try:
                        vals.append(float(row[col]))
                    except (TypeError, ValueError):
                        continue
                    if len(vals) >= 60:
                        break
        except OSError:
            continue
        if len(vals) >= 52 and all(v > 0 for v in vals[:52]):
            out.append((os.path.basename(p), vals))
    return out


def moves(c):
    return [math.log(c[i + 1] / c[i]) for i in range(len(c) - 1)]


def flags(c) -> dict:
    """Which rules neutralise bar 0 of the closes c."""
    r = moves(c)
    r0 = r[0]
    scan = abs(r0) > math.log(2) and abs(r0) > 5 * max(abs(x) for x in r[1:5])
    fwd = r[1:51]
    med = statistics.median(fwd)
    mad = statistics.median([abs(x - med) for x in fwd])
    mad1 = abs(r0 - med) > 10 * mad if mad > 0 else False
    return {"SCAN": scan, "MAD1": mad1, "ALL": True, "NONE": False}


def simulate(real: list, seed: int, worlds: int) -> dict:
    """Planted junk on REAL series: per rule, hits by F band and the error."""
    rng = random.Random(f"cl941|{seed}")
    out = {k: {"n4": 0, "hit4": 0, "n2": 0, "hit2": 0, "n50": 0, "hit50": 0,
               "err": 0.0} for k in RULES}
    for _ in range(worlds):
        _name, c = real[rng.randrange(len(real))]
        F = math.exp(rng.uniform(math.log(1.5), math.log(1000.0)))
        up = rng.random() < 0.5
        cc = list(c)
        cc[0] = c[1] * F if up else c[1] / F
        fl = flags(cc)
        for k in RULES:
            o = out[k]
            hit = fl[k]
            if F >= 4:
                o["n4"] += 1
                o["hit4"] += hit
            if F >= 2:
                o["n2"] += 1
                o["hit2"] += hit
            if F >= 50:
                o["n50"] += 1
                o["hit50"] += hit
            o["err"] += 0.0 if hit else abs(math.log(F))
    for k in RULES:
        out[k]["err"] /= worlds
    return out


def real_side(real: list, mad_clean: set) -> dict:
    """Deterministic: per rule, real series neutralised and the error."""
    out = {}
    for k in RULES:
        n = hits = hits_clean = n_clean = 0
        err = 0.0
        for name, c in real:
            fl = flags(c)[k]
            n += 1
            hits += fl
            if name in mad_clean:
                n_clean += 1
                hits_clean += fl
            err += abs(math.log(c[1] / c[0])) if fl else 0.0
        out[k] = {"n": n, "false": hits, "n_clean": n_clean, "false_clean": hits_clean,
                  "err": err / n if n else float("nan")}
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
    allb = first_bars(cache) if cache.is_dir() else []
    if not allb:
        print(f"UNMEASURED: no usable daily series under {cache}")
        return 2
    real = [(n, c) for n, c in allb if not flags(c)["SCAN"]]
    mad_clean = {n for n, c in real if not flags(c)["MAD1"]}
    print(f"R-CL941 gate (pre-registration 48f446bd): {len(allb)} series read, "
          f"{len(allb) - len(real)} SCAN-flagged set aside, real set {len(real)}, "
          f"of which {len(mad_clean)} also MAD1-clean; worlds {args.worlds}; seeds {seeds}")
    rs = real_side(real, mad_clean)
    for k in RULES:
        r = rs[k]
        print(f"  real side {k:5s} false neutralisation {_fmt(wilson(r['false'], r['n']))} "
              f"({r['false']} of {r['n']}); on the MAD1-clean {r['false_clean']} of {r['n_clean']}; "
              f"mean error {r['err']:.5f}")
    c1 = c2 = c3 = True
    green = True
    red_none = red_all = True
    fails = []
    c2 = rs["SCAN"]["false"] / rs["SCAN"]["n"] <= 0.01
    if not c2:
        fails.append(f"C2: SCAN neutralises {rs['SCAN']['false']} of {rs['SCAN']['n']} real first days")
    red_all = rs["ALL"]["false"] / rs["ALL"]["n"] > 0.01
    for seed in seeds:
        sim = simulate(real, seed, args.worlds)
        print(f"\nseed {seed}:")
        mix = {}
        for k in RULES:
            o = sim[k]
            mix[k] = P_PREVALENCE * o["err"] + (1 - P_PREVALENCE) * rs[k]["err"]
            print(f"  {k:5s} recall F>=4 {_fmt(wilson(o['hit4'], o['n4']))}  F>=2 {_fmt(wilson(o['hit2'], o['n2']))}  "
                  f"F>=50 {o['hit50']}/{o['n50']}  planted error {o['err']:.4f}  mixture error {mix[k]:.5f}")
        rec = sim["SCAN"]["hit4"] / sim["SCAN"]["n4"]
        if rec < 0.95:
            c1 = False
            fails.append(f"C1 seed {seed}: SCAN recall on F>=4 {rec:.4f}")
        if not all(mix["SCAN"] <= mix[k] for k in ("NONE", "ALL", "MAD1")):
            c3 = False
            fails.append(f"C3 seed {seed}: mixture SCAN {mix['SCAN']:.5f} vs "
                         + ", ".join(f"{k} {mix[k]:.5f}" for k in ("NONE", "ALL", "MAD1")))
        if sim["SCAN"]["hit50"] != sim["SCAN"]["n50"]:
            green = False
        if sim["NONE"]["hit4"] != 0:
            red_none = False
        mad_rec = sim["MAD1"]["hit4"] / sim["MAD1"]["n4"]
        print(f"  (MAD1 against the same bars: recall F>=4 {mad_rec:.4f})")
    mad_meets = (rs["MAD1"]["false"] / rs["MAD1"]["n"] <= 0.01)
    print("\nSCAN criteria:", {"C1": c1, "C2": c2, "C3": c3})
    for f in fails:
        print("  FAIL", f)
    print("MAD1 meets C2:", mad_meets)
    print("plants:", {"RED NONE fails C1": red_none, "RED ALL fails C2": red_all,
                      "GREEN SCAN catches every F>=50": green})
    print("VERDICT:", "SCAN MEETS C1-C3" if (c1 and c2 and c3) else
          "SCAN FAILS " + ", ".join(k for k, v in (("C1", c1), ("C2", c2), ("C3", c3)) if not v))
    print("PLANTS:", "OK" if (red_none and red_all and green) else "A PLANT DID NOT BEHAVE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
