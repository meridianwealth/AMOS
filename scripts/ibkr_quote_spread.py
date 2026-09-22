"""Quote-sampled spread from the broker's own bid/ask — the honest spread
for a liquid name, where every bar-based estimator has a noise floor of
tens of bps (ledger addendum 326: on planted worlds at 3% daily
volatility EDGE, Corwin-Schultz and Abdi-Ranaldo all read a 2-bps spread
as 15-100 bps). Research act of 2026-09-22.

WHAT IT DOES: for each symbol it resolves the contract id (configured
first, else secdef search), then takes N market-data snapshots (fields
31 last, 84 bid, 86 ask) spaced by an interval, through the SAME
normalisation the live adapter uses (`connectors.ibkr_adapter.
normalize_quote`), and records every sample and the per-symbol median,
p90 and count to data/health/ibkr_quote_spreads.jsonl. A sample with no
two-sided quote is recorded as such and never counted as a zero spread.

WHAT IT REFUSES: an unauthenticated session; a symbol that does not
resolve; sampling outside the window the caller states (the script
does not know market hours; the operator runs it during the session and
the record carries the wall-clock stamp of each sample). It never
places an order.

Usage:
  python scripts/ibkr_quote_spread.py --on 2026-09-23 --symbol AMD.US --symbol CHRW.US --samples 30 --interval-s 20
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
from typing import Any, Dict, List, Optional

import yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.connectors.ibkr_adapter import normalize_quote   # noqa: E402
from scripts.ibkr_cost_preview import PreviewRefused, _num, resolve_conid  # noqa: E402

CFG = os.path.join(REPO, "config", "system.yaml")
OUT = os.path.join(REPO, "data", "health", "ibkr_quote_spreads.jsonl")


def sample_once(session, base: str, conid: str, symbol: str, timeout: int,
                stamp: str) -> Dict[str, Any]:
    r = session.get(f"{base}/v1/api/iserver/marketdata/snapshot",
                    params={"conids": conid, "fields": "31,84,86"}, timeout=timeout)
    r.raise_for_status()
    rows = r.json() or []
    row = rows[0] if rows else {}
    bid, ask, last = _num(row.get("84")), _num(row.get("86")), _num(row.get("31"))
    q = normalize_quote(symbol, bid, ask, last, stamp)
    two_sided = bool(bid and ask and bid > 0 and ask > 0 and ask >= bid)
    return {"stamp": stamp, "bid": bid, "ask": ask, "last": last,
            "spread_bps": (q["spread_bps"] if two_sided else None),
            "two_sided": two_sided, "raw": row}


def run(*, on: str, symbols: List[str], samples: int, interval_s: float, session,
        base: str, timeout: int, configured: Dict[str, str], out_path: str = OUT,
        sleep=time.sleep, clock=time.time) -> List[dict]:
    r = session.post(f"{base}/v1/api/iserver/auth/status", timeout=timeout)
    if r.status_code != 200 or not (r.json() or {}).get("authenticated"):
        raise PreviewRefused(f"session NOT authenticated (http {r.status_code}); "
                             f"log in at {base} first. Nothing written.")
    if samples < 1:
        raise PreviewRefused("samples must be at least 1")
    out = []
    conids = {s: resolve_conid(session, base, s, timeout, configured) for s in symbols}
    series: Dict[str, List[dict]] = {s: [] for s in symbols}
    for i in range(samples):
        stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(clock()))
        for s in symbols:
            series[s].append(sample_once(session, base, conids[s][0], s, timeout, stamp))
        if i < samples - 1:
            sleep(interval_s)
    for s in symbols:
        sp = [x["spread_bps"] for x in series[s] if x["spread_bps"] is not None]
        row = {"run_on": on, "symbol": s, "conid": conids[s][0], "conid_source": conids[s][1],
               "samples": len(series[s]), "two_sided": len(sp),
               "median_spread_bps": (round(statistics.median(sp), 3) if sp else None),
               "p90_spread_bps": (round(sorted(sp)[int(0.9 * (len(sp) - 1))], 3) if sp else None),
               "min_spread_bps": (round(min(sp), 3) if sp else None),
               "series": series[s],
               "basis": "IBKR Client Portal API market-data snapshot, fields 84/86, "
                        "normalised by connectors.ibkr_adapter.normalize_quote; a "
                        "one-sided or empty quote is recorded and never counted as zero"}
        out.append(row)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "a", encoding="utf-8") as fh:
        for row in out:
            fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", required=True)
    ap.add_argument("--symbol", action="append", required=True)
    ap.add_argument("--samples", type=int, default=30)
    ap.add_argument("--interval-s", type=float, default=20.0)
    args = ap.parse_args(argv)
    cfg = yaml.safe_load(open(CFG, encoding="utf-8"))
    ib = cfg.get("ibkr") or {}
    base = (ib.get("gateway_url") or "").rstrip("/")
    if not base:
        print("no ibkr.gateway_url in config/system.yaml")
        return 2
    import requests
    s = requests.Session()
    s.verify = bool(ib.get("verify_tls", False))
    s.headers["User-Agent"] = "adaptive-apex-quote-spread"
    try:
        rows = run(on=args.on, symbols=args.symbol, samples=args.samples,
                   interval_s=args.interval_s, session=s, base=base,
                   timeout=int(ib.get("timeout_s", 10)),
                   configured=dict(ib.get("symbol_to_conid") or {}))
    except PreviewRefused as exc:
        print(f"REFUSED: {exc}")
        return 1
    for r in rows:
        print(f"{r['symbol']:10s} median {r['median_spread_bps']} bps, p90 {r['p90_spread_bps']}, "
              f"two-sided {r['two_sided']}/{r['samples']}")
    print(f"{len(rows)} symbol(s) appended to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
