"""H52–H53 — the diagnostic search tree, the human package, causal grading
and the falsification governor (v9 build step 25; research-gated on
Direction 1).

THE GAP, NAMED BEFORE THE BUILD (R3): a finding named ONE likely cause
(H27's ``likely_cause``) and stopped. Nothing ranked WHERE to look next
when the first guess was wrong, nothing costed the next test, and a root
cause set on correlation alone looked identical on the record to one set
on intervention evidence. What this mechanism does that the planted checks
do not require: the ranking function is a single shipped implementation
(``rank_locations``) that the fault-localisation sim IMPORTS — validation
is of the wiring the estate runs, not of a copy inside the sim; and the
causal-evidence grades are importable vocabulary for any conclusion, not
just diagnostic ones.

RANKING BASIS (R1): two-stage. Materiality bounds the candidate set
(a gate, never a rank term — an M1 nuisance must not outrank an M3 cause
by being cheap to test). Within the set, score = causal_prior x
evidence_quality, ties broken by information_gain / time_to_test, with an
irreversible-probe veto. Shape: spectrum-based fault localisation ranks by
co-occurrence strength (Abreu et al. 2007, Ochiai — grade A); active
diagnosis ranks next-test by value-of-information per unit cost (grade A
on shape). The weights here are DELIBERATELY none — a product and a
lexicographic tiebreak, no tunable blend (H19's lesson: weighted sums are
gameable by re-weighting). Validated by
research/design_sims/fault_localisation_sim.py (grade D own sim); the
sim-measured top-1 share is recorded in its RESULTS bundle, never asserted
here.

PROVISIONAL until the sim's pre-registered decision rule passes; if the
sim shows the ranked list no better than its best baseline, the finding is
recorded and the baseline ships instead (the sim gates the RANKING, not
the package).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .finding import FindingMalformed
from .materiality import MATERIALITY_LEVELS

# --------------------------------------------------------------------------
# H52 — candidate locations and the ranked look-here list.
# --------------------------------------------------------------------------

#: Ties in score closer than this are broken by VoI-per-cost; a priori,
#: grade E — the sim sweeps it (0.0 disables tie-breaking entirely).
TIE_TOLERANCE = 0.05


@dataclass(frozen=True)
class CandidateLocation:
    """One place to look. Every numeric field is 0..1 except time_to_test
    (arbitrary positive cost units) — callers state the basis for each in
    ``basis`` (R1: never blank)."""
    location: str
    causal_prior: float        #: P(this is the cause) before testing
    evidence_quality: float    #: how good the evidence pointing here is
    information_gain: float    #: how much a test here distinguishes
    time_to_test: float        #: cost of probing here (positive)
    reversible: bool           #: is the probe itself reversible
    risk: float                #: harm if the probe misfires (0..1)
    materiality: str           #: of the finding this serves
    basis: str = ""

    def __post_init__(self):
        if self.materiality not in MATERIALITY_LEVELS:
            raise FindingMalformed(
                f"unknown materiality {self.materiality!r}")
        if self.time_to_test <= 0:
            raise FindingMalformed("time_to_test must be positive")
        for name in ("causal_prior", "evidence_quality",
                     "information_gain", "risk"):
            v = getattr(self, name)
            if not 0.0 <= v <= 1.0:
                raise FindingMalformed(f"{name} must be in [0,1], got {v}")


def _score(c: CandidateLocation) -> float:
    return c.causal_prior * c.evidence_quality


def _voi_rate(c: CandidateLocation) -> float:
    return c.information_gain / c.time_to_test


def rank_locations(candidates: Sequence[CandidateLocation],
                   min_materiality: str = "M0",
                   ) -> List[CandidateLocation]:
    """THE ranked look-here list — the function the sim validates.

    Stage 1 (gate): drop candidates below ``min_materiality``.
    Stage 2 (rank): score = causal_prior x evidence_quality, descending.
    Ties within TIE_TOLERANCE: information_gain / time_to_test, then the
    irreversible-probe veto — an irreversible probe never outranks a
    reversible one inside a tie (reversibility is worth a tie, never a
    scoring bonus: it must not LIFT a weak candidate, only order equals).
    Deterministic: stable for equal keys.
    """
    floor = MATERIALITY_LEVELS.index(min_materiality)
    kept = [c for c in candidates
            if MATERIALITY_LEVELS.index(c.materiality) >= floor]
    # Sort by score bands: candidates are grouped into tie-bands after a
    # primary sort, then each band is ordered by (reversible, VoI rate).
    by_score = sorted(kept, key=_score, reverse=True)
    ranked: List[CandidateLocation] = []
    i = 0
    while i < len(by_score):
        j = i + 1
        while (j < len(by_score)
               and _score(by_score[i]) - _score(by_score[j])
               <= TIE_TOLERANCE):
            j += 1
        band = sorted(by_score[i:j],
                      key=lambda c: (not c.reversible, -_voi_rate(c)))
        ranked.extend(band)
        i = j
    return ranked


# --------------------------------------------------------------------------
# H52 — the Level-2/3 human package.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class CauseLine:
    cause: str
    evidence_for: Tuple[str, ...]
    evidence_against: Tuple[str, ...]


@dataclass(frozen=True)
class HumanPackage:
    """What an escalated finding tells the human — the standard's full
    field set, and (H65 item 5) the one ask template every surface uses.
    Every field is words a person acts on; blanks are malformed because a
    package with holes is a complaint, not an ask."""
    problem: str
    look_here: str
    look_here_because: str
    top_causes: Tuple[CauseLine, ...]
    distinguishing_test: str
    expected_signal: str
    options: Tuple[str, ...]
    recommendation: str
    consequence_of_delay: str
    expected_resolution: str
    authority_required: str

    def __post_init__(self):
        for name in ("problem", "look_here", "look_here_because",
                     "distinguishing_test", "expected_signal",
                     "recommendation", "consequence_of_delay",
                     "authority_required"):
            if not getattr(self, name).strip():
                raise FindingMalformed(
                    f"human package field {name} may not be blank (H52)")
        if not self.top_causes:
            raise FindingMalformed("human package needs at least one "
                                   "cause line with evidence both ways")


def package_from_ranking(problem: str,
                         ranked: Sequence[CandidateLocation],
                         causes: Sequence[CauseLine],
                         distinguishing_test: str,
                         expected_signal: str,
                         recommendation: str,
                         consequence_of_delay: str,
                         expected_resolution: str = "unmeasured",
                         authority_required: str = "owner (fix class per "
                         "the finding)") -> HumanPackage:
    """The ranked list becomes the ask: top entry is look-here, its basis
    is the because-line."""
    if not ranked:
        raise FindingMalformed("cannot package an empty ranking")
    top = ranked[0]
    return HumanPackage(
        problem=problem, look_here=top.location,
        look_here_because=(top.basis or
                           f"highest causal_prior x evidence_quality "
                           f"({_score(top):.2f}) at materiality "
                           f"{top.materiality}"),
        top_causes=tuple(causes),
        distinguishing_test=distinguishing_test,
        expected_signal=expected_signal,
        options=tuple(c.location for c in ranked[:3]),
        recommendation=recommendation,
        consequence_of_delay=consequence_of_delay,
        expected_resolution=expected_resolution,
        authority_required=authority_required)


# --------------------------------------------------------------------------
# H53 — causal grading and the falsification governor.
# --------------------------------------------------------------------------

#: The six causal evidence kinds, weakest set to strongest. Correlation is
#: deliberately NOT on this list: it never sets a root cause (H53).
CAUSAL_EVIDENCE_KINDS = (
    "temporal_precedence", "mechanism", "repetition", "independence",
    "counterfactual_difference", "intervention",
)

#: Confidence tiers by what the evidence set contains. Pearl's ladder,
#: unrolled into record kinds (grade A on shape): association-level kinds
#: alone cap at WEAK; counterfactual/intervention evidence is what lifts a
#: conclusion to STRONG.
_STRONG_KINDS = {"counterfactual_difference", "intervention"}


def causal_grade(evidence_kinds: Sequence[str]) -> str:
    """CORRELATION_ONLY | WEAK | MODERATE | STRONG. Unknown kinds are
    malformed — an evidence kind not in the ruled set is exactly how
    correlation sneaks back in wearing a new name."""
    kinds = set(evidence_kinds)
    unknown = kinds - set(CAUSAL_EVIDENCE_KINDS)
    if unknown:
        raise FindingMalformed(
            f"unknown causal evidence kind(s) {sorted(unknown)}; ruled "
            f"kinds are {CAUSAL_EVIDENCE_KINDS}")
    if not kinds:
        return "CORRELATION_ONLY"
    if kinds & _STRONG_KINDS:
        return "STRONG" if len(kinds) >= 3 else "MODERATE"
    return "WEAK" if len(kinds) < 3 else "MODERATE"


@dataclass(frozen=True)
class RootCause:
    """A root cause that can be recorded. The falsification governor is
    the record layer itself: no falsification line, no root cause; a
    conclusion that CANNOT be falsified says so and is marked."""
    cause: str
    evidence_kinds: Tuple[str, ...]
    falsification_line: str
    falsifiable: bool = True
    grade: str = field(init=False)

    def __post_init__(self):
        g = causal_grade(self.evidence_kinds)
        if g == "CORRELATION_ONLY":
            raise FindingMalformed(
                "correlation alone never sets a root cause (H53): supply "
                "at least one causal evidence kind or record a hypothesis, "
                "not a cause")
        if self.falsifiable and not self.falsification_line.strip():
            raise FindingMalformed(
                "every root cause names what would prove it wrong (H53); "
                "blank falsification line")
        if not self.falsifiable and not self.falsification_line.strip():
            object.__setattr__(
                self, "falsification_line",
                "MARKED UNFALSIFIABLE — no evidence could disconfirm "
                "this; treat its confidence as capped")
        object.__setattr__(self, "grade", g)


def survives_falsification(cause: RootCause,
                           attempts: Sequence[Tuple[str, bool]],
                           ) -> Tuple[str, str]:
    """(confidence_move, detail). Each attempt is (what_was_tried,
    disconfirmed). Any disconfirmation -> REFUTED; serious surviving
    attempts -> RAISED; no attempts -> UNCHANGED with the honest note
    that unsought falsification is not survival (H53: the evidence is
    actively sought)."""
    if any(disconfirmed for _, disconfirmed in attempts):
        hits = [w for w, d in attempts if d]
        return ("REFUTED", f"disconfirmed by: {'; '.join(hits)}")
    if not attempts:
        return ("UNCHANGED", "no falsification attempted yet — "
                             "surviving nothing raises nothing")
    return ("RAISED", f"survived {len(attempts)} falsification "
                      f"attempt(s): {'; '.join(w for w, _ in attempts)}")
