"""F43 / CL-1200 own-measurement leg: how long after its nominal close is a
daily bar still rewritten by the vendor, per asset class, read from the
vintage ledgers and the year blocks they kept.

Read-only. Usage:
    py -3.14 research/R-CL1200-gate/measure_finalisation_lag.py <cache_dir> [--json OUT]

METHOD. A daily cache file is overwritten in place; its vintage ledger
(`data/cache/vintages/<stem>.jsonl`, F29) has one row per publish, and since
R-F14L-1 (first kept row 2026-12-03T22:16Z on this store) a publish that
restates history keeps the REPLACED year blocks under `vintages/kept/`. So the
values of every vintage from the first kept row onward are recoverable,
walking BACKWARD from the live CSV:
  * vintage j = vintage j+1 on the dates it held, unless row j+1 restated
    history;
  * where row j+1 restated history and kept the replaced blocks, vintage j's
    values in those years are the kept file's;
  * where row j+1 restated history and kept nothing, the walk stops there:
    nothing earlier is known.
A bar is REVISED if some recovered vintage holding it differs from the live
value by more than 1 bp (the audit's threshold, CL-1200's own figures). Its
LAG is bounded: at least (observed_at of the LAST differing vintage - the
bar's nominal close), at most (observed_at of the next vintage - the close).
The nominal close is `bar_completeness`'s own: the venue's session close on
the bar's date where a calendar is registered, else the next UTC midnight.

WHAT IT CANNOT SEE. A revision between two fetches is seen only at the second
(resolution = the gap between fetches). A revision after the newest vintage is
not seen at all: the lag is a LOWER bound on the true finalisation lag. The
window is about a week, so a class with few kept rows reads as such.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.data_vendors import bar_completeness as bc  # noqa: E402
from adaptive_apex.runtime.session_calendar import (  # noqa: E402
    build_default_session_calendar,
)

CAL = build_default_session_calendar()
BP = 1e-4


def klass(stem: str) -> str:
    if stem.endswith("_CC"):
        return "crypto"
    if stem.endswith("_FOREX"):
        return "fx"
    if stem.endswith("_LSE"):
        return "lse"
    if stem.endswith("_US"):
        return "us"
    return "other-equity"


def symbol_of(stem: str) -> str:
    head, _, tail = stem.rpartition("_")
    return f"{head}.{tail}"


def parse(text: str) -> dict:
    out = {}
    for row in csv.reader(io.StringIO(text)):
        if len(row) < 2 or row[0] == "date":
            continue
        try:
            out[row[0]] = float(row[1])
        except ValueError:
            continue
    return out


def nominal_close(symbol: str, day: str):
    d = dt.date.fromisoformat(day)
    venue = bc.venue_for(symbol)
    if venue is not None:
        c = bc.session_close_utc(venue, d, CAL)
        if c is not None:
            return c, "SESSION_CALENDAR"
    if venue is None and klass(symbol.replace(".", "_")) not in ("crypto",):
        return None, "UNDETERMINED"
    return (dt.datetime.combine(d, dt.time(), dt.timezone.utc)
            + dt.timedelta(days=1)), "UTC_GRID"


def utc(text):
    t = dt.datetime.fromisoformat(str(text))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def history_differs(row) -> bool:
    # `series.fingerprint.Located.history_differs`'s own three kinds. The first
    # run (measure_run_1.log) read CORRECTED alone, so a BACK_ADJUSTED publish
    # was walked as unchanged history: corrected in measure_run_2.log.
    ch = row.get("change") or {}
    return ch.get("kind") in ("BACK_ADJUSTED", "CORRECTED", "RESPANNED")


def measure_file(cache: pathlib.Path, ledger: pathlib.Path):
    stem = ledger.name[:-len("_daily.jsonl")]
    rows = []
    for line in ledger.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    rows = [r for r in rows if r.get("observed_at")]
    if not rows or not any(isinstance(r.get("kept"), dict)
                           and r["kept"].get("file") for r in rows):
        return None
    live_p = cache / f"{stem}_daily.csv"
    try:
        live = parse(live_p.read_text(encoding="utf-8"))
    except OSError:
        return None
    # The newest row must describe the live file, or the walk has no anchor.
    if rows[-1].get("last") and rows[-1]["last"] not in live:
        return {"stem": stem, "skipped": "live file does not match newest row"}
    values = [None] * len(rows)
    values[-1] = dict(live)
    for j in range(len(rows) - 2, -1, -1):
        nxt = rows[j + 1]
        base = {d: v for d, v in values[j + 1].items()
                if d <= (rows[j].get("last") or "9999")}
        if history_differs(nxt):
            kept = nxt.get("kept")
            if not (isinstance(kept, dict) and kept.get("file")):
                break
            kp = ledger.parent / kept["file"]
            try:
                old = parse(kp.read_text(encoding="utf-8"))
            except OSError:
                break
            years = set(kept.get("years") or [])
            base = {d: v for d, v in base.items() if d[:4] not in years}
            base.update({d: v for d, v in old.items()
                         if d <= (rows[j].get("last") or "9999")})
        values[j] = base
    known = [j for j in range(len(rows)) if values[j] is not None]
    first = known[0]
    symbol = symbol_of(stem)
    out = {"stem": stem, "class": klass(stem), "vintages": len(known),
           "from": rows[first]["observed_at"], "bars": []}
    final = values[-1]
    dates = sorted({d for j in known for d in values[j]
                    if d >= rows[first]["observed_at"][:10][:4] + "-01-01"})
    for d in dates:
        if d not in final:
            continue
        seen = [j for j in known if d in values[j]]
        if len(seen) < 2:
            continue
        close, basis = nominal_close(symbol, d)
        if close is None:
            continue
        # only bars first seen inside the window: their whole early life is visible
        # (run 3: applied to every bar, not only those held by the first
        # recovered vintage; run 2 let old bars past it, lags to 58 days.)
        if utc(rows[seen[0]]["observed_at"]) > close + dt.timedelta(days=4):
            continue
        fv = final[d]
        diff = [j for j in seen
                if abs(values[j][d] - fv) > BP * max(abs(fv), 1e-12)]
        rec = {"date": d, "basis": basis,
               "first_seen_h": (utc(rows[seen[0]]["observed_at"]) - close)
               .total_seconds() / 3600}
        if diff:
            last = diff[-1]
            nxt = next((j for j in seen if j > last), None)
            rec["revised"] = True
            rec["lag_lo_h"] = (utc(rows[last]["observed_at"]) - close
                               ).total_seconds() / 3600
            rec["lag_hi_h"] = ((utc(rows[nxt]["observed_at"]) - close
                                ).total_seconds() / 3600 if nxt else None)
            rec["max_bp"] = max(abs(values[j][d] / fv - 1) * 1e4
                                for j in diff) if fv else None
            # A BACK-ADJUSTMENT scales the history before it by one factor:
            # the bar before `d` moved by the same ratio across the same
            # transition. That is CL-1266's restatement, not finalisation.
            rec["adjustment"] = False
            if nxt is not None:
                prior = [p for p in sorted(values[last]) if p < d]
                if prior:
                    p = prior[-1]
                    a, b = values[last].get(p), values[nxt].get(p)
                    if a and b and values[last][d]:
                        r_d = values[nxt][d] / values[last][d]
                        r_p = b / a
                        rec["adjustment"] = (abs(r_p - 1) > BP
                                             and abs(r_d - r_p) < BP)
                        # run 4: < BP, not < 1e-6. The vendor prints 4
                        # decimals, so one factor reads as ratios ~1e-6
                        # apart (OXY.US, run 3: 23 bars at a uniform 51.7 bp).
        else:
            rec["revised"] = False
        out["bars"].append(rec)
    return out


def main(argv):
    cache = pathlib.Path(argv[1])
    out_p = argv[argv.index("--json") + 1] if "--json" in argv else None
    results = []
    for ledger in sorted((cache / "vintages").glob("*_daily.jsonl")):
        r = measure_file(cache, ledger)
        if r:
            results.append(r)
    by = {}
    for r in results:
        if "skipped" in r:
            by.setdefault("skipped", []).append(r["stem"])
            continue
        b = by.setdefault(r["class"], {"files": 0, "bars": 0, "revised": 0,
                                       "lag_lo": [], "lag_hi": [], "bp": [],
                                       "first_seen": []})
        b["files"] += 1
        for x in r["bars"]:
            b["bars"] += 1
            b["first_seen"].append(x["first_seen_h"])
            if x["revised"] and x.get("adjustment"):
                b["adjusted"] = b.get("adjusted", 0) + 1
            elif x["revised"]:
                b["revised"] += 1
                b["lag_lo"].append(x["lag_lo_h"])
                if x["lag_hi_h"] is not None:
                    b["lag_hi"].append(x["lag_hi_h"])
                if x["max_bp"] is not None:
                    b["bp"].append(x["max_bp"])
    print(f"cache {cache}")
    for k, b in sorted(by.items()):
        if k == "skipped":
            print(f"skipped (live file does not match newest row): {len(b)}")
            continue
        lo, hi = sorted(b["lag_lo"]), sorted(b["lag_hi"])
        print(f"{k}: files {b['files']}, bars with >=2 vintages {b['bars']}, "
              f"own-bar revisions >1bp {b['revised']}, back-adjustments "
              f"{b.get('adjusted', 0)} (excluded from the lags below)")
        if lo:
            for L in (6, 12, 24, 30, 36, 48, 72, 96, 120, 132):
                late = sum(1 for v in lo if v >= L)
                print(f"   revisions seen at or after close+{L}h: {late}")
        if lo:
            print(f"   lag lower bound h: median {statistics.median(lo):.1f}, "
                  f"p90 {lo[int(0.9 * (len(lo) - 1))]:.1f}, max {lo[-1]:.1f}")
        if hi:
            print(f"   lag upper bound h: median {statistics.median(hi):.1f}, "
                  f"max {hi[-1]:.1f} (n {len(hi)}; the rest not yet re-seen)")
        if b["bp"]:
            print(f"   size bp: median {statistics.median(b['bp']):.1f}, "
                  f"max {max(b['bp']):.1f}")
        if b["first_seen"]:
            fs = sorted(b["first_seen"])
            print(f"   first seen after close h: median "
                  f"{statistics.median(fs):.1f}, min {fs[0]:.1f}")
    if out_p:
        pathlib.Path(out_p).write_text(json.dumps(results, indent=1),
                                       encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
