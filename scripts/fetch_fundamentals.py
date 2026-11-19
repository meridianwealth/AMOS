"""EDGE fetch: EODHD fundamentals snapshots for equities, and the ratio
screen MEASURED over them (item 8 legs 2-3, addendum 307). Consumers read
snapshots; no decision path calls the vendor.

Writes:
  data/cache/fundamentals/<SYMBOL>.json   one metered call per symbol,
                                          wrapped with fetched_on
  data/cache/fundamentals/fetch_log.jsonl append-only attempts
  data/compliance/ratio_screen_report.json  --measure: every ratio line
                                          for every fetched name, with
                                          headroom; a MEASUREMENT, not a
                                          verdict

Usage:
    python scripts/fetch_fundamentals.py --fetched-on 2026-09-18 \
        [--symbols AMD.US,NVDA.US | --table-pass] [--measure] [--refresh]
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.compliance.ratio_screen import (   # noqa: E402
    DEFAULT_METHODOLOGY, month_end_closes, ratio_report)

CACHE = REPO / "data" / "cache" / "fundamentals"
LOG = CACHE / "fetch_log.jsonl"
REPORT = REPO / "data" / "compliance" / "ratio_screen_report.json"


def _key() -> str:
    k = os.environ.get("EODHD_API_KEY")
    if k:
        return k
    env = REPO / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("EODHD_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("EODHD_API_KEY absent (environment or .env); never logged")


def fetch_one(symbol: str, *, fetched_on: str, refresh: bool) -> dict:
    out = CACHE / f"{symbol.replace('/', '_')}.json"
    if out.exists() and not refresh:
        return json.loads(out.read_text(encoding="utf-8"))
    url = ("https://eodhd.com/api/fundamentals/" + urllib.parse.quote(symbol)
           + "?" + urllib.parse.urlencode({"api_token": _key(), "fmt": "json"}))
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read().decode("utf-8"))
    wrapped = {"symbol": symbol, "fetched_on": fetched_on,
               "source": "EODHD /fundamentals (ALL-IN-ONE plan, 2026-09-17)",
               "fundamentals": data}
    CACHE.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(wrapped, ensure_ascii=False), encoding="utf-8")
    return wrapped


def _daily_closes(symbol: str):
    p = REPO / "data" / "cache" / f"{symbol.replace('.', '_')}_daily.csv"
    if not p.exists():
        return []
    rows = []
    with p.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                rows.append((r["date"], float(r["value"])))
            except (KeyError, ValueError):
                continue
    return rows


def _log(row: dict) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetched-on", required=True)
    ap.add_argument("--symbols", default="")
    ap.add_argument("--table-pass", action="store_true",
                    help="the equity screen's PASS rows")
    ap.add_argument("--measure", action="store_true")
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--methodology", default=DEFAULT_METHODOLOGY)
    args = ap.parse_args()
    symbols = [s.strip() for s in args.symbols.split(",") if s.strip()]
    if args.table_pass:
        from adaptive_apex.compliance.equity_screen import TABLE
        symbols += [t for (t, _r, _s, v, _n) in TABLE if v == "PASS"]
    if not symbols:
        raise SystemExit("nothing to fetch: --symbols or --table-pass")
    reports = []
    for sym in dict.fromkeys(symbols):
        try:
            w = fetch_one(sym, fetched_on=args.fetched_on, refresh=args.refresh)
            _log({"fetched_on": args.fetched_on, "symbol": sym, "status": "OK"})
        except (urllib.error.URLError, urllib.error.HTTPError, OSError,
                ValueError) as exc:
            _log({"fetched_on": args.fetched_on, "symbol": sym,
                  "status": "REFUSED", "why": f"{type(exc).__name__}: "
                  f"{str(exc)[:160]}"})
            print(f"{sym}: REFUSED {type(exc).__name__}")
            continue
        if args.measure:
            rep = ratio_report(sym, w["fundamentals"],
                               monthly_closes=month_end_closes(_daily_closes(sym)),
                               methodology=args.methodology)
            reports.append(rep.as_dict())
            flag = ("WITHIN" if rep.all_within else
                    "OVER" if rep.all_within is False else "UNMEASURED")
            worst = min((l.headroom_pct for l in rep.lines
                         if l.headroom_pct is not None), default=None)
            print(f"{sym:<10} {flag:<10} min headroom "
                  f"{worst if worst is None else round(worst, 1)} pp | "
                  f"exclusion {rep.exclusion['excluded']} | BS {rep.as_of_balance_sheet}")
    if args.measure:
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(json.dumps({
            "measured_on": args.fetched_on, "methodology": args.methodology,
            "provisional": True, "count": len(reports), "reports": reports},
            indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"report -> {REPORT.relative_to(REPO)} ({len(reports)} names)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
