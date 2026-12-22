"""R-CL1442-1, the rebuild option (O-R) on the note's own break list: for each unique (stem, record bar) of
research/cl1442/measure_second_reference.out.json (the breaks of section 10), would rebuilding the adjusted
series from the cached RAW close and the split record remove the break?

The rebuilt series across the record steps by raw_step / ratio, where raw_step = close[prev] / close[ex] from
data/cache/{stem}_ohlcv.csv. Classed (tolerance log 1.25 / 2, as measure_raw_rebuild.py, chosen a priori):
  CURES     |log(raw_step / ratio)| <= tol: the raw close agrees with the record, so the break is in adjusted_close
            and a rebuild removes it
  INHERITS  otherwise: the raw close (or the record) carries the break, and a rebuild keeps it
  NO_RAW    no raw close is cached for the stem, or not on both bars: nothing to rebuild from
Dividends are not cached, so a rebuild here is split-only; at a split record bar the dividend factor is ~1, so the
class is not moved by that gap (stated).
Usage: py -3.14 research/cl1442/measure_rebuild_breaks.py [--live ROOT] [--json OUT]
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
TOL = math.log(1.25) / 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default=r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--json")
    a = ap.parse_args()
    cache = pathlib.Path(a.live) / "data" / "cache"
    breaks = json.load(open(REPO / "research/cl1442/measure_second_reference.out.json", encoding="utf-8"))
    seen, out = set(), []
    for b in breaks:
        stem = b["file"].replace("_daily.csv", "").replace("_ohlcv.csv", "")
        k = (stem, b["bar"])
        if k in seen:
            continue
        seen.add(k)
        rec = {"stem": stem, "bar": b["bar"], "ratio": b["ratio"], "confirmed_by": b.get("confirmed_by") or []}
        f = cache / f"{stem}_ohlcv.csv"
        cls = "NO_RAW"
        if f.exists():
            rows = [r for r in csv.DictReader(open(f, encoding="utf-8")) if r.get("close")]
            idx = {r["date"][:10]: i for i, r in enumerate(rows)}
            i = idx.get(b["bar"])
            if i:
                c0, c1 = float(rows[i - 1]["close"]), float(rows[i]["close"])
                if c0 > 0 and c1 > 0:
                    rs = c0 / c1
                    rec["raw_step"] = round(rs, 4)
                    rec["rebuilt_step"] = round(rs / b["ratio"], 4)
                    cls = "CURES" if abs(math.log(rs / b["ratio"])) <= TOL else "INHERITS"
        rec["class"] = cls
        out.append(rec)
    c = collections.Counter(r["class"] for r in out)
    print("unique breaks", len(out), dict(c), "stems", len({r["stem"] for r in out}))
    for r in out:
        print(r)
    if a.json:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"counts": dict(c), "breaks": out}, indent=1), a.json)


if __name__ == "__main__":
    main()
