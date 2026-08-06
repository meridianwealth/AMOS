"""A position that is partly on — B3-3.

Covers `runtime/partial_position.py`, built 2026-08-06 (M14 Step 1).

**The dangerous limb is `may_complete`, not the arithmetic.** Recording a half
position as a whole one is a bookkeeping error reconciliation would catch.
Completing it on reconnect is an order sent against a holding nobody has
verified — G1-4's hazard reached through B3's door.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime.live_order_state import LiveOrder, LiveOrderBook
from adaptive_apex.runtime.partial_position import (
    EVENT_PARTIAL_POSITION,
    FILL_TOLERANCE,
    KNOWN_GAPS,
    FillState,
    assess_fill,
    assess_order,
)


@pytest.mark.parametrize("filled,state", [
    (0.0, FillState.NONE),
    (0.4, FillState.PARTIAL),
    (1.0, FillState.COMPLETE),
    (1.5, FillState.OVERFILLED),
])
def test_a_fill_is_judged_against_what_was_requested(filled, state):
    assert assess_fill("O1", 1.0, filled).state is state


def test_a_partial_records_what_is_outstanding_and_names_itself():
    verdict = assess_fill("ENTRY1", 1.0, 0.4)
    assert verdict.is_partial is True
    assert verdict.outstanding_qty == pytest.approx(0.6)
    assert verdict.filled_fraction == pytest.approx(0.4)
    assert verdict.event == EVENT_PARTIAL_POSITION
    assert "40.0% on" in verdict.summary()
    assert "NOT to be completed before reconciliation" in verdict.summary()


def test_a_partial_may_not_be_completed_before_reconciliation():
    """**B3-3's second limb.** The connection returning is not the venue having
    been consulted."""
    verdict = assess_fill("ENTRY1", 1.0, 0.4)
    assert verdict.may_complete(reconciled=False) is False
    assert verdict.may_complete(reconciled=True) is True


def test_only_a_partial_is_completable_at_all():
    """Nothing to complete on a full fill, and 'completing' an overfill would
    be sending an order to fix a venue fault."""
    for filled in (0.0, 1.0, 1.5):
        assert assess_fill("O1", 1.0, filled).may_complete(reconciled=True) is False


def test_an_overfill_is_not_filed_under_the_partial_event():
    """A different fault with a different remedy. Emitting PARTIAL_POSITION for
    it would misfile a venue error as a connectivity one."""
    verdict = assess_fill("O1", 1.0, 1.5)
    assert verdict.state is FillState.OVERFILLED
    assert verdict.event is None
    assert "OVERFILLED" in verdict.summary()
    assert verdict.outstanding_qty == 0.0


def test_a_rounding_shortfall_is_complete_not_a_permanent_partial():
    """Venues round. A position left permanently partial by a float artifact
    would block the book forever — this is a tolerance on equality, not on how
    much of a position may go missing."""
    assert assess_fill("O1", 1.0, 1.0 - FILL_TOLERANCE / 2).state is FillState.COMPLETE
    assert assess_fill("O1", 1.0, 0.999).state is FillState.PARTIAL, (
        "0.1% short is a real partial, not rounding")


def test_a_zero_request_is_refused_rather_than_answered_complete():
    """The question is meaningless, and answering COMPLETE would be a
    plausible-looking wrong answer."""
    with pytest.raises(ValueError):
        assess_fill("O1", 0.0, 0.0)


# ------------------------------------------------- against the real order book

def test_it_judges_a_real_LiveOrder_after_a_real_partial_fill():
    """The same path D2-3 drives: `apply_order_status` updates
    `filled_quantity` from a broker status dict."""
    book = LiveOrderBook()
    book.upsert(LiveOrder(order_id="ENTRY1", symbol="BTC-USD", venue="kraken",
                          side="BUY", quantity=1.0, status="SUBMITTED",
                          submitted_ts="2026-06-15T08:00:00Z"))
    book.apply_order_status({"order_id": "ENTRY1",
                             "status": {"status": "PARTIALLY_FILLED",
                                        "filled_quantity": 0.4}})

    verdict = assess_order(book.get("ENTRY1"))
    assert verdict.state is FillState.PARTIAL
    assert verdict.filled_qty == pytest.approx(0.4)
    assert verdict.outstanding_qty == pytest.approx(0.6)


def test_it_handles_the_dict_form_the_book_also_stores():
    """`apply_order_status` creates dicts for orders it has never seen, so both
    shapes live in the book and both are handled here rather than at every call
    site."""
    verdict = assess_order({"order_id": "O9", "quantity": 2.0,
                            "filled_quantity": 0.5})
    assert verdict.state is FillState.PARTIAL
    assert verdict.filled_fraction == pytest.approx(0.25)


def test_the_module_declares_what_it_does_not_do():
    assert len(KNOWN_GAPS) >= 3
    assert any("The remedy is refusal, not repair" in gap for gap in KNOWN_GAPS)
