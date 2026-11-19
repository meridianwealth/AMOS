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


#: What IBKR calls each of our asset classes. **DECLARED, never guessed:** a class
#: with no entry refuses rather than falling back to STK, which is what produced
#: the 2026-09-27 crash. `crypto` is absent deliberately — Kraken is the spot route
#: for crypto under §8 and IBKR is not, so asking IBKR for a crypto conid is a
#: question the estate should not be asking.
SEC_TYPE_BY_CLASS = {
    "equity": "STK",
    "fx": "CASH",          # verified 2026-09-27: CHF/ZAR is conid 208558349,
                           # IDEALPRO, secType CASH — an authenticated read
    # ~~"commodity": "STK",    # our .COMM names are ETCs, which IBKR lists as stocks~~
    # F90 / CL-352 (2026-10-20): the premise is false since CL-301 classed the
    # universe's spot metals (XAUUSD / XAGUSD / XPTUSD / XPDUSD.FOREX)
    # `commodity`; the ETC names (SGLN, PHAU ...) are classed `equity` and keep
    # STK by that route. Searched as STK, spot gold resolved to an unrelated OTC
    # stock (conid 58430358) on the authenticated gateway. IBKR lists spot
    # London metals as secType CMDTY.
    "commodity": "CMDTY",
}

#: F90 / CL-352: the secTypes the gateway's `secdef/search` can answer. IBKR's
#: own OpenAPI spec (IB REST API 2.41.0, `POST /iserver/secdef/search`) enumerates
#: `STK`, `IND` and `BOND`; `CASH` is undocumented but MEASURED to work on the
#: authenticated gateway (CHF.ZAR, 2026-09-29). A secType outside this set has
#: NO search route: it resolves only from `ibkr.symbol_to_conid`, written from an
#: authenticated read, and that conid is checked against the contract's own
#: definition before it is used.
SEARCHABLE_SEC_TYPES = ("STK", "CASH")


def sec_type_for(symbol: str) -> Tuple[str, str]:
    """IBKR's `secType` for one of our symbols, with the basis.

    Asks `testing/asset_access.asset_class_of`, which `G13` made the authority —
    the registered schedule's own declared class first, the vendor suffix only as
    a fallback. A second suffix map here would be the duplication `G13` removed.
    """
    from adaptive_apex.testing.asset_access import asset_class_of
    cls = asset_class_of(symbol)
    if cls is None:
        raise PreviewRefused(
            f"{symbol}: no asset class resolves for it, so no secType can be "
            "chosen. A previous version defaulted to STK, which is how an fx "
            "cross came to be searched as a stock (2026-09-27).")
    if cls not in SEC_TYPE_BY_CLASS:
        raise PreviewRefused(
            f"{symbol}: asset class {cls!r} declares no IBKR secType. Declaring "
            f"one is a deliberate act; defaulting to STK is the defect.")
    return SEC_TYPE_BY_CLASS[cls], f"asset_class_of -> {cls}"


def available_cash_pairs(session, base_url: str, currency: str,
                         timeout: int) -> set:
    """Every quote currency `currency` has an IDEALPRO CASH pair against.

    **This is how an fx absence is PROVEN.** `secdef/search` answering
    "No symbol found" is the venue declining a query; `secdef/info` on the base
    contract enumerates what exists. Measured on the authenticated gateway,
    2026-09-29: CHF quotes against 11 currencies including ZAR and NOT SGD; MXN
    against JPY alone; ZAR against JPY alone; SGD against CNH, HKD and JPY.
    """
    r = session.post(f"{base_url}/v1/api/iserver/secdef/search",
                     json={"symbol": currency, "secType": "CASH"},
                     timeout=timeout)
    r.raise_for_status()
    rows = r.json()
    if not isinstance(rows, list):
        raise PreviewRefused(
            f"{currency}: the CASH search for the base returned "
            f"{type(rows).__name__}, so the pairs cannot be enumerated")
    conid = next((x.get("conid") for x in rows
                  if "IDEALPRO" in str(x.get("companyHeader", "")).upper()), None)
    if conid is None:
        raise PreviewRefused(
            f"{currency}: no IDEALPRO base contract in the CASH search, so there "
            f"is nothing to enumerate pairs from")
    info = session.get(f"{base_url}/v1/api/iserver/secdef/info",
                       params={"conid": str(conid), "secType": "CASH"},
                       timeout=timeout)
    info.raise_for_status()
    detail = info.json()
    if not isinstance(detail, list):
        raise PreviewRefused(
            f"{currency}: secdef/info returned {type(detail).__name__}, so the "
            f"pairs cannot be enumerated")
    return {str(x.get("currency")).upper() for x in detail if x.get("currency")}


def resolve_conid(session, base: str, symbol: str, timeout: int,
                  configured: Dict[str, str]) -> Tuple[str, str]:
    bare = symbol.split(".")[0]
    sec_type, basis = sec_type_for(symbol)
    if bare in configured:
        if sec_type not in SEARCHABLE_SEC_TYPES:
            _verify_registered_conid(session, base, symbol, bare, sec_type,
                                     str(configured[bare]), timeout)
        return str(configured[bare]), "config symbol_to_conid"
    if sec_type not in SEARCHABLE_SEC_TYPES:
        raise PreviewRefused(
            f"{symbol}: secType {sec_type} ({basis}) has no documented secdef "
            f"search (IBKR OpenAPI 2.41.0 lists STK, IND, BOND; CASH measured), "
            f"so it is never searched: register its conid in "
            f"ibkr.symbol_to_conid from an authenticated read. Searched as a "
            f"stock, spot gold resolved to an unrelated OTC stock (CL-352)")
    # **A CASH PAIR IS SEARCHED IN ITS DOTTED FORM.** Measured against the live
    # gateway on 2026-09-29: `{"symbol": "CHF.ZAR", "secType": "CASH"}` returns the
    # cross, conid 208558349.
    #
    # The first version of this fix searched the BASE currency and matched the
    # quote currency out of the rows. **The quote currency is not in that response
    # at all** — a CASH search for `CHF` returns the Swiss-franc base contract
    # (`description: "IDEALPRO"`) plus two unrelated equities that happen to be
    # ticker CHF. So the matcher could never have worked; it passed only against my
    # own stub, written to the shape I had assumed. Its REFUSAL is what saved it
    # from pricing the base contract as the cross.
    query = f"{bare[:3]}.{bare[3:]}" if sec_type == "CASH" and len(bare) == 6 \
        else bare

    r = session.post(f"{base}/v1/api/iserver/secdef/search",
                     json={"symbol": query, "secType": sec_type},
                     timeout=timeout)
    r.raise_for_status()
    payload = r.json()

    # **THE SHAPE IS CHECKED BEFORE IT IS INDEXED.** `payload or []` guards an
    # empty body and nothing guarded a dict, so the venue's own error object
    # surfaced as `KeyError: 0` naming neither the venue, the symbol nor the
    # response (2026-09-27, `CHFZAR.FOREX`).
    if isinstance(payload, dict):
        detail = (payload.get("error") or payload.get("message")
                  or payload.get("statusCode") or payload)
        extra = ""
        if sec_type == "CASH" and len(bare) == 6:
            # **AN ABSENCE CLAIM GETS A POSITIVE SEARCH**, which is the estate's
            # own rule and not politeness: "No symbol found" is the venue declining
            # a query, and reading it as "the pair does not exist" is an inference.
            # `available_cash_pairs` enumerates what the base DOES quote against,
            # so the refusal carries the list rather than the guess.
            try:
                pairs = available_cash_pairs(session, base, bare[:3], timeout)
                extra = (f" The base {bare[:3]} quotes against "
                         f"{len(pairs)} currencies and {bare[3:]} is "
                         f"{'AMONG' if bare[3:] in pairs else 'NOT among'} them: "
                         f"{', '.join(sorted(pairs))}.")
            except Exception as exc:                        # pragma: no cover
                extra = f" (enumeration also failed: {str(exc)[:80]})"
        raise PreviewRefused(
            f"{symbol}: secdef search returned an OBJECT, not a list of "
            f"contracts — the venue declined the query rather than answering it. "
            f"secType {sec_type} ({basis}), symbol {query!r}. Response: "
            f"{str(detail)[:200]}.{extra}")
    if not isinstance(payload, list):
        raise PreviewRefused(
            f"{symbol}: secdef search returned {type(payload).__name__}, which is "
            f"neither a list of contracts nor an error object. Nothing is guessed "
            f"from it.")
    rows = payload
    if not rows:
        raise PreviewRefused(
            f"{symbol}: secdef search returned nothing for secType {sec_type} "
            f"({basis}), symbol {query!r}")

    if sec_type == "CASH" and len(bare) == 6:
        # The dotted search returns the cross itself, so the check is that the row
        # IS the cross — not that some row can be matched to it. A row whose symbol
        # is not the pair asked for would be a different contract, and substituting
        # it would price a different cross.
        want = query.upper()
        rows = [x for x in rows if str(x.get("symbol", "")).upper() == want]
        if not rows:
            raise PreviewRefused(
                f"{symbol}: the dotted CASH search for {query!r} returned rows, "
                f"but none whose symbol IS {query!r}. The cross is NOT substituted "
                f"by a near match — that would price a different pair.")

    # F90 / CL-352: THE ROW MUST BE THE CONTRACT ASKED FOR. The search returns
    # near matches (an OTC stock named like a metal, a share class, a different
    # listing); taking the first row priced whatever came back. A row is used
    # only when its own `symbol` is the one asked for and its own `sections`
    # carry the secType asked for (both properties of the documented
    # secdefSearchResponse); otherwise the near matches are named and refused.
    if not (sec_type == "CASH" and len(bare) == 6):
        want = bare.upper()
        named = [x for x in rows if str(x.get("symbol", "")).upper() == want
                 and any(str(sec.get("secType", "")).upper() == sec_type
                         for sec in (x.get("sections") or []))]
        if not named:
            seen = [(x.get("symbol"), x.get("conid"),
                     [sec.get("secType") for sec in (x.get("sections") or [])])
                    for x in rows[:5]]
            raise PreviewRefused(
                f"{symbol}: the secdef search for {query!r} returned no row whose "
                f"own symbol is {want!r} with a {sec_type} section; rows seen "
                f"{seen}. A near match is a different contract and is never "
                f"priced (CL-352)")
        rows = named

    first = rows[0]
    conid = first.get("conid") or first.get("conId")
    if not conid:
        raise PreviewRefused(f"{symbol}: search row carries no conid: {first}")
    label = (first.get("description") or first.get("companyName") or "?")
    return str(conid), f"secdef search {sec_type} ({label})"


def _verify_registered_conid(session, base: str, symbol: str, bare: str,
                             sec_type: str, conid: str, timeout: int) -> None:
    """F90 / CL-352: a REGISTERED conid for a secType with no search route is
    checked against the contract's own definition (`GET /iserver/contract/
    {conid}/info`: `instrument_type`, `symbol`) before anything is priced, so a
    mistyped or stale conid is refused by name rather than priced."""
    r = session.get(f"{base}/v1/api/iserver/contract/{conid}/info", timeout=timeout)
    r.raise_for_status()
    info = r.json() if isinstance(r.json(), dict) else {}
    got_type = str(info.get("instrument_type") or "").upper()
    got_sym = str(info.get("symbol") or "").upper()
    if got_type != sec_type or got_sym != bare.upper():
        raise PreviewRefused(
            f"{symbol}: registered conid {conid} is instrument_type {got_type!r}, "
            f"symbol {got_sym!r}, not {sec_type} {bare.upper()!r}: a registered "
            f"conid that is not the contract asked for is refused, never priced "
            f"(CL-352)")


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



#: `Y08 CP-PREVIEW-UNITS` (2026-10-01, addendum 473). What the venue says it
#: actually priced. IBKR returns `amount.amount` as e.g.
#: "10.03 GBP (0.1222 Shares)" — the notional in the CONTRACT's currency, which
#: is not necessarily the one the caller asked in.
_ORDERED_AMOUNT = re.compile(
    r"^\s*([0-9][0-9,]*\.?[0-9]*)\s+([A-Z]{3})\b")


def parse_ordered_amount(response: Dict[str, Any]) -> Tuple[Optional[float],
                                                            Optional[str]]:
    """`(amount, currency)` the venue says it priced, or `(None, None)`.

    The request asks for a notional in one currency and the venue sizes in the
    contract's. Reading it back is the only way to know what was ordered
    without an FX rate and a minor-unit guess, and the venue states it plainly.
    """
    amount = (response or {}).get("amount") or {}
    text = str(amount.get("amount") or "")
    m = _ORDERED_AMOUNT.match(text)
    if not m:
        return None, None
    try:
        return float(m.group(1).replace(",", "")), m.group(2)
    except ValueError:
        return None, None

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
            # `Y08 CP-PREVIEW-UNITS` (2026-10-01, addendum 473): size is in the
            # CONTRACT's currency and quote unit, which is not necessarily the
            # one the caller asked in — a requested USD 1,000 on ISUS (GBP,
            # quoted in pence) was priced by the venue as "10.03 GBP". So the
            # bps is computed against what was ORDERED, and is withheld with a
            # reason when the currencies differ rather than printed wrong.
            ordered, ordered_ccy = parse_ordered_amount(got["response"])
            bps, bps_absent = None, None
            if comm is None:
                bps_absent = "no commission in the response"
            elif ordered is None:
                bps_absent = ("the response did not state the amount it priced, "
                              "so the true notional is unknown")
            elif ordered_ccy != "USD":
                bps_absent = (f"the venue priced {ordered:,.2f} {ordered_ccy} "
                              f"while the commission is USD; no rate is "
                              f"applied here, so no bps is claimed")
            else:
                bps = comm / ordered * 1e4
            row = {"run_on": on, "symbol": symbol, "conid": conid, "conid_source": how,
                   "side": side, "notional_usd": notional, "last_price": px,
                   "quantity": qty, "commission_usd": comm,
                   "ordered_amount": ordered, "ordered_currency": ordered_ccy,
                   "commission_bps": bps,
                   "commission_bps_absent": bps_absent,
                   "commission_found_at": where, "request": got["request"],
                   "raw_response": got["response"],
                   "basis": "IBKR Client Portal API order preview (whatif): the broker's "
                            "own estimate; no order placed. **commission_bps is "
                            "against the amount the VENUE says it priced "
                            "(`ordered_amount`), never the requested notional** — "
                            "the two differ whenever the contract's currency or "
                            "quote unit differs from the request, and the bps is "
                            "withheld with a stated reason rather than printed "
                            "wrong (Y08, addendum 473)"}
            rows.append(row)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(out_path, "a", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
            fh.flush()  # F98 / CL-336: one write call per record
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
              f"commission {r['commission_usd']} USD "
              + (f"({r['commission_bps']:.4g} bps) "
                 if r.get('commission_bps') is not None
                 else f"[no bps: {r['commission_bps_absent']}] ")
              + f"via {r['commission_found_at']}"
              + (f" | venue priced {r['ordered_amount']:,.2f} "
                 f"{r['ordered_currency']}"
                 if r.get('ordered_amount') is not None else ""))
    print(f"{len(rows)} preview(s) appended to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
