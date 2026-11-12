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

~~**Strategy ids may not contain the separator.** Enforced at make-time, since
a hyphenated id would shift every later field on parse.~~ *(Struck 2026-11-12,
CL-538: the premise was false and the rule refused every registered id, each
of which holds the separator — `S-BG-0238`. The last two fields are
fixed-format and can never hold the separator, so the tag is parsed FROM THE
RIGHT and the id is everything between the scheme and them, verbatim.)* A
strategy id may hold any printable character but whitespace; an empty one is
refused. Parsing is the exact inverse of making, and the round trip is pinned
by test (`tests/test_cl538_order_tag_grammar.py`).

VENUE CONSTRAINTS, STATED NOT HIDDEN
=====================================
IBKR's `cOID` accepts strings of this shape. **Kraken's classic `userref` is
a signed 32-bit integer and CANNOT carry this tag**; ~~Kraken's newer
`cl_ord_id` string field can.~~ *(Struck 2026-11-12, CL-538: it cannot —
Kraken's free text is at most 18 characters, as `execution/venue_errors.py`
`venue_client_order_id` records.)* So the TAG NEVER REACHES A VENUE: every
runner sends the 32-hex digest of it and journals the pair before the send
(CL-67, CL-70). A venue fill finds its strategy through that journal —
`connectors/venue_telemetry.py` `read_journal_index` — and through this
parser only where a venue echoes a literal tag.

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


def _valid_strategy_id(strategy_id) -> bool:
    """Non-empty, printable, no whitespace. The separator is allowed (CL-538)."""
    return (isinstance(strategy_id, str) and bool(strategy_id)
            and strategy_id.isprintable()
            and not any(c.isspace() for c in strategy_id))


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
    if not _valid_strategy_id(strategy_id):
        raise OrderTagMisuse(
            f"strategy_id {strategy_id!r} is empty or holds whitespace or a "
            "control character; the tag must carry the id verbatim and "
            "parse back to it")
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
    head, sep, rest = client_order_id.partition(SEPARATOR)
    if head != SCHEME or not sep:
        return None
    # From the right: the last two fields are fixed-format and never hold the
    # separator, so the id is everything before them, verbatim (CL-538).
    parts = rest.rsplit(SEPARATOR, 2)
    if len(parts) != 3:
        return None
    strategy_id, signal_at, sequence = parts
    if not _valid_strategy_id(strategy_id) or not _COMPACT.match(signal_at):
        return None
    try:
        seq = int(sequence)
    except ValueError:
        return None
    if seq < 1 or str(seq) != sequence:
        return None
    return OrderTag(strategy_id=strategy_id, signal_at_compact=signal_at,
                    sequence=seq)
