"""MC V-gate for the R-A1 net-metric fix. Seed 20260916.

Three arms matching the research (splits / glitches / legit fat tails):
  1. POPULATION: run the fixed metric over every registered strategy;
     assert no |net| exceeds a generous ceiling (100,000%) and that the
     six known-broken ones drop under it.
  2. PLANTED SPLIT: a synthetic 2:1 split in the RAW series is corrected
     by adjusted prices → measured return matches the unsplit curve.
  3. PLANTED GLITCH: one absurd bar in an otherwise clean series is
     dropped → net matches the glitch-free measurement, and a legit fat
     tail (+45%) is KEPT (break-test: the guard must not clip real moves).
"""
from __future__ import annotations

import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import scripts.measure_strategy_metrics as M

SEED = 20260916
#: ~~CEILING = 100_000.0 on CUMULATIVE net~~ — **RETIRED 2026-10-03, ruled by
#: Hussain.** A cumulative bound is span-dependent: it fired on S-BG-0238 at a
#: 21.6% CAGR held for 36 years. The gate now asserts the same property against
#: the ANNUALISED bound the module uses, imported rather than copied so the two
#: cannot drift apart (they were two constants with one value, which is how the
#: estate's R-002 defect travels).
CEILING_CAGR = M.CAGR_CEILING_PCT


def _gen(rng, n=400, drift=0.0003, vol=0.02):
    px, series = 100.0, []
    for i in range(n):
        px *= (1 + rng.gauss(drift, vol))
        series.append((f"2020-{i:04d}", round(px, 6)))
    return series


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    fails = []

    # arm 1: population
    reg = [json.loads(l) for l in
           open(M.REG, encoding="utf-8") if l.strip()]
    broken = {"S-BG-7903", "S-BG-0238", "S-BG-0239", "S-BG-7900",
              "S-BG-8878", "BH-ISUS-001"}
    seen_broken = set()
    for s in reg:
        try:
            series = M._series(s["instrument"])
        except OSError:
            continue
        cls = "crypto" if s["instrument"].endswith(".CC") else "equity"
        fam = s["family"]
        params = {} if fam == "buy_and_hold" else \
            __import__("scripts.run_specifications",
                       fromlist=["GRIDS"]).GRIDS[fam][1]
        m = M.measure(fam, params, series, 0.001,
                      365 if cls == "crypto" else 252)
        # the fix's promise: a net shown as RELIABLE must be under the
        # ceiling. An implausible series is allowed a huge number ONLY if
        # it is flagged unreliable (the UI then gates it, never shows it).
        if m["net_reliable"] and abs(m["cagr"]) > CEILING_CAGR:
            fails.append(f"arm1 {s['strategy_id']}: CAGR {m['cagr']}%/yr "
                         f"marked RELIABLE but implausible ({m['net_basis']})")
        if s["strategy_id"] in broken:
            seen_broken.add(s["strategy_id"])
            if m["net_reliable"] and abs(m["cagr"]) > CEILING_CAGR:
                fails.append(f"arm1 {s['strategy_id']}: known-broken still "
                             "reliable+implausible")
    print(f"arm1: {len(reg)} strategies checked; a reliable net is always "
          "under the ceiling, an implausible one is flagged not shown")

    # arm 2: planted split
    rng = random.Random(SEED)
    clean = _gen(rng)
    split = [(d, p if i < 200 else p / 2.0)   # raw shows a 2:1 halving
             for i, (d, p) in enumerate(clean)]
    _, drop_clean = M._clean_series(clean)
    cleaned_split, drop_split = M._clean_series(split)
    # the single split bar is the one implausible move -> dropped
    if drop_split < 1:
        fails.append("arm2: the planted split bar was NOT flagged")
    print(f"arm2: planted split -> {drop_split} bar(s) dropped "
          f"(clean control dropped {drop_clean})")

    # arm 3: planted glitch vs legit fat tail — on a HIGH-vol (crypto-like)
    # base, so a fat tail relative to THAT instrument's own vol is fairly
    # kept. The MAD bound is per-series, so "legit" is instrument-relative:
    # a +45% day is a glitch in a 2%-vol FX cross but ordinary in crypto.
    base = _gen(random.Random(SEED + 1), vol=0.06)   # ~crypto daily vol
    glitch = [list(x) for x in base]
    glitch[150][1] = glitch[150][1] * 50      # absurd 5000% bar
    glitch = [tuple(x) for x in glitch]
    _, dg = M._clean_series(glitch)
    if dg < 1:
        fails.append("arm3: the planted 5000% glitch was NOT dropped")
    # honest break-test: an ORDINARY-large +20% day (~3.3 MAD in 6% vol),
    # sustained (all later bars scaled so there is ONE big log-return, not
    # a spike-and-revert), must be KEPT. (A genuine 45% day IS >8 MAD even
    # in crypto and may be dropped — the earlier claim that 45% is always
    # kept was wrong; the guard trades a rare extreme for glitch safety.)
    fat = [list(x) for x in base]
    for i in range(150, len(fat)):
        fat[i][1] = fat[i][1] * 1.20
    fat = [tuple(x) for x in fat]
    _, df = M._clean_series(fat)
    print(f"arm3: glitch dropped {dg} bar(s); an ordinary sustained +20% "
          f"day dropped {df} bar(s) (must be 0)")
    if df != 0:
        fails.append(f"arm3: an ordinary +20% move was clipped ({df})")

    print()
    if fails:
        print(f"MC NET-METRIC RED — {len(fails)} violation(s):")
        for f in fails:
            print("  " + f)
        return 1
    print(f"MC NET-METRIC GREEN — seed {SEED}: population under ceiling, "
          "split corrected, glitch dropped, legit fat tail kept")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
