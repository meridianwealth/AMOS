r"""F14 lookahead-and-latency investigation, STEP 1b: the REFINED options broken on our stores.

Reads only. Refining the eight rules produced options step 1 never tested; the four-step method
requires each to be broken on the stores before a recommendation. This measures:

  * O-A, store the replaced bars only when a fetch CHANGES them: bytes a store-on-change vintage
    store would have written over the vintage log's window, against a copy per fetch. A changed
    fetch is charged its changed year blocks (the file's bytes per year held, times the years the
    row names; an EXTENDED row is charged one year), a SAME fetch nothing;
  * O-D, read arrival from the vintage log with the newest bar's FULL stamp: how often each series
    is fetched per day, by interval, which is the resolution such an arrival reading could have;
  * O-B, an arrival bound per (reader's source, interval) on the replay's cut: for each venue the
    hours from a daily bar's source close to the next close (the paper twin's fill), against the latest hour at
    which measurement A proved the bar still missing.

    py -3.14 research/measure_f14_latency_refined.py --arrival artifacts/f14_latency_arrival.json \
        --out artifacts/f14_latency_refined.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys
from collections import Counter, defaultdict

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors.bar_completeness import venue_for  # noqa: E402
from adaptive_apex.governance.live_root import live_root  # noqa: E402
from adaptive_apex.runtime.session_calendar import (  # noqa: E402
    SessionCalendarMisuse, build_default_session_calendar)

INTERVALS = ("daily", "ohlcv", "1h", "15m")
CUTOFF = "2026-11-20"            # rows stamped later are the CL-686 residue


def _med(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arrival", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    cache = live_root() / "data" / "cache"
    out = {}

    naive = Counter()
    onchange = Counter()
    per_day = defaultdict(list)
    days_seen = set()
    for f in sorted((cache / "vintages").glob("*.jsonl")):
        stem = f.name[:-6]
        if "_" not in stem:
            continue
        base, interval = stem.rsplit("_", 1)
        if interval not in INTERVALS:
            continue
        csv = cache / f"{stem}.csv"
        try:
            size = csv.stat().st_size
            head = csv.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        years = max(1, len({line[:4] for line in head[1:] if line[:4].isdigit()}))
        by_day = Counter()
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.startswith("{"):
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            obs = str(r.get("observed_at") or "")
            if not obs or obs > CUTOFF:
                continue
            by_day[obs[:10]] += 1
            days_seen.add(obs[:10])
            naive[interval] += size
            c = r.get("change") or {}
            kind = c.get("kind") or "FIRST"
            if kind == "SAME":
                continue
            n_years = years if kind in ("FIRST", "RESPANNED") else max(1, len(c.get("changed_years") or []))
            onchange[interval] += int(size / years * min(n_years, years))
        for n in by_day.values():
            per_day[interval].append(n)
    out["window_days"] = len(days_seen)
    out["store_bytes"] = {iv: {"copy_per_fetch": naive[iv], "on_change": onchange[iv]} for iv in INTERVALS}
    out["fetches_per_series_day"] = {
        iv: {"median": _med(per_day[iv]), "p90": sorted(per_day[iv])[int(0.9 * len(per_day[iv]))]
             if per_day[iv] else None, "series_days": len(per_day[iv])} for iv in INTERVALS}

    arrival = json.loads(pathlib.Path(a.arrival).read_text(encoding="utf-8"))["arrival"]
    cal = build_default_session_calendar()
    day = dt.date(2026, 11, 17)                      # a Tuesday; the next session is the Wednesday
    gaps = {}
    for key, v in arrival.items():
        venue, interval, vendor = key.split("|")
        if interval != "daily":
            continue
        try:
            vc = cal.for_venue(venue)
        except SessionCalendarMisuse:
            continue
        row = {"latest_proven_late_h": v["late_proven_hours"]["max"], "fetches": v["fetches"]}
        if not vc.always_open:
            close = vc.bar_close_utc(day)
            nxt = vc.bar_close_utc(day + dt.timedelta(days=1))
            row["close_to_next_close_h"] = round((nxt - close).total_seconds() / 3600.0, 2)
        gaps[key] = row
    out["daily_arrival_against_next_close"] = gaps

    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1), a.out)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
