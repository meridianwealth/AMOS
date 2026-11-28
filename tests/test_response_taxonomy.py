r"""HC-DQ-1: four buckets, keyed on the triple and never on status class.

Register row D01. The pin: **"REFUSAL (Binance 400/-1121; Kraken 200+error;
Binance 200+[]) is NEVER a ticket; THROTTLE honours Retry-After; QUOTA is a
resource reading; FAULT tickets."** Every clause is below, and the three
named REFUSAL shapes are exactly the three this estate measured.

WHY THE KEY IS THE TRIPLE
===========================
**Two of the three measured refusal shapes arrive on HTTP 200.** A
classifier keyed on status class would call them successes — Kraken *"does
not use HTTP status as a fault channel at all"*.
"""

from __future__ import annotations

import io
import urllib.error

import pytest

from adaptive_apex.data_vendors.refusal import (
    RefusalRecord, refusal_from_exception, refusal_from_response,
)
from adaptive_apex.data_vendors.response_taxonomy import (
    BUCKETS, FAULT, NEVER_A_TICKET, QUOTA, REFUSAL, RULES, THROTTLE,
    classify, is_ticketable, taxonomy_line,
)


def _rec(vendor, status, code, **kw) -> RefusalRecord:
    return RefusalRecord(vendor=vendor, http_status=status, body_code=code,
                         symbol="X", interval="1h", detail="d",
                         classified=True, **kw)


# --------------------------------------------------------------------------
# THE THREE MEASURED REFUSAL SHAPES — the pin names all three
# --------------------------------------------------------------------------

def test_binance_400_with_minus_1121_is_a_refusal():
    exc = urllib.error.HTTPError(
        "u", 400, "Bad Request", {}, io.BytesIO(b'{"code":-1121}'))
    r = refusal_from_exception(exc, vendor="binance", symbol="FHE-USD.CC",
                               interval="4h")
    c = classify(r)
    assert c.bucket == REFUSAL and c.tickets is False


def test_kraken_200_with_an_error_body_is_a_refusal():
    """**The reason the key is the triple.** Status 200, and not a success."""
    r = refusal_from_response('{"error":["EQuery:Unknown asset pair"]}',
                              vendor="kraken", symbol="XBTUSD",
                              interval="1h")
    assert r.http_status == 200
    c = classify(r)
    assert c.bucket == REFUSAL
    assert "does not use HTTP status" in c.reason


def test_binance_200_with_an_empty_list_is_a_refusal():
    r = refusal_from_response("[]", vendor="binance", symbol="X-USD.CC",
                              interval="15m")
    assert r.http_status == 200
    assert classify(r).bucket == REFUSAL


def test_a_refusal_is_never_a_ticket():
    """287 unlisted symbols filing 287 tickets is the alert-fatigue
    failure the SRE Workbook prices. There is nothing to fix."""
    for r in (_rec("binance", 400, "-1121"),
              _rec("kraken", 200, "EQuery:Unknown asset pair"),
              _rec("binance", 200, "EMPTY_LIST"),
              _rec("eodhd", 404, None)):
        assert classify(r).bucket == REFUSAL
        assert is_ticketable(r) is False


# --------------------------------------------------------------------------
# THROTTLE, QUOTA, FAULT
# --------------------------------------------------------------------------

def test_throttle_carries_retry_after_verbatim():
    """**Read off a real HTTPError's headers, not set on the record.**

    The first draft of this test poked `retry_after` onto a frozen record
    with `object.__setattr__`, and the field did not exist — so the
    classifier was reading something no production record could ever
    carry. The clause would have been true in the tests and dead in the
    estate. `refusal_from_exception` now takes the header.
    """
    import email.message
    headers = email.message.Message()
    headers["Retry-After"] = "30"
    exc = urllib.error.HTTPError("u", 429, "Too Many", headers,
                                 io.BytesIO(b""))
    r = refusal_from_exception(exc, vendor="binance", symbol="X",
                               interval="1h")
    assert r.retry_after == "30", "the header never reached the record"
    c = classify(r)
    assert c.bucket == THROTTLE and c.retry_after == "30"
    assert is_ticketable(r) is False


def test_a_vendor_that_sends_no_retry_after_yields_none():
    """Absent is None, never a fabricated delay."""
    exc = urllib.error.HTTPError("u", 429, "Too Many", {}, io.BytesIO(b""))
    r = refusal_from_exception(exc, vendor="binance", symbol="X",
                               interval="1h")
    assert r.retry_after is None
    assert classify(r).retry_after is None


def test_retry_after_is_only_carried_on_throttle():
    """A REFUSAL that happened to arrive with the header must not look
    like something worth retrying."""
    exc = urllib.error.HTTPError("u", 400, "Bad", {},
                                 io.BytesIO(b'{"code":-1121}'))
    r = refusal_from_exception(exc, vendor="binance", symbol="X",
                               interval="1h")
    c = classify(r)
    assert c.bucket == REFUSAL and c.retry_after is None


def test_throttle_is_a_scheduling_fact_not_permanent_unavailability():
    """Addendum 383's hazard: a rate limit read as a permanent verdict
    would have blacklisted 287 instruments."""
    assert classify(_rec("binance", 429, None)).bucket == THROTTLE
    assert classify(_rec("kraken", None,
                         "EAPI:Rate limit exceeded")).bucket == THROTTLE


def test_a_vendor_with_no_rules_still_throttles_on_429():
    """The one case where the status class IS the answer, kept as a named
    exception rather than a silent general rule."""
    c = classify(_rec("brand_new_vendor", 429, None))
    assert c.bucket == THROTTLE and "generic rule" in c.reason


def test_quota_is_a_resource_reading_not_a_fault():
    """The system is working exactly as bought."""
    c = classify(_rec("eodhd", 402, None))
    assert c.bucket == QUOTA and c.tickets is False


def test_only_fault_tickets():
    assert set(NEVER_A_TICKET) == {REFUSAL, THROTTLE, QUOTA}
    assert is_ticketable(_rec("eodhd", 500, None)) is True


# --------------------------------------------------------------------------
# FAULT IS THE DEFAULT, AND THAT IS THE DESIGN
# --------------------------------------------------------------------------

def test_an_unrecognised_shape_is_a_fault_never_a_refusal():
    """**Guessing an unknown shape is benign is how a real outage reads as
    a missing symbol.** A taxonomy whose unknown bucket is benign hides
    every shape nobody anticipated."""
    c = classify(_rec("binance", 503, None))
    assert c.bucket == FAULT
    assert "loudest" in c.reason


def test_an_unknown_vendor_is_a_fault():
    assert classify(_rec("nobody", 200, "weird")).bucket == FAULT


def test_an_unclassifiable_record_is_a_fault():
    """HC-DQ-0 hands over `classified=False` with no status and no code.
    That must not become a benign no."""
    r = refusal_from_exception(TimeoutError("timed out"), vendor="eodhd",
                               symbol="AMD.US", interval="1h")
    assert r.classified is False
    assert classify(r).bucket == FAULT and is_ticketable(r) is True


# --------------------------------------------------------------------------
# THE KEY, AND ITS PRECEDENCE
# --------------------------------------------------------------------------

def test_status_class_alone_never_decides():
    """Same status, different buckets, because the body differs — and the
    reverse. If status class were the key neither pair could exist."""
    assert classify(_rec("kraken", 200,
                         "EQuery:Unknown asset pair")).bucket == REFUSAL
    assert classify(_rec("kraken", 200,
                         "EAPI:Rate limit exceeded")).bucket == THROTTLE
    assert classify(_rec("eodhd", 404, None)).bucket == REFUSAL
    assert classify(_rec("eodhd", 402, None)).bucket == QUOTA


def test_a_specific_rule_wins_over_a_vendors_wildcard():
    """A vendor's one-off code must not be swallowed by its own
    catch-all."""
    assert classify(_rec("kraken", 200,
                         "EAPI:Rate limit exceeded")).bucket == THROTTLE


def test_every_bucket_is_reachable():
    """A bucket nothing can produce is a comment pretending to be code."""
    seen = {classify(_rec("binance", 400, "-1121")).bucket,
            classify(_rec("binance", 429, None)).bucket,
            classify(_rec("eodhd", 402, None)).bucket,
            classify(_rec("nobody", 999, None)).bucket}
    assert seen == set(BUCKETS)


def test_every_declared_rule_names_a_real_bucket():
    for vendor, rules in RULES.items():
        for _status, _code, bucket, reason in rules:
            assert bucket in BUCKETS, (vendor, bucket)
            assert reason.strip(), (vendor, bucket)


def test_the_report_line_states_the_key_and_what_tickets():
    line = taxonomy_line({REFUSAL: 287, THROTTLE: 2, QUOTA: 0, FAULT: 1})
    assert "REFUSAL 287" in line and "FAULT 1" in line
    assert "never status class alone" in line
    assert "Only FAULT tickets" in line
