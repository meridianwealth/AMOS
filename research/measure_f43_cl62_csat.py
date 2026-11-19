r"""F43 / CL-62: option (c), "KRX plus a dated CSAT exception each year", broken on our stores.

Sent back by Hussain via amos-assistant (2026-11-19): (c) first appeared at step 3, so it is
measured here in its own commit. Three legs, reads only:

1. TODAY'S FETCHES. 2026-11-19 is a CSAT day (KRX hours 10:00-16:30 KST, news sources, C).
   For every live `.KO` daily and `_ohlcv` sidecar: its `observed_at` and `last`, and whether
   the fetch fell in the window where O1 and (c) differ: after 15:30:30 KST and before
   16:30:30 KST on a CSAT date.
2. THE VENDOR'S OWN BARS ON PAST CSAT DAYS. For every `.KO` 1h cache file: the last bar stamp of
   each CSAT date in its history, against the median last stamp of ordinary days. If the session
   really ran an hour late, the vendor's bars show it.
3. THE MAINTENANCE BURDEN. The CSAT dates in the 1h history, and how each was known (a KRX notice
   or the news), which is the act (c) needs once a year.

CSAT dates, from Korean news (C), one a year: 2020-12-03, 2021-11-18, 2022-11-17, 2023-11-16,
2024-11-14, 2025-11-13, 2026-11-19.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import pathlib
import statistics
import sys
from zoneinfo import ZoneInfo

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

KST = ZoneInfo("Asia/Seoul")
CSAT = ["2020-12-03", "2021-11-18", "2022-11-17", "2023-11-16", "2024-11-14", "2025-11-13",
        "2026-11-19"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    cache = pathlib.Path(a.cache)
    leg1 = []
    for side in sorted(cache.glob("*_KO_*.provenance.json")):
        if not (side.name.endswith("_daily.provenance.json")
                or side.name.endswith("_ohlcv.provenance.json")):
            continue
        d = json.loads(side.read_text(encoding="utf-8-sig"))
        obs = dt.datetime.fromisoformat(d["observed_at"]).astimezone(KST)
        last = str(d.get("last"))[:10]
        differs = (obs.date().isoformat() in CSAT
                   and dt.time(15, 30, 30) <= obs.time() < dt.time(16, 30, 30)
                   and last == obs.date().isoformat())
        leg1.append({"file": side.name, "last": last, "observed_kst": obs.isoformat(),
                     "basis": d.get("completeness_basis"), "o1_and_c_differ": differs})
    leg2 = []
    for f in sorted(cache.glob("*_KO_1h.csv")):
        by_day = {}
        with open(f, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                t = dt.datetime.strptime(r["date"][:16], "%Y-%m-%d %H:%M").replace(
                    tzinfo=dt.timezone.utc).astimezone(KST)
                k = t.date().isoformat()
                by_day[k] = max(by_day.get(k, t), t)
        ordinary = [t.hour * 60 + t.minute for k, t in by_day.items() if k not in CSAT]
        if not ordinary:
            continue
        med = statistics.median(ordinary)
        for k in CSAT:
            if k in by_day:
                t = by_day[k]
                leg2.append({"file": f.name, "csat": k, "last_bar_kst": t.strftime("%H:%M"),
                             "ordinary_median_kst": f"{int(med)//60:02d}:{int(med)%60:02d}",
                             "minutes_later_than_ordinary": t.hour * 60 + t.minute - med})
    shifts = [r["minutes_later_than_ordinary"] for r in leg2]
    out = {"run_on": a.run_on,
           "leg1_today_fetches": {"files": len(leg1),
                                  "fetched_today_kst": sum(r["observed_kst"][:10] == a.run_on for r in leg1),
                                  "o1_and_c_differ": sum(r["o1_and_c_differ"] for r in leg1),
                                  "rows": leg1},
           "leg2_vendor_bars_on_csat": {"rows": len(leg2),
                                        "shift_minutes_min": min(shifts) if shifts else None,
                                        "shift_minutes_max": max(shifts) if shifts else None,
                                        "csat_dates_seen": sorted({r["csat"] for r in leg2}),
                                        "detail": leg2},
           "leg3_burden": {"csat_dates_known": CSAT, "per_year": 1,
                           "source": "Korean news, announced weeks ahead (C); no KRX rulebook clause found"}}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1), a.out)
    print(json.dumps({k: (v if k != "leg1_today_fetches" else {x: y for x, y in v.items() if x != "rows"})
                      for k, v in out.items() if k != "leg2_vendor_bars_on_csat"}, indent=1))
    l2 = out["leg2_vendor_bars_on_csat"]
    print("leg2:", {k: v for k, v in l2.items() if k != "detail"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
