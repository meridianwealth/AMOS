"""CL-1266 own measurement: holder_restatement.restated_returns over the LIVE
data/tester/consumed_bars.jsonl against the live daily cache. Read-only.
Usage: py -3.14 research/R-CL1266-gate/measure_restated.py <live repo root> <run_on>
"""
import csv
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.testing import holder_restatement as hr  # noqa: E402

root = pathlib.Path(sys.argv[1])
rows = [json.loads(l) for l in (root / hr.STORE_CONSUMED).read_text(encoding="utf-8").splitlines() if l.strip()]
series = {}
for key in {r["series"] for r in rows}:
    sym, _, iv = key.partition("|")
    p = root / "data" / "cache" / (sym.replace(".", "_") + "_daily.csv")
    if iv != "1d" or not p.exists():
        continue
    out = []
    for r in csv.reader(open(p, encoding="utf-8", newline="")):
        if len(r) >= 2 and r[0] != "date":
            try:
                out.append((r[0], float(r[1])))
            except ValueError:
                pass
    series[key] = out
got = hr.restated_returns(rows, series)
print(hr.restated_line(got, len(rows), sys.argv[2]))
by = {}
for g in got:
    if g.get("date"):
        by[g["series"]] = by.get(g["series"], 0) + 1
print("series with a restated consumed return:", len(by))
for k, v in sorted(by.items(), key=lambda x: -x[1])[:8]:
    print(" ", k, v)
