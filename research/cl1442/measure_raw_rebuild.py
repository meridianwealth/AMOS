"""R-CL1442-1, the rebuild option (O-R): can an as-of adjusted series be rebuilt from the cached RAW close and
the cached split records, as EODHD's methodology proposes ("Because raw OHLC is not rewritten for corporate
actions, you can also rebuild an as-of adjusted series yourself by applying only the splits and dividends with
ex-dates on or before each date")?

Reads (read-only) the live cache: data/cache/*_ohlcv.csv (raw close and adjusted_close) and
data/cache/splits/*_splits.csv. For every split record of |log ratio| >= log 1.25 (25% or more: Chou, Lee & Chen's
rule of thumb, chosen a priori so a genuine day's move cannot pass for the step) whose ex-date and previous bar are
both in the raw series, the raw step log(close[prev] / close[ex]) is classed by the nearer of the two hypotheses:
  UNTOUCHED  nearer log(ratio): the raw close still carries the split, as the methodology says (rebuildable)
  REWRITTEN  nearer 0: the raw close was rewritten across the split (a rebuild would apply the split twice)
  MISMATCH   farther than log 1.25 / 2 from BOTH: the raw close carries a step that is neither the record's ratio
             nor no step (a rebuild would inherit it)
The margin |distance to the other hypothesis| - |distance to this one| is reported; where it is under log 1.25 / 2
the record is AMBIGUOUS (a genuine move of that size could have produced it). Dividend records are not cached,
so the dividend half of a rebuild cannot be measured on this store at all (stated).
Usage: py -3.14 research/cl1442/measure_raw_rebuild.py [--live ROOT] [--json OUT]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
MIN_LOG = math.log(1.25)


def ratio(s):
    a, b = s.split("/")
    return float(a) / float(b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default=r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--json")
    a = ap.parse_args()
    cache = pathlib.Path(a.live) / "data" / "cache"
    out, counts = [], {"UNTOUCHED": 0, "REWRITTEN": 0, "MISMATCH": 0, "AMBIGUOUS": 0}
    for f in sorted(cache.glob("*_ohlcv.csv")):
        stem = f.name[:-len("_ohlcv.csv")]
        sp = cache / "splits" / f"{stem}_splits.csv"
        if not sp.exists():
            continue
        rows = [r for r in csv.DictReader(open(f, encoding="utf-8")) if r.get("close")]
        dates = [r["date"][:10] for r in rows]
        idx = {d: i for i, d in enumerate(dates)}
        for rec in csv.DictReader(open(sp, encoding="utf-8")):
            try:
                rr = ratio(rec["split"])
            except (ValueError, ZeroDivisionError, KeyError):
                continue
            lr = math.log(rr)
            d = rec["date"][:10]
            if abs(lr) < MIN_LOG or d not in idx or idx[d] == 0:
                continue
            i = idx[d]
            c0, c1 = float(rows[i - 1]["close"]), float(rows[i]["close"])
            if c0 <= 0 or c1 <= 0:
                continue
            step = math.log(c0 / c1)
            du, dr = abs(step - lr), abs(step)
            cls = "UNTOUCHED" if du < dr else "REWRITTEN"
            margin = abs(du - dr)
            if min(du, dr) > MIN_LOG / 2:
                cls = "MISMATCH"
            elif margin < MIN_LOG / 2:
                cls = "AMBIGUOUS"
            counts[cls] += 1
            out.append({"stem": stem, "date": d, "ratio": rr, "raw_step": round(math.exp(step), 4), "class": cls,
                        "margin": round(margin, 3)})
    stems = {}
    for r in out:
        stems.setdefault(r["stem"], set()).add(r["class"])
    print("records", len(out), counts)
    print("stems with at least one REWRITTEN record:", sum(1 for v in stems.values() if "REWRITTEN" in v),
          "of", len(stems), "; stems all UNTOUCHED:", sum(1 for v in stems.values() if v == {"UNTOUCHED"}))
    for r in out:
        if r["class"] != "UNTOUCHED":
            print(r)
    if a.json:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"counts": counts, "records": out}, indent=1), a.json)


if __name__ == "__main__":
    main()
