"""MC gate for F14 / R-CL858-1: is a WEEKLY re-read of the S&P 500 roster page no
worse than reading it less often, in member-days wrong, on planted index worlds
with announcement lag, damage, and long-lived quiet damage?

Pre-registered in research/R-CL858-1-roster-read.md, section "Step 4a —
pre-registration (committed before the gate script exists)", commit 5c30ca57,
before this file was written. Every number below is that section's.

COMPUTATION. A change removes one member and adds a new name, so while a
reader's roster does not reflect it, the reader is wrong by exactly 2 names.
A change effective on day e and shown on the page from day s = e + lag is
reflected from the reader's first SUCCESSFUL read on or after s. So its
member-days wrong are 2 x (that read's day, capped at the world's end, minus e).
A quiet damage episode on the page over [a, a+L) is held by a reader from its
first successful read inside it until its first successful read after it: 2
names a day. A read landing on a mass deletion is refused when the reader has
the acceptance check; without the check (the plant) it succeeds and the reader
holds a BLANK roster, wrong by every member (500) until its next clean read;
for change reflection such a read is counted as a read, a stated
simplification that can only make the plant look better.

  W1  BASE: WEEKLY <= QUARTERLY and WEEKLY <= MONTHLY, every seed
  W2  STRESS: WEEKLY <= QUARTERLY, every seed
  W3  WEEKLY <= NEVER, both worlds, every seed
  P   THE PLANT, BASE: WEEKLY_NOCHECK > WEEKLY, every seed (else the gate is unsound)

Run: py -3.14 scripts/mc_cl858_1_roster_cadence.py [--seed N ...] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": [
        "WEEKLY_NOCHECK: the weekly read with no acceptance check; a read landing on a mass deletion "
        "leaves a blank roster. P needs its mean error ABOVE WEEKLY's in every seed.",
        "NEVER: the roster held from day 0; W3 needs WEEKLY no worse.",
    ],
    "green": [
        "WEEKLY with the acceptance check: W1 no worse than MONTHLY and QUARTERLY in the base world, W2 "
        "no worse than QUARTERLY in the stress world, W3 no worse than NEVER, every seed.",
    ],
    "same_path": (
        "One world, every arm: the same change events, edit lags and damage; the arms differ only in "
        "their read days and whether a read is checked."),
    "seeds": {"fixed": [8581, 85812],
              "fresh": "202611208, passed with --seed, run once after the fixed seeds"},
}

MEMBERS, DAYS = 500, 3650
P_CHANGE_DAY = 247 / 5478                  # measured, step 1
COUNT_P = (0.72, 0.23, 0.05)               # a priori, mean 1.33 (328 over 247, measured)
LAG_MAX = 3                                # a priori, uniform 0..3 days (graded E)
P_MASS_DELETION = 0.0037                   # per read, step 2 row 4 (C)
QUIET_PER_YEAR = 1.0                       # stress world, a priori
QUIET_LEN = (90, 365)                      # stress world, step 2 row 6 (C)
WORLDS = 300
ARMS = {"DAILY": 1, "WEEKLY": 7, "MONTHLY": 30, "QUARTERLY": 91}


def world(rng, stress: bool):
    days = np.nonzero(rng.random(DAYS) < P_CHANGE_DAY)[0]
    counts = rng.choice([1, 2, 3], size=len(days), p=COUNT_P)
    eff = np.repeat(days, counts)
    shown = eff + rng.integers(0, LAG_MAX + 1, size=len(eff))
    episodes = []
    if stress:
        n = rng.poisson(QUIET_PER_YEAR * DAYS / 365)
        for _ in range(n):
            a = int(rng.integers(0, DAYS))
            episodes.append((a, a + int(rng.integers(QUIET_LEN[0], QUIET_LEN[1] + 1))))
    return eff, shown, episodes


def error(eff, shown, episodes, read_days, damaged, check: bool) -> float:
    """Member-days wrong for one reader. `read_days` ascending, day 0 included and
    clean; `damaged` marks reads landing on a mass deletion."""
    ok = read_days[~damaged] if check else read_days
    # first successful read on or after each change's shown day
    idx = np.searchsorted(ok, shown, side="left")
    first = np.where(idx < len(ok), ok[np.minimum(idx, len(ok) - 1)], DAYS)
    first = np.minimum(first, DAYS)
    total = 2.0 * np.clip(first - eff, 0, None).sum()
    for a, b in episodes:
        i = np.searchsorted(ok, a, side="left")
        j = np.searchsorted(ok, b, side="left")
        if i < len(ok) and ok[i] < b:
            start = ok[i]
            end = ok[j] if j < len(ok) else DAYS
            total += 2.0 * (min(end, DAYS) - start)
    if not check:
        bad = read_days[damaged]
        for r in bad:
            k = np.searchsorted(read_days, r, side="right")
            nxt = read_days[k] if k < len(read_days) else DAYS
            total += MEMBERS * (min(nxt, DAYS) - r)
    return float(total)


def one(rng, stress: bool) -> dict:
    eff, shown, episodes = world(rng, stress)
    out = {}
    for name, k in ARMS.items():
        reads = np.arange(0, DAYS, k)
        dmg = rng.random(len(reads)) < P_MASS_DELETION
        dmg[0] = False
        out[name] = error(eff, shown, episodes, reads, dmg, True)
        if name == "WEEKLY":
            out["WEEKLY_NOCHECK"] = error(eff, shown, episodes, reads, dmg, False)
    out["NEVER"] = error(eff, shown, episodes, np.array([0]), np.array([False]), True)
    return out


def run(seed: int) -> dict:
    rng = np.random.default_rng(seed)
    res = {}
    for kind, stress in (("BASE", False), ("STRESS", True)):
        rows = [one(rng, stress) for _ in range(WORLDS)]
        res[kind] = {k: float(np.mean([r[k] for r in rows])) for k in rows[0]}
    b, s = res["BASE"], res["STRESS"]
    v = {"seed": seed, "worlds_per_kind": WORLDS, "mean_member_days_wrong": res,
         "W1": b["WEEKLY"] <= b["QUARTERLY"] and b["WEEKLY"] <= b["MONTHLY"],
         "W2": s["WEEKLY"] <= s["QUARTERLY"],
         "W3": b["WEEKLY"] <= b["NEVER"] and s["WEEKLY"] <= s["NEVER"],
         "P_plant_red": b["WEEKLY_NOCHECK"] > b["WEEKLY"]}
    v["GATE_SOUND"] = v["P_plant_red"]
    v["PASS"] = bool(v["GATE_SOUND"] and v["W1"] and v["W2"] and v["W3"])
    return v


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    runs = [run(s) for s in (a.seed or R24["seeds"]["fixed"])]
    doc = {"prereg": "research/R-CL858-1-roster-read.md Step 4a (5c30ca57)", "r24": R24, "runs": runs}
    text = json.dumps(doc, indent=1, sort_keys=True)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    print(text)
    ok = all(v["PASS"] for v in runs)
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
