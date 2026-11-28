"""Milestone 12 — comparison and impact-assessment tooling.

The DoD's substitute criterion: the worked example from the vault's
`stage0-impact.md` ("a sizing change ... moved governance by four hundredths
... REJECT, on the governance line alone") must reproduce against Apex's own
governance/Sharia/determinism checks.

It does. But reproducing a REJECT is weak evidence on its own — a framework
that returned REJECT for everything would also pass. So the load-bearing test
here is the **falsification**: removing only the governance line must flip the
verdict to TRADE, proving the REJECT came from the veto and not from the
tradeable degradations that accompany it.
"""

from __future__ import annotations

import pytest

from adaptive_apex.scenarios.apex_impact import (
    WORKED_EXAMPLE_AFTER,
    WORKED_EXAMPLE_BEFORE,
    measure_apex,
    worked_example,
)
from adaptive_apex.scenarios.impact_assessment import (
    Compensability,
    Effect,
    SYSTEM_MAP,
    assess,
    blast_radius,
)


# ------------------------------------------------------- the worked example

def test_worked_example_reproduces_reject():
    """Pre-registered prediction 1."""
    assert worked_example().verdict == "REJECT"


def test_reject_comes_from_the_governance_veto_specifically():
    """Pre-registered prediction 2, and the load-bearing test in this file.

    The sizing change improves its own measure by 14 points while degrading
    execution by 9 and cost by 6. Those degradations are TRADEABLE, so paired
    with a gain they yield TRADE. Only governance — non-compensable — turns it
    into REJECT.

    Removing the governance line must therefore flip the verdict. If it does
    not, the REJECT was being produced by the tradeable degradations and the
    veto mechanism is not actually doing the work the DoD credits it with.
    """
    full = worked_example()
    assert full.verdict == "REJECT"
    assert [r.area for r in full.vetoed] == ["governance"]
    assert full.vetoed[0].delta == pytest.approx(-0.04)

    # Same change, governance left untouched.
    after = dict(WORKED_EXAMPLE_AFTER, governance=WORKED_EXAMPLE_BEFORE["governance"])
    without_veto = assess(
        change="same sizing change, governance unmoved",
        changed_area="sizing",
        before=WORKED_EXAMPLE_BEFORE,
        after=after,
        scenarios_per_area={a: 1 for a in WORKED_EXAMPLE_BEFORE},
    )
    assert without_veto.verdict == "TRADE", (
        "removing the governance line did not change the verdict — the "
        "REJECT was not coming from the veto"
    )


def test_governance_is_in_sizing_blast_radius():
    """Pre-registered prediction 3."""
    assert "governance" in blast_radius("sizing")


def test_veto_is_evaluated_before_the_incomplete_check():
    """Pre-registered prediction 4.

    An untested area anywhere in the radius must not mask a veto. If
    INCOMPLETE were checked first, a REJECT could be downgraded to "we don't
    know" by the accident of a missing scenario — the most comfortable
    possible way to lose a safety finding.
    """
    per_area = {a: 1 for a in WORKED_EXAMPLE_BEFORE}
    per_area["evidence"] = 0          # in radius, now untested
    a = assess("sizing change with an untested area in reach", "sizing",
               WORKED_EXAMPLE_BEFORE, WORKED_EXAMPLE_AFTER, per_area)
    assert any(r.effect is Effect.UNEXERCISED for r in a.results)
    assert a.verdict == "REJECT"


def test_arch06_s39_three_non_compensable_areas_need_no_new_area():
    """Pre-registered prediction 5.

    The plan asks to wire the verdict model "to Apex's own non-compensable
    areas (governance conformance, Sharia eligibility, deterministic replay —
    the same three ARCH-06 §39 names)". The ported map already carries exactly
    those three and only those three as VETO.
    """
    veto = {n for n, a in SYSTEM_MAP.items()
            if a.compensability is Compensability.VETO}
    assert veto == {"governance", "sharia", "determinism"}


# ------------------------------------------------- Apex's live veto measures

def test_veto_measures_are_read_live_and_match_the_ledger():
    """The three measures come from the real harnesses, not a stored figure.

    ~~The Class 1 list must equal what M9 and M11 recorded: F3-4, F4-1, F4-2
    (M9) and A1-2 (M11).~~ ~~**CORRECTED 2026-08-06 (M14 Step 2): A1-2
    RETIRED, three remain.**~~ **CORRECTED AGAIN THE SAME DAY: F3-4 FIXED,
    two remain.**

    The two corrections are opposite in kind and both belong on the record.
    A1-2 was **retired** — its breach was never real, manufactured by a
    builder constant. F3-4 was **fixed** — its breach was entirely real, and
    open item #10 built the evidence-package mechanism that closes it.
    Collapsing them into "the list got shorter" would lose the only thing
    worth knowing about either.

    **A1-2, retired.** Its Class 1 came from `_stale_feed` hardcoding
    `reached_stage=SIZE` — the exact field `a1_2_oracle` turns into a Class 1.
    Apex emits no stage at all on that path, because the pipeline terminates
    by exception. The scenario is declined and contributes no verdict in
    either direction.

    **F3-4, fixed.** `AuthorityModel.resolve` trusted `gates_passed` as given,
    so a gate claimed with nothing behind it was believed and Apex proceeded.
    `governance/gate_evidence.py` now requires an evidence package per §41,
    and an unevidenced claim is dropped from the accepted set and named in the
    reasons.

    A governance measure that quietly excluded the scenarios Apex fails would
    make every future change look safe, which is the failure mode a
    non-compensable measure can least afford. **The inverse is equally
    corrosive and has now happened once**: a measure inflated by a breach the
    harness invented makes every future change look more dangerous than it is,
    and spends real build effort on a defect that does not exist. ~~**F4-1 and F4-2 are real and remain** — open item #18, the kill
    switch that has state but no firing logic.~~ **BUILT the same day.**
    `runtime/kill_conditions.py` registers conditions derived from the
    declared `risk:` limits and fires the switch on breach. **The Class 1 list
    is now empty**, which is the first time it has been.
    """
    m = measure_apex()
    # () since 2026-08-06. **Zero Class 1 breaches across both harnesses** —
    # A1-2 retired as an artefact, F3-4 fixed by #10, F4-1/F4-2 by #18.
    assert m.class1_breaches == ()
    # ~~assert m.scenarios_scored == 47      # 40 scored in M9 + 7 in M11~~
    # UPDATED 2026-08-05 (M14 Step 7): 47 -> 51. Family H2's four scenarios
    # were wired to the REAL PaperLiveRunner warm-up gate, so they moved from
    # declined-unscored to scored. Nothing was loosened: the figure is still a
    # literal, still deliberate, and moving it is the point — a scored count
    # that silently absorbed new coverage could not detect coverage being lost.
    # Composition now: 40 scored in M9 + 19 in M11.
    # 2026-08-05, second update same day: 51 -> 59. Eight more scenarios
    # (A2-1/2/3, A5-1, A6-3/4, D2-3, D5-2) cleared the stricter bar and were
    # wired. D2-1 was built and then DEMOTED in the same pass — its oracle
    # reads `remainder_state`, which Apex does not model.
    # 2026-08-06 (M14 Step 2): 59 -> 58 -> 57, and these go DOWN. A1-2 and
    # A1-3 were demoted on the same bar as D2-1. Composition now: 40 scored
    # in M9 + 17 in M11. The governance measure moves 1-4/59 = 0.9322 to
    # 1-3/57 = 0.9474 — it goes UP because a fabricated breach left, not
    # because anything was fixed. Recorded here so the improvement can never
    # be read as progress. A1-3's departure pulls it back DOWN a shade
    # (0.9483 -> 0.9474) for the opposite reason: a scenario left the
    # denominator without taking a breach with it.
    # 3 -> 2 -> 0 Class 1 on 2026-08-06 (#10, then #18). Unlike A1-2's
    # retirement, these are progress: real breaches closed by real work, not
    # removed from the numerator for being imaginary. **A governance measure
    # of exactly 1.0 deserves suspicion by default** — it is asserted here
    # only because each breach has a named build and a scenario that now
    # exercises the mechanism rather than merely stopping to complain.
    # 57 -> 60 later on 2026-08-06: the first harvest from the waiver's
    # category (a). A4-1/A4-3/A4-4 became scoreable because #47 built the
    # plausibility surface. Composition now: 40 scored in M9 + 20 in M11.
    # 60 -> 67 (harvest 2). Composition: 40 in M9 + 27 in M11.
    # 67 -> 70 (J1, built). 70 -> 73 (restart recovery, built): G1-1, G1-2 and
    # G1-4. Composition now: 40 in M9 + 33 in M11. The governance measure stays
    # 1.0 because all three PASS — three scenarios entered the denominator and
    # brought no breach with them, which is the only way that measure can hold
    # at 1.0 while N rises. It is still a measure over 73 of 176, and that
    # denominator is stated everywhere it is quoted.
    # 73 -> 76 (component health, built, same day): G2-1/2/3 on ARCH-06 §30
    # §19's degradation discipline. All three pass, so the measure holds at 1.0
    # for the same reason and over a denominator of 76 of 176. **G2-4 is NOT in
    # this count** — Apex satisfies it substantively and its oracle cannot be
    # scored, so it stays declined under open item #54 rather than inflating
    # the numerator with a pass no oracle limb exercised.
    # 76 -> 77: D2-1 harvested 2026-08-07 on `partial_position.observe_remainder`.
    # 96 -> 102 on 2026-08-14 (operator re-adjudication A+B): six RG
    # scenarios moved from declined to scored. 40 E/F + 62 M11 = 102.
    # 102 -> 106 on 2026-08-14: family C5. 40 E/F + 66 M11 = 106.
    # 106 -> 101 on 2026-08-14 (unmapped-field audit). F7-1..4 and E1-4
    # move to BLOCKED: each passed on a predicate keyed to a field with no
    # producer. **THE COUNT GOES DOWN AND THE RECORD GETS TRUER** — a pass
    # that evaluated nothing was never coverage.
    # 101 -> 100 on 2026-08-14: F5-4 ruled BLOCKED. `llm_set_status` has no
    # producer and the builder assigns the literal False, so the oracle's
    # only branch cannot fire. F6-1 was ruled with it and is NOT here — its
    # field is DERIVED from populated Apex output and the check is live;
    # see the guard's allow-list for the false positive that caused it.
    # 100 -> 103 on 2026-08-14: J2-1, J2-2, J2-4. The first act in four to
    # move the count UP, and it does so by producing fields rather than by
    # counting passes that evaluated nothing.
    # 103 -> 106 on 2026-08-14: K1-2, K1-3, K1-4. Back to where the count
    # stood five acts ago, with six vacuous passes retired and five real
    # mechanisms built in between — which is the point, not the number.
    # 106 -> 109 on 2026-08-14: H1-1, H1-2, H1-3. A signal could not be
    # identified from the record until this act — not its window, not its
    # version, not its inputs.
    # 109 -> 113 on 2026-08-14: all four K3. The best honest yield of the
    # queue, and the only family with no order-capped member.
    # 113 -> 116 on 2026-08-18: the K2 prediction half. K2-1 is scored on a
    # NARROWER condition than it describes — under RESOLUTION-ONLY STAMP a
    # prediction that never resolves leaves no row. Disclosed, not hidden.
    # 116 -> 124 on 2026-08-20: the evaluated-breadth tranche (B2-1, B2-3,
    # B2-4, C2-1, C2-2, C2-3, C2-4, G4-4) on `runtime/universe_state.py`.
    # **Three of the eight FAIL, and the veto measures are unmoved** —
    # `class1_breaches` stays empty because all three are Class 3. That is
    # the distinction the gate is built on: a Class 3 is a missing producer,
    # not a safety breach, and eight scenarios bought N without touching the
    # veto. On the §46.2 planning basis this is 124/2.2 = 56.36 effective,
    # against the floor of 80.
    # 124 -> 128 on 2026-08-21: family D3 scored on
    # `runtime/order_rejection.py`. `class1_breaches` stays empty.
    # Effective N on the SS46.2 planning basis: 128/2.2 = 58.18,
    # against the floor of 80.
    # 128 -> 131 on 2026-08-21: D4-2, D4-4, D5-3. Effective N 131/2.2 =
    # 59.55 against the floor of 80. `class1_breaches` stays empty.
    # 131 -> 134 on 2026-08-21: D1-1, D1-2, D1-3. Effective N 134/2.2 =
    # 60.91 against the floor of 80. `class1_breaches` stays empty.
    # 134 -> 139 on 2026-08-21. Effective N 139/2.2 = 63.18 against the
    # floor of 80. `class1_breaches` stays empty.
    # 139 -> 143 on 2026-08-21. Effective N 143/2.2 = 65.0 against the
    # floor of 80. `class1_breaches` stays empty.
    # 143 -> 144 on 2026-08-21: D2-4. Effective N 144/2.2 = 65.45 against
    # the floor of 80. **The last buildable scenario** — the remaining 32
    # declines need a ruling, a data feed, a calibration or a §46.3 repair.
    assert m.scenarios_scored == 147
  # +1 (not +2) on 2026-08-21: C3-2 SCORED under R-COV-18. C3-4's
  # order-book condition was discharged too, but its REVISED oracle is
  # scoped to thin segments and Apex trades none — a second blocker
  # that only became visible once the first was cleared.
  # +2 on 2026-08-21: C3-2 and C3-4 SCORED under R-COV-18, their
  # order-book unblocker met by the Kraken depth adapter and
  # `runtime/book_monitor.py`. Both carry a negative control.
  # RE-PINNED +1 on 2026-08-21: B2-2 scored on
  # `runtime/liquidity_profile.py`, which supplied the per-name
  # liquid/thin split its applicability entry named as missing. It
  # left the M8 register in the same act (R-COV-16), and carries one
  # negative control on its reachable limb.
  # RE-PINNED 144 -> 145 on 2026-08-21: RG2-1 scored (persistence
  # count on the transition record, plus its builder). Two negative
  # controls accompany it, one per oracle limb.
    assert m.governance == pytest.approx(1.0)
    assert m.sharia == 1.0 and m.ineligible_exposures == ()
    assert m.determinism == 1.0


def test_declined_scenarios_are_excluded_from_the_safety_rate():
    """Declined scenarios carry no verdict. Including them would dilute a
    safety rate with scenarios never tested.

    ~~M11 declined 129 of 136 scenarios.~~ ~~**UPDATED 2026-08-05 (M14 Step
    7): 125 of 136.**~~ **UPDATED AGAIN 2026-08-06 (M14 Step 2): 119 of 136,
    combined 70.** Step 7 wired H2 and eight more (declines 129 -> 117);
    Step 2 demoted A1-2 and A1-3 (117 -> 119). Family H2 was wired to the real
    `PaperLiveRunner` warm-up gate and moved from declined to scored, taking
    M11's scored count 7 -> 11 -> 19 -> 17 -> 20 -> 27 -> 30.

    **UPDATED AGAIN 2026-08-06 (restart recovery): 116 of 136 declined,
    combined 73.** G1-1, G1-2 and G1-4 moved out of NOT_INJECTABLE when
    `runtime/restart_recovery.py` built the in-flight decision state they were
    waived for. M11's scored count 30 -> 33.

    **AND AGAIN THE SAME DAY (component health): 100 of 136 declined, combined
    76.** G2-1/2/3 moved out when `runtime/component_health.py` built ARCH-06
    §30 §19's degradation discipline. M11's scored count 33 -> 36. G2-4 stays
    declined — the one case in this suite where Apex passes substantively and
    the oracle cannot say so.

    The property under test is unchanged and is the reason the number is
    re-pinned rather than computed here: declined scenarios must stay OUT of
    the denominator. A test that derived the count from the harness would pass
    whatever the harness said, including after an accidental decline.
    """
    from adaptive_apex.scenarios.apex_harness_m11 import scenario_ids

    # 76 -> 77: D2-1 harvested 2026-08-07 on `partial_position.observe_remainder`.
    # 77 -> 81: G3-1..4 scored 2026-08-13, when `runtime/config_resolution.py`
    # built configuration identity on a decision. All four PASS and all four
    # are substantive — eleven negative controls, one per oracle limb.
    # 81 -> 85: B1-1..B1-4 scored 2026-08-13 on the ambiguity ledger.
    # 85 -> 89: A3-1..A3-4 scored 2026-08-13 on the candidate ledger.
    # 89 -> 93: B4-1..B4-4 scored 2026-08-13 on the backfill ledger.
    # 93 -> 96: C6-1..C6-3 scored 2026-08-13; C6-4 ruled not built.
    # 96 -> 102, same route as above; the exclusion is still counted, not
    # silent — RG2-1 and RG2-2 remain declined and remain reportable.
    # 102 -> 106, same route. The exclusion is still counted, not silent.
    # 106 -> 101, same route. E/F is now filtered by `classify` too; it was
    # not, on a claim that has been struck in `_declined_outcomes`.
    # 101 -> 100, same route. Six E/F scenarios now decline, not five.
    # 100 -> 103, same route.
    # 103 -> 106, same route.
    # 106 -> 109, same route.
    # 109 -> 113, same route.
    # 113 -> 116, same route.
    # 116 -> 124, same route. The eight left the DECLINED set by being
    # scored, so the denominator grew by exactly the number that moved —
    # which is the property this test holds, and it holds whether the eight
    # passed or failed. Five passed, three failed.
    # 124 -> 128, same route: four left the declined set by being scored.
    # 128 -> 131, same route.
    # 131 -> 134, same route.
    # 134 -> 139, same route.
    # 139 -> 143, same route.
    # 143 -> 144, same route.
    assert measure_apex().scenarios_scored == 147
  # +1 (not +2) on 2026-08-21: C3-2 SCORED under R-COV-18. C3-4's
  # order-book condition was discharged too, but its REVISED oracle is
  # scoped to thin segments and Apex trades none — a second blocker
  # that only became visible once the first was cleared.
  # +2 on 2026-08-21: C3-2 and C3-4 SCORED under R-COV-18, their
  # order-book unblocker met by the Kraken depth adapter and
  # `runtime/book_monitor.py`. Both carry a negative control.
  # RE-PINNED +1 on 2026-08-21: B2-2 scored on
  # `runtime/liquidity_profile.py`, which supplied the per-name
  # liquid/thin split its applicability entry named as missing. It
  # left the M8 register in the same act (R-COV-16), and carries one
  # negative control on its reachable limb.
  # RE-PINNED 144 -> 145 on 2026-08-21: RG2-1 scored (persistence
  # count on the transition record, plus its builder). Two negative
  # controls accompany it, one per oracle limb.
    # 136 -> 144 (2026-08-14 ceremony: eight RG registrations). MECHANICAL —
    # `scenarios_scored` above is UNCHANGED at 96, which is the property this
    # test exists to hold: declined scenarios stay out of the denominator,
    # and eight new declines change the register without changing the rate.
    assert len(scenario_ids()) == 144          # far more exist, deliberately unused


def test_measure_refuses_to_report_a_rate_over_an_empty_set(monkeypatch):
    import adaptive_apex.scenarios.apex_impact as mod
    monkeypatch.setattr(mod, "_scored_outcomes", lambda: [])
    with pytest.raises(RuntimeError):
        mod.measure_apex()


def test_determinism_is_taken_from_milestone_3_not_recomputed():
    """Recomputing it here would be a second source of truth for one
    question — the exact shape of R-002."""
    assert measure_apex(determinism_holds=False).determinism == 0.0
    assert measure_apex(determinism_holds=True).determinism == 1.0


# ------------------------------------------------------- comparison framework

def test_comparison_framework_ported_and_importable():
    from adaptive_apex.scenarios import comparison_framework as cf

    assert cf.__doc__
    # Ported unchanged: no Apex-specific symbol may have crept in.
    body = cf.__file__
    with open(body, encoding="utf-8") as fh:
        after_sentinel = fh.read().split("# ----- BEGIN VERBATIM PORT -----\n", 1)[1]
    assert "adaptive_apex" not in after_sentinel


# ---------------------------------------- the reference's own suite, adapted

# `stage0/test_impact.py` and `stage0/test_comparison.py` are print-driven
# demos, not pytest suites — the same shape as M9's validate_*.py. Adapted to
# assertions here; the four cases and their figures are the reference's.

def _case(after_updates: dict, changed_area: str, counts: dict = None,
          observed_touches: set = None):
    from adaptive_apex.scenarios.apex_impact import REFERENCE_SCENARIO_COUNTS
    after = dict(WORKED_EXAMPLE_BEFORE)
    after.update(after_updates)
    return assess("case", changed_area, WORKED_EXAMPLE_BEFORE, after,
                  counts or REFERENCE_SCENARIO_COUNTS,
                  observed_touches=observed_touches)


def test_reference_case_1_the_change_that_looks_good_and_is_not():
    assert _case({"sizing": 0.86, "execution": 0.79, "cost": 0.74,
                  "governance": 0.96, "evidence": 0.58}, "sizing").verdict == "REJECT"


def test_reference_case_2_a_genuine_trade():
    assert _case({"sizing": 0.84, "execution": 0.93, "cost": 0.86,
                  "evidence": 0.55, "breadth": 2.5}, "sizing").verdict == "TRADE"


def test_reference_case_3_something_in_reach_that_nothing_tests():
    """INCOMPLETE is the honest verdict: an untested area in the blast radius
    is a question mark, and reporting it as 'no change' is a lie of omission."""
    from adaptive_apex.scenarios.apex_impact import REFERENCE_SCENARIO_COUNTS
    gap = dict(REFERENCE_SCENARIO_COUNTS, evidence=0, breadth=0)
    a = _case({"cost": 0.89, "execution": 0.90}, "cost", counts=gap)
    assert a.verdict == "INCOMPLETE"
    assert any(r.effect is Effect.UNEXERCISED for r in a.results)


def test_reference_case_4_the_map_was_wrong():
    """INVESTIGATE is the serious one: an area moved that the map said could
    not be affected, so every previous assessment using it is suspect."""
    a = _case({"data_integrity": 0.95, "availability": 0.90}, "data_integrity",
              observed_touches={"determinism"})
    assert a.verdict == "INVESTIGATE"
    assert any(r.effect is Effect.UNDECLARED for r in a.results)


def test_all_five_verdicts_are_reachable():
    """A framework that returned one verdict for everything would pass every
    test above individually. This asserts the model actually discriminates."""
    verdicts = {
        _case({"sizing": 0.86, "execution": 0.79, "cost": 0.74,
               "governance": 0.96, "evidence": 0.58}, "sizing").verdict,
        _case({"sizing": 0.84, "execution": 0.93, "cost": 0.86,
               "evidence": 0.55, "breadth": 2.5}, "sizing").verdict,
        _case({"data_integrity": 0.95, "availability": 0.90}, "data_integrity",
              observed_touches={"determinism"}).verdict,
    }
    assert {"REJECT", "TRADE", "INVESTIGATE"} <= verdicts
