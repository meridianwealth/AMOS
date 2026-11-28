"""Certified-fund holdings as RECORDS — build-order item 8, leg 1
(addendum 306). The screen's certified-index leg is fed by a fetched,
verification-dated holdings file, never by memory.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `compliance/equity_screen.py`
says of its own second leg: membership "is asserted from the assistant's
knowledge (snapshot through early 2026), grade B/C and dated". The only
holdings files on disk were three hand-verified TOP-25 stubs (439-729
bytes). `scripts/fetch_catalogues.py` recorded that certified holdings
pages "have no stable machine endpoint on this subscription". Measured on
2026-09-18: SP Funds publishes a FULL daily holdings CSV per fund
(`TidalFG_Holdings_<FUND>.csv`, 220 rows for SPUS, 380 for SPWO), and
**24 of the 60 PASS rows in the screen's table are not in that day's SPUS
file** — 4 asserted as "S&P 500 Shariah member" that the S&P 500 Shariah
fund does not hold, 20 asserted as DJIM members that no fetched file can
confirm. What the estate did in its absence: passed names on a memory of
an index, and could not tell a stale memory from a current one.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE
==============================================
`membership_drift` — the measurement above, as a function, so the
discovery report and the health checker can print it nightly: how many
asserted memberships are CONFIRMED by a fetched file, CONTRADICTED by
the fund that should hold them, or UNVERIFIABLE because no fetched board
covers the claim. The item's step 4 (a name in no fetched holdings file is
NOT a member) is the CHECK; it is not changed in this act — it needs the
other boards' files first, or every DJIM claim would flip on one S&P
fund's absence, which would be a false demotion (R3: build the gap, not
the check).

ROUTING. SP Funds writes non-US listings Bloomberg-style ("005930 KS").
`to_route_prefix` maps the Bloomberg exchange code onto the discovery
reader's own `EXCHANGE_ROUTES` prefixes for the ruled exchanges only; an
unmapped code is stored VISIBLY as-is and the reader names it unrouted —
never guessed into a `.US` symbol (addendum 236's rule, kept).

R1 — BASES. Holdings: fund-published CSV, fetched with its date stamped
on every row (grade B: published by the issuer, via the issuer's own
site). Board attribution per fund is a-priori from the fund's
prospectus index: SPUS tracks S&P 500 Shariah; SPWO tracks S&P Developed
ex-US Shariah; both screened by S&P's Shariah board (Ratings Intelligence).

DETERMINISM: pure functions over text; no clock (the file's own date is
the date); no network here — fetching is `scripts/fetch_certified_
holdings.py`, an EDGE script, and consumers read the snapshots.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

#: Bloomberg exchange code -> the discovery reader's route prefix
#: (`catalogue_discovery.EXCHANGE_ROUTES` keys). Ruled exchanges only.
BLOOMBERG_TO_PREFIX: Mapping[str, str] = {
    "LN": "LON", "NA": "AMS", "SW": "SWX", "JP": "TYO", "JT": "TYO",
    "KS": "KRX", "CN": "TSX", "AU": "ASX", "DC": "CPH", "HK": "HKG",
    "SP": "SGX", "GY": "ETR", "GR": "ETR", "FP": "EPA",
}

#: Cash and non-security lines a holdings file carries.
NON_SECURITY = {"CASH", "CASH&OTHER", "CASH & OTHER", "USD", "OTHER"}


class HoldingsMisuse(Exception):
    """A holdings file that cannot be read as one is refused, never
    partially trusted."""


@dataclass(frozen=True)
class Holding:
    ticker_raw: str            #: as published ("NVDA", "005930 KS")
    ticker_routed: str         #: "NVDA" or "KRX:005930" or raw if unmapped
    name: str
    cusip: str
    weight_pct: Optional[float]
    as_of: str                 #: ISO date from the file's own Date column


@dataclass(frozen=True)
class HoldingsSnapshot:
    fund: str
    board: str
    as_of: str
    holdings: Tuple[Holding, ...]

    @property
    def tickers(self) -> Tuple[str, ...]:
        return tuple(h.ticker_routed for h in self.holdings)


def to_route_prefix(ticker_raw: str) -> str:
    """'005930 KS' -> 'KRX:005930'; 'NVDA' -> 'NVDA'; '2454 TT' -> '2454 TT'
    (Taiwan is not a ruled exchange: stored visibly, waits named)."""
    t = ticker_raw.strip()
    if " " not in t:
        return t
    local, _, code = t.rpartition(" ")
    prefix = BLOOMBERG_TO_PREFIX.get(code.strip().upper())
    if prefix is None:
        return t
    return f"{prefix}:{local.strip()}"


def _iso(us_date: str) -> str:
    """'09/18/2026' -> '2026-09-18'. Refuses anything else."""
    parts = us_date.strip().split("/")
    if len(parts) != 3 or len(parts[2]) != 4:
        raise HoldingsMisuse(f"unreadable holdings date {us_date!r}")
    m, d, y = parts
    return f"{y}-{int(m):02d}-{int(d):02d}"


def parse_sp_funds_csv(text: str, *, fund: str, board: str
                       ) -> HoldingsSnapshot:
    """The SP Funds / Tidal holdings CSV: Date, Account, StockTicker,
    CUSIP, SecurityName, Shares, Price, MarketValue, Weightings, ...

    Every security row must carry the SAME date, and the Account column
    must name the fund asked for — a file for the wrong fund, or a mixed
    file, is refused rather than read as a snapshot of something."""
    rows = list(csv.DictReader(io.StringIO(text.lstrip("﻿"))))
    need = {"Date", "Account", "StockTicker", "SecurityName", "Weightings"}
    if not rows or not need.issubset(rows[0].keys()):
        raise HoldingsMisuse(
            f"{fund}: not an SP Funds holdings file (columns "
            f"{sorted(rows[0].keys()) if rows else 'none'})")
    dates = set()
    out: List[Holding] = []
    for r in rows:
        acct = (r.get("Account") or "").strip().upper()
        if acct and acct != fund.upper():
            raise HoldingsMisuse(
                f"{fund}: file names account {acct!r} — wrong fund")
        t = (r.get("StockTicker") or "").strip()
        if not t or t.upper().replace(" ", "") in {
                s.replace(" ", "") for s in NON_SECURITY}:
            continue
        as_of = _iso(r["Date"])
        dates.add(as_of)
        w = (r.get("Weightings") or "").strip().rstrip("%")
        try:
            weight = float(w) if w else None
        except ValueError:
            weight = None
        out.append(Holding(
            ticker_raw=t, ticker_routed=to_route_prefix(t),
            name=(r.get("SecurityName") or "").strip(),
            cusip=(r.get("CUSIP") or "").strip(),
            weight_pct=weight, as_of=as_of))
    if not out:
        raise HoldingsMisuse(f"{fund}: no security rows")
    if len(dates) != 1:
        raise HoldingsMisuse(
            f"{fund}: rows carry {len(dates)} distinct dates {sorted(dates)}"
            " — a snapshot is one day")
    return HoldingsSnapshot(fund=fund, board=board, as_of=dates.pop(),
                            holdings=tuple(out))


def to_catalogue_snapshot(snap: HoldingsSnapshot, *, fetched_on: str,
                          source_url: str) -> dict:
    """The dict `catalogue_discovery.discover` reads (board, source,
    verified_on, tickers) plus the full holdings rows beside it, so a
    reader can see the weight and the CUSIP behind every ticker."""
    return {
        "board": snap.board,
        "fund": snap.fund,
        "source": (f"{snap.fund} full daily holdings, fund-published CSV "
                   f"({source_url}); holdings dated {snap.as_of}; fetched "
                   f"{fetched_on}; {len(snap.holdings)} securities "
                   "(grade B: issuer-published)"),
        "verified_on": snap.as_of,
        "fetched_on": fetched_on,
        "tickers": list(snap.tickers),
        "holdings": [{"ticker": h.ticker_raw, "routed": h.ticker_routed,
                      "name": h.name, "cusip": h.cusip,
                      "weight_pct": h.weight_pct} for h in snap.holdings],
    }


# ------------------------------------------------ the measurement (the why)

def membership_drift(asserted: Iterable[Tuple[str, str]],
                     snapshots: Sequence[Mapping],
                     *, board_claims: Mapping[str, Sequence[str]]
                     ) -> dict:
    """How the screen's asserted memberships stand against fetched files.

    `asserted`: (symbol like 'META.US', basis-note) for every PASS row.
    `snapshots`: catalogue dicts as written above (each names its board).
    `board_claims`: substring -> boards that claim covers, e.g.
        {"S&P 500 Shariah": ["S&P 500 Shariah via SPUS"]}.
    CONFIRMED: held by the board the note claims. HELD_BY_OTHER_BOARD:
    absent from the claimed board's file but held by another fetched board
    (certified, wrong note). CONTRADICTED: the claimed board's file is
    fetched and no fetched board holds it. UNVERIFIABLE: no fetched board
    covers the claim and none holds it. Nothing here changes a verdict.
    """
    held_by: Dict[str, set] = {}
    boards_fetched = set()
    for s in snapshots:
        boards_fetched.add(str(s.get("board")))
        for t in s.get("tickers", []):
            sym = f"{t}.US" if " " not in t and ":" not in t else t
            held_by.setdefault(sym, set()).add(str(s.get("board")))
    # DEFECT FOUND BY THE FIRST LIVE RUN, KEPT AS A NOTE: the first version
    # counted a name CONFIRMED if ANY fetched board held it, so a name
    # asserted as "S&P 500 Shariah member" that SPUS does not hold but HLAL
    # does read as confirmed. Held by a different board is not confirmation
    # of the claim - it is a certified name with a WRONG NOTE, which is its
    # own category, or the tally overstates what the record supports.
    confirmed, held_elsewhere, contradicted, unverifiable = [], [], [], []
    for sym, note in asserted:
        claimed = []
        for needle, boards in board_claims.items():
            if needle.lower() in (note or "").lower():
                claimed.extend(boards)
        holders = held_by.get(sym, set())
        claimed_fetched = [b for b in claimed if b in boards_fetched]
        if holders and any(b in holders for b in claimed):
            confirmed.append((sym, sorted(holders)))
        elif holders:
            held_elsewhere.append((sym, sorted(holders), note))
        elif claimed_fetched:
            contradicted.append((sym, note))
        else:
            unverifiable.append((sym, note))
    return {"confirmed": confirmed, "held_by_other_board": held_elsewhere,
            "contradicted": contradicted, "unverifiable": unverifiable, "boards_fetched": sorted(boards_fetched),
            "note": ("REPORT ONLY — item 8 step 4 (a name in no fetched file "
                     "is not a member) is the check and is not applied here")}
