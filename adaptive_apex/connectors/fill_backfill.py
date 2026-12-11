"""Closing a coverage HOLE with a record the venue itself states — F80 / CL-280.

THE GAP THIS CLOSES
-------------------
`connectors/fill_capture.py` names a HOLE (R-F72-3) wherever a bounded-lookback
venue's OK runs are further apart than its reach: IBKR's
`/iserver/account/trades` answers *"up to a maximum of 7 days"*. Until this
module the hole was PERMANENT: no act in the estate could read the window
again, so once the IBKR gateway sat logged out for more than a week (it did,
2026-10-20 to 2026-11-04) the venue book read UNMEASURED on every later day and
the ruled L = 30% ladder could never again act on that venue.

WHAT CLOSES A HOLE (the differential, research/R-CL280-hole-backfill.md)
-----------------------------------------------------------------------
* A **Flex Activity statement** with its Trades section. It is account-wide
  (every instrument), it states its own period (`fromDate`, `toDate` on the
  `FlexStatement`), it reaches back up to a year, and it is served without the
  gateway login (a Flex token). A statement whose Trades section is present
  and empty is the VENUE's own word that the window held no execution — the
  "attested empty window" the fault named, attested by the venue, not by us.
* NOT the Portfolio Analyst `/pa/transactions` read: it takes one contract id
  per call (the v1 reference), so it cannot enumerate fills on an instrument
  nobody knew was traded, and a hole is exactly the window where we do not
  know. It could confirm, never close.
* NOT an operator's say-so. A typed "nothing traded" is grade C evidence for
  the one path that enforces a venue's capital limit.

THE RULES (each pinned in tests/test_f80_capture_hole_backfill.py)
------------------------------------------------------------------
* A statement is REFUSED, whole, by name (`StatementRefused`) when it cannot
  state its window honestly: another account; no Trades section (absence of
  the section is not a report of no trades — R4 clause c); a cancellation or
  exchange row (it amends an earlier execution, and pairing it is not built);
  an execution without `ibExecID`, time, side, quantity, price or currency.
* Only `levelOfDetail="EXECUTION"` rows are fills. ORDER rows aggregate them
  and CLOSED_LOT rows restate them; counting either would double the book.
* THE WINDOW a statement covers is its period, CLIPPED so it holds in every
  timezone the statement could be stamped in: a calendar day D in a zone at
  offset o spans [D 00:00 - o, D+1 00:00 - o]; over every civil offset in use,
  UTC-12 to UTC+14 (the IANA tz database's extremes, e.g. Etc/GMT+12 and
  Pacific/Kiritimati), a period [F, T] of whole days is common to all from
  F 00:00 - (-12h) to T+1 00:00 - (+14h): it covers [F 12:00Z, T 10:00Z]. The
  clip costs 12 to 14 hours at each end (a one-day statement covers no
  window, though its fills are still held) and makes the claim independent of
  the statement's timezone setting, which we cannot read from the XML.
* A FILL's instant does depend on that setting. It is converted from
  `STATEMENT_TZ` (America/New_York, chosen a priori: IBKR statements and Flex
  report trade times in New York time by default, grade B, see the research
  note) and held in the capture's own IBKR form, `YYYYMMDD-HH:MM:SS` UTC, side
  `B`/`S`, with the basis stated on the row (`time_basis`). A wrong zone moves
  a fill by hours, never across the window clip, and the book reads days.
* The fill's id is the statement's `ibExecID`, the same execution id the Web
  API serves as `execution_id`, so a fill the hourly capture already holds is
  never held twice (idempotent by (venue, fill_id), as the capture is).
* The BACKFILL RECORD (`fill_capture_backfills.jsonl`, beside the runs) is
  append-only, one row per statement read: the window, the statement's own
  period, the SHA-256 of the exact bytes read, where they came from, how many
  fills were read and newly held. The account number is never written: only
  a 12-hex SHA-256 prefix of it. The Flex token is never written anywhere,
  and an error from the service is reported by its code, its message with the
  token struck.
* `subtract` takes a venue's backfill windows off its holes. Coverage is still
  the capture's run record; a backfill never advances the watermark, it only
  answers the question the hole asked of a window already behind it.

DETERMINISM: no clock; `recorded_at` and `captured_on` are threaded. The HTTP
call and the sleep are injected.
"""
from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Mapping, Optional, Sequence
from zoneinfo import ZoneInfo

from adaptive_apex.connectors.venue_telemetry import VenueFill
from adaptive_apex.governance.locked_append import open_append

#: The backfill record's name, beside the run records.
BACKFILLS_NAME = "fill_capture_backfills.jsonl"
SOURCE_FLEX = "ibkr_flex"

#: The zone a Flex statement's trade times are read in (chosen a priori; see
#: the module docstring). Recorded on every held row as `time_basis`.
STATEMENT_TZ = "America/New_York"

#: A period's edges, clipped to hold under every civil UTC offset, -12 to +14.
DAY_START_CLIP = timedelta(hours=12)      # F 00:00 - (-12h)
DAY_END_CLIP = timedelta(hours=14)        # T+1 00:00 - (+14h)

FLEX_BASE = "https://ndcdyn.interactivebrokers.com/AccountManagement/FlexWebService"
#: IBKR: "Statement generation in progress. Please try again shortly."
FLEX_PENDING = "1019"


class StatementRefused(ValueError):
    """A statement that cannot state its window honestly — refused whole."""


class FlexError(RuntimeError):
    """The Flex Web Service answered with a failure (code and message only)."""


@dataclass(frozen=True)
class StatementRead:
    venue: str
    source: str
    account_hash: str
    statement_from: str          # the statement's own period, ISO days
    statement_to: str
    window_from: str             # the clipped UTC window it covers
    window_to: str
    when_generated: Optional[str]
    sha256: str
    fills: tuple
    quote_ccy: Mapping[str, str] = field(default_factory=dict)


# ------------------------------------------------------------------ parsing

def _digits(s: Optional[str]) -> str:
    return re.sub(r"\D", "", s or "")


def _day(s: Optional[str]) -> Optional[date]:
    d = _digits(s)
    if len(d) < 8:
        return None
    try:
        return date(int(d[:4]), int(d[4:6]), int(d[6:8]))
    except ValueError:
        return None


def _instant(s: Optional[str], tz: ZoneInfo) -> Optional[datetime]:
    d = _digits(s)
    if len(d) < 12:
        return None
    d = (d + "00")[:14] if len(d) == 12 else d[:14]
    try:
        local = datetime(int(d[:4]), int(d[4:6]), int(d[6:8]), int(d[8:10]),
                         int(d[10:12]), int(d[12:14]), tzinfo=tz)
    except ValueError:
        return None
    return local.astimezone(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _num(s) -> Optional[float]:
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


#: F79 / CL-1350 (2026-12-11, PROVISIONAL R-CL1350-1). The units a Flex
#: `tradePrice` may be in, per unit of the money the statement's cash fields
#: are in: the money itself (1.0) or its minor unit (100.0, pence on a GBP
#: line). R1: chosen a priori from `execution/cost_registry.
#: PRICE_UNITS_PER_LISTING_UNIT`, whose every measured value is one of these.
FLEX_PRICE_UNITS = (1.0, 100.0)
#: How near quantity x tradePrice / |proceeds| must sit to a unit to be read
#: as it. R1: chosen a priori: proceeds is stated to the cent, so a real
#: fill's ratio misses its unit by rounding only (0.013% on a GBP 76.81
#: trade); 1% admits that and refuses anything between the two units.
FLEX_UNIT_REL_TOL = 0.01
#: How near netCash must sit to proceeds + ibCommission + taxes, in money,
#: for proceeds to be read as stated in the commission's money. R1: chosen a
#: priori: three fields each stated to the cent, so at most 1.5 cents.
FLEX_CASH_ABS_TOL = 0.015


def flex_price_unit(t, qty: float, px: float) -> Optional[float]:
    """Units of `tradePrice` per unit of the money `ibCommission` is in, as the
    statement row ITSELF states it, or None (F79 / CL-1350).

    THE GAP: `parse_flex` built every fill on the VenueFill default unit 1.0,
    so an LSE line priced in pence was held and booked as pounds (100x), and
    its `fee_bps` read 100x too cheap. IBKR documents no Flex field naming the
    price unit and states `currency="GBP"` on pence-quoted lines (research
    R-CL1145 section 2); whether `tradePrice` is pence on Flex was never
    observed (no real statement on this machine). So the unit is DERIVED from
    the row, never assumed:

    1. `netCash` = `proceeds` + `ibCommission` + `taxes` (IBKR's own
       definition) must hold to the cent: then `proceeds` is in the money the
       commission is in;
    2. quantity x `tradePrice` / |`proceeds`| must sit within 1% of one of
       `FLEX_PRICE_UNITS`: that is the unit.

    Anything else is None: the fill is held with no unit, its `fee_bps` is
    None, and the venue book refuses it by name rather than price it. Also
    None: a `multiplier` other than 1 (notional here is quantity x price), or
    an `ibCommissionCurrency` other than the row's `currency`."""
    proceeds, net = _num(t.get("proceeds")), _num(t.get("netCash"))
    if not proceeds or net is None or not qty or not px:
        return None
    mult = _num(t.get("multiplier"))
    if mult is not None and mult != 1.0:
        return None
    ccy = str(t.get("currency", "") or "").upper()
    fee_ccy = str(t.get("ibCommissionCurrency", "") or "").upper()
    if fee_ccy and fee_ccy != ccy:
        return None
    comm = _num(t.get("ibCommission")) or 0.0
    tax = _num(t.get("taxes")) or 0.0
    if abs(net - (proceeds + comm + tax)) > FLEX_CASH_ABS_TOL:
        return None
    ratio = abs(qty * px / proceeds)
    for unit in FLEX_PRICE_UNITS:
        if abs(ratio / unit - 1.0) <= FLEX_UNIT_REL_TOL:
            return unit
    return None


def account_hash(account_id: str) -> str:
    return hashlib.sha256(str(account_id).encode("utf-8")).hexdigest()[:12]


def parse_flex(data: bytes, *, account_id: str, tz: str = STATEMENT_TZ) -> StatementRead:
    """One Flex Activity statement's executions and the window it covers.

    Raises `StatementRefused` naming the reason; never returns a partial read.
    """
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise StatementRefused("a Flex statement declares no DTD or entities; this one does")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise StatementRefused(f"not a Flex statement: XML does not parse ({exc})")
    stmts = root.findall(".//FlexStatement")
    if len(stmts) != 1:
        raise StatementRefused(f"expected one FlexStatement, found {len(stmts)}")
    st = stmts[0]
    if str(st.get("accountId", "")) != str(account_id):
        raise StatementRefused("the statement is for another account than the "
                               "configured IBKR account")
    f_day, t_day = _day(st.get("fromDate")), _day(st.get("toDate"))
    if f_day is None or t_day is None or t_day < f_day:
        raise StatementRefused("the statement does not state a readable period "
                               "(fromDate, toDate)")
    trades = st.find("Trades")
    if trades is None:
        raise StatementRefused("the statement has no Trades section: its absence "
                               "is not a report of no trades (add Trades, "
                               "Executions, to the Flex query)")
    zone = ZoneInfo(tz)
    fills, ccy = [], {}
    for t in trades.findall("Trade"):
        if str(t.get("levelOfDetail", "")).upper() != "EXECUTION":
            continue
        bs = str(t.get("buySell", "")).upper()
        fid = str(t.get("ibExecID", "") or "")
        if bs not in ("BUY", "SELL"):
            word = "cancellation" if "CA." in bs else "exchange or unknown"
            raise StatementRefused(f"an execution row is a {word} ({bs!r}, "
                                   f"ibExecID {fid or '?'}): it amends an earlier "
                                   "fill and pairing it is not built; cancel is refused")
        if not fid:
            raise StatementRefused("an execution row carries no ibExecID: it could "
                                   "not be de-duplicated against the capture")
        at = _instant(t.get("dateTime"), zone)
        qty, px = _num(t.get("quantity")), _num(t.get("tradePrice"))
        cur = str(t.get("currency", "") or "").upper()
        missing = [n for n, v in (("dateTime", at), ("quantity", qty),
                                  ("tradePrice", px), ("currency", cur or None))
                   if v is None]
        if missing:
            raise StatementRefused(f"execution {fid} carries no readable {missing}")
        q = abs(qty)
        comm = _num(t.get("ibCommission"))
        fills.append(VenueFill(
            venue="ibkr", fill_id=fid, symbol=str(t.get("symbol", "")),
            side="B" if bs == "BUY" else "S",
            executed_at=at.strftime("%Y%m%d-%H:%M:%S"),
            quantity=q, price=px, notional=q * px,
            fee=abs(comm) if comm is not None else None,
            client_order_ref=(str(t.get("orderReference"))
                              if t.get("orderReference") else None),
            # F79 / CL-1350: the unit the row itself states, never the default
            price_units_per_money_unit=flex_price_unit(t, q, px)))
        ccy[fid] = cur
    w_from = datetime(f_day.year, f_day.month, f_day.day, tzinfo=timezone.utc) + DAY_START_CLIP
    nxt = t_day + timedelta(days=1)
    w_to = datetime(nxt.year, nxt.month, nxt.day, tzinfo=timezone.utc) - DAY_END_CLIP
    return StatementRead(
        venue="ibkr", source=SOURCE_FLEX, account_hash=account_hash(account_id),
        statement_from=f_day.isoformat(), statement_to=t_day.isoformat(),
        window_from=_iso(w_from), window_to=_iso(w_to),
        when_generated=st.get("whenGenerated"),
        sha256=hashlib.sha256(data).hexdigest(), fills=tuple(fills), quote_ccy=ccy)


# ------------------------------------------------------------------ records

def backfills_path(runs_path) -> Path:
    return Path(runs_path).with_name(BACKFILLS_NAME)


def backfill_row(read: StatementRead, *, recorded_at: str, origin: str,
                 n_held_new: int) -> dict:
    """The record of one statement read. `origin` names where the bytes came
    from (`flex_web_service:<query id>` or `file:<name>`), never a token."""
    return {"venue": read.venue, "source": read.source,
            "window_from": read.window_from, "window_to": read.window_to,
            "statement_from": read.statement_from, "statement_to": read.statement_to,
            "when_generated": read.when_generated, "account_hash": read.account_hash,
            "sha256": read.sha256, "origin": origin, "n_read": len(read.fills),
            "n_held_new": int(n_held_new), "recorded_at": recorded_at,
            "time_basis": STATEMENT_TZ}


def append_backfill(path, row: Mapping) -> bool:
    """Append `row` unless a row with the same bytes (sha256) is already on
    record. Returns True when written."""
    from adaptive_apex.connectors.fill_capture import read_rows
    from adaptive_apex.governance.live_root import stamp_row
    p = Path(path)
    if any(r.get("sha256") == row.get("sha256") for r in read_rows(p)):
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(stamp_row(dict(row)), ensure_ascii=False) + "\n")
        fh.flush()
    return True


def hold(holding_path, read: StatementRead, *, captured_on: str) -> int:
    """The statement's fills into the capture's HOLDING file, through the
    capture's own writer, carrying the currency and the source."""
    from adaptive_apex.connectors.venue_telemetry import hold_unattributed
    extra = {f.fill_id: {"quote_ccy": read.quote_ccy.get(f.fill_id),
                         "source": f"{read.source}:{read.sha256[:12]}",
                         "time_basis": STATEMENT_TZ}
             for f in read.fills}
    return hold_unattributed(holding_path, read.fills, captured_on=captured_on,
                             extra=extra)


# ----------------------------------------------------------------- coverage

def subtract(venue: str, holes: Sequence[tuple], backfills: Sequence[Mapping]) -> tuple:
    """`holes` less every window a backfill of `venue` covers. ISO-Z strings
    of one fixed form compare as instants."""
    wins = sorted((str(b["window_from"]), str(b["window_to"])) for b in backfills
                  if str(b.get("venue", "")).lower() == venue
                  and b.get("window_from") and b.get("window_to")
                  and str(b["window_from"]) < str(b["window_to"]))
    out = []
    for a, b in holes:
        parts = [(a, b)]
        for wa, wb in wins:
            nxt = []
            for pa, pb in parts:
                if wb <= pa or wa >= pb:
                    nxt.append((pa, pb))
                    continue
                if wa > pa:
                    nxt.append((pa, wa))
                if wb < pb:
                    nxt.append((wb, pb))
            parts = nxt
        out.extend(parts)
    return tuple(out)


# ------------------------------------------------------------------ fetching

def _resp(text: str) -> ET.Element:
    try:
        return ET.fromstring(text)
    except ET.ParseError:
        return ET.Element("unparsed")


def _fail(el: ET.Element, token: str) -> FlexError:
    code = (el.findtext("ErrorCode") or "?").strip()
    msg = (el.findtext("ErrorMessage") or "").replace(token, "<token>").strip()
    return FlexError(f"Flex Web Service error {code}: {msg}")


def fetch_flex(token: str, query_id: str, *, http: Optional[Callable] = None,
               sleep: Callable[[float], None] = None, tries: int = 10,
               wait_s: float = 6.0, base: str = FLEX_BASE) -> bytes:
    """The statement's bytes for `query_id`, by IBKR's two calls: SendRequest
    (token, query, v=3) for a reference code, then GetStatement until it is
    no longer 1019 (generation in progress). IBKR paces a token at 1 request
    a second and 10 a minute; `wait_s` = 6 keeps a full run of `tries` under
    that. The token goes only into the request; no return value, error or
    record carries it."""
    if http is None:
        import requests

        def http(url, params, timeout):
            return requests.get(url, params=params, timeout=timeout)
    if sleep is None:
        import time
        sleep = time.sleep
    r = http(f"{base}/SendRequest", {"t": token, "q": query_id, "v": "3"}, 60)
    el = _resp(r.text)
    if (el.findtext("Status") or "").strip() != "Success":
        raise _fail(el, token)
    ref = (el.findtext("ReferenceCode") or "").strip()
    for _ in range(tries):
        sleep(wait_s)
        r = http(f"{base}/GetStatement", {"t": token, "q": ref, "v": "3"}, 120)
        if not r.text.lstrip().startswith("<FlexStatementResponse"):
            return r.content
        el = _resp(r.text)
        if (el.findtext("ErrorCode") or "").strip() != FLEX_PENDING:
            raise _fail(el, token)
    raise FlexError(f"Flex Web Service error {FLEX_PENDING}: statement still "
                    f"generating after {tries} tries")
