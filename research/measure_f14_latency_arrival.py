r"""F14 lookahead-and-latency investigation, STEP 1 measurement A: WHEN DOES A BAR ARRIVE?

Reads only. The store is the live tree's fetch-vintage log, `data/cache/vintages/<series>.jsonl`
(`adaptive_apex/series/fingerprint.py`; one row per fetch: `observed_at`, the series' `last` bar date,
and the `change` against the previous fetch), with the cache CSV beside it for the series' own bar
dates.

For every fetch row at instant t it asks: of the bars this series eventually held, which is the
newest whose SOURCE close (`bar_completeness.session_close_utc` on the bar's date; next UTC midnight
on an always-open venue) is at or before t? Call its date D*. Then:

  * `last >= D*`  the vendor had served the newest closed day's bar by t (AVAILABLE);
  * `last <  D*`  the bar had closed at its source and the vendor did not yet serve it (LATE), by at
                  least t - close(D*);
  * `last >  D*`  the vendor served a bar whose source close is after t (PREMATURE: an open bar).

Bucketing the fetches by hours since close(D*) gives each venue's ARRIVAL CURVE: the share of fetches
made h hours after a close that held that close's bar. For an intraday series `last` is a date, so
the curve reads "any bar of day D* present", from the session's close: it bounds the day's LAST
intraday bar from below and says nothing finer.

It also counts what the vintage log says about restatement (rule 3): rows by `change.kind`, and rows
stamped later than the run (a store defect, reported and excluded).

    py -3.14 research/measure_f14_latency_arrival.py --out artifacts/f14_latency_arrival.json
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import json
import pathlib
import sys
from collections import Counter, defaultdict

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors.bar_completeness import (  # noqa: E402
    session_close_utc, venue_for)
from adaptive_apex.governance.live_root import live_root  # noqa: E402
from adaptive_apex.runtime.session_calendar import (  # noqa: E402
    build_default_session_calendar)

UTC = dt.timezone.utc
#: hour edges of the arrival curve; a priori, chosen to resolve the first trading day after a close
#: and the vendor's reported 18-19 h intraday lag (memory note, measured 2026-11-04).
EDGES = (0.25, 0.5, 1, 2, 4, 8, 12, 16, 20, 24, 36, 48, 72)
INTERVALS = ("daily", "ohlcv", "1h", "15m")


def _instant(text):
    try:
        t = dt.datetime.fromisoformat(str(text))
    except ValueError:
        return None
    return (t if t.tzinfo else t.replace(tzinfo=UTC)).astimezone(UTC)


def _bar_dates(csv_path: pathlib.Path):
    """The distinct bar dates the cache holds for the series, ascending (last 400 only)."""
    try:
        lines = csv_path.read_text(encoding="utf-8", errors="replace").splitlines()[1:]
    except OSError:
        return []
    out = []
    for line in lines[-12000:]:
        d = line[:10]
        if len(d) == 10 and d[4] == "-" and (not out or out[-1] != d):
            out.append(d)
    return out[-400:]


def _bucket(hours: float) -> str:
    lo = 0.0
    for e in EDGES:
        if hours < e:
            return f"{lo:g}-{e:g}h"
        lo = e
    return f">={EDGES[-1]:g}h"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--now", default=None, help="ISO instant; defaults to the newest file mtime")
    a = ap.parse_args(argv)

    cache = live_root() / "data" / "cache"
    vint = cache / "vintages"
    cal = build_default_session_calendar()
    files = sorted(vint.glob("*.jsonl"))
    now = _instant(a.now) if a.now else dt.datetime.fromtimestamp(
        max(f.stat().st_mtime for f in files), UTC)

    kinds = Counter()
    future = defaultdict(int)
    curve = defaultdict(lambda: defaultdict(Counter))   # (venue, interval, vendor) -> bucket -> state
    late_hours = defaultdict(list)                       # how late a LATE fetch proves the bar
    premature = Counter()
    skipped = Counter()
    close_cache = {}
    restated = defaultdict(Counter)        # (venue, interval) -> change kind -> fetches
    restated_series = defaultdict(set)     # (venue, interval, kind) -> series that ever read it

    for f in files:
        stem = f.name[:-len(".jsonl")]
        if "_" not in stem:
            continue
        base, interval = stem.rsplit("_", 1)
        if interval not in INTERVALS:
            skipped[f"interval {interval}"] += 1
            continue
        symbol = ".".join(base.rsplit("_", 1)) if "_" in base else base
        venue = venue_for(symbol)
        dates = _bar_dates(cache / f"{stem}.csv")
        rows = []
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                r = json.loads(line)
            except ValueError:
                kinds[(interval, "UNPARSEABLE")] += 1
                continue
            kind = (r.get("change") or {}).get("kind") or "FIRST"
            kinds[(interval, kind)] += 1
            restated[(venue or "none", interval)][kind] += 1
            if kind in ("CORRECTED", "BACK_ADJUSTED"):
                restated_series[(venue or "none", interval, kind)].add(stem)
            t = _instant(r.get("observed_at"))
            if t is None:
                skipped["row without observed_at"] += 1
                continue
            if t > now:
                future[f.name] += 1
                continue
            rows.append((t, str(r.get("last") or ""), str(r.get("vendor") or "")))
        if venue is None:
            skipped["venue UNDETERMINED (no calendar)"] += len(rows)
            continue
        if not dates:
            skipped["no cache csv beside the vintage log"] += len(rows)
            continue
        closes = []
        for d in dates:
            key = (venue, d)
            if key not in close_cache:
                day = dt.date.fromisoformat(d)
                c = session_close_utc(venue, day, cal)
                if c is None:                      # always open: the UTC grid's next midnight
                    c = dt.datetime.combine(day + dt.timedelta(days=1), dt.time(0), UTC)
                close_cache[key] = c
            closes.append(close_cache[key])
        for t, last, vendor in rows:
            i = bisect.bisect_right(closes, t) - 1
            if i < 0:
                skipped["fetch before every held bar's close"] += 1
                continue
            dstar, cstar = dates[i], closes[i]
            hours = (t - cstar).total_seconds() / 3600.0
            key = (venue, interval, vendor)
            if last > dstar and interval in ("daily", "ohlcv"):
                # only a DAILY bar dated after D* is an open bar; an intraday file holding
                # today's closed bars also reads last > D* and is not premature
                state = "PREMATURE"
                premature[key] += 1
            elif last > dstar:
                state = "AVAILABLE"
            elif last == dstar:
                state = "AVAILABLE"
            else:
                state = "LATE"
                late_hours[key].append(hours)
            curve[key][_bucket(hours)][state] += 1

    def _q(xs, p):
        xs = sorted(xs)
        return round(xs[min(len(xs) - 1, int(p * len(xs)))], 2) if xs else None

    table = {}
    for key in sorted(curve):
        venue, interval, vendor = key
        buckets = {}
        tot = Counter()
        for b, st in curve[key].items():
            n = sum(st.values())
            tot.update(st)
            buckets[b] = {"fetches": n, "late": st["LATE"], "premature": st["PREMATURE"],
                          "late_share": round(st["LATE"] / n, 4)}
        lh = late_hours[key]
        table["|".join(key)] = {
            "fetches": sum(tot.values()), "available": tot["AVAILABLE"], "late": tot["LATE"],
            "premature": tot["PREMATURE"],
            "late_proven_hours": {"p50": _q(lh, 0.5), "p90": _q(lh, 0.9), "max": _q(lh, 1.0)},
            "buckets": {b: buckets[b] for b in
                        [x for x in [_bucket(e - 1e-9) for e in EDGES] + [f">={EDGES[-1]:g}h"]
                         if x in buckets]},
        }
    out = {
        "store": str(vint), "files": len(files), "as_of": now.isoformat(),
        "rows_by_interval_and_change": {f"{k[0]}|{k[1]}": v for k, v in sorted(kinds.items())},
        "future_stamped_rows": dict(future),
        "skipped": dict(skipped),
        "arrival": table,
        "restatement": {
            f"{v}|{i}": {**dict(c), "fetches": sum(c.values()),
                         "series_corrected": len(restated_series[(v, i, "CORRECTED")]),
                         "series_back_adjusted": len(restated_series[(v, i, "BACK_ADJUSTED")])}
            for (v, i), c in sorted(restated.items())},
    }
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1), a.out)
    print(f"files {len(files)}  as_of {now.isoformat()}")
    print("future-stamped rows:", dict(future))
    print("skipped:", dict(skipped))
    for k, v in table.items():
        b = v["buckets"]
        line = "  ".join(f"{name}:{x['late']}/{x['fetches']}" for name, x in b.items())
        print(f"{k:38s} n={v['fetches']:6d} late={v['late']:6d} prem={v['premature']:5d} "
              f"lateh p50/p90/max={v['late_proven_hours']['p50']}/{v['late_proven_hours']['p90']}/"
              f"{v['late_proven_hours']['max']}")
        print("      late/fetches by hours since close:", line)
    print("restatement (fetches by change kind; series ever CORRECTED / BACK_ADJUSTED):")
    for k, v in out["restatement"].items():
        print(f"  {k:14s} n={v['fetches']:6d} corrected={v.get('CORRECTED', 0):5d} "
              f"back_adjusted={v.get('BACK_ADJUSTED', 0):5d} series {v['series_corrected']}/"
              f"{v['series_back_adjusted']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
