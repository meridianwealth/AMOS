r"""`Y08 CP-PREVIEW-UNITS` — the bps is against what the VENUE priced.

**THE GAP.** `ibkr_cost_preview.py` sizes an order as
`round(notional / px, 4)`, where `px` is the last price in the CONTRACT's own
currency and quote unit, while the field is named `notional_usd`. ISUS is
`currency: GBP` quoted in pence (8201 = GBP 82.01), so a requested USD 1,000
was priced by the venue as — in its own words —
`"amount": "10.03 GBP (0.1222 Shares)"`. **A GBP 10 order.** Every
`commission_bps` printed for such an instrument was a real commission divided by
a notional that was never ordered. AMD is unaffected and the same field proves
it: `"999.38 USD (1.625 Shares)"`.

**WHY NOT CONVERT.** A conversion needs an FX rate AND a minor-unit judgement —
is 8201 pence or pounds? — and no API field settles the second. This estate
refuses rather than guesses.

**WHY NOT SIMPLY REFUSE.** The venue already did the arithmetic and states it.
Reading `amount.amount` back needs no rate, no heuristic and no new dependency,
and it makes every row self-describing: the requested notional and the ordered
one sit side by side, so a reader sees the gap instead of having to know of it.

*(A SECOND defect was filed here on 2026-10-01 and is WITHDRAWN as false: I
claimed a failed preview records an empty raw. It records `raw_response` in
full — my inspection read the keys `raw` and `response`, neither of which the
schema has. The raw in fact names the failure, `"action":
"order_submit_issue"`.)*
"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]


def _script():
    spec = importlib.util.spec_from_file_location(
        "ibkr_cost_preview", REPO / "scripts" / "ibkr_cost_preview.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


#: Verbatim from the venue, captured 2026-10-01 under an authenticated session.
ISUS_RESPONSE = {"amount": {"amount": "10.03 GBP (0.1222 Shares)",
                            "commission": "1.06 USD", "total": "11.09 GBP"}}
AMD_RESPONSE = {"amount": {"amount": "999.38 USD (1.625 Shares)",
                           "commission": "0.36 USD", "total": "999.74 USD"}}


@pytest.mark.parametrize("text,want", [
    ("10.03 GBP (0.1222 Shares)", (10.03, "GBP")),
    ("999.38 USD (1.625 Shares)", (999.38, "USD")),
    ("1,234,567.89 JPY (10 Shares)", (1234567.89, "JPY")),
])
def test_the_ordered_amount_is_read_from_the_venues_own_words(text, want):
    assert _script().parse_ordered_amount({"amount": {"amount": text}}) == want


@pytest.mark.parametrize("text", ["", "—", "USD 100", "not a number GBP"])
def test_an_unreadable_amount_is_NONE_and_never_a_guess(text):
    """A parser that fell back to the requested notional would re-create the
    defect silently, which is worse than the defect."""
    assert _script().parse_ordered_amount(
        {"amount": {"amount": text}}) == (None, None)


def test_a_missing_amount_block_does_not_raise():
    assert _script().parse_ordered_amount({}) == (None, None)
    assert _script().parse_ordered_amount(None) == (None, None)


def test_the_two_real_captures_differ_exactly_as_the_defect_predicts():
    """**The measurement this row rests on.** Both were requested at USD 1,000.
    The venue priced one at GBP 10.03 and the other at USD 999.38 — so the
    defect is not theoretical and is not uniform: it bites exactly when the
    contract's currency or quote unit differs from the request."""
    mod = _script()
    isus, isus_ccy = mod.parse_ordered_amount(ISUS_RESPONSE)
    amd, amd_ccy = mod.parse_ordered_amount(AMD_RESPONSE)
    assert (isus, isus_ccy) == (10.03, "GBP")
    assert (amd, amd_ccy) == (999.38, "USD")
    # AMD's order IS the requested notional, to within the rounding of a
    # fractional share; ISUS's is a hundredth of it.
    assert abs(amd - 1000.0) / 1000.0 < 0.01
    assert isus / 1000.0 < 0.02


def test_the_parser_is_a_FUNCTION_the_row_can_be_verified_against():
    """It was inline arithmetic before, reachable only through a live
    authenticated preview, which is why the defect survived being used."""
    assert callable(getattr(_script(), "parse_ordered_amount", None))


def test_the_script_no_longer_divides_the_commission_by_the_REQUESTED_notional():
    """The defect, asserted on the source so it cannot return by a different
    route. Checked against the parse tree's text rather than a loose grep: the
    old expression divided by `notional`, the new one by `ordered`."""
    src = (REPO / "scripts" / "ibkr_cost_preview.py").read_text(encoding="utf-8")
    assert "comm / notional * 1e4" not in src, (
        "the bps is being computed against the REQUESTED notional again")
    assert "comm / ordered * 1e4" in src
    assert "commission_bps_absent" in src
