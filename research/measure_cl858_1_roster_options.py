r"""R-CL858-1, step 1: each way of keeping the S&P 500 roster current, broken
alone on our stores. READ ONLY over the frozen roster pages and the fresher pair
a scratch pass of the producer fetched on 2026-11-20; with --probe it also asks
the price vendor once for its index-components record. Writes only --out.

    py -3.14 research/measure_cl858_1_roster_options.py --frozen PATH --fresh PATH --out PATH [--probe]

--frozen is the frozen cache's wikitext folder, --fresh a folder holding the
2026-11-20 pair under the producer's file names. No clock is read.

What is measured, for the options of research/R-CL858-1-roster-read.md:
  M1  how fast the roster changes: index changes per year and per calendar week
      over 2011 to 2025, and the gaps between consecutive change days;
  M2  what a reader that re-reads every k days misses: at a uniformly random
      day, the number of changes already in force but not yet read, for k = 1,
      7, 30, 91, and the August page held for ever;
  M3  whether the page restates its own past: the changes the fresh page
      carries that the frozen page did not, by effective day, and how many of
      them are dated ON OR BEFORE the frozen page's own read day;
  M4  (--probe) does the vendor's index record list historical components, and
      how far back.
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.data_vendors import breadth_pit_feed as B  # noqa: E402
from adaptive_apex.data_vendors import index_membership as im  # noqa: E402

FROZEN_READ = "2026-08-24"       # the frozen pages' read day (their folder's own mtime, measured)


def load(folder: Path):
    def opener(page):
        return (folder / B._page_file(page)).read_text(encoding="utf-8")
    return im.load(opener)


def keyset(m):
    return {(c.effective, c.added, c.removed) for c in m._changes}


def missed(days, k: int, lo: date, hi: date) -> dict:
    """At every day d in [lo, hi], a reader that last read at the latest
    multiple of k days before d has not seen the changes effective in (read, d]."""
    days = sorted(date.fromisoformat(x) for x in days)
    out = []
    d = lo
    while d <= hi:
        offset = (d - lo).days % k
        read = d - timedelta(days=offset)
        out.append(sum(1 for x in days if read < x <= d))
        d += timedelta(days=1)
    return {"k_days": k, "mean": st.mean(out), "p95": sorted(out)[int(0.95 * (len(out) - 1))],
            "max": max(out), "share_of_days_with_any": sum(1 for x in out if x) / len(out)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frozen", required=True)
    ap.add_argument("--fresh", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--probe", action="store_true")
    a = ap.parse_args()
    old, new = load(Path(a.frozen)), load(Path(a.fresh))
    out = {"frozen_read_day": FROZEN_READ}

    eff = sorted(c.effective for c in new._changes if "2011-01-01" <= c.effective <= "2025-12-31")
    per_year = Counter(d[:4] for d in eff)
    change_days = sorted(set(eff))
    gaps = [(date.fromisoformat(b) - date.fromisoformat(a_)).days
            for a_, b in zip(change_days, change_days[1:])]
    out["M1"] = {"changes_2011_2025": len(eff), "per_year": dict(sorted(per_year.items())),
                 "change_days": len(change_days),
                 "gap_days_between_change_days": {"median": st.median(gaps), "max": max(gaps),
                                                  "min": min(gaps)}}

    lo, hi = date(2016, 1, 1), date(2025, 12, 31)
    out["M2"] = [missed(change_days, k, lo, hi) for k in (1, 7, 30, 91)]
    frozen_age = (date(2026, 11, 20) - date.fromisoformat(FROZEN_READ)).days
    out["M2_frozen_on_2026_11_20"] = {
        "age_days": frozen_age,
        "changes_in_force_unread": sorted(c.effective for c in new._changes
                                          if FROZEN_READ < c.effective <= "2026-11-20")}

    added = sorted(keyset(new) - keyset(old))
    gone = sorted(keyset(old) - keyset(new))
    out["M3"] = {"fresh_not_in_frozen": added, "frozen_not_in_fresh": gone,
                 "fresh_rows_dated_on_or_before_frozen_read": [r for r in added if r[0] <= FROZEN_READ],
                 "frozen_members": len(old._current), "fresh_members": len(new._current),
                 "frozen_horizon": old.horizon, "fresh_horizon": new.horizon}

    if a.probe:
        from adaptive_apex.data_vendors.http_client import VendorHttpClient
        from adaptive_apex.data_vendors.market_data import _api_key
        key = _api_key()
        client = VendorHttpClient(api_key=key, timeout_seconds=120.0)
        try:
            doc = client.get("https://eodhd.com/api/fundamentals/GSPC.INDX",
                             params={"api_token": key, "fmt": "json"})
            hist = (doc or {}).get("HistoricalTickerComponents") or {}
            comp = (doc or {}).get("Components") or {}
            rows = list(hist.values()) if isinstance(hist, dict) else list(hist)
            starts = sorted(str(r.get("StartDate")) for r in rows if r.get("StartDate"))
            ends = sorted(str(r.get("EndDate")) for r in rows if r.get("EndDate"))
            out["M4"] = {"keys": sorted(doc.keys()) if isinstance(doc, dict) else str(type(doc)),
                         "components_now": len(comp), "historical_rows": len(rows),
                         "earliest_start": starts[0] if starts else None,
                         "latest_end": ends[-1] if ends else None,
                         "rows_ended_after_frozen_read": sum(1 for e in ends if e > FROZEN_READ)}
        except Exception as exc:                        # noqa: BLE001
            out["M4"] = {"error": f"{type(exc).__name__}: {str(exc)[:160]}"}

    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True, default=str), a.out)
    print(json.dumps(out, indent=1, default=str)[:6000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
