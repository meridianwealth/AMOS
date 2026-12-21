"""R-CL1480 step 1: read the two breadth stores at their cached split records.

Read-only; prints. Usage: py -3.14 research/data/R-CL1480/measure_breaks.py LIVE_ROOT
For every name: the CL-1442 reading (split_records.adjusted_break_reading) of
(a) the breadth_pit held file, (b) the constituent_volume rows; and, apart, the
moves of |z| >= NOISE_K on a bar that is NOT a record's bar whose log move is
within RESID_K sd of a common split ratio (a split the records do not hold)."""
import csv, json, math, os, sys
from collections import Counter, defaultdict
sys.path.insert(0, os.getcwd())
from adaptive_apex.data_vendors import split_records as sr
from adaptive_apex.series import adjusted_breaks as ab
from adaptive_apex.series.split_adjust import NOISE_K, RESID_K, SIGMA_BARS

root = sys.argv[1]
cache = os.path.join(root, "data", "cache")
RATIOS = (2, 3, 4, 5, 1.5, 10, 0.5, 1 / 3, 0.25, 0.1)


def vendor(t):
    return t.replace(".", "-").replace("_", "-") + ".US"


def unrecorded(pairs, rec_dates):
    px = [v for _, v in pairs]
    out = []
    for i in range(SIGMA_BARS + 1, len(px)):
        r = ab._z(px, i)
        if r is None:
            continue
        m, sd = r
        if abs(m / sd) < NOISE_K or pairs[i][0] in rec_dates:
            continue
        for q in RATIOS:
            if abs(m + math.log(q)) <= RESID_K * sd:
                out.append((pairs[i][0], round(m / sd, 1), q))
                break
    return out


def survey(label, series):
    c = Counter()
    rows, unrec = [], []
    for t, pairs in sorted(series.items()):
        if len(pairs) < SIGMA_BARS + 2:
            c["short"] += 1
            continue
        sym = vendor(t)
        recs = sr._ratio_records(sym, cache)
        c["with_records" if recs else "no_records"] += 1
        try:
            rd = sr.adjusted_break_reading(sym, pairs, cache=cache)
        except Exception as exc:  # noqa: BLE001
            c["reading_raised"] += 1
            rows.append((t, "RAISED", str(exc)[:60]))
            continue
        if rd is not None:
            c[rd.state] += 1
            for b in rd.breaks:
                c["break_" + b.state] += 1
                rows.append((t, b.date, b.z, b.state, b.by))
        u = unrecorded(pairs, {d for d, _ in recs})
        if u:
            c["names_unrecorded_splitlike"] += 1
            unrec += [(t,) + x for x in u]
    print(f"== {label}: {len(series)} names")
    for k in sorted(c):
        print(f"   {k}: {c[k]}")
    print("   breaks at a record (name, bar, z, state, by):")
    for r in rows:
        print("    ", r)
    print(f"   split-like |z|>={NOISE_K} moves on NO record's bar: {len(unrec)}")
    for r in unrec[:40]:
        print("    ", r)


live = os.path.join(root, "data", "aux", "breadth_pit")
pit = {}
for f in os.listdir(live):
    if f.endswith(".json"):
        with open(os.path.join(live, f), encoding="utf-8") as fh:
            d = json.load(fh)
        if isinstance(d, dict) and d:
            pit[f[:-5]] = sorted((k, float(v)) for k, v in d.items())
survey("breadth_pit held files", pit)

vol = defaultdict(dict)
with open(os.path.join(root, "data", "aux", "constituent_volume.csv"), encoding="utf-8") as fh:
    r = csv.reader(fh)
    next(r)
    for row in r:
        try:
            vol[row[0]][row[1]] = float(row[3])
        except (IndexError, ValueError):
            continue
survey("constituent_volume rows", {t: sorted(v.items()) for t, v in vol.items()})
