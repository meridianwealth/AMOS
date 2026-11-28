"""P-R34 timeframe-suitability labels — conditional, vetted, hysteretic.
Self-resolved 2026-09-03 (prospecting spec amendment, flagged for
Hussain's boundary review); consumed by R-CL-30's spawner priors.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The toll gate refuses intraday
cells one at a time, after spend; nothing LABELS a (instrument, bar) as
suitable before attention goes there. What the system does in its
absence: the spawner learns bar suitability only by paying the toll.

THE RULED TEST (bases in the spec's P-R34 entry, grades there):
label SUITABLE when the bar's median true-range share of price >= 1.0x
the class round-trip cost (the hunt config's own break-even floor);
UNSUITABLE below; UNMEASURED where OHLC or vetted-venue volume is absent
— never guessed. A label flips only after 5 consecutive days on the
other side (hysteresis, P-R24's pattern). The signature-plot noise-floor
term is DEFERRED, declared.

DETERMINISM: pure functions of supplied measurements.
"""

from __future__ import annotations

from typing import Optional, Sequence, Tuple

#: Break-even multiple — the hunt config's own floor, one number two
#: consumers (config/hunt_config.yaml min_capture_toll_multiple).
BREAK_EVEN_MULTIPLE = 1.0
#: Consecutive days on the other side before a label flips (a priori,
#: grade E, the P-R24 hysteresis pattern).
HYSTERESIS_DAYS = 5

SUITABLE = "SUITABLE"
UNSUITABLE = "UNSUITABLE"
UNMEASURED = "UNMEASURED"


class TimeframeLabelMisuse(Exception):
    pass


def raw_label(*, median_range_share: Optional[float],
              round_trip_cost: float,
              vetted_volume: bool) -> Tuple[str, str]:
    """One day's raw read, before hysteresis. Range share and cost as
    fractions of price (e.g. 0.016 = 160bps)."""
    if round_trip_cost <= 0:
        raise TimeframeLabelMisuse("a non-positive round trip is not a toll")
    if median_range_share is None or not vetted_volume:
        return UNMEASURED, ("OHLC or vetted-venue volume absent — "
                            "unmeasured, never guessed (P-R34)")
    if median_range_share >= BREAK_EVEN_MULTIPLE * round_trip_cost:
        return SUITABLE, (f"median range {median_range_share:.4f} >= "
                          f"{BREAK_EVEN_MULTIPLE}x toll {round_trip_cost:.4f}")
    return UNSUITABLE, (f"median range {median_range_share:.4f} < "
                        f"{BREAK_EVEN_MULTIPLE}x toll {round_trip_cost:.4f}"
                        " — the bar cannot pay its own toll")


def apply_hysteresis(standing: str, recent_raw: Sequence[str]) -> Tuple[str, str]:
    """The standing label flips only after HYSTERESIS_DAYS consecutive
    raw reads on the other side; UNMEASURED days break the run (absence
    of evidence is not evidence of a flip)."""
    if standing not in (SUITABLE, UNSUITABLE, UNMEASURED):
        raise TimeframeLabelMisuse(f"unknown standing label {standing!r}")
    tail = list(recent_raw)[-HYSTERESIS_DAYS:]
    if len(tail) < HYSTERESIS_DAYS:
        return standing, (f"{len(tail)} raw day(s) < {HYSTERESIS_DAYS} "
                          "hysteresis window — standing label holds")
    first = tail[0]
    if first != standing and first != UNMEASURED and \
            all(t == first for t in tail):
        return first, (f"flipped after {HYSTERESIS_DAYS} consecutive "
                       f"{first} days (hysteresis, P-R24 pattern)")
    return standing, "standing label holds"
