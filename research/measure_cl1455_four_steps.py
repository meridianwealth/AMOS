r"""Step 1 measurement for R-CL1455-1 (F85 / CL-1455, session A2, 2026-12-14).

    py -3.14 research/measure_cl1455_four_steps.py --live <live tree root> --json <artifact>

Reads, never writes, `<live>/data/health/kraken_kappa_samples.jsonl` (the Kraken public-tape collector): for BTC-USD,
per UTC hour, the number of DISTINCT DAYS observed, rows, and the per-day p90 of |first_fill_vs_touch_bps|; and the
widest / narrowest hour by median-of-daily-p90 over hours seen on at least 5 days. Answers: is our matched-venue record
deep enough, today, to choose E2-3's hours from it?
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

MIN_DAY_ROWS = 30
MIN_DAYS = 5


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--json", required=True)
    a = ap.parse_args(argv)
    path = Path(a.live) / "data" / "health" / "kraken_kappa_samples.jsonl"
    cells = defaultdict(list)
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if d.get("pair") != "BTC-USD" or d.get("first_fill_vs_touch_bps") is None or d.get("ts") is None:
                continue
            t = dt.datetime.fromtimestamp(float(d["ts"]), tz=dt.timezone.utc)
            cells[(t.hour, t.date().isoformat())].append(abs(float(d["first_fill_vs_touch_bps"])))
    hours = {}
    for h in range(24):
        days = {day: sorted(v) for (hh, day), v in cells.items() if hh == h}
        good = {day: v[min(len(v) - 1, int(0.9 * len(v)))] for day, v in days.items() if len(v) >= MIN_DAY_ROWS}
        hours[h] = {"days": len(days), "days_with_30_rows": len(good),
                    "rows": sum(len(v) for v in days.values()),
                    "median_daily_p90": round(statistics.median(good.values()), 4) if good else None}
    usable = {h: v["median_daily_p90"] for h, v in hours.items()
              if v["days_with_30_rows"] >= MIN_DAYS and v["median_daily_p90"]}
    rec = {"script": "research/measure_cl1455_four_steps.py", "store": str(path), "by_utc_hour": hours,
           "hours_usable": sorted(usable), "min_days": MIN_DAYS, "min_day_rows": MIN_DAY_ROWS,
           "widest": max(usable, key=usable.get) if usable else None,
           "narrowest": min(usable, key=usable.get) if usable else None}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1, sort_keys=True), a.json)
    for h, v in hours.items():
        print(h, v)
    print("usable", rec["hours_usable"], "widest", rec["widest"], "narrowest", rec["narrowest"])


if __name__ == "__main__":
    main()
