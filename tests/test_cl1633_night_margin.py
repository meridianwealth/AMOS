"""F275 / CL-1633, R-CL1633-1 (RULED by Hussain, ledger addendum 1991, "option f approved"): the
nightly's own receipt reads AMBER when the last stamped night used more than 75% of the task's OWN
limit, read from the task, naming the night's length and the limit. No per-step budget.

Plants (RED on the HEAD before the build): a night past 75% of PT5H reads GREEN, and the line names
no share of the limit. Twins: a night under the line stays GREEN; the same night under a larger
limit stays GREEN (the line moves with the limit); no limit, or no stamped night, is never AMBER.
research/R-CL1633-nightly-step-budget.md.
"""
from __future__ import annotations

from adaptive_apex.health import nightly_phases as NP
from adaptive_apex.health import nightly_task as NT


class _Clock:
    def __init__(self, t0: float):
        self.t = t0

    def __call__(self) -> float:
        return self.t


def _finished_night(seconds: float, t0: float = 1796178600.0) -> str:
    """One FINISHED stamped night: step 1 for 60 s, 6za for the rest."""
    clock, out = _Clock(t0), []
    s = NP.Steps(clock, out=out.append)
    s.begin()
    s.mark("1"); clock.t += 60
    s.mark("6za"); clock.t += seconds - 60
    s.end()
    return "\n".join(out)


def _receipt(tmp_path, log_text: str, limit: str = "PT5H", shadow: bool = False):
    log = tmp_path / "data" / "health" / "runner.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(log_text, encoding="utf-8")
    info = {"limit": limit, "state": "Ready", "next_run": "x", "last_run": "2026-12-24T02:30:00",
            "last_result": NT.OK}
    return NT.task_receipt("2026-12-24", str(tmp_path), shadow=shadow, probe_f=lambda: info,
                           store=str(tmp_path / "t.jsonl"))


# --- plant: a night past 75% of the task's own limit reads AMBER, naming both --------------------

def test_plant_a_night_past_three_quarters_of_its_limit_reads_amber(tmp_path):
    rec, line = _receipt(tmp_path, _finished_night(13600))
    assert rec.outcome == "AMBER", rec.detail
    assert "13600 s" in rec.detail and "PT5H" in rec.detail and "18000 s" in rec.detail
    assert "75%" in rec.detail and "13500 s" in rec.detail


def test_twin_a_night_under_the_line_stays_green_and_states_its_share(tmp_path):
    rec, line = _receipt(tmp_path, _finished_night(13400))
    assert rec.outcome == "GREEN", rec.detail
    assert "13400 s" in rec.detail and "PT5H" in rec.detail and "of the 13500 s line" in rec.detail


def test_twin_the_line_moves_with_the_tasks_limit(tmp_path):
    """The same night is over the line under PT5H and under it at PT6H: the share is of the limit
    READ FROM THE TASK, never a fixed number of seconds."""
    over, _ = _receipt(tmp_path, _finished_night(13600), limit="PT5H")
    under, _ = _receipt(tmp_path, _finished_night(13600), limit="PT6H")
    assert over.outcome == "AMBER" and under.outcome == "GREEN", (over.detail, under.detail)
    assert "16200 s" in under.detail


def test_twin_no_limit_is_never_amber(tmp_path):
    rec, _ = _receipt(tmp_path, _finished_night(30000), limit="PT0S")
    assert rec.outcome == "GREEN", rec.detail
    assert "no limit" in rec.detail


def test_twin_an_unstamped_log_is_unmeasured_not_amber(tmp_path):
    rec, _ = _receipt(tmp_path, "2026-12-0x: some line\nno stamps here\n")
    assert rec.outcome == "GREEN", rec.detail
    assert "margin UNMEASURED" in rec.detail


def test_the_margin_amber_obeys_the_shadow_cap(tmp_path):
    rec, _ = _receipt(tmp_path, _finished_night(13600), shadow=True)
    assert rec.outcome == "SKIPPED" and "would read AMBER" in rec.detail


def test_no_step_carries_a_budget_of_its_own():
    """R-CL1633-1: F alone. The reader names a share of the WHOLE night and no step's budget."""
    assert NP.MARGIN_SHARE == 0.75
    assert not [n for n in dir(NP) if "budget" in n.lower()]


def test_the_margin_reading_on_the_record_shape():
    """A cut night ran to the limit, so it is over the line; an unended night has no length."""
    over = NP.margin_reading(_finished_night(14000), 18000.0)
    assert over[0] == "OVER"
    under = NP.margin_reading(_finished_night(7516), 18000.0)
    assert under[0] == "UNDER" and "42%" in under[1]
    assert NP.margin_reading("", 18000.0)[0] == "UNMEASURED"
    assert NP.margin_reading(_finished_night(7516), None)[0] == "NO-LIMIT"
