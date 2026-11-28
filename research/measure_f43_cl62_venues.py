r"""F43 / CL-62 STEP 1: the venues with no calendar, measured on our stores.

Reads every daily and `_ohlcv` sidecar in the cache whose `completeness_basis` is UNDETERMINED,
takes its `observed_at` (when we fetched) and its `last` bar date, and places the fetch against the
venue's PUBLISHED closing-auction end on that date (research/R-F43-trusted-prefix-residue.md Part 3,
graded sources):

  .KO    Asia/Seoul        15:30 + random end <= 30 s (KRX, A)         latest 15:30:30
  .SW    Europe/Zurich     17:30 "(Random Time 2min)" (SIX, A)         17:30, direction unstated
  .PA    Europe/Paris      ~17:35:30 uncrossing (Euronext, A)          no published maximum
  .AS    Europe/Amsterdam  ~17:35:30 uncrossing (Euronext, A)          no published maximum
  .CO    Europe/Copenhagen 16:59:30-17:00 (nordnet.dk, B)              17:00
  .XETRA Europe/Berlin     17:35 "earliest" (Deutsche Boerse, A)       no published maximum

For each file it reports the minutes between the published end and the fetch, and whether the
withheld last bar is one the venue had provably closed by then (fetch after the latest stated end)
or one inside the unbounded random window. Reads only; writes the JSON named by --out.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys
from collections import defaultdict
from zoneinfo import ZoneInfo

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

#: suffix -> (IANA zone, published end of the closing auction, local), from the graded sources.
PUBLISHED_END = {
    ".KO": ("Asia/Seoul", dt.time(15, 30, 30)),
    ".SW": ("Europe/Zurich", dt.time(17, 30)),
    ".PA": ("Europe/Paris", dt.time(17, 35, 30)),
    ".AS": ("Europe/Amsterdam", dt.time(17, 35, 30)),
    ".CO": ("Europe/Copenhagen", dt.time(17, 0)),
    ".XETRA": ("Europe/Berlin", dt.time(17, 35)),
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows = []
    for side in sorted(pathlib.Path(a.cache).glob("*.provenance.json")):
        if not (side.name.endswith("_daily.provenance.json")
                or side.name.endswith("_ohlcv.provenance.json")):
            continue
        try:
            d = json.loads(side.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if d.get("completeness_basis") != "UNDETERMINED":
            continue
        sym = str(d.get("symbol") or "")
        suf = "." + sym.rsplit(".", 1)[-1] if "." in sym else "?"
        if suf not in PUBLISHED_END or not d.get("observed_at") or not d.get("last"):
            rows.append({"file": side.name, "suffix": suf, "placed": False})
            continue
        tz, end = PUBLISHED_END[suf]
        last = dt.date.fromisoformat(str(d["last"])[:10])
        end_utc = dt.datetime.combine(last, end, ZoneInfo(tz)).astimezone(dt.timezone.utc)
        obs = dt.datetime.fromisoformat(d["observed_at"])
        mins = (obs - end_utc).total_seconds() / 60.0
        rows.append({"file": side.name, "suffix": suf, "placed": True,
                     "last": str(d["last"])[:10], "observed_at": d["observed_at"],
                     "published_end_utc": end_utc.isoformat(),
                     "minutes_after_end": round(mins, 1),
                     "withheld_bar_closed_by_published_end": mins >= 0})
    by = defaultdict(lambda: {"files": 0, "after_end": 0, "before_end": 0, "min_minutes": None,
                              "within_15_min_after": 0})
    for r in rows:
        b = by[r["suffix"]]
        b["files"] += 1
        if not r.get("placed"):
            continue
        m = r["minutes_after_end"]
        b["after_end" if m >= 0 else "before_end"] += 1
        b["min_minutes"] = m if b["min_minutes"] is None else min(b["min_minutes"], m)
        if 0 <= m < 15:
            b["within_15_min_after"] += 1
    out = {"run_on": a.run_on, "cache": a.cache, "by_suffix": dict(by), "rows": rows}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1), a.out)
    print(json.dumps(out["by_suffix"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
