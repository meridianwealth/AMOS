"""Build the estate's own FX daily candles, compare them with the vendor's, and
watch the vendor for drift — F14, CL-327 (addendum 797).

    py -3.14 scripts/build_fx_candles.py build   [--pairs A,B] [--max-calls N] [--since YYYY-MM-DD] [--dry-run]
    py -3.14 scripts/build_fx_candles.py compare [--pairs A,B] [--workers 4] [--out PATH]
    py -3.14 scripts/build_fx_candles.py drift   [--pairs A,B] [--compare PATH]

* `build` is incremental and capped (`data_vendors/fx_minute_budget.py`):
  it resumes each pair from its store, asks only whole-trading-day windows,
  aggregates each window's minutes into candles AS IT FETCHES
  (`series/fx_candle.py`) and publishes the pair's whole file once. It
  writes only under the cache's `fx_candles/` folder — the estate's own store,
  read by NO loop until a ruling says so.
* `compare` is the PRE-REGISTERED reading (research/R-F14-fx-aligned-candle.md
  §1, committed before it ran): per pair, the same minutes read at 16:00 NY,
  17:00 NY and 00:00 UTC over three DST-spanning or current windows, against
  the vendor's own daily close. It does not touch the store. Its record is
  a dated file under the F14 folder in the artifacts directory.
* `drift` reads the store and the vendor's daily closes at each pair's
  matched clock (`series/fx_drift.py`) and appends one row per pair to the
  store's drift record. It alerts; it decides nothing.

Every vendor call goes through `market_data.eodhd_minutes` (CP-VENDOR-1).
`observed_at` is read once at this I/O boundary, never inside a decision.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import os
import pathlib
import statistics
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors import fx_minute_budget as FB          # noqa: E402
from adaptive_apex.data_vendors import market_data as md               # noqa: E402
from adaptive_apex.series import fx_candle as FC                       # noqa: E402
from adaptive_apex.series import fx_day as FD                          # noqa: E402
from adaptive_apex.series import fx_drift as DR                        # noqa: E402
from adaptive_apex.series import fx_vendor_compare as VC               # noqa: E402

RECORD_DIR = pathlib.Path("artifacts") / "f14_fx_candle"

#: The pre-registered windows (§1). W3 is the newest 119 days closed at the run.
W1 = (dt.date(2026, 1, 20), dt.date(2026, 5, 15))
W2 = (dt.date(2016, 1, 19), dt.date(2016, 5, 13))
SENSITIVITY_BP = (0.5, 2.0)


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def fx_pairs(cache: pathlib.Path) -> list:
    return sorted(p.name[:-len("_daily.csv")].replace("_FOREX", ".FOREX")
                  for p in cache.glob("*_FOREX_daily.csv"))


def vendor_daily(symbol: str, cache: pathlib.Path) -> dict:
    return dict(FC._vendor_daily(symbol, cache))


def _fetch(symbol: str, w: FB.Window) -> list:
    return md.eodhd_minutes(symbol, w.start, w.end)


# --------------------------------------------------------------------- build
def build_pair(symbol: str, *, cache, observed_at: str, budget: FB.Budget,
               mem, since=None, dry_run=False, fetch=_fetch) -> dict:
    old = FC.read(symbol, cache, include_holes=True)
    wins = FB.plan(symbol, old, observed_at=observed_at, since=since)
    out = {"symbol": symbol, "windows_planned": len(wins), "asked": 0,
           "deferred": 0, "empty": 0, "refused": None, "days": 0}
    if dry_run or not wins:
        return out
    now = dt.datetime.fromisoformat(observed_at)
    built: list = []
    late_clocks: dict = {}
    for w in wins:
        may, why = FB.ask(mem, w, now=now)
        if not may:
            out["deferred"] += 1
            out.setdefault("defer_reasons", []).append(why[:120])
            continue
        if not budget.take():
            out["stopped"] = "per-run call budget reached"
            break
        try:
            rows = fetch(symbol, w)
        except md.IntradayUnavailable as exc:
            from adaptive_apex.data_vendors.refusal import refusal_from_exception
            rr = refusal_from_exception(exc, vendor=FB.VENDOR, symbol=symbol,
                                        interval="1m").as_row()
            mem.record_failure(w.key, vendor=FB.VENDOR, now=now, refusal=rr,
                               exc_type=type(exc).__name__, detail=str(exc)[:160])
            out["refused"] = str(exc)[:160]
            break
        except Exception as exc:                          # noqa: BLE001
            mem.record_failure(w.key, vendor=FB.VENDOR, now=now,
                               exc_type=type(exc).__name__, detail=str(exc)[:160])
            out["refused"] = f"{type(exc).__name__}: {str(exc)[:140]}"
            break
        mem.record_success(w.key, vendor=FB.VENDOR, now=now)
        out["asked"] += 1
        if not rows:
            out["empty"] += 1
            continue
        cs = FC.build_candles(rows, observed_at=observed_at, window=(w.start, w.end))
        # a later window SEES the 00:00 UTC close of the previous one's last day
        for day, v in FC.window_clock_closes(rows, (w.start - 6 * 3600, w.end)).items():
            late_clocks.setdefault(day, {}).update(v)
        built.extend(cs)
    if not built:
        return out
    FC.attach_clock_closes(built, late_clocks)
    merged = FC.merge(old, built)
    FC.attach_clock_closes(merged, late_clocks)
    hist = [c.date for c in merged if c.minutes]
    FC.publish(symbol, merged, observed_at=observed_at,
               fetched_on=observed_at[:10], cache=cache,
               extra={"history_first_minute_day": hist[0] if hist else None})
    out["days"] = len(built)
    out["complete"] = sum(c.complete for c in built)
    return out


def cmd_build(a) -> int:
    cache = pathlib.Path(a.cache)
    observed_at = a.observed_at or _now()
    pairs = a.pairs.split(",") if a.pairs else fx_pairs(cache)
    budget = FB.Budget(a.max_calls)
    store = cache / FC.STORE_DIR
    store.mkdir(parents=True, exist_ok=True)
    mem = FB.memory(store)
    since = dt.date.fromisoformat(a.since) if a.since else None
    rows = []
    for s in pairs:
        r = build_pair(s, cache=cache, observed_at=observed_at, budget=budget,
                       mem=mem, since=since, dry_run=a.dry_run)
        rows.append(r)
        print(json.dumps(r))
        if budget.left <= 0:
            print("per-run call budget reached; the next run resumes from the store")
            break
    run = {"t": observed_at, "act": "build", "pairs": len(rows),
           "calls": budget.used, "max_calls": budget.max_calls,
           "dry_run": bool(a.dry_run), "rows": rows}
    if not a.dry_run:
        from adaptive_apex.governance.locked_append import append_line
        append_line(str(store / "runs.jsonl"), json.dumps(run))
    print(f"calls used {budget.used} of {budget.max_calls}")
    return 0


# ------------------------------------------------------------------- compare
def _window(first: dt.date, last: dt.date) -> tuple:
    return (int(FD.day_start_utc(first).timestamp()),
            int(FD.day_end_utc(last).timestamp() + 6 * 3600))


def compare_window(symbol: str, first: dt.date, last: dt.date, vendor: dict,
                   *, observed_at: str, fetch=None, diagnose=False) -> dict:
    s, e = _window(first, last)
    if e - s > md.MINUTE_WINDOW_MAX_DAYS * 86400:
        e = s + md.MINUTE_WINDOW_MAX_DAYS * 86400
    try:
        rows = (fetch or md.eodhd_minutes)(symbol, s, e)
    except Exception as exc:                              # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {str(exc)[:160]}",
                "code": getattr(exc, "code", None)}
    days = list(FD.trading_days(first, last))
    built = FC.closes_by_clock(rows, days)
    v = {d: x for d, x in vendor.items() if first.isoformat() <= d <= last.isoformat()}
    rd = VC.read_pair(symbol, built, v)
    out = rd.record()
    out["minutes"] = len(rows)
    out["sensitivity"] = {str(t): VC.read_pair(symbol, built, v, tol_bp=t).verdict
                          for t in SENSITIVITY_BP}
    cs = FC.build_candles(rows, observed_at=observed_at, window=(s, e))
    out["candles"] = len(cs)
    out["holes"] = sum(not c.complete for c in cs)
    reasons: dict = {}
    for c in cs:
        for r in c.reasons:
            reasons[r] = reasons.get(r, 0) + 1
    out["hole_reasons"] = reasons
    out["divergence_canonical"] = VC.divergence(
        {c.date: c.close for c in cs if c.complete}, v)
    if diagnose:
        # DIAGNOSTIC (not pre-registered): every pair, split at a DST change
        # inside the window, so a clock that moved shows as two readings.
        off0 = FD.day_end_utc(days[0]).astimezone(FD.NY).utcoffset()
        after = [d for d in days if FD.day_end_utc(d).astimezone(FD.NY).utcoffset() != off0]
        parts = ({"before_dst": [d for d in days if d < after[0]],
                  "after_dst": [d for d in days if d >= after[0]]}
                 if after else {"all": days})
        out["diagnostic"] = {k: VC.diagnose(rows, v, ds) for k, ds in parts.items()}
    return out


def compare_pair(symbol: str, *, cache, observed_at: str, w3: tuple, fetch=None) -> dict:
    vendor = vendor_daily(symbol, cache)
    rec = {"symbol": symbol,
           "vendor_weekend_rows": VC.vendor_weekend_rows(sorted(vendor.items()))}
    rec["W1"] = compare_window(symbol, *W1, vendor, observed_at=observed_at,
                               fetch=fetch, diagnose=True)
    rec["W2"] = compare_window(symbol, *W2, vendor, observed_at=observed_at,
                               fetch=fetch, diagnose=True)
    rec["W3"] = compare_window(symbol, *w3, vendor, observed_at=observed_at,
                               fetch=fetch, diagnose=True)
    return rec


def r_f14_1(rec: dict) -> str:
    """The PRE-REGISTERED answer for one pair (§1): CONFIRMED only on a W1
    MATCH at a candidate clock (every candidate is no later than 00:00 UTC
    on D+1); anything else is NOT_COUNTED and is reported by name."""
    return "CONFIRMED" if rec["W1"].get("verdict") == VC.MATCH else "NOT_COUNTED"


def r_f14_1_diagnostic(rec: dict) -> dict:
    """The DIAGNOSTIC reading (not pre-registered): the LATEST best offset
    the return-correlation sweep finds in any window part, against the +24 h
    at which option (a) trusts a bar."""
    offs = []
    for w in ("W1", "W2", "W3"):
        for part, dg in (rec[w].get("diagnostic") or {}).items():
            o = VC.latest_close_offset_h(dg)
            if o is not None:
                offs.append((o, f"{w}.{part}", dg["best"][0]["corr"]))
    if not offs:
        return {"state": "UNMEASURED"}
    o, where, corr = max(offs)
    return {"state": "LATER_THAN_A" if o > 24 else "WITHIN_A",
            "latest_offset_h": o, "where": where, "corr": corr}


def summarise(recs: list) -> dict:
    from collections import Counter
    out = {}
    for w in ("W1", "W2", "W3"):
        cnt = Counter((r[w].get("verdict"), r[w].get("clock")) for r in recs)
        out[w] = {f"{v}:{c}" if c else str(v): n for (v, c), n in sorted(cnt.items(), key=str)}
    out["R-F14-1"] = dict(Counter(r_f14_1(r) for r in recs))
    diag = [r_f14_1_diagnostic(r) for r in recs]
    out["R-F14-1_diagnostic"] = dict(Counter(d["state"] for d in diag))
    offs = [d["latest_offset_h"] for d in diag if "latest_offset_h" in d]
    if offs:
        out["latest_close_offset_h_max"] = max(offs)
    for w in ("W1", "W2", "W3"):
        cnt = Counter()
        for r in recs:
            for part, dg in (r[w].get("diagnostic") or {}).items():
                o = VC.latest_close_offset_h(dg)
                if o is not None:
                    cnt[f"{part}:{o:+.2f}h"] += 1
        out[f"{w}_best_offset_counts"] = dict(sorted(cnt.items()))
    out["stable_W1_W2"] = sum(1 for r in recs if r["W1"].get("verdict") == VC.MATCH
                              and r["W2"].get("clock") == r["W1"].get("clock"))
    out["stable_W1_W3"] = sum(1 for r in recs if r["W1"].get("verdict") == VC.MATCH
                              and r["W3"].get("clock") == r["W1"].get("clock"))
    out["vendor_weekend_rows"] = {
        "pairs_with_any": sum(1 for r in recs if r["vendor_weekend_rows"]["saturday"]
                              + r["vendor_weekend_rows"]["sunday"]),
        "saturday": sum(r["vendor_weekend_rows"]["saturday"] for r in recs),
        "sunday": sum(r["vendor_weekend_rows"]["sunday"] for r in recs)}
    dv = [r["W1"]["divergence_canonical"]["median_bp"] for r in recs
          if r["W1"].get("divergence_canonical", {}).get("days")]
    if dv:
        out["divergence_canonical_W1_median_of_pair_medians_bp"] = statistics.median(dv)
    holes = [r["W1"].get("holes", 0) for r in recs if r["W1"].get("candles")]
    out["W1_holes_total"] = sum(holes)
    out["W1_candles_total"] = sum(r["W1"].get("candles", 0) for r in recs)
    return out


def cmd_compare(a) -> int:
    cache = pathlib.Path(a.cache)
    observed_at = a.observed_at or _now()
    pairs = a.pairs.split(",") if a.pairs else fx_pairs(cache)
    last = FD.last_closed_day(observed_at)
    w3 = (last - dt.timedelta(days=118), last)
    recs = []
    with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(compare_pair, s, cache=cache, observed_at=observed_at,
                          w3=w3): s for s in pairs}
        for f in cf.as_completed(futs):
            r = f.result()
            recs.append(r)
            print(r["symbol"], r["W1"].get("verdict"), r["W1"].get("clock"),
                  r["W2"].get("verdict"), r["W2"].get("clock"),
                  r["W3"].get("verdict"), r["W3"].get("clock"), flush=True)
    recs.sort(key=lambda r: r["symbol"])
    for r in recs:
        r["R-F14-1"] = r_f14_1(r)
        r["R-F14-1_diagnostic"] = r_f14_1_diagnostic(r)
    doc = {"act": "F14 FX vendor-clock reading (CL-327), pre-registered",
           "preregistration": "research/R-F14-fx-aligned-candle.md §1 (commit 71d2777)",
           "observed_at": observed_at, "windows": {
               "W1": [W1[0].isoformat(), W1[1].isoformat()],
               "W2": [W2[0].isoformat(), W2[1].isoformat()],
               "W3": [w3[0].isoformat(), w3[1].isoformat()]},
           "statistic": {"tol_bp": VC.TOL_BP, "min_win": VC.MIN_WIN,
                         "min_days": VC.MIN_DAYS, "tie_bp": VC.TIE_BP},
           "summary": summarise(recs), "pairs": recs}
    text = json.dumps(doc, indent=1, default=str)
    out = pathlib.Path(a.out) if a.out else RECORD_DIR / f"compare_{observed_at[:10]}.json"
    from adaptive_apex.governance.gate_report import write_record
    path = write_record(text, out)
    print(json.dumps(doc["summary"], indent=1))
    print(f"record: {path}")
    return 0


# --------------------------------------------------------------------- drift
def cmd_drift(a) -> int:
    cache = pathlib.Path(a.cache)
    observed_at = a.observed_at or _now()
    doc = json.loads(pathlib.Path(a.compare).read_text(encoding="utf-8"))
    matched = {r["symbol"]: r["W1"].get("clock") for r in doc["pairs"]
               if r["W1"].get("verdict") == VC.MATCH}
    pairs = a.pairs.split(",") if a.pairs else sorted({r["symbol"] for r in doc["pairs"]})
    rows = []
    for s in pairs:
        candles = FC.read(s, cache)
        rd = DR.read(s, matched.get(s), DR.store_closes(candles), vendor_daily(s, cache))
        rows.append({"t": observed_at, **rd.record()})
        print(json.dumps(rows[-1]))
    if not a.dry_run:
        from adaptive_apex.governance.locked_append import append_line
        store = cache / FC.STORE_DIR
        store.mkdir(parents=True, exist_ok=True)
        for r in rows:
            append_line(str(store / "drift.jsonl"), json.dumps(r))
    return 0


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("build", "compare", "drift"):
        p = sub.add_parser(name)
        p.add_argument("--pairs")
        p.add_argument("--cache", default=str(md.CACHE))
        p.add_argument("--observed-at")
        p.add_argument("--dry-run", action="store_true")
        if name == "build":
            p.add_argument("--max-calls", type=int, default=FB.DEFAULT_MAX_CALLS)
            p.add_argument("--since")
        if name == "compare":
            p.add_argument("--workers", type=int, default=4)
            p.add_argument("--out")
        if name == "drift":
            p.add_argument("--compare", required=True)
    a = ap.parse_args(argv)
    return {"build": cmd_build, "compare": cmd_compare, "drift": cmd_drift}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
