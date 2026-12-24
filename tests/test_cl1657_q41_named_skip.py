"""F20 / CL-1657 (session A11, 2026-12-24): Q41.C1's `correct` lens, with no
readable verdict ledger, returned SKIPPED naming neither `waiting on` nor
`UNMEASURED` — the one unnamed skip in the health suite, failing the monitor
contract (every waiting monitor names its input) wherever
data/tester/telemetry.jsonl is absent: every worktree, every sealed copy.

The plant is the absent-ledger root: on HEAD before the fix it read SKIPPED
without either word. The twins: the construction cases still decide (a broken
judge on the same absent ledger reads RED, not SKIPPED), and the lens with a
readable ledger is unchanged. Hermetic: tmp_path only, no live store.
"""
from adaptive_apex.health import promotion_judge_check as P


def _records(root):
    return P.load(str(root))


def test_cl1657_plant_absent_ledger_skip_names_its_input(tmp_path):
    rec = _records(tmp_path)
    assert rec.verdicts is None                     # the trigger: no ledger
    outcome, detail, inputs = P.correct(rec)
    assert outcome == P.SKIPPED
    assert "waiting on" in detail and "UNMEASURED" in detail, detail
    assert "verdict ledger" in detail and P.TELEMETRY in detail, detail
    # the construction-case result is still carried, not dropped
    assert f"{P.N_CONSTRUCTION_CASES} construction cases" in detail
    assert inputs == "store=absent"


def test_cl1657_twin_broken_judge_on_absent_ledger_still_reads_red(tmp_path):
    def broken(**kw):
        return "hold"                               # every case answered "hold"
    rec = _records(tmp_path)
    k = P.construction_cases(broken)
    if not k:                                       # the plant must bite
        raise AssertionError("a judge answering hold everywhere disagrees with "
                             "no ruled case: the twin cannot separate")
    outcome, detail, _ = P.correct(rec, judge=broken)
    assert outcome == P.RED, detail


def test_cl1657_twin_readable_empty_ledger_is_not_the_absent_branch(tmp_path):
    (tmp_path / "data" / "tester").mkdir(parents=True)
    (tmp_path / P.TELEMETRY).write_text("", encoding="utf-8")
    rec = _records(tmp_path)
    assert rec.verdicts == []
    outcome, detail, inputs = P.correct(rec)
    assert outcome in (P.GREEN, P.AMBER, P.RED), (outcome, detail)
    assert inputs != "store=absent"
