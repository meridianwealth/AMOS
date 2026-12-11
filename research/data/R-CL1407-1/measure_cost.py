"""CL-1407 / R-CL1407-1 step 1: the compute cost of an L0 sentinel read and an
L1 light scan on the same cached daily series (C-D4's ratio, first measurement).
Wall time with time.perf_counter: a MEASUREMENT of cost for this note, never a
decision path (S8). Usage: py -3.14 measure_cost.py CACHE_DIR N"""
import csv, sys, time, statistics as S
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.prospecting.sentinel import compute_sentinel
from adaptive_apex.prospecting.light_scan import light_scan, LightScanMisuse

cache, n = Path(sys.argv[1]), int(sys.argv[2])
files = sorted(p for p in cache.glob("*_daily.csv"))
step = max(1, len(files) // n)
rows = []
for p in files[::step][:n]:
    s = [(r["date"], float(r["value"])) for r in csv.DictReader(p.read_text(encoding="utf-8").splitlines())]
    s = [x for x in s if x[1] > 0]
    if len(s) < 300:
        continue
    t0 = time.perf_counter(); compute_sentinel(s, instrument=p.stem, venue="cache", computed_on="2026-12-11"); t1 = time.perf_counter()
    try:
        light_scan(s, instrument=p.stem, computed_on="2026-12-11", seed=1407)
    except LightScanMisuse:
        continue
    t2 = time.perf_counter()
    rows.append((p.stem, len(s), t1 - t0, t2 - t1))
for r in rows:
    print(f"{r[0]:28s} bars {r[1]:6d}  L0 {r[2]*1000:8.2f} ms  L1 {r[3]*1000:9.1f} ms  ratio {r[3]/r[2]:8.0f}")
print(f"n={len(rows)}  median bars {S.median(r[1] for r in rows)}  median L0 {S.median(r[2] for r in rows)*1000:.2f} ms  median L1 {S.median(r[3] for r in rows)*1000:.0f} ms  median ratio L1/L0 {S.median(r[3]/r[2] for r in rows):.0f}")
