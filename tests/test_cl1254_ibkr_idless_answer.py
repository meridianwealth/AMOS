"""F268 / CL-1254: an IBKR place-order answer that carries no order id is never booked
as a working order.

On HEAD, `LiveIBKRAdapter.submit_order` wrote `order_id` 'UNKNOWN' and `status`
'SUBMITTED' for any resolved answer without `order_id` or `id`. So a body that was an
error read as accepted, T2 journaled a SUBMIT_ACK under the sentinel and polled it,
and an `orderId` answer, which the confirmation resolver itself admits as an answer,
lost its id. The adapter now reads the id under either key. Where there is none it
raises a typed submit `VenueError` that says the order MAY exist. Both senders
already route that to their client-id lookup (bar loop: SUBMIT_UNKNOWN, CL-1189;
T2: SUBMIT_UNKNOWN, CL-536), never to a refusal and never to an acknowledgement.

Each plant is the fault; each twin is the same path, healthy. Research:
`research/R-F268-ibkr-idless-answer.md`.
"""
from __future__ import annotations

import pytest

from adaptive_apex.execution import venue_errors as ve
from adaptive_apex.execution.live_ibkr_adapter import LiveIBKRAdapter
from adaptive_apex.runtime.order_rejection import RejectionClass

REQ = {"symbol": "AMD.US", "side": "BUY", "quantity": 1, "client_order_id": "ab" * 16}


class _Market:
    def __init__(self, answer, replies=()):
        self.answer, self.replies, self.sent, self.asked = answer, list(replies), [], []

    def place_order(self, account_id, order):
        self.sent.append(order)
        return self.answer

    def reply(self, reply_id, confirmed=True):
        self.asked.append(reply_id)
        return self.replies.pop(0)


def _ibkr(market):
    a = LiveIBKRAdapter.__new__(LiveIBKRAdapter)
    a.market = market
    a.symbol_to_conid = {"AMD.US": "4391"}

    class _S:
        class cfg:
            account_id = "U1"
    a.state = _S()
    return a


def _raised(answer):
    m = _Market(answer)
    with pytest.raises(ve.VenueError) as info:
        _ibkr(m).submit_order(dict(REQ))
    assert len(m.sent) == 1                       # sent once, never re-sent here
    return info.value


@pytest.mark.parametrize("answer", [
    [{"error": "Order rejected: insufficient buying power"}],
    {"error": "Order rejected: insufficient buying power"},
], ids=["error-in-list", "error-bare-dict"])
def test_plant_an_error_body_is_never_booked_as_submitted(answer):
    err = _raised(answer)
    assert err.venue == "ibkr" and err.operation == ve.SUBMIT
    assert err.order_may_exist                    # unnamed vocabulary: looked up, not refused
    assert "insufficient buying power" in str(err)


@pytest.mark.parametrize("answer", [[], {}, None, [{}], [{"order_id": None}], [{"order_id": ""}],
                                    [{"order_status": "Submitted"}]],
                         ids=["empty-list", "empty-dict", "none", "empty-item", "null-id",
                              "blank-id", "status-only"])
def test_plant_an_answer_without_an_id_is_never_booked_as_submitted(answer):
    err = _raised(answer)
    assert err.order_may_exist and err.rejection_class == RejectionClass.AMBIGUOUS


def test_plant_an_orderid_answer_keeps_its_id():
    out = _ibkr(_Market([{"orderId": "77", "order_status": "Submitted"}])).submit_order(dict(REQ))
    assert out["order_id"] == "77" and out["status"] == "Submitted"


def test_plant_both_senders_read_the_raised_error_as_may_exist_never_as_decided():
    """bar_orders.send_all_then_poll and t2_live_run._live_order both branch on
    `refusal_of(exc).rejection_class in (PERMANENT, TRANSIENT)`: decided means
    SUBMIT_REFUSED and nothing to look for. An id-less answer must take the other arm."""
    for answer in ([{"error": "x"}], []):
        ref = ve.refusal_of(_raised(answer))
        assert ref.rejection_class not in (RejectionClass.PERMANENT, RejectionClass.TRANSIENT)
        assert ref.order_may_exist


def test_twin_an_acknowledgement_with_an_order_id_is_returned_as_before():
    out = _ibkr(_Market([{"order_id": "42", "order_status": "Submitted"}])).submit_order(dict(REQ))
    assert out["order_id"] == "42" and out["status"] == "Submitted" and out["filled"] is False


def test_twin_a_confirmation_question_then_an_acknowledgement_still_submits():
    m = _Market([{"id": "q1", "message": ["size warning"]}],
                replies=[[{"order_id": "43", "order_status": "PreSubmitted"}]])
    out = _ibkr(m).submit_order(dict(REQ))
    assert m.asked == ["q1"] and out["order_id"] == "43"


def test_plant_a_question_answered_with_an_error_is_not_booked():
    m = _Market([{"id": "q1", "message": ["size warning"]}], replies=[[{"error": "rejected"}]])
    with pytest.raises(ve.VenueError) as info:
        _ibkr(m).submit_order(dict(REQ))
    assert info.value.order_may_exist
