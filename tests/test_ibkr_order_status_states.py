r"""`Y01 CP-ORDSTATUS` — three distinguishable states, proven on planted
responses because the live account has none.

**WHY PLANTED AND NOT LIVE, on the record.** With the gateway authenticated on
2026-10-01, `/iserver/account/orders` returned 0 and `/iserver/account/trades`
returned 0: there is no terminal order anywhere in this account for a FILLED or
CANCELLED lookup to be demonstrated against (addendum 471). Placing one to
manufacture the evidence was not done and was not asked for. Under the ruled
build method the fix is built, wired and proven on a planted pass, and live
confirmation is a stated gap until a terminal order exists.

**THE DEFECT.** `get_order_status` searched `list_open_orders()` only, so all
three of the row's named states — never-existed, already-terminal and
lookup-failed — returned the same `{"status": "UNKNOWN"}`.

**THE ROOT, which is upstream of the method the row names.**
`_order_status_row` wrapped its request in a bare `except Exception: pass`, so a
timed-out request returned `{}` — the identical value to a successful request
that found nothing. The information needed to tell two of the three states apart
was destroyed before `get_order_status` ever ran.
"""
from __future__ import annotations

import pytest

from adaptive_apex.connectors.ibkr_adapter import IBKRConfig
from adaptive_apex.connectors.ibkr_state_provider import IBKRStateConfig
from adaptive_apex.execution.live_ibkr_adapter import LiveIBKRAdapter


class _Resp:
    def __init__(self, status_code=200, json_data=None, raises=None):
        self.status_code = status_code
        self._json = json_data
        self._raises = raises
        self.text = ""

    def json(self):
        if self._raises:
            raise self._raises
        return self._json


def _adapter():
    return LiveIBKRAdapter(
        IBKRConfig(gateway_url="https://localhost:5000"),
        IBKRStateConfig(gateway_url="https://localhost:5000", account_id="U123"),
        {"ISUS": "59731455"})


def _plant(monkeypatch, adapter, *, status_resp=None, status_exc=None,
           open_orders=()):
    """Plant the two sources `_lookup_order` consults."""
    def _get(*_a, **_k):
        if status_exc is not None:
            raise status_exc
        return status_resp if status_resp is not None else _Resp(404, {})
    monkeypatch.setattr(adapter.state.s, "get", _get)
    monkeypatch.setattr(adapter, "list_open_orders",
                        lambda symbol=None: list(open_orders))


# ---------------------------------------------------------------- the DoD

@pytest.mark.parametrize("venue_status", ["Filled", "Cancelled", "Inactive",
                                          "Rejected", "FILLED", "cancelled"])
def test_a_terminal_order_resolves_to_its_TERMINAL_STATUS_not_unknown(
        monkeypatch, venue_status):
    """**The row's Definition of Done.** This is the case that could not
    previously be answered at all: a terminal order is absent from the open
    list by definition, so the old implementation returned UNKNOWN for every
    order that had actually completed. Case is varied because the venue is not
    consistent about it."""
    a = _adapter()
    _plant(monkeypatch, a, status_resp=_Resp(
        200, {"order_id": "77", "order_status": venue_status,
              "average_price": "8201.0"}))
    st = a.get_order_status("77")
    assert st["status"] == venue_status
    assert st["lifecycle"] == "terminal"
    assert st["status"] != "UNKNOWN"


def test_a_live_order_reads_live_and_keeps_its_venue_status(monkeypatch):
    a = _adapter()
    _plant(monkeypatch, a, status_resp=_Resp(
        200, {"order_id": "88", "order_status": "Submitted"}))
    st = a.get_order_status("88")
    assert st["lifecycle"] == "live"
    assert st["status"] == "Submitted"


# ------------------------------------------- the pair that WAS one value

def test_NEVER_EXISTED_and_LOOKUP_FAILED_are_DISTINGUISHABLE(monkeypatch):
    """**The conflation, pinned.** These two called for opposite actions and
    returned the identical value. Never-existed means stop and look upstream;
    lookup-failed means ask again. A test that only checked "not UNKNOWN"
    would pass with both collapsed into one new word, so they are compared to
    each other and not merely to the old sentinel."""
    a = _adapter()

    _plant(monkeypatch, a, status_resp=_Resp(404, {}), open_orders=())
    absent = a.get_order_status("missing")

    _plant(monkeypatch, a, status_exc=TimeoutError("read timed out"))
    failed = a.get_order_status("missing")

    assert absent["lifecycle"] == "never_existed"
    assert failed["lifecycle"] == "lookup_failed"
    assert absent["lifecycle"] != failed["lifecycle"]
    assert absent["status"] != failed["status"]


def test_a_lookup_failure_CARRIES_ITS_REASON(monkeypatch):
    """A state nobody can act on is barely better than the conflation. The
    reason distinguishes a timeout from an HTTP error from an unparseable
    body, which is what decides whether retrying is sensible."""
    a = _adapter()

    _plant(monkeypatch, a, status_exc=TimeoutError("read timed out"))
    assert "TimeoutError" in a.get_order_status("x")["reason"]

    _plant(monkeypatch, a, status_resp=_Resp(503, {}))
    assert "HTTP 503" in a.get_order_status("x")["reason"]

    _plant(monkeypatch, a, status_resp=_Resp(200, None,
                                             raises=ValueError("not json")))
    assert "unparseable" in a.get_order_status("x")["reason"]


def test_a_404_is_the_venue_ANSWERING_and_is_never_a_failure(monkeypatch):
    """Treating 404 as a failure would push every genuinely-absent order into
    lookup_failed and re-create the conflation facing the other way."""
    a = _adapter()
    _plant(monkeypatch, a, status_resp=_Resp(404, {}))
    assert a.get_order_status("nope")["lifecycle"] == "never_existed"


def test_the_open_list_still_answers_when_the_status_endpoint_cannot(
        monkeypatch):
    """The old path is kept as a fallback, not replaced."""
    a = _adapter()
    _plant(monkeypatch, a, status_resp=_Resp(404, {}),
           open_orders=[{"orderId": "55", "order_status": "PreSubmitted"}])
    st = a.get_order_status("55")
    assert st["lifecycle"] == "live"
    assert st["order_id"] == "55"


def test_an_open_list_that_itself_fails_is_a_LOOKUP_FAILURE_not_an_absence(
        monkeypatch):
    """Both sources have to fail honestly, or the conflation returns through
    the fallback."""
    a = _adapter()

    def _boom(symbol=None):
        raise ConnectionError("gateway gone")
    monkeypatch.setattr(adapter_get := a, "list_open_orders", _boom)
    monkeypatch.setattr(a.state.s, "get", lambda *x, **k: _Resp(404, {}))
    st = a.get_order_status("55")
    assert st["lifecycle"] == "lookup_failed"
    assert "open-order list unavailable" in st["reason"]


# ------------------------------------- what must NOT have changed

def test_order_status_row_still_collapses_both_failures_for_await_fill(
        monkeypatch):
    """**Deliberately unchanged.** `_await_fill` polls `_order_status_row` in a
    loop and SHOULD keep polling through a transient failure, so collapsing
    absent and lookup_failed to `{}` is correct THERE and wrong in
    `get_order_status`. If this ever starts raising, `_await_fill` stops
    tolerating a blip mid-poll."""
    a = _adapter()
    _plant(monkeypatch, a, status_exc=TimeoutError("boom"))
    assert a._order_status_row("1") == {}
    _plant(monkeypatch, a, status_resp=_Resp(404, {}))
    assert a._order_status_row("1") == {}


def test_no_handler_in_the_lookup_SWALLOWS_its_exception():
    """The root cause, asserted on the PARSE TREE and not on the text.

    A bare handler whose whole body is `pass` is what made two of the three
    states the same value, and a behavioural test cannot see it return if
    someone re-adds it around a different call.

    **Written against the AST on the second attempt, deliberately.** The first
    version grepped the source for the phrase and failed on this module's own
    docstring, which QUOTES the defect while explaining it — the same trap the
    2026-09-30 handover recorded ("testing prose is not testing behaviour").
    A string search cannot tell a defect from its description; the tree can.
    """
    import ast
    import inspect
    import textwrap

    fn = ast.parse(textwrap.dedent(
        inspect.getsource(LiveIBKRAdapter._lookup_order))).body[0]
    handlers = [h for h in ast.walk(fn) if isinstance(h, ast.ExceptHandler)]
    assert handlers, "the lookup catches nothing — it cannot report a failure"
    for h in handlers:
        body = [s for s in h.body if not (isinstance(s, ast.Expr)
                                          and isinstance(s.value, ast.Constant))]
        assert not all(isinstance(s, ast.Pass) for s in body), (
            f"the handler at line {h.lineno} swallows its exception; that is "
            "how never-existed and lookup-failed became the same value")
        assert any(isinstance(s, ast.Return) for s in body), (
            f"the handler at line {h.lineno} does not return an outcome")
