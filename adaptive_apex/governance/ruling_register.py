"""The ruling register — every ratified ruling, machine-readable.

R-GOV-1 (ratified Hussain, 2026-08-14): *"A machine-readable register of
ratified rulings, with a conformance check that fails when a ruling is in
force but absent from the ledger."*

THE GROUND: THREE OCCURRENCES IN ONE WEEK
==========================================
* **R-EST-3/5/6** — ratified, absent, cured in `300a2a4`.
* **R-TB-4** — mid-cure when the fit-scoping pass ran.
* **R-PS-1/2/3** — absent across TWO SESSIONS while three briefs were built on
  them. The parameter-store brief could name envelope fields but not their
  admissible values, because it could not read the rulings it was scoping
  against.

**THE PATTERN, NOT THE INSTANCES.** A ruling reaches the record only when a
write turn is *instructed* to carry it. A ruling that SHAPES work without
being the work's SUBJECT therefore falls through — which is why all three
gaps involved rulings used as premises rather than as deliverables. Nothing
systematically catches it; the R2 disposition check catches it only because a
human runs it at the start of every turn, and a check that depends on
remembering to look is the thing being replaced.

HOME: `governance/`
--------------------
Not `contracts/` (definitions without state) and not `runtime/` (stateful
services and ledgers) — R-PS-2 draws that line and a ruling register is
neither. It is a governance record, and `governance/` already holds
`authority.py` and `gate_evidence.py`.

THE RECORD IS THE SOURCE; THE CHECK READS IT
---------------------------------------------
R-VOC-2's partition check establishes the shape, and its
`test_the_register_is_never_defined_in_this_file` establishes that the shape
must be asserted rather than trusted. The register lives here; the conformance
check in `tests/` reads it and never defines it. Reversed, the check would BE
the record and the two would be one file pretending to be two.

WHAT "IN FORCE" MEANS, AND THE TRANSIENT THIS MUST EXPRESS
===========================================================
A ruling is IN_FORCE when it has been ratified and neither superseded nor
withdrawn. But **ratified-and-not-yet-written is a LEGITIMATE TRANSIENT
STATE** — a ruling is ratified in conversation and the ledger entry is owed by
the next write turn. A check that cannot express it will either fire falsely
on every ruling made mid-turn, or be switched off; both end with the check
gone.

So the register carries `PENDING_RECORD`, and **the check runs in BOTH
directions**:

* IN_FORCE and ABSENT from the ledger → **FAILS.** The gap R-GOV-1 exists for.
* PENDING_RECORD and PRESENT in the ledger → **FAILS.** The entry was written
  and nobody promoted the status, so the register has started lying in the
  safe-looking direction. Without this, `PENDING_RECORD` becomes a permanent
  parking space and the register decays into a list of things once intended.

A pending ruling must also name WHAT OWES IT (`pending_reason`), so the debt
is attributable rather than merely counted.

**No clock is read to age a pending entry.** A staleness rule would need
wall-clock time, which the determinism rule forbids on any checked path, and
would make the check's verdict depend on when it ran. The two-way check does
the work instead: the pending state cannot survive the ledger entry that
resolves it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class RulingStatus(Enum):
    """Why a ruling is or is not binding today."""

    #: Ratified, binding, and its ledger entry is written.
    IN_FORCE = "IN_FORCE"
    #: Ratified and binding, but the ledger entry is still owed. A legitimate
    #: transient — see the module docstring — never a resting place.
    PENDING_RECORD = "PENDING_RECORD"
    #: Replaced by a later ruling. Retained, never deleted: §15's posture, and
    #: `CostRegistry` keeping Kraken v1 with `effective_to` closed.
    SUPERSEDED = "SUPERSEDED"
    #: Ratified then withdrawn without a replacement.
    WITHDRAWN = "WITHDRAWN"
    #: **NOT YET RATIFIED, AND NOT YET NEEDED.** An open question that becomes
    #: REQUIRED when a stated condition holds.
    #:
    #: `PENDING_RECORD` cannot express this and using it would be wrong in
    #: both directions: that status means "ratified, ledger entry owed", so
    #: its both-ways check fires the moment the entry is written — and a
    #: question nobody has answered is not a ruling awaiting transcription.
    #: The distinction is between a DEBT (record what was decided) and a
    #: TRIGGER (decide when the condition arrives).
    PENDING_TRIGGER = "PENDING_TRIGGER"


#: Statuses that bind today. A ruling in either must be findable by a reader.
#:
#: `PENDING_TRIGGER` is deliberately absent: it is an open QUESTION, not a
#: ruling, and treating it as binding would let an unanswered question look
#: like a decision.
BINDING = (RulingStatus.IN_FORCE, RulingStatus.PENDING_RECORD)

#: `R-` then a family then a number. Matches every ruling id in the estate.
RULING_ID = re.compile(r"^R-[A-Z]{2,4}-\d+$")


class RulingMalformed(ValueError):
    """A register entry does not carry what a ruling must."""


@dataclass(frozen=True)
class Ruling:
    """One ratified ruling.

    WHAT IDENTIFIES A RULING, and why each field is required:

    * `ruling_id` — the stable handle everything else cites. Format-checked,
      because a typo'd id is a ruling that silently cannot be found.
    * `ratified_on` / `ratified_by` — a ruling without a date and a ratifier
      is an assertion, not a governance act. §51's own posture.
    * `text` — **VERBATIM.** Not a summary. The estate has already been bitten
      by a paraphrase recorded under the word "verbatim": addendum 61's R-PS-1
      collapsed a two-conjunct requirement into "a resolution rule", and the
      build scoped against it would have implemented one check where the
      ruling requires two.
    * `basis` — R1. A ruling whose grounds are not recorded cannot be
      re-examined, only re-litigated.
    """

    ruling_id: str
    ratified_on: str
    ratified_by: str
    text: str
    basis: str = ""
    status: RulingStatus = RulingStatus.IN_FORCE
    #: Which ruling replaced this one. Required when SUPERSEDED.
    superseded_by: Optional[str] = None
    #: What owes the ledger entry. Required when PENDING_RECORD, so the debt
    #: is attributable rather than merely counted.
    pending_reason: str = ""
    #: What makes this question live. Required when PENDING_TRIGGER, and
    #: MECHANICAL rather than prose: a note decays, a checked condition does
    #: not. The conformance check evaluates it.
    trigger_condition: str = ""

    def __post_init__(self) -> None:
        if not RULING_ID.match(self.ruling_id):
            raise RulingMalformed(
                f"{self.ruling_id!r} is not a ruling id of the form R-FAM-N. "
                "A typo'd id is a ruling nothing can find.")
        if not self.ratified_on or not self.ratified_by:
            raise RulingMalformed(
                f"{self.ruling_id}: a ruling without a date and a ratifier is "
                "an assertion, not a governance act.")
        if len(self.text) < 40:
            raise RulingMalformed(
                f"{self.ruling_id}: the text is too short to be the ruling "
                "itself. This field is VERBATIM, not a summary — a paraphrase "
                "recorded here is the defect addendum 61 already produced.")
        if self.status is RulingStatus.SUPERSEDED and not self.superseded_by:
            raise RulingMalformed(
                f"{self.ruling_id} is SUPERSEDED by nothing named. A ruling "
                "replaced by an unnamed successor cannot be followed forward.")
        if self.status is RulingStatus.PENDING_TRIGGER and not self.trigger_condition:
            raise RulingMalformed(
                f"{self.ruling_id} is PENDING_TRIGGER with no condition. A "
                "question that becomes live 'at some point' is a note, and a "
                "note decays; the condition must be checkable or the entry is "
                "a parking space with extra steps.")
        if self.status is RulingStatus.PENDING_RECORD and not self.pending_reason:
            raise RulingMalformed(
                f"{self.ruling_id} is PENDING_RECORD with no reason. A pending "
                "entry must name what owes it, or the transient becomes a "
                "parking space and the register decays into a list of things "
                "once intended.")

    @property
    def binds(self) -> bool:
        return self.status in BINDING


#: THE REGISTER. Seeded 2026-08-14 with the rulings R-GOV-1's ground names.
#:
#: **NOT the full history.** It is seeded with the rulings that demonstrated
#: the gap, and grows as rulings are made. A register claiming completeness it
#: does not have would be worse than a partial one honestly labelled — see
#: `test_the_register_does_not_claim_to_be_exhaustive`.
RULINGS: tuple = (
    Ruling(
        ruling_id="R-GOV-1",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        text=("A machine-readable register of ratified rulings, with a "
              "conformance check that fails when a ruling is in force but "
              "absent from the ledger."),
        basis=("Three occurrences in one week: R-EST-3/5/6 (cured in "
               "300a2a4); R-TB-4 (mid-cure when the fit-scoping pass ran); "
               "R-PS-1/2/3 (absent across two sessions while three briefs "
               "were built on them — the parameter-store brief could name "
               "envelope fields but not their admissible values, because it "
               "could not read the rulings it was scoping against). Rulings "
               "reach the record only when a write turn is instructed to "
               "carry them; nothing systematically catches the gap."),
    ),
    Ruling(
        ruling_id="R-PS-1",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        text=("A fitted parameter set carries two times, and both bind: "
              "fit_input_span_end <= effective_at guards data lookahead; "
              "recorded_at <= effective_at guards selection lookahead. "
              "Neither implies the other — a set stamped June but fitted "
              "through August passes a knowledge-time-only check for a July "
              "call while carrying six weeks of future data. Absence and "
              "ambiguity follow CostRegistry: no default, no nearest match, "
              "raise. Recorded limit: this checks against a declaration; "
              "declarations are graded as Track B's sidecars grade theirs."),
        basis=("§29's CostSchedule.covers(as_of, known_by) supplies one of "
               "the two times and not the other: a cost schedule is OBSERVED, "
               "so its knowledge time is the only lookahead axis. A parameter "
               "set is INFERRED from a span of data, which adds a second axis "
               "the precedent has no analogue for."),
    ),
    Ruling(
        ruling_id="R-PS-2",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        text=("The parameter store lives in runtime/: contracts/ holds "
              "definitions without state; runtime/ holds stateful services "
              "and ledgers."),
        basis=("The line already drawn by contracts/regime.py (definitions, "
               "no state) against runtime/capital_state.py, "
               "runtime/pause_state.py and runtime/call_store.py (ledgers)."),
    ),
    Ruling(
        ruling_id="R-PS-3",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        text=("The call store is built before the parameter store, because "
              "the anti-gaming guarantee needs both bitemporal resolution "
              "and recorded past decisions, and regime had only the first."),
        basis=("The cost registry's protection has exactly these two "
               "components. It is also RG2-4's blocker."),
    ),
    Ruling(
        ruling_id="R-TB-4",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        text=("Completeness is declared, not inferred. The provenance schema "
              "carries a machine-readable trusted-bar count — the number of "
              "bars from the start of the series that are complete. Bars "
              "beyond it are declared incomplete and must not be consumed: "
              "excluded from replay windows and from fitting, with the "
              "exclusion visible rather than silent. The series still loads; "
              "only the incomplete tail is refused. A consumer that ignores "
              "the marker is the defect."),
        basis=("All three Binance series end on a bar that had not closed "
               "when written, confirmed three independent ways. R-TB-1's "
               "spacing check cannot see this and never will: an in-progress "
               "bar carries a perfectly ordinary stamp, and the check tests "
               "INTERVAL where what is wrong is COMPLETENESS."),
    ),
    Ruling(
        ruling_id="R-EST-10",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        text=("MIN_DIAGONAL = 0.80 is ratified as R-EST-3's conjunct-3 "
              "threshold, empirically anchored below every published "
              "financial value."),
        basis=("Proposed a priori from expected duration 1/(1-p) = 5 bars. "
               "Ratified because the multivariate fit's diagonals "
               "(0.944/0.967/0.957) clear it with margin while the "
               "univariate fit's (0.752/0.642) failed it decisively - the "
               "threshold discriminated exactly where it was meant to."),
    ),
    Ruling(
        ruling_id="R-EST-11",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        text=("MIN_SD_RATIO = 1.5, measured on the return-feature "
              "conditional standard deviation, is ratified as R-EST-3's "
              "conjunct-4 threshold, and is recorded as the "
              "WEAKEST-EVIDENCED conjunct."),
        basis=("A priori, from position size scaling as 1/volatility: a 1.5x "
               "volatility difference implies a ~33% sizing difference, the "
               "smallest that changes an allocation. Recorded as weakest "
               "because no measurement supports the figure - unlike "
               "MIN_DIAGONAL, which the two fits discriminated between."),
    ),
    Ruling(
        ruling_id="R-EST-12",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        text=("The two-state fallback must clear the same bars before LIVE "
              "USE, not before fitting. Parameter sets emitted meanwhile "
              "carry a research-only marking which the live path must "
              "refuse."),
        basis=("R-EST-3 specifies two states as the fallback without a floor "
               "of its own, so a fallback can be emitted that would fail the "
               "three-state test. Gating the FIT would suppress evidence; "
               "gating LIVE USE withholds reliance. The multivariate "
               "two-state fallback (0.975/0.982) clears the bars; the "
               "univariate one (0.752/0.642) does not."),
    ),
    Ruling(
        ruling_id="R-EST-13",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        text=("Best-of-N random restarts are required for the multivariate "
              "fit. The seed and the restart count are both recorded, and "
              "the likelihood spread is carried as a stated gap. N itself is "
              "DEFERRED."),
        basis=("Measured: across 30 restarts the three-state log-likelihood "
               "ranged 4493.78..4958.01 and only 4 of 30 reached the best "
               "optimum, so a single fit misses it about 87% of the time. N "
               "is deferred because 30 was chosen a priori and then checked, "
               "not derived."),
    ),
    Ruling(
        ruling_id="R-VOC-5",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.PENDING_TRIGGER,
        trigger_condition=(
            "any registered parameter set whose fit input span covers MORE "
            "THAN ONE INSTRUMENT. Checked mechanically against the parameter "
            "store by tests/test_ruling_register_conformance.py."),
        text=("OPEN QUESTION, NOT YET RULED. When an estimator reads more "
              "than one instrument, the regime state naming requires "
              "re-ratification: whether the cross-asset names then apply, "
              "whether both name sets coexist, and what a call means when the "
              "two disagree."),
        basis=("R-VOC-4 divided the vocabulary on the ground that a "
               "single-asset estimator cannot evidence a cross-asset claim. "
               "That ground dissolves the moment the estimator reads more "
               "than one instrument, and the division would then be resting "
               "on a premise that had quietly stopped holding. Registered "
               "with a mechanical trigger rather than as a note because a "
               "note decays and nothing catches it — which is the pattern "
               "R-GOV-1 exists for."),
    ),
)


def by_id(ruling_id: str) -> Optional[Ruling]:
    for ruling in RULINGS:
        if ruling.ruling_id == ruling_id:
            return ruling
    return None


def binding_rulings() -> tuple:
    return tuple(r for r in RULINGS if r.binds)


def pending_rulings() -> tuple:
    return tuple(r for r in RULINGS
                 if r.status is RulingStatus.PENDING_RECORD)


def triggered_questions() -> tuple:
    """Open questions awaiting a condition. Not rulings; not binding."""
    return tuple(r for r in RULINGS
                 if r.status is RulingStatus.PENDING_TRIGGER)
