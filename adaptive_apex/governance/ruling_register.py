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


#: What kind of text a `Ruling.text` holds. See the field for why this exists.
TEXT_PROVENANCE = ("OPERATOR_VERBATIM", "LEDGER_FORMULATION")

#: Statuses that bind today. A ruling in either must be findable by a reader.
#:
#: `PENDING_TRIGGER` is deliberately absent: it is an open QUESTION, not a
#: ruling, and treating it as binding would let an unanswered question look
#: like a decision.
BINDING = (RulingStatus.IN_FORCE, RulingStatus.PENDING_RECORD)

#: `R-` then a family then a number.
#:
#: ~~Matches every ruling id in the estate.~~ **It does not, and that claim was
#: struck 2026-08-27 rather than the pattern widened.** The creation-loop plan
#: carries 21 SUFFIXED ids — `R-EST-3a` through `R-EST-3u` — which this refuses.
#:
#: **REFUSING THEM IS CORRECT AND THE PATTERN IS UNCHANGED.** All 21 attach to
#: one parent and to no other ruling in the estate (measured: 21 distinct, 38
#: occurrences, every one an `R-EST-3` suffix). They are the amendment chain of
#: a single ruling, not 21 rulings, and minting 21 register entries would
#: misrepresent clauses as decisions — while also breaking
#: `test_the_register_does_not_claim_to_be_exhaustive`, which had 5 slots of
#: headroom at the time (79 ledger ids against 74 registered).
#:
#: Widening the pattern to admit them would be changing a check to accommodate
#: a build, which R3 forbids. The constraint's purpose — stated in
#: `__post_init__` — is that a typo'd id is a ruling nothing can find, and that
#: purpose is served.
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
    #: **WHAT KIND OF TEXT `text` IS.** Added 2026-08-14 by the backfill, and
    #: it is the backfill's central finding rather than a convenience.
    #:
    #: `text` is required to be VERBATIM. Registering 46 rulings made it clear
    #: that "verbatim" silently covers two different things:
    #:
    #:   * `OPERATOR_VERBATIM` — the ledger preserves the operator's own words
    #:     inside quotation marks, and those words are what is stored here.
    #:   * `LEDGER_FORMULATION` — the ledger records the ruling in the
    #:     ledger's own prose. No quoted original exists to recover. The
    #:     ruling is no less IN FORCE; what is absent is a quotable original.
    #:
    #: **This is addendum 61's defect generalised.** That entry recorded a
    #: paraphrase under the word VERBATIM, and a build scoped against it would
    #: have implemented one check where the ruling required two. A register
    #: that cannot tell a quote from a formulation reproduces exactly that,
    #: 46 times over, with a governance object's authority behind it.
    text_provenance: str = "OPERATOR_VERBATIM"

    def __post_init__(self) -> None:
        if not RULING_ID.match(self.ruling_id):
            raise RulingMalformed(
                f"{self.ruling_id!r} is not a ruling id of the form R-FAM-N. "
                "A typo'd id is a ruling nothing can find.")
        if not self.ratified_on or not self.ratified_by:
            raise RulingMalformed(
                f"{self.ruling_id}: a ruling without a date and a ratifier is "
                "an assertion, not a governance act.")
        if self.text_provenance not in TEXT_PROVENANCE:
            raise RulingMalformed(
                f"{self.ruling_id}: text_provenance {self.text_provenance!r} "
                f"is not one of {sorted(TEXT_PROVENANCE)}. A register that "
                "cannot say whether it holds a quote or a restatement is the "
                "addendum-61 defect with a governance object's authority.")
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

    # ══════════════════ THE 2026-08-14 BACKFILL (R-GOV-1, part 3)
    #
    # 36 inventory rulings + 12 coverage-track rulings.
    #
    # **THE R-COV IDS ARE NEW HANDLES MINTED HERE — NOT IDS THE RULINGS
    # WERE RATIFIED UNDER.** The coverage-track decisions were taken in
    # prose and never carried an id. Nobody should later cite R-COV-3 as
    # though the operator used that name. The R-OM/CER/REG/VOC/TB/EST/
    # WIRE/TOOL/BV ids are originals and appear in the ledger as such.
    #
    # Every entry's ledger record was confirmed by word-boundary search
    # before it was written. None was invented; six were found to have a
    # record but NO quotable original, and they carry LEDGER_FORMULATION
    # rather than a manufactured quote.
    Ruling(
        ruling_id="R-OM-1",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "`Observation` carries the data resolution, and is specified in "
              "SS35 as prose in the manner of OBJ-RUN. The regime call is a "
              "canonical object carrying the distribution, the FILTERED/SMOOTHED "
              "marker and the uncertainty reason. OBJ-RUN's three scalars are "
              "retained as a derived, non-settable projection. Basis: "
              "master-data-with-read-only-copies is a recognised SSOT "
              "configuration (\"Single source of truth\", Wikipedia; verified "
              "2026-08-13). Canonical estimation produces a distribution - "
              "Hamilton 1989, Econometrica 57(2); Rabiner 1989, Proc. IEEE 77(2); "
              "Zucchini, MacDonald & Langrock 2016, CRC Press. F"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-OM-2",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "The uncertainty closed set moves to a neutral spec-level home read "
              "by both production and the oracles; neither imports from the "
              "other. The pinned copy in `family_c_rev.py` stays untouched and "
              "becomes a conformance check via one equality test. Basis: the SSOT "
              "principle; oracle/SUT independence mandated in DO-178C, ISO 26262, "
              "FDA guidance and IEEE 1012 (NASA Software Engineering Handbook "
              "R084; verified 2026-08-13)."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-OM-3",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "`is_backfill`/`revises_seq` and FILTERED/SMOOTHED are retained as "
              "two formally distinct time axes - observation arrival versus the "
              "call's information set. Neither merged nor derived from the other. "
              "The axis definitions are recorded in the spec. Basis: the "
              "valid-time/transaction-time distinction, standard in finance - "
              "Neelamegam, Bhogal, Samimi & Ozturkoglu 2026, J. Data, Information "
              "and Management 8:71-96, DOI 10.1007/s42488-026-00162-x (verified "
              "2026-08-13); Hamilton 1989; and SS29's own `covers(as_of, "
              "known_by)` precedent."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-OM-4",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "`REGIME_UNCERTAIN` is derived: entry follows from the distribution "
              "being MIXED_OR_UNCERTAIN and is never independently set. SS36 line "
              "25's envelope attaches to the transition record, not to the "
              "derived value. The same pattern is reserved for "
              "`TRANSITION_IN_PROGRESS` and `SHIFT_DETECTED`. Basis: the SSOT "
              "copy taxonomy - independently updated copies require "
              "reconciliation (verified); derived state is computed, not saved "
              "(event-sourcing projection principle)."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-OM-5",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "SS21's confidence clause is rewritten, not retired. A regime call "
              "carries a conviction score, derived from its distribution and "
              "never independently set. PROPOSED FORMULA - the geometric mean of "
              "two components, both pure functions of the distribution: "
              "conviction = sqrt( C x M ) C = 1 - H(p) / ln(k) normalised "
              "concentration; H is Shannon entropy over the call's k states, k <= "
              "3 M = p(1) - p(2) dominance margin: largest state probability less "
              "the second largest k = 1 => conviction = 1.0 by construction (ln 1 "
              "= 0; stated rather than left to a division by zero) Provenance "
              "(R1): CHOSEN A PRIORI from"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-BV-1",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Replay and backtest results from runs whose strategy read both the "
              "`_d` and `_4h` families are INVALID, not removed. Ground: "
              "fabricated resolution. The Step 4 narrowed report, verified at "
              "HEAD, found `ReplayRunner._event_to_market_event` and "
              "`StrategyTester._event_to_market_event` map one CSV series into "
              "both contracts, and `ReplayFeatureEnricher` computes both "
              "indicator families from the same arrays - values equal by "
              "construction. Live and EODHD paths merely discard a known interval "
              "at one site each. The reversal path is open, per the "
              "BLOCKED-not-removed pattern. Warning blocks land at the ei"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-CER-1",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Five limbs across four scenarios retired, SS46.3 ground (b): C1-4, "
              "C4-1, C4-2, C4-3, and C4-4's confidence limb only. Three retained "
              "unchanged: C1-1 (SOUND, failing honestly, no defect), C1-2 "
              "(BLOCKED), C1-3 (BLOCKED, same cause). C4-4's closed-set limb "
              "intent is carried forward - that limb was sound. Net 5, not 8. The "
              "eight-scenario framing that preceded this package overstated the "
              "retirement by three."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-CER-2",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "As documented in the package's Section 2. C4-1 and C4-2's ground "
              "stands CORRECTED to the `cost_schedule_used` field-semantics "
              "defect, not the original regime-citation ground. The correction "
              "matters beyond bookkeeping: the oracles filter `cost_schedule_used "
              "== \"MOMENTUM\"` / `== \"REVERSION\"`, while that field carries "
              "the cost-provenance identifier, populated as "
              "`f\"{schedule_id}@{schedule_version}\"` and shaped like "
              "`KRAKEN_BTC_USD_SPOT_TAKER@v3`. The limbs are unreachable by "
              "construction and would remain unreachable under any regime "
              "implementation whatsoever - which the regime-citation ground wou"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-CER-3",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "Effective N is bought only with genuinely distinct scenarios; "
              "additional variants within existing families do not help."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-CER-4",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Not a new ruling - a design constraint on the replacement "
              "scenario. The persistence question replacing C4-3's intent must be "
              "scoped explicitly to DISTRIBUTIONAL MOVEMENT - a stated TV-based "
              "or support-set persistence measure - and must explicitly EXCLUDE "
              "any exposure-side condition. It may not read `exposure_fraction` "
              "or any capital-state field. This keeps it structurally distinct "
              "from C1-2's exposure-persistence intent even after C1-2 unblocks, "
              "which is the hazard the package flagged: C1-2 is RETAINED, so a "
              "variant of its intent would put two live scenarios on one question "
              "rather than a new q"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-CER-5",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "As documented in Section 5. 5a - seven candidates, registrable AND "
              "scoreable now: support cap 3; sum-to-1; closed-set enforcement "
              "including the empty string; MIXED_OR_UNCERTAIN may not carry mass; "
              "boundary consistency (conviction zero at a tie); FILTERED-only "
              "gating, negative half; EVT-013 never firing on an unsubstantiated "
              "label switch, negative half. 5b - BLOCKED on the estimator ruling: "
              "INSUFFICIENT_HISTORY on thin data; EVT-013's substantive firing "
              "behaviour; the prefix property - appending data never changes a "
              "past FILTERED call. 5c - BLOCKED on a synthetic harness: "
              "ground-truth accuracy"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-CER-6",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "eight new scenarios in two families. The denominator moves by +2 "
              "families, and the effective-N arithmetic is recomputed on the "
              "amended register rather than on the one the figures were derived "
              "against"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-CER-7",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "the C4-4 split was unimplementable: a limb lives inside one oracle "
              "function, excising it requires editing byte-pinned "
              "family_c_rev.py, and the removal mechanism operates on whole "
              "scenarios as SS46.3's clause does. Four whole scenarios leave "
              "rather than five limbs"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-REG-1",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "SS46.3's size clause amended. From '176 scenarios in 44 families' "
              "to '179 scenarios in 46 families,' with the effective floor "
              "recomputed as derived from it: 179 2.2 = 81.36. Attached "
              "requirement: a conformance check binds the architecture's stated "
              "size to the register's actual size - divergence fails the suite, "
              "naming both figures and the SS-reference. The check detects and "
              "reports; it never amends (SS51.3)."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-REG-2",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "The effective-N floor stands at 80. The floor is a ratified "
              "adequacy criterion, independent of register size; it does not "
              "track the register. The enlarged register clears it with 1.36 of "
              "margin, and that margin is intentional headroom against a future "
              "retirement re-breaching."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-REG-3",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "The ICC ceiling is pinned at 0.4000, independent of register size."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-TOOL-1",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "Fix the parser; do not unfence the architecture files. "
              "`strip_code` becomes whole-body-fence aware. The signature is "
              "verified unambiguous across all 53 files: exactly two bare fences, "
              "opening in the header region, closing on the final line; no file "
              "carries one, three, or more. Interior fenced snippets elsewhere in "
              "the vault remain stripped."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-VOC-1",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "Regime states name behaviour, not asset class. CRYPTO_RISK_ON and "
              "CRYPTO_RISK_OFF are retired from the vocabulary. Retaining them "
              "would give one market condition two possible labels with no rule "
              "for choosing between them, so cross-asset comparison would measure "
              "label inconsistency rather than detector skill. Asset class may "
              "condition decisions; it does not name states. Asset-class analysis "
              "is preserved and improved - every call attaches to an instrument "
              "carrying its asset class, so results group by asset class after "
              "the fact against a single shared vocabulary."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-VOC-2",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "The vocabulary conformance mechanism is the exact partition you "
              "proposed: set(PINNED) == set(REGIME_STATES) | RETIRED_STATE_NAMES. "
              "It is built here rather than deferred because its anchor is SS21, "
              "which this turn writes - and because a ratified-but-unimplemented "
              "ruling is a state this programme has already been bitten by three "
              "times."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-VOC-3",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "The regime state vocabulary is enumerated in SS21, adjacent to the "
              "uncertainty closed set, cross-referenced to SS35's object and to "
              "contracts/regime.py as the runtime copy. Rationale per R-S5-2's "
              "ratified principle: SS21 already owns the rule layer for regime "
              "calls - distribution, conviction, uncertainty closed set - and the "
              "state vocabulary is the same kind of fact (what a call may say), "
              "so it joins its own kind rather than scattering; cross-references "
              "keep the fresh-context half."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-VOC-4",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "the fitted states take SINGLE-ASSET behavioural names - "
              "LOW_VOLATILITY_RANGE, VOLATILE_DRAWDOWN, VOLATILE_ADVANCE - "
              "because a single-instrument estimator cannot evidence a "
              "cross-asset claim. The proposed cross-asset mapping is refused on "
              "that ground"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-TB-1",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "\"Every dataset declares its bar interval in a sidecar file "
              "travelling alongside it, and the loader performs a mandatory "
              "spacing cross-check, refusing on mismatch. Neither half suffices "
              "alone: a declaration can be wrong undetected; measured spacing "
              "yields a number without a unit (bars.csv spaces at 60 units, unit "
              "unstated). Posture follows CostRegistry - no default, no nearest "
              "match, raise rather than guess. Filename parsing is refuted as a "
              "provenance source on evidence at HEAD: data/btc_1m_march.csv is "
              "uniform 14400-second spacing (4-hour bars) behind a filename whose "
              "'1m' means one month of h"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-TB-2",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "\"Feature building, data loading, and provenance are shaped to "
              "accommodate N timeframes from the outset; adding a resolution is "
              "registering another series with its own sidecar and spacing check, "
              "never a rewrite. Trading, testing, and backtesting are all "
              "expected to run across multiple timeframes, so no "
              "single-resolution assumption may be baked into what you build now. "
              "The foundation is populated with the series that honestly exist "
              "today: where a timeframe's series is absent, its features are "
              "simply not built - not defaulted, not fabricated, not inferred "
              "from another resolution. This resolves th"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-TB-3",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "\"A decision at moment t may use, from any resolution, only bars "
              "whose close time is at or before t. A bar still open at t does not "
              "exist for that decision. Riders: a stale bar is reported stale, "
              "never carried forward - advancing one manufactures a bar that "
              "never existed; 'at t' is admissible, after t is not (consistency "
              "with the seam's observation-side verification, addendum 53 - two "
              "anti-lookahead rules must not differ by one bar). Bases: "
              "close-not-stamp from SS35's 'only data available at the time it "
              "describes'; no-carry-forward chosen a priori with reasoning "
              "stated. This binds every decisio"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-EST-1",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "The estimator seam receives a window of market events, not a "
              "single event. Basis: a fitted approach (Hamilton's "
              "regime-switching filter, Rabiner's forward algorithm) requires "
              "prefix access a single-event seam cannot provide; a stateless "
              "rules estimator is unaffected, since it may ignore depth it does "
              "not use."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-EST-2",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "The seam carries `computed_at`. Basis: a stateful estimator cannot "
              "stamp, order, or replay its own transitions without knowing the "
              "moment of the call it updates on - and the discipline already "
              "exists at `observe(, equity, computed_at)`, which refuses a "
              "reading without one on the stated principle that a caller who has "
              "not decided what timestamp a value belongs to has not decided "
              "whether it is replayable."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-EST-3",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "the state count is selected by a diagnostic rather than asserted: "
              "a fit is admissible only where every criterion passes - minimum "
              "smoothed mass, diagonal persistence, and separation between state "
              "means - and a count that fails any of them is not carried forward "
              "as if it had passed"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed. "
               "**THE ID IS REUSED IN A PLAN DOCUMENT FOR A DIFFERENT "
               "RULING, AND THIS ENTRY IS THE BINDING ONE.** Found "
               "2026-08-27. `amos_creation_loop_v21.yaml`'s "
               "`rulings_in_chat_running_list` opens with 'R-EST-3: three "
               "approaches to regime use (originally arms A/B/C)' and builds "
               "21 amendments on it, R-EST-3a through R-EST-3u. That is a "
               "different subject from the state-count diagnostic recorded "
               "here. **The harm is bounded and was measured before this note "
               "was written:** every citation of R-EST-3 in code uses THIS "
               "meaning — `research/regime_fit.py` implements its four "
               "conjuncts, and R-EST-10 and R-EST-11 are ratified as its "
               "conjunct-3 and conjunct-4 thresholds — so nothing executable "
               "resolves to the loop's meaning. The collision is confined to "
               "a document marked PLAN ONLY. **Not renumbered here.** "
               "Renaming a ratified chain is a governance act, and two "
               "append-only ledger addenda (94, 95) already cite the loop's "
               "suffixed ids, so a renumbering must be a forward mapping "
               "rather than a rewrite. Recorded and surfaced instead."),
    ),
    Ruling(
        ruling_id="R-EST-4",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "no carry-forward chosen a priori with reasoning stated. This binds "
              "every decision, not only regime calls (R-EST-4 is its regime-layer "
              "form)"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-EST-5",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "Floor = the greater of the longest indicator warm-up and 250 bars "
              "(Basel/FRTB-anchored minimum). Above the floor, depth selected by "
              "out-of-sample score with evidence recorded. Expressed in bars, so "
              "each timeframe derives its own duration and registering a new "
              "resolution needs no fresh decision. Fixed to the model version and "
              "travelling with its provenance; changing it is a refit with a "
              "record, never a runtime setting. Adaptive selection deferred with "
              "citation - it outperforms fixed windows but not uniformly, and "
              "adds a second moving part before the first estimator exists."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-EST-6",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "The estimator is fitted.\" With basis, accepted costs - "
              "\"parameter store with SS35 envelope, resolution rule with "
              "refusal, SR 11-7 continuing validation"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-EST-7",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "the observable is a feature vector, not raw returns. At minimum "
              "log returns plus a realized-volatility measure; further features "
              "(drawdown from a rolling peak, a trend or range measure) proposed "
              "by you with R1 bases. Every feature must be stationary - a "
              "documented requirement, since trending indicators mislead the "
              "model and must be differenced or detrended. Every feature must "
              "also be computable from the trusted prefix alone and must obey "
              "R-TB-3: no feature may use a bar that had not closed at the "
              "decision moment."),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-EST-8",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "hmmlearn fits; Apex owns the filter. [...] the forward recursion "
              "is implemented in Apex from the fitted parameters - startprob_, "
              "transmat_, means_, covars_ - not read from a library internal. Do "
              "not depend on _do_forward_pass or any private method. [...] "
              "filtering is the gate-critical computation - it produces the call "
              "that informs a decision"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-EST-9",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "statsmodels becomes a test-side oracle, not production. Validate "
              "your filter implementation against filtered_marginal_probabilities "
              "on a univariate case where both can run"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    # F25 / CL-106 (session A1, 2026-12-02; R-CL106-1, PROVISIONAL, research/R-CL106-1-cited-owners-ask.md):
    # the calibration haircut was ruled in ledger addendum 82 under the id R-EST-9, which the 2026-08-14
    # backfill had already given the oracle ruling above. One id named two rulings and the haircut had no
    # entry. It is registered here under its own id; the mapping is FORWARD, as R-CL-16 / R-EST-3o's.
    Ruling(
        ruling_id="R-EST-16",
        ratified_on="2026-08-25",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "The exit monitor's probability is shrunk toward a base rate before "
              "it is allowed to move a regime forecast: p_adj = base + 0.5 * "
              "(p_raw - base)"),
        basis=("THE CALIBRATION HAIRCUT. Ledger addendum 82 (the second heading "
               "numbered 82), 'R-EST-9, the calibration haircut. RULED 2026-08-25 "
               "(Hussain)', 'Proposed by Hussain during the library re-run'; the "
               "formula is the ledger's own line, so the text is a formulation, not "
               "a quote. Alias: R-EST-9 as titled in addendum 82 and in code before "
               "2026-12-02, which remains valid there - the mapping is FORWARD, not a "
               "rewrite. The register's R-EST-9 is the 2026-08-14 oracle ruling. "
               "Registered by F25 / CL-106 (R-CL106-1, provisional). The F11 fold "
               "(regime_forecast.py's dated block) measured that the ruled "
               "composition loses to HorizonClimatology; adopting another is "
               "Hussain's, and this entry changes nothing about that."),
    ),
    Ruling(
        ruling_id="R-EST-14",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "live-eligibility is DERIVED from the state-count diagnostic and "
              "never stored, and it binds at the DECISION BOUNDARY - not at "
              "parameter resolution and not at call construction. A stored flag "
              "is a second copy of a fact the criteria already carry, and the two "
              "would drift"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-WIRE-1",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "SVC-024 is wired to RECORD and nothing consumes it. Stage one is "
              "designed so no gate criterion can move, and that is asserted by a "
              "test rather than left as a design intention"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-WIRE-2",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "a regime call is current until its successor exists, with no "
              "staleness threshold. RESHAPED AND RATIFIED 2026-08-14: the "
              "recorder sits above the governance gates, and the no-threshold "
              "rule binds the DATA-AVAILABILITY class only. The two classes look "
              "alike at the call site and are not; treating governance refusals "
              "as data gaps would have made staleness unavoidable and required "
              "the very threshold the literature does not supply"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-COV-1",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "G3-1..G3-4 accepted as scoreable: runtime/config_resolution.py "
              "built configuration identity on a decision, the input channel is a "
              "real config file the pipeline reads, and the four move from the "
              "never-classified backlog into the scored set"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-COV-2",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "B1-2's builder docstring states it appends in arrival order "
              "because that's the real order"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-COV-3",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "B1-4's stressor is CONTAINED: the ambiguity ledger's blocking "
              "state is entered and left within the run, so the scenario scores "
              "containment rather than a permanent halt"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-COV-4",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "A3-1..A3-4 accepted; the vendor poller's own offer() API is ruled "
              "a legitimate input channel on the B1 precedent, with the "
              "builder-chosen magnitude disclosed in each builder"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-COV-5",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "A3-4 carries a ruled anti-vacuity guard: its pass depends on "
              "test_the_a3_4_fallback_is_a_response_and_not_apex_behaving_as_it_always_does, "
              "which shows the fallback event is a RESPONSE to the single-source "
              "condition rather than something Apex emits regardless"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-COV-6",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "B4-2's builder docstring states it appends in arrival order, on "
              "A3's precedent and for A3's reason"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-COV-7",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "the four A3/B4 pre-proposal questions are resolved before the "
              "build rather than during it: the input channel, the magnitude "
              "disclosure, the arrival-order statement, and the containment "
              "boundary"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-COV-8",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "C6-1..C6-3 accepted on the stated baseline and route 2. C6-4 is "
              "NOT registered: it needs a registered cross-class universe and "
              "multi-horizon evaluation, and the mechanism is built and waiting "
              "on both"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-COV-9",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "the round-trip cost basis is 160.0 bps, matching the current "
              "Kraken schedule of 80 bps per side. The config scalar is undated "
              "and structurally cannot express a schedule that changed; it "
              "matches the current schedule only"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-COV-10",
        ratified_on="2026-08-13",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "E2-4 is BLOCKED rather than scored, and the blocker is named "
              "rather than restated"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-COV-11",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "RG re-adjudication, parts A-D: RG1-1..RG1-4, RG2-3 and RG2-4 move "
              "to scored - builders carried into the gate dispatch, added to the "
              "injectable allowlist with per-scenario evidence, and lifted from "
              "the BLOCKED set. RG2-1 and RG2-2 stay BLOCKED with corrected "
              "unblockers. A bespoke-path pass is not the deliverable; the "
              "gate-path verdict is"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed."),
    ),
    Ruling(
        ruling_id="R-COV-12",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        # ~~OPERATOR_VERBATIM~~ corrected 2026-12-02 (F25 / CL-918, R-CL918-1 option (a), RULED by
        # Hussain, ledger note 6d451fde): no quoted original of this text exists in the ledger.
        text_provenance="LEDGER_FORMULATION",
        text=(
              "build_rg1_1 drives a real distribution change through detect so "
              "REGIME_STATE_CHANGED is emitted by Apex's own machinery under "
              "EVT-013's ratified criterion (support-set change OR total "
              "variation >= 0.10) - never written by the builder. build_rg1_4 "
              "produces at least one call whose distribution DERIVES "
              "MIXED_OR_UNCERTAIN (R-OM-4: derived, never set) so the closed-set "
              "limb fires"),
        basis=("Registered by the 2026-08-14 backfill (R-GOV-1). Its "
               "ledger record was located by word-boundary search "
               "BEFORE registration, and the kind of text stored is "
               "declared in `text_provenance` rather than assumed. "
               "DATED CORRECTION 2026-12-02 (F25 / CL-918, R-CL918-1 option (a), "
               "RULED by Hussain, ledger note 6d451fde, 'the ones which are ready "
               "are ratified'): the word 'ratified' in this text is the ledger's "
               "own, not Hussain's. EVT-013's criterion (support-set change OR "
               "total variation >= 0.10) is PROPOSED, as addendum 46 and "
               "regime_events.py say, until a production consumer is first wired "
               "to it with a measured rate of fires under an unchanged regime. "
               "This ruling MENTIONS the 0.10 and does not set it. Its substance "
               "stands: the builder drives a real change through detect and never "
               "writes the event. research/R-CL918-evt013-criterion-proposed-or-ratified.md."),
    ),
    # ══════════════ ADDENDA 77-78's RULINGS, REGISTERED (act 2, 2026-08-18)
    #
    # Addendum 77 recorded four rulings and five open questions IN PROSE. The
    # register is id-keyed, so addendum 78 minted handles for them. This is the
    # registration those two entries were building toward.
    #
    # **SEVEN OF THE EIGHT MINTED IDS ARE HERE. R-EST-15 IS NOT**, and its
    # absence is a finding rather than an omission — see the note after the
    # last entry.
    Ruling(
        ruling_id="R-COV-13",
        ratified_on="2026-08-18",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("Reclassify-ten: the universe-gated scenarios move "
              "NOT_APPLICABLE -> BLOCKED under SS46.3. Impossible versus "
              "unbuilt. Arithmetic unchanged; the multi-instrument universe is "
              "named as the shared unblocker."),
        basis=("NOT_APPLICABLE says a scenario can never be exercised; BLOCKED "
               "says it cannot be exercised YET and names what would change "
               "that. Ten scenarios were filed under the first while the "
               "second was true of them, which understates what a "
               "multi-instrument universe would unlock. Same genre as "
               "R-COV-10 and R-COV-11, different scenarios."),
    ),
    Ruling(
        ruling_id="R-COV-14",
        ratified_on="2026-08-18",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("Consolidated control-scope: the anti-vacuity probe is mandatory "
              "pre-scoring for every family; the probe must match each "
              "oracle's own emptiness test; every guard ships with a negative "
              "control that clears its condition and asserts it fires; every "
              "family work order names its class-B (corpus-dead) fields up "
              "front."),
        basis=("Generalises R-COV-5, which ruled an anti-vacuity guard for "
               "A3-4 alone. Each clause was learned from a specific failure: "
               "the probe from RG1-1's vacuous pass; the emptiness-test clause "
               "from H1's probe reporting `inputs_hash` filled because it "
               "defaults to '' rather than None; the negative-control clause "
               "from the corpus-dead guard shipping green and catching 0 of 5; "
               "the class-B clause from J2 and K2 both finding a needed field "
               "absent from their own work orders."),
    ),
    Ruling(
        ruling_id="R-COV-15",
        ratified_on="2026-08-18",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("Halt during an in-flight order is DEFERRED BY NAME. A halt "
              "landing while an order is working leaves that order's state "
              "genuinely unknown until the venue reports, which is the "
              "ambiguity ledger's shape (B1-4's fifth door). Deferred because "
              "Apex places no order on any scored path, and because resolving "
              "it means ruling whether a halt-induced unknown is the same "
              "ambiguity class as a multi-source disagreement."),
        basis=("Recorded at addendum 77 as 'C5-DEFER-1', which is not a legal "
               "ruling id and therefore invisible to `_mentions()`. The name "
               "is retained in prose; this is its handle. Its ledger-presence "
               "test already exists at tests/test_c5_halt_boundary.py:159."),
    ),
    Ruling(
        ruling_id="R-CER-8",
        ratified_on="2026-08-18",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("The R3 departure at 6d4ecee is a KNOWING EXCEPTION. "
              "`test_k1_3s_limb_is_direction_blind` was a defect-pin written "
              "to fail when the k1_3 repair landed. It fired as designed and "
              "was inverted inside the repair act. R3 forbids a check moving "
              "in the act it checks; this is ruled an exception rather than "
              "left unrecorded."),
        basis=("The alternative was a red suite between two commits. Recording "
               "the departure is what keeps R3 a rule with a named exception "
               "rather than a rule quietly broken — and a defect-pin is the "
               "one class of check whose PURPOSE is to fail when the thing it "
               "pins is fixed, which R3 did not anticipate."),
    ),
    Ruling(
        ruling_id="R-KILL-1",
        ratified_on="2026-08-20",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("KC4's deflation method is HANSEN'S SUPERIOR PREDICTIVE ABILITY "
              "test (Hansen 2005). It replaces no earlier ruling: no method "
              "had ever been ruled for KC4, and the register is the proof — "
              "`kill_criteria.py` refused to deflate precisely because none "
              "was pre-registered."),
        basis=("KC1 is measured in RETURN-PER-MAXDD. Every analytic deflation "
               "method — the Deflated Sharpe Ratio in particular — is "
               "defined over a Sharpe ratio or a t-statistic, and NO BRIDGE "
               "from return-per-maxDD to a Sharpe exists in SS6, in FIX4, or "
               "in the vault; `research/detectability.py` and "
               "`scripts/s023_kill_criteria.py` both say so and both decline "
               "to invent one. A bootstrap test recomputes WHATEVER statistic "
               "it is given on each resample, so Hansen's SPA deflates "
               "return-per-maxDD directly and DISSOLVES the bridge problem "
               "rather than inheriting it. Hansen's over White's Reality "
               "Check because White's lets hopeless candidates in the pool "
               "drag the null distribution and loses power for no gain in "
               "guarantee. Benjamini-Hochberg was rejected as the wrong "
               "SHAPE: it controls the false-discovery rate across many "
               "retained hypotheses, and KC4 selects one champion."),
    ),
    Ruling(
        ruling_id="R-KILL-3",
        ratified_on="2026-08-20",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("KC1 IS NOT DEFLATED. It remains a RISK GATE, measured in "
              "return-per-maxDD as SS6 ratified it, and Hansen's SPA "
              "(R-KILL-1) runs ALONGSIDE it as a separate significance test "
              "on a per-period return series. The two answer different "
              "questions and neither substitutes for the other: KC1 asks "
              "whether the pain is acceptable, SPA asks whether the result "
              "is luck."),
        basis=("SPA's statistic is the maximum of MEAN loss differentials "
               "(verified against the reference implementation: "
               "`np.max(loss_diff.mean(axis=0))`). Return-per-maxDD is a PATH "
               "FUNCTIONAL — maximum drawdown depends on the ordering of the "
               "whole series — and does not fit that form. "
               "**THE MISMATCH IS A SYMPTOM OF THE METRIC, NOT OF THE "
               "METHOD.** Return-per-maxDD is monotonically non-decreasing in "
               "sample length, is determined by ONE episode, and ignores the "
               "frequency and duration of drawdowns, so it has no stable "
               "sampling distribution for any test to work against. "
               "MEASURED ON THIS ESTATE'S OWN DATA: KC3 removed a single "
               "42-bar episode from S023's 2,911 bars and the ratio fell "
               "36.16 -> 27.34, a 24% swing from 1.4% of the sample. KC3 "
               "exists BECAUSE of this fragility. "
               "Separating the two roles is therefore the statistically "
               "sound answer AND the governance-clean one: KC1 is ratified "
               "(SS6, 29/07/2026) and R3 forbids changing a check to "
               "accommodate a build, so a route that required amending KC1 "
               "would have been refused on those grounds alone."),
    ),
    Ruling(
        ruling_id="R-KILL-4",
        ratified_on="2026-08-22",
        ratified_by="Hussain",
        # ~~PENDING_RECORD~~ -> **IN_FORCE, promoted 2026-08-27.** The debt
        # its `pending_reason` named was the ledger entry recording the two
        # studies behind these parameters. Addendum 94 records both: the null
        # calibration (120 replications of block-shuffled DEMEANED series, 0%
        # rejection at every level and pool size, so SPA is conservative here)
        # and the pool sensitivity (S207 0.0140 -> 0.0190 growing from 3
        # configurations to 30).
        #
        # **DISCHARGED AS A BY-PRODUCT, AND THAT IS WORTH SAYING.** Addendum 94
        # is R-KILL-5/6/7's entry; it records these studies because R-KILL-5
        # cites alpha = 0.05 and had to show where the level comes from. The
        # two-way conformance check is what noticed — it fired the moment the
        # ledger gained the id, which is the failure mode it exists for and
        # the reason the debt did not simply persist unseen.
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("KC4'S REMAINING PARAMETERS ARE SET, ANSWERING R-KILL-2. "
              "Significance level ALPHA = 0.05. The comparison pool `k` is "
              "EVERY CONFIGURATION COMPARED IN THE RUN — for a swept "
              "strategy, its own grid plus every other configuration the "
              "same act evaluated. Stationary-bootstrap expected block "
              "length 5.0 periods; 10,000 resamples; seed 20260821. "
              "`research/hansen_spa.py` still renders NO verdict from "
              "`spa_test` itself: the level is applied at the call site "
              "through `kc4_verdict`, which requires it explicitly, so a "
              "future default cannot re-decide this quietly."),
        basis=("**RULED ON MEASUREMENT, NOT ON CONVENTION**, and the two "
               "studies are why. (1) POOL SENSITIVITY: growing S207's pool "
               "from its own 3 configurations to all 30 swept moved its "
               "p-value 0.0140 -> 0.0190, and S096's 0.0060 -> 0.0190. Ten "
               "times the comparisons costs about half a percentage point, "
               "because Hansen's consistent p-value recentres poor models to "
               "zero — the property that distinguishes SPA from White's "
               "Reality Check. The `k` question is therefore far less "
               "load-bearing than it appeared, and the widest defensible "
               "pool was taken precisely because it is nearly free. "
               "(2) NULL CALIBRATION: 120 replications of block-shuffled, "
               "DEMEANED series — no edge by construction — produced 0% "
               "rejection at every level tested (0.10, 0.05, 0.01) and every "
               "pool size (3, 10, 30). SPA is strongly CONSERVATIVE in this "
               "setting, so a stricter alpha would stack conservatism on "
               "conservatism. **A correction worth recording: the first "
               "calibration shuffled without demeaning, preserving the "
               "series' mean, and reported 100% rejection at alpha=0.10. "
               "That read as a broken test and was a broken null.** "
               "S207 clears 0.05 under every pool definition tested, so this "
               "ruling does not turn on the k choice."),
    ),
    Ruling(
        ruling_id="R-CL-01",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Three approaches to regime use; the comparison is "
              "pre-registered; arms B and C use filtered labels only. This is "
              "the creation-loop parent ruling."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-02",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "The comparison table uses the deflated score on the same sample "
              "and windows; ties go to the simplest arm; where no arm dominates "
              "the arms are blended; the table is locked before the held-out "
              "window is opened."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3a, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-03",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "One verdict judge. Arm-specific health checks DISQUALIFY and "
              "never rank - a check that ranked would let a failing arm place "
              "ahead of a passing one."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3b, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-04",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "The two doors are collapsed into one Spawn carrying an origin "
              "field. Lab output is a hypothesis, never a strategy, and "
              "strategies are judged on data the lab has not seen."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3c, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-05",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Three tiers, known_known / known_unknown / unknown_unknown. "
              "Sizer weights come from tier multiplied by regime weight; the "
              "rule is pre-registered and the caps are ruled later."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3d, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-06",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "The exit sweep taken at detection is consumed as an ensemble and "
              "never as a pick."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3e, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-07",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Arm labels are Meta-labelled unconditional signal, "
              "Regime-switching rule selection, and Conditional forecast "
              "combination."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3f, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-08",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Every component carries a research-keyword canonical label, and "
              "the glossary is normative: a component is named there before it "
              "appears in any other file."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3g, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-09",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "The arms collapse into ONE nested test, position = signal x "
              "w(regime), with flat w as the default case. Nested means one "
              "trial in the KC4 pool, not three."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3h, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-10",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Checklist Section F, fields F17 through F27, is ratified. E10 "
              "and E13 are amended: E10 names the volatility estimator and "
              "window where the exit is vol-scaled, and E13 is the base "
              "fraction only, with regime scaling moved to F20."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3i, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-11",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Monte Carlo is placed: the Hansen SPA bootstrap null stands as "
              "the placebo beside the regime-weight test, and trade-order "
              "resampling drawdown is a gate-1 door and is used again at "
              "sizing."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3j, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-12",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "A five-dial stress-sensitivity break-point profile is recorded "
              "at gate 1 and written to F28. Live failures are attributed to "
              "the FIRST dial crossed, and that attribution routes the lesson "
              "without editing the recipe."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3k, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-13",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Walk-forward predicted retention is recorded at g3 and compared "
              "to live retention. A shortfall is evidence for the g3 threshold "
              "ruling and revisits pilot sizing for that family."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3l, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-14",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "The opening trial-budget split is 50/35/15 across KK/KU/UU, "
              "re-ruled each phase from realised forward SURVIVAL COUNTS and "
              "never from returns or P&L."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3m, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    # AMENDED BY ADDENDUM 622 (2026-10-07, a §51 amendment ruled by Hussain
    # in session, CL-02): `drawdown_envelope` is RETIRED as a door — gate 1
    # has SEVEN, built 2026-10-08 in `research/robustness_gate.py`
    # (`GATE_ONE_DOORS`, `RETIRED_DOORS`). The text below is left exactly as
    # ratified, because this entry's text is the 2026-08-27 formulation and
    # rewriting it would erase what was ratified then; the amendment's
    # re-raise is the PENDING_TRIGGER `R-CL-31` at the end of this register.
    Ruling(
        ruling_id="R-CL-15",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Gate 1 doors are MinTRL, parameter plateau, regime lag, drawdown "
              "envelope and cost speed limit; pass/fail only, with values "
              "written to F28. R-CL-23 adds KC1, KC2 and KC3, taking the count "
              "to eight."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3n, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-16",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "The drawdown limit is CALCULATED, never chosen: the strategy own "
              "loss quantile plus the triple-penance time quantile, recomputed "
              "with every running-score update. Broker margin is a hard floor "
              "and a fact, not a rule."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3o, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-17",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Break-test 1 fixes: the held-out window rolls forward; "
              "re-rulings are logged as trials; downside correlation is used "
              "for g4 and for clustering; an embargo of one maximum holding "
              "period separates adjacent windows; one estimator config is "
              "counted per change; shapes with no convention re-route their "
              "budget; the held book is ALL passed strategies; the regime map "
              "is fitted on in-sample only."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3p, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-18",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Break-test 2 fixes: judging is batched against a MinTRL-sized "
              "rolling held-out; conventions are validated before a recorded "
              "cutoff; the downside-correlation estimate requires a minimum "
              "tail count and shrinks below it; tier re-ruling is shrunk toward "
              "the opening prior; paper trades weigh less than live; the "
              "extreme percentiles, the clustering method and the g2 window are "
              "all pre-registered."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3q, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-19",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Break-test 3 fixes: shadow status is paper from spawn with no "
              "capital and no learning weight; closed-form quantiles are "
              "cross-checked against block-bootstrap quantiles and the WORSE is "
              "used; every threshold is ruled before the batch that uses it; "
              "the estimator config is per instrument class and each is "
              "counted; at low effective N the challenger arms cannot win by "
              "construction and that is the honest outcome."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3r, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-20",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Break-test 4 fixes: shadow trades falling inside the held-out "
              "window count ONCE, as the exam; the data gate N is in-sample "
              "only; a retired strategy returns only as a NEW spawn citing the "
              "old row; tier re-ruling uses survival counts and not P&L; live "
              "telemetry is recorded as a deployment-spec dependency; canonical "
              "labels are adopted per the glossary."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3s, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-21",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Futures are eligible for the Apex model under three conditions: "
              "fully funded notional with no borrowed exposure; a deliverable "
              "or council-listed compliant contract on a halal underlying; and "
              "contract-level confirmation by the appointed Sharia authority "
              "before real money. The Mandate gate no-leverage clause is read "
              "as no BORROWED EXPOSURE rather than spot-only, and the Sharia "
              "gate is instrument-agnostic. The PROHIBITED_INSTRUMENT_TYPES "
              "code change is a separate act."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3t, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-22",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Comprehension-check fixes: the data gate ESTIMATES trades as "
              "bars x family turnover because no rule is bound at that station; "
              "the pilot permits no parameter change and its only outcomes are "
              "continue or kill; a known-knowns inventory is added as a node; "
              "the edge map fit is distinguished from the regime detector own "
              "fit; gate 1 is flattened as one gate with two outputs."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3u, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-23",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "The creation score is the DEFLATED SHARPE RATIO of the "
              "per-period return series on the held-out window, deflated "
              "against the clustered effective trial count from the trial "
              "registry; the haircut Sharpe is recorded alongside it. KC1, KC2 "
              "and KC3 are gate-1 doors. KC4 is the Hansen SPA p-value on the "
              "same registered pool, a door. PBO is recorded, not gated. KC1 is "
              "NEVER deflated (R-KILL-3 upheld) and White Reality Check is "
              "removed (R-KILL-2 upheld). The KC5 clause as ratified is "
              "superseded by R-KILL-6, which ruled its method."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3v, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-24",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=(
              "Checklist enforcement: a strategy cannot leave a station until "
              "every checklist field owned by that station is written - either "
              "a concrete value with R1 provenance, or SPEC SILENT. The runner "
              "refuses to advance on a blank, and a strategy carrying a silent "
              "E field cannot reach status passed."),
        basis=(
               "Creation-loop ruling, ratified as part of the R-CL family "
               "mapping (ledger addendum 98, 2026-08-27). Alias: R-EST-3w, which "
               "remains valid wherever already cited - the mapping is FORWARD, "
               "not a rewrite, because ledger addenda 94 and 95 are append-only "
               "and carry the old id. The family exists because R-EST-3 already "
               "named an in-force ruling on Markov state-count selection; a new "
               "family was taken rather than widening the register pattern to "
               "admit suffixed ids."),
    ),
    Ruling(
        ruling_id="R-CL-25",
        ratified_on="2026-08-28",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "Gate 4 downside correlation: when the lower-tail joint sample "
              "for a pair is below the ruled minimum tail count, OR the tail "
              "window contains only a single shock type (fewer than two "
              "regime labels among tail observations), the pair's downside "
              "correlation is recorded `unmeasured` and gate 4 CANNOT pass on "
              "that pair. The R-CL-18 shrinkage-toward-full-sample clause is "
              "removed. Basis: shrinkage direction flips with tail "
              "composition (measured on our data, P2.1; regime-dependent "
              "stock-bond correlation, grade A), so it cannot be "
              "pre-registered; unmeasured-cannot-pass is direction-agnostic."),
        basis=(
               "Operator formulation supplied verbatim 2026-09-02 for the "
               "ledger-addendum -> register act (MILESTONE_LEDGER.md addendum "
               "168). Amends ONE clause of R-CL-18, which otherwise stands in "
               "force unchanged; the amendment lives in this entry's text — "
               "the register carries no partial-amendment field by design, so "
               "a reader resolving R-CL-18 finds the removal here."),
    ),
    Ruling(
        ruling_id="R-CL-26",
        ratified_on="2026-09-02",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="OPERATOR_VERBATIM",
        text=(
              "A multi-instrument strategy carries, beside its aggregate, a "
              "running score and F28-dial comparison PER INSTRUMENT. Decay "
              "attribution runs per instrument; a member whose edge is "
              "attributed decayed is flagged on the bucket scoreboard, "
              "whereupon spawning, pooling and convention fits stop citing "
              "that member until fresh evidence clears the flag. The "
              "strategy's remaining members continue under their own scores. "
              "Basis: an aggregate verdict lets a dead market hide inside a "
              "live average; single-writer and attribution rules unchanged."),
        basis=(
               "Operator formulation supplied verbatim 2026-09-02 for the "
               "ledger-addendum -> register act (MILESTONE_LEDGER.md addendum "
               "168). Cited by the prospecting spec's return_router node "
               "(decayed_member_flag) — this entry closes the "
               "register-lag finding F1 of the outstanding-build-order "
               "review, same day."),
    ),
    Ruling(
        ruling_id="R-KILL-5",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        # ~~IN_FORCE~~ -> **SUPERSEDED by R-CL-23, 2026-08-27.** Same decision,
        # two ids. This entry was written in the morning, before the R-CL
        # family existed, when the R1 resolution had no creation-loop home.
        # Ledger addendum 98 assigns it R-CL-23.
        #
        # RETAINED IN FULL and never rewritten, on the posture R-KILL-2 already
        # received from R-KILL-4: the earlier id stays followable, and a reader
        # arriving here is sent forward rather than finding nothing.
        status=RulingStatus.SUPERSEDED,
        superseded_by="R-CL-23",
        # LEDGER_FORMULATION and not OPERATOR_VERBATIM, deliberately. The
        # ruling was given in the operator's own words and then ONE clause was
        # amended on proposal and accepted, so no single quotable original
        # exists. Recording the amended composite under OPERATOR_VERBATIM
        # would be addendum 61's defect exactly.
        text_provenance="LEDGER_FORMULATION",
        text=("THE CREATION SCORE IS THE DEFLATED SHARPE RATIO of the "
              "per-period return series on the held-out window, deflated "
              "against the clustered effective trial count from the trial "
              "registry; the haircut Sharpe is recorded alongside it. KC1 "
              "(return-per-maxDD >= 1.25x comparator), KC2 and KC3 are "
              "gate-1 doors. KC4 is the Hansen SPA p-value on the same "
              "registered pool, a door at alpha = 0.05 (R-KILL-4). PBO is "
              "recorded, not gated. KC1 is NEVER deflated (R-KILL-3 upheld). "
              "White's Reality Check is removed (R-KILL-2 upheld). "
              "**The clause on KC5 as given at ratification — 'KC5 remains a "
              "pre-registered criterion, not a computation' — is SUPERSEDED "
              "the same day by R-KILL-6.** The rest of this ruling stands."),
        basis=("**IT ANSWERS A HALT, AND THE HALT WAS R-KILL-3.** The creation "
               "loop spec defined gate 2 as 'Deflated Sharpe ratio (KC1 "
               "deflated per KC4)', which R-KILL-3 forbids in terms. This "
               "ruling separates the roles rather than amending KC1: the "
               "score is a Sharpe statistic with a stable sampling "
               "distribution, and KC1 stays a risk gate measured in "
               "return-per-maxDD. "
               "**THE AMENDED CLAUSE.** As first stated, KC4's level was 'the "
               "level ruled in R-KILL-1'. R-KILL-1 rules the METHOD and "
               "carries no level; alpha = 0.05 is R-KILL-4's, ruled on "
               "measurement (120 replications of block-shuffled demeaned "
               "series, 0% rejection at every level and pool size, so SPA is "
               "conservative here and a stricter alpha would stack "
               "conservatism on conservatism). The pool is widened from "
               "R-KILL-4's per-run definition to the registered pool on that "
               "ruling's own measured ground that pool size is nearly free: "
               "S207's p-value moved 0.0140 -> 0.0190 when its pool grew from "
               "3 configurations to 30. "
               "**CONSEQUENCE NAMED, NOT BUILT.** Gate 1 grows from R-EST-3n's "
               "five doors to eight. KC2 and KC3 cannot be taken on every "
               "shape — `kill_criteria` reports 'KC3 not evaluated: no closed-"
               "trade ledger' for basket and portfolio rules, because the "
               "ratified evaluator scores a trade ledger against ONE close "
               "series. Those doors need a stated disposition when "
               "unevaluable, on the pattern the data gate uses for a regime "
               "cell it cannot test. Recorded here so a later build cannot "
               "mistake silence for a pass. "
               "Ledger: addendum 94."),
    ),
    Ruling(
        ruling_id="R-KILL-6",
        ratified_on="2026-08-27",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("KC5'S METHOD IS `research/cross_asset_validation`: a majority "
              "of the EFFECTIVE electorate, where each asset's vote weight is "
              "1 / the size of its own correlation bloc and the bar is half "
              "the effective electorate. This ratifies the METHOD for SS6's "
              "already-ratified CRITERION. It supersedes R-KILL-5's clause "
              "that KC5 remains a criterion without a computation; that "
              "clause was true of `kill_criteria.KC5_MISSING` and false of "
              "the estate. It does NOT repair SS8's universe qualifier, "
              "which stays open as a SS46.3/SS51 act."),
        basis=("**THE METHOD PREDATES THE RESULTS BY THREE DAYS, WHICH IS WHY "
               "RATIFYING IT NOW IS NOT SELECTION ON AN OBSERVED RESULT.** "
               "`cross_asset_validation` was committed in 8eecb96 on "
               "2026-08-24; the 31 KC5 verdicts on disk carry recorded_on "
               "2026-08-27b. The standing rule that a threshold set with a "
               "batch's results in view is itself an adaptive trial is "
               "therefore not engaged. "
               "**THE QUESTION WAS GENUINELY OPEN.** The ledger states in "
               "three places that KC5 was not ruled 'in any part', and no KC5 "
               "entry existed in this register. "
               "**THE BUILD'S OWN DISCIPLINE IS PART OF THE GROUND.** It names "
               "its gap before building (R3), quotes SS6 KC5 verbatim, and "
               "IMPORTS `shortlist.effective_count` rather than "
               "reimplementing SS18 — citing R-002. It records a failed first "
               "attempt: a uniform weight scales votes and electorate "
               "identically, so it cannot disagree with a name count and "
               "implements nothing. It raises SS8's length-comparability "
               "defect and declines to fix it. "
               "**WHAT STAYS OPEN.** SS8 qualifies assets as 'top-10 by "
               "HISTORY LENGTH' while maximum drawdown is monotonically "
               "non-decreasing in history length, so the qualifier penalises "
               "the assets it selects on the metric KC1 measures. "
               "`length_comparability_warning()` reports it every evaluation. "
               "Ledger: addendum 94."),
    ),
    Ruling(
        ruling_id="R-KILL-7",
        ratified_on="2026-08-27",
        ratified_by="Hussain (delegated to research; adopted by the build)",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("KC5'S ELECTORATE IS SET FROM ASSET RETURNS, NOT STRATEGY "
              "RETURNS. The correlation that decides bloc membership is "
              "computed on each asset's own return series. The strategy's "
              "returns on an asset continue to drive that asset's KC1 "
              "verdict; they do not set the electorate."),
        basis=("**A UNITS MISMATCH, MEASURED.** The 0.70 bloc linkage is a "
               "threshold on MAGNITUDE and `shortlist` states it governs "
               "RETURN correlation. Strategy returns are the asset returns "
               "masked by an in/out indicator, and these rules are in-market "
               "only 39.8%-53.3% of bars, so two legs are simultaneously "
               "active on roughly a fifth of days and the shared zeros dilute "
               "Pearson. MEASURED on EFA/GSG/IEF/SPY/VNQ, breakout 20/10, "
               "4800 bars: EFA/SPY 0.885 -> 0.645, SPY/VNQ 0.748 -> 0.478, "
               "EFA/VNQ 0.689 -> 0.423, IEF/SPY -0.294 -> -0.064. EVERY pair "
               "shrinks in the SAME rank order, so the dependence is ordered "
               "correctly and only its scale is wrong — and scale is what the "
               "threshold reads. Consequence: EFA/SPY at 0.885 are one bet "
               "and never merged, giving 5 blocs from 5 names in 22 of 31 "
               "evaluations. On asset returns the same universe gives 3 blocs "
               "(EFA/SPY/VNQ | GSG | IEF) and a bar of 1.50 against 2.50. "
               "**IT FAILS IN ONE DIRECTION ONLY** — always under-merging — so "
               "it inflates the electorate and raises the bar above what a "
               "diversified universe can independently supply. "
               "**ONE LINE:** the shrinkage tracks how often the rule trades, "
               "and how often you trade is not evidence about whether two "
               "markets are the same bet. "
               "**RESEARCH.** n/(1+(n-1)rho) is Kish's design effect inverted "
               "— grade A, though derived for equal cluster sizes, which this "
               "weighting is not. Li & Ji (2005) and Nyholt take the "
               "effective test count from the PREDICTORS' correlation matrix "
               "(linkage disequilibrium) because it induces test-statistic "
               "correlation while escaping the masking noise — grade A, and "
               "the closer analogy. AGAINST: Harvey & Liu's haircut uses "
               "correlation among TRIALS, favouring strategy returns — grade "
               "A, but their trials are different strategies on the same "
               "data with no in/out masking, so it does not transfer. "
               "**NOT SELECTION ON RESULTS**, established before adopting: of "
               "the 31, 16 clear KC1 on zero assets and 15 on exactly one, so "
               "the most any can cast is 1.00 against the 1.50 bar and no "
               "standing verdict changes. It bites on future candidates "
               "clearing two or more. "
               "**NOT A CHANGE TO THE CHECK (R3):** rank order is preserved, "
               "so nothing is reordered; this restores the units the "
               "threshold was specified in. "
               "**UNMEASURED:** whether five assets is a sufficient "
               "electorate at all, measurable against `power_gate`. The "
               "conservative reading is retained meanwhile and no floor is "
               "lowered. Ledger: addendum 94."),
    ),
    Ruling(
        ruling_id="R-KILL-2",
        ratified_on="2026-08-20",
        ratified_by="Hussain",
        # ~~PENDING_TRIGGER~~ -> SUPERSEDED by R-KILL-4 (2026-08-22), which
        # answers every parameter listed below. Retained in full and never
        # rewritten: the question it asked is the reason the answer is
        # trustworthy, and its "a method that cannot be fed is not yet a
        # method" clause is what forced `spa_test` to take SERIES rather
        # than a count.
        status=RulingStatus.SUPERSEDED,
        superseded_by="R-KILL-4",
        text_provenance="LEDGER_FORMULATION",
        trigger_condition=(
            "any attempt to EXECUTE KC4 — that is, any code path computing a "
            "deflated KC1 margin. R-KILL-1 names the method and no more; the "
            "parameters below are unruled and a run without them would fix "
            "them by default rather than by decision."),
        text=("OPEN QUESTION, NOT YET RULED. KC4's PARAMETERS, all of which "
              "R-KILL-1 leaves open: the significance level; the stationary "
              "bootstrap's expected block length; the resample count; the "
              "seed; and k — what counts as ONE idea, where S023's 45-point "
              "sizing sweep is currently carried as 45 nominal. **Also "
              "unruled: what to do about the candidate return series Hansen's "
              "SPA requires and the estate cannot rebuild.** SPA needs the "
              "per-period series of EVERY candidate in the pool; most of the "
              "45 do not regenerate. A method that cannot be fed is not yet "
              "a method."),
        basis=("SS9's disposition — whether KC4 may be specified at all with "
               "S023's 3.98-4.16 already measured — is answered for the "
               "METHOD by R-KILL-1 and remains open for every NUMBER. That "
               "split is the whole safeguard: a method is chosen on published "
               "merits and cannot be tuned to a known result, whereas a "
               "threshold chosen after seeing the score is the exact defect "
               "KC4 exists to punish. Selecting parameters until S023 passes "
               "would make each attempt another comparison and defeat the "
               "deflation by the process that chose it."),
    ),
    Ruling(
        ruling_id="R-COV-16",
        ratified_on="2026-08-20",
        ratified_by="Hussain",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        #: **RE-ARMED, NOT DISCHARGED.** The trigger fired on 2026-08-20 in
        #: the BENIGN direction and the ruling below makes that direction
        #: exempt. Leaving the condition unchanged would have meant a
        #: tripwire that fires on good news, and a tripwire that cries wolf
        #: is one somebody eventually re-pins without reading. The two
        #: conditions kept are the ones that can hide a scenario.
        trigger_condition=(
            "any ADDITION to the applicability register — the out-of-scope / "
            "NOT_APPLICABLE count RISING above its recorded value — OR the "
            "SS46.3 register size moving off 180. A FALL in the out-of-scope "
            "count caused by scenarios being SCORED is exempt under the "
            "ruling and does not trigger. Checked mechanically by "
            "tests/test_ruling_register_conformance.py."),
        text=("RULED 2026-08-20. A scenario LEAVING the applicability "
              "register by being SCORED on a built mechanism is NOT a redraw "
              "of the register and requires no ruling. The authority for that "
              "movement is the build itself, together with its negative "
              "controls and its ledger entry. A scenario ENTERING the "
              "register, or the SS46.3 register size changing, remains a "
              "redraw and remains ruleable. The movement of the out-of-scope "
              "count from 10 to 2 on 2026-08-20 is ruled NOT A REDRAW."),
        basis=("~~Both figures are pinned today and neither is a natural "
               "constant. A change to either means the register-gated set has "
               "been redrawn, and redrawing it without a ruling is how a "
               "scenario leaves the scored population unnoticed.~~ "
               "THAT BASIS IS WHAT DECIDED THE RULING, AND IT DECIDED IT "
               "AGAINST THE SYMMETRIC READING. The harm it names is a "
               "scenario LEAVING THE SCORED POPULATION unnoticed. When the "
               "trigger first fired, eight scenarios had ENTERED that "
               "population — B2-1, B2-3, B2-4, C2-1, C2-2, C2-3, C2-4 and "
               "G4-4, on `runtime/universe_state.py` — so the quantity moved "
               "in the direction the ruling exists to encourage. A tripwire "
               "armed symmetrically on a quantity that should only fall will "
               "fire on every honest harvest, and a check that fires on good "
               "news is one somebody eventually re-pins without reading it. "
               "The ratchet is therefore asymmetric, which is the same shape "
               "as the unclassified-decline backlog ratchet and as "
               "_UNSWEPT_SUBSTANTIVE_PASSES' pin at zero."),
    ),
    Ruling(
        ruling_id="R-WIRE-3",
        ratified_on="2026-08-18",
        ratified_by="Hussain",
        status=RulingStatus.PENDING_TRIGGER,
        text_provenance="LEDGER_FORMULATION",
        trigger_condition=(
            "any of the five named governance gates stops preceding the "
            "regime recorder site in `process_market_event`. The gates are "
            "config_halt, components.may_decide, the pause ledger, value_halt "
            "and tradeability. An evaluator already exists: "
            "test_the_five_earlier_governance_gates_are_recorded_as_a_shortfall "
            "does the source-order analysis."),
        text=("OPEN QUESTION, NOT YET RULED. Whether the pipeline is "
              "reordered so the regime recorder sits below ALL governance "
              "refusals rather than two of them. R-WIRE-2's shortfall: the "
              "gates are interleaved, so no single insertion point can sit "
              "below all three data gates and above all seven governance "
              "gates."),
        basis=("Addendum 68 recorded five gates preceding the recorder. "
               "Reordering is a restructuring with its own consequences, and "
               "the case that motivated R-WIRE-2's reshaping - a thirty-bar "
               "pause holding a thirty-bar-old call - is among the five that "
               "still precede it."),
    ),
    Ruling(
        ruling_id="R-COV-18",
        ratified_on="2026-08-21",
        ratified_by="Hussain",
        # ~~PENDING_RECORD~~ -> **IN_FORCE, promoted 2026-10-19 (F74 / CL-319,
        # session prod-f7).** The debt the struck `pending_reason` named — *"the
        # ledger entry recording the act, its measured effect on the gate, and
        # the two disclosed facts"* — is ledger addendum 805, which records
        # all three. Until then every ledger mention of this id was a SUITE
        # NOTE naming the red the two-way conformance check raised (the first
        # at addendum 625), never the act, so promoting on those would have
        # asserted a record that did not exist. The struck reason said "C3-2
        # and C3-4 score today"; measured on 2026-10-19, C3-2 classifies RUN
        # and passes, and C3-4 classifies NOT_REGISTRABLE — it was scored the
        # same day, failed class 3 on a segment no reachable position is in,
        # and was re-blocked on `thin_segment_unblocker()`, the second blocker
        # the first one hid (its own note in `apex_harness_m11._C3_BLOCKED`).
        # The struck `pending_reason`, whole: ~~"The MILESTONE_LEDGER.md
        # addendum for this act is not yet written. The ruling is ratified and
        # binding — C3-2 and C3-4 score today — but the ledger entry recording
        # the act, its measured effect on the gate, and the two disclosed facts
        # is still owed. It moves to IN_FORCE when that addendum lands."~~
        status=RulingStatus.IN_FORCE,
        # LEDGER_FORMULATION, not OPERATOR_VERBATIM, and the distinction is
        # real: the operator ratified the disposition change in a sentence
        # ("do it with my ratification"), and the text below is this session's
        # FORMULATION of what was ratified — written from the two facts put to
        # them beforehand. Recording it as verbatim would claim they authored
        # wording they never saw.
        text_provenance="LEDGER_FORMULATION",
        # ~~"`classify('C3-2')` or `classify('C3-4')` returns anything other
        # than RUN. Checked mechanically by the scenario-results tests."~~
        # **Struck 2026-10-19 (F74 / CL-319; R-F74-1, self-resolved,
        # provisional):** it read TRIPPED since 2026-08-21 while the same act's
        # note in `apex_harness_m11._C3_BLOCKED` says "R-COV-18 is unaffected"
        # by C3-4's second blocker, and no test evaluated it. What the ruling
        # discharged is the ORDER-BOOK condition, for both members; the
        # condition below reads that; the C3-4 clause was checked by nothing
        # until the test it names was added the same day.
        trigger_condition=(
            "`classify('C3-2')` returns anything other than RUN, or C3-4's "
            "decline names the order-book unblocker again (its route is "
            "blocked on `thin_segment_unblocker()`, never on "
            "`order_book_unblocker()`). Checked by "
            "tests/test_c3_reclassification.py "
            "test_c3_members_carry_the_disposition_their_rulings_gave_them "
            "(C3-2) and "
            "test_c3_4_is_blocked_on_the_thin_segment_never_on_the_book_again "
            "(C3-4), each shown to fail on its own plant."),
        text=("C3-2 and C3-4 MOVE FROM BLOCKED-AND-RAISED-TO-ARCHITECTURE TO "
              "SCORED. Their unblocker — an order-book feed — is met: "
              "`data_vendors/kraken_depth_adapter.py` acquires Kraken's public "
              "book, `order_book.py` shapes it, `runtime/book_monitor.py` "
              "judges it, and `RuntimePipeline(book_observer=...)` carries "
              "`depth_available_gbp` onto every evaluation. DEPTH_REDUCED and "
              "ONE_SIDED_BOOK are the monitor's verdicts, not the builder's. "
              "The architecture rows they were raised on are DISCHARGED, not "
              "withdrawn: the question was answered rather than dropped."),
        basis=("R-COV-16 already ruled that leaving a register by being "
               "SCORED is not a redraw, and this is that shape. Two facts "
               "were put to the operator before ratification and neither is "
               "hidden by it: (1) the book is a SCRIPTED fixture, not a live "
               "fetch — which matches how every market event in this harness "
               "is supplied and satisfies §46.3(c), since the VERDICT is the "
               "monitor's, but which a reader could fairly have read the "
               "unblocker as excluding; (2) `C3_2_KNOWN_DEFECT` is NOT "
               "discharged by this ruling and stays recorded — C3-2's "
               "depth-cap limb keeps a builder-supplied `depth_limit_gbp`, "
               "which is the C4-4 precedent the decline always cited. "
               "**This ruling scores two scenarios; it repairs no defect.**"),
    ),
    Ruling(
        ruling_id="R-COV-17",
        ratified_on="2026-08-18",
        ratified_by="Hussain",
        status=RulingStatus.PENDING_TRIGGER,
        text_provenance="LEDGER_FORMULATION",
        trigger_condition=(
            "`runtime/live_bot.py` imports the sizing module. Checked "
            "mechanically by tests/test_ruling_register_conformance.py."),
        text=("OPEN QUESTION, NOT YET RULED. Whether LiveBot consumes the "
              "sizing stage rather than its constructor `quantity` constant. "
              "The #54 follow-on: LiveBot takes a quantity and passes it "
              "unmodified to every order it builds, while runtime/sizing.py "
              "computes one."),
        basis=("Addendum 73 documented LiveBot.quantity as the paper-trading "
               "override it is, and ruled the live order path out of scope for "
               "that act. The two cannot disagree today because neither "
               "consults the other; the moment LiveBot imports the sizing "
               "module they can, and which one governs needs ruling first."),
    ),

    # ══════════ R-EST-15, REGISTERED 2026-08-18 AFTER ITS AUDIT
    #
    # **ACT 2 WITHHELD THIS ONE ON A WRONG MEASUREMENT, AND THE ERROR IS
    # RECORDED RATHER THAN ERASED.** Act 2 reported the condition already TRUE
    # and declined to register it. It measured the two clauses SEPARATELY —
    # "H2 stamps: yes", "the mapping fills these: yes" — and read the
    # conjunction off them.
    #
    # The condition is a conjunction ON ONE OBJECT: an evaluation that is both
    # H2-stamped AND `_pipeline_eval`-mapped. H2's builders construct their
    # evaluations with `_ev`; the mapping fills only the evaluations
    # `_pipeline_eval` builds. No evaluation is both. **The condition is
    # FALSE**, measured three independent ways by the R-EST-15 audit, and this
    # is a genuine pending question.
    Ruling(
        ruling_id="R-EST-15",
        ratified_on="2026-08-18",
        ratified_by="Hussain",
        status=RulingStatus.PENDING_TRIGGER,
        text_provenance="LEDGER_FORMULATION",
        trigger_condition=(
            "an evaluation is BOTH H2-builder-stamped with `signal_value` or "
            "`lookback_bars` AND filled by the `_pipeline_eval` mapping. "
            "**A CONJUNCTION ON ONE OBJECT, not two clauses checked "
            "separately** — checking them separately is exactly how act 2 got "
            "this wrong. Evaluated by "
            "tests/test_ruling_register_conformance.py."),
        text=("OPEN QUESTION, NOT YET RULED. Whether H2's builder-stamped "
              "`signal_value` and `lookback_bars` should be replaced by "
              "Apex-produced values. H2 stamps them from a real runner's "
              "status and a registered warm-up, which is weaker than "
              "Apex-produced and is not a fabrication."),
        basis=("Raised by H1's build, which found H2's stamps while "
               "establishing that a stamped `lookback_bars` would make H1-1 a "
               "tautology. Re-routing a SCORED family is a governance act, so "
               "the flag was queued rather than taken. The question becomes "
               "live only if an H2 evaluation ever receives both a stamp and "
               "the mapping — at which point the two could disagree silently, "
               "and `kw.update(extra)`'s last-write-wins would decide it."),
    ),
    Ruling(
        # Registered 2026-09-08 by the health checker's own finding
        # (ARCH.orphans, addendum 211): ratified in the v24 creation
        # overlay adoption and cited by code, the ledger and the health
        # monitors ever since, but absent from this register — the exact
        # R-GOV-1 gap class this register exists to close.
        ruling_id="R-CL-28",
        ratified_on="2026-09-03",
        ratified_by="Hussain",
        text=("The simplicity gate: a multi-instrument strategy M on "
              "bucket B is admitted only if it passes every gate AND "
              "beats BH(B) — the 1/N buy-and-hold of the bucket — AND "
              "beats S(B) — the 1/N basket of single-instrument versions "
              "of the same rule on ALL bucket members, failed singles "
              "included — under the Ledoit-Wolf studentized time-series "
              "bootstrap for the difference of two Sharpe ratios, "
              "one-sided, alpha = 0.05, block length by Politis-White "
              "automatic selection, on the same held-out with the same "
              "costs; else singles proceed and M is retired 'no "
              "incremental edge over 1/N'. Each member cell and each "
              "comparison is a counted trial, deflated over the bucket "
              "cluster."),
        text_provenance="LEDGER_FORMULATION",
        basis=("Creation-loop ruling: the simplicity gate, canonical "
               "creation.simplicity_gate. Ledoit-Wolf 2008 (grade A); "
               "DeMiguel-Garlappi-Uppal 2009 (grade A); own simulation "
               "(multisim): rejects a multi at 1% with no cross-sectional "
               "information, accepts 98-100% with it. Ratified with the "
               "creation v24 overlay (addendum 186, 2026-09-03); first "
               "enforcement in the field: cs_momentum retired by exactly "
               "this rule (addendum 196). Enforced by "
               "research/simplicity_gate.py."),
    ),

    # ── F21 / CL-12 (2026-10-06): the three siblings R-CL-28 was registered
    # without. All four were ratified TOGETHER by the creation v24 overlay
    # (`amos_creation_loop_v24_overlay.yaml` line 2: "Ratified: R-CL-27,
    # R-CL-28, R-CL-29, R-CL-30"), adopted in addendum 186; R-CL-28 reached
    # this register on 2026-09-07 because the nightly ARCH.orphans receipt
    # named it, and these three did not because no file in the health
    # package cited them until `benchmark.py` did — at which point the same
    # receipt went AMBER on exactly these three ids (harness ledger,
    # 2026-10-06). Texts are the overlay's clauses, carried whole; nothing in
    # the ledger supersedes, amends or withdraws any of them (searched
    # 2026-10-06 for each id beside supersed/amend/withdr/overturn/replac).
    Ruling(
        ruling_id="R-CL-27",
        ratified_on="2026-09-03",
        ratified_by="Hussain",
        text=("Single-first spawn: single-instrument versions of a rule "
              "spawn first for any bucket. A multi-instrument strategy is "
              "permitted only if the family mechanism == cross_sectional "
              "(ranking/selection within a set) AND pooled conventions are "
              "ruled for this bucket version. Membership is frozen at spawn "
              "and versioned; a membership change is a new spawn; a decayed "
              "member (R-CL-26) is dropped from sizing, never re-selected. "
              "Each family carries mechanism: time_series | cross_sectional | "
              "event — ruled once per family, versioned; R-CL-27 reads this "
              "flag and nothing else."),
        text_provenance="LEDGER_FORMULATION",
        basis=("Creation-loop ruling, anchor_node_spawn.single_first_rule "
               "and anchor_node_family_conventions.mechanism_attribute of the "
               "creation v24 overlay, ratified with R-CL-28/29/30 and adopted "
               "in addendum 186 (2026-09-03). Enforced by "
               "research/family_mechanism.py (mech-v1 refused every multi; "
               "cs_momentum met both conditions under mech-v2, addendum "
               "196). Registered 2026-10-06 by F21 / CL-12."),
    ),
    Ruling(
        ruling_id="R-CL-29",
        ratified_on="2026-09-03",
        ratified_by="Hussain",
        text=("Net-exposure decomposition, recorded for any multi-instrument "
              "strategy M on bucket B: passive = BH_B return; "
              "diversification = S_B − BH_B; selection = M − S_B. The lesson "
              "card names which part was delivered; the router credits the "
              "bucket for selection only."),
        text_provenance="LEDGER_FORMULATION",
        basis=("Creation-loop ruling, canonical "
               "creation.net_exposure_decomposition, creation v24 overlay; "
               "adopted in addendum 186 (2026-09-03). Goyal-Jegadeesh, RFS "
               "2018 (grade A): the time-series-vs-cross-sectional difference "
               "is largely time-varying net-long exposure. Recorded by "
               "research/simplicity_gate.py; first in the field on "
               "cs_momentum (addendum 196). Registered 2026-10-06 by F21 / "
               "CL-12."),
    ),
    Ruling(
        ruling_id="R-CL-30",
        ratified_on="2026-09-03",
        ratified_by="Hussain",
        text=("Stamp consumption: the spawner uses P-R38 stamps and P-R34 "
              "timeframe labels to set family x bar priors and eligibility "
              "for the spawn queue — they decide what is TRIED, never what "
              "PASSES; the judge cannot read them. R-CL-30 requires P-R34 in "
              "force for its timeframe labels."),
        text_provenance="LEDGER_FORMULATION",
        basis=("Creation-loop ruling, anchor_node_spawn.stamp_consumption of "
               "the creation v24 overlay; adopted in addendum 186 "
               "(2026-09-03), where P-R34 was self-resolved for boundary "
               "review. Enforced by research/spawn_priors.py (try-weights "
               "1.0/0.5/0.2 — UNSUITABLE is tried rarely, never never) and "
               "wired in scripts/loop_background.py; the judge's access is "
               "refused by an import-scan pin. Registered 2026-10-06 by F21 / "
               "CL-12."),
    ),

    # ══════════ F25 / CL-115 (2026-10-07): the two economics-gate rulings,
    # registered from addendum 619 and the dated note under it.
    #
    # **THIS IS CL-12's MECHANISM RECURRING, NOT A NEW KIND OF FAULT**, and
    # saying so is the point: F21 folded CL-12 (three in-force rulings absent
    # from this register) on 2026-10-06 and CL-115 was logged by that same
    # station-1 pass, from the same widened orphan scan. A register gains a
    # ruling only when some write turn is instructed to carry it, which is
    # the module docstring's own diagnosis -- rulings used as PREMISES fall
    # through. These two were premises for 47 days (2026-08-21 -> 2026-10-07).
    #
    # **WHY THE DATES DIFFER FROM THE ADOPTION DATE.** `ratified_on` is
    # 2026-08-21 for both: that is the date the DECISIONS were taken and the
    # date every citation in the estate carries (`config/system.yaml:173`,
    # `adaptive_apex/runtime/economics.py:61`, nine test files). What did not
    # exist until 2026-10-07 was any TEXT -- every statement of either ruling
    # was engineering's paraphrase inside the code that applies it, which is
    # precisely CL-115. Dating these entries 2026-10-07 would erase the
    # 2026-08-21 decision the whole estate cites; dating the TEXT 2026-08-21
    # would claim words existed when none did. Both facts are kept: the date
    # is the decision's, and the basis names the adoption.
    Ruling(
        ruling_id="R-ECON-1",
        ratified_on="2026-08-21",
        ratified_by="Hussain (text adopted verbatim 2026-10-07: \"adopt that line\")",
        status=RulingStatus.IN_FORCE,
        # LEDGER_FORMULATION, and the distinction is finer here than in any
        # entry before it. R-COV-18's comment is the precedent: the operator
        # ratified a disposition in a sentence and the text was the session's
        # formulation of what was ratified, so recording it as verbatim would
        # "claim they authored wording they never saw". Here he DID see the
        # wording -- he asked for R-ECON-1 "in non technical line", the
        # session wrote the block below and marked it as its own explanation,
        # and he answered "adopt that line". That is stronger than R-COV-18
        # and still not authorship, so the honest label is the same one, with
        # the adoption named in `ratified_by` as R-KILL-7 names its own.
        text_provenance="LEDGER_FORMULATION",
        text=('We only take a trade if the backtest says it earns at least fo'
              'ur times what it costs to trade. We assume half of any backtes'
              "t's profit disappears in real trading, so the half that remain"
              's must still cover the costs at least twice over. We set that '
              "bar on 2026-08-21 and kept it even though we knew it wouldn't "
              'unlock any new trades. It sits where our best-measured strateg'
              'y actually performs.'),
        # AMENDED 2026-10-14 (CL-242, ruled by Hussain in the rulings sitting,
        # "your recommendation is ratified"; note under ledger addendum 665):
        # R-ECON-1 gains the sentence "...and the half that remains must also
        # leave at least a quarter of a percent profit per trade after costs,
        # however cheap the trade." The text above is left exactly as adopted
        # 2026-10-07, as R-CL-15's amendment is, because it is pinned byte-equal
        # to addendum 619's quote; the added sentence is quoted in the basis.
        basis=(
            "THE ECONOMICS GATE'S BAR. Maps to the code so a reader can "
            "check it: \"four times\" is min_edge_to_cost / "
            "edge_realization_haircut = 2.0 / 0.5; \"half disappears\" is "
            "the haircut 0.5; \"covers the costs at least twice over\" is "
            "min_edge_to_cost 2.0; \"kept even though it wouldn't unlock\" "
            "is the measured null in `adaptive_apex/runtime/economics.py` "
            "(the harness alpha resolves to an edge-to-cost of 1.755, which "
            "clears neither the 4x bar nor the 2.67x one haircut 0.75 would "
            "give); \"where our best-measured strategy actually performs\" "
            "is S023's realistic edge-to-cost of 3.98-4.16. "
            "**THE TEXT IS PROSE AND STATES NO DIGIT**, by his own request "
            "for a non-technical line, so no mechanical check can read 2.0 "
            "or 0.5 out of it -- recorded here rather than worked around, "
            "because `adaptive_apex/health/cited_values.py` reads an owner's "
            "text for the value a constant claims from it and this owner "
            "cannot supply one. The mapping above is engineering's, not his. "
            "Decision 2026-08-21 (retune 3.5 -> 2.0 and 0.25 -> 0.5, applied, "
            "measured, reverted, reported, reaffirmed); text supplied and "
            "adopted in the rulings sitting of 2026-10-07, ledger addendum "
            "619. Registered 2026-10-07 by F25 / CL-115. "
            "AMENDED 2026-10-14 (CL-242), one sentence added: \"...and the "
            "half that remains must also leave at least a quarter of a "
            "percent profit per trade after costs, however cheap the "
            "trade.\" \"A quarter of a percent profit per trade after "
            "costs\" is gates.economics.min_net_edge_bps 25.0, "
            "applied to the HAIRCUT net edge (so 50 bps raw); it binds only "
            "where the round trip is below ~16.7 bps. Kept unchanged as a "
            "margin chosen a priori against under-measured cheap costs, to "
            "be revisited at the first real fills that measure a cheap "
            "(equity or FX) instrument's cost. Ruled in the sitting under "
            "ledger addendum 665; measurement research/R-CL242-net-edge-"
            "floor.md."
        ),
    ),
    Ruling(
        ruling_id="R-ECON-2",
        ratified_on="2026-08-21",
        ratified_by="Hussain (text adopted verbatim 2026-10-07: \"adopt your recommendation\")",
        # IN_FORCE **with** a trigger_condition, which is R-COV-16's shape and
        # not PENDING_TRIGGER's. PENDING_TRIGGER means "NOT YET RATIFIED, AND
        # NOT YET NEEDED -- an open question"; R-ECON-2 is a RATIFIED rule
        # whose consequent is conditional. The difference is load-bearing:
        # `adaptive_apex/runtime/economics.py:119` has claimed since
        # 2026-08-21 that R-ECON-2 "is PENDING_TRIGGER", a register status
        # asserted for a ruling this register did not hold at all.
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        trigger_condition=(
            "KC4 decides promotions to paper or live, not just library "
            "backtests. MECHANICAL, and evaluated by "
            "tests/test_cl115_cited_rulings.py: KC4 is a conjunct of the "
            "creation loop's `final_pass` (`scripts/loop_background.py`, "
            "`final = state == \"PASSED\" and kc4`) AND the tester admits "
            "nothing without `final_pass` (`adaptive_apex/testing/intake.py` "
            "halts: \"the feed row does not claim final_pass\"). Both limbs "
            "must hold; checking them separately is how R-EST-15's audit got "
            "a conjunction wrong."
        ),
        text=('R-ECON-2: the haircut moves from 0.5 to 0.75 only when KC4 dec'
              'ides promotions to paper or live, not just library backtests. '
              'Until then it stays at 0.5, because the haircut is still doing'
              " KC4's job of guarding against lucky backtests."),
        basis=(
            "WHEN THE HAIRCUT MAY MOVE TO 0.75. "
            "**THE CONDITION WAS MEASURED TRUE ON 2026-10-07 AND THE CONFIG "
            "STILL READS 0.5. THAT IS A FINDING RAISED FOR HUSSAIN, NOT A "
            "CHANGE ENGINEERING MAY TAKE** -- the haircut is a money-path "
            "value and the consequent is his to apply. What was measured: "
            "`kc4_verdict` is called at `scripts/loop_background.py` inside "
            "the creation judge and `final_pass` is false without it; "
            "`adaptive_apex/testing/intake.py` halts on a feed row that does "
            "not claim `final_pass`; on the live stores 23 of 23 pass rows "
            "carry both flags true, and 14 of the 15 ids in the tester "
            "registry are creation-loop spawns. The 15th, BH-ISUS-001, is a "
            "hand-registered buy-and-hold benchmark, not a strategy selected "
            "on backtest results, so selection bias does not apply to it. "
            "**THIS CORRECTS THE NOTE THAT RATIFIED IT** (R4 clause a -- the "
            "contradiction is the finding): addendum 619's note listed "
            "kc4_verdict's callers as library_backtest.py, "
            "backtest_all_runnable.py and regime_weight_test.py and inferred "
            "from promotion_judge.py not calling KC4 that the trigger had NOT "
            "fired. Three callers were missed, loop_background.py among them, "
            "and the promotion judge is not the gate into paper -- intake is. "
            "The note named the gap itself: \"callers were read, not the "
            "flow ... if they are, the trigger has effectively fired and this "
            "is the place to say so.\" "
            "LITERATURE, and it does not simply endorse the move: Harvey & "
            "Liu's own published code (Haircut_SR.m, accompanying "
            "\"Backtesting\", JPM; grade A) computes the haircut as "
            "`hc = (sr_annual - sr_adjusted)/sr_annual` -- an OUTPUT of the "
            "multiple-testing correction over `num_test` trials and `RHO`, "
            "never a constant anyone picks. So a flat scalar cannot do what "
            "this ruling's own text says it has been doing (\"still doing "
            "KC4's job\"), and the same source puts the appropriate haircut "
            "ABOVE 50% below roughly 0.4 Sharpe -- i.e. for a weak strategy "
            "0.5 is already too lenient and 0.75 far too lenient. The "
            "decision is sound and conservative; the stated reason is not "
            "what the primary source supports, and that is recorded rather "
            "than smoothed over. See research/R-F25-cited-rulings.md. "
            "Registered 2026-10-07 by F25 / CL-115."
        ),
    ),

    # ══════════ F02 / CL-02 (2026-10-08): the RE-RAISE that addendum 622's
    # ruling made part of itself — "remove it as a check but make sure it
    # gets bought up when we set the real limit". The retirement is the
    # ruling; THIS is the question it left open, which is why it is a
    # PENDING_TRIGGER and not an IN_FORCE entry. Until this entry existed the
    # trigger was on the record and nothing surfaced it (addendum 622's own
    # words: "stated so a reader does not assume a mechanism that is not
    # built").
    #
    # **THE CONDITION IS A RULED LIMIT, NOT A CONFIGURED ONE**, and the
    # distinction was checked before it was written: `config/system.yaml`
    # already carries `risk.max_daily_loss_quote: 25.0`, the live bot's daily
    # order refusal (`runtime/kill_conditions.py`'s ledger entry: "that is
    # **not** a kill switch firing"), and R-I50 §3
    # found no ruled capital-at-risk fraction. A trigger keyed on "any loss
    # number in config" would have fired the day it was written on a value
    # nobody ruled as this book's limit. So the family `R-LOSS-` is RESERVED
    # for it: the act of ruling the book's loss limit is registering an
    # `R-LOSS-n`, and `drawdown_reraise_due` reads exactly that.
    Ruling(
        ruling_id="R-CL-31",
        ratified_on="2026-10-07",
        ratified_by="Hussain (in session, addendum 622)",
        status=RulingStatus.PENDING_TRIGGER,
        text_provenance="LEDGER_FORMULATION",
        trigger_condition=(
            "this register holds a BINDING ruling in the reserved `R-LOSS-` "
            "family — the ruled loss limit (capital-at-risk or maximum-loss "
            "fraction) for this book. MECHANICAL: `drawdown_reraise_due()` "
            "in this module, evaluated by tests/test_f02_gates.py. A loss "
            "figure in config is not a ruling and does not fire it."),
        text=("OPEN QUESTION, NOT YET RULED. When a real loss limit for this "
              "book is ruled, does `drawdown_envelope` return as a gate-1 "
              "door, tested against THAT limit rather than against "
              "max(closed_form, bootstrap_p95)? Hussain's words when he "
              "retired it: \"remove it as a check but make sure it gets "
              "bought up when we set the real limit\"."),
        basis=("Addendum 622 (CL-02): the door tested resampled_p95 <= "
               "max(closed_form, resampled_p95), true by construction; 0 "
               "FAILED in 5,428 judged rows when ruled, 0 in 5,462 when "
               "built. R-I50 §3 option (b): a floor that is a fact for this "
               "book would give the door something to reject. The door's "
               "reading is still computed on every judged row (the retired "
               "record, `g1_retired_door_values`), so the evidence the "
               "re-raise needs exists when the trigger fires."),
    ),

    # Registered 2026-10-23 by F22's fourth fold (CL-365 / CL-366, session
    # prod-2f), because `adaptive_apex/governance/release_gates.py` cites
    # its criterion 3 and a cited ruling id must exist here (CL-115). Only
    # this one is registered: the other four stop-and-promote rulings are
    # ruled too (addenda 850, 851, 853) and no code cites them yet; whoever
    # builds stop-and-promote registers the ids that build cites.
    Ruling(
        ruling_id="R-SP-5",
        ratified_on="2026-10-23",
        ratified_by="Hussain (\"yes\", addendum 853, presented by amos-assistant from prod-18's break test)",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("R-SP-5, the strict standing adoption class: a release may be "
              "adopted without Hussain's word only when (1) the money import "
              "closure is untouched; (2) no decision-path commit unless the "
              "decision replay reads UNCHANGED with its coverage stated; (3) "
              "every criterion proves it ran (an empty selection reads "
              "UNGATED, missing results INCOMPLETE); (4) previous is retained "
              "and the adopt checkpoint taken; (5) a P1 page and the next "
              "nightly grades it by identity."),
        basis=("Addendum 853, 'R-SP-5, what was presented' (research/"
               "SPLIT-stop-and-promote.md section 8): on 33 replayed "
               "loop-code releases a class by path auto-adopts 9, 1 of them "
               "carrying a hidden money-path change and 8 decision-path "
               "commits; a change no gate imports read PASS and 13 selected "
               "gates with no results read PASS (CL-365, CL-366). Known gap "
               "as presented: on that history the strict class adopts 0 "
               "loop-code releases. Criterion 3 is built by CL-365 / CL-366 "
               "(`release_gates.reading`); criteria 1, 2, 4 and 5 are not "
               "built by this registration - the adoption rule waits on its "
               "own hand-out."),
    ),


    # Registered 2026-10-28 by F119 / CL-426 (session prod-2f), because
    # `adaptive_apex/governance/promotion.py`, `tools/promote.py` and
    # `scripts/mc_git_promotion.py` cite them and a cited ruling id must exist
    # here (CL-115). The other five git-workflow rulings are ruled too
    # (addenda 929, 930, 932); each is registered by the F119 row whose code
    # first cites it.
    Ruling(
        ruling_id="R-GIT-3",
        ratified_on="2026-10-28",
        ratified_by="Hussain (\"recommendation taken\", addendum 931, presented by amos-assistant from its own research)",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("R-GIT-3 RULED, option (1). The nightly attempts a promotion of "
              "the committed HEAD once a day and names a RED day when it "
              "cannot; a build's close may attempt one on demand; adoption "
              "stays weekly plus urgent fixes under 717 and F109; the "
              "promotion gate's carried-failure set is by name with a fault "
              "id per entry and may only shrink, a fix deleting its entry."),
        basis=("Addendum 931, 'What was presented' (research/R-GIT-MULTI-AGENT-"
               "AND-LIVE-PROMOTION.md sections 4.3 and 8): the release gate's "
               "baseline is the previous release's failing set whatever it was, "
               "so a failure that appears once and is never fixed is carried "
               "silently; three releases in ten days read FAIL and the record "
               "does not say which failures were new. Restated as ARCH-06 28.B "
               "and 28.E (v1.7, addendum 932)."),
    ),
    Ruling(
        ruling_id="R-GIT-6",
        ratified_on="2026-10-28",
        ratified_by="Hussain (\"yes\", addendum 932, ruled in the one act with the section 28 amendment)",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("R-GIT-6: the refusing integration repository BLOCKED (section "
              "51.6) on F109's second account."),
        basis=("Addendum 932, 'What was presented': with one Windows account a "
               "session can move live-ready past the tool exactly as it can "
               "re-point the current junction past adopt; a bare integration "
               "repository whose update hook refuses a non-fast-forward or "
               "un-gated push would make promotion PREVENTED, and it needs a "
               "second identity sessions cannot write as. Restated as ARCH-06 "
               "28.G (v1.7)."),
    ),

    # Registered 2026-10-28 by F121 / CL-446..448 (session prod-2f): cited by
    # the two hooks, `adaptive_apex/governance/shell_law.py`,
    # `adaptive_apex/governance/sanction_ladder.py` and the routes that read
    # the ladder, so each must exist here (CL-115).
    Ruling(
        ruling_id="R-LAW-1",
        ratified_on="2026-10-28",
        ratified_by="Hussain (\"yes\", addendum 940, presented by amos-assistant from its own research)",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("R-LAW-1: a Claude Code SessionStart hook presents the governing "
              "clauses and the session's own binding before its first prompt "
              "and after every compaction."),
        basis=("Addendum 940: nothing made a session read section 28 or the "
               "standing rules before work, and compaction loses them; the hook "
               "reads the board, CLAUDE.md's standing rules and the section 28 "
               "[AMENDED v1.7] block, prints them as plain text, names what it "
               "could not read, and writes nothing."),
    ),
    Ruling(
        ruling_id="R-LAW-2",
        ratified_on="2026-10-28",
        ratified_by="Hussain (\"yes\", addendum 941, presented by amos-assistant from its own research)",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("R-LAW-2: the standing rules are enforced by a Claude Code "
              "PreToolUse hook on the shell tools that refuses the forbidden "
              "act and names the clause, report-only for one week first."),
        basis=("Addendum 941: six standing rules had no mechanical enforcer; "
               "every match is one row in a locked refusal record with the "
               "declared session and the tree; the hook sees the command text, "
               "not the program, and the nightly and the sandbox are the "
               "backstop."),
    ),
    Ruling(
        ruling_id="R-LAW-3",
        ratified_on="2026-10-28",
        ratified_by="Hussain (\"yes\", addendum 942, presented by amos-assistant from its own research)",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("R-LAW-3: the governance hooks and deny rules live in the Windows "
              "managed settings file with allowManagedHooksOnly and "
              "permissions.disableBypassPermissionsMode set, Hussain's act as "
              "the machine's administrator, and the nightly fingerprints that "
              "file."),
        basis=("Addendum 942: a chokepoint the ruled party can switch off "
               "witnesses nothing; the managed tier overrides every other; an "
               "administrator can still edit it, so an edit is detected by "
               "repo_watch's hash, prevented only by F109's second account."),
    ),
    Ruling(
        ruling_id="R-LAW-4",
        ratified_on="2026-10-28",
        ratified_by="Hussain (\"yes\", addendum 943, presented by amos-assistant from its own research)",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("R-LAW-4: the graduated ladder of session sanctions, four rungs "
              "acting on refusal rows only, reversible by ruling, the last "
              "rung reserved to Hussain."),
        basis=("Addendum 943: rung 0 the refusal row; rung 1, a second refusal "
               "within 14 days, claims refused until the session's addendum "
               "explains the act; rung 2, a third, no new hand; rung 3 by his "
               "ruling only; nothing acts on a trailer or an attribution alone."),
    ),

    # Registered 2026-10-28 by F119 / CL-428 (session prod-2f): cited by
    # `adaptive_apex/governance/promotion.py` (read_line, the hand's line) and
    # `adaptive_apex/governance/session_binding.py` (the binding's reference
    # model), so each must exist here (CL-115).
    Ruling(
        ruling_id="R-GIT-2",
        ratified_on="2026-10-28",
        ratified_by="Hussain (\"yes\", addendum 930, presented by amos-assistant from its own research)",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("R-GIT-2 RULED, option (1). From this date the assistant session "
              "reads the line before every hand and records what it read on the "
              "hand; a build waiting on promotion, an un-attributed promotion "
              "FAIL, and a promoted commit without a release each go before new "
              "work, in that order after a build waiting on Hussain."),
        basis=("Addendum 930, 'What was presented': on 2026-10-27 three hands were "
               "made in one morning and no step asked whether the line behind them "
               "could run; the current release fell eleven days and about 70 "
               "commits behind without anyone being required to notice. Restated as "
               "ARCH-06 28.D (v1.7, addendum 932)."),
    ),
    Ruling(
        ruling_id="R-GIT-4",
        ratified_on="2026-10-28",
        ratified_by="Hussain (\"yes\", addendum 932, ruled as amended in the one act with the section 28 amendment)",
        status=RulingStatus.IN_FORCE,
        text_provenance="LEDGER_FORMULATION",
        text=("R-GIT-4 as amended by the simulation: plain worktrees with no link "
              "onto the live stores, the live-root resolver answering the main "
              "tree from a worktree, the hermetic lane in worktrees, the binding "
              "on the board, the routes refusing any other tree, one removal "
              "tool, running sessions finishing where they are; known limit, "
              "impersonation from the right folder is detected, not prevented."),
        basis=("Addendum 932 and research/R-GIT-4-WORKTREE-SESSION-BINDING.md: a "
               "junctioned worktree rewrote the live tree's tracked files on a "
               "checkout and the plain removal command deleted the store behind a "
               "junction (E1, E6); the binding refused every wrong-tree case but "
               "impersonation (E4). Restated as ARCH-06 28.F (v1.7)."),
    ),
)


#: The reserved family for the ruled loss limit of this book (R-CL-31).
LOSS_LIMIT_FAMILY = "R-LOSS-"


def drawdown_reraise_due(rulings: Optional[tuple] = None) -> tuple:
    """R-CL-31's trigger, evaluated: the BINDING `R-LOSS-` rulings, if any.

    Empty means the retired drawdown door stays retired and nothing is owed.
    Non-empty means the question R-CL-31 holds is LIVE and must be brought to
    Hussain — the re-raise he asked for. It decides nothing itself.
    """
    pool = RULINGS if rulings is None else rulings
    return tuple(r.ruling_id for r in pool
                 if r.ruling_id.startswith(LOSS_LIMIT_FAMILY) and r.binds)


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
