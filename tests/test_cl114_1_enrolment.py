"""R-CL114-1 option (E), RATIFIED by Hussain 2026-11-20 (ledger 6d451fde):
ARCHITECTURE and DOUBLE_LOOP are enrolled as drill suites for the COUNT and
the DRILLS, each record carried in from its checker's own receipts, and
neither is eligible for RED until CL-914 is ruled.

Plants (each fails on the code before this build): the two drills run in the
nightly self-test; a barred suite with a perfect record is not eligible and
its RED reads AMBER even at a hand-set RED_TRIGGER rung; the carry re-derives
a quarantine from the record. Green twin: an unbarred suite with the same
record still raises RED, so the bar is scoped and the ladder still works.
Research: research/R-CL114-freeze-board-unread.md (STEP 3b, STEP 4).
"""

from __future__ import annotations

import json

from adaptive_apex.health import authority, authority_gate, false_alarms, self_test
from adaptive_apex.health.authority import RED_TRIGGER, AuthorityLadder, SuiteRecord
from adaptive_apex.health.ledger import CheckReceipt

ARCH, DL = "architecture.append_only", "double_loop.reask"


def _perfect(suite: str) -> SuiteRecord:
    return SuiteRecord(suite=suite, rung=RED_TRIGGER, runs=200, mutation_recall=1.0)


def _red(checker: str, comp: int) -> CheckReceipt:
    return CheckReceipt(run_on="2026-11-21", checker=checker, component_no=comp,
                        component_label="t", question_id=f"T.{checker}", outcome="RED",
                        seed=None, inputs_note="t", detail="t")


def _ladder(tmp_path, *recs):
    lad = AuthorityLadder(root=str(tmp_path))
    for r in recs:
        lad.suites[r.suite] = r
    return lad


# ------------------------------------------------------------------ plants

def test_red_plant_both_drills_run_in_the_nightly_self_test(tmp_path):
    got = self_test.run_self_test(AuthorityLadder(root=str(tmp_path)), str(tmp_path), seed=114)
    assert got.get(ARCH) == 1.0 and got.get(DL) == 1.0, got
    assert false_alarms.SUITE_OF_CHECKER.get("ARCHITECTURE") == ARCH
    assert false_alarms.SUITE_OF_CHECKER.get("DOUBLE_LOOP") == DL


def test_red_plant_a_barred_suite_with_a_perfect_record_is_not_eligible():
    for suite in (ARCH, DL):
        ok, why = _perfect(suite).eligible_for_red()
        assert not ok and "CL-914" in why, (suite, why)


def test_red_plant_a_double_loop_red_never_acts_even_at_a_hand_set_rung(tmp_path):
    lad = _ladder(tmp_path, _perfect(DL), _perfect(ARCH))
    assert lad.suites[DL].effective_outcome("RED") == "AMBER"
    eff = authority_gate.effective_outcomes(
        [_red("DOUBLE_LOOP", 23), _red("ARCHITECTURE", 48)], [], lad, "2026-11-21")
    for q in ("T.DOUBLE_LOOP", "T.ARCHITECTURE"):
        assert eff[q]["effective"] == "AMBER" and "CL-914" in eff[q]["reason"], eff[q]
    assert eff["T.DOUBLE_LOOP"]["suite"] == DL


def test_red_plant_a_quarantine_on_record_is_carried_in(tmp_path):
    """K1: DOUBLE_LOOP's two false alarms on one night quarantine it."""
    ledger = [{"run_on": d, "checker": "DOUBLE_LOOP"} for d in
              ("2026-10-30", "2026-10-31", "2026-11-01", "2026-11-02")]
    ledger += [{"run_on": "2026-11-03", "checker": "ALIVE"}]        # not this checker's day
    fa = [{"recorded_on": "2026-11-01", "checker": "DOUBLE_LOOP", "suite": None}] * 2
    rec = false_alarms.carried_record("DOUBLE_LOOP", DL, ledger, fa, before="2026-11-04")
    assert (rec.runs, rec.false_alarms, rec.rung) == (4, 2, authority.QUARANTINED)
    assert rec.carried_from and "DOUBLE_LOOP" in rec.carried_from


# ------------------------------------------------------------------ twins

def test_green_twin_an_unbarred_suite_with_the_same_record_still_raises_red(tmp_path):
    lad = _ladder(tmp_path, _perfect("correct.mutation_drill"))
    assert lad.suites["correct.mutation_drill"].eligible_for_red()[0]
    eff = authority_gate.effective_outcomes([_red("CORRECT", 50)], [], lad, "2026-11-21")
    assert eff["T.CORRECT"]["effective"] == "RED"


def test_green_twin_a_clean_record_carries_without_quarantine():
    ledger = [{"run_on": f"2026-10-{d:02d}", "checker": "ARCHITECTURE"} for d in range(1, 11)]
    fa = [{"recorded_on": "2026-10-03", "checker": "ARCHITECTURE"},
          {"recorded_on": "2026-10-07", "checker": "ARCHITECTURE"},
          {"recorded_on": "2026-10-08", "checker": "PRODUCTIVE"}]
    rec = false_alarms.carried_record("ARCHITECTURE", ARCH, ledger, fa, before="2026-11-01")
    assert (rec.runs, rec.false_alarms, rec.rung) == (10, 2, authority.AMBER_ONLY)


# ------------------------------------------------------------------ the mechanism

def test_the_bar_names_cl_914_and_emptying_it_needs_that_ruling():
    """E1: emptying NOT_ELIGIBLE_FOR_RED turns (E) into (A') with no ruling.
    When CL-914 is ruled, retire this test deliberately, by a dated note
    naming that ruling, in the same commit that changes the map."""
    assert authority.NOT_ELIGIBLE_FOR_RED == {ARCH: "CL-914", DL: "CL-914"}


def test_the_carry_counts_by_checker_and_ends_before_its_date():
    """K2, K3: the checker's own run days; rows by checker whatever their suite;
    the day of `before` is not carried (tonight's run is apply_to_ladder's)."""
    ledger = [{"run_on": "2026-11-0%d" % d, "checker": c}
              for d in range(1, 6) for c in ("ARCHITECTURE", "ALIVE")]
    ledger += [{"run_on": "2026-11-06", "checker": "ALIVE"}]
    fa = [{"recorded_on": "2026-11-02", "checker": "ARCHITECTURE", "suite": None},
          {"recorded_on": "2026-11-04", "checker": "ARCHITECTURE", "suite": ARCH},
          {"recorded_on": "2026-11-05", "checker": "ARCHITECTURE", "suite": ARCH}]
    rec = false_alarms.carried_record("ARCHITECTURE", ARCH, ledger, fa, before="2026-11-05")
    assert (rec.runs, rec.false_alarms) == (4, 2)


def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_the_nightly_step_seeds_once_and_a_lost_ladder_re_derives_it(tmp_path):
    """K4: seeded on first enrolment, never again on a counted record; a
    ladder file lost and rebuilt gives the same carried record."""
    _write(tmp_path / "harness_ledger.jsonl",
           [{"run_on": f"2026-11-{d:02d}", "checker": "DOUBLE_LOOP"} for d in range(1, 8)])
    _write(tmp_path / "false_alarms.jsonl",
           [{"recorded_on": "2026-11-03", "checker": "DOUBLE_LOOP", "suite": None}])
    recalls = {DL: 1.0, ARCH: 1.0}

    def night(lad, day):
        false_alarms.apply_to_ladder(lad, day, [], recalls, health_root=str(tmp_path))
        return lad.suites[DL]

    lad = AuthorityLadder(root=str(tmp_path))
    first = night(lad, "2026-11-08")
    assert (first.runs, first.false_alarms, first.mutation_recall) == (8, 1, 1.0)
    lad.persist()
    again = night(AuthorityLadder(root=str(tmp_path)), "2026-11-09")
    assert (again.runs, again.false_alarms) == (9, 1)        # counted on, not re-seeded
    rebuilt = night(AuthorityLadder(root=str(tmp_path / "lost")), "2026-11-08")
    assert (rebuilt.runs, rebuilt.false_alarms) == (8, 1)
    assert lad.suites[ARCH].carried_from and lad.suites[ARCH].runs == 1


def test_a_suite_drilled_tonight_but_not_carried_is_not_seeded(tmp_path):
    lad = AuthorityLadder(root=str(tmp_path))
    assert false_alarms.seed_carried(lad, "2026-11-08", {"alive.deadlines"},
                                     health_root=str(tmp_path)) == []
    assert lad.suites == {}
