# PORTED UNCHANGED from the Meridian pack (Milestone 12). Everything below the
# sentinel is byte-identical to the reference: both tools are pure dataclasses
# and arithmetic with no Apex-specific logic. Proven, not asserted - see
# tests/test_scenario_oracle_fidelity.py.
#
# The SYSTEM_MAP's three VETO areas - governance, sharia, determinism - are
# already exactly ARCH-06 s39's three non-compensable names, so wiring them to
# Apex needed no new area and no edit here. adaptive_apex/scenarios/apex_impact.py
# supplies Apex's real measures for them.
# ----- BEGIN VERBATIM PORT -----
"""
Comparison framework — testing one version against another, honestly.

FOUR PROBLEMS THIS SOLVES

1. A single recording is one moment, one regime, one asset class. Proving
   consistency there proves consistency there. Nowhere else.

2. Comparing two versions on different recordings compares nothing. Like for
   like means the same fixtures, in the same order, with the same seeds.

3. Identical results are ambiguous. Either the change did nothing, or the change
   never ran, or the effect is below what you can measure. Those are three very
   different situations and only one of them is good news.

4. A recording assumes the market did not notice you. That assumption holds at
   small size and fails at large size, and the harness should say which world it
   is testing rather than quietly assuming the friendly one.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Optional, Callable
from enum import Enum
import hashlib


# ============================================================ 4. counterparty

class Counterparty(str, Enum):
    """Who is on the other side, and whether the recording stays valid.

    A recorded market does not react. Replaying against it assumes your orders
    changed nothing. That assumption is the thing most likely to be false at the
    moment it matters most.
    """
    INDIFFERENT = "INDIFFERENT"
    # The market did not notice you. Recording stays valid exactly as taped.
    # True when position size is small against available depth. This is the
    # only mode where a raw recording is a fair test.

    REACTIVE = "REACTIVE"
    # Your orders moved the price. The recording must be adjusted by an impact
    # model as you trade through it. Still reproducible, provided the impact
    # model is deterministic — but you are now testing your impact model as
    # much as your strategy.

    ADVERSARIAL = "ADVERSARIAL"
    # Someone is trading against you: your order flow is visible and is being
    # anticipated. Worst plausible fills rather than recorded fills. Not a
    # prediction, a floor.

    UNKNOWN = "UNKNOWN"
    # Not established. Any result carries this and no conclusion may be drawn
    # about behaviour at size.


COUNTERPARTY_VALIDITY = {
    Counterparty.INDIFFERENT: (
        "Valid where position size stays below roughly 1% of typical volume in "
        "the instrument. Above that the recording flatters you."),
    Counterparty.REACTIVE: (
        "Requires a deterministic impact model. Results now depend on that "
        "model, so the model needs its own validation against realised fills."),
    Counterparty.ADVERSARIAL: (
        "A floor, not a forecast. If the strategy survives here it survives "
        "anywhere; if it only works under INDIFFERENT, say so explicitly."),
    Counterparty.UNKNOWN: (
        "No conclusion about behaviour at size may be drawn from this run."),
}


# ============================================================== 1. the matrix

@dataclass(frozen=True)
class Fixture:
    """One recording, tagged so you know what it does and does not cover."""
    fixture_id: str
    regime: str              # RISK_ON_TREND, HIGH_VOLATILITY_DISLOCATION, ...
    asset_class: str         # US_EQUITY, GULF_EQUITY, CRYPTO_MAJOR, ...
    period: str              # "2022-H1"
    counterparty: Counterparty
    n_decisions: int
    notes: str = ""

    @property
    def coverage_key(self) -> tuple:
        return (self.regime, self.asset_class, self.counterparty)


class FixtureMatrix:
    """The set of recordings, and what it fails to cover."""

    def __init__(self, fixtures: list):
        self.fixtures = list(fixtures)

    def coverage_gaps(self, regimes: set, classes: set) -> list:
        """What is NOT covered. Usually more useful than what is."""
        have = {(f.regime, f.asset_class) for f in self.fixtures}
        return sorted((r, c) for r in regimes for c in classes
                      if (r, c) not in have)

    def counterparty_gaps(self) -> list:
        """Regime/class pairs tested only against an indifferent market."""
        by_key = {}
        for f in self.fixtures:
            by_key.setdefault((f.regime, f.asset_class), set()).add(f.counterparty)
        return sorted(k for k, v in by_key.items()
                      if v == {Counterparty.INDIFFERENT})

    def summary(self) -> str:
        lines = [f"  {len(self.fixtures)} fixtures"]
        for f in self.fixtures:
            lines.append(f"    {f.fixture_id:<18}{f.regime:<28}{f.asset_class:<16}"
                         f"{f.counterparty.value}")
        return "\n".join(lines)


# ================================================= 2. like for like, and order

@dataclass
class VariantResult:
    variant: str
    fixture_id: str
    decision_digest: str
    paths_exercised: set = field(default_factory=set)
    decisions: list = field(default_factory=list)


class ComparisonError(Exception):
    """The comparison is not valid and no conclusion may be drawn."""


def assert_like_for_like(a: list, b: list) -> None:
    """Both variants must have run the same fixtures. Anything else is noise."""
    fa = [r.fixture_id for r in a]
    fb = [r.fixture_id for r in b]
    if set(fa) != set(fb):
        only_a = sorted(set(fa) - set(fb))
        only_b = sorted(set(fb) - set(fa))
        raise ComparisonError(
            f"fixtures differ — A only: {only_a}, B only: {only_b}. "
            "A difference between these runs cannot be attributed to the change.")
    if fa != fb:
        raise ComparisonError(
            "same fixtures, different order. Order can matter through any "
            "carried state, so run order is part of like-for-like.")


def sensitivity_order(fixtures: list, history: dict = None,
                      touches: Callable[[Fixture], bool] = None) -> list:
    """Which fixtures to run first.

    Highest impact first, then broaden. Three signals, in priority order:

      1. Does this fixture exercise the thing that changed? If not, it cannot
         detect the change and running it first wastes the run.
      2. Has this fixture historically discriminated between variants? A fixture
         that has never once shown a difference is unlikely to start.
      3. How many decisions does it contain? More decisions, more chance to
         diverge.

    Run the top few. No difference there and the rest are unlikely to show one —
    stop and say so. A difference there and you run everything, to characterise
    it rather than merely detect it.
    """
    history = history or {}

    def key(f: Fixture):
        exercises = 1 if (touches is None or touches(f)) else 0
        discrimination = history.get(f.fixture_id, 0.0)
        return (-exercises, -discrimination, -f.n_decisions)

    return sorted(fixtures, key=key)


# ================================================== 3. what an identical result means

class Verdict(str, Enum):
    DIFFERENT = "DIFFERENT"
    IDENTICAL_AND_EXERCISED = "IDENTICAL_AND_EXERCISED"
    IDENTICAL_NOT_EXERCISED = "IDENTICAL_NOT_EXERCISED"
    INVALID = "INVALID"


@dataclass
class Comparison:
    fixture_id: str
    verdict: Verdict
    first_divergence: Optional[int] = None
    detail: str = ""
    causal_inputs: list = field(default_factory=list)
    meaning: str = ""


def compare_variants(a: VariantResult, b: VariantResult,
                     changed_paths: set,
                     inputs_a: list = None, inputs_b: list = None) -> Comparison:
    """Compare one fixture across two variants, and say what the result means.

    An identical result is only evidence if the changed code actually ran.
    Otherwise you have tested nothing and been reassured by it.
    """
    if a.fixture_id != b.fixture_id:
        return Comparison(a.fixture_id, Verdict.INVALID,
                          detail="different fixtures", meaning="no conclusion")

    exercised = bool(changed_paths & (a.paths_exercised | b.paths_exercised))

    if a.decision_digest == b.decision_digest:
        if not exercised:
            return Comparison(
                a.fixture_id, Verdict.IDENTICAL_NOT_EXERCISED,
                detail=f"changed paths {sorted(changed_paths)} were never reached",
                meaning=("Identical because the change never ran. This fixture "
                         "proves nothing about the change. Either the fixture "
                         "does not reach that code, or the change did not take "
                         "effect — check which before drawing comfort from it."))
        return Comparison(
            a.fixture_id, Verdict.IDENTICAL_AND_EXERCISED,
            detail="changed paths executed, outputs identical",
            meaning=("The change ran and altered nothing here. Genuine evidence "
                     "of no effect in this regime — and a fair question about "
                     "why the change was made."))

    # they differ — locate and attribute
    idx = None
    for i, (da, db) in enumerate(zip(a.decisions, b.decisions)):
        if da != db:
            idx = i
            break
    if idx is None:
        idx = min(len(a.decisions), len(b.decisions))

    causal = []
    if inputs_a and inputs_b and idx < len(inputs_a) and idx < len(inputs_b):
        for j, (ia, ib) in enumerate(zip(inputs_a[idx], inputs_b[idx])):
            if ia != ib:
                causal.append({"position": j, "in_a": ia, "in_b": ib})

    return Comparison(
        a.fixture_id, Verdict.DIFFERENT, first_divergence=idx,
        detail=(f"first difference at decision {idx}: "
                f"{a.decisions[idx] if idx < len(a.decisions) else 'absent'} vs "
                f"{b.decisions[idx] if idx < len(b.decisions) else 'absent'}"),
        causal_inputs=causal,
        meaning=("The change altered behaviour here. Walk the listed inputs back "
                 "to establish why before deciding whether the new behaviour is "
                 "better — a difference is not an improvement."))


def campaign_report(comparisons: list) -> str:
    counts = {v: 0 for v in Verdict}
    for c in comparisons:
        counts[c.verdict] += 1
    out = ["  " + "-" * 68]
    out.append(f"  {counts[Verdict.DIFFERENT]:>3} fixtures behaved differently")
    out.append(f"  {counts[Verdict.IDENTICAL_AND_EXERCISED]:>3} identical, change did run "
               "— real evidence of no effect")
    out.append(f"  {counts[Verdict.IDENTICAL_NOT_EXERCISED]:>3} identical, change never ran "
               "— NOT evidence of anything")
    out.append(f"  {counts[Verdict.INVALID]:>3} invalid")
    out.append("")
    if counts[Verdict.IDENTICAL_NOT_EXERCISED]:
        out.append("  Fixtures where the change never ran are the ones to look at "
                   "first.")
        out.append("  A change you cannot reach is a change you have not tested.")
    if counts[Verdict.DIFFERENT] == 0 and counts[Verdict.IDENTICAL_AND_EXERCISED]:
        out.append("  No fixture showed a difference where the change actually ran.")
        out.append("  Either the change is genuinely neutral, or the suite does "
                   "not contain")
        out.append("  the conditions under which it matters. Say which, and if it "
                   "is the")
        out.append("  second, the gap is in the fixtures rather than the change.")
    return "\n".join(out)


# ============================================ the wisdom layer, made concrete

KNOWING_WHAT_YOU_DO_NOT_KNOW = {
    "detection power": (
        "Whether a test could have found the thing it was looking for. A "
        "negative result from a blind test is not a negative result."),
    "effective breadth": (
        "Whether ten positions are ten bets or one. Position count is knowledge; "
        "breadth is what to do with it."),
    "regime uncertainty reason": (
        "Not only that the system does not know, but why — because the remedy "
        "differs by cause."),
    "coverage of the changed path": (
        "Whether an identical result means no effect, or means the code never "
        "ran."),
    "counterparty mode": (
        "Whether a result holds at the size you intend to trade, or only at the "
        "size you tested."),
    "provisional markers": (
        "Which inputs are measured and which are placeholders, carried through "
        "to every figure derived from them."),
}
