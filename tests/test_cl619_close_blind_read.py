"""F149 / CL-619: the close starts a separate-session blind read, records it, grades it and spends nothing unruled.

Each claim has a PLANT (the fault, which must read red against the check) and a TWIN (the healthy path).
research/R-CL619-close-blind-read.md sections 3 and 7.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import blind_close as BC          # noqa: E402
from adaptive_apex.governance import blind_read_runner as BR    # noqa: E402

FIX = "abcdef1234567890abcdef1234567890abcdef12"
PARENT = "1111111111111111111111111111111111111111"
TODAY = ("the close route starts no read at all, so the drill's sixteenth step is done inside the "
         "caller's own session and nobody can tell it happened")


def _register(*rows):
    head = "| Id | Gap | Where | Today | Cons | Measured | Why | Who | Ruling | Dep | Status |\n|---|---|---|---|---|---|---|---|---|---|---|\n"
    return head + "\n".join(rows) + "\n"


def _row(cl, status, where="`adaptive_apex/governance/thing_runner.py` (the runner)", today=TODAY):
    return f"| **{cl}** | gap | {where} | {today} | c | m | w | eng | no | — | {status} |"


def _git(files=("adaptive_apex/governance/thing_runner.py", "tests/test_x.py"), known=(FIX[:8],), leaks=""):
    def git(args):
        if args[0] == "show":
            return (0, "\n".join(files)) if args[-1] in known else (128, "")
        if args[0] == "rev-parse":
            return (0, PARENT + "\n") if args[-1].rstrip("^") in known else (128, "")
        if args[0] == "grep":
            return (0, leaks) if leaks else (1, "")
        return (1, "")
    return git


def _readable_entry(cl="CL-900"):
    entries = BC.plan([cl], _register(_row(cl, f"FIXED ({FIX[:8]})")), {cl: "K03"}, _git())
    assert entries[0]["status"] == BC.READABLE, entries
    return entries


@dataclass
class _Job:
    id: str
    state: str = "DONE"
    outcome: str = "CLOSED"
    finished: str = "2026-11-11T20:00:00Z"


def _runner(answer="KLASS: K03\nLOCUS: adaptive_apex/governance/thing_runner.py\nGAP: no caller"):
    calls = []

    def run(role, prompt, *, model, cwd):
        calls.append({"role": role.agent_role, "prompt": prompt, "model": model, "cwd": cwd})
        return BR.RunResult(returncode=0, text=answer, cost_usd=0.30, model_ids=[model], session_id="s1")
    return run, calls


def _export(commit, dest, *, repo):
    os.makedirs(dest, exist_ok=True)
    return dest


def _close(tmp_path, entries, **kw):
    rec = tmp_path / "blind_reads.jsonl"
    run, calls = kw.pop("runner", None) or _runner()
    rows = BC.run_close({"id": "J1", "cluster": "F900-X", "hand": "F900-X#1"}, entries, record=rec,
                        t="2026-11-11T21:00:00Z", repo=str(REPO), run=run, export=_export, **kw)
    return rec, rows, calls


# --- the plan: every row of the hand gets a status ---------------------------------------------------------

def test_plan_names_every_row_and_why():
    reg = _register(_row("CL-900", f"FIXED ({FIX[:8]})"), _row("CL-901", "OPEN"),
                    _row("CL-902", "FIXED (deadbeef)"))
    out = {e["cl"]: e for e in BC.plan(["900", "CL-901", "CL-902", "CL-903"], reg, {}, _git())}
    assert out["CL-900"]["status"] == BC.READABLE
    assert out["CL-901"]["status"] == BC.NOT_A_CASE
    assert out["CL-902"]["status"] == BC.UNKNOWN_COMMIT
    assert out["CL-903"]["status"] == BC.NOT_A_CASE


def test_plan_excludes_a_case_whose_id_survives_in_the_tree():
    reg = _register(_row("CL-900", f"FIXED ({FIX[:8]})"))
    [e] = BC.plan(["CL-900"], reg, {}, _git(leaks=f"{PARENT}:adaptive_apex/governance/other.py\n"))
    assert e["status"] == BC.EXCLUDED and "survives" in e["why"]


# --- P1: a readable row is read once a model is ruled -----------------------------------------------------

def test_p1_plant_no_model_means_no_read_but_twin_reads(tmp_path):
    rec, rows, calls = _close(tmp_path, _readable_entry(), model="claude-opus-5-5")
    assert len(calls) == 1 and calls[0]["role"] == "blind_reader" and calls[0]["model"] == "claude-opus-5-5"
    [read] = [r for r in rows if r["event"] == "read"]
    assert read["pass"] is True and read["fix_commit"] == FIX[:8] and read["advisory"] is True
    assert read["cost_usd"] == 0.30


# --- P2: no ruled model, no spend -------------------------------------------------------------------------

def test_p2_no_model_spends_nothing_and_says_why(tmp_path):
    rec, rows, calls = _close(tmp_path, _readable_entry(), model=None)
    assert calls == []
    [nr] = [r for r in rows if r["event"] == "not_run"]
    assert "spend not ruled" in nr["why"] and "R-CL619-1" in nr["why"]


def test_shipped_policy_is_the_ruled_model():
    # R-CL619-1 RULED by Hussain, "opus" (dated note under addendum 1162): an exact id, never an alias
    from adaptive_apex.governance.agent_roles import is_exact_model_id
    assert BC.READ_MODEL == "claude-opus-5-5" and is_exact_model_id(BC.READ_MODEL)
    assert BC.MAX_READS_PER_CLOSE == 2 and BC.DAILY_USD_CAP == 5.00


# --- P3: the record carries its fix, and a wrong file grades FAIL -----------------------------------------

def test_p3_a_read_naming_another_file_disagrees(tmp_path):
    run = _runner("KLASS: K03\nLOCUS: adaptive_apex/governance/elsewhere.py\nGAP: wrong")
    rec, rows, _ = _close(tmp_path, _readable_entry(), model="claude-opus-5-5", runner=run)
    # F149 / CL-1215: the disagreement now also takes step 16's second reader; this test reads the FIRST read
    [read] = [r for r in rows if r["event"] == "read" and not r.get("second")]
    assert read["pass"] is False and read["fix_commit"] == FIX[:8]


def test_the_prompt_carries_neither_the_fix_file_nor_the_where_cell(tmp_path):
    _, _, calls = _close(tmp_path, _readable_entry(), model="claude-opus-5-5")
    p = calls[0]["prompt"]
    assert "thing_runner" not in p and FIX[:8] not in p and "Your assigned perspective: consumer" in p


# --- P4: the caps ------------------------------------------------------------------------------------------

def test_p4_the_daily_cap_stops_a_read(tmp_path):
    rec = tmp_path / "blind_reads.jsonl"
    BC.write(rec, {"event": "read", "t": "2026-11-11T01:00:00Z", "cost_usd": 4.50, "cl": "CL-1", "job": "J0"})
    rows = BC.run_close({"id": "J1", "cluster": "F900-X"}, _readable_entry(), record=rec,
                        t="2026-11-11T21:00:00Z", repo=str(REPO), run=_runner()[0], export=_export,
                        model="claude-opus-5-5")
    assert [r for r in rows if r["event"] == "read"] == []
    assert any("day's cap" in r.get("why", "") for r in rows if r["event"] == "not_run")


def test_the_cap_resets_on_a_new_day(tmp_path):
    rec = tmp_path / "blind_reads.jsonl"
    BC.write(rec, {"event": "read", "t": "2026-11-10T23:00:00Z", "cost_usd": 4.50, "cl": "CL-1", "job": "J0"})
    rows = BC.run_close({"id": "J1", "cluster": "F900-X"}, _readable_entry(), record=rec,
                        t="2026-11-11T21:00:00Z", repo=str(REPO), run=_runner()[0], export=_export,
                        model="claude-opus-5-5")
    assert len([r for r in rows if r["event"] == "read"]) == 1


def test_the_close_cap_stops_the_third_read(tmp_path):
    entries = []
    for n in (900, 901, 902):
        entries += BC.plan([f"CL-{n}"], _register(_row(f"CL-{n}", f"FIXED ({FIX[:8]})")), {}, _git())
    rec, rows, calls = _close(tmp_path, entries, model="claude-opus-5-5", max_reads=2)
    assert len(calls) == 2
    assert any("cap of 2 reads" in r["why"] for r in rows if r["event"] == "not_run")


# --- P5: the blind pack refuses a diagnosis ---------------------------------------------------------------

def test_p5_a_pack_with_a_diagnosis_field_never_reaches_the_runner():
    from adaptive_apex.governance.agent_roles import RoleRefused
    with pytest.raises(RoleRefused):
        BR.blind_prompt({"row": "CL-900", "symptom": "x", "locus": "a.py"}, "consumer")


# --- the record: idempotent, intents, a death, the tally -------------------------------------------------

def test_a_second_run_of_the_same_close_writes_nothing(tmp_path):
    rec, rows, calls = _close(tmp_path, _readable_entry(), model="claude-opus-5-5")
    again = BC.run_close({"id": "J1", "cluster": "F900-X"}, _readable_entry(), record=rec,
                         t="2026-11-11T22:00:00Z", repo=str(REPO), run=_runner()[0], export=_export,
                         model="claude-opus-5-5")
    assert rows and again == []


def test_the_intent_is_written_before_the_model_and_a_crash_is_recorded(tmp_path):
    seen = {}

    def run(role, prompt, *, model, cwd):
        seen["rows"] = BC.read_record(tmp_path / "blind_reads.jsonl")
        raise RuntimeError("the model process died")
    rec, rows, _ = _close(tmp_path, _readable_entry(), model="claude-opus-5-5", runner=(run, []))
    assert any(r["event"] == "intent" for r in seen["rows"])
    # F149 / CL-1212: ~~recorded as a `read` with pass False~~ - a crash is recorded NOT RUN with its error,
    # never graded as a read the reader failed
    [nr] = [r for r in rows if r["event"] == "not_run"]
    assert "died" in nr["error"] and not [r for r in rows if r["event"] == "read"]


def test_an_intent_with_no_read_is_reported_died(tmp_path):
    rows = [{"event": "planned", "job": "J1", "cl": "CL-900", "status": "READABLE"},
            {"event": "intent", "job": "J1", "cl": "CL-900", "model": "m"}]
    assert len(BC.died(rows)) == 1
    assert any("DIED" in ln for ln in BC.report_lines(rows, "J1"))


def test_tally_reads_each_row_newest_fix_only():
    rows = [{"event": "read", "cl": "CL-1", "fix_commit": "old", "model": "m", "pass": True},
            {"event": "read", "cl": "CL-1", "fix_commit": "new", "model": "m", "pass": False},
            {"event": "read", "cl": "CL-2", "fix_commit": "x", "model": "m", "pass": True}]
    assert BC.tally(rows) == {"m": (1, 2)}


def test_report_lines_say_advisory_and_each_row():
    rows = [{"event": "planned", "job": "J1", "cl": "CL-1", "status": "READABLE"},
            {"event": "planned", "job": "J1", "cl": "CL-2", "status": "EXCLUDED", "why": "the id survives"},
            {"event": "read", "job": "J1", "cl": "CL-1", "pass": True, "model": "m",
             "read": {"locus": "a.py"}, "cost_usd": 0.3}]
    out = BC.report_lines(rows, "J1")
    assert "advisory" in out[0] and "no verdict moves" in out[0]
    assert any("CL-1: AGREES on the file" in ln for ln in out)
    assert any("CL-2: EXCLUDED" in ln for ln in out)
    assert BC.report_lines(rows, "J9") == []


# --- the runner's wiring -----------------------------------------------------------------------------------

def test_due_takes_finished_closes_once_and_from_the_cut():
    jobs = [_Job("A"), _Job("B", outcome="REFUSED"), _Job("C", state="RUNNING"),
            _Job("D", finished="2026-11-10T09:00:00Z"), _Job("E"), _Job("F", outcome="NOT_CLOSED")]
    rows = [{"event": "planned", "job": "E"}]
    assert [j.id for j in BC.due(jobs, rows, launched={"F"})] == ["A"]
    assert [j.id for j in BC.due(jobs, rows)] == ["A", "F"]


def _load_tool(name):
    spec = importlib.util.spec_from_file_location(f"_t_{name}", REPO / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_runner_starts_a_read_for_a_finished_close(tmp_path):
    CQT = _load_tool("close_queue")
    from adaptive_apex.governance import close_queue as CQ
    rec = tmp_path / CQ.RECORD_REL
    CQ.write(rec, {"event": "submitted", "id": "J1", "cluster": "F900-X", "session": "A1", "at_head": "x",
                   "t": "2026-11-11T20:00:00Z"})
    CQ.write(rec, {"event": "started", "id": "J1", "pid": 1, "output": "o", "t": "2026-11-11T20:01:00Z"})
    CQ.write(rec, {"event": "finished", "id": "J1", "outcome": "CLOSED", "lines": [], "t": "2026-11-11T21:00:00Z"})
    job = CQ.fold(CQ.read(rec))["J1"]
    assert job.state == CQ.DONE and job.outcome == "CLOSED", job
    started, launched = [], set()
    assert CQT.start_blind_reads(tmp_path, launched, starter=started.append) == ["J1"]
    assert started == ["J1"]
    assert CQT.start_blind_reads(tmp_path, launched, starter=started.append) == []   # once per runner


def test_the_default_launcher_starts_nothing_under_pytest(monkeypatch):
    CQT = _load_tool("close_queue")
    calls = []
    monkeypatch.setattr(CQT.subprocess, "run", lambda *a, **k: calls.append(a))
    monkeypatch.setattr(CQT.subprocess, "Popen", lambda *a, **k: calls.append(a))
    CQT.launch_blind_read(REPO, "J1")
    assert calls == []


def test_the_runner_loop_calls_the_blind_start():
    src = (REPO / "tools" / "close_queue.py").read_text(encoding="utf-8")
    loop = src[src.index("        while True:"):src.index("    finally:\n        fh.close()")]
    assert "start_blind_reads(live, blind_launched, blind_starter)" in loop and "never stops a close" in loop


def test_the_report_carries_the_blind_lines():
    src = (REPO / "tools" / "close_queue.py").read_text(encoding="utf-8")
    body = src[src.index("def cmd_report"):src.index("def cmd_wait")]
    assert "BC.report_lines(blind, j.id)" in body


def test_blind_close_needs_no_46_7_exemption():
    text = (REPO / "adaptive_apex" / "governance" / "blind_close.py").read_text(encoding="utf-8").lower()
    assert "wilson" not in text and "precision" not in text and "recall" not in text


# --- the tool and the gate are reached ---------------------------------------------------------------------

def test_the_status_command_assigns_nothing(tmp_path, monkeypatch, capsys):
    BR_TOOL = _load_tool("blind_read")
    rec = tmp_path / BC.RECORD_REL
    BC.write(rec, {"event": "read", "cl": "CL-1", "fix_commit": "f", "model": "claude-opus-5-5", "pass": True,
                   "job": "J1", "t": "2026-11-11T21:00:00Z"})
    monkeypatch.setattr(BR_TOOL, "_live", lambda: tmp_path)
    assert BR_TOOL.main(["status"]) == 0
    out = capsys.readouterr().out
    assert "claude-opus-5-5: 1/1" in out and "assigns nothing" in out
    assert "RP-BLIND-3 block, claude-opus-5-5: FILLING 1/100" in out
    assert "quick read (informational only, decides nothing): history RP-BLIND-2 22/30" in out


def test_the_close_command_refuses_an_unfinished_close(tmp_path, monkeypatch, capsys):
    BR_TOOL = _load_tool("blind_read")
    monkeypatch.setattr(BR_TOOL, "_live", lambda: tmp_path)
    assert BR_TOOL.main(["close", "NO-SUCH-JOB"]) == 1
    assert "not a finished close" in capsys.readouterr().out


def test_the_gate_holds_offline():
    spec = importlib.util.spec_from_file_location("_mc_cl619", REPO / "scripts" / "mc_cl619_close_blind_read.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.main(["--no-live", "--trials", "600"]) == 0


# --- R-CL619-2: the 100-read block, looked at once, and its quick read ------------------------------------

def _reads(n, model="claude-opus-5-5", passes=None, start=0):
    passes = passes if passes is not None else [True] * n
    return [{"event": "read", "cl": f"CL-{start + i}", "model": model, "pass": passes[i]} for i in range(n)]


def test_plant_a_block_short_of_100_carries_no_verdict_however_good():
    from adaptive_apex.governance import agent_roles as AR
    b = AR.forward_block(_reads(99), "claude-opus-5-5")
    assert b["status"] == "FILLING" and "verdict" not in b and "lower" not in b


def test_twin_the_block_at_100_is_looked_at_once_against_the_bar():
    from adaptive_apex.governance import agent_roles as AR
    rows = _reads(100, passes=[True] * 75 + [False] * 25) + _reads(50, passes=[False] * 50, start=1000)
    b = AR.forward_block(rows, "claude-opus-5-5")
    assert b["status"] == "COMPLETE" and b["k"] == 75 and b["n"] == 100       # later reads never enter
    assert b["verdict"].startswith("clears the bar") and b["lower"] >= 0.60
    low = AR.forward_block(_reads(100, passes=[True] * 65 + [False] * 35), "claude-opus-5-5")
    assert low["verdict"].startswith("below the bar")


def test_the_block_counts_one_read_per_row_and_one_exact_model():
    from adaptive_apex.governance import agent_roles as AR
    rows = _reads(3) + _reads(3) + _reads(5, model="claude-sonnet-5-5")
    assert AR.forward_block(rows, "claude-opus-5-5")["n"] == 3
    assert AR.forward_block(rows, "claude-sonnet-5-5")["n"] == 5


def test_the_quick_read_is_informational_and_reads_the_history_and_the_first_30():
    from adaptive_apex.governance import agent_roles as AR
    q = AR.forward_block(_reads(40, passes=[True] * 20 + [False] * 20), "claude-opus-5-5")["quick_read"]
    assert q["informational"] is True
    assert (q["history"]["k"], q["history"]["n"]) == (22, 30)
    assert (q["forward"]["k"], q["forward"]["n"]) == (20, 30)


def test_a_forward_read_row_is_excluded_from_a_later_history_draw():
    assert BC.forward_read_cls([{"event": "read", "cl": "CL-5"}, {"event": "planned", "cl": "CL-6"}]) == {"CL-5"}
    src = (REPO / "scripts" / "run_role_replay.py").read_text(encoding="utf-8")
    assert "c.cl not in forward" in src
