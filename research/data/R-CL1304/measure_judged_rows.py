"""F300 / CL-1304 own-measurement leg (read-only) over the live judged stores.

Counts: rows; rows whose sample-size door read the refit walk-forward (the precondition a CPCV reading
shares: a fold selector and a station); rows carrying the validation block. For each walk-forward row,
the development span (6 x the plan's window, read from fold 0's test bars), the ruled purge (= embargo,
max holding period), and what a CPCV at N groups, k test groups would leave to train on after purging
`purge` rows before and embargoing `embargo` rows after every test group (the arithmetic of
adaptive_apex/research/cpcv.py, reproduced here so the measurement does not import the build).

Run: py -3.14 research/data/R-CL1304/measure_judged_rows.py <state dir> [N k]
"""
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

state = Path(sys.argv[1])
N = int(sys.argv[2]) if len(sys.argv) > 2 else 6
K = int(sys.argv[3]) if len(sys.argv) > 3 else 2


def train_left(dev_n, purge, embargo, n, k):
    bounds = [(g * dev_n // n, (g + 1) * dev_n // n) for g in range(n)]
    out = []
    for test in itertools.combinations(range(n), k):
        drop = set()
        for g in test:
            lo, hi = bounds[g]
            drop.update(range(lo, hi))
            drop.update(range(max(0, lo - purge), lo))
            drop.update(range(hi, min(dev_n, hi + embargo)))
        out.append(dev_n - len(drop))
    return out


tot = Counter()
rows = []
for name in ("bg_passes.jsonl", "bg_failures.jsonl"):
    p = state / name
    if not p.exists():
        print("ABSENT", p)
        continue
    with p.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                tot["unparsed"] += 1
                continue
            tot["rows"] += 1
            if isinstance(row.get("validation"), dict):
                tot["with_validation"] += 1
            sr = row.get("sample_reading")
            if not isinstance(sr, dict) or sr.get("reading") == "holdout_only":
                continue
            fl = sr.get("folds") or []
            if not fl:
                tot["walk_forward_no_plan"] += 1
                continue
            tot["door_read_walk_forward"] += 1
            window = int(fl[0].get("test_bars", 0))
            purge, emb = int(sr.get("purge", 0)), int(sr.get("embargo", 0))
            sel = sum(1 for f in fl if f.get("selected"))
            rows.append((row.get("interval"), 6 * window, purge, emb, sel,
                         max(int(f.get("train_bars", 0)) for f in fl)))

print(dict(tot))
print("anchored folds selected (of 5):", dict(sorted(Counter(r[4] for r in rows).items())))
print("intervals:", dict(Counter(r[0] for r in rows)))


def qs(xs):
    xs = sorted(xs)
    if not xs:
        return "n=0"
    q = lambda f: xs[min(len(xs) - 1, int(f * len(xs)))]
    return "n=%d min=%s p25=%s median=%s p75=%s max=%s" % (len(xs), xs[0], q(.25), q(.5), q(.75), xs[-1])


print("dev bars:", qs([r[1] for r in rows]))
print("purge (=embargo) bars:", qs([r[2] for r in rows]))
print("purge / group size (N=%d):" % N, qs([round(r[2] / max(r[1] // N, 1), 3) for r in rows]))
fr_min, fr_med, vs_wf = [], [], []
for _, dev, pg, em, _, wf_max in rows:
    left = train_left(dev, pg, em, N, K)
    fr_min.append(round(min(left) / dev, 3))
    fr_med.append(round(sorted(left)[len(left) // 2] / dev, 3))
    vs_wf.append(round(sorted(left)[len(left) // 2] / max(wf_max, 1), 3))
print("CPCV N=%d k=%d: training bars left / dev, worst split:" % (N, K), qs(fr_min))
print("CPCV N=%d k=%d: training bars left / dev, median split:" % (N, K), qs(fr_med))
print("CPCV median-split training / anchored walk-forward's LONGEST training span:", qs(vs_wf))
