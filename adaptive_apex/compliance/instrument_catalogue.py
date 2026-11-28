"""What Apex COULD trade — the enumerated candidate space, before any choice.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `compliance/universe.py` holds
`InstrumentSpec` for instruments already chosen, and `eligibility_registry.py`
holds screening records for instruments already proposed. Nothing enumerates
the space those choices were drawn FROM. So every instrument Apex has ever
considered arrived by hand, and a hand-picked candidate set is a selection
nobody can check — the same defect a hand-picked validator asset would be, one
layer earlier and invisible because it happens before any record is written.

**What Apex does today in its absence:** three instruments are registered
(BTC-USD/kraken, ISUS/ibkr, SPUS/ibkr), each added individually because
somebody named it. That is not wrong per instrument; it is unfalsifiable as a
universe, because there is no statement of what was considered and rejected.

WHAT THIS MODULE DOES THAT NO CHECK REQUIRES
=============================================
It records the REJECTED as well as the retained. A catalogue that stored only
what passed would be a curated list wearing a different name, and the whole
argument for enumerating is that the rejections are evidence too. `counts_by_
type()` reports the full census; `select()` returns a subset AND the criteria
that produced it, so a shortlist can be re-derived and disputed rather than
taken on trust.

DELIBERATELY NOT DONE: SHARE-CLASS DEDUPLICATION
=================================================
ISUS and ISDU are one fund (iShares MSCI USA Islamic) in two currencies; so
are HIUS/HIUA and ISWD/ISDW. They correlate at ~1.0 and buy zero additional
effective streams, so something must collapse them before an effective count
is computed — but **not here, and not by name.**

Name-matching would be a heuristic nothing can check: "iShares MSCI USA
Islamic UCITS" against "iShares MSCI USA Islamic UCITS ETF USD (Dist) USD" is
a judgement about string similarity, and a judgement that fires silently is
the shape this estate has been burned by repeatedly. ISIN does not settle it
either — share classes of one fund carry DIFFERENT ISINs, so equality there
under-collapses.

The measurable answer belongs to the layer that has price series:
near-duplicates show up as pairwise correlation indistinguishable from 1.0,
which is checkable against data rather than against a string. This module
therefore stays exhaustive and un-collapsed BY DESIGN, and says so, rather
than shipping a heuristic that looks like a decision.

DETERMINISM
===========
No wall clock. `as_of` is threaded in by the caller on every path that needs a
date, per the standing rule. A catalogue's `fetched_on` is a fact about a
fetch, supplied by whoever performed it.

ON "NO DEFAULT, NO NEAREST MATCH, NO SILENT EMPTY"
==================================================
`cost_registry.py`'s three rules, reproduced because the failure they prevent
is identical here: a query for a type the catalogue does not hold raises
`InstrumentTypeAbsent` rather than returning `[]`. An empty list reads as "the
venue lists none of these", which is a claim about the world; the honest
answer is "this catalogue was not built to hold that", which is a claim about
the catalogue.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from typing import Iterable, Optional

from adaptive_apex.data_vendors.base import ListedInstrument


class InstrumentTypeAbsent(Exception):
    """A type was queried that this catalogue holds no rows for.

    Deliberately not an empty list. See the module note — the two answers
    ("the venue lists none" versus "this catalogue does not cover that")
    are different claims and only one of them is about the market.
    """


class CatalogueEmpty(Exception):
    """A catalogue was built with no instruments at all.

    Raised at construction rather than discovered at query time. An empty
    catalogue silently satisfies every "did you consider the whole universe"
    check by considering nothing, which is the vacuous-pass shape.
    """


#: Types that route to §4's ISSUER ratio screening — a balance sheet exists
#: and the four tests in Approval Pack v1.0 §4 apply to it directly.
#:
#: R1 — BASIS: **primary source cited.** Approval Pack v1.0 §4, "Interim
#: equity screening methodology", whose tests are stated over issuer revenue,
#: debt and assets. An instrument with no issuer balance sheet cannot be run
#: through them.
ISSUER_SCREENED_TYPES = frozenset({"Common Stock", "Preferred Stock"})

#: Types that route to an INHERITED index methodology instead — a fund holds
#: securities rather than having a balance sheet of its own, so §4's ratios
#: are not defined for it and its screening is the index provider's.
#:
#: R1 — BASIS: **primary source cited.** Approval Pack v1.0 §4's rule that
#: "External lists establish source-confirmed candidate status", read against
#: §5's tradability test. Applying a debt/assets ratio to a fund would be
#: computing a number that does not describe the thing being screened.
FUND_SCREENED_TYPES = frozenset({"ETF", "FUND", "Mutual Fund", "ETC"})


@dataclass(frozen=True)
class CatalogueProvenance:
    """Where a catalogue's rows came from, and when.

    Every field is required. A catalogue whose origin is partly unstated
    cannot support the claim the catalogue exists to support — that a stated
    universe was enumerated in full at a stated moment.
    """
    source_vendor: str
    exchange: str
    fetched_on: date
    row_count: int
    endpoint: str

    def __post_init__(self):
        for name in ("source_vendor", "exchange", "endpoint"):
            if not str(getattr(self, name) or "").strip():
                raise ValueError(
                    f"CatalogueProvenance.{name} is blank — an unattributed "
                    "catalogue cannot evidence that a universe was enumerated"
                )
        if self.row_count < 0:
            raise ValueError("row_count cannot be negative")


@dataclass(frozen=True)
class Selection:
    """A subset AND the criteria that produced it.

    The pairing is the point. A bare list of symbols is indistinguishable
    from a hand-picked one; a list carrying the predicate names that produced
    it can be re-derived by someone who disagrees.
    """
    instruments: tuple
    criteria: tuple
    considered: int
    rejected: int

    def symbols(self) -> tuple:
        return tuple(i.symbol for i in self.instruments)


class InstrumentCatalogue:
    """The full listed universe of one venue, unfiltered and un-collapsed."""

    def __init__(self, instruments: Iterable[ListedInstrument],
                 provenance: CatalogueProvenance):
        rows = tuple(instruments)
        if not rows:
            raise CatalogueEmpty(
                f"{provenance.exchange}: catalogue built with zero "
                "instruments. An empty catalogue passes every coverage "
                "question by covering nothing."
            )
        if provenance.row_count != len(rows):
            raise ValueError(
                f"provenance states {provenance.row_count} rows but "
                f"{len(rows)} were supplied — a census that disagrees with "
                "what it counts is evidence of neither"
            )
        self._rows = rows
        self._provenance = provenance
        self._by_type: dict = {}
        for row in rows:
            self._by_type.setdefault(row.instrument_type, []).append(row)

    @property
    def provenance(self) -> CatalogueProvenance:
        return self._provenance

    def __len__(self) -> int:
        return len(self._rows)

    def all(self) -> tuple:
        return self._rows

    def counts_by_type(self) -> dict:
        """The full census, including types nothing will ever select.

        Reported in full deliberately: the denominator is what makes a
        selection checkable, and a census trimmed to the interesting types
        quietly removes it.
        """
        return dict(Counter(r.instrument_type for r in self._rows))

    def of_type(self, instrument_type: str) -> tuple:
        if instrument_type not in self._by_type:
            raise InstrumentTypeAbsent(
                f"{instrument_type!r} is not present in the "
                f"{self._provenance.exchange} catalogue. Types held: "
                f"{sorted(self._by_type)}. This is a statement about the "
                "catalogue, not about the venue."
            )
        return tuple(self._by_type[instrument_type])

    def screening_route(self, instrument: ListedInstrument) -> str:
        """Which screening method §4 sends this instrument to.

        Returns "issuer_ratios", "inherited_index", or raises. **There is no
        default branch**: an unrecognised type means Approval Pack v1.0 does
        not say how to screen it, and picking a route would be this module
        deciding a screening question it has no standing to decide.
        """
        t = instrument.instrument_type
        if t in ISSUER_SCREENED_TYPES:
            return "issuer_ratios"
        if t in FUND_SCREENED_TYPES:
            return "inherited_index"
        raise InstrumentTypeAbsent(
            f"{instrument.symbol}: type {t!r} has no screening route in "
            "Approval Pack v1.0 §4. Routing it would be choosing a screening "
            "method for an instrument class the methodology does not cover."
        )

    def select(self, criteria: dict) -> Selection:
        """Apply named predicates and report what was rejected as well as kept.

        `criteria` maps a NAME to a predicate over `ListedInstrument`. The
        names travel with the result: a `Selection` that could not say which
        rules produced it would be a hand-picked list again.
        """
        if not criteria:
            raise ValueError(
                "select() with no criteria returns the whole catalogue while "
                "looking like a filtered set. Pass criteria, or call all()."
            )
        kept = [r for r in self._rows
                if all(pred(r) for pred in criteria.values())]
        return Selection(
            instruments=tuple(kept),
            criteria=tuple(sorted(criteria)),
            considered=len(self._rows),
            rejected=len(self._rows) - len(kept),
        )
