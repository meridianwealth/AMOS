"""§46.2's effective-N floor against the register's own shape.

**Why this file exists.** Milestone 14's addendum 8 answered "what would move
the gate" with *"build the 91 absent surfaces"* — for both failing criteria,
the lower bound and effective N. Building the restart-recovery surface on
2026-08-06 raised the lower bound (0.5694 -> 0.5970) and **lowered effective N**
(29.81 -> 28.13), which that answer does not predict. This file is the
arithmetic that explains why, pinned so the claim in the ledger is checkable
rather than recalled.

The mechanism is not subtle once written down. `gate_scorer.effective_n` is
`nominal / (1 + (m-1)·ICC)` where `m` is the MEAN CLUSTER SIZE. Scoring more
scenarios inside families already scored raises `m` and — because a completed
family agrees with itself — raises ICC too. Both terms push DEFF up. Adding a
NEW family raises the family count instead, and that is what raised effective N
when J1 was built. **Effective N is bought with families, not with scenarios.**

The consequence is the part worth having a test for: at FULL coverage the
register has exactly 44 families of exactly 4, so `m` is pinned at 4.0 and
effective N can never exceed `176 / (1 + 3·ICC)` whatever else is built. That
puts a hard ICC ceiling on §46.2's floor, and this suite's ICC has moved away
from it at every measurement.

Nothing here argues the criterion is wrong. It records what satisfying it would
require, which is a governance question and is raised as an open item rather
than resolved. See also open item #50, which is a DIFFERENT objection — that
the ICC figure is unmeetable in substance on deterministic oracles. This one
takes the figure entirely at face value and is still binding.
"""

from __future__ import annotations

from collections import Counter

from adaptive_apex.scenarios.apex_harness import _ORACLES as ORACLES_M9
from adaptive_apex.scenarios.apex_harness_m11 import ORACLES as ORACLES_M11
from adaptive_apex.scenarios.gate_scorer import MIN_EFFECTIVE_N, effective_n


def _family_sizes() -> Counter:
    sizes: Counter = Counter()
    for sid in list(ORACLES_M9) + list(ORACLES_M11):
        sizes[sid.split("-")[0]] += 1
    return sizes


def test_the_register_is_44_families_of_exactly_4():
    """`m` at full coverage is not an estimate — it is a property of the
    register, and it is exactly 4 because every family has exactly 4
    scenarios. If a family is ever added or resized this test fails, and the
    ceiling below has to be recomputed rather than quietly inherited."""
    sizes = _family_sizes()
    assert len(sizes) == 44
    assert sum(sizes.values()) == 176
    assert set(sizes.values()) == {4}


def test_effective_n_at_full_coverage_is_capped_by_icc_alone():
    """With `m` pinned at 4, effective N is a function of ICC and nothing
    else. Coverage cannot buy past it: 176 is every scenario there is."""
    sizes = _family_sizes()
    nominal, m = sum(sizes.values()), sum(sizes.values()) / len(sizes)

    for icc, expected in ((0.0, 176.0), (0.4, 80.0), (0.6882, 57.43)):
        got, _deff = effective_n(nominal, m, icc)
        assert round(got, 2) == expected


def test_the_icc_ceiling_that_section_46_2_implies_is_0_40():
    """Solve `176 / (1 + 3·ICC) >= 80` for ICC. Derived from the register and
    the published floor, not asserted: if either moves, so does the answer."""
    sizes = _family_sizes()
    nominal, m = sum(sizes.values()), sum(sizes.values()) / len(sizes)

    ceiling = (nominal / MIN_EFFECTIVE_N - 1.0) / (m - 1.0)

    assert round(ceiling, 4) == 0.40
    at_ceiling, _ = effective_n(nominal, m, ceiling)
    assert round(at_ceiling, 6) == float(MIN_EFFECTIVE_N)


def test_the_measured_icc_trajectory_has_moved_away_from_that_ceiling():
    """Every measurement M14 has taken, in order, from `MILESTONE_LEDGER.md`.

    This is a record of observations, not a prediction. It is here because the
    ceiling above is only actionable alongside the direction of travel: an ICC
    of 0.6882 is not a near miss on 0.40, and it rose while real defects were
    being closed — a suite whose scenarios agree within their families carries
    less independent information than one that disagrees.
    """
    sizes = _family_sizes()
    nominal, m = sum(sizes.values()), sum(sizes.values()) / len(sizes)

    measured = (0.3780, 0.4987, 0.5870, 0.6002, 0.6179, 0.6882)
    assert list(measured) == sorted(measured), "the trajectory is monotone up"

    ceilings = [effective_n(nominal, m, icc)[0] for icc in measured]
    assert ceilings[0] > MIN_EFFECTIVE_N, (
        "the FIRST measurement was the only one from which full coverage could "
        "have reached the floor — 82.47 against 80, and it has fallen ever "
        "since")
    assert all(c < MIN_EFFECTIVE_N for c in ceilings[1:])
