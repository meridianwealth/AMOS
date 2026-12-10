"""CL-1267 second pass: where the repeated stamps sit (interior or last row)
and whether the repeated rows carry the same values. Read-only.
Usage: py -3.14 research/R-CL1267-gate/measure_repeats.py <cache_dir>
(run 2026-12-10 as an inline script with this body; output in measure_repeats_run.log)
"""
import collections
import csv
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.data_vendors.bar_completeness import _stamp_to_utc  # noqa: E402

c = collections.Counter(); where = collections.Counter(); ex = []
for suf in ('daily', 'ohlcv', '1h', '15m'):
    for p in pathlib.Path(sys.argv[1]).glob(f'*_{suf}.csv'):
        rows = [r for r in csv.reader(open(p, encoding='utf-8', newline='')) if r][1:]
        st = [_stamp_to_utc(r[0]) for r in rows]
        idx = [i for i in range(1, len(st)) if st[i] and st[i-1] and st[i] == st[i-1]]
        if idx:
            c[suf] += 1
            for i in idx:
                where['last' if i == len(st) - 1 else 'interior'] += 1
                same = rows[i-1][1:] == rows[i][1:]
                where['identical values' if same else 'different values'] += 1
            if len(ex) < 4:
                ex.append((p.name, [rows[i-1][:2] for i in idx[:1]] + [rows[i][:2] for i in idx[:1]]))
print(c); print(where); print(ex)
