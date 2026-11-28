"""MC gate for F14 / CL-966: does folding a weekend-stamped return into the next
weekday recover the true correlation of two weekday instruments better than
joining the vendor's rows by raw date, and does it change nothing where there
are no weekend bars?

Pre-registered in research/R-CL966-fx-weekend-bars.md, section "Step 4a —
pre-registration (committed before the gate script exists)", commit 40ac4ddf,
before this file was written. Every number is that section's.

  F1  FOLD's mean error <= RAW's, every seed
  F2  with no weekend bars, FOLD == RAW exactly, every world
  P   THE PLANT: DROP's mean error > FOLD's, every seed (else the gate is unsound)

Run: py -3.14 scripts/mc_cl966_weekend_fold.py [--seed N ...] [--out PATH]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.stats.alignment import aligned_observations, pearson  # noqa: E402

R24 = {
    "red": ["DROP: the weekend-stamped return is discarded, losing the Friday-to-weekend price "
            "move; P needs its mean error ABOVE FOLD's in every seed."],
    "green": ["FOLD: the weekend-stamped return compounded into the next weekday; F1 no worse than "
              "RAW in every seed, F2 identical to RAW with no weekend bars in every world."],
    "same_path": "One world, three arms, each joined by stats/alignment.aligned_observations.",
    "seeds": {"fixed": [9661, 96612], "fresh": "202611209, run once after the fixed seeds"},
}

WEEKS, VOL, RHO = 500, 0.006, (0.2, 0.9)
P_SAT = P_SUN = 0.9
WEEKEND_SD = 0.0003
WORLDS = 400
START = dt.date(2015, 1, 5)          # a Monday


def _weekend(d: str) -> bool:
    return dt.date.fromisoformat(d).weekday() >= 5


def file_rows(closes, rng, weekend: bool):
    """The vendor's rows: the true weekday closes, plus weekend quotes."""
    rows = []
    for d, c in closes:
        rows.append((d, c))
        day = dt.date.fromisoformat(d)
        if weekend and day.weekday() == 4:
            if rng.random() < P_SAT:
                rows.append(((day + dt.timedelta(days=1)).isoformat(), c * (1 + rng.normal(0, WEEKEND_SD))))
            if rng.random() < P_SUN:
                rows.append(((day + dt.timedelta(days=2)).isoformat(), c * (1 + rng.normal(0, WEEKEND_SD))))
    return rows


def returns(rows):
    return [(d1, v1 / v0 - 1.0) for (_, v0), (d1, v1) in zip(rows, rows[1:])]


def fold(rets):
    out, carry = {}, 1.0
    for d, r in rets:
        if _weekend(d):
            carry *= 1.0 + r
            continue
        out[d] = carry * (1.0 + r) - 1.0
        carry = 1.0
    return out


def drop(rets):
    return {d: r for d, r in rets if not _weekend(d)}


def corr(a: dict, b: dict) -> float:
    r = next(iter(aligned_observations({"A": a, "B": b}, min_overlap=2)))
    return pearson(r[3], r[4])


def one(rng, weekend: bool):
    rho = rng.uniform(*RHO)
    cov = np.array([[1.0, rho], [rho, 1.0]]) * VOL * VOL
    days = [START + dt.timedelta(days=7 * w + k) for w in range(WEEKS) for k in range(5)]
    z = rng.multivariate_normal([0.0, 0.0], cov, size=len(days))
    truth = float(np.corrcoef(z[:, 0], z[:, 1])[0, 1])
    files = []
    for j in (0, 1):
        closes, c = [], 1.0
        for d, r in zip(days, z[:, j]):
            c *= 1.0 + r
            closes.append((d.isoformat(), c))
        files.append(returns(file_rows(closes, rng, weekend)))
    raw = corr(dict(files[0]), dict(files[1]))
    fo = corr(fold(files[0]), fold(files[1]))
    dr = corr(drop(files[0]), drop(files[1]))
    return {"RAW": abs(raw - truth), "FOLD": abs(fo - truth), "DROP": abs(dr - truth),
            "fold_equals_raw": fo == raw}


def run(seed: int) -> dict:
    rng = np.random.default_rng(seed)
    rows = [one(rng, True) for _ in range(WORLDS)]
    twins = [one(rng, False) for _ in range(WORLDS)]
    me = {k: float(np.mean([r[k] for r in rows])) for k in ("RAW", "FOLD", "DROP")}
    v = {"seed": seed, "worlds": WORLDS, "mean_error": me,
         "F1": me["FOLD"] <= me["RAW"],
         "F2": all(t["fold_equals_raw"] for t in twins),
         "P_plant_red": me["DROP"] > me["FOLD"]}
    v["GATE_SOUND"] = v["P_plant_red"]
    v["PASS"] = bool(v["GATE_SOUND"] and v["F1"] and v["F2"])
    return v


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    runs = [run(s) for s in (a.seed or R24["seeds"]["fixed"])]
    doc = {"prereg": "research/R-CL966-fx-weekend-bars.md Step 4a (40ac4ddf)", "r24": R24, "runs": runs}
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
