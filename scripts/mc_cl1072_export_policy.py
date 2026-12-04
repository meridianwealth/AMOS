"""R-CL1072-1 gate: replay the real evidence branch under the export policy and
drawn upload days (F58 / CL-1072, session A4, 2026-12-04).

Pre-registered in `research/R-CL1072-evidence-export.md` section 4, committed
at d54a2b9b before this script. Read-only over the live tree's
`evidence/live-stores`, pinned at the tip the pre-registration names.

    py -3.14 scripts/mc_cl1072_export_policy.py <live tree> [--plant previous|weekly]
        [--seed N] [--tip SHA]
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import random
import statistics
import subprocess
import sys

R24 = {
    "red": [
        "--plant previous: CHANGED read against the previous export only; I1 must fail on some seed at some k >= 2",
        "--plant weekly: the weekly trigger (T-C); its median I2 lag must exceed T-A's on every seed",
    ],
    "green": ["no plant: the by-date CHANGED reading holds I1 on every seed at every k"],
    "same_path": "the same pinned branch history and the same drawn upload days under every plant",
    "seeds": {"fixed": [1072, 20261204], "fresh": "drawn from os.urandom at run time and recorded"},
}
PREREG = "research/R-CL1072-evidence-export.md section 9 (committed aad3cea4); first registered in section 4 (d54a2b9b)"
PINNED_TIP = "429fb57e355b7b3842fd479a702e10d89173bd5f"   # the pre-registration's pin
KS = (1, 2, 3, 5, 7)                                      # a priori: no cadence is on record
RETAIN = 7                                                # R-CL1072-1's N, under test only as I3


def git(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, check=True).stdout


def area(rel):
    return rel.split("/")[1]


def history(repo, tip):
    """[(taken_on, {area: digest})] per snapshot, oldest first."""
    out = []
    for c in git(repo, "rev-list", "--reverse", tip).decode().split():
        m = json.loads(git(repo, "show", f"{c}:MANIFEST.json"))
        by = {}
        for p, e in sorted(m["stores"].items()):
            by.setdefault(area(p), []).append(f"{p}:{e['sha256']}")
        out.append((m["taken_on"], {a: hashlib.sha256("\n".join(v).encode()).hexdigest()
                                    for a, v in by.items()}))
    return out


def exports_daily(hist):
    """T-A: the last snapshot of each snapshot day -> [(date, digests)]."""
    last = {}
    for d, dig in hist:
        last[d] = dig
    return sorted(last.items())


def exports_weekly(hist):
    """T-C: the last snapshot on or before each 7th day from the first."""
    first = dt.date.fromisoformat(hist[0][0])
    end = dt.date.fromisoformat(hist[-1][0])
    out, day = [], first
    while day <= end:
        upto = [x for x in hist if dt.date.fromisoformat(x[0]) <= day]
        if upto and (not out or out[-1][1] is not upto[-1][1]):
            out.append((day.isoformat(), upto[-1][1]))
        day += dt.timedelta(days=7)
    return out


def last_changed(exports):
    """Per export index: {area: date of the export in which its digest last changed}."""
    res, prev, lc = [], {}, {}
    for d, dig in exports:
        for a, h in dig.items():
            if prev.get(a) != h:
                lc[a] = d
        for a in set(prev) - set(dig):
            lc[a] = d
        res.append(dict(lc))
        prev = dig
    return res


def run(hist, seed, k, plant):
    ex = exports_weekly(hist) if plant == "weekly" else exports_daily(hist)
    lc = last_changed(ex)
    snap_days = [dt.date.fromisoformat(d) for d, _ in hist]
    rng = random.Random(f"{seed}:{k}")
    day = dt.date.fromisoformat(ex[0][0])
    end = dt.date.fromisoformat(hist[-1][0])
    prev_i, misses, lags, pruned, uploads = 0, 0, [], 0, 0
    day += dt.timedelta(days=1)
    while day <= end:
        if rng.random() < 1.0 / k:
            i = max(j for j, (d, _) in enumerate(ex) if dt.date.fromisoformat(d) <= day)
            newest_snap = max(s for s in snap_days if s <= day)
            lags.append((newest_snap - dt.date.fromisoformat(ex[i][0])).days)
            if i != prev_i:
                uploads += 1
                a_prev, a_now = ex[prev_i][1], ex[i][1]
                D = {a for a in set(a_prev) | set(a_now) if a_prev.get(a) != a_now.get(a)}
                if plant == "previous":
                    before = ex[i - 1][1]
                    U = {a for a in set(before) | set(a_now) if before.get(a) != a_now.get(a)}
                else:
                    U = {a for a, d in lc[i].items() if d > ex[prev_i][0]}
                misses += bool(D - U)
                pruned += (i - prev_i) >= RETAIN
                prev_i = i
        day += dt.timedelta(days=1)
    return {"k": k, "uploads": uploads, "I1_misses": misses,
            "I2_median_lag": statistics.median(lags) if lags else None,
            "I3_pruned_share": round(pruned / uploads, 3) if uploads else None}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--plant", choices=("previous", "weekly"))
    ap.add_argument("--seed", type=int)
    ap.add_argument("--tip", default=PINNED_TIP)
    a = ap.parse_args(argv)
    fresh = a.seed if a.seed is not None else int.from_bytes(os.urandom(4), "big")
    seeds = list(R24["seeds"]["fixed"]) + [fresh]
    hist = history(a.repo, a.tip)
    print(f"tip {a.tip[:12]}: {len(hist)} snapshots, {hist[0][0]} .. {hist[-1][0]}; "
          f"plant {a.plant or 'none'}; seeds {seeds} (fresh {fresh})")
    i1_fail = False
    for s in seeds:
        for k in KS:
            r = run(hist, s, k, a.plant)
            i1_fail |= r["I1_misses"] > 0
            row = {"seed": s, **r}
            if a.plant == "weekly":
                row["T-A_median_lag"] = run(hist, s, k, None)["I2_median_lag"]
            print(json.dumps(row))
    print(f"I1 {'FAILED' if i1_fail else 'HELD'} on this run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
