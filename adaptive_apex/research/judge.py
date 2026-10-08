"""The judge — five gates in fixed order, one score, one verdict.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Every gate now exists as a module —
g1 `robustness_gate.assemble`, g2 `creation_score.compute`, g3's inputs from
`walk_forward.plan`, g4's estimator from `tail_correlation` — and nothing ran
them IN ORDER with ONE verdict. R-CL-03 rules exactly that shape: *"one
verdict judge; arm-specific health checks disqualify, never rank."* A caller
free to run g2 before g1, or to skip g4 when the book is empty, is a caller
choosing its own gate order per strategy, which is a researcher degree of
freedom wearing a workflow's clothes.

THE GATES, AND WHO OWNS WHAT
=============================
* **g1** — `robustness_gate.GateVerdict`, supplied. Its three-state verdict is
  respected: FAILED disqualifies, CANNOT_EVALUATE leaves the judgement
  CANNOT_EVALUATE (never silently passed), only PASSED proceeds.
* **g2** — `creation_score.CreationScore`, supplied. **The only gate that
  scores.** Its DSR is the creation score, frozen by the caller that records
  it.
* **g3** — computed here: predicted retention = OOS score / IS score over a
  supplied fold evaluation. **`threshold: unruled`** — the spec's own state
  for it (heuristic 0.5-0.6, unmeasured, awaiting forward data per R-CL-13).
  The ratio is RECORDED and the gate does not fail on it, because failing on
  an unruled threshold would be ruling it here, and a threshold set by a
  build is the thing R3 forbids. The gate CAN fail on an unmeasurable ratio —
  an IS score of zero has no retention to predict.
* **g4** — computed here: mean LOWER-TAIL correlation of the candidate's
  held-out returns to each held-book member, weighted by running score
  (R-CL-17: *"held book = ALL passed strategies weighted by running score"*).
  **`line: unruled`** — same posture as g3, recorded not gated, because the
  correlation line needs within-family rho measured on our data first
  (unmeasured_numbers, and the pending item in the spec's own list).
* **g5** — annotates. The historical fade rate for the edge class rides
  through untouched; NO haircut is applied (the spec: *"strategy runs at full
  weight until live numbers slip"*). **And since 2026-10-08 (F24, CL-99) the
  judge READS the family's ruled mechanism from `g5.edge_class` and carries
  it on the verdict** — protocol item P6.3's own words, *"the judge's
  family-fade block reads it"*. It is read, never supplied; an unruled family
  records `mechanism=None` with the refusal as its note and is judged
  normally. See `_mechanism_for`.

**AN EMPTY HELD BOOK IS A RECORDED TRIVIALITY, NOT A RESULT.** On a cold start
g4 has nothing to correlate against; the spec's build order says record that
rather than treat it as diversification evidence. `g4.trivially_passed` is
True in exactly that case and the note says why.

WHY g3 AND g4 RECORD RATHER THAN GATE, IN ONE LINE
===================================================
Their thresholds are unruled; a judge that failed strategies on thresholds
nobody ruled would be making governance decisions per candidate, silently.
The judgement they feed is therefore: g1 disqualifies, g2 scores, g3/g4
record their numbers with `unruled` stamped on them, g5 annotates — which is
the spec's own `composite_weights: none` row rendered as control flow.

DETERMINISM
===========
Pure assembly and arithmetic over supplied values. No clock, no randomness,
no I/O, no trials consumed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

from adaptive_apex.research.creation_score import CreationScore
from adaptive_apex.research.robustness_gate import DoorState, GateVerdict
from adaptive_apex.research.tail_correlation import tail_correlations


class JudgeMisuse(Exception):
    """The judge was asked to rule on something it cannot see honestly."""


@dataclass(frozen=True)
class G3Record:
    """Walk-forward efficiency: recorded, threshold unruled."""

    predicted_retention: Optional[float]
    in_sample_score: float
    out_of_sample_score: float
    threshold: str = "unruled"
    #: Set where the ratio itself is unmeasurable.
    reason: str = ""


@dataclass(frozen=True)
class G4Record:
    """Downside correlation to the held book: recorded, line unruled."""

    correlation_to_book: Optional[float]
    book_size: int
    #: True where the book was empty — a cold-start triviality, recorded as
    #: such rather than read as diversification evidence.
    trivially_passed: bool
    line: str = "unruled"
    #: Pairs recorded UNMEASURED (R-CL-25, in force from 2026-09-03:
    #: thin tail or single shock type — the former shrink is removed).
    #: Gate 4 CANNOT pass on an unmeasured pair: they are excluded from
    #: the mean AND counted here, so the door's caller sees exactly what
    #: the correlation rests on.
    unmeasured_pairs: int = 0
    reason: str = ""


@dataclass(frozen=True)
class G5Annotation:
    """Alpha decay watch. No haircut — annotation only."""

    edge_class: str
    historical_fade_rate: Optional[float]
    note: str = ("no haircut applied; the strategy runs at full weight until "
                 "live numbers slip")


@dataclass(frozen=True)
class Judgement:
    """One verdict, per R-CL-03. Only g2 scores; nothing here is a composite.

    Like `GateVerdict`, this exposes no boolean shortcut: `state` is one of
    PASSED / FAILED / CANNOT_EVALUATE and must be read as such.
    """

    state: DoorState
    g1: GateVerdict
    g2: Optional[CreationScore]
    g3: Optional[G3Record]
    g4: Optional[G4Record]
    g5: Optional[G5Annotation]
    #: Which gate decided the verdict, for the scorecard's "failed: G<n>".
    decided_by: str
    reason: str
    #: THE CANDIDATE'S RULED MECHANISM, read here and not supplied (F24,
    #: CL-99; protocol item P6.3). `None` means NO MECHANISM IS RULED for
    #: this family, which is a state and never an absence: a candidate whose
    #: mechanism the estate has not ruled is judged, recorded as such, and
    #: visible. `mechanism_note` always says which of the two happened.
    mechanism: Optional[str] = None
    mechanism_version: Optional[str] = None
    mechanism_note: str = ""


def g3_predicted_retention(*, in_sample_score: float,
                           out_of_sample_score: float) -> G3Record:
    """OOS/IS — how much of the in-sample edge the walk-forward retained.

    Scores arrive from the caller's evaluation over `walk_forward.plan`'s
    folds; this module does not choose the fold count or the embargo, which
    R-CL-18 pre-registers elsewhere.
    """
    if in_sample_score <= 0:
        return G3Record(predicted_retention=None,
                        in_sample_score=in_sample_score,
                        out_of_sample_score=out_of_sample_score,
                        reason=("in-sample score is not positive: there is no "
                                "edge to retain, so retention is undefined "
                                "rather than zero"))
    return G3Record(
        predicted_retention=out_of_sample_score / in_sample_score,
        in_sample_score=in_sample_score,
        out_of_sample_score=out_of_sample_score)


def g3_persisted_fields(g3: G3Record) -> dict:
    """What a pass record carries for g3: the ratio AND both inputs.

    Item 13B (addendum 304). The ratio alone was persisted, and 75 values
    on disk ran from -9.08 to 221.82 with no way to tell a real retention
    from a near-zero denominator — g3 guards in_sample <= 0, not in_sample
    NEAR zero. R1: a number whose basis is not beside it cannot be checked
    at the moment it is used. ONE place defines the persisted shape so the
    two writers (loop_background, calibration_run) cannot drift."""
    return {"g3": g3.predicted_retention,
            "g3_in_sample": g3.in_sample_score,
            "g3_out_of_sample": g3.out_of_sample_score,
            "g3_reason": g3.reason or ""}


def g4_correlation_to_book(candidate_returns: dict, *,
                           held_book: Sequence[tuple]) -> G4Record:
    """Mean lower-tail correlation to the held book, running-score weighted.

    `candidate_returns` maps date -> return. `held_book` is a sequence of
    (name, returns_mapping, running_score) for EVERY passed strategy —
    R-CL-17's fix 6: all passed, weighted by running score, not only the
    currently-performing ones.
    """
    if not held_book:
        return G4Record(
            correlation_to_book=None, book_size=0, trivially_passed=True,
            reason=("held book is empty (cold start): nothing to correlate "
                    "against. Recorded as a triviality, not as evidence of "
                    "diversification."))
    weights = [w for _, _, w in held_book]
    if any(w < 0 for w in weights):
        raise JudgeMisuse("a negative running score is not a weight")
    if sum(weights) == 0:
        raise JudgeMisuse(
            "every held-book weight is zero — a book nobody scores cannot "
            "anchor a correlation, and equal-weighting it here would invent "
            "a weighting nobody ruled")

    total_w = 0.0
    acc = 0.0
    unmeasured = 0
    measured = 0
    for name, returns, weight in held_book:
        pairs = tail_correlations({"candidate": dict(candidate_returns),
                                   name: dict(returns)})
        if not pairs:
            continue
        (pair,) = pairs
        if pair.unmeasured:
            # R-CL-25: gate 4 cannot pass on this pair — never averaged
            # in, never blended toward full-sample; counted and surfaced.
            unmeasured += 1
            continue
        acc += weight * pair.correlation
        total_w += weight
        measured += 1
    if measured == 0:
        return G4Record(
            correlation_to_book=None, book_size=len(held_book),
            trivially_passed=False, unmeasured_pairs=unmeasured,
            reason=("no member of the held book yielded a MEASURED tail "
                    "correlation (R-CL-25: thin tails are unmeasured, "
                    "never shrunk) — unmeasured, which is not zero and "
                    "on which gate 4 cannot pass"))
    return G4Record(
        correlation_to_book=acc / total_w, book_size=len(held_book),
        trivially_passed=False, unmeasured_pairs=unmeasured,
        reason=("" if unmeasured == 0 else
                f"{unmeasured} pair(s) unmeasured (R-CL-25) — excluded "
                "from the mean; gate 4 cannot pass on them"))


def _mechanism_for(g5: Optional[G5Annotation]):
    """(mechanism, version, note) for the candidate's family — READ, not given.

    **THE GAP, NAMED BEFORE THE BUILD (R3), and it is CL-99's.**
    `research/family_mechanism.py` holds the ruled table every family's
    mechanism lives in and was in the import closure of nothing that runs;
    protocol item P6.3 — *"each family's mechanism is stated in words a
    reader can falsify, and the judge's family-fade block reads it"* — read
    ABSENT for exactly that reason. What the system did in its absence: every
    verdict carried an `edge_class` string and nothing said what kind of
    mechanism that class IS, so a reader of the scorecard could not tell a
    time-series rule from a cross-sectional one without leaving the record.

    **It is read from `g5.edge_class` and never passed in.** A caller free to
    supply the mechanism is a caller free to supply a different one than the
    ruled table holds, which is the second-owner defect the table exists to
    prevent (R-CL-27 reads this flag *"and nothing else"*).

    **An unruled family does not raise.** `mechanism_of` refuses by design —
    *"ruling one is a versioned governance entry here, never a guess at a
    call site"* — and a judge that propagated that refusal would stop a
    candidate on a governance gap rather than record it. So the refusal
    becomes the note, which is what makes the gap countable.
    """
    if g5 is None:
        return None, None, "no g5 annotation, so no family to read a mechanism for"
    from .family_mechanism import MechanismMisuse, mechanism_of
    try:
        mech, version = mechanism_of(g5.edge_class)
    except MechanismMisuse as exc:
        return None, None, f"NO MECHANISM RULED: {exc}"
    return mech, version, f"{g5.edge_class} is {mech} ({version}), read from the ruled table"


def judge(*, g1: GateVerdict,
          g2: Optional[CreationScore],
          g3: Optional[G3Record],
          g4: Optional[G4Record],
          g5: Optional[G5Annotation]) -> Judgement:
    """Five gates in fixed order. g1 disqualifies; g2 scores; g3/g4 record;
    g5 annotates. The order is the ruling's, not the caller's.
    """
    # Gate 1 first, always. A failed g1 short-circuits: the spec's health
    # checks "disqualify, never rank", and scoring a disqualified strategy
    # would put a creation score on a row that must not carry one.
    # The mechanism rides on EVERY verdict, not only on passes: a candidate
    # disqualified at g1 is still a candidate whose mechanism a reader of the
    # scorecard may need, and recording it only on passes would make the
    # record's coverage depend on the outcome.
    mech, mech_version, mech_note = _mechanism_for(g5)

    if g1.state is DoorState.FAILED:
        return Judgement(state=DoorState.FAILED, g1=g1, g2=None, g3=None,
                         g4=None, g5=g5, decided_by="G1",
                         reason=f"failed: G1 — {g1.reason}",
                         mechanism=mech, mechanism_version=mech_version,
                         mechanism_note=mech_note)
    if g1.state is DoorState.CANNOT_EVALUATE:
        return Judgement(state=DoorState.CANNOT_EVALUATE, g1=g1, g2=None,
                         g3=None, g4=None, g5=g5, decided_by="G1",
                         reason=f"cannot evaluate: G1 — {g1.reason}",
                         mechanism=mech, mechanism_version=mech_version,
                         mechanism_note=mech_note)

    if g2 is None:
        raise JudgeMisuse(
            "g1 passed and no creation score was supplied. The judge does "
            "not compute g2 — creation_score.compute does — but it will not "
            "record a pass without one, because a passed row with no score "
            "is a scorecard row that cannot be ranked, decayed or compared.")

    # g3 and g4 record; their unruled thresholds cannot fail anything. But an
    # ABSENT record is not the same as a recorded-unruled one, and the spec
    # requires the numbers written.
    if g3 is None or g4 is None:
        raise JudgeMisuse(
            "g3 and g4 must be RECORDS, even where their values are "
            "unmeasurable — an absent record is indistinguishable from a "
            "question never asked, and F23 reserves their columns.")

    # F02 / CL-01 (addendum 621, 2026-10-08): the reason says what decided.
    # ~~"passed: creation score X against N effective trials"~~ read as if the
    # score had been compared to something; it never was, and since 621 it is
    # ruled a RANKING score. `decided_by` keeps "G2" — it names the last gate
    # the judgement reached, which the scorecard's "failed: G<n>" column
    # reads, and changing it would re-label every historical pass.
    return Judgement(state=DoorState.PASSED, g1=g1, g2=g2, g3=g3, g4=g4,
                     g5=g5, decided_by="G2",
                     reason=(f"passed: G1's seven doors; creation score "
                             f"{g2.deflated_sharpe:.4f} against "
                             f"{g2.effective_trials} effective trials is a "
                             "RANKING score and gated nothing (addendum 621); "
                             "g3/g4 recorded (thresholds unruled); g5 annotated"),
                     mechanism=mech, mechanism_version=mech_version,
                     mechanism_note=mech_note)
