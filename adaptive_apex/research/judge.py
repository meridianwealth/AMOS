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

from dataclasses import asdict, dataclass
from typing import Mapping, Optional, Sequence

from adaptive_apex.research.creation_score import CreationScore
from adaptive_apex.research.robustness_gate import DoorState, GateVerdict
from adaptive_apex.research.tail_correlation import (
    MIN_ALIGNED_OBSERVATIONS, MIN_TAIL_OBSERVATIONS, tail_correlations)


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
    #: F02 / CL-396 (2026-10-26): EVERY member is accounted exactly once,
    #: measured or unmeasured — `book_size == measured_pairs +
    #: unmeasured_pairs` is refused otherwise (see `__post_init__`). Before
    #: this, a member sharing too few dates with the candidate, or flat on
    #: the dates it shared, was skipped: in `book_size`, in neither count,
    #: never named — which is how every INTRADAY candidate (keys
    #: "YYYY-MM-DD HH:00", 0 dates shared with the daily book) read the
    #: whole book as "thin tails" with zero pairs unmeasured.
    measured_pairs: int = 0
    #: Each unmeasured member NAMED, with its cause and its weight
    #: (`G4Unmeasured`); one entry per counted unmeasured pair.
    unmeasured_members: tuple = ()
    #: The share of the book's running-score WEIGHT the mean does not rest
    #: on. None on a cold start. A count cannot carry this: one heavy
    #: unmeasured member and five light ones are different books.
    unmeasured_weight_share: Optional[float] = None
    #: The weighted mean over the WHOLE book, bounded with each unmeasured
    #: member anywhere in [-1, 1] and each measured one at its estimate —
    #: Horowitz and Manski's no-assumption bound, so no imputation is made
    #: and R-CL-25's "never blended" holds. It bounds what the unmeasured
    #: members could do; it is NOT a confidence interval and carries no
    #: estimation error of the measured pairs. None on a cold start.
    correlation_bounds: Optional[tuple] = None
    #: F02 / CL-409 (2026-10-27): what the candidate's series WAS when it was
    #: paired. "daily" — its own daily keys, as always; "intraday, folded
    #: onto each member's trading days" — its LOG bar returns summed over
    #: each member date's window (`g4_clock.fold_onto_member`), the member
    #: first put on its trading days by CL-410's clock reader.
    candidate_basis: str = "daily"
    #: The fold's own record (bars, rule) — None for a daily candidate.
    candidate_compound: Optional[dict] = None
    #: Members MEASURED on returns the clock reader relabelled from an
    #: OFFSET period's stamp to the trading day the bar summarises.
    relabelled_members: int = 0
    #: Per MEASURED member of an intraday candidate: (name, the ruled close
    #: its windows were cut at, in the clock reader's words).
    member_close_rules: tuple = ()
    #: Member dates held, over all members, because a candidate bar's span
    #: crossed the member's close (amendment 5; a 4h/8h block mostly).
    straddle_held_dates: int = 0
    #: Dates the clock reader held, the candidate's own and every measured
    #: member's together (plus an intraday member's dates held after a gap):
    #: what a clocked pairing gave up, counted rather than paired a day off.
    clock_held_dates: int = 0

    def __post_init__(self):
        if self.measured_pairs + self.unmeasured_pairs != self.book_size:
            raise JudgeMisuse(
                f"g4 accounts {self.measured_pairs} measured + "
                f"{self.unmeasured_pairs} unmeasured of a book of "
                f"{self.book_size}: a member in neither count is a member "
                "the record silently dropped (CL-396)")
        if len(self.unmeasured_members) != self.unmeasured_pairs:
            raise JudgeMisuse(
                f"{self.unmeasured_pairs} unmeasured pair(s) counted and "
                f"{len(self.unmeasured_members)} named: every unmeasured "
                "member is named with its cause (CL-396)")


#: F02 / CL-396: why a held-book member is UNMEASURED against a candidate.
#: A closed vocabulary, each read from the data, never inferred:
#:   * `calendar` — fewer than `MIN_ALIGNED_OBSERVATIONS` shared DATE KEYS
#:     while the two share at least that many calendar DAYS (the keys' first
#:     ten characters): the series are on different clocks, intraday against
#:     daily. Measured 2026-10-26: every intraday cell against the live book.
#:   * `thin_overlap` — fewer than `MIN_ALIGNED_OBSERVATIONS` shared dates,
#:     and fewer shared days too: the histories barely meet.
#:   * `degenerate` — enough shared dates, and one leg has zero variance on
#:     them, so no correlation exists (`alignment.pearson` returns None).
#:   * `thin_tail` — R-CL-25's own case: fewer than `MIN_TAIL_OBSERVATIONS`
#:     joint lower-tail observations.
#:   * `degenerate_tail` — enough joint tail observations and zero variance
#:     among them.
#:   * `clock` — F02 / CL-409: the candidate is intraday, and no clock reading puts this member's daily file on the
#:     trading days it summarises: the reader is absent or raised, held
#:     every date (a MIXED, UNRELATED or UNMEASURED clock), or gave no ruled
#:     close to cut the member's daily windows at. A file stamped a
#:     day off pairs every return with the wrong day and reads near zero, the
#:     PERMISSIVE direction, so it is held, never paired as stamped.
#: R-CL-25's single-shock-type case needs regime labels, which g4 does not
#: thread, so it cannot arise here and is refused loudly if it ever does.
UNMEASURED_CAUSES = ("calendar", "thin_overlap", "degenerate", "thin_tail",
                     "degenerate_tail", "clock")


@dataclass(frozen=True)
class G4Unmeasured:
    """One held-book member g4 could not measure, and why (CL-396)."""

    name: str
    cause: str
    #: Shared dated observations with the candidate.
    shared_dates: int
    #: Joint lower-tail observations, where a pair was formed at all.
    joint_observations: Optional[int]
    weight: float
    #: Why, in words, where the cause alone does not say it (CL-409: the
    #: clock reader's own reason). Empty otherwise.
    detail: str = ""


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
    two writers (loop_background, calibration_run) cannot drift.

    [Dated correction, 2026-11-13, F180 / CL-710: the pass-row writers are
    `scripts/loop_background.py` (the sweep) and `research/hold_route.judge_hold`
    (the premium stage), which wrote `g3_predicted_retention` outside this
    shape until CL-710 - so `g3_resolution.registers`, which reads `g3`, never
    saw a hold prediction. `scripts/calibration_run.py` writes a REPORT store
    (`data/calibration/judge_calibration.jsonl`, never registered) and uses
    this shape for the two inputs only, keeping the ratio under
    `g3_predicted_retention`, the key its readers (`scorecard_writer`,
    `mc_learning_loop_decision`) take.]"""
    return {"g3": g3.predicted_retention,
            "g3_in_sample": g3.in_sample_score,
            "g3_out_of_sample": g3.out_of_sample_score,
            "g3_reason": g3.reason or ""}


def g4_correlation_to_book(candidate_returns: dict, *,
                           held_book: Sequence[tuple],
                           member_clocks: Optional[Mapping] = None,
                           candidate_interval: Optional[str] = None,
                           candidate_clock=None) -> G4Record:
    """Mean lower-tail correlation to the held book, running-score weighted.

    `candidate_returns` maps date -> return. `held_book` is a sequence of
    (name, returns_mapping, running_score) for EVERY passed strategy —
    R-CL-17's fix 6: all passed, weighted by running score, not only the
    currently-performing ones.

    F02 / CL-409: an INTRADAY candidate (keys "YYYY-MM-DD HH:MM") is
    folded onto each member's own trading days — each bar to the member
    window its start lies in (`g4_clock.fold_onto_member`) — and paired on
    the returns its `member_clocks[name]` (`g4_clock.MemberClock`) puts on
    those days; a member with no such clock — `member_clocks` omitted, the name
    absent, or the clock `unmeasured` — is UNMEASURED with cause `clock`. A
    DAILY candidate given `candidate_clock` (its own `MemberClock`) is paired
    on ITS trading days against each member on ITS trading days — both
    through CL-410's reader, OFFSET dates relabelled, every date the reader
    holds (UNMEASURED included: a cross before its 1h file can read a day off
    by triangulation) dropped and counted (pre-registration amendment 7). A
    candidate whose own clock is unmeasured holds the whole book, named.
    Without `candidate_clock` a daily candidate is paired exactly as before,
    on the files' own dates, and its basis says so.

    `candidate_interval` ("15m", "1h", "4h", "8h") says what a bar key spans
    (`g4_clock.cut_dates`): a member date whose window a bar's span cuts is
    held (pre-registration amendment 5). An intraday candidate without it
    holds every member, named — its spans are unknown.
    """
    from adaptive_apex.research import g4_clock
    try:
        kind = g4_clock.key_kind(candidate_returns)
    except g4_clock.G4ClockMisuse as exc:
        raise JudgeMisuse(str(exc)) from exc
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
    measured = 0
    missing = []
    book_w = float(sum(weights))
    candidate = dict(candidate_returns)
    basis, compound, relabelled = "daily", None, 0
    closes, straddled, clock_held = [], 0, 0
    daily_clocked = kind == "daily" and candidate_clock is not None
    if daily_clocked:
        if candidate_clock.state == "unmeasured":
            why = f"the candidate's own clock: {candidate_clock.reason}"[:240]
            return _all_clock(held_book, candidate, book_w, why)
        candidate = dict(candidate_clock.returns)
        clock_held += candidate_clock.held
        basis = "daily, on its trading days (CL-410 reader)"
    if kind == "intraday":
        bars = g4_clock.Bars.of(candidate)
        utc_days = {k[:10] for k in candidate}
        basis = "intraday, folded onto each member's trading days"
        compound = {"bars": len(bars.starts),
                    "rule": ("each bar to the member window its start lies in, "
                             "the window closing at the member's ruled close "
                             "(CL-409)")}
    for name, returns, weight in held_book:
        returns = dict(returns)
        if kind == "intraday":
            mc = (member_clocks or {}).get(name)
            no_span = candidate_interval not in g4_clock.INTERVALS
            if (mc is None or mc.state == "unmeasured" or mc.windows is None
                    or no_span):
                # CL-409: never paired as stamped, never at a guessed close
                # (see `clock` above), never over unknown bar spans.
                if mc is None:
                    why = "no clock reading was supplied for this member"
                elif mc.state == "unmeasured" or mc.windows is None:
                    why = mc.reason
                else:
                    why = (f"the candidate's interval {candidate_interval!r} is "
                           f"not one of {g4_clock.INTERVALS}: its bar spans "
                           "are unknown")
                missing.append(G4Unmeasured(
                    name=name, cause="clock",
                    shared_dates=len(utc_days & {str(k)[:10] for k in returns}),
                    joint_observations=None, weight=float(weight),
                    detail=why[:240]))
                continue
            returns = dict(mc.returns)
            clock_held += mc.held + mc.gap_held
            # Hayashi-Yoshida's overlap rule: each bar to the member's OWN
            # daily window (close(P), close(D)], at its ruled close.
            cut = g4_clock.cut_dates(bars, mc.windows, candidate_interval)
            straddled += len(cut)
            windows = {d: w for d, w in mc.windows.items() if d not in cut}
            candidate = g4_clock.fold_onto_member(bars, windows)
            if cut and len(candidate) < MIN_ALIGNED_OBSERVATIONS:
                missing.append(G4Unmeasured(
                    name=name, cause="clock", shared_dates=len(candidate),
                    joint_observations=None, weight=float(weight),
                    detail=(f"{len(cut)} of {len(mc.windows)} window(s) cut by "
                            f"a candidate bar spanning the member's close "
                            f"({candidate_interval}); {len(candidate)} left")))
                continue
        if daily_clocked:
            mc = (member_clocks or {}).get(name)
            if mc is None or mc.state == "unmeasured":
                missing.append(G4Unmeasured(
                    name=name, cause="clock",
                    shared_dates=len(set(candidate) & set(returns)),
                    joint_observations=None, weight=float(weight),
                    detail=("no clock reading was supplied for this member"
                            if mc is None else mc.reason)[:240]))
                continue
            returns = dict(mc.returns)
            clock_held += mc.held
        # CL-396: the candidate's key must differ from the member's, or a
        # member literally named "candidate" collapses both series onto one
        # key and leaves no pair to form.
        ckey = "candidate" if name != "candidate" else "candidate'"
        pairs = tail_correlations({ckey: candidate, name: returns})
        if not pairs:
            # CL-396: no pair could be formed. Counted, named and weighed
            # like any other unmeasured member — never skipped.
            cause, shared = _no_pair_cause(candidate, returns)
            missing.append(G4Unmeasured(name=name, cause=cause,
                                        shared_dates=shared,
                                        joint_observations=None,
                                        weight=float(weight)))
            continue
        (pair,) = pairs
        if pair.unmeasured:
            # R-CL-25: gate 4 cannot pass on this pair — never averaged
            # in, never blended toward full-sample; counted and surfaced.
            if pair.joint_observations < MIN_TAIL_OBSERVATIONS:
                cause = "thin_tail"
            elif pair.tail_correlation is None:
                cause = "degenerate_tail"
            else:                                      # pragma: no cover
                raise JudgeMisuse(
                    f"{name}: unmeasured for a reason g4 does not know — "
                    "R-CL-25's single-shock case needs regime labels, which "
                    "g4 does not thread")
            missing.append(G4Unmeasured(
                name=name, cause=cause,
                shared_dates=pair.aligned_observations,
                joint_observations=pair.joint_observations,
                weight=float(weight)))
            continue
        acc += weight * pair.correlation
        total_w += weight
        measured += 1
        if kind == "intraday":
            relabelled += member_clocks[name].state == "relabelled"
            closes.append((name, member_clocks[name].close_rule))
        elif daily_clocked:
            relabelled += member_clocks[name].state == "relabelled"
    unmeasured = len(missing)
    share, bounds = _share_and_bounds(acc, missing, book_w)
    named = _name_unmeasured(missing, len(held_book), share)
    if measured == 0:
        return G4Record(
            correlation_to_book=None, book_size=len(held_book),
            trivially_passed=False, unmeasured_pairs=unmeasured,
            measured_pairs=0, unmeasured_members=tuple(missing),
            unmeasured_weight_share=share, correlation_bounds=bounds,
            candidate_basis=basis, candidate_compound=compound,
            relabelled_members=relabelled, member_close_rules=tuple(closes),
            straddle_held_dates=straddled, clock_held_dates=clock_held,
            reason=("no member of the held book yielded a MEASURED tail "
                    "correlation — unmeasured, which is not zero and on "
                    f"which gate 4 cannot pass: {named}"))
    return G4Record(
        correlation_to_book=acc / total_w, book_size=len(held_book),
        trivially_passed=False, unmeasured_pairs=unmeasured,
        measured_pairs=measured, unmeasured_members=tuple(missing),
        unmeasured_weight_share=share, correlation_bounds=bounds,
        candidate_basis=basis, candidate_compound=compound,
        relabelled_members=relabelled, member_close_rules=tuple(closes),
            straddle_held_dates=straddled, clock_held_dates=clock_held,
        reason=("" if unmeasured == 0 else
                f"excluded from the mean; gate 4 cannot pass on them: "
                f"{named}"))


def _all_clock(held_book: Sequence[tuple], candidate: Mapping, book_w: float,
               why: str) -> G4Record:
    """Every member UNMEASURED with cause `clock` and one reason — the
    candidate itself cannot be placed on its trading days (CL-409)."""
    missing = tuple(G4Unmeasured(
        name=name, cause="clock",
        shared_dates=len(set(candidate) & {str(k)[:10] for k in returns}),
        joint_observations=None, weight=float(w), detail=why)
        for name, returns, w in held_book)
    share, bounds = _share_and_bounds(0.0, missing, book_w)
    return G4Record(
        correlation_to_book=None, book_size=len(held_book), trivially_passed=False,
        unmeasured_pairs=len(missing), measured_pairs=0, unmeasured_members=missing,
        unmeasured_weight_share=share, correlation_bounds=bounds,
        candidate_basis="daily, on its trading days (CL-410 reader)",
        reason=("no member of the held book yielded a MEASURED tail "
                "correlation — unmeasured, which is not zero and on which "
                "gate 4 cannot pass: "
                + _name_unmeasured(list(missing), len(held_book), share)))


def _share_and_bounds(acc: float, missing: Sequence[G4Unmeasured],
                      book_w: float) -> tuple:
    """(unmeasured weight share, (lower, upper)) over the WHOLE book.

    `acc` is the weighted sum over the MEASURED members. The bound puts each
    unmeasured member anywhere in [-1, 1] (Horowitz and Manski 2000: no
    assumption about why it is missing), so it is exact arithmetic, not an
    estimate, and it can never be narrower than what the unmeasured weight
    allows."""
    w_u = sum(m.weight for m in missing)
    return w_u / book_w, ((acc - w_u) / book_w, (acc + w_u) / book_w)


def _no_pair_cause(candidate: dict, returns: dict) -> tuple:
    """(cause, shared_dates) for a member `tail_correlations` formed no pair
    with. It forms none below `MIN_ALIGNED_OBSERVATIONS` shared dates, or
    where a leg has zero variance on them — the only two ways, read from its
    own code, so anything else is `degenerate`'s complement and impossible."""
    shared = len(set(candidate) & set(returns))
    if shared >= MIN_ALIGNED_OBSERVATIONS:
        return "degenerate", shared
    days = ({str(k)[:10] for k in candidate}
            & {str(k)[:10] for k in returns})
    return ("calendar" if len(days) >= MIN_ALIGNED_OBSERVATIONS
            else "thin_overlap"), shared


def _name_unmeasured(missing: Sequence[G4Unmeasured], book_size: int,
                     share: float) -> str:
    """The reason's account of the unmeasured members: how many, how much of
    the book's weight, and each by name and cause (the first ten)."""
    if not missing:
        return "none"
    parts = []
    for m in missing[:10]:
        joint = ("" if m.joint_observations is None
                 else f", {m.joint_observations} joint")
        parts.append(f"{m.name} {m.cause} ({m.shared_dates} shared{joint})")
    more = f", +{len(missing) - 10} more" if len(missing) > 10 else ""
    return (f"{len(missing)} of {book_size} member(s) unmeasured (R-CL-25), "
            f"{share:.1%} of the book's weight — " + "; ".join(parts) + more)


def g4_persisted_fields(g4: G4Record) -> dict:
    """What a judged row carries for g4 — ONE place defines the shape, as
    `g3_persisted_fields` does for g3, so the writers cannot drift.

    F02 / CL-396 (2026-10-26). Before this the creation loop computed g4 on
    every cell and persisted NONE of it — 0 of 5,544 judged rows carried a
    g4 field — so R-CL-25's "recorded unmeasured" was recorded nowhere a
    reader could see, and `calibration_run` read a `shrunk_pairs` field the
    record lost on 2026-09-03."""
    return {"g4_correlation_to_book": g4.correlation_to_book,
            "g4_book_size": g4.book_size,
            "g4_measured_pairs": g4.measured_pairs,
            "g4_unmeasured_pairs": g4.unmeasured_pairs,
            "g4_unmeasured_weight_share": g4.unmeasured_weight_share,
            "g4_correlation_bounds": (None if g4.correlation_bounds is None
                                      else list(g4.correlation_bounds)),
            "g4_unmeasured_members": [asdict(m) for m in g4.unmeasured_members],
            "g4_trivially_passed": g4.trivially_passed,
            "g4_line": g4.line,
            "g4_reason": g4.reason,
            # F02 / CL-409
            "g4_candidate_basis": g4.candidate_basis,
            "g4_candidate_compound": g4.candidate_compound,
            "g4_relabelled_members": g4.relabelled_members,
            "g4_member_close_rules": [list(x) for x in g4.member_close_rules],
            "g4_straddle_held_dates": g4.straddle_held_dates,
            "g4_clock_held_dates": g4.clock_held_dates}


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
