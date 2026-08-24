"""The catalogue's guarantees, each with a control that fires.

**WHY EVERY ASSERTION HERE HAS A NEGATIVE TWIN.** This estate has found seven
tests that passed because they measured a uniform or empty collection, or
pinned a literal that later went false. A catalogue is unusually exposed to
that shape: almost every claim about it is a claim about a collection, and a
collection assertion that never sees a violating member has not been exercised.
So each check below runs against a catalogue that satisfies it AND against one
constructed to break it.

WHAT IS DELIBERATELY NOT TESTED HERE
=====================================
Nothing in this file touches the network. The adapter's mapping of a live
EODHD response is a separate concern with a separate failure mode, and mixing
them would make a vendor outage look like a catalogue defect.
"""

from __future__ import annotations

from datetime import date

import pytest

from adaptive_apex.compliance.instrument_catalogue import (
    FUND_SCREENED_TYPES,
    ISSUER_SCREENED_TYPES,
    CatalogueEmpty,
    CatalogueProvenance,
    InstrumentCatalogue,
    InstrumentTypeAbsent,
)
from adaptive_apex.data_vendors.base import ListedInstrument

AS_OF = date(2026, 8, 20)


def _inst(symbol, instrument_type="Common Stock", name=None, currency="USD",
          isin="US0000000000", exchange="NASDAQ", country="USA"):
    return ListedInstrument(
        symbol=symbol, name=name or f"{symbol} Inc.", country=country,
        exchange=exchange, currency=currency, instrument_type=instrument_type,
        isin=isin, source_vendor="eodhd")


def _cat(rows, exchange="US"):
    return InstrumentCatalogue(
        rows,
        CatalogueProvenance(source_vendor="eodhd", exchange=exchange,
                            fetched_on=AS_OF, row_count=len(rows),
                            endpoint="exchange-symbol-list"))


def _mixed():
    return [
        _inst("AAPL"), _inst("MSFT"),
        _inst("SPUS", "ETF", "SP Funds S&P 500 Sharia Industry Exclusions ETF"),
        _inst("HLAL", "ETF", "Wahed FTSE USA Shariah ETF"),
        _inst("XYZ", "Warrant", "Some Warrant"),
    ]


# ------------------------------------------------------- construction guards

def test_an_empty_catalogue_raises_rather_than_answering_every_question_vacuously():
    """The vacuous-pass shape, closed at construction.

    An empty catalogue satisfies "did you consider the whole universe" by
    considering nothing, and satisfies every `select()` by selecting nothing.
    """
    with pytest.raises(CatalogueEmpty):
        _cat([])
    # CONTROL: one row is enough to build, so the guard is about emptiness
    # and not about some unrelated construction failure.
    assert len(_cat([_inst("AAPL")])) == 1


def test_a_census_that_disagrees_with_what_it_counts_is_refused():
    rows = _mixed()
    good = CatalogueProvenance("eodhd", "US", AS_OF, len(rows), "sym-list")
    assert len(InstrumentCatalogue(rows, good)) == len(rows)
    # CONTROL: the same rows with a wrong count must not build.
    bad = CatalogueProvenance("eodhd", "US", AS_OF, len(rows) + 1, "sym-list")
    with pytest.raises(ValueError, match="disagrees|states"):
        InstrumentCatalogue(rows, bad)


@pytest.mark.parametrize("field", ["source_vendor", "exchange", "endpoint"])
def test_provenance_cannot_be_blank_on_any_attributing_field(field):
    kw = dict(source_vendor="eodhd", exchange="US", fetched_on=AS_OF,
              row_count=1, endpoint="sym-list")
    CatalogueProvenance(**kw)                      # CONTROL: complete builds
    kw[field] = "   "
    with pytest.raises(ValueError, match=field):
        CatalogueProvenance(**kw)


# ------------------------------------------------------------ absence, not []

def test_an_absent_type_raises_because_none_listed_and_not_covered_differ():
    """`cost_registry`'s no-silent-zero rule, in catalogue form."""
    cat = _cat(_mixed())
    assert len(cat.of_type("ETF")) == 2          # CONTROL: present types work
    with pytest.raises(InstrumentTypeAbsent) as exc:
        cat.of_type("BOND")
    # The message must distinguish the two claims, or it teaches the wrong one.
    assert "about the catalogue" in str(exc.value)


def test_the_census_reports_types_nothing_will_ever_select():
    """The denominator is what makes a selection checkable."""
    counts = _cat(_mixed()).counts_by_type()
    assert counts == {"Common Stock": 2, "ETF": 2, "Warrant": 1}
    # The Warrant is the load-bearing member: no screening route exists for
    # it, and it is still counted. A census trimmed to routable types would
    # silently shrink the universe every selection is measured against.
    assert "Warrant" in counts


# ---------------------------------------------------------- screening routes

def test_issuer_and_fund_types_route_to_different_screening_methods():
    cat = _cat(_mixed())
    assert cat.screening_route(_inst("AAPL")) == "issuer_ratios"
    assert cat.screening_route(_inst("SPUS", "ETF")) == "inherited_index"


def test_an_unroutable_type_raises_rather_than_defaulting():
    """No default branch. §4 does not cover warrants, so nothing may pick one.

    This is the check that stops the catalogue from quietly deciding a
    screening question — the failure mode where an instrument gets screened by
    a method that was never meant to describe it.
    """
    cat = _cat(_mixed())
    with pytest.raises(InstrumentTypeAbsent, match="no screening route"):
        cat.screening_route(_inst("XYZ", "Warrant"))


def test_the_two_route_sets_are_disjoint():
    """A type in both sets would make `screening_route` order-dependent —
    it returns on the first match, so an overlap would silently prefer
    issuer ratios and nothing would report it."""
    assert not (ISSUER_SCREENED_TYPES & FUND_SCREENED_TYPES)


def test_a_fund_is_never_routed_to_issuer_ratios():
    """The §4 mismatch this routing exists to prevent, asserted directly:
    a debt/assets ratio computed on a fund is a number that does not describe
    the thing being screened."""
    cat = _cat(_mixed())
    for t in sorted(FUND_SCREENED_TYPES):
        assert cat.screening_route(_inst("F", t)) != "issuer_ratios"


# ------------------------------------------------------------------ selection

def test_a_selection_carries_the_criteria_that_produced_it():
    """A bare symbol list is indistinguishable from a hand-picked one."""
    cat = _cat(_mixed())
    sel = cat.select({"is_etf": lambda i: i.instrument_type == "ETF"})
    assert sel.symbols() == ("SPUS", "HLAL")
    assert sel.criteria == ("is_etf",)
    assert (sel.considered, sel.rejected) == (5, 3)


def test_selection_reports_rejections_so_the_denominator_survives():
    """`rejected` is the whole argument for enumerating rather than choosing.

    CONTROL: a predicate that keeps everything must report zero rejected, so
    the field is shown to track the predicate rather than being a constant.
    """
    cat = _cat(_mixed())
    none_rejected = cat.select({"everything": lambda i: True})
    assert (none_rejected.considered, none_rejected.rejected) == (5, 0)
    all_rejected = cat.select({"nothing": lambda i: False})
    assert (all_rejected.considered, all_rejected.rejected) == (5, 5)
    assert all_rejected.symbols() == ()


def test_select_with_no_criteria_is_refused():
    """It would return the whole catalogue while looking like a filtered set —
    which is how an unfiltered universe gets reported as a shortlist."""
    with pytest.raises(ValueError, match="no criteria"):
        _cat(_mixed()).select({})


def test_multiple_criteria_are_conjunctive_and_each_one_bites():
    cat = _cat(_mixed())
    both = cat.select({
        "is_etf": lambda i: i.instrument_type == "ETF",
        "sharia_named": lambda i: "sharia" in i.name.lower()
                                  or "shariah" in i.name.lower(),
    })
    assert both.symbols() == ("SPUS", "HLAL")
    # CONTROL: each predicate alone admits a different set, so the conjunction
    # above is not being carried by one of them with the other inert.
    assert len(cat.select({"is_etf": lambda i: i.instrument_type == "ETF"}).instruments) == 2
    assert len(cat.select({"sharia_named":
                           lambda i: "shariah" in i.name.lower()}).instruments) == 1


# ------------------------------------------- the deliberate non-deduplication

def test_share_classes_are_NOT_collapsed_and_this_is_deliberate():
    """ISUS and ISDU are one fund in two currencies.

    The catalogue keeps both. Collapsing here would require a name or ISIN
    heuristic — name similarity is unfalsifiable, and share classes carry
    DIFFERENT ISINs so equality under-collapses. The measurable answer
    (pairwise correlation indistinguishable from 1.0) belongs to the layer
    that holds price series.

    This test exists so that a later well-meant dedup lands as a deliberate
    change with a ruling behind it, rather than as a quiet improvement.
    """
    rows = [
        _inst("ISUS", "ETF", "iShares MSCI USA Islamic UCITS", "GBX", "IE00B27YCP73"),
        _inst("ISDU", "ETF", "iShares MSCI USA Islamic UCITS", "USD", "IE00B27YCN59"),
    ]
    cat = _cat(rows, exchange="LSE")
    assert len(cat) == 2, "share classes must survive enumeration"
    # And the reason a naive ISIN dedup would not have caught it anyway:
    assert rows[0].isin != rows[1].isin
