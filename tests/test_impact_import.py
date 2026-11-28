r"""`G12 CP-IMPACT-IMPORT` — one implementation of the piecewise impact rule.

The row's pin: *"the script imports it and its figures are unchanged (measured:
they already agree, 83.7521 and 1.0000)."*

**THE PIN CANNOT BE VERIFIED THE WAY IT IS WORDED, and that is recorded rather
than glossed.** Checked 2026-09-26: neither 83.7521 nor 1.0000 appears in
`artifacts/break_impact_answer.json` any more, because that script fetches
Kraken's LIVE order book and the artifact has been regenerated since addendum 371
measured them. "Re-run and compare" therefore cannot verify this row, and quoting
those numbers today would be quoting a measurement nobody can reproduce.

What holds instead is stronger and deterministic: **the two implementations agree
on ANY book.** Proven over 4,000 random books by
`scripts/mc_impact_import.py`, including the boundary drawn on purpose; the named
cases are here.
"""
from __future__ import annotations

import pathlib

import pytest

from adaptive_apex.execution import impact_estimate as ie

SCRIPT = (pathlib.Path(__file__).resolve().parents[1]
          / "scripts" / "break_impact_answer.py")

#: One level of 10 units at 100.5, against a mid of 100 — so the touch holds
#: USD 1,005 and the ask sits 50 bps above the mid.
ASKS = [(100.5, 10.0), (101.0, 20.0), (102.0, 50.0)]
MID = 100.0
SPREAD_BPS = 100.0
TOP = ASKS[0][0] * ASKS[0][1]


def _frozen_inline(notional):
    """The expression the script carried before the import."""
    half_spread = SPREAD_BPS / 2.0
    w = ie.walk_the_book(ASKS, notional, mid=MID)
    return half_spread if notional <= TOP else w["impact_vs_mid_bps"]


def _module(notional):
    return ie.piecewise_impact_bps(notional=notional, levels=ASKS, mid=MID,
                                   spread_bps=SPREAD_BPS)


# ───────────────────────────────── there is now exactly one implementation

def test_the_script_imports_the_rule_and_no_longer_re_derives_it():
    src = SCRIPT.read_text(encoding="utf-8")
    assert "piecewise_impact_bps," in src or "piecewise_impact_bps\n" in src, \
        "the script must import the rule"
    assert "piecewise = piecewise_impact_bps(" in src
    # the old expression survives ONLY inside the comment that records it
    live = [ln for ln in src.splitlines()
            if "half_spread if n <= top" in ln and not ln.strip().startswith("#")]
    assert not live, live


def test_the_two_forms_agree_across_the_size_range():
    for notional in (1.0, 100.0, TOP * 0.5, TOP, TOP * 1.5, 5_000.0, 1e6):
        assert _module(notional)["impact_bps"] == _frozen_inline(notional), notional


# ───────────────────────────────── the boundary is the whole rule

def test_at_the_boundary_exactly_the_half_spread_branch_is_taken():
    """`<=`, not `<`. An order that exactly fills the resting quantity pays the
    half-spread."""
    got = _module(TOP)
    assert got["impact_bps"] == SPREAD_BPS / 2.0
    assert got["regime"] == "inside the touch"


def test_the_boundary_bug_is_PARTLY_SILENT_which_is_why_one_copy_matters():
    """**Measured by the plant, not reasoned about.**

    `--plant-strict-boundary` (`<` for `<=`) fails 317 of 390 boundary worlds,
    not all 390: when the first ask sits exactly a half-spread above the mid, the
    WALKED cost of precisely the touch quantity EQUALS the half-spread, so the
    two branches return the same number and the bug is invisible. A rule with two
    implementations can therefore disagree on one input and look fine on most of
    them — which is the argument for this row.
    """
    # a book whose first ask IS a half-spread above mid: the two branches agree
    agree_asks = [(MID * (1 + SPREAD_BPS / 2e4), 10.0)]
    top = agree_asks[0][0] * agree_asks[0][1]
    walked = ie.walk_the_book(agree_asks, top, mid=MID)["impact_vs_mid_bps"]
    assert walked == pytest.approx(SPREAD_BPS / 2.0, rel=1e-12)

    # and one where they do NOT: the ask is far above the mid
    wide_asks = [(MID * 1.05, 10.0)]
    wide_top = wide_asks[0][0] * wide_asks[0][1]
    wide_walk = ie.walk_the_book(wide_asks, wide_top, mid=MID)["impact_vs_mid_bps"]
    assert wide_walk != pytest.approx(SPREAD_BPS / 2.0, rel=1e-6)


# ───────────────────────────────── what the import adds beyond de-duplication

def test_an_empty_book_is_a_named_refusal_and_not_an_index_error():
    """The inline form raised `IndexError` off `book["asks"][0]`, which reads as
    a crash rather than as a refusal to price. **This is what the import adds
    that the pin does not require.**"""
    with pytest.raises(ie.ImpactMisuse) as exc:
        ie.piecewise_impact_bps(notional=1.0, levels=[], mid=MID,
                                spread_bps=SPREAD_BPS)
    assert "not a zero impact" in str(exc.value)
    with pytest.raises(IndexError):
        [][0][0]                          # what the inline form did


def test_the_regime_and_the_touch_notional_are_reported_not_just_the_number():
    got = _module(TOP * 2)
    assert got["regime"] == "walks the book"
    assert got["top_of_book_notional"] == TOP
    assert "walk" in got["basis"]


def test_the_touch_is_the_ask_sides_first_level():
    assert _module(1.0)["top_of_book_notional"] == ASKS[0][0] * ASKS[0][1]


# ───────────────────────────────── the gate's plants

@pytest.mark.parametrize("flags,expect_red", [
    ([], False),
    (["--plant-strict-boundary"], True),
    (["--plant-full-spread"], True),
    (["--plant-bid-side-touch"], True),
])
def test_the_mc_gate_plants_fire(flags, expect_red):
    import subprocess
    import sys
    out = subprocess.run(
        [sys.executable, "scripts/mc_impact_import.py",
         "--worlds", "400", "--seed", "20260926", *flags],
        capture_output=True, text=True)
    assert (out.returncode != 0) is expect_red, out.stdout[-900:]
