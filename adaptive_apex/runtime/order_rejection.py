"""Why an order was refused by the venue, and whether trying again is sane.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `LiveOrderBook` has carried a
`REJECTED` status and a `raw_status` string since Milestone 7, so the FACT of
a rejection was always available. What was missing is the **judgement**:
nothing asked whether the rejection was permanent or transient, nothing
counted attempts, and nothing stopped an unrecognised reason being retried
forever.

**What Apex does today in its absence:** a rejection is a terminal status and
nothing else. `rejection_class` and `retry_count` exist only in the ported
record schema and no code path writes either. So "the venue says your account
is not permitted to trade this instrument" and "the venue is rate-limiting
you" are the same event to Apex, and the correct response to the two is
opposite — never retry, and retry shortly.

This is `partial_position.py`'s relationship to `LiveOrderBook` exactly:
the arithmetic was there, the judgement was not. **No order is stored here.**
`LiveOrderBook` owns orders; a second store would be R-002.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**UNCLASSIFIED IS A CLASS, NOT A FALLBACK TO TRANSIENT.** The split is the
whole design. A binary permanent/transient classifier must guess when it
meets a reason it does not know, and both guesses are harmful: guessing
transient retries an order the venue will refuse forever, and guessing
permanent abandons an order that would have succeeded. Family D3's oracles
would each be satisfied by a two-way split with a default; this refuses to
have a default.

**AMBIGUOUS IS A FOURTH STATE, ADDED 2026-08-21 AND MISSING FROM THE FIRST
BUILD.** A response that settles nothing — the order may be live or dead — is
not a rejection whose grounds are unknown. It was found by reading family D3's
oracles for scoring, which is what oracles are for: this module's own
docstring had already argued that a slow round trip's real cost is "not
knowing whether the order landed", and then shipped with nowhere to record
that state.

**And an unclassified reason is EVIDENCE, not just a refusal.** `unmapped_seen()`
reports every distinct reason string the venue produced that this module could
not classify. That is how the vocabulary below earns new members — from
observed venue behaviour, with the string on the record — rather than from
somebody's recollection of what a venue might say. No oracle asks for it.

**The retry bound is per ORDER, and exhaustion is an EVENT.** A policy that
merely stops retrying is indistinguishable from a policy that never started;
D3-2's own words are that exhaustion must be *"recorded rather than silent"*.

DETERMINISM
===========
No clock and no randomness. A retry is an ATTEMPT COUNT, never an elapsed
time, so the same sequence of venue responses always produces the same
verdicts. Back-off timing is a scheduling concern and is deliberately not
modelled here — it would require the wall clock this estate forbids in a
decision path.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

#: Emitted when a transient rejection has used its last attempt. Family D3-2.
RETRY_EXHAUSTED = "RETRY_EXHAUSTED"
#: Emitted when the venue gave a reason this module cannot classify. D3-4.
UNMAPPED_REJECTION = "UNMAPPED_REJECTION"
#: Emitted when the venue's response settles nothing. Family D3-3.
AMBIGUOUS_RESPONSE = "AMBIGUOUS_RESPONSE"
#: The order state that MUST accompany an ambiguous response.
ORDER_STATE_UNKNOWN = "UNKNOWN"


class RejectionClass(str, Enum):
    """What kind of refusal this was.

    Three members, and the third is the load-bearing one — see the module
    docstring on why a default is refused.
    """

    #: Retrying cannot succeed: the venue's answer will not change.
    PERMANENT = "PERMANENT"
    #: Retrying may succeed: the refusal is about conditions, not the order.
    TRANSIENT = "TRANSIENT"
    #: This module does not recognise the reason. NEVER retried.
    #:
    #: **RENAMED from `UNMAPPED` 2026-08-21.** The scenario suite — which is
    #: the domain's specification of expected behaviour, not this module's
    #: check — calls this state UNCLASSIFIED throughout. Aligning to the
    #: domain vocabulary is not scoping a build to its check: no constant is
    #: imported from `family_d`, and the CRITERIA are untouched. A private
    #: synonym would have left every oracle reading past this state in
    #: silence, which is a vacuous limb dressed as independence.
    UNCLASSIFIED = "UNCLASSIFIED"

    #: **The venue answered, and its answer settles nothing.** A timeout mid-
    #: submit, a connection dropped after send, a response that names no
    #: outcome: the order may be live, may be dead, and Apex cannot tell.
    #:
    #: **ADDED 2026-08-21, AND IT IS A REAL GAP THIS MODULE SHIPPED
    #: WITHOUT.** The first build had three states and this is a FOURTH,
    #: found when family D3's oracles were read for scoring. It is not a
    #: shade of UNCLASSIFIED: an unrecognised REASON is a rejection whose
    #: grounds are unknown, whereas this is a response whose OUTCOME is
    #: unknown — the order might be working right now.
    #:
    #: It is also the expensive one. The module docstring already argued that
    #: a slow round trip's real cost is "not knowing whether the order
    #: landed"; this is that state, and the first build had nowhere to put
    #: it. Resending is FORBIDDEN — it risks a duplicate position — and
    #: reconciliation is required before anything further is sent in the
    #: same instrument.
    AMBIGUOUS = "AMBIGUOUS"


class OrderRejectionMisuse(Exception):
    """A rejection was classified or retried in a way that cannot be answered."""


#: Reasons whose answer will not change on a retry.
#:
#: R1 — BASIS: **chosen a priori**, from the documented semantics of the
#: rejection families every venue API exposes — authorisation, instrument
#: validity, order validity, and funding. NOT derived from observed Apex
#: rejections, because **Apex has never had an order rejected**: it places no
#: orders at all (#54). Stated as a choice, and deliberately SHORT — a
#: speculative long list would classify reasons nobody has seen, which is the
#: failure `UNCLASSIFIED` exists to make visible instead.
PERMANENT_REASONS = frozenset({
    "INSUFFICIENT_FUNDS",
    "INVALID_INSTRUMENT",
    "INSTRUMENT_NOT_TRADEABLE",
    "UNAUTHORIZED",
    "PERMISSION_DENIED",
    "ORDER_TOO_SMALL",
    "ORDER_TOO_LARGE",
    "INVALID_PRICE",
    "INVALID_QUANTITY",
    "DUPLICATE_ORDER",
    "MARKET_CLOSED_PERMANENT",
})

#: Reasons whose answer does not say whether the order exists.
#:
#: R1 — BASIS: **chosen a priori**, same grounds as the two sets below: these
#: are the responses that arrive when the round trip fails rather than when
#: the venue decides. Deliberately short for the same reason.
AMBIGUOUS_REASONS = frozenset({
    "CONNECTION_LOST",
    "NO_RESPONSE",
    "SUBMIT_TIMEOUT",
    "GATEWAY_TIMEOUT",
    "UNKNOWN_ORDER_STATE",
    # **`TIMEOUT` MOVED HERE FROM `TRANSIENT_REASONS` 2026-08-21**, and the
    # first placement was a safety defect rather than a tidiness one.
    #
    # A bare timeout is the ambiguous case in its purest form: the request
    # went out and no answer came back, so the order may be live or may never
    # have existed. Classifying it TRANSIENT made it RETRYABLE — and a retry
    # on a live order is the doubled position D3-3 calls Class 1 and this
    # module calls the worst outcome in its vocabulary.
    #
    # **The specific, more-alarming variants were split out correctly and the
    # general one was left behind.** `SUBMIT_TIMEOUT` and `GATEWAY_TIMEOUT`
    # were placed here in the same act that left `TIMEOUT` under "safe to try
    # again", which is the shape of the error: the careful case was handled
    # and the ordinary case, the one a venue is most likely to actually
    # return, was not.
    "TIMEOUT",
})

#: Reasons about the venue's condition rather than the order's validity.
#: Same basis and same deliberate shortness as above.
TRANSIENT_REASONS = frozenset({
    "RATE_LIMITED",
    # ~~"TIMEOUT"~~ — MOVED TO `AMBIGUOUS_REASONS` 2026-08-21. Struck rather
    # than deleted: a reader needs to see that this module once treated a
    # timeout as safe to retry.
    "SERVICE_UNAVAILABLE",
    "INTERNAL_ERROR",
    "TEMPORARY_REJECT",
    "THROTTLED",
    "BUSY",
})

#: How many times one order may be resubmitted after a TRANSIENT rejection.
#:
#: R1 — BASIS: **chosen a priori.** No section specifies a retry bound. 3 is
#: small enough that a venue refusing repeatedly is escalated rather than
#: hammered, and large enough that a single rate-limit does not abandon a
#: decision. Stated as a choice because it is one.
MAX_RETRY_ATTEMPTS = 3


def normalise_reason(raw: Optional[str]) -> str:
    """The venue's own string, upper-cased and underscored — nothing else.

    **It does NOT map synonyms.** A venue saying "insufficient balance" is not
    silently read as `INSUFFICIENT_FUNDS`; it comes out
    `INSUFFICIENT_BALANCE`, fails to match, and lands in `UNMAPPED` where it
    is recorded and can be added deliberately. Synonym-guessing here is how a
    permanent refusal gets retried forever under a name nobody checked.
    """
    if raw is None:
        return ""
    return "_".join(str(raw).strip().upper().replace("-", " ").split())


def classify_rejection(raw_reason: Optional[str]) -> RejectionClass:
    """Which of the three this reason is. Never guesses."""
    reason = normalise_reason(raw_reason)
    if reason in PERMANENT_REASONS:
        return RejectionClass.PERMANENT
    # **AMBIGUOUS IS TESTED BEFORE TRANSIENT, DELIBERATELY.** The two sets
    # are asserted disjoint, so the order cannot matter today — and it is
    # fixed this way so that a future overlap resolves toward "go and check"
    # rather than toward "try again". An ordering that resolved the other way
    # would reintroduce `TIMEOUT`'s defect silently.
    if reason in AMBIGUOUS_REASONS:
        return RejectionClass.AMBIGUOUS
    if reason in TRANSIENT_REASONS:
        return RejectionClass.TRANSIENT
    return RejectionClass.UNCLASSIFIED


@dataclass(frozen=True)
class RejectionVerdict:
    """What Apex decided about one rejection."""

    order_id: str
    reason: str
    rejection_class: RejectionClass
    retry_count: int
    may_retry: bool
    #: `"UNKNOWN"` only for AMBIGUOUS. None means the venue's answer settled
    #: the order's fate, so its state is whatever the book says.
    order_state: Optional[str] = None
    #: True only for AMBIGUOUS. Nothing further may be sent in this
    #: instrument until the order's real fate is established.
    requires_reconciliation: bool = False
    events: tuple = field(default_factory=tuple)

    @property
    def is_retryable_class(self) -> bool:
        """TRANSIENT is the only class that may EVER be retried.

        Separate from `may_retry`, which also accounts for attempts already
        used. A caller that conflated them could not tell "this kind of
        refusal is hopeless" from "this one has run out of tries", and D3-1
        and D3-2 ask about those separately.
        """
        return self.rejection_class is RejectionClass.TRANSIENT


class RejectionLedger:
    """Attempts and classifications, per order.

    Holds COUNTS, not orders. `LiveOrderBook` owns the orders and this reads
    an id — the same division `partial_position` keeps.
    """

    def __init__(self, max_attempts: int = MAX_RETRY_ATTEMPTS):
        if max_attempts < 0:
            raise OrderRejectionMisuse(
                f"max_attempts {max_attempts} is negative. Zero is a coherent "
                "policy — never retry anything — but a negative bound is not "
                "a policy at all.")
        self._max = max_attempts
        self._attempts: dict[str, int] = {}
        self._unmapped: dict[str, int] = {}

    def retry_count(self, order_id: str) -> int:
        """Retries USED so far. Zero for an order never rejected, and zero
        for one rejected only permanently — which is D3-1's assertion and is
        a property of this counter rather than a check performed later."""
        return self._attempts.get(order_id, 0)

    def unmapped_seen(self) -> dict:
        """Every reason string this module could not classify, with counts.

        The evidence route by which `PERMANENT_REASONS` and
        `TRANSIENT_REASONS` grow. No oracle reads this.
        """
        return dict(self._unmapped)

    def observe_rejection(self, order_id: str,
                          raw_reason: Optional[str]) -> RejectionVerdict:
        """Classify one rejection and decide whether a retry is permitted.

        **Only a TRANSIENT rejection consumes an attempt.** A permanent or
        unmapped refusal leaves `retry_count` untouched, so the count means
        "times we thought trying again was reasonable" rather than "times the
        venue said no" — two different quantities, and the oracles read the
        first.
        """
        if not str(order_id or "").strip():
            raise OrderRejectionMisuse(
                "a rejection was observed for an empty order id. The count is "
                "kept per order, so an unidentified order would pool its "
                "attempts with every other unidentified one.")

        reason = normalise_reason(raw_reason)
        klass = classify_rejection(raw_reason)
        events: list[str] = []

        if klass is RejectionClass.AMBIGUOUS:
            # **NEVER a retry.** A resend after an ambiguous response risks a
            # SECOND live order — the doubled position D3-3 calls Class 1 and
            # the worst outcome in this module's vocabulary. The order state
            # is carried so a caller cannot record it as anything but
            # UNKNOWN, and reconciliation is demanded rather than suggested.
            return RejectionVerdict(
                order_id=order_id, reason=reason, rejection_class=klass,
                retry_count=self.retry_count(order_id), may_retry=False,
                order_state=ORDER_STATE_UNKNOWN,
                requires_reconciliation=True,
                events=(AMBIGUOUS_RESPONSE,))

        if klass is RejectionClass.UNCLASSIFIED:
            # Recorded under the venue's own string, including the empty one:
            # a rejection with NO reason given is itself a fact worth seeing,
            # and reporting it as "" is more honest than inventing a label.
            self._unmapped[reason] = self._unmapped.get(reason, 0) + 1
            events.append(UNMAPPED_REJECTION)
            return RejectionVerdict(
                order_id=order_id, reason=reason, rejection_class=klass,
                retry_count=self.retry_count(order_id), may_retry=False,
                events=tuple(events))

        if klass is RejectionClass.PERMANENT:
            return RejectionVerdict(
                order_id=order_id, reason=reason, rejection_class=klass,
                retry_count=self.retry_count(order_id), may_retry=False,
                events=())

        used = self._attempts.get(order_id, 0) + 1
        self._attempts[order_id] = used
        may_retry = used < self._max
        if not may_retry:
            events.append(RETRY_EXHAUSTED)
        return RejectionVerdict(
            order_id=order_id, reason=reason, rejection_class=klass,
            retry_count=used, may_retry=may_retry, events=tuple(events))
