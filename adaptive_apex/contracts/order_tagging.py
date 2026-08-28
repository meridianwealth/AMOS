"""The order tag — how a fill finds its strategy, defined before any order exists.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The venue leg holds every fill
unattributed because nothing carries a strategy's identity onto an order and
back. Attribution was recorded as "arrives with the deployment spec's order
tagging" — but the deployment spec does not exist, and when it is written it
will need this contract ON DAY ONE or its first order produces another
unattributable fill. So the CONTRACT is defined here, in `contracts/` —
R-PS-2's own line: definitions without state — and the deployment spec
implements against it.

THE TAG, AND WHAT RIDES IN IT
==============================
`AMOS1-<strategy_id>-<signal_at_compact>-<sequence>`

* `AMOS1` — the scheme marker and its version. Anything not starting with it
  parses as NOT OURS (None, never an error): venues carry other systems'
  ids, and refusing them would make the parser unusable on a mixed account.
* `strategy_id` — the spawn's id, verbatim. The whole point.
* `signal_at_compact` — the SIGNAL timestamp, `YYYYMMDDTHHMMSS`. This is what
  makes `observed_delay` measurable at all: the venue knows when it filled,
  only the loop knows when the signal fired, and the tag is the one object
  that travels the full round trip. Its absence is why the telemetry field
  has been None.
* `sequence` — disambiguates multiple orders from one signal.

**Strategy ids may not contain the separator.** Enforced at make-time, since
a hyphenated id would shift every later field on parse. Parsing is the exact
inverse of making, and the round trip is pinned by test.

VENUE CONSTRAINTS, STATED NOT HIDDEN
=====================================
IBKR's `cOID` accepts strings of this shape. **Kraken's classic `userref` is
a signed 32-bit integer and CANNOT carry this tag**; Kraken's newer
`cl_ord_id` string field can. The deployment spec must use `cl_ord_id` on
Kraken or maintain a userref->tag mapping of its own — recorded here so the
constraint is discovered at design time, not at the first live fill.

DETERMINISM
===========
Pure string functions. No clock — `signal_at` is threaded by the caller from
the signal's own record.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

SCHEME = "AMOS1"
SEPARATOR = "-"

_COMPACT = re.compile(r"^\d{8}T\d{6}$")


class OrderTagMisuse(Exception):
    """A tag was built in a way that could not survive its round trip."""


@dataclass(frozen=True)
class OrderTag:
    """One order's identity: whose signal, fired when, which order of it."""

    strategy_id: str
    signal_at_compact: str
    sequence: int


def make_client_order_id(*, strategy_id: str, signal_at_compact: str,
                         sequence: int = 1) -> str:
    """The tag the deployment spec puts on every order it places."""
    if not strategy_id or SEPARATOR in strategy_id:
        raise OrderTagMisuse(
            f"strategy_id {strategy_id!r} is empty or contains "
            f"{SEPARATOR!r}; a separator inside the id shifts every later "
            "field on parse, and the fill would attribute to a strategy "
            "that does not exist")
    if not _COMPACT.match(signal_at_compact or ""):
        raise OrderTagMisuse(
            f"signal_at {signal_at_compact!r} is not YYYYMMDDTHHMMSS. The "
            "signal timestamp is what makes observed_delay measurable; a "
            "free-form time cannot be parsed back off the fill.")
    if sequence < 1:
        raise OrderTagMisuse(f"sequence {sequence} is not a positive ordinal")
    return SEPARATOR.join((SCHEME, strategy_id, signal_at_compact,
                           str(sequence)))


def parse_client_order_id(client_order_id: Optional[str]) -> Optional[OrderTag]:
    """The exact inverse. NOT OURS parses as None, never as an error —
    venues carry other systems' ids, and a mixed account is the normal case."""
    if not client_order_id:
        return None
    parts = client_order_id.split(SEPARATOR)
    if len(parts) < 4 or parts[0] != SCHEME:
        return None
    scheme, *middle, signal_at, sequence = parts
    strategy_id = SEPARATOR.join(middle)
    if SEPARATOR in strategy_id or not _COMPACT.match(signal_at):
        return None
    try:
        seq = int(sequence)
    except ValueError:
        return None
    if seq < 1 or not strategy_id:
        return None
    return OrderTag(strategy_id=strategy_id, signal_at_compact=signal_at,
                    sequence=seq)
