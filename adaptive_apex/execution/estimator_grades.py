r"""An estimator's grade is CONDITIONAL ON FREQUENCY. Provenance that back-propagates.

`REG-35c` (register F03). The pin: **"a figure citing a refuted estimator
goes RED; and the grade the check reads is the FREQUENCY-CONDITIONED one,
so a sound estimator at the frequency actually used is never flagged."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** provenance does not back-propagate. A figure is
registered citing the estimator it came from, the estimator is later
refuted, and nothing walks back to the figures that rest on it.

**What the system does today in its absence**, measured 2026-09-26 by
reading `execution/cost_registry.py` rather than the row:

  * The **US-equity** note IS correctly conditioned. It says *"at DAILY
    frequency Corwin-Schultz read a planted 2-bps spread as 93 bps at 3%
    daily vol and Abdi-Ranaldo read it as zero — both refuted for these
    names"*, and that Roll on 15-minute closes recovered planted spreads
    within 0.3 bps.
  * The **fx-cross** note is not. It says only *"spread is a
    Corwin-Schultz estimate from daily OHLC (derived from data)"*.
    **That is Corwin-Schultz at DAILY frequency — the exact configuration
    the 2026-09-22 break-test refuted — and the note does not say so.**

So `REG-35c`'s *"3 of 7 registered figures came from a since-refuted
estimator"* is confirmed, and the three are the fx crosses.

WHY A NAIVE CHECK WOULD HAVE BEEN WORSE THAN NONE
===================================================
Addendum 409 found the dependency by reading code: addendum 405 measured
the grades as FREQUENCY-CONDITIONAL — Corwin-Schultz and Abdi-Ranaldo are
refuted at daily inputs and **sound at 15-minute, where AR matches Roll to
1%**. A check built against an unconditioned note would correctly flag the
three CS-daily fx figures **and would FALSE-FLAG Abdi-Ranaldo at 15
minutes.** The row states the consequence: *"a check that encodes a wrong
grade is worse than no check: it teaches the next reader the wrong thing
with a green tick."*

**THE CONDITIONING IS A DISCLOSURE, NOT A RE-MEASUREMENT.** The row is
recorded as gated behind a re-scoring stage, and the part that is gated is
changing a NUMBER. Recording that an existing number rests on a refuted
configuration changes no number: it is the estate's own posture —
*"declared in stated_gaps rather than guessed at"* — applied to a gap
that was already true and simply unstated.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

SOUND = "SOUND"
REFUTED = "REFUTED"
UNTESTED = "UNTESTED"

#: The break-test's own frequencies. A grade is meaningless without one.
DAILY = "daily"
INTRADAY_15M = "15m"


@dataclass(frozen=True)
class Grade:
    estimator: str
    frequency: str
    verdict: str
    evidence: str


#: MEASURED 2026-09-22 on planted worlds (addendum 405), and every row
#: names what was planted and what came back. **There is no unconditioned
#: row in this table**, which is the whole point: an estimator does not
#: have a grade, an (estimator, frequency) pair does.
GRADES: Tuple[Grade, ...] = (
    Grade("corwin-schultz", DAILY, REFUTED,
          "read a planted 2-bps spread as 93 bps at 3% daily vol"),
    Grade("corwin-schultz", INTRADAY_15M, SOUND,
          "recovers planted spreads at 15-minute inputs; the 2026-09-22 "
          "break-test refuted it at DAILY frequency only"),
    Grade("abdi-ranaldo", DAILY, REFUTED,
          "read a planted 2-bps spread as zero at 3% daily vol"),
    Grade("abdi-ranaldo", INTRADAY_15M, SOUND,
          "matches Roll to 1% at 15-minute inputs — recorded as 'refuted' "
          "without its frequency, which is the false flag this table "
          "exists to prevent"),
    Grade("roll", INTRADAY_15M, SOUND,
          "recovered planted spreads within 0.3 bps on 15-minute closes"),
    Grade("roll", DAILY, REFUTED,
          "5.14x worse RMSE than a single daily closing quote"),
    Grade("edge", INTRADAY_15M, SOUND,
          "Ardia, Guidotti & Kroencke (2024), grade A; robust to "
          "volatility"),
)

_BY_KEY: Dict[Tuple[str, str], Grade] = {
    (g.estimator, g.frequency): g for g in GRADES}


def grade_for(estimator: str, frequency: str) -> Grade:
    """The grade for a PAIR. UNTESTED where the break-test did not look.

    **UNTESTED is not SOUND.** A combination nobody planted a world for
    has not been shown to work, and returning SOUND would launder an
    absence of evidence into evidence.
    """
    key = (str(estimator).strip().lower(), str(frequency).strip().lower())
    hit = _BY_KEY.get(key)
    if hit is not None:
        return hit
    return Grade(key[0], key[1], UNTESTED,
                 "no planted world covers this (estimator, frequency) pair")


@dataclass(frozen=True)
class FigureProvenance:
    """One registered figure and where it came from."""

    figure: str
    estimator: Optional[str]
    frequency: Optional[str]
    note: str


def audit(figures: Iterable[FigureProvenance]) -> List[Tuple[str, Grade]]:
    """Every figure resting on a REFUTED (estimator, frequency) pair.

    Figures citing no estimator are not flagged: a primary-sourced fee is
    not an estimate and has no estimator to refute.
    """
    out = []
    for f in figures:
        if not f.estimator or not f.frequency:
            continue
        g = grade_for(f.estimator, f.frequency)
        if g.verdict == REFUTED:
            out.append((f.figure, g))
    return out


def provenance_line(flagged: Sequence[Tuple[str, Grade]],
                    total: int) -> str:
    if not flagged:
        return (f"ESTIMATOR PROVENANCE (REG-35c): {total} figure(s) "
                "checked, none resting on a refuted (estimator, frequency) "
                "pair. The grade read is FREQUENCY-CONDITIONED, so a sound "
                "estimator at the frequency actually used is not flagged.")
    body = "; ".join(f"{name} <- {g.estimator}@{g.frequency}: {g.evidence}"
                     for name, g in flagged)
    return (f"ESTIMATOR PROVENANCE (REG-35c): {len(flagged)} of {total} "
            f"figure(s) rest on a REFUTED estimator at the frequency used "
            f"— {body}")
