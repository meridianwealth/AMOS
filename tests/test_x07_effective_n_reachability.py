r"""`X07 GOV-Q1` — is §46.2's effective-N floor reachable at all, and is it needed?

X07 sat open on *"an architecture ruling (S51 route)"*, reading:

    "Is the effective-N floor reachable at all? Four rows say no — it swings
     3.3x at constant coverage, in the wrong direction."

**Both halves were measured on 2026-10-06, and the row is wrong about the
first and right about the second — which was already ruled and built.**

* **The swing is real and is REPRODUCED here**: holding coverage at 147
  scenarios and moving only which verdicts fail, the measured basis ranges
  50.72 .. 147.00, and four failures spread one-per-family report a HIGHER
  effective N (147.00) than four concentrated in one family (50.72). More
  failures, more apparent evidence.
* **It does not reach the criterion, and has not since 2026-08-07.** Open
  item #58 was ruled that day and `adaptive_apex/scenarios/gate_review.py`
  shipped: the criterion runs on a fixed `PLANNING_ICC`, making effective N a
  pure function of coverage, and the measured figure is carried beside it as
  `measured_icc` / `measured_basis_effective_n`, governing nothing.
* **So the floor IS reachable** — at 176 nominal scenarios in 44 families of
  4, which is §46.2 v1.3's own registered sizing target, where it reads
  exactly 80.0. The live suite holds 147. **The gap is 29 scenarios of
  coverage, which is not a governance question at all.**

X07's blocker was therefore stale: the ruling it waited for was taken
fourteen months of ledger ago. What this file pins is the evidence of that,
plus three findings the investigation produced that nothing else held.

WHY A BREAK TEST WAS RUN FIRST, AND WHAT IT REFUTED
====================================================
The proposal going in was that **the effective-N floor is redundant** — that
the cluster bootstrap over families, already live in the same gate, refuses
everything the floor would refuse, so the floor could be dropped. It was
registered through `adaptive_apex/research/breaktest_record.py` as
`X07-EFFN`, claim type DEFECT, BEFORE the test ran (ARCH-06 §25), and the
test refuted it: over 3,873 generated suites, **478 were refused by the
effective-N floor and not by the bootstrap.**

`test_the_floor_and_the_bootstrap_are_not_substitutes` carries the
counterexample in its cleanest deterministic form, and it is worth stating in
one line because it settles the question permanently: **a suite of 44
scenarios in which EVERYTHING passes has a bootstrap lower bound of 1.0000
and an effective N of 44.** The bootstrap bounds what the evidence says; the
floor bounds how much of it there is. No amount of passing makes a small
suite a large one, so the two criteria are not substitutes and the floor is
load-bearing.

WHAT THIS FILE DELIBERATELY DOES NOT PIN
=========================================
* **Not the planning basis itself.** `tests/test_apex_gate.py` already pins
  that the criterion uses `PLANNING_ICC`, that it is insensitive to where
  failures sit, and that fixing an oracle cannot move it; and
  `tests/test_gate_effective_n_ceiling.py` pins the ICC at which the floor is
  exactly met at the registered size. Nothing here restates them.
* **Not the two-`m` inconsistency as a defect to fix.** `estimate_icc`
  computes its `m` over families with more than one member (3.5122 live)
  while `effective_n` is called with the mean over all families including
  singletons (3.3409). It is recorded in `estimate_icc`'s own docstring and
  pinned below as a CONDITION, not corrected: it moves
  `measured_basis_effective_n` by 2.4% and the criterion by nothing, and
  changing a published figure for no decision benefit is not a fix.
* **Not a replacement statistic.** Both obvious candidates were tried and
  shown wrong — unifying `m` leaves the whole swing in place, and eigenvalue
  Meff returns the family count regardless of the verdicts here, because each
  scenario sits in exactly one family so the indicator matrix is orthogonal
  by construction. Grade A and arguing the other way, arXiv 1612.04535 holds
  that *"none of these methods use the concept of FWER in the derivation of
  Meff, and there is no mathematical justification that FWER is controlled"*,
  which refutes Meff as a principled replacement in general and not only
  here.

ONE PIN RETIRES DELIBERATELY
=============================
`test_the_live_suite_is_short_of_the_registered_size` asserts the live gap
exists. **When coverage reaches 176 it will fail, and that failure is the
suite reporting the milestone rather than a regression** — the docstring on
that test says what to do.
"""

from __future__ import annotations

import ast
import collections
import io
import re

import numpy as np
import pytest

from adaptive_apex.scenarios.apex_gate import evaluate_apex_gate
from adaptive_apex.scenarios.gate_review import MIN_EFFECTIVE_N, PLANNING_ICC
from adaptive_apex.scenarios.gate_scorer import (
    cluster_bootstrap_lower_bound,
    effective_n,
    estimate_icc,
    LOWER_BOUND_FLOOR,
    score_scenario,
)
from scripts.m14_gate_score import SEED, scenario_results

#: §46.2 v1.3's registered sizing target, quoted in `gate_review.PLANNING_ICC`:
#: *"176 nominal scenarios in 44 families of 4, sized to hold 80 effective at
#: ICC 0.40"*. Primary source cited; not chosen here and not measured here.
REGISTERED_NOMINAL = 176
REGISTERED_FAMILIES = 44
REGISTERED_FAMILY_SIZE = 4.0


@pytest.fixture(scope="module")
def live():
    results, _outcomes = scenario_results()
    return results


@pytest.fixture(scope="module")
def live_gate(live):
    return evaluate_apex_gate(live, rng=np.random.default_rng(SEED))


# --------------------------------------------------- the floor IS reachable

def test_the_floor_is_reachable_exactly_at_the_registered_size():
    """At 176 in families of 4, the planning criterion reads exactly 80.0.

    This is X07's question answered, and the answer is a property rather than
    a measurement: the floor and the register's own sizing target are ONE
    decision, met with zero headroom. If either moves without the other, the
    gate becomes unreachable (floor up, size flat) or vacuous (size up, floor
    flat), so this asserts the equality rather than an inequality.
    """
    at_target, deff = effective_n(
        REGISTERED_NOMINAL, REGISTERED_FAMILY_SIZE, PLANNING_ICC)
    assert round(deff, 4) == 2.2000, (
        "the planning DEFF is 1 + (4-1)*0.40; if this moved, PLANNING_ICC or "
        f"the registered family size moved, got {deff}")
    assert round(at_target, 4) == float(MIN_EFFECTIVE_N), (
        f"the floor is met EXACTLY at the registered size, got {at_target} "
        f"against a floor of {MIN_EFFECTIVE_N}")

    # One scenario short is one scenario short. No rounding slack.
    one_short, _ = effective_n(
        REGISTERED_NOMINAL - 1, REGISTERED_FAMILY_SIZE, PLANNING_ICC)
    assert one_short < float(MIN_EFFECTIVE_N)


def test_the_criterion_is_reachable_only_by_coverage(live_gate):
    """effective N == nominal / 2.2, so the ONLY route to the floor is scenarios.

    Asserted relationally so it survives the suite growing: the point is that
    the quantity is a pure function of `nominal_n`, not what it equals today.
    """
    expected = live_gate.nominal_n / (
        1.0 + (REGISTERED_FAMILY_SIZE - 1.0) * PLANNING_ICC)
    assert round(live_gate.effective_n, 6) == round(expected, 6)
    assert live_gate.icc == PLANNING_ICC


def test_the_live_suite_is_short_of_the_registered_size(live_gate):
    """147 of 176. **RETIRE THIS DELIBERATELY when coverage lands.**

    When the suite reaches 176 scenarios this test fails, and the failure is
    the gate reporting that §46.2's floor is now met — not a regression.
    Replace it then with the inverse assertion (the reason no longer fires)
    and record the date; do not relax the bound to keep it green, which would
    turn the one criterion that measures sufficiency of evidence into a
    criterion that measures nothing.
    """
    assert live_gate.nominal_n < REGISTERED_NOMINAL, (
        "coverage has reached the registered size — read this test's "
        "docstring and retire it on purpose")
    assert live_gate.effective_n < float(MIN_EFFECTIVE_N)
    reasons = [r for r in live_gate.reasons if "effective N" in r]
    assert len(reasons) == 1, live_gate.reasons
    assert "planning ICC" in reasons[0], (
        "the reason must name the basis it was computed on, or a reader "
        f"takes it for the measured figure: {reasons[0]!r}")


# ------------------------------------- the floor is NOT redundant (REFUTED)

def _whole_families(n_families: int, size: int, n_failing: int):
    """`n_families` families of `size`, the first `n_failing` failing WHOLLY."""
    return {i: ([0.0] * size if i < n_failing else [1.0] * size)
            for i in range(n_families)}


def test_the_floor_and_the_bootstrap_are_not_substitutes():
    """A 44-scenario suite where EVERYTHING passes: bound 1.0000, effective N 44.

    The refutation of this session's own proposal, in its sharpest form. The
    bootstrap cannot refuse a suite in which nothing failed — its lower bound
    is exactly 1.0 — while the effective-N floor refuses it, correctly,
    because 44 scenarios in 11 families are not 80 independent observations.
    **The two criteria measure different things: one bounds what the evidence
    SAYS, the other bounds how much of it THERE IS.**

    Dropping the floor on the grounds that the bootstrap covers it would
    therefore admit an arbitrarily small suite on a perfect pass rate, which
    is the failure mode §46.2 exists to prevent.
    """
    suite = _whole_families(11, 4, 0)
    nominal = sum(len(v) for v in suite.values())
    assert nominal == 44

    lower = cluster_bootstrap_lower_bound(suite, rng=np.random.default_rng(SEED))
    assert lower == 1.0, (
        "a suite with no failures must have a lower bound of 1.0; if this "
        f"moved the bootstrap changed, got {lower}")
    assert lower >= LOWER_BOUND_FLOOR

    eff, _deff = effective_n(nominal, 4.0, estimate_icc(suite))
    assert eff == 44.0
    assert eff < float(MIN_EFFECTIVE_N), (
        "the floor must refuse this suite; if it does not, the floor has "
        "stopped measuring sufficiency of evidence")


def test_at_the_registered_size_one_whole_family_failure_collapses_the_measured_basis():
    """176 scenarios, one family fails: measured effN 44, planning effN 80.

    Why the criterion cannot be the measured figure, shown at the registered
    size rather than on a toy. One whole family failing out of 44 drives the
    ANOVA ICC to exactly 1.0, the DEFF to `m`, and effective N to the family
    count — a 45% collapse caused by WHERE one failure sits, at full
    coverage. The planning basis reads 80.0 through the same event.
    """
    suite = _whole_families(REGISTERED_FAMILIES, 4, 1)
    nominal = sum(len(v) for v in suite.values())
    assert nominal == REGISTERED_NOMINAL

    icc = estimate_icc(suite)
    assert icc == 1.0, f"a whole family failing reads ICC 1.0, got {icc}"
    measured, _ = effective_n(nominal, 4.0, icc)
    assert measured == float(REGISTERED_FAMILIES)

    planning, _ = effective_n(nominal, REGISTERED_FAMILY_SIZE, PLANNING_ICC)
    assert round(planning, 4) == float(MIN_EFFECTIVE_N)
    assert measured < planning, (
        "the measured basis is the one that moves; the criterion must not be "
        "taken from it")


def test_the_measured_basis_can_clear_the_floor_while_the_criterion_does_not(live_gate):
    """Live, the two bases DISAGREE ON THE VERDICT — 97.75 against 66.82.

    The reason reading the measured figure as the criterion is not a cosmetic
    error: today it inverts the gate's answer on §46.2. Pinned so that a
    future change which quietly swaps the basis is caught by a verdict
    flipping rather than by a number moving.
    """
    assert live_gate.measured_basis_effective_n > float(MIN_EFFECTIVE_N)
    assert live_gate.effective_n < float(MIN_EFFECTIVE_N)
    assert live_gate.measured_icc != live_gate.icc


# --------------------------------- the condition that voids the rate basis

def test_every_live_scenario_reaches_the_scorer_at_one_run(live):
    """`n_runs == 1` everywhere, so a scenario RATE is exactly 0.0 or 1.0.

    The fact that struck a paragraph of `estimate_icc`'s docstring on
    2026-10-06. It claimed §46.2 v1.3's protection — *"pass scenario RATES,
    not binary verdicts"* — as a live safeguard, and there is nothing for
    thresholding to discard when every rate is already binary. True for a
    second independent reason (open item #50, ratified 2026-08-07: every
    oracle is deterministic), which is why it is pinned on the run count
    rather than on determinism: the run count is the one a caller could
    change.
    """
    assert live, "no live scenarios"
    assert {r.n_runs for r in live} == {1}
    assert {r.rate for r in live} <= {0.0, 1.0}


def test_the_false_claim_stays_in_the_port_and_is_corrected_OUTSIDE_it():
    """`gate_scorer.py` is a PORT. Its false paragraph may not be edited.

    **This test replaces one that asserted the opposite, and the replacement
    is the finding.** On 2026-10-06 this session struck that paragraph in
    place — 39 inserted lines in `estimate_icc`'s docstring — and broke three
    passing tests in `tests/test_scenario_oracle_fidelity.py`, whose own
    docstring states the reason: the ported body is byte-identical to the
    Meridian reference, and the pin exists to catch *"someone 'fixing' an
    oracle to make a scenario pass"*. `scripts/m14_gate_score.py` says it too,
    in a comment this session had already read: *"The port itself is
    untouched — it is pinned byte-for-byte."* The edit was reverted.

    So the paragraph is WRONG and must STAY wrong where it sits, because
    correcting a port in place destroys the only thing that makes the oracle
    trustworthy. What that costs is real and is the reason this test exists
    rather than silence: **a reader of `estimate_icc` alone is told a
    protection operates which cannot.** The cost is paid by the correction
    being findable in the places that MAY carry it, which is what is pinned
    here:

      * `gate_review.py`'s docstring, which has recorded the same condition
        since 2026-08-07 and names it as open item #50's defect — and which
        is NOT a port, so it is the right home;
      * this file's own module docstring and `test_every_live_scenario_
        reaches_the_scorer_at_one_run`, which measure it;
      * `research/R-X07-effective-n.md` §6, and ledger addendum 608.

    If the port is ever re-derived from a corrected reference, this test
    fails and should be retired WITH that re-port, never before it.
    """
    doc = estimate_icc.__doc__ or ""
    assert "pass scenario RATES, not binary verdicts" in doc, (
        "the ported paragraph has changed — either someone edited the port "
        "(see tests/test_scenario_oracle_fidelity.py) or the reference was "
        "re-derived; this test retires with a re-port, not with an edit")
    assert "~~" not in doc and "STRUCK" not in doc, (
        "a strike has been applied inside the ported body; the port may not "
        "be annotated, and tests/test_scenario_oracle_fidelity.py will also "
        "be red")

    # The correction must exist OUTSIDE the port, or the false claim is the
    # only statement a reader can find.
    from adaptive_apex.scenarios import gate_review
    gr = gate_review.__doc__ or ""
    assert "two-valued function" in gr and "#50" in gr, (
        "gate_review's docstring is the one non-ported home of this "
        "correction; without it the port's false claim stands uncontested")


def test_estimate_icc_is_a_whole_family_failure_detector_not_a_clustering_measure():
    """0.0 when failures are spread, 1.0 when whole families fail.

    `gate_review`'s docstring has asserted this since 2026-08-07; nothing
    pinned it, so the claim rested on prose. It is the reason the measured
    figure is descriptive: a statistic with two reachable values cannot
    express a degree of clustering.
    """
    spread = {i: ([0.0] + [1.0] * 3 if i < 8 else [1.0] * 4) for i in range(44)}
    assert estimate_icc(spread) == 0.0

    for n_failing in (1, 2, 4):
        whole = _whole_families(44, 4, n_failing)
        assert estimate_icc(whole) == 1.0, n_failing


def test_the_two_m_values_are_recorded_as_a_condition_not_corrected(live):
    """`estimate_icc`'s `m` is 3.5122; `effective_n` is called with 3.3409.

    Pinned as the CONDITION it is. Recorded rather than fixed because it
    moves `measured_basis_effective_n` by 2.4% and the criterion by nothing —
    and because a test that merely re-derived the shipped arithmetic would
    not have found it. If the two are ever unified, this test fails and
    should be retired with the change, not before it.
    """
    sizes = collections.Counter(r.family_id for r in live)
    m_all = float(np.mean(list(sizes.values())))
    m_icc = float(np.mean([v for v in sizes.values() if v > 1]))
    assert m_icc != m_all, (
        "the two m values have converged — either singleton families are "
        "gone or the code was unified; retire this test with that change")

    rates = collections.defaultdict(list)
    for r in live:
        rates[r.family_id].append(r.rate)
    icc = estimate_icc(rates)
    at_all, _ = effective_n(len(live), m_all, icc)
    at_icc, _ = effective_n(len(live), m_icc, icc)
    assert at_icc < at_all, "the ICC's own m is the larger, so it is stricter"
    assert abs(at_all - at_icc) / at_all < 0.05, (
        "the gap has grown past 5% of the figure, at which point it is no "
        f"longer a recorded condition: {at_all:.2f} against {at_icc:.2f}")


# -------------------------------- X07's cited evidence cannot go stale again

def test_the_sensitivity_script_derives_every_figure_in_its_conclusion():
    """`icc_sensitivity.py`'s conclusion is computed, not written.

    **This is the defect that cost X07 its premise.** The script's printed
    conclusion was a hardcoded string — *"every row above is below it"*,
    *"these 76 scenarios"*, *"44 vs 76"* — and by 2026-10-06 all three
    clauses were false beside live numbers that contradicted them: the set
    had grown to 147 and six of seven arrangements cleared the floor. X07 was
    composed from that sentence rather than from the output above it.

    Walked on the AST rather than on the source text, because a string search
    cannot tell a literal inside printed prose from one inside a format spec
    or a commented strike.
    """
    src = io.open("scripts/icc_sensitivity.py", encoding="utf-8").read()
    tree = ast.parse(src)

    # The module docstring must KEEP the history — that is the record.
    module_doc = ast.get_docstring(tree) or ""
    assert "76" in module_doc and "147" in module_doc, (
        "the docstring records what the conclusion used to assert and what it "
        "had drifted to; without both there is no evidence of the drift")

    main = next(n for n in tree.body
                if isinstance(n, ast.FunctionDef) and n.name == "main")

    # Find the conclusion: every print() after the derivation marker.
    marker = "# Every figure here is DERIVED"
    assert marker in src, "the derivation marker is gone"
    marker_line = src[:src.index(marker)].count("\n") + 1
    tail_prints = [n for n in ast.walk(main)
                   if isinstance(n, ast.Call)
                   and isinstance(n.func, ast.Name) and n.func.id == "print"
                   and n.lineno > marker_line]
    assert len(tail_prints) >= 5, f"only {len(tail_prints)} conclusion prints"

    # Every count in the conclusion must arrive by interpolation. A bare
    # 2-or-3-digit run inside a printed string is the drift mechanism;
    # format specs (">12.2f", "<40") and dates are not counts, so the check
    # is on the string's own text with specs excluded.
    offenders = []
    for call in tail_prints:
        for node in ast.walk(call):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                text = node.value
                if re.fullmatch(r"[<>^]?\d+(\.\d+f)?", text):
                    continue                      # a format spec, not prose
                for hit in re.finditer(r"\d{2,}", text):
                    if hit.group(0) in {"58", "2026", "08", "07"}:
                        continue                  # the item number and its date
                    offenders.append((hit.group(0), text))
    assert not offenders, (
        "a count is hardcoded in the conclusion again, which is exactly how "
        f"the previous one went false: {offenders}")

    # And the sentence whose ABSENCE made the script misleading.
    assert "PLANNING_ICC" in src, (
        "the script reports the measured basis; without naming the planning "
        "basis as the live criterion a reader concludes the gate swings")


def test_the_sensitivity_scripts_printed_numbers_match_the_live_gate(capsys):
    """Run it and check the arithmetic, rather than checking its prose.

    The behavioural pin behind the AST one: if the conclusion is genuinely
    derived, the criterion figure it prints equals the live gate's, to the
    digit. A text check alone would pass a conclusion that interpolated the
    wrong variable.
    """
    import scripts.icc_sensitivity as sens

    assert sens.main() == 0
    out = capsys.readouterr().out

    nominal = int(re.search(r"nominal coverage across all rows : \[(\d+)\]",
                            out).group(1))
    deff = 1.0 + (sens.MEAN_FAMILY_SIZE - 1.0) * PLANNING_ICC
    expected = nominal / deff
    printed = float(re.search(r"the criterion reads \d+/[\d.]+ = ([\d.]+)",
                              out).group(1))
    assert round(printed, 2) == round(expected, 2), (
        f"the script prints {printed} where the criterion is {expected:.2f}")
    assert sens.EFFECTIVE_N_FLOOR == MIN_EFFECTIVE_N, (
        "the script must read the floor from its one owner, never restate it")

    cleared, total = (int(x) for x in re.search(
        r"floor is \d+; (\d+) of (\d+) arrangements clear it", out).groups())
    assert 0 <= cleared <= total
    assert "every row above is below it" not in out, (
        "the struck hardcoded verdict is back in the output")
