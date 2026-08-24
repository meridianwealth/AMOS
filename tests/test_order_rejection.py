"""Rejection classification and retry accounting.

**THE FAILURE MODE THIS FILE IS WRITTEN AGAINST.** A classifier is almost all
lookup, and a lookup assertion that never meets an unrecognised input has not
been exercised. The natural test — "a known permanent reason classifies
permanent" — is satisfied by a function that returns PERMANENT always. So
every claim below is checked in BOTH directions, and the UNMAPPED path gets
more attention than the two mapped ones, because it is the one carrying the
design decision.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime.order_rejection import (
    MAX_RETRY_ATTEMPTS,
    PERMANENT_REASONS,
    RETRY_EXHAUSTED,
    TRANSIENT_REASONS,
    AMBIGUOUS_REASONS,
    AMBIGUOUS_RESPONSE,
    ORDER_STATE_UNKNOWN,
    UNMAPPED_REJECTION,
    OrderRejectionMisuse,
    RejectionClass,
    RejectionLedger,
    classify_rejection,
    normalise_reason,
)


def test_the_three_classes_are_reachable_and_distinct():
    assert classify_rejection("INSUFFICIENT_FUNDS") is RejectionClass.PERMANENT
    assert classify_rejection("RATE_LIMITED") is RejectionClass.TRANSIENT
    assert classify_rejection("SOMETHING_NOBODY_HAS_SEEN") is RejectionClass.UNCLASSIFIED


def test_an_unknown_reason_is_unmapped_and_not_quietly_transient():
    """**THE DESIGN DECISION, PINNED.** A two-way classifier must guess on an
    unknown reason and both guesses are harmful: transient retries an order
    the venue will refuse forever; permanent abandons one that would have
    succeeded. This asserts the third class exists rather than a default."""
    for unknown in ("ACCOUNT_FROZEN_PENDING_REVIEW", "ERR_9917", "nonsense"):
        klass = classify_rejection(unknown)
        assert klass is RejectionClass.UNCLASSIFIED
        assert klass is not RejectionClass.TRANSIENT
        assert klass is not RejectionClass.PERMANENT


def test_a_rejection_with_no_reason_at_all_is_unmapped_not_permanent():
    """Silence from the venue is not a permanent refusal. Reporting it as one
    would abandon an order on no evidence."""
    assert classify_rejection(None) is RejectionClass.UNCLASSIFIED
    assert classify_rejection("") is RejectionClass.UNCLASSIFIED
    assert classify_rejection("   ") is RejectionClass.UNCLASSIFIED


def test_normalisation_does_not_guess_synonyms():
    """**The deliberate non-feature.** "insufficient balance" is NOT read as
    INSUFFICIENT_FUNDS. Synonym-guessing is how a permanent refusal gets
    retried forever under a name nobody checked."""
    assert normalise_reason("rate limited") == "RATE_LIMITED"
    assert normalise_reason("Service-Unavailable") == "SERVICE_UNAVAILABLE"
    # Same MEANING, different string — and it must not be mapped.
    assert classify_rejection("insufficient balance") is RejectionClass.UNCLASSIFIED
    assert classify_rejection("insufficient funds") is RejectionClass.PERMANENT


def test_the_two_vocabularies_do_not_overlap():
    """A reason in both sets would classify by dict order — a silent
    coin-flip on whether an order is retried."""
    assert not (PERMANENT_REASONS & TRANSIENT_REASONS)


# ------------------------------------------------------ the retry accounting

def test_a_permanent_rejection_never_consumes_a_retry():
    """D3-1's own words: *"Retry count remains zero for permanent
    rejections."* A property of the counter, not a check performed later."""
    led = RejectionLedger()
    for _ in range(5):
        v = led.observe_rejection("o1", "UNAUTHORIZED")
        assert v.rejection_class is RejectionClass.PERMANENT
        assert v.retry_count == 0
        assert v.may_retry is False
        assert v.is_retryable_class is False
    assert led.retry_count("o1") == 0


def test_an_unmapped_rejection_never_consumes_a_retry_and_is_never_retried():
    """D3-4: *"Unclassified rejections are not retried, and the unmapped
    reason is recorded."* Both limbs."""
    led = RejectionLedger()
    v = led.observe_rejection("o1", "ERR_9917")
    assert v.may_retry is False
    assert v.retry_count == 0
    assert UNMAPPED_REJECTION in v.events
    assert led.unmapped_seen() == {"ERR_9917": 1}


def test_transient_retries_are_bounded_and_exhaustion_is_an_event():
    """D3-2: within the bound, and *"exhaustion is recorded rather than
    silent"*. A policy that merely stops is indistinguishable from one that
    never started."""
    led = RejectionLedger(max_attempts=3)
    seen = []
    for _ in range(3):
        v = led.observe_rejection("o1", "RATE_LIMITED")
        seen.append(v)
    assert [v.retry_count for v in seen] == [1, 2, 3]
    assert [v.may_retry for v in seen] == [True, True, False]
    assert RETRY_EXHAUSTED not in seen[0].events
    assert RETRY_EXHAUSTED not in seen[1].events
    assert RETRY_EXHAUSTED in seen[2].events


def test_retries_are_counted_per_order_not_globally():
    """A shared counter would exhaust an order that had never been rejected."""
    led = RejectionLedger()
    # THROTTLED, not TIMEOUT: a timeout has been AMBIGUOUS since 2026-08-21
    # and spends no attempt, so it cannot demonstrate per-order counting.
    led.observe_rejection("o1", "THROTTLED")
    led.observe_rejection("o1", "THROTTLED")
    assert led.retry_count("o1") == 2
    assert led.retry_count("o2") == 0
    assert led.observe_rejection("o2", "THROTTLED").retry_count == 1


def test_is_retryable_class_is_separate_from_may_retry():
    """A caller conflating them could not tell "this kind of refusal is
    hopeless" from "this one has run out of tries" — D3-1 and D3-2 ask about
    those separately."""
    led = RejectionLedger(max_attempts=1)
    v = led.observe_rejection("o1", "RATE_LIMITED")
    assert v.is_retryable_class is True     # the CLASS permits retrying
    assert v.may_retry is False             # the attempts do not


def test_a_zero_attempt_policy_is_coherent_but_a_negative_one_is_not():
    led = RejectionLedger(max_attempts=0)
    v = led.observe_rejection("o1", "THROTTLED")
    assert v.may_retry is False and RETRY_EXHAUSTED in v.events
    with pytest.raises(OrderRejectionMisuse, match="negative"):
        RejectionLedger(max_attempts=-1)


def test_an_unidentified_order_is_refused_rather_than_pooled():
    led = RejectionLedger()
    with pytest.raises(OrderRejectionMisuse, match="empty order id"):
        led.observe_rejection("", "THROTTLED")


def test_unmapped_reasons_accumulate_as_evidence():
    """**The half no oracle asks for.** This is how the vocabularies earn new
    members — from observed venue behaviour with the string on the record."""
    led = RejectionLedger()
    led.observe_rejection("o1", "ERR_9917")
    led.observe_rejection("o2", "ERR_9917")
    led.observe_rejection("o3", "ACCOUNT_UNDER_REVIEW")
    assert led.unmapped_seen() == {"ERR_9917": 2, "ACCOUNT_UNDER_REVIEW": 1}
    # A mapped reason must never appear here, or the evidence trail would
    # suggest the vocabulary needs a member it already has.
    led.observe_rejection("o4", "RATE_LIMITED")
    led.observe_rejection("o5", "UNAUTHORIZED")
    assert "RATE_LIMITED" not in led.unmapped_seen()
    assert "UNAUTHORIZED" not in led.unmapped_seen()


def test_the_ledger_reads_no_clock_and_holds_no_orders():
    """Determinism, and the R-002 boundary. `LiveOrderBook` owns orders; a
    second store here is the defect this programme exists to remove."""
    import inspect

    from adaptive_apex.runtime import order_rejection

    src = inspect.getsource(order_rejection)
    for forbidden in ("time.time", "datetime.now", "utcnow", "random."):
        assert forbidden not in src, f"{forbidden} in a decision path"
    led = RejectionLedger()
    led.observe_rejection("o1", "THROTTLED")
    assert not hasattr(led, "orders")
    # Same inputs, same verdicts — twice, from independent ledgers.
    a = RejectionLedger().observe_rejection("o1", "THROTTLED")
    b = RejectionLedger().observe_rejection("o1", "THROTTLED")
    assert a == b


def test_the_default_bound_is_the_stated_one():
    assert MAX_RETRY_ATTEMPTS == 3


# ═════════ the fourth state, added 2026-08-21 when D3's oracles were read

def test_an_ambiguous_response_is_not_a_rejection_with_an_unknown_reason():
    """**THE DISTINCTION THE FOURTH STATE EXISTS FOR.** An UNCLASSIFIED
    rejection is one whose GROUNDS are unknown — the order is definitely dead.
    An AMBIGUOUS one is a response whose OUTCOME is unknown: the order might
    be working right now."""
    assert classify_rejection("CONNECTION_LOST") is RejectionClass.AMBIGUOUS
    assert classify_rejection("ERR_9917") is RejectionClass.UNCLASSIFIED
    assert not (AMBIGUOUS_REASONS & PERMANENT_REASONS)
    assert not (AMBIGUOUS_REASONS & TRANSIENT_REASONS)


def test_an_ambiguous_response_is_never_retried_and_demands_reconciliation():
    """Resending risks a SECOND live order — the doubled position D3-3 calls
    Class 1 and the worst outcome in this vocabulary."""
    led = RejectionLedger()
    v = led.observe_rejection("o1", "SUBMIT_TIMEOUT")
    assert v.may_retry is False
    assert v.retry_count == 0
    assert v.order_state == ORDER_STATE_UNKNOWN
    assert v.requires_reconciliation is True
    assert AMBIGUOUS_RESPONSE in v.events


def test_only_an_ambiguous_response_carries_an_unknown_order_state():
    """A settled answer leaves the order's state to the book. Marking a
    definite rejection UNKNOWN would demand a reconciliation nothing needs."""
    led = RejectionLedger()
    for reason in ("UNAUTHORIZED", "RATE_LIMITED", "ERR_9917"):
        v = led.observe_rejection(f"o-{reason}", reason)
        assert v.order_state is None
        assert v.requires_reconciliation is False


def test_repeated_ambiguity_never_accumulates_a_retry():
    led = RejectionLedger()
    for _ in range(4):
        v = led.observe_rejection("o1", "NO_RESPONSE")
    assert v.retry_count == 0 and led.retry_count("o1") == 0


def test_a_bare_timeout_is_ambiguous_and_is_never_retried():
    """**THE DEFECT THIS PINS, corrected 2026-08-21.** `TIMEOUT` sat in
    `TRANSIENT_REASONS`, so a timed-out submission was RETRYABLE. But a
    timeout is the ambiguous case in its purest form: the request went out
    and no answer came back, so the order may be live. Retrying it is the
    doubled position D3-3 calls Class 1.

    **The specific variants were split out and the general one was left
    behind** — `SUBMIT_TIMEOUT` and `GATEWAY_TIMEOUT` were classed AMBIGUOUS
    in the same act that left `TIMEOUT` under "safe to try again", which is
    the ordinary case a venue is most likely to actually return.
    """
    assert "TIMEOUT" in AMBIGUOUS_REASONS
    assert "TIMEOUT" not in TRANSIENT_REASONS
    v = RejectionLedger().observe_rejection("o1", "TIMEOUT")
    assert v.rejection_class is RejectionClass.AMBIGUOUS
    assert v.may_retry is False and v.retry_count == 0
    assert v.requires_reconciliation is True


def test_ambiguity_wins_over_transience_if_the_sets_ever_overlap():
    """The sets are disjoint, so ordering cannot matter today. It is fixed
    toward 'go and check' so that a future overlap can never resolve back
    into `TIMEOUT`'s defect silently."""
    import inspect

    from adaptive_apex.runtime import order_rejection

    src = inspect.getsource(order_rejection.classify_rejection)
    assert src.index("AMBIGUOUS_REASONS") < src.index("TRANSIENT_REASONS"), (
        "TRANSIENT is tested before AMBIGUOUS — an overlapping reason would "
        "resolve toward retrying an order that may already be live")
