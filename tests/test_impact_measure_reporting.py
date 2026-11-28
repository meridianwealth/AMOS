r"""`G30 HC-IMPACT-ABSENT-CRASH` — an absence is REPORTED, never raised.

**THE GAP, and what the system did in its absence.** `measure()` records a venue
outage as a row by design; its own comment reads *"a venue outage is a row"*, and
such a row carries `book.absent` with the reason and no `profile`. The reporting
loop in `main()` then did `for e in r["profile"]` on it and raised
`KeyError: 'profile'` — **after the rows had already been written to disk.** So
the operator saw a traceback where everything else had in fact been measured, and
the crash read as "nothing happened".

**Why this file exists at all.** The reporting path was inline in `main()` and
reachable only by a live run against Kraken's order book, so nothing could test
it. `report_row` is extracted for that reason, and these are its pins.

Found 2026-10-01 (addendum 467) by an invocation that passed an unregistered
`--pair`, which addendum 433's guard correctly refused — so the crash is
reachable by any absent book, including a real venue outage.
"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]


def _script():
    spec = importlib.util.spec_from_file_location(
        "impact_measure", REPO / "scripts" / "impact_measure.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


#: The EXACT shape `measure()` writes when `kraken_depth` raises — kept here so
#: a change to that shape fails this file rather than only the live run.
ABSENT_ROW = {
    "run_on": "2026-10-01",
    "instrument": "BTC-USD",
    "venue": "kraken",
    "book": {"absent": "ImpactMisuse: XXBTZUSD: InvalidSymbolError: XXBTZUSD "
                       "has no registered Kraken pair code"},
}

MEASURED_ROW = {
    "run_on": "2026-10-01",
    "instrument": "XRP-USD",
    "venue": "kraken",
    "mid": 2.5,
    "spread_bps": 0.0119,
    "top_of_book_usd": 171.39,
    "visible_depth_usd": 24_445_399.92,
    "capacity": {"usd": 3_004_005.65},
    "profile": [{
        "notional_usd": 1000.0,
        "amihud_bps": 0.0,
        "sqrt_law": {"impact_bps": 0.0002, "within_validated_domain": False},
        "walk_the_book": {"impact_vs_mid_bps": 0.9004,
                          "impact_beyond_touch_bps": 0.8946},
    }],
}


def test_an_absent_book_is_reported_and_does_not_raise(capsys):
    """**The defect, pinned.** This raised `KeyError: 'profile'` before."""
    assert _script().report_row(dict(ABSENT_ROW)) is False
    out = capsys.readouterr().out
    assert "NO BOOK" in out
    assert "nothing measured" in out


def test_the_DECLARED_REASON_is_printed_not_a_generic_no_data(capsys):
    """A venue outage and a MAPPING DEFECT are the two absences a reader has to
    tell apart, and they are indistinguishable without the reason. Addendum 433
    is the precedent: XRP fell through to an unregistered `XRPUSD` and the
    refusal read as a fact about the account."""
    _script().report_row(dict(ABSENT_ROW))
    out = capsys.readouterr().out
    assert "InvalidSymbolError" in out
    assert "no registered Kraken pair code" in out


def test_a_measured_row_still_prints_its_profile(capsys):
    """The fix must not quieten the working path."""
    assert _script().report_row(dict(MEASURED_ROW)) is True
    out = capsys.readouterr().out
    assert "mid 2.50" in out
    assert "USD     1,000" in out
    assert "0.900" in out


def test_a_row_with_NEITHER_profile_NOR_a_declared_absence_says_so(capsys):
    """A shape nobody anticipated must read as a shape nobody anticipated, not
    as a measurement of nothing. This is the `no silent zero` rule applied to
    the reporting path rather than to a figure."""
    mod = _script()
    assert mod.report_row({"instrument": "FOO", "venue": "kraken"}) is False
    out = capsys.readouterr().out
    assert "no profile" in out
    assert "nobody anticipated" in out


def test_a_mixed_run_reports_both_and_counts_what_carried_a_profile(capsys):
    """The row's Definition of Done: an absent book prints its absence AND the
    other instruments are still measured."""
    mod = _script()
    results = [mod.report_row(dict(r)) for r in (ABSENT_ROW, MEASURED_ROW)]
    assert results == [False, True]
    out = capsys.readouterr().out
    assert "NO BOOK" in out and "mid 2.50" in out


def test_the_reporting_path_is_a_FUNCTION_and_not_inline_in_main():
    """It was inline, which is why a live Kraken run was the only way to reach
    it. If it is ever folded back into `main()` these pins go dead silently, so
    the structure is asserted and not just used."""
    mod = _script()
    assert callable(getattr(mod, "report_row", None))
    src = (REPO / "scripts" / "impact_measure.py").read_text(encoding="utf-8")
    assert 'for e in r["profile"]:' not in src, (
        "the unguarded profile iteration is back — that is the KeyError this "
        "row removed")
