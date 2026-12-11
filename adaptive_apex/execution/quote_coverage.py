r"""Which book instruments carry a MEASURED spread, and which cannot yet.

`CP-QUOTE-COV` (register F01). The pin: **"every book instrument with a
public quote endpoint carries a dated measured spread in the measurements
ledger; an instrument whose venue has no public endpoint is NAMED as such,
never defaulted and never zero."**

WHAT THE MEASUREMENT CHANGED ABOUT THE ROW
============================================
The row reads *"The venue quote loop covers ONE instrument of twelve"* and
asks for coverage. Measured 2026-09-26 against
`execution/cost_registry.build_default_registry`, the book the registry
actually prices is **nine (instrument, venue) pairs, and the split decides
the row**:

      1   BTC-USD on kraken   — a PUBLIC quote endpoint, and it is
                                measured (0.012 bps, 2026-09-22/23/24)
      8   on ibkr             — **no public quote endpoint at all**

**So the first clause is already satisfied — one of one, not one of
twelve.** Addendum 412 reached the same conclusion from the other side and
struck my predecessor's cross-tier claim on it: *"this row is scoped to
instruments with a PUBLIC quote endpoint and IBKR has none — the sampler
refuses an unauthenticated session."* Verified again here:
`scripts/ibkr_quote_spread.py` raises `PreviewRefused` without an
authenticated session.

**The remaining deliverable is therefore the pin's SECOND clause**, and it
is the one that matters: those eight price from bar-estimated spreads and
nothing says so. A bar estimate carries a measured noise floor of roughly
20 bps on volatile names; presented beside a 0.012 bps measurement with no
mark, it reads as the same kind of number.

WHY COVERAGE IS DERIVED AND NOT LISTED
========================================
`scripts/venue_fee_measure.py` hard-codes `DEFAULT_INSTRUMENTS =
("BTC-USD",)`. That is correct today and silently wrong the moment a
second Kraken instrument is registered — which `CP-XRP` (register F02) is
about to do, since `XRP-USD` is a ratified traded-universe member that
currently raises `CostScheduleAbsent`.

**So the sampled set is derived from the registry and filtered by whether
the venue has a public endpoint.** It resolves to exactly BTC-USD today and
will pick up XRP-USD the day its schedule lands, with nobody editing a
tuple.

NEVER DEFAULTED AND NEVER ZERO
================================
`AWAITING_LOGIN` and `NO_PUBLIC_ENDPOINT` are distinct from `UNMEASURED`,
and all three are distinct from a number. The estate has already paid for
the alternative: the Kraken loop *"record[s] a one-sided or empty quote
rather than reading it as zero"*, which is the same refusal one layer down.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

#: Venues whose quotes can be sampled WITHOUT credentials. Declared per
#: venue rather than inferred: "has an endpoint" and "we may call it
#: unauthenticated" are different facts, and only the second one decides
#: whether tonight's loop can measure anything.
PUBLIC_QUOTE_VENUES = ("kraken",)

#: Venues with a quote endpoint that REQUIRES an authenticated session.
#: Named rather than lumped with "no endpoint": one waits on a login that
#: is on the register (`CP-LOGIN`, X03), the other waits on nothing because
#: nothing exists to wait for.
AUTHENTICATED_QUOTE_VENUES = ("ibkr",)

MEASURED = "MEASURED"
AWAITING_LOGIN = "AWAITING_LOGIN"
NO_PUBLIC_ENDPOINT = "NO_PUBLIC_ENDPOINT"
UNMEASURED = "UNMEASURED"

COVERAGE_STATES = (MEASURED, AWAITING_LOGIN, NO_PUBLIC_ENDPOINT, UNMEASURED)


@dataclass(frozen=True)
class Coverage:
    instrument: str
    venue: str
    state: str
    measured_on: Optional[str]
    spread_bps: Optional[float]
    reason: str

    @property
    def is_measured(self) -> bool:
        return self.state == MEASURED


def samplable(pairs: Iterable[Tuple[str, str]]) -> List[Tuple[str, str]]:
    """The (instrument, venue) pairs tonight's public loop can measure.

    **Derived, never listed.** A hard-coded tuple is correct until the
    second instrument on a public venue is registered, and then it is
    silently wrong — which is the shape this row is about.
    """
    return [(i, v) for i, v in pairs
            if str(v).lower() in PUBLIC_QUOTE_VENUES]


def assess(pairs: Iterable[Tuple[str, str]],
           measurements: Sequence[dict]) -> List[Coverage]:
    """One row per book instrument, with the reason it is where it is.

    `measurements` is the venue-fee measurements ledger — rows carrying at
    least `instrument`, `venue` and a dated spread. The newest dated row
    per pair wins; an undated row is ignored rather than treated as
    today's, because a measurement with no date cannot be said to be
    current.
    """
    newest: Dict[Tuple[str, str], dict] = {}
    for row in measurements:
        key = (str(row.get("instrument", "")), str(row.get("venue", "")).lower())
        on = str(row.get("on") or row.get("run_on") or "")
        if not on or row.get("spread_bps") is None:
            continue
        if key not in newest or on > str(newest[key].get("on")
                                         or newest[key].get("run_on") or ""):
            newest[key] = row

    out: List[Coverage] = []
    for instrument, venue in pairs:
        v = str(venue).lower()
        hit = newest.get((instrument, v))
        if hit is not None:
            out.append(Coverage(
                instrument, v, MEASURED,
                str(hit.get("on") or hit.get("run_on")),
                float(hit["spread_bps"]),
                "dated measured spread in the measurements ledger"))
        elif v in AUTHENTICATED_QUOTE_VENUES:
            out.append(Coverage(
                instrument, v, AWAITING_LOGIN, None, None,
                f"{v} has a quote endpoint and it REQUIRES an authenticated "
                "session — scripts/ibkr_quote_spread.py refuses without "
                "one. Waits on CP-LOGIN (X03), then CP-IBKR-QUOTE (Y02). "
                "Priced from a bar estimate meanwhile, which carries a "
                "measured noise floor of roughly 20 bps on volatile names"))
        elif v in PUBLIC_QUOTE_VENUES:
            out.append(Coverage(
                instrument, v, UNMEASURED, None, None,
                f"{v} is publicly samplable and this pair has no dated "
                "measurement — the loop can reach it and has not"))
        else:
            out.append(Coverage(
                instrument, v, NO_PUBLIC_ENDPOINT, None, None,
                f"{v} has no quote endpoint this estate can call. Not a "
                "backlog item: there is nothing to wait for"))
    return out


def coverage_line(rows: Sequence[Coverage]) -> str:
    """The report's own words. Counts per state, and never a bare total.

    A bare "1 of 9 measured" reads as 8 things undone. Eight of them are
    waiting on a login that is on the register, which is a different fact
    and a different owner.
    """
    if not rows:
        return ("QUOTE COVERAGE (CP-QUOTE-COV): no book instrument is "
                "registered — nothing to measure and nothing to name")
    counts = {s: sum(1 for r in rows if r.state == s) for s in COVERAGE_STATES}
    body = ", ".join(f"{s} {counts[s]}" for s in COVERAGE_STATES
                     if counts[s])
    return (f"QUOTE COVERAGE (CP-QUOTE-COV): {body} of {len(rows)} book "
            "instrument(s). An instrument with no public endpoint is NAMED, "
            "never defaulted and never zero; the bar estimate standing in "
            "for it carries a ~20 bps noise floor on volatile names.")


def unmeasured_names(rows: Sequence[Coverage]) -> List[str]:
    """Every instrument NOT carrying a measured spread, by name.

    A count alone lets the set stay abstract. The pin says NAMED.
    """
    return sorted(f"{r.instrument}@{r.venue} ({r.state})"
                  for r in rows if not r.is_measured)


# ---------------------------------------------------------------------------
# F03 / CL-814 (2026-11-19): the T2 gate's condition (g), addendum 665's
# "proposal 1 is ratified": *"Any instrument with a strategy that passes or
# nearly passes needs a measured spread before promotion; until then it waits."*
# ---------------------------------------------------------------------------

#: The two stores that hold a MEASURED spread, both read-only here: the
#: venue-fee measurements ledger (the Kraken public-quote loop) and the IBKR
#: quote sampler's store, of which only REALTIME-graded samples count
#: (`counted`, the sampler's own field: delayed and frozen quotes are recorded
#: and never counted).
SPREAD_STORES = (("data", "health", "venue_fee_measurements.jsonl"),
                 ("data", "health", "ibkr_quote_spreads.jsonl"))


def spread_key(symbol: str) -> str:
    """One spelling across the stores: `BTC-USD.CC`, `BTC-USD` and `BTCUSD`
    are one instrument; so are `CHFZAR.FOREX` and `CHFZAR`."""
    s = str(symbol).upper()
    for suf in (".CC", ".FOREX", ".US", ".LSE"):
        if s.endswith(suf):
            s = s[: -len(suf)]
    return s.replace("-", "").replace("/", "")


def measured_spreads(root: str = ".") -> Dict[str, Tuple[str, str, float]]:
    """{spread_key: (venue, on, median_bps)} — the NEWEST dated measured spread
    per instrument. An undated row, a row with no median, or an IBKR row with
    no REALTIME sample is not a measurement and is skipped (never a zero)."""
    import os
    from adaptive_apex.execution import ibkr_listing as _ibkr_listing
    from adaptive_apex.governance import jsonl_rows
    out: Dict[str, Tuple[str, str, float]] = {}
    for parts in SPREAD_STORES:
        p = os.path.join(root, *parts)
        if not os.path.exists(p):
            continue
        ibkr = parts[-1].startswith("ibkr")
        for r in jsonl_rows.rows(p, strict=False):
            sym = str(r.get("symbol") or r.get("instrument") or "")
            on = str(r.get("run_on") or r.get("on") or "")
            med = r.get("median_spread_bps")
            if not sym or not on or med is None:
                continue
            if ibkr and int(r.get("counted") or 0) <= 0:
                continue
            # F90 / CL-1364: a quote taken on ANOTHER listing (the row's own
            # conid_source names it) is not this instrument's spread.
            if ibkr and _ibkr_listing.stored_row_is_other_listing(r):
                continue
            if not ibkr and not r.get("measured"):
                continue
            k = spread_key(sym)
            if k not in out or on > out[k][1]:
                out[k] = ("ibkr" if ibkr else "kraken", on, float(med))
    return out


def spread_wait_reason(instruments: Iterable[str], *,
                       measured: Mapping) -> Optional[str]:
    """The T2 gate's (h): None when EVERY instrument a strategy trades carries
    a dated measured spread; otherwise the reason, naming each one that does
    not. `measured` is `measured_spreads(root)`, read once by the caller."""
    missing = [str(i) for i in instruments if spread_key(i) not in measured]
    if not missing:
        return None
    return ("WAITS ON A MEASURED SPREAD: no dated measured spread for "
            + ", ".join(missing)
            + " (addendum 665, proposal 1: a measured spread before promotion)")
