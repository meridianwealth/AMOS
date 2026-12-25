"""The venue book — how far below its high point each venue's capital is.

THE GAP THIS CLOSES (F02, CL-172 with CL-65 decision 1; 2026-10-12)
--------------------------------------------------------------------
CL-172's ruling retired the per-strategy rungs because *"the book ladder from
L = 30% ... protects capital"* (addendum 665). A book ladder needs a BOOK
drawdown, and measured 2026-10-12 none was computed on any live path:
`runtime/capital_state.py` holds the right structure (two peaks, the
laundering defence) and is fed only by a scenario harness; the one book-wide
figure, `reporting/l_emitter._paper_dd_now`, is an equal-weight mean of PAPER
twins across all venues, a display string.

WHAT THE BOOK IS (R1, chosen a priori and stated)
--------------------------------------------------
The ruling bounds the loss *"on each venue's £10,000 from its high point"*.
So the book is the RULED BANKROLL plus the P&L of every fill on that venue
executed on or after the framework's `effective_from` (the grant): before the
grant there was no framework to bound. Unattributed fills count — they are
the account's money whoever placed them, and the ruling bounds the account,
not a strategy. Fills are read from the venue capture's HOLDING file
(`scripts/capture_venue_telemetry.py` -> data/forward/fills_unattributed.jsonl),
the one store that carries a fill's economics as fields. An ATTRIBUTED fill
goes to data/forward/telemetry.jsonl as a `kind: REAL` row whose venue, side,
quantity and price live only in a `source` SENTENCE
(`connectors/venue_telemetry.fill_to_telemetry_row`) — and the paper intake
writes `kind: REAL` rows to the same file — so an attributed fill on the
venue is a FOURTH refusal below, never parsed out of prose. None exists today.

THE CURVE: equity is re-marked at every fill, each open position at the last
fill price of its own symbol, then once at `as_of` at the caller's marks. The
peak is the max over that curve, fed through `CapitalState` so both baselines
(grant, inception) travel on the reading.

THE REFUSALS — each a different fact, none ever read as zero
-------------------------------------------------------------
* the capture does not COVER `as_of`: fills may exist that no store holds,
  so no drawdown can be stated. COVERAGE IS THE CAPTURE'S OWN RUN RECORD
  (F72 / CL-227, 2026-10-15; `connectors/fill_capture.py` `coverage_for`):
  the newest OK run of `scripts/capture_venue_telemetry.py` for the venue,
  which the standing loop `fill_capture` writes every cycle. Before this the
  cover was read off the FILL rows' `captured_on`, so a cycle that ran and
  found no new fill could never cover its day — the reader would have stayed
  UNMEASURED on every quiet day however often the capture ran. The fill
  rows' `captured_on` remains a floor for a store written before run records
  existed. A failed run advances nothing;
* the venue's capture has a HOLE since the grant (two OK runs further apart
  than the venue's lookback — IBKR reaches back 7 days at most): fills
  executed inside it may exist that no store holds and no later run can
  recover them (R-F72-3, provisional);
* a position is open at `as_of` and no mark is supplied for it;
* fills are quoted in a currency with no GBP rate supplied;
* the framework itself is blank for the venue (`CapitalFrameworkBlank`).

Clause (c) of R4, applied: a stale capture explains why there is NO reading;
it never bounds what the reading would have been.

DETERMINISM: no clock; `as_of` is threaded; rows are ordered by their own
`executed_at`, ties by `fill_id`.
"""
from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Mapping, Optional, Sequence

from adaptive_apex.connectors.fill_capture import (
    HOLE_OPEN_START, coverage_for, read_backfills, read_runs)
from adaptive_apex.runtime.capital_state import CapitalState
from adaptive_apex.testing.capital_framework import (
    CapitalFrameworkBlank, limits_for)
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

REPO = pathlib.Path(__file__).resolve().parents[2]
HELD = REPO / "data" / "forward" / "fills_unattributed.jsonl"
REAL = REPO / "data" / "forward" / "telemetry.jsonl"
#: The capture's run records — the venue's watermark (F72 / CL-227).
RUNS = REPO / "data" / "forward" / "fill_capture_runs.jsonl"
#: The receipts chain the held fills are attested on (MX-07; F315 / CL-1368).
CHAIN = REPO / "data" / "receipts" / "chain.jsonl"

MEASURED, UNMEASURED = "MEASURED", "UNMEASURED"


@dataclass(frozen=True)
class BookReading:
    venue: str
    as_of: str
    state: str                       # MEASURED | UNMEASURED
    why: str
    drawdown: Optional[float]        # since the grant: THE TRIGGER
    drawdown_since_inception: Optional[float]
    equity_gbp: Optional[float]
    peak_gbp: Optional[float]
    n_fills: int
    capture_covers_to: Optional[str]           # the DAY the capture covers to
    covered_at: Optional[str] = None           # the INSTANT, from the run record
    coverage_source: Optional[str] = None      # "run" | "fills" | "none"

    def as_record(self) -> dict:
        return asdict(self)


def _rows(path: pathlib.Path) -> list:
    if not path.exists():
        return []
    out = []
    for line in _jsonl_rows.lines(path.read_text(encoding="utf-8").splitlines()):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def _instant(executed_at) -> Optional[float]:
    """A held fill's instant as epoch seconds, in every form the capture
    holds, or None when it is none of them (F80 / CL-712).

    The capture holds each venue's OWN form: Kraken's epoch seconds, IBKR's
    `trade_time` `YYYYMMDD-HH:MM:SS` (UTC, the Web API's string beside
    `trade_time_r`), and an ISO-8601 UTC instant is read too. Until
    2026-11-13 this reader assumed epoch seconds and otherwise took the first
    ten characters, so every IBKR fill read day `YYYYMMDD-H` and fell out of
    the book without a word."""
    try:
        return float(executed_at)
    except (TypeError, ValueError):
        pass
    s = str(executed_at or "").strip()
    for fmt in ("%Y%m%d-%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc).timestamp()
        except ValueError:
            continue
    return None


def _day(executed_at) -> Optional[str]:
    """The UTC day of a held fill, or None when its time is unreadable."""
    t = _instant(executed_at)
    if t is None:
        return None
    try:
        return datetime.fromtimestamp(t, tz=timezone.utc).date().isoformat()
    except (OverflowError, OSError, ValueError):
        return None


#: A held fill's side, in each venue's own word (Kraken `buy`/`sell`, IBKR
#: `B`/`S`, a Flex statement's `BUY`/`SELL`). Anything else refuses (CL-712).
_SIDE = {"buy": 1.0, "b": 1.0, "sell": -1.0, "s": -1.0}


_QUOTES = ("GBP", "USD", "EUR", "CHF", "JPY", "USDT", "USDC")


def _price_unit(row: Mapping) -> Optional[float]:
    """Units of the row's `price` per unit of the money its `fee` is in (F79 /
    CL-1350), or None where the row states it is not established. A row with
    no such key was written before F79, on the VenueFill default 1.0, and
    reads as it always did; every writer since writes the key, None included
    (`connectors/venue_telemetry.hold_unattributed`)."""
    if "price_units_per_money_unit" not in row:
        return 1.0
    try:
        unit = float(row["price_units_per_money_unit"])
    except (TypeError, ValueError):
        return None
    return unit if unit > 0 else None


def _quote(row: Mapping) -> str:
    """The quote currency, from the row's own field if it carries one, else
    the symbol's suffix (Kraken's XXBTZUSD form). Unknown reads as itself and
    is refused for want of a rate rather than guessed."""
    if row.get("quote_ccy"):
        return str(row["quote_ccy"]).upper()
    sym = str(row.get("symbol", "")).upper()
    for q in sorted(_QUOTES, key=len, reverse=True):
        if sym.endswith(q):
            return q
    return sym or "UNKNOWN"


def venue_fills(venue: str, *, held: Optional[Sequence[dict]] = None) -> list:
    """Every HELD fill on `venue` with a `fill_id`, de-duplicated on it."""
    held = _rows(HELD) if held is None else held
    seen, out = set(), []
    for r in held:
        fid = r.get("fill_id")
        if str(r.get("venue", "")).lower() != venue or not fid or fid in seen:
            continue
        seen.add(fid)
        out.append(r)
    return out


def attributed_fill_rows(venue: str, *, real: Optional[Sequence[dict]] = None) -> int:
    """How many ATTRIBUTED capture rows name `venue` — economics in prose only."""
    real = _rows(REAL) if real is None else real
    return sum(1 for r in real
               if str(r.get("source", "")).lower().startswith(f"{venue} fill "))


def _attestation(venue: str, chain: str, held: Sequence[dict]) -> dict:
    """What the chain attests of `venue`'s held fills (F315 / CL-1368):
    {"refuse": reason} on a contradiction, else {"says": disclosure}."""
    from adaptive_apex.reporting import receipts
    rec = receipts.reconcile_fills(chain, held)
    n = len(rec["by_fill"])
    if not rec["attestable"]:
        return {"says": (f"held fills UNATTESTED: the receipts chain reads "
                         f"{rec['posture']} ({rec['reason']}), so no receipt "
                         "attests any fill")}
    pre = f"{venue}/"
    orphaned = [k for k in rec["orphaned"] if k.startswith(pre)]
    bad = []
    if rec["drifted"]:
        bad.append("held fill(s) their receipts contradict: " + "; ".join(
            f"{k} " + ", ".join(f"{f} receipted {a!r}, held {b!r}"
                                for f, (a, b) in sorted(d.items()))
            for k, d in sorted(rec["drifted"].items())))
    if orphaned:
        bad.append("receipted fill(s) with no held fill (the store lost them "
                   "after they were receipted): " + ", ".join(orphaned))
    if rec["conflicting"]:
        bad.append("fill id(s) held twice with different payloads (a conflict, "
                   "never resolved by picking one): " + ", ".join(rec["conflicting"]))
    if bad:
        return {"refuse": ("the held fills are not what was receipted, so the "
                           "book cannot be priced from them (F315 / CL-1368, "
                           "receipts.reconcile_fills): " + " | ".join(bad))}
    says = f"{len(rec['attested'])} of {n} held fills attested on the receipts chain"
    if rec["unreceipted"]:
        says += f", {len(rec['unreceipted'])} not yet receipted"
    if rec["unattested_fields"]:
        says += (" (receipts written before CL-1368 do not attest "
                 + ", ".join(rec["unattested_fields"]) + ")")
    return {"says": says}


def read_book(venue: str, as_of: str, *, fills: Optional[Sequence[dict]] = None,
              marks: Optional[Mapping[str, float]] = None,
              fx_to_gbp: Optional[Mapping[str, float]] = None,
              framework_path=None,
              runs: Optional[Sequence[dict]] = None,
              backfills: Optional[Sequence[dict]] = None,
              chain=None) -> BookReading:
    """The venue's book drawdown on `as_of`, or the reason there is none.

    `fills`, `runs` and `backfills` are the stores, injectable; with none
    supplied the live stores are read. With `fills` supplied and `runs` not,
    coverage falls back to the fills' own `captured_on` (the floor), as before
    F72. `backfills` (F80 / CL-280) are venue-stated windows that close the
    part of a hole they cover (`connectors/fill_backfill.py`).

    F79 / CL-1350: each fill's `price` is divided by the row's
    `price_units_per_money_unit` before it is booked, and `marks` are read in
    the SAME unit as the symbol's fills (a pence mark for a pence line).

    F315 / CL-1368: the held fills are crossed against their receipts on the
    chain (`receipts.reconcile_fills`) — the live chain when the live store
    is read, `chain` when one is supplied, none for injected fills without
    one (a scenario's fills have no chain). A fill its receipt CONTRADICTS, a
    receipted fill the store no longer holds, or one id held twice with two
    payloads refuses the reading by name: the store is not what was
    receipted, so its drawdown is nobody's. A fill not yet receipted is
    priced (the capture writes before the backfill runs) and a chain that
    does not verify attests nothing; both are said in `why`, neither
    refuses (the chain's own posture pages through CL-405)."""
    cov = None

    def none(why: str, n: int = 0, cover: Optional[str] = None) -> BookReading:
        return BookReading(venue, as_of, UNMEASURED, why, None, None, None,
                           None, n, cover,
                           covered_at=cov.covered_at if cov else None,
                           coverage_source=cov.source if cov else None)
    try:
        lim = limits_for(venue, as_of, path=framework_path)
    except CapitalFrameworkBlank as exc:
        return none(f"framework blank: {exc}")
    if fills is None:
        n_attr = attributed_fill_rows(venue)
        if n_attr:
            return none(f"{n_attr} ATTRIBUTED {venue} fill row(s) carry their "
                        "economics only in a source sentence: the book cannot "
                        "be priced without parsing prose")
    allf = venue_fills(venue) if fills is None else list(fills)
    if chain is None and fills is None:
        chain = CHAIN
    attest = None
    if chain is not None:
        # every held row of this venue, before de-duplication: a second row
        # under one id with another payload is the conflict to catch
        scope = ([r for r in _rows(HELD) if str(r.get("venue", "")).lower() == venue]
                 if fills is None else list(fills))
        attest = _attestation(venue, str(chain), scope)
        if attest.get("refuse"):
            return none(attest["refuse"], len(allf))
    if runs is None:
        # F72 / CL-530: the voids applied, so a refuted OK run covers nothing
        runs = read_runs(RUNS) if fills is None else []
    if backfills is None:
        backfills = read_backfills(RUNS) if fills is None else []
    cov = coverage_for(venue, runs, allf, backfills=backfills)
    cover = cov.covered_on
    if not cov.covers(as_of):
        if cov.source == "none":
            why = (f"the {venue} fill capture has no run on record and holds no "
                   f"{venue} fill: fills may exist that no store holds "
                   "(scripts/capture_venue_telemetry.py, the fill_capture loop)")
        else:
            basis = f"run record {cov.covered_at}" if cov.covered_at else "fill rows only"
            why = (f"the {venue} fill capture covers to {cover} ({basis}), "
                   f"before {as_of}: fills may exist that no store holds "
                   "(scripts/capture_venue_telemetry.py, the fill_capture loop)")
        return none(why, len(allf), cover)
    grant = lim.effective_from
    hole = cov.hole_since(grant)
    if hole is not None and hole[0][:10] <= as_of:
        how = ("before the venue's first run reached"
               if hole[0] == HOLE_OPEN_START else
               "two runs further apart than the venue's lookback")
        return none(f"the {venue} fill capture has a HOLE from {hole[0]} to {hole[1]}: "
                    f"{how}, so fills executed inside it may exist that no store "
                    "holds and no later run can recover (R-F72-3); a venue "
                    "statement over the window closes it (tools/ibkr_backfill.py, "
                    "F80 / CL-280)", len(allf), cover)
    # F80 / CL-712: a fill whose time or side cannot be read refuses the
    # reading by name; it never falls out of the book
    untimed = [str(r.get("fill_id")) for r in allf if _day(r.get("executed_at")) is None]
    if untimed:
        return none(f"held fill(s) whose time is unreadable ({', '.join(untimed)}): "
                    "the book cannot say whether they fall after the grant",
                    len(allf), cover)
    post = [r for r in allf if grant <= _day(r.get("executed_at")) <= as_of]
    unsided = [str(r.get("fill_id")) for r in post
               if str(r.get("side", "")).lower() not in _SIDE]
    if unsided:
        return none(f"held fill(s) whose side is unreadable ({', '.join(unsided)}): "
                    "a fill is never signed by default", len(post), cover)
    post.sort(key=lambda r: (_instant(r.get("executed_at")), str(r.get("fill_id"))))
    fx = {"GBP": 1.0, **dict(fx_to_gbp or {})}
    unrated = sorted({_quote(r) for r in post} - set(fx))
    if unrated:
        return none(f"fills quoted in {unrated} and no GBP rate supplied: "
                    "the bankroll is GBP and currencies are never mixed",
                    len(post), cover)
    # F79 / CL-1350: a price in pence is never booked as pounds; a fill whose
    # unit is not established refuses the reading by name
    unitless = [str(r.get("fill_id")) for r in post if _price_unit(r) is None]
    if unitless:
        return none(f"held fill(s) whose price unit is not established "
                    f"({', '.join(unitless)}): a pence price read as pounds books "
                    "100x; a Flex statement states the unit through proceeds and "
                    "netCash, so the query must carry both (F79 / CL-1350, "
                    "connectors/fill_backfill.flex_price_unit)", len(post), cover)
    cs = CapitalState()
    cash, pos, last_px, sym_ccy, sym_unit = 0.0, {}, {}, {}, {}
    cs.observe(equity=lim.capital_gbp, computed_at=grant)
    for r in post:
        sym = str(r.get("symbol"))
        rate = fx[_quote(r)]
        q = float(r.get("quantity") or 0.0)
        unit = _price_unit(r)
        px = float(r.get("price") or 0.0) / unit * rate
        fee = float(r.get("fee") or 0.0) * rate
        sign = _SIDE[str(r.get("side", "")).lower()]
        sym_ccy[sym] = _quote(r)          # CL-712: the mark takes the fill's currency
        sym_unit[sym] = unit              # CL-1350: and the fill's price unit
        pos[sym] = pos.get(sym, 0.0) + sign * q
        cash += -sign * q * px - fee
        last_px[sym] = px
        eq = lim.capital_gbp + cash + sum(pos[s] * last_px[s] for s in pos)
        cs.observe(equity=max(eq, 0.0), computed_at=_day(r.get("executed_at")) or as_of)
    open_syms = [s for s, q in pos.items() if abs(q) > 1e-12]
    missing = [s for s in open_syms if not (marks or {}).get(s)]
    if missing:
        return none(f"open at {as_of} with no mark supplied: {sorted(missing)}",
                    len(post), cover)
    eq = lim.capital_gbp + cash + sum(
        pos[s] * float(marks[s]) / sym_unit[s] * fx[sym_ccy[s]] for s in open_syms)
    cs.observe(equity=max(eq, 0.0), computed_at=as_of)
    dd = cs.drawdown()
    return BookReading(
        venue, as_of, MEASURED,
        (f"bankroll {lim.capital_gbp:,.0f} + P&L of {len(post)} fills since "
         f"the grant {grant}; {dd.baselines}; capture covers to "
         f"{cov.covered_at or cover} ({cov.source})"
         + (f"; {attest['says']}" if attest else "")),
        round(dd.since_grant, 6), round(dd.since_inception, 6),
        round(dd.current, 2), round(dd.grant_peak, 2), len(post), cover,
        covered_at=cov.covered_at, coverage_source=cov.source)
