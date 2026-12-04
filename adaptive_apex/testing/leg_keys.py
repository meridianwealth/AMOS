"""THE LEG KEY'S ONE GRAMMAR — the writer and every reader of a per-leg
state/telemetry key, in one place (F16 / CL-1058, built 2026-12-04).

THE GAP, NAMED BEFORE THE BUILD (R3). `asset_access.leg_key` WRITES a
multi-leg strategy's leg as `sid::instrument` (R-CL-26, addenda 163-193).
Five READERS, written later, each hand-rolled their own membership rule and
all of them read `sid|...`: `forward_exposure._belongs` (the T1 bar path,
running score and `g3_resolution.paper_daily_returns`),
`window_restart._owner` (a window restart), `forward_intake` (the intake
row's drawdown), and `paper_rate.fill_instrument` (a leg's instrument, read
from its key). So for every multi-leg strategy R-CL-26's aggregate score was
refused for want of points forever, a restart never reached its legs, and a
leg's instrument was unreadable from its key. What the estate did in the
gap's absence: nothing visible — 0 multi-leg rows live (measured
2026-12-03 and 2026-12-04), and the one multi-leg route built so far (the
CL-401 basket hold) reads per leg key around it.

WHAT THIS DOES THAT NO CHECK REQUIRES.
  * ONE GRAMMAR, BOTH DIRECTIONS: `leg_key` builds a key, `owner_of` /
    `belongs` / `instrument_of` read one back, so a reader can no longer
    pick a separator the writer does not use.
  * `|` IS READ AS A LEGACY LEG SEPARATOR, NEVER WRITTEN. No store row
    carries one (0 of 31,109 state and 0 of 65,300 telemetry rows, measured
    2026-12-04), but the readers' own tests plant `sid|leg` legs and a reader
    that stopped accepting them would change what those tests prove. Being
    liberal here is argued against (RFC 9413); it is kept only because it
    matches nothing live and removing it re-opens passing tests, and the
    writer is the one place that decides what is written.
  * A SEPARATOR GUARDS THE PREFIX: `S-1` never owns `S-10::X`.

DETERMINISM: pure string functions; no clock, no I/O, no imports beyond
typing.
"""
from __future__ import annotations

from typing import Iterable, Optional, Sequence

#: The separator `leg_key` writes (R-CL-26).
LEG_SEP = "::"
#: A separator older readers assumed and some tests plant; read, never written.
LEGACY_LEG_SEP = "|"
_SEPS = (LEG_SEP, LEGACY_LEG_SEP)


def leg_key(strategy_id: str, instrument: str, legs: Sequence[str]) -> str:
    """Per-leg state/telemetry key. Single-leg strategies keep their bare
    id — the running book's rows stay valid; multi-leg strategies key
    each leg `sid::instrument` (R-CL-26: per-instrument running scores
    beside the aggregate)."""
    if len(legs) == 1:
        return strategy_id
    return f"{strategy_id}{LEG_SEP}{instrument}"


def belongs(key: str, strategy_id: str) -> bool:
    """Is `key` the strategy itself or one of its legs?"""
    key = str(key)
    if key == strategy_id:
        return True
    return any(key.startswith(strategy_id + s) for s in _SEPS)


def owner_of(key: str, strategy_ids: Iterable[str]) -> Optional[str]:
    """The strategy among `strategy_ids` that `key` belongs to, longest id
    first (so `S-10` wins `S-10::X` over `S-1`, which the separator already
    refuses), else None."""
    for sid in sorted(strategy_ids, key=len, reverse=True):
        if belongs(key, sid):
            return sid
    return None


def instrument_of(key: str) -> Optional[str]:
    """The instrument a LEG key names, else None (a bare id names none)."""
    key = str(key)
    for s in _SEPS:
        if s in key:
            inst = key.split(s, 1)[1]
            return inst or None
    return None


def strategy_of(key: str) -> str:
    """The strategy id a key names: the text before its first leg separator,
    or the whole key when it is bare."""
    key = str(key)
    cut = [key.find(s) for s in _SEPS if s in key]
    return key[:min(cut)] if cut else key


def is_leg(key: str) -> bool:
    return instrument_of(key) is not None
