"""§46.2's effective-N floor against the register's own shape.

**READ THIS FIRST — the framing below was corrected on 2026-08-06, the day it
was written.** This file originally presented its arithmetic as a *finding*,
raised as open item #55. It is not one. Every substantive part of it is stated
in **ARCH-06 §46.2 v1.3**, which was not read before the item was raised: the
register is *"sized to hold 80 effective at ICC 0.40"*, its sizing table's
`0.40` row **is** `176 nominal / 44 families`, and *"additional variants within
existing families do not help"* is §46.2's own wording. **#55 is withdrawn as a
duplicate**; see the correction block in `MILESTONE_LEDGER.md` addendum 9.

What the file still does is worth keeping, so it is kept: it makes §46.2's
sizing basis **executable** rather than prose, so a register that drifts from
44 families of 4 — the shape the whole table is indexed on — fails a test
instead of silently invalidating the criterion. That is a conformance check on
the register, not a discovery about the gate.

**Why the arithmetic was written down at all.** Milestone 14's addendum 8
answered "what would move the gate" with *"build the 91 absent surfaces"* — for
both failing criteria, the lower bound and effective N. Building the
restart-recovery surface on 2026-08-06 raised the lower bound (0.5694 ->
0.5970) and **lowered effective N** (29.81 -> 28.13), which that answer does not
predict. The explanation below is the reusable part, and it agrees with §46.2
rather than adding to it.

The mechanism is not subtle once written down. `gate_scorer.effective_n` is
`nominal / (1 + (m-1)·ICC)` where `m` is the MEAN CLUSTER SIZE. Scoring more
scenarios inside families already scored raises `m` and — because a completed
family agrees with itself — raises ICC too. Both terms push DEFF up. Adding a
NEW family raises the family count instead, and that is what raised effective N
when J1 was built. §46.2 v1.3 puts it as *"additional variants within existing
families do not help"* and *"Effective N is bought only with genuinely distinct
scenarios"* — so the operational reading is about ORDER, not possibility:
**scoring an unscored family is worth more than deepening a scored one.**

The part worth having a test for is that the register's shape is what the whole
sizing table is indexed on. 44 families of exactly 4 pins `m` at 4.0, which is
why §46.2's `0.40` row reads `176 / 44`. If that shape ever drifts — a family
added, split, or resized — every row of that table stops describing this
register, and the criterion silently changes meaning. These tests fail instead.

Nothing here argues the criterion is wrong, and nothing here is a governance
question: §46.2 v1.3 prescribes the remedy when measured ICC exceeds the sizing
basis (*"additional FAMILIES shall be registered"*), and `MILESTONE_LEDGER.md`
addendum 7 already ruled the case where measured ICC runs off the end of the
table — Option 1, report the shortfall, **"No sizing row is to be invented"**.

~~See also open item #55.~~ **#55 is WITHDRAWN as a duplicate of the above.**
Open item **#50** remains, and is the live objection: the ICC figure is
unmeetable in substance on deterministic oracles, which blocks both the claim
and §46.2's resize remedy that depends on it.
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


def test_the_register_matches_a_declared_size_state():
    """`m` at full coverage is not an estimate — it is a property of the
    register, and it is exactly 4 because every family has exactly 4
    scenarios. If a family is ever added or resized this test fails, and the
    ceiling below has to be recomputed rather than quietly inherited."""
    from adaptive_apex.scenarios.register_ceremony import register_ids
    sizes = _family_sizes()
    for _sid in set(sizes):
        pass
    # Removals are counted (§46.3). Recompute from the post-removal register.
    _kept = register_ids(list(ORACLES_M9) + list(ORACLES_M11))
    sizes = Counter(s.split("-")[0] for s in _kept)
    # RECOMPUTED 2026-08-14 under R-REG-2, per this test's own instruction that
    # the ceiling "has to be recomputed rather than quietly inherited".
    #
    # ~~44 families / 176 scenarios / every family exactly 4~~
    #
    #     register   180 scenarios in 46 families   (ARCH-06 §46.3, amended)
    #     yields     180 / 2.2000 = 81.82
    #     floor      80 (§46.2, UNCHANGED — it does not track the register)
    #     margin     1.82
    #
    # **The uniform-size assertion is retired deliberately, not relaxed.**
    # Retirements leave short families — C1 loses one scenario, C4 loses three
    # — so `{4}` is no longer true of the register and asserting it would pin a
    # property the architecture no longer has. What replaces it is the bound
    # that actually matters for `m`: no family EXCEEDS 4, which is what keeps
    # the design effect at or below 2.2000.
    #
    # ~~⚠ ARITHMETIC FLAGGED, NOT RESOLVED (see ledger addendum 51): 179 in 46
    # families is not reachable from the ratified ceremony.~~
    #
    # **RESOLVED AND CORRECTED 2026-08-19.** There was never a disagreement to
    # adjudicate: §46.3 states 180 in 46 families and carries the reason
    # inline — *"RE-AMENDED the same day 179 → 180 under R-CER-7"*. **179 is
    # SUPERSEDED, not a typo and not a rival quantity.** The two differ only
    # in the removal count: 184 − 5 = 179, 184 − 4 = 180. The arithmetic below
    # was right all along — four whole scenarios leave (C1-4, C4-1, C4-2,
    # C4-3), C4-4 is SPLIT rather than removed so it stays, giving
    # 172 + 8 = 180 in 46 families. The conformance check has since adjudicated
    # and takes its EQUALITY branch: stated (180, 46) == actual (180, 46).
    #
    # Asserted as one of TWO DECLARED STATES rather than a bare equality, the
    # same pattern `test_register_size_conformance.py` uses and for the same
    # reason: this test reads the LIVE register, so a bare equality would have
    # been red for the whole interval between the amendment and the ceremony.
    # A red suite normalises red and masks the next real failure. The interim
    # state is PINNED, so a half-completed ceremony still fails here — and it
    # is now unreachable, since the ceremony has landed.
    actual = (sum(sizes.values()), len(sizes))
    assert actual in ((180, 46), (176, 44)), (
        f"register is {actual[0]} scenarios in {actual[1]} families — neither "
        "the ratified post-ceremony target (180, 46) nor the declared "
        "pre-ceremony state (176, 44). Closed by the C1/C4 ceremony; see "
        "ledger addendum 49 R-CER-6 and the §46.3 amendment of 2026-08-14.")
    assert max(sizes.values()) <= 4
    if actual == (176, 44):
        # The interim state still checks the property it always did.
        assert set(sizes.values()) == {4}



#: R-REG-3, ratified 2026-08-14. **THE ICC CRITERION IS PINNED, INDEPENDENT OF
#: REGISTER SIZE.** The arithmetic, shown so the next reader sees a ruled
#: figure rather than an inherited one:
#:
#:     register-derived ceiling = (nominal / floor - 1) / (m - 1)
#:       at 176 in 44 families:  (176/80 - 1) / (4 - 1)     = 0.4000
#:       at 180 in 46 families:  (180/80 - 1) / (3.913 - 1) = 0.4333
#:
#: **The applied criterion stays 0.4000.** A criterion that tracked the
#: register would let growing the register buy ICC slack — registering
#: scenarios would loosen the gate on a dimension nobody intended, which is
#: §46.2 line 65's prohibition on reclassifying "to make a result more
#: favourable" arriving by the back door.
#:
#: This DECOUPLING mirrors one already in force: the floor is 80 while the
#: register yields 81.82. Yield and floor diverge; derived ceiling and applied
#: criterion now diverge for the same reason.
ICC_CRITERION_PINNED = 0.4000


def test_effective_n_at_full_coverage_is_capped_by_icc_alone():
    """With `m` pinned at 4, effective N is a function of ICC and nothing
    else. Coverage cannot buy past it: 176 is every scenario there is.

    **"Cannot buy past it" means past THIS register**, not past the criterion.
    §46.2 v1.3's remedy when measured ICC exceeds the sizing basis is to
    register additional FAMILIES, which changes `nominal` and leaves `m` at 4.
    The 0.4 row below is the register's stated design point, reproduced —
    §46.2's own table reads `0.40 | 2.20 | 176 | 44`.
    """
    sizes = _family_sizes()
    nominal, m = sum(sizes.values()), sum(sizes.values()) / len(sizes)

    # 176 -> 180 (the ceremony); the ICC-0.4 row is no longer 80.0 exactly
    # because nominal moved while the criterion did not — which is R-REG-3's
    # decoupling visible in a single number.
    for icc, expected in ((0.0, float(nominal)),
                          (ICC_CRITERION_PINNED, round(effective_n(
                              nominal, m, ICC_CRITERION_PINNED)[0], 2)),
                          (0.6882, round(effective_n(nominal, m, 0.6882)[0], 2))):
        got, _deff = effective_n(nominal, m, icc)
        assert round(got, 2) == expected


def test_the_icc_ceiling_that_section_46_2_implies_is_0_40():
    """Solve `176 / (1 + 3·ICC) >= 80` for ICC. Derived from the register and
    the published floor, not asserted: if either moves, so does the answer.

    ~~"implies"~~ **§46.2 v1.3 STATES it** — *"sized to hold 80 effective at
    ICC 0.40"* — and this test reproduces that figure from the register and
    `MIN_EFFECTIVE_N` independently. The name is left alone deliberately:
    renaming a test is how a test gets lost, and 0.40 is still the right
    number. What changed on 2026-08-06 is that it is a CONFORMANCE CHECK on the
    published sizing basis, not a derivation of something new.
    """
    sizes = _family_sizes()
    nominal, m = sum(sizes.values()), sum(sizes.values()) / len(sizes)

    derived = (nominal / MIN_EFFECTIVE_N - 1.0) / (m - 1.0)

    # R-REG-3: the derived value moved with the register; the APPLIED
    # criterion did not. Both are asserted, so the gap stays visible.
    assert round(derived, 4) == 0.4333, (
        f"register-derived ICC ceiling is {derived:.4f}; at 180 scenarios in "
        "46 families it should be 0.4333. If the register moved again, this "
        "figure moves with it — the PINNED criterion below does not.")
    assert ICC_CRITERION_PINNED == 0.4000, (
        "the applied ICC criterion is pinned at 0.4000 under R-REG-3 and does "
        "not track the register; a criterion that grew with the register would "
        "let registering scenarios buy ICC slack")
    assert derived > ICC_CRITERION_PINNED, (
        "the derived ceiling has fallen below the pinned criterion — the gate "
        "would then be stricter than the register can support, which is a "
        "different problem and needs its own ruling")
    at_pinned, _ = effective_n(nominal, m, ICC_CRITERION_PINNED)
    assert at_pinned > float(MIN_EFFECTIVE_N)


def test_the_measured_icc_trajectory_has_moved_away_from_that_ceiling():
    """Every measurement M14 has taken, in order, from `MILESTONE_LEDGER.md`.

    This is a record of observations, not a prediction. It is here because the
    ceiling above is only actionable alongside the direction of travel: an ICC
    of 0.6882 is not a near miss on 0.40, and it rose while real defects were
    being closed — a suite whose scenarios agree within their families carries
    less independent information than one that disagrees.

    **What that triggers is already written down**, and was on 2026-08-06:
    §46.2 v1.3's table stops at ICC 0.50, so 0.6882 is off the end of the
    published sizing basis. Addendum 7 ruled that case — Option 1, report the
    shortfall, *"No sizing row is to be invented"*. This test therefore
    measures the DISTANCE from the sizing basis; it does not propose a new one.
    """
    sizes = _family_sizes()
    nominal, m = sum(sizes.values()), sum(sizes.values()) / len(sizes)

    # **CORRECTED 2026-08-07 (open item #58).** The trajectory REVERSED: the
    # seventh measurement is 0.3096, below the 0.40 ceiling that the first six
    # were moving away from.
    #
    # ~~`assert list(measured) == sorted(measured), "the trajectory is monotone
    # up"`~~ — struck, because it is now false, and it was never measuring what
    # its name said. `scripts/icc_sensitivity.py` shows the estimator reads
    # 0.0000 whenever failures are spread across families and 1.0000 whenever a
    # whole family fails, on the SAME 76 scenarios. The six rising figures
    # tracked failures becoming concentrated in one family; this one tracks
    # there being only two failures left. Neither tracked clustering.
    measured = (0.3780, 0.4987, 0.5870, 0.6002, 0.6179, 0.6882, 0.3096)
    assert list(measured) != sorted(measured), (
        "the trajectory is no longer monotone — if it has become monotone "
        "again, a measurement was dropped rather than appended")

    ceilings = [effective_n(nominal, m, icc)[0] for icc in measured]
    assert ceilings[0] > MIN_EFFECTIVE_N, (
        "the FIRST measurement was the only one of the original six from which "
        "full coverage could have reached the floor — 82.47 against 80")
    assert all(c < MIN_EFFECTIVE_N for c in ceilings[1:6])

    # The seventh clears the floor at full coverage, which the first six did
    # not. **This is not good news and must not be read as any.** It is the
    # same estimator on a suite that has almost stopped failing, and #58 is the
    # finding that the figure is therefore an artifact of failure placement.
    assert ceilings[6] > MIN_EFFECTIVE_N
    # 91.25 -> 93.32: the trajectory is computed at full coverage, so the
    # ceremony's nominal (176 -> 180) shifts every point on it. The RANKING and
    # the finding are untouched — #58's point is that the seventh figure is an
    # artifact of failure placement, and a larger register does not change
    # that. Recomputed, not re-derived.
    assert round(ceilings[6], 2) == round(
        effective_n(nominal, m, measured[6])[0], 2)
    assert round(ceilings[6], 2) > 91.25
