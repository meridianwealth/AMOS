"""The LOOK LEDGER — every look's p-value, and the phase-end control over them.

**THE GAP, NAMED BEFORE THE BUILD (R3).** CL-77 component (5): *"ACCOUNTING —
every look's p-value logged, BHY over the vector at phase end."* Ruled by
Hussain 2026-10-07 (note under addendum 481): *"set the budget as FULL
COVERAGE per phase ... with every look's p-value logged and BHY over the vector
at phase end"* — **"yes"**. What the estate does in the mechanism's absence:
each look is judged alone at its own 5%, so a phase of N looks admits about
0.05·N false passes with nothing that ever counts them together; and
`screen_core` measured **0 of 9,542** screen resolutions carrying a p-value, so
the vector the ruling names does not exist on disk. Nothing under
`adaptive_apex/` implements a step-up procedure over a p-vector (the one BHY in
the estate, `scripts/mc_reading_breaks.py` `haircut`, adjusts a single maximum).

WHAT THIS MODULE DOES THAT NO CHECK REQUIRES
=============================================
It counts the looks that carry NO p-value. A look resolved by the old bare
comparison, or refused, was still a look: it enters `m` and can never be a
discovery. Dropping it would shrink `m` and loosen every threshold — the
uncounted-trial defect moved inside the correction meant to price it.

THE PROCEDURE, AND ITS SOURCE
==============================
R1 — BASIS: **primary source cited, quoted from source.** Benjamini & Yekutieli
(2001), *Annals of Statistics* 29(4), Theorem 1.3: *"When the Benjamini
Hochberg procedure is conducted with q/(Σ_{i=1}^m 1/i) taking the place of q in
(1), it always controls the FDR at level less than or equal to m0/m q."*
Harvey & Liu, *Backtesting* (JPM 2015), the estate's route to it: *"We adopt
the choice in Benjamini and Yekutieli [2001] by setting c(M) equal to Σ 1/j.
This allows our test to work under arbitrary dependency for the test
statistics."*

**The source that argues the other way is the same paper.** Its Theorem 1.2:
plain BH already controls FDR when the statistics are PRDS (positively
dependent), and the c(m) factor costs power — c(m) ≈ ln m + 0.577, so ≈ 9.4 at
7,000 looks. The ruling took BHY, and it is the right default here for a
reason the paper supplies: a phase's looks are NOT all positively dependent —
`trend` and `stretch` take opposite positions on one instrument, so their
statistics move against each other, and PRDS is not established. BH is
therefore computed BESIDE BHY as a READING (`bh_discoveries`), never as the
verdict. Addendum 489's own simulation used BH, not BHY (*"BH at the phase end
holds a 3% false-discovery rate at 26% power"*); that is a contradiction
between two owners and is recorded as such, not resolved here.

LEVEL
=====
R1 — BASIS for `PHASE_FDR_LEVEL = 0.05`: **chosen a priori** — the same 5% the
estate already rules per look (`screen_core.FALSE_PASS_LEVEL`, CL-76 ruling
(a)), carried to the phase so that one number governs both. The ruling named
the procedure and no level; a different level is a dated ruling.

DETERMINISM
===========
Pure. No clock, no randomness; the phase id and its looks are parameters.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Iterable, Optional, Sequence

#: The phase-end false-discovery level. A priori — see the module docstring.
PHASE_FDR_LEVEL = 0.05
PHASE_FDR_LEVEL_BASIS = (
    "chosen a priori: the estate's ruled per-look 5% (screen_core."
    "FALSE_PASS_LEVEL, CL-76 ruling (a)) carried to the phase; the 2026-10-07 "
    "ruling named BHY and no level")

#: `screen_core.ScreenOutcome.result_summary` writes the p-value FIRST, as
#: ``p=0.0123 ...``. That prefix is the only form read as a measured p-value.
_P_PREFIX = re.compile(r"^\s*p=([0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)\b")


class LookLedgerMisuse(Exception):
    """The ledger was asked for a control it cannot honestly compute."""


@dataclass(frozen=True)
class Look:
    """One look: one shape's screen of one rule on one instrument.

    `p_value` is None when the look's record carries no measured p-value —
    the look still happened and still counts in `m`.
    """

    trial_id: str
    p_value: Optional[float]
    shape: str = ""
    instrument: str = ""
    rule: Optional[str] = None
    #: Was the look's screen calibrated against planted nulls THIS phase
    #: (ruling (b)(a) under addendum 495)? Carried, not judged, here.
    calibrated: bool = False

    def __post_init__(self):
        if self.p_value is not None and not 0.0 <= float(self.p_value) <= 1.0:
            raise LookLedgerMisuse(
                f"{self.trial_id}: p={self.p_value} is not a probability")


def p_from_summary(result_summary: Optional[str]) -> Optional[float]:
    """The measured p-value in a resolution string, or None if it has none.

    Only the ``p=`` prefix counts. "edge present" words are a VERDICT, not a
    measurement; reading a p-value out of them would invent one.
    """
    m = _P_PREFIX.match(result_summary or "")
    return float(m.group(1)) if m else None


def looks_from_trials(trials: Iterable, *, on: Optional[str] = None,
                      phase_dates: Optional[Sequence[str]] = None) -> list:
    """Every SCREEN trial in a pool, as looks, for the dates named.

    `trials` is `trial_registry.read(...)`'s output. An UNRESOLVED screen trial
    is a look whose answer never arrived; it is counted, with no p-value.
    """
    dates = set(phase_dates or ([on] if on else []))
    out = []
    for t in trials:
        if not str(t.trial_id).startswith("SCREEN-"):
            continue
        if dates and str(t.date) not in dates:
            continue
        out.append(Look(trial_id=t.trial_id,
                        p_value=p_from_summary(t.result_summary),
                        instrument=t.instrument_bar_size or ""))
    return out


def harmonic(m: int) -> float:
    """c(m) = Σ_{i=1}^m 1/i — Benjamini & Yekutieli 2001, Theorem 1.3."""
    if m < 1:
        raise LookLedgerMisuse("c(m) is undefined for an empty family")
    return sum(1.0 / i for i in range(1, m + 1))


def step_up(p_values: Sequence[float], *, q: float, c: float) -> tuple:
    """Indices rejected by the BH step-up at level q / c, and the threshold.

    Benjamini & Hochberg (1995) procedure (1): with p_(1) <= ... <= p_(m), let
    k be the largest i with p_(i) <= i·q / (m·c); reject H_(1)..H_(k).
    """
    m = len(p_values)
    order = sorted(range(m), key=lambda i: (p_values[i], i))
    k = 0
    for rank, idx in enumerate(order, start=1):
        if p_values[idx] <= rank * q / (m * c):
            k = rank
    threshold = (k * q / (m * c)) if k else 0.0
    return tuple(sorted(order[:k])), threshold


@dataclass(frozen=True)
class PhaseControl:
    """The phase-end reading over every look of one phase."""

    phase: str
    q: float
    m: int
    m_measured: int
    m_unscored: int
    c_m: float
    discoveries: tuple          # trial ids, BHY — THE VERDICT
    threshold: float
    bh_discoveries: tuple       # trial ids, plain BH — a READING only
    per_look_passes: int        # how many cleared their own 5% alone
    notes: tuple = field(default_factory=tuple)

    def summary(self) -> str:
        return (f"phase {self.phase}: {len(self.discoveries)} BHY discoveries of "
                f"{self.m} looks at q {self.q:.3f} (c(m) {self.c_m:.2f}, "
                f"p-threshold {self.threshold:.2e}); {self.m_unscored} looks "
                f"carry no p-value and count in m; per-look 5% would pass "
                f"{self.per_look_passes}; plain BH (a reading, PRDS not "
                f"established) {len(self.bh_discoveries)}")


def phase_end_control(looks: Sequence[Look], *, phase: str,
                      q: float = PHASE_FDR_LEVEL,
                      per_look_level: float = 0.05) -> PhaseControl:
    """BHY over the full vector of a phase's looks — the ruled control.

    A look with no p-value enters at p = 1: counted in m, never a discovery.
    Refuses an empty phase (no family, no control) and a duplicated trial id
    (one look counted twice is the CL-113 defect in the other direction).
    """
    if not 0.0 < q < 1.0:
        raise LookLedgerMisuse(f"q={q} is not a proper level")
    if not looks:
        raise LookLedgerMisuse(f"phase {phase}: no looks, so no family to control")
    ids = [lk.trial_id for lk in looks]
    if len(set(ids)) != len(ids):
        dup = sorted({i for i in ids if ids.count(i) > 1})[:5]
        raise LookLedgerMisuse(
            f"phase {phase}: trial ids repeat ({dup}) — one look counted twice "
            "inflates m exactly as an inherited verdict deflates it")
    m = len(looks)
    p = [1.0 if lk.p_value is None else float(lk.p_value) for lk in looks]
    unscored = sum(1 for lk in looks if lk.p_value is None)
    c_m = harmonic(m)
    rej, thr = step_up(p, q=q, c=c_m)
    rej_bh, _ = step_up(p, q=q, c=1.0)
    notes = []
    if unscored:
        notes.append(f"{unscored} of {m} looks have no measured p-value; they "
                     "count in m at p=1 and cannot be discoveries")
    return PhaseControl(
        phase=phase, q=q, m=m, m_measured=m - unscored, m_unscored=unscored,
        c_m=c_m, discoveries=tuple(ids[i] for i in rej), threshold=thr,
        bh_discoveries=tuple(ids[i] for i in rej_bh),
        per_look_passes=sum(1 for lk in looks
                            if lk.p_value is not None
                            and lk.p_value <= per_look_level),
        notes=tuple(notes))


def bhy_power_floor(m: int, *, q: float = PHASE_FDR_LEVEL) -> float:
    """The smallest p-value a lone true edge needs to be discovered among m.

    With one discovery the BHY threshold is q / (m·c(m)). This is the ruling's
    own reversal condition made computable: *"full coverage costs more trials
    than BHY carries at useful power"* — as m grows the bar falls like
    1 / (m ln m), and a screen calibrated with D draws cannot report a p below
    1 / (D + 1).
    """
    return q / (m * harmonic(m))


def calibration_can_reach(m: int, draws: int, *, q: float = PHASE_FDR_LEVEL) -> bool:
    """Can a calibrated p from `draws` resamples clear a lone BHY discovery?

    The resolution floor of a calibrated p is 1/(draws+1) (`screen_core`). If
    that floor sits above `bhy_power_floor(m)`, a phase of m looks with a
    single true edge can NEVER discover it — however strong the edge is.
    """
    return 1.0 / (draws + 1) <= bhy_power_floor(m, q=q)


def draws_needed(m: int, *, q: float = PHASE_FDR_LEVEL) -> int:
    """The fewest calibration draws whose floor reaches a lone BHY discovery."""
    return int(math.ceil(1.0 / bhy_power_floor(m, q=q))) - 1


#: Headroom on the forecast m when a look's continuation is CAPPED before the
#: phase's m is known (F08 / CL-77, R-CL77-1 O2c, PROVISIONAL).
#: R1 — BASIS: **chosen a priori** (research/R-CL77-1-phase-end-bhy-reach-four-steps.md,
#: step 3, "Broken on the cap"): Q3 to Q4 grew 1.77x on the pro-rata projection,
#: so 1.5 on the LARGER of the last phase's m and the current pro-rata m already
#: covers it. **The cap decides nothing**: every look still capped at phase end
#: is topped up to `draws_needed(m_final)` from its snapshot
#: (`screen_core.top_up`); the headroom only spreads the compute across the
#: phase. A different figure moves cost, never a verdict.
CONTINUATION_HEADROOM = 1.5


def continuation_cap(last_phase_m: int, pro_rata_m: int, *,
                     headroom: float = CONTINUATION_HEADROOM,
                     q: float = PHASE_FDR_LEVEL) -> int:
    """The draws a look's continuation may run before phase end.

    `draws_needed(ceil(headroom * max(last_phase_m, pro_rata_m)))`. Refuses
    when neither forecast is positive: a cap sized to no m is a guess.
    """
    m_hat = max(int(last_phase_m or 0), int(pro_rata_m or 0))
    if m_hat < 1:
        raise LookLedgerMisuse(
            "no forecast m (last phase and pro-rata both empty): a continuation "
            "cap sized to nothing would be a guess")
    return draws_needed(int(math.ceil(headroom * m_hat)), q=q)
