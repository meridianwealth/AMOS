r"""A struck item that keeps recurring attacks the REFUTATION, not the finding.

`HC-39f`. The pin: **"reasoned-only entries reopen on lighter recurrence
than measured; nothing silently withheld."**

WHY THE OBVIOUS DESIGN IS THE WRONG ONE
=========================================
Hussain, 2026-09-24, asked whether the checker consults the struck list
before filing — *"does the health order check it before it would add things
to the open items"* — and then, before any answer could be built on:
**"whats the better way because it could be so we were wrongy refuting as
well."**

That kills the obvious design. **A struck list used as a suppression FILTER
is a one-way ratchet: a wrong refutation becomes permanent AND invisible.**
The same hazard has already been caught twice in this estate — the relook's
one-way look (addendum 380) and the intraday probe's permanent verdict
(addendum 383).

Then: **"it becomes a two way ratchet and we triangulate, yes?"** — and
triangulation needs a THIRD bearing, or it is two claims arguing.

      the refutation's ORIGINAL measurement    bearing 1
      the finding's RECURRENCE                 bearing 2
      a RE-MEASUREMENT now                     bearing 3  <- the tiebreaker

THE FOUR RULES, IMPLEMENTED
=============================
  1. **NOTHING IS SUPPRESSED.** A finding matching a struck entry still
     FILES, annotated with the entry that struck it. *"Silence is what made
     the one-way ratchet dangerous; annotation costs nothing and hides
     nothing."*
  2. **IT DOES NOT ESCALATE AS A FINDING.** Its rung is held — we do not
     re-litigate a killed item at boiling point.
  3. **ITS RECURRENCES ACCRUE AGAINST THE REFUTATION.** Past a threshold
     the REFUTATION escalates for re-examination. **This is the reverse
     direction, and it is what makes a wrong refutation self-correcting —
     caught by the very thing it was suppressing.**
  4. **THE THIRD BEARING BREAKS THE TIE.**

THE TWO THRESHOLDS, AND NEITHER IS INVENTED
=============================================
The pin asks that reasoned entries reopen on *lighter* recurrence than
measured ones. Rather than pick two numbers, the difference is taken in
KIND, which is what the sources actually support:

      REASONED   recurrence alone reopens it, at the estate's own ruled
                 standing figure (`work_orders.STANDING_RUN_DAYS` = 3 =
                 `AMBER_PERSISTENCE_DAYS`). A refutation with no
                 measurement behind it should not outlast the evidence
                 standard the estate already uses for "this is a
                 condition, not a chart point"
      MEASURED   recurrence ALONE never reopens it. A measured refutation
                 was itself evidence, so overturning it needs evidence of
                 the same kind — which is bearing 3, not a bigger count.
                 *"Recurrence versus refutation is a standoff; a
                 re-measurement is a verdict"*

**That is the lighter/heavier distinction in its strongest honest form**, and
it needs no second constant, so there is no second constant to get wrong.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .struck_list import StruckEntry, basis_of
from .work_orders import STANDING_RUN_DAYS

#: What the ratchet can conclude. The subject of the last two is the
#: REFUTATION, not the finding — that is the reverse direction.
RATCHET_STATES = (
    "NOT_STRUCK",            # no declared struck entry covers this
    "STRUCK_ANNOTATED",      # filed, annotated, rung held
    "REFUTATION_CONTESTED",  # recurrence is enough; re-examine the refutation
    "REFUTATION_NEEDS_REMEASUREMENT",   # standoff; bearing 3 required
)


@dataclass(frozen=True)
class RatchetVerdict:
    """What to do with a finding that a struck entry covers."""

    state: str
    files: bool                 #: ALWAYS True. Nothing is suppressed.
    rung_held: bool
    entry: Optional[StruckEntry]
    annotation: str
    reexamine_refutation: bool

    def __post_init__(self) -> None:
        if not self.files:
            raise ValueError(
                "a struck finding still FILES — suppression is the one-way "
                "ratchet HC-39f exists to refuse")


def assess(entry: Optional[StruckEntry], recurrence: Optional[int],
           remeasured_still_refuted: Optional[bool] = None) -> RatchetVerdict:
    """The ratchet, for one finding.

    `entry` is the DECLARED struck entry covering it, or None.
    `recurrence` is distinct run days from `finding_persistence`; None is
    UNCOUNTED and never counts as evidence.
    `remeasured_still_refuted` is bearing 3 and is None until someone runs
    it — **the absence of a re-measurement is never read as agreement with
    either side.**
    """
    if entry is None:
        return RatchetVerdict(
            state="NOT_STRUCK", files=True, rung_held=False, entry=None,
            annotation="", reexamine_refutation=False)

    basis = basis_of(entry)
    note = (f"struck as {basis}: {entry.item} — {entry.why[:120]} "
            f"(from {entry.source}). Filed and annotated, not suppressed; "
            f"its rung is held rather than climbing.")

    if remeasured_still_refuted is True:
        return RatchetVerdict(
            state="STRUCK_ANNOTATED", files=True, rung_held=True,
            entry=entry,
            annotation=note + " Bearing 3 re-measured and the refutation "
                               "STANDS.",
            reexamine_refutation=False)
    if remeasured_still_refuted is False:
        return RatchetVerdict(
            state="REFUTATION_CONTESTED", files=True, rung_held=True,
            entry=entry,
            annotation=note + " Bearing 3 re-measured and the refutation "
                               "DID NOT HOLD — re-examine it.",
            reexamine_refutation=True)

    persistent = recurrence is not None and recurrence >= STANDING_RUN_DAYS
    if persistent and basis == "REASONED":
        return RatchetVerdict(
            state="REFUTATION_CONTESTED", files=True, rung_held=True,
            entry=entry,
            annotation=note + f" Recurred on {recurrence} run days against "
                              "a REASONED refutation — recurrence is "
                              "measurement and reasoning is not, so the "
                              "refutation is contested.",
            reexamine_refutation=True)
    if persistent:
        return RatchetVerdict(
            state="REFUTATION_NEEDS_REMEASUREMENT", files=True,
            rung_held=True, entry=entry,
            annotation=note + f" Recurred on {recurrence} run days against "
                              "a MEASURED refutation. That is a standoff, "
                              "not a verdict: re-run the refutation's own "
                              "test on today's data (bearing 3).",
            reexamine_refutation=False)
    return RatchetVerdict(
        state="STRUCK_ANNOTATED", files=True, rung_held=True, entry=entry,
        annotation=note, reexamine_refutation=False)
