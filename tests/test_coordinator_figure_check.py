"""F149 / CL-616 role 2: the one-week figure-check experiment (Hussain ruled "a"). Every plant has a
twin on the same path; no test starts a model (the runner is a fake, and the guarded door refuses under
pytest regardless, CL-593)."""
import contextlib
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

from adaptive_apex.governance import coordinator_figure_check as FC

ROOT = Path(__file__).resolve().parents[1]
PRES = ("CL-476, in plain terms: the judge scores at the close.\n\nThe tier spends at most USD 1.00 a run."
        "\n\nRecommendation: yes.\n\nOption 1, yes or no?")
CHAT = "A3 has finished building and is ready for the next cluster."
CHECKER_REPLY = ('C1: VERIFIED | judge scores at the close | adaptive_apex/x.py | "close"\n'
                 'C2: WRONG | USD 1.00 a run | adaptive_apex/alerts/ask.py | "RUN_BUDGET_USD = 1.0"\n'
                 'C3: STALE | something | MILESTONE_LEDGER.md | "superseded"')


class Harness:
    def __init__(self, live, cost=0.04, text=CHECKER_REPLY, rc=0, boom=False):
        self.live, self.rows, self.calls = live, [], 0
        self.cost, self.text, self.rc, self.boom = cost, text, rc, boom

    def append(self, row):
        p = FC.record_path(self.live)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
        self.rows.append(row)

    def run_role(self, prompt):
        self.calls += 1
        if self.boom:
            raise RuntimeError("no claude")
        return SimpleNamespace(text=self.text, cost_usd=self.cost, model_ids=["claude-haiku-5-5"],
                               returncode=self.rc)

    def go(self, reply, at, sid="s1"):
        ev = {"hook_event_name": "Stop", "session_id": sid, "last_assistant_message": reply}
        return FC.run(ev, live=self.live, at=at, run_role=self.run_role, append=self.append,
                      lock=contextlib.nullcontext)


def test_a_presentation_is_checked_and_its_verdicts_recorded(tmp_path):
    h = Harness(tmp_path)
    row = h.go(PRES, "2026-11-14T09:00:00+00:00")
    assert h.calls == 1 and row["act"] == "checked"
    assert row["verdicts"] == {"C1": "VERIFIED", "C2": "WRONG", "C3": "STALE"}
    assert row["counts"] == {"VERIFIED": 1, "WRONG": 1, "STALE": 1, "UNVERIFIABLE": 0}
    assert row["session_id"] == "s1" and row["reply_at"] == "2026-11-14T09:00:00+00:00"
    assert row["cost_usd"] == 0.04 and row["model"] == "claude-haiku-5-5"
    assert [r["act"] for r in h.rows] == ["reserved", "checked"]


def test_twin_a_reply_that_is_not_a_presentation_spends_nothing(tmp_path):
    h = Harness(tmp_path)
    assert h.go(CHAT, "2026-11-14T09:00:00+00:00") is None
    assert h.calls == 0 and h.rows == []


def test_plant_the_daily_cap_stops_runs_once_the_authorised_rate_is_reached(tmp_path):
    h = Harness(tmp_path, cost=FC.EXPECTED_RUN_USD)
    acts = [h.go(PRES, f"2026-11-14T{9 + i:02d}:00:00+00:00", sid=f"s{i}")["act"] for i in range(13)]
    ran = acts.count("checked")
    assert ran == 10 and acts[ran:] == ["skipped"] * 3                     # 10 x 0.046 = 0.46
    assert FC.spent(FC.read_rows(tmp_path), on="2026-11-14") <= FC.DAILY_CAP_USD + 1e-9
    assert h.rows[-1]["reason"].startswith("daily_cap")


def test_twin_the_next_day_has_its_own_headroom(tmp_path):
    h = Harness(tmp_path, cost=FC.EXPECTED_RUN_USD)
    for i in range(12):
        h.go(PRES, f"2026-11-14T{9 + i:02d}:00:00+00:00", sid=f"s{i}")
    assert h.go(PRES, "2026-11-15T09:00:00+00:00")["act"] == "checked"


def test_plant_an_unfinished_run_counts_at_the_expected_cost():
    rows = [{"kind": "figure_check", "act": "reserved", "run_id": "r1", "on": "2026-11-14"}]
    assert FC.spent(rows, on="2026-11-14") == FC.EXPECTED_RUN_USD


def test_plant_the_window_closes_after_seven_days(tmp_path):
    h = Harness(tmp_path)
    h.go(PRES, "2026-11-14T09:00:00+00:00")
    assert h.go(PRES, "2026-11-20T09:00:00+00:00")["act"] == "checked"    # day 7
    row = h.go(PRES, "2026-11-21T09:00:00+00:00")                          # day 8
    assert row["act"] == "skipped" and row["reason"].startswith("window_closed")


def test_plant_the_week_cap_holds_across_days():
    rows = [{"kind": "figure_check", "act": "checked", "run_id": f"r{i}", "on": f"2026-11-{14 + i % 6:02d}",
             "cost_usd": 0.4} for i in range(8)]
    assert FC.admit(rows, "2026-11-20").startswith("week_cap")


def test_a_failed_or_raising_run_is_recorded_and_never_raised(tmp_path):
    h = Harness(tmp_path, boom=True)
    assert h.go(PRES, "2026-11-14T09:00:00+00:00")["act"] == "failed"
    h2 = Harness(tmp_path / "b", rc=1, cost=0.01)
    assert h2.go(PRES, "2026-11-14T09:00:00+00:00")["act"] == "failed"


def test_the_caps_are_the_ruled_figures():
    assert FC.MODEL == "claude-haiku-5-5"
    assert FC.DAILY_CAP_USD == 0.46 and FC.WINDOW_DAYS == 7
    assert abs(FC.WEEK_CAP_USD - FC.DAILY_CAP_USD * FC.WINDOW_DAYS) < 1e-9
    assert FC.RUN_BUDGET_USD < FC.DAILY_CAP_USD


def test_the_hook_spends_nothing_in_the_checkers_own_child_session():
    ev = json.dumps({"hook_event_name": "Stop", "session_id": "x", "session_title": "amos-assistant",
                     "last_assistant_message": PRES})
    env = {"AMOS_COORDINATOR_HOOK_CHILD": "1", "SYSTEMROOT": "C:\\Windows", "PATH": ""}
    r = subprocess.run([sys.executable, str(ROOT / "tools/hooks/coordinator_figure_check.py")], input=ev,
                       text=True, capture_output=True, env=env, timeout=60)
    assert r.returncode == 0 and r.stdout == ""
