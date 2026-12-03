"""F263 / CL-989, R-CL989-1 RULED (addendum 1542 item 6): keep the coordinator's figure check only as a new
ask with its own window and the two repairs. Plants first, each with its twin on the same path.

  (i)   a verdict resting only on a research note or a memory file reads LEAD;
  (ii)  the coordinator's next turn reads its previous presentation's WRONG and STALE lines;
  (iii) trial 2 has its own window and spend, and its own exit in the register.

No test starts a model: the runner is a fake (and the guarded door refuses under pytest, CL-593).
"""
import contextlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

from adaptive_apex.governance import coordinator_figure_check as FC
from adaptive_apex.governance import experiment_exits as EE

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "hooks"))
import coordinator_stop as CS  # noqa: E402

PRES = "The tier spends at most USD 1.00 a run.\n\nRecommendation: yes.\n\nOption 1, yes or no?"
TEXT = ('C1: VERIFIED | judge scores at the close | adaptive_apex/x.py | "close"\n'
        'C2: WRONG | USD 1.00 a run | adaptive_apex/alerts/ask.py | "RUN_BUDGET_USD = 1.0"\n'
        'C3: STALE | the week is open | MILESTONE_LEDGER.md line 116976 | "superseded"\n'
        'C4: WRONG | A7 is only waiting to fold | MEMORY.md | "waits promotion"\n'
        'C5: VERIFIED | GMAB costs 101 bps | research/R-F94-roll-print-bounce.md | "~101 bps"\n'
        'C6: WRONG | A6 told not to start | MEMORY.md (index line 169, from project_a6_resume_2026_11_13.md) | "x"\n'
        'C7: STALE | handover says 16:55Z | project_assistant_handover_2026_11_13.md (memory) | "y"\n'
        'C8: WRONG | mixed | research/R-x.md; data/governance/close_queue.jsonl | "z"\n'
        'C9: UNVERIFIABLE | no record | MEMORY.md | none')


def _write(live, rows):
    p = FC.record_path(live)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _checked(at, run_id, text=TEXT, trial=2, sid="c1"):
    v = FC.read_verdicts(text) if hasattr(FC, "read_verdicts") else {}
    return {"kind": "figure_check", "act": "checked", "at": at, "on": at[:10], "reply_at": at, "run_id": run_id,
            "session_id": sid, "trial": trial, "cost_usd": 0.04, "checker_text": text,
            "read": {f"C{k}": x for k, x in v.items()}}


# ---- (i) LEAD -------------------------------------------------------------------------------------------
def test_plant_a_verdict_resting_only_on_a_memory_file_reads_lead():
    got = FC.read_verdicts(TEXT)
    assert got[4] == "LEAD" and got[6] == "LEAD" and got[7] == "LEAD"


def test_plant_a_verdict_resting_only_on_a_research_note_reads_lead():
    assert FC.read_verdicts(TEXT)[5] == "LEAD"


def test_twin_a_verdict_on_a_store_or_code_keeps_its_verdict():
    got = FC.read_verdicts(TEXT)
    assert (got[1], got[2], got[3]) == ("VERIFIED", "WRONG", "STALE")


def test_twin_a_note_beside_a_store_keeps_its_verdict_and_unverifiable_stays():
    got = FC.read_verdicts(TEXT)
    assert got[8] == "WRONG" and got[9] == "UNVERIFIABLE"


def test_the_raw_verdicts_are_kept_beside_the_read(tmp_path):
    h = _Harness(tmp_path)
    row = h.go(PRES, "2026-12-04T09:00:00+00:00")
    assert row["verdicts"]["C4"] == "WRONG" and row["read"]["C4"] == "LEAD"
    assert row["counts"]["WRONG"] == 4 and row["read_counts"]["WRONG"] == 2
    assert row["read_counts"]["LEAD"] == 4 and row["trial"] == FC.TRIAL == 2


# ---- (iii) trial 2: its own window and spend -------------------------------------------------------------
def test_plant_a_claim_after_a_blank_line_keeps_its_whole_line_and_source():
    """Trial 1's store: the checker separates claims with blank lines, and the shared regex's leading \\s*
    starts the match on the blank line (107 empty lines on the first reading, 2026-12-03)."""
    text = 'C1: WRONG | x | MEMORY.md | "q"\n\nC2: WRONG | y | adaptive_apex/a.py | "q"\n\n\nC3: STALE | z | research/R-a.md | "q"'
    cl = FC.claim_lines(text)
    assert cl[2][2].startswith("C2: WRONG | y") and cl[2][1] == "adaptive_apex/a.py"
    assert FC.read_verdicts(text) == {1: "LEAD", 2: "WRONG", 3: "LEAD"}


class _Harness:
    def __init__(self, live, text=TEXT):
        self.live, self.rows, self.text = live, [], text

    def append(self, row):
        _write(self.live, [row])
        self.rows.append(row)

    def run_role(self, prompt):
        return SimpleNamespace(text=self.text, cost_usd=0.04, model_ids=["claude-haiku-5-5"], returncode=0)

    def go(self, reply, at, sid="c1"):
        ev = {"hook_event_name": "Stop", "session_id": sid, "last_assistant_message": reply}
        return FC.run(ev, live=self.live, at=at, run_role=self.run_role, append=self.append,
                      lock=contextlib.nullcontext)


def _trial1_week(live):
    rows = [{"kind": "figure_check", "act": "checked", "at": f"2026-11-{13 + i}T09:00:00+00:00",
             "on": f"2026-11-{13 + i}", "run_id": f"t1-{i}", "cost_usd": 0.4} for i in range(7)]
    rows.append({"kind": "figure_check", "act": "skipped", "at": "2026-12-02T09:00:00+00:00", "on": "2026-12-02",
                 "run_id": None, "reason": "window_closed: the 7-day experiment ran 2026-11-13 to 2026-11-20"})
    _write(live, rows)


def test_plant_trial_two_opens_its_own_window_after_trial_one_closed(tmp_path):
    _trial1_week(tmp_path)
    assert _Harness(tmp_path).go(PRES, "2026-12-04T09:00:00+00:00")["act"] == "checked"


def test_twin_trial_two_closes_after_its_own_seven_days(tmp_path):
    _trial1_week(tmp_path)
    h = _Harness(tmp_path)
    h.go(PRES, "2026-12-04T09:00:00+00:00")
    assert h.go(PRES, "2026-12-10T09:00:00+00:00")["act"] == "checked"          # day 7 of trial 2
    row = h.go(PRES, "2026-12-11T09:00:00+00:00")
    assert row["act"] == "skipped" and row["reason"].startswith("window_closed") and row["trial"] == 2


def test_trial_one_spend_does_not_count_against_trial_two(tmp_path):
    _trial1_week(tmp_path)                                                       # USD 2.80 in trial 1
    assert FC.spent(FC.of_trial(FC.read_rows(tmp_path), 2)) == 0.0
    assert FC.spent(FC.of_trial(FC.read_rows(tmp_path), 1)) > 2.7


def test_the_register_declares_trial_two_with_its_own_exit(tmp_path):
    ids = {e.ex_id: e for e in EE.EXPERIMENTS}
    assert ids["EX-FIGURE-CHECK"].trial == 1 and ids["EX-FIGURE-CHECK-2"].trial == 2
    _trial1_week(tmp_path)
    ledger = "6. R-CL989-1 (CL-989): EX-FIGURE-CHECK RULED by Hussain: keep it as a new ask."
    assert [d.ex_id for d in EE.due("2026-12-05", tmp_path, ledger)] == []       # trial 2 not started
    _write(tmp_path, [_checked("2026-12-04T09:00:00+00:00", "t2-a")])
    assert [d.ex_id for d in EE.due("2026-12-10", tmp_path, ledger)] == []
    due = EE.due("2026-12-11", tmp_path, ledger)
    assert [d.ex_id for d in due] == ["EX-FIGURE-CHECK-2"] and due[0].started == "2026-12-04"
    assert "LEAD" in due[0].summary and "1 checked" in due[0].summary
    assert EE.due("2026-12-11", tmp_path, ledger + "\nEX-FIGURE-CHECK-2 RULED by Hussain: drop.") == []


# ---- (ii) the coordinator's next turn reads the WRONG and STALE lines ------------------------------------
def _prompt(live, base, sid="c1", prompt="ok go on"):
    ev = {"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt": prompt}
    return CS.handle(ev, session=CS.COORDINATOR, mode=CS.REPORT, live=live, at="2026-12-04T10:00:00+00:00",
                     base=base)


def _context(out):
    return ((out or {}).get("hookSpecificOutput") or {}).get("additionalContext") or ""


def test_plant_the_next_turn_reads_the_previous_presentations_wrong_and_stale_lines(tmp_path):
    _write(tmp_path, [_checked("2026-12-04T09:00:00+00:00", "t2-a")])
    ctx = _context(_prompt(tmp_path, tmp_path / "st"))
    assert "C2: WRONG | USD 1.00 a run" in ctx and "C3: STALE | the week is open" in ctx
    assert "C8: WRONG" in ctx
    assert "C4:" not in ctx and "C1:" not in ctx and "C9:" not in ctx               # LEAD, VERIFIED, UNVERIFIABLE
    assert "4 LEAD" in ctx


def test_twin_lines_are_shown_once_and_a_later_check_is_shown_at_the_next_prompt(tmp_path):
    _write(tmp_path, [_checked("2026-12-04T09:00:00+00:00", "t2-a")])
    st = tmp_path / "st"
    assert _context(_prompt(tmp_path, st))
    assert _context(_prompt(tmp_path, st)) == ""
    _write(tmp_path, [_checked("2026-12-04T09:30:00+00:00", "t2-b",
                               text='C1: WRONG | the cap is 2 | adaptive_apex/y.py | "1"')])
    ctx = _context(_prompt(tmp_path, st))
    assert "C1: WRONG | the cap is 2" in ctx and "USD 1.00" not in ctx


def test_plant_a_wrong_line_past_the_stored_text_cut_still_reaches_the_next_turn(tmp_path):
    pad = "".join(f'C{i}: VERIFIED | filler claim number {i} {"x" * 80} | adaptive_apex/x.py | "x"\n\n'
                  for i in range(1, 40))
    text = pad + 'C40: WRONG | the far claim | MILESTONE_LEDGER.md | "far"'
    assert len(text) > 4000
    _Harness(tmp_path, text=text).go(PRES, "2026-12-04T09:00:00+00:00")
    ctx = _context(_prompt(tmp_path, tmp_path / "st"))
    assert "C40: WRONG | the far claim" in ctx


def test_twin_a_check_that_finishes_out_of_order_is_still_shown(tmp_path):
    st = tmp_path / "st"
    _write(tmp_path, [_checked("2026-12-04T09:30:00+00:00", "t2-b")])
    _prompt(tmp_path, st)
    _write(tmp_path, [_checked("2026-12-04T09:00:00+00:00", "t2-a",
                               text='C1: STALE | an older reply | MILESTONE_LEDGER.md | "x"')])
    assert "C1: STALE | an older reply" in _context(_prompt(tmp_path, st))


def test_twin_a_fresh_session_reads_only_the_newest_check_and_never_trial_one(tmp_path):
    t1 = _checked("2026-11-14T09:00:00+00:00", "t1-x", trial=None)
    t1.pop("trial")
    _write(tmp_path, [t1, _checked("2026-12-04T08:00:00+00:00", "t2-old",
                                   text='C1: WRONG | old | adaptive_apex/z.py | "o"'),
                      _checked("2026-12-04T09:00:00+00:00", "t2-new")])
    ctx = _context(_prompt(tmp_path, tmp_path / "st"))
    assert "USD 1.00" in ctx and "| old |" not in ctx


def test_twin_nothing_to_read_is_silence_and_other_sessions_are_silent(tmp_path):
    _write(tmp_path, [_checked("2026-12-04T09:00:00+00:00", "t2-a",
                               text='C1: VERIFIED | fine | adaptive_apex/x.py | "x"')])
    assert _prompt(tmp_path, tmp_path / "st") == {}
    ev = {"hook_event_name": "UserPromptSubmit", "session_id": "z", "prompt": "yes"}
    assert CS.handle(ev, session="A15", mode=CS.REPORT, live=tmp_path, at="2026-12-04T10:00:00+00:00",
                     base=tmp_path / "st2") == {}


def test_the_report_mode_stop_record_still_records_nothing_as_context(tmp_path):
    """The prompt note of the report-only week (EX-COORD-STOP-REPORT) stays unreturned in report mode;
    only the figure lines are added."""
    st = tmp_path / "st"
    stop = {"hook_event_name": "Stop", "session_id": "c1",
            "last_assistant_message": "Recommendation: a.\n\nA, yes or no?\n\nB, yes or no?"}
    CS.handle(stop, session=CS.COORDINATOR, mode=CS.REPORT, live=tmp_path, at="2026-12-04T09:00:00+00:00", base=st)
    out = _prompt(tmp_path, st, prompt="yes")
    assert out == {}
