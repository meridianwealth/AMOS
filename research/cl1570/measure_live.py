"""F70 / CL-1572: the lock-free readers over every live split record file.

Read-only on the live cache (share-delete reads, no lock). For each file:
the new `_ratio_records` against a parse of the same bytes through the
locked door's own row shape (csv.DictReader), and that no `.rwlock` appears.
Usage: py -3.14 research/cl1570/measure_live.py <live cache dir>
"""
import csv, io, json, pathlib, sys
from adaptive_apex.data_vendors import split_records as sr
from adaptive_apex.runtime.durable_replace import read_shared_text

cache = pathlib.Path(sys.argv[1])
files = sorted((cache / "splits").glob("*_splits.csv"))
locks_before = len(list((cache / "splits").glob("*.rwlock")))
n = same = raised = 0
for f in files:
    sym = f.name[:-len("_splits.csv")]
    parts = sym.rsplit("_", 1)
    sym = ".".join(parts) if len(parts) == 2 else sym
    n += 1
    try:
        new = sr._ratio_records(sym, cache)
    except Exception as e:
        raised += 1
        continue
    rows = list(csv.DictReader(io.StringIO(read_shared_text(f, encoding="utf-8"))))
    ref = [(r.effective_date, 1.0 / r.factor)
           for r in sr.to_records(sym, rows, recorded_at="") if r.factor]
    same += new == ref
locks_after = len(list((cache / "splits").glob("*.rwlock")))
print(json.dumps({"files": n, "same": same, "raised": raised,
                  "rwlock_before": locks_before, "rwlock_after": locks_after}))
