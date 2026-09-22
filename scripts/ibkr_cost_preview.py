"""The broker's own commission estimate for a hypothetical order, WITHOUT
placing one — IBKR Client Portal API order preview ("what-if"). Research
act of 2026-09-22 (ledger addendum 326): this is what practitioners use
before a sample trade, and it is the only per-order source that is the
broker's own arithmetic rather than a published page.

WHAT IT DOES: for each (symbol, notional) it resolves the contract id
(the configured `symbol_to_conid` first, else the gateway's secdef
search, recorded), reads the last price from a snapshot, sizes a
fractional-share MARKET order at the notional, and POSTs it to
    /v1/api/iserver/account/{accountId}/orders/whatif
which returns the estimated commission and margin impact and places
NOTHING. Every response is appended RAW to data/health/ibkr_cost_
previews.jsonl beside the request, the parsed commission (as reported and
in bps of notional) and the run's date — so the cost registry's
published figures can be replaced by the broker's own, per size.

WHAT IT REFUSES: an unauthenticated session (the operator's login, never
assumed — the ibkr_probe_prepare.py posture); an account list that is
not exactly one; a symbol the search cannot resolve; a notional of zero.
It never calls the live orders endpoint. The endpoint's response SHAPE
is as documented for the Client Portal API as read on 2026-09-22
(`amount.commission`, `amount.amount`, `amount.total`, `equity`,
`initial`, `maintenance`, `warn`); the parser is defensive and the raw
JSON is the record whatever the shape turns out to be.

Usage:
  python scripts/ibkr_cost_preview.py --on 2026-09-23 --symbol AMD.US:33 --symbol AMD.US:1000 --symbol CHRW.US:33
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

import yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

CFG = os.path.join(REPO, "config", "system.yaml")
OUT = os.path.join(REPO, "data", "health", "ibkr_cost_previews.jsonl")


class PreviewRefused(Exception):
    pass


def _num(v: Any) -> Optional[float]:
    """'USD 0.35', '0.33', '0.33..0.35' (a range: take the upper) -> float."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace(",", "")
    nums = re.findall(r"-?\d+(?:\.\d+)?", s)
    if not nums:
        return None
    return max(float(x) for x in nums)


def parse_commission(resp: Dict[str, Any]) -> Tuple[Optional[float], str]:
    """The commission the broker reports, USD, and where it was found."""
    amt = resp.get("amount") if isinstance(resp, dict) else None
    if isinstance(amt, dict):
        for key in ("commission", "Commission"):
            if key in amt:
                return _num(amt[key]), f"amount.{key}"
    for key in ("commission", "Commission", "comm"):
        if isinstance(resp, dict) and key in resp:
            return _num(resp[key]), key
    return None, "not found in response"


def resolve_conid(session, base: str, symbol: str, timeout: int,
                  configured: Dict[str, str]) -> Tuple[str, str]:
    bare = symbol.split(".")[0]
    if bare in configured:
        return str(configured[bare]), "config symbol_to_conid"
    r = session.post(f"{base}/v1/api/iserver/secdef/search",
                     json={"symbol": bare, "secType": "STK"}, timeout=timeout)
    r.raise_for_status()
    rows = r.json() or []
    if not rows:
        raise PreviewRefused(f"{symbol}: secdef search returned nothing")
    first = rows[0]
    conid = first.get("conid") or first.get("conId")
    if not conid:
        raise PreviewRefused(f"{symbol}: search row carries no conid: {first}")
    return str(conid), f"secdef search ({first.get('description') or first.get('companyName') or '?'})"


def last_price(session, base: str, conid: str, timeout: int) -> Optional[float]:
    r = session.get(f"{base}/v1/api/iserver/marketdata/snapshot",
                    params={"conids": conid, "fields": "31,84,86"}, timeout=timeout)
    r.raise_for_status()
    rows = r.json() or []
    if not rows:
        return None
    row = rows[0]
    for f in ("31", "84", "86"):
        v = _num(row.get(f))
        if v and v > 0:
            return v
    return None


def preview(session, base: str, account: str, conid: str, side: str,
            quantity: float, timeout: int) -> Dict[str, Any]:
    body = {"orders": [{"conid": int(conid), "orderType": "MKT", "side": side,
                        "quantity": quantity, "tif": "DAY"}]}
    r = session.post(f"{base}/v1/api/iserver/account/{account}/orders/whatif",
                     json=body, timeout=timeout)
    r.raise_for_status()
    return {"request": body, "response": r.json()}


def run(*, on: str, specs: List[Tuple[str, float]], session, base: str,
        timeout: int, configured: Dict[str, str], out_path: str = OUT) -> List[dict]:
    r = session.post(f"{base}/v1/api/iserver/auth/status", timeout=timeout)
    if r.status_code != 200 or not (r.json() or {}).get("authenticated"):
        raise PreviewRefused(f"session NOT authenticated (http {r.status_code}); "
                             f"log in at {base} first. Nothing written.")
    r = session.get(f"{base}/v1/api/iserver/accounts", timeout=timeout)
    r.raise_for_status()
    accts = (r.json() or {}).get("accounts") or []
    if len(accts) != 1:
        raise PreviewRefused(f"expected exactly one account, got {accts!r}")
    account = accts[0]
    rows = []
    for symbol, notional in specs:
        if notional <= 0:
            raise PreviewRefused(f"{symbol}: notional must be positive")
        conid, how = resolve_conid(session, base, symbol, timeout, configured)
        px = last_price(session, base, conid, timeout)
        if not px:
            raise PreviewRefused(f"{symbol}: no last price in the snapshot; cannot size")
        qty = round(notional / px, 4)
        for side in ("BUY", "SELL"):
            got = preview(session, base, account, conid, side, qty, timeout)
            comm, where = parse_commission(got["response"])
            row = {"run_on": on, "symbol": symbol, "conid": conid, "conid_source": how,
                   "side": side, "notional_usd": notional, "last_price": px,
                   "quantity": qty, "commission_usd": comm,
                   "commission_bps": (comm / notional * 1e4 if comm is not None else None),
                   "commission_found_at": where, "request": got["request"],
                   "raw_response": got["response"],
                   "basis": "IBKR Client Portal API order preview (whatif): the broker's "
                            "own estimate; no order placed"}
            rows.append(row)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "a", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", required=True)
    ap.add_argument("--symbol", action="append", required=True,
                    help="SYMBOL:NOTIONAL_USD, e.g. AMD.US:33 (repeatable)")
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
    s.headers["User-Agent"] = "adaptive-apex-cost-preview"
    specs = []
    for item in args.symbol:
        sym, _, notional = item.partition(":")
        specs.append((sym, float(notional or 0)))
    try:
        rows = run(on=args.on, specs=specs, session=s, base=base,
                   timeout=int(ib.get("timeout_s", 10)),
                   configured=dict(ib.get("symbol_to_conid") or {}))
    except PreviewRefused as exc:
        print(f"REFUSED: {exc}")
        return 1
    for r in rows:
        print(f"{r['symbol']:10s} {r['side']:4s} USD {r['notional_usd']:>9.2f} qty {r['quantity']:>9.4f} "
              f"commission {r['commission_usd']} USD ({r['commission_bps']} bps) via {r['commission_found_at']}")
    print(f"{len(rows)} preview(s) appended to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
