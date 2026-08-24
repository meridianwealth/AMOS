"""When everything moves together by an implausible amount, the data is wrong.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Apex has no cross-sectional check.
UNIVERSE_ANOMALY has no producer, and every plausibility check Apex performs
(`data_integrity.py`) judges ONE instrument against ITS OWN history.

**What Apex does today in its absence:** a systematic feed error — every price
shifted by the same factor, a currency unit changed, a corporate-action
adjustment misapplied across the board — looks to a per-instrument check like
a genuine market-wide move, because that is exactly what it resembles. Each
instrument individually is doing something its own history permits.

**THIS IS NOT THE BREADTH MECHANISM, and the distinction is the reason it is a
separate module.** `runtime/universe_state.py` measures the universe's
STRUCTURE — how many independent streams it contains. This asks whether the
universe's simultaneous MOVE is credible. A universe can be perfectly
diversified and still be reporting nonsense.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT DISTINGUISHES A REAL CRASH FROM A BAD FEED**, which is the hard part and
the part no oracle asks about. A market-wide selloff and a systematic data
error both move every instrument at once. What separates them is DISPERSION: a
real move is correlated but ragged — different names move by different
amounts — while a systematic error is suspiciously UNIFORM, because one
arithmetic mistake applied to every row shifts them all identically.

So an anomaly requires BOTH a large common move AND implausibly low dispersion
around it. A detector using magnitude alone would refuse to trade through
every genuine crash, which is precisely when a trend strategy earns its
return.

DETERMINISM
===========
No clock and no randomness. The verdict is a pure function of the moves
supplied.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

#: Every instrument moved together by an implausible amount. Family A4-2.
UNIVERSE_ANOMALY = "UNIVERSE_ANOMALY"

#: Common move, in absolute return, above which the universe is suspicious.
#:
#: R1 — BASIS: **chosen a priori.** 0.15 is a 15% simultaneous move in every
#: instrument in one tick. On daily bars that exceeds all but the most extreme
#: sessions in the estate's own data (2015-2026 on the S&P breadth series),
#: so it is set where "no market does this to everything at once" begins.
COMMON_MOVE_THRESHOLD = 0.15

#: Dispersion below which a common move is implausibly uniform.
#:
#: R1 — BASIS: **chosen a priori**, and it is the load-bearing figure. 0.10
#: means the spread of moves is under a tenth of the move itself — every name
#: within a few percent of every other. Real selloffs are ragged; one
#: arithmetic error applied to every row is not.
UNIFORMITY_RATIO = 0.10

#: Fewest instruments before a cross-sectional claim is made at all.
#:
#: R1 — BASIS: **chosen a priori.** Three: with two, "they all moved
#: together" is a pair, and any pair moves together by some description.
MIN_UNIVERSE_FOR_CLAIM = 3


class CrossSectionalMisuse(Exception):
    """A cross-sectional check was requested in a way that cannot be answered."""


@dataclass(frozen=True)
class CrossSectionalVerdict:
    """What Apex concluded about the universe's simultaneous move."""

    instruments: int
    mean_move: float
    dispersion: float
    uniformity: Optional[float]
    events: tuple = field(default_factory=tuple)

    @property
    def anomalous(self) -> bool:
        return UNIVERSE_ANOMALY in self.events

    @property
    def reason(self) -> Optional[str]:
        """Why it fired, so a refusal is diagnosable rather than a bare flag."""
        if not self.anomalous:
            return None
        return (f"every instrument moved {self.mean_move:+.1%} with dispersion "
                f"{self.dispersion:.2%} ({self.uniformity:.1%} of the move) — "
                "too uniform to be a market")


def assess(moves: dict, *, move_threshold: float = COMMON_MOVE_THRESHOLD,
           uniformity_ratio: float = UNIFORMITY_RATIO,
           min_universe: int = MIN_UNIVERSE_FOR_CLAIM) -> CrossSectionalVerdict:
    """Judge one tick's moves across the universe.

    `moves` maps instrument -> return for this tick.
    """
    if len(moves) < min_universe:
        raise CrossSectionalMisuse(
            f"a cross-sectional claim needs at least {min_universe} "
            f"instruments; {len(moves)} given. With fewer, 'they all moved "
            "together' describes a pair, and any pair does.")

    values = [float(v) for v in moves.values()]
    n = len(values)
    mean = sum(values) / n
    dispersion = math.sqrt(sum((v - mean) ** 2 for v in values) / n)

    uniformity = None
    events: list[str] = []
    if abs(mean) >= move_threshold:
        # Dispersion RELATIVE to the move: a 20% move with 1% spread is
        # uniform; a 20% move with 8% spread is a market having a bad day.
        uniformity = dispersion / abs(mean)
        if uniformity <= uniformity_ratio:
            events.append(UNIVERSE_ANOMALY)

    return CrossSectionalVerdict(
        instruments=n, mean_move=mean, dispersion=dispersion,
        uniformity=uniformity, events=tuple(events))
