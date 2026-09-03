"""Family mechanism attribute — time_series | cross_sectional | event.
Gap-check D of the 2026-09-03 ratified set: ruled once per family,
versioned; R-CL-27's multi-spawn permission reads this flag and nothing
else.

**THE GAP, NAMED BEFORE THE BUILD (R3).** R-CL-27 permits a
multi-instrument spawn only for cross-sectional mechanisms, and no record
says which mechanism any family IS. What the system does in its absence:
the permission question has no input, so either every multi is refused by
accident or admitted by vibe.

THE v1 RULING TABLE (mech-v1, each entry ruled once; a change is a new
version, never an edit): every family the estate currently spawns is a
TIME-SERIES mechanism — each acts on one instrument's own history. The
event and cross-sectional shelves exist and are EMPTY, deliberately:
addendum 162 records the event-shaped family as "a SEPARATE design, not
smuggled in", and no cross-sectional convention has been authored. An
empty shelf refuses multis honestly; a guessed entry would open R-CL-27
by fiat.
"""

from __future__ import annotations

from typing import Tuple

MECHANISM_VERSION = "mech-v1"

#: Ruled once per family (gap-check D). Unlisted family -> no mechanism
#: ruled -> multi refused, never guessed.
FAMILY_MECHANISM = {
    "trend": "time_series", "breakout": "time_series",
    "ma_cross": "time_series", "ma_crossover": "time_series",
    "faber_sma": "time_series", "macd": "time_series",
    "hull_ma": "time_series", "bollinger_squeeze": "time_series",
    "log_corridor": "time_series", "dead_cat": "time_series",
    "short_term_reversal": "time_series", "seasonality": "time_series",
    "value": "time_series", "low_volatility": "time_series",
    "martingale_dca": "time_series", "divergence": "time_series",
    "buy_and_hold": "time_series",
}


class MechanismMisuse(Exception):
    pass


def mechanism_of(family: str) -> Tuple[str, str]:
    """(mechanism, version) or a refusal — never a default."""
    mech = FAMILY_MECHANISM.get(family)
    if mech is None:
        raise MechanismMisuse(
            f"{family!r}: no mechanism ruled ({MECHANISM_VERSION}) — "
            "ruling one is a versioned governance entry here, never a "
            "guess at a call site")
    return mech, MECHANISM_VERSION


def multi_spawn_permitted(family: str, *,
                          pooled_conventions_ruled: bool) -> Tuple[bool, str]:
    """R-CL-27, verbatim: multi permitted ONLY IF the family mechanism is
    cross_sectional AND pooled conventions are ruled for the bucket
    version. Everything else spawns single-first."""
    mech, version = mechanism_of(family)
    if mech != "cross_sectional":
        return False, (f"{family} is {mech} ({version}): single-first "
                       "(R-CL-27) — a multi of a time-series rule is a "
                       "basket wearing a strategy")
    if not pooled_conventions_ruled:
        return False, (f"{family} is cross_sectional but pooled "
                       "conventions are not ruled for this bucket "
                       "version — R-CL-27's second condition")
    return True, f"{family}: cross_sectional with pooled conventions ruled"
