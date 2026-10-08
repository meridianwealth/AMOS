"""What a venue's refusal MEANS — typed at the adapter, classified once (CL-67).

THE GAP, NAMED BEFORE THE BUILD (R3)
------------------------------------
`live_kraken_adapter._private_request` raised a bare `RuntimeError` for every
venue answer — "insufficient funds", "rate limit exceeded" and a timeout
reached `LiveBot` as the same exception, and the bot latched on all three
until a reconcile that, on Kraken, could never run (CL-67, CL-71). The
judgement existed — `runtime/order_rejection.py` classifies PERMANENT /
TRANSIENT / AMBIGUOUS / UNCLASSIFIED — and was called only by a scenario
harness. What the system did in the gap's absence: stopped on every refusal.

WHAT THIS IS
------------
* `VenueError` — a `RuntimeError` (so every existing `except RuntimeError`
  still catches it) that carries the venue's own codes, the OPERATION that
  raised, and the class.
* `classify_kraken(codes, operation)` — Kraken's published vocabulary mapped
  onto `order_rejection.RejectionClass`. **The class depends on the
  operation**: a read is idempotent, so a non-permanent read failure is
  TRANSIENT; an ORDER SUBMIT that failed for any reason that does not prove
  the engine refused it is AMBIGUOUS, because the order may exist.
* `NonceSource` — one process-wide, locked, strictly increasing counter.
* `venue_client_order_id(tag)` — the 32-hex short UUID Kraken accepts,
  derived deterministically from the AMOS1 order tag.

PROVENANCE (R1), PER CLASS
--------------------------
Primary source: Kraken's own errors guide and AddOrder specification
(docs.kraken.com, read 2026-10-07, research note `research/R-F23-
testing-engine-log.md`, grade A for claims about Kraken's own behaviour):
  * `EService:Deadline elapsed` — "Before retrying, check `OpenOrders` — the
    order may have been placed despite the timeout." -> AMBIGUOUS on submit.
  * `EGeneral:Internal error`, `EService:Unavailable`, `EService:Busy` —
    Kraken says "retry with exponential backoff" and does NOT say the order
    was not placed. On SUBMIT that silence is not a proof of absence (R4
    clause b), so they are AMBIGUOUS there and TRANSIENT on a read. A
    stated choice: it costs one lookup, and the alternative risks a double.
  * `EAPI:Rate limit exceeded`, `EOrder:Rate limit exceeded`, `EAPI:Invalid
    nonce` — refused at the API layer before the engine: TRANSIENT, not
    placed. Kraken: "Do not retry the same nonce — generate a fresh one".
  * `EService:Market in cancel_only mode` / `post_only` / `limit_only` — the
    venue's mode refused the order type: TRANSIENT (a status condition),
    and the guard reads the mode before the next submit (CL-73).
  * Funds, arguments, permissions, minimums, unknown pair: PERMANENT.
Anything not listed is UNCLASSIFIED — never retried, recorded by its string
(`order_rejection`'s own rule; no synonym guessing).

**Cited and refuted, deliberately not adopted:** addendum 449's proposed arm
retried "under the SAME client order id, which the venue dedupes". Kraken
enforces `cl_ord_id` uniqueness over OPEN orders only ("Kraken verifies
`cl_ord_id` uniqueness across open orders for each client"); a market order
that filled is closed, so a resend under its id is NOT deduplicated. Retry
safety therefore comes from LOOKING UP the id before any resend, never from
the venue refusing a duplicate.

DETERMINISM: no clock in any classification. `NonceSource` reads a clock it
is GIVEN (orchestration — when to ask — never a decision input).
"""
from __future__ import annotations

import hashlib
import threading
import time
from dataclasses import dataclass
from typing import Callable, Iterable, Optional, Tuple

from adaptive_apex.runtime.order_rejection import RejectionClass

#: Operations, as the adapter names them. Only SUBMIT can leave an order
#: whose existence is unknown.
SUBMIT = "SUBMIT"
READ = "READ"
CANCEL = "CANCEL"

#: Kraken codes, verbatim (the part before any trailing detail).
KRAKEN_PERMANENT = frozenset({
    "EOrder:Insufficient funds",
    "EOrder:Invalid price",
    "EOrder:Order minimum not met",
    "EOrder:Cost minimum not met",
    "EOrder:Tick size check failed",
    "EOrder:Invalid order",
    "EOrder:Cannot open position",
    "EOrder:Margin allowance exceeded",
    "EOrder:Trading agreement required",
    "EOrder:Orders limit exceeded",
    "EOrder:Unknown order",
    "EGeneral:Invalid arguments",
    "EGeneral:Permission denied",
    "EGeneral:Unknown method",
    "EAPI:Invalid key",
    "EAPI:Invalid signature",
    "EAPI:Feature disabled",
    "EQuery:Unknown asset pair",
})
KRAKEN_NOT_PLACED_TRANSIENT = frozenset({
    "EAPI:Rate limit exceeded",
    "EOrder:Rate limit exceeded",
    "EAPI:Invalid nonce",
    "EService:Market in cancel_only mode",
    "EService:Market in post_only mode",
    "EService:Market in limit_only mode",
})
KRAKEN_OUTCOME_UNKNOWN = frozenset({
    "EService:Deadline elapsed",
    "EService:Unavailable",
    "EService:Busy",
    "EGeneral:Internal error",
})
#: Transport failures, named by the adapter (no venue code exists for them).
TRANSPORT_TIMEOUT = "TRANSPORT:Timeout"
TRANSPORT_CONNECTION = "TRANSPORT:Connection"
TRANSPORT_HTTP_429 = "TRANSPORT:HTTP 429"
TRANSPORT_HTTP_5XX = "TRANSPORT:HTTP 5xx"


def _head(code: str) -> str:
    """`EGeneral:Invalid arguments:volume` -> `EGeneral:Invalid arguments`."""
    parts = str(code).strip().split(":")
    return ":".join(parts[:2]) if len(parts) >= 2 else str(code).strip()


def classify_kraken(codes: Iterable[str], operation: str) -> RejectionClass:
    """One class for the whole answer. Worst wins, in the safe direction:
    PERMANENT beats everything (the venue DECIDED), then an unknown outcome
    on a submit, then an unrecognised code, then transient."""
    heads = [_head(c) for c in codes] or [""]
    if any(h in KRAKEN_PERMANENT for h in heads):
        return RejectionClass.PERMANENT
    unknown = [h for h in heads if h in KRAKEN_OUTCOME_UNKNOWN
               or h in (TRANSPORT_TIMEOUT, TRANSPORT_CONNECTION, TRANSPORT_HTTP_5XX)]
    if unknown:
        return RejectionClass.AMBIGUOUS if operation == SUBMIT else RejectionClass.TRANSIENT
    if any(h not in KRAKEN_NOT_PLACED_TRANSIENT and h != TRANSPORT_HTTP_429 for h in heads):
        return RejectionClass.UNCLASSIFIED
    return RejectionClass.TRANSIENT


class VenueError(RuntimeError):
    """A venue's refusal, typed. Still a RuntimeError for old callers."""

    def __init__(self, *, venue: str, operation: str, codes: Tuple[str, ...],
                 rejection_class: RejectionClass, detail: str = ""):
        self.venue = venue
        self.operation = operation
        self.codes = tuple(codes)
        self.rejection_class = rejection_class
        self.detail = detail
        super().__init__(f"{venue} {operation} {rejection_class.value}: "
                         f"{list(self.codes)}{(' ' + detail) if detail else ''}")

    @property
    def order_may_exist(self) -> bool:
        """True only where a submit's outcome is unknown or unrecognised."""
        return self.operation == SUBMIT and self.rejection_class in (
            RejectionClass.AMBIGUOUS, RejectionClass.UNCLASSIFIED)


def kraken_error(codes, operation: str, detail: str = "") -> VenueError:
    codes = tuple(str(c) for c in (codes or ()))
    return VenueError(venue="kraken", operation=operation, codes=codes,
                      rejection_class=classify_kraken(codes, operation),
                      detail=detail)


def class_of(exc: BaseException, operation: str = SUBMIT) -> RejectionClass:
    """The class of ANY exception reaching the order path. A typed
    `VenueError` carries its own; an untyped one is UNCLASSIFIED — the
    estate's prior behaviour (latch and look) is kept for what nobody has
    named, never upgraded to a guess."""
    if isinstance(exc, VenueError):
        return exc.rejection_class
    return RejectionClass.UNCLASSIFIED


class NonceSource:
    """Strictly increasing nonces, one per process, under a lock.

    Kraken: "If multiple threads share the same API key, use a counter with
    a mutex, not the system clock." The clock seeds the counter so a restart
    starts above every nonce the previous process used (Kraken rejects a
    nonce not greater than the last); after that the counter only rises,
    even if the clock steps backward.
    """

    def __init__(self, clock: Callable[[], float] = time.time):
        self._clock = clock
        self._last = 0
        self._lock = threading.Lock()

    def next(self) -> int:
        with self._lock:
            self._last = max(self._last + 1, int(self._clock() * 1000))
            return self._last


_SHARED_NONCE: Optional[NonceSource] = None


def shared_nonce() -> NonceSource:
    """The process-wide source. Two adapters in one process share it."""
    global _SHARED_NONCE
    if _SHARED_NONCE is None:
        _SHARED_NONCE = NonceSource()
    return _SHARED_NONCE


def venue_client_order_id(tag: str) -> str:
    """The id Kraken accepts for an AMOS1 tag: a short UUID, 32 hex.

    `contracts/order_tagging.py` records that Kraken's `cl_ord_id` "can"
    carry the tag. **It cannot**: Kraken accepts a long UUID, a short UUID
    (32 hex) or "Free format ascii text up to 18 characters", and an AMOS1
    tag is longer than 18. So the venue gets a deterministic digest and the
    TAG travels in our own order-event journal beside it — the join from a
    venue fill back to the strategy is the journal's, never a guess.
    """
    if not tag:
        raise ValueError("an empty tag has no venue id")
    return hashlib.sha256(tag.encode("utf-8")).hexdigest()[:32]


@dataclass(frozen=True)
class Refusal:
    """What the bot records about one refused or unknown submit."""
    rejection_class: RejectionClass
    codes: Tuple[str, ...]
    order_may_exist: bool
    detail: str


def refusal_of(exc: BaseException) -> Refusal:
    klass = class_of(exc)
    codes = getattr(exc, "codes", ()) or (type(exc).__name__,)
    may_exist = klass in (RejectionClass.AMBIGUOUS, RejectionClass.UNCLASSIFIED)
    return Refusal(rejection_class=klass, codes=tuple(codes),
                   order_may_exist=may_exist, detail=str(exc)[:200])
