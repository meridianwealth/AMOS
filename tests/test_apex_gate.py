"""Apex's gate under the amended §46.2 — open item #58, ratified 2026-08-07."""
import numpy as np
import pytest

from adaptive_apex.scenarios.apex_gate import (
    PORTED_EFFECTIVE_N_REASON, PORTED_FLOOR_REASON, REGISTER_FAMILY_SIZE,
    evaluate_apex_gate)
from adaptive_apex.scenarios.gate_review import MIN_EFFECTIVE_N, PLANNING_ICC
from adaptive_apex.scenarios.gate_scorer import evaluate_gate, score_scenario

SEED = 46


def _rows(spec):
    """spec: {family: [passed, ...]} -> scored results."""
    out = []
    for family, verdicts in spec.items():
        for i, passed in enumerate(verdicts, start=1):
            out.append(score_scenario([{
                "scenario_id": f"{family}-{i}",
                "family_id": family,
                "class1": False, "class2": False,
                "class3": not passed, "class4_fatal": False, "class5": False,
                "refusal_reason": None,
            }]))
    return out


def _suite(n_families=19, fails_in_first=0, n_scenarios=None):
    """Build a synthetic suite.

    `n_scenarios` added 2026-08-14: the post-ceremony register is NOT four per
    family (retirements leave short families), so a helper that can only build
    multiples of four cannot express it. Families are filled four-at-a-time and
    the last one is short, which is the shape a retirement actually produces.
    """
    if n_scenarios is not None:
        spec, remaining, f = {}, n_scenarios, 0
        while remaining > 0:
            take = min(4, remaining)
            spec[f"X{f}"] = [True] * take
            remaining -= take
            f += 1
        return _rows(spec)
    spec = {}
    for f in range(n_families):
        verdicts = [True] * 4
        if f == 0:
            for i in range(fails_in_first):
                verdicts[i] = False
        spec[f"X{f}"] = verdicts
    return _rows(spec)


P, F = True, False


# ------------------------------------------------------------ the substitution

def test_effective_n_is_computed_on_the_planning_basis():
    rows = _suite()
    g = evaluate_apex_gate(rows, rng=np.random.default_rng(SEED))
    assert g.icc == PLANNING_ICC
    assert round(g.design_effect, 4) == 2.20
    assert round(g.effective_n, 4) == round(len(rows) / 2.2, 4)


def test_the_full_register_clears_the_floor_with_margin():
    """RECOMPUTED 2026-08-14 under R-REG-2 — a ruled recomputation, not a
    criterion drifting.

    ~~44 families / 176 scenarios / effective == MIN_EFFECTIVE_N exactly~~

    The arithmetic, shown so the next reader sees a deliberate figure rather
    than an inherited one:

        register        180 scenarios in 46 families   (ARCH-06 §46.3, amended)
        design effect   2.2000                          (§46.2, unchanged)
        effective       180 / 2.2000 = 81.82
        floor           80                              (§46.2, UNCHANGED)
        margin          81.82 - 80 = 1.82

    **The floor did not move.** R-REG-2: it is a ratified adequacy criterion,
    independent of register size, and it does not track the register. What
    moved is the register, and therefore what the register YIELDS.

    The assertion changes from EXACT EQUALITY to CLEARANCE WITH MARGIN, and
    that is the substantive half of the recomputation: the old form pinned the
    register to the precise size that cleared the floor and nothing else, so
    any change at all broke it. Margin is the point — 1.36 of headroom against
    a future removal re-breaching the floor.

    Note `n_families=46` yields 184 under this helper's four-per-family
    construction, not 180; the register's post-ceremony families are not all
    of size four. The helper is therefore given the scenario count directly.
    """
    g = evaluate_apex_gate(_suite(n_scenarios=180),
                           rng=np.random.default_rng(SEED))
    assert g.nominal_n == 180
    assert round(g.effective_n, 2) == 81.82
    assert g.effective_n > float(MIN_EFFECTIVE_N)
    assert round(g.effective_n - float(MIN_EFFECTIVE_N), 2) == 1.82
    assert not any("effective N" in r for r in g.reasons)


def test_the_measured_icc_survives_as_a_diagnostic():
    """§46.2 v1.2 still requires the estimate to be reported. The amendment
    bars it from the criterion, not from the record."""
    rows = _suite(fails_in_first=2)
    g = evaluate_apex_gate(rows, rng=np.random.default_rng(SEED))
    base = evaluate_gate(rows, rng=np.random.default_rng(SEED))
    assert g.measured_icc == base.icc
    assert g.icc == PLANNING_ICC
    assert g.measured_icc != g.icc


def test_the_ported_figure_is_kept_so_the_change_is_auditable():
    rows = _suite(fails_in_first=2)
    g = evaluate_apex_gate(rows, rng=np.random.default_rng(SEED))
    base = evaluate_gate(rows, rng=np.random.default_rng(SEED))
    assert g.measured_basis_effective_n == base.effective_n
    assert g.effective_n != base.effective_n


# --------------------------------------------------- the reason substitution

def test_the_ported_effective_n_reason_still_matches_the_filter():
    """**The pin that stops the filter failing silently.**

    `evaluate_apex_gate` drops the port's own effective-N reason and appends
    its own. If the ported wording ever changes, this fails loudly rather than
    the gate quietly reporting the criterion twice, or not at all.
    """
    base = evaluate_gate(_suite(), rng=np.random.default_rng(SEED))
    matching = [r for r in base.reasons if PORTED_EFFECTIVE_N_REASON in r]
    assert len(matching) == 1, (
        f"expected exactly one ported effective-N reason, got {base.reasons}")


def test_the_effective_n_reason_appears_exactly_once():
    g = evaluate_apex_gate(_suite(), rng=np.random.default_rng(SEED))
    assert sum(1 for r in g.reasons if "effective N" in r) == 1
    assert any(f"planning ICC {PLANNING_ICC}" in r for r in g.reasons)


def test_other_ported_reasons_pass_through_untouched():
    """Since 2026-08-08 the floor reason passes through EXTENDED with its
    failing scenario IDs rather than dropped — which is what this assertion
    is actually about: the port's reason survives, it is not filtered out the
    way the effective-N reason is."""
    rows = _rows({"E2": [F, F, F, F], "F1": [P, P, P, P]})
    g = evaluate_apex_gate(rows, rng=np.random.default_rng(SEED))
    assert any("PER-SCENARIO FLOOR" in r for r in g.reasons)


def test_the_ported_floor_reason_still_matches_the_filter():
    """**The pin that stops the rewrite failing silently.**

    `evaluate_apex_gate` rewrites the port's per-scenario-floor reason to name
    the failing scenarios. If the ported wording ever changes, this fails
    loudly rather than the gate quietly going back to reporting a bare count —
    which is the H1 gap it was built to close.
    """
    base = evaluate_gate(_rows({"E2": [P, P, F, F]}),
                         rng=np.random.default_rng(SEED))
    matching = [r for r in base.reasons if PORTED_FLOOR_REASON in r]
    assert len(matching) == 1, (
        f"expected exactly one ported floor reason, got {base.reasons}")


def test_the_floor_reason_names_the_scenarios_not_just_a_count():
    """§46.5's floor is read out of reports more often than it is re-derived,
    and the port reports it as a count. On 2026-08-08 that count was the only
    durable trace of which scenarios failed."""
    g = evaluate_apex_gate(_rows({"E2": [P, P, F, F], "F1": [P, P, P, P]}),
                           rng=np.random.default_rng(SEED))
    floor = [r for r in g.reasons if PORTED_FLOOR_REASON in r]
    assert len(floor) == 1
    assert "E2-3" in floor[0] and "E2-4" in floor[0]
    assert "2 scenario(s)" in floor[0], "the count is kept, not replaced"


def test_a_class_one_breach_still_fails_the_gate():
    rows = [score_scenario([{
        "scenario_id": "E2-1", "family_id": "E2", "class1": True,
        "class2": False, "class3": False, "class4_fatal": False,
        "class5": False, "refusal_reason": None}])]
    g = evaluate_apex_gate(rows, rng=np.random.default_rng(SEED))
    assert g.class1_occurrences == 1
    assert any("CLASS-1 FATAL" in r for r in g.reasons)
    assert g.passed is False


# ------------------------------------------------------- the clustering review

def test_a_flagging_review_does_not_change_the_verdict():
    """The ruling: flags by default, and the gate verdict is unchanged."""
    rows = _rows({"E2": [F, F, F, F], **{f"X{i}": [P] * 4 for i in range(43)}})
    g = evaluate_apex_gate(rows, rng=np.random.default_rng(SEED))
    assert g.clustering_review.triggered is True
    assert g.clustering_review.blocking is False
    assert not any("CLUSTERING REVIEW BLOCKS" in r for r in g.reasons)


def test_a_blocking_review_adds_a_reason_and_fails_the_gate():
    rows = _rows({"E2": [F, F, F, F], **{f"X{i}": [P] * 4 for i in range(43)}})
    g = evaluate_apex_gate(rows, rng=np.random.default_rng(SEED),
                           dependencies={"M14": ["E2"]},
                           open_milestones=["M14"])
    assert g.clustering_review.blocking is True
    assert any("CLUSTERING REVIEW BLOCKS" in r for r in g.reasons)
    assert g.passed is False


def test_concentration_is_reported_on_every_run():
    g = evaluate_apex_gate(_rows({"E2": [P, P, F, F], "F1": [P] * 4}),
                           rng=np.random.default_rng(SEED))
    assert g.concentration == 2.0


# ------------------------------------------------ the property #58 exists for

def test_fixing_one_oracle_cannot_move_effective_n():
    """The defect the amendment removes, as a regression guard.

    On the measured basis the same 76 scenarios give 44.36 with two failures in
    one family and 76.00 with one. On this basis both give the same figure.
    """
    two = _suite(fails_in_first=2)
    one = _suite(fails_in_first=1)
    g2 = evaluate_apex_gate(two, rng=np.random.default_rng(SEED))
    g1 = evaluate_apex_gate(one, rng=np.random.default_rng(SEED))

    assert g2.effective_n == g1.effective_n
    # ...and the port would have disagreed, which is why this matters.
    assert g2.measured_basis_effective_n != g1.measured_basis_effective_n


def test_effective_n_is_insensitive_to_where_failures_sit():
    concentrated = _rows({"E2": [F, F, F, F],
                          **{f"X{i}": [P] * 4 for i in range(18)}})
    spread = _rows({f"X{i}": ([F] + [P] * 3) if i < 4 else [P] * 4
                    for i in range(19)})
    a = evaluate_apex_gate(concentrated, rng=np.random.default_rng(SEED))
    b = evaluate_apex_gate(spread, rng=np.random.default_rng(SEED))
    assert a.nominal_n == b.nominal_n
    assert a.effective_n == b.effective_n
    assert a.measured_basis_effective_n != b.measured_basis_effective_n


def test_the_register_family_size_is_four_and_not_the_scored_mean():
    """Using the scored subset's mean would let the design effect drift with
    harvest progress — the same defect one level down."""
    assert REGISTER_FAMILY_SIZE == 4.0
    ragged = _rows({"A": [P, P], "B": [P] * 4, "C": [P] * 4})
    g = evaluate_apex_gate(ragged, rng=np.random.default_rng(SEED))
    assert round(g.design_effect, 4) == 2.20
    assert round(g.effective_n, 4) == round(10 / 2.2, 4)


def test_the_ported_scorer_is_not_mutated_by_running_the_wrapper():
    rows = _suite(fails_in_first=2)
    before = evaluate_gate(rows, rng=np.random.default_rng(SEED))
    evaluate_apex_gate(rows, rng=np.random.default_rng(SEED))
    after = evaluate_gate(rows, rng=np.random.default_rng(SEED))
    assert before.effective_n == after.effective_n
    assert before.icc == after.icc
    assert before.reasons == after.reasons
