"""F140 / CL-673, CL-674, CL-675 — re-runs on a frozen pin, a false ENV label, a stale submit pin
(`research/R-F140-rerun-pin-and-env-label.md`, pre-registration E1-E3). Each clause: a RED plant, the code as it
was, run through the same assertion as its GREEN twin, the shipped code."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import red_cause as RC
from adaptive_apex.governance import red_cause_probe as RP

REPO = Path(__file__).resolve().parents[1]


def _tool():
    spec = importlib.util.spec_from_file_location("close_queue_tool_cl673", REPO / "tools" / "close_queue.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ E1 (CL-674): ENV only when green at the pin
NODE = "tests/test_census.py::test_no_setter"
A, B = RC.Event("code", "a" * 40, 100, "A1"), RC.Event("code", "b" * 40, 200, "A2")


def _locate(events):
    """The census world: commit B (A2's) breaks a test that reads files by glob, so B SELECTS nothing; the red is
    real at the pinned head B."""
    return RC.locate_test_red(NODE, closer="A10", before=("0" * 40, "v"), events=events,
                              probe=lambda node, code, vault: code == B.sha,
                              cluster_of=lambda s, t: f"F-{s}")


def _assert_not_env(cause):
    assert cause.label != RC.ENV, cause


def test_e1_plant_the_selected_only_window_labels_a_real_head_red_env():
    with pytest.raises(AssertionError):
        _assert_not_env(_locate([A]))                     # state n = A, the newest SELECTING commit: green


def test_e1_twin_the_window_ending_at_the_head_locates_the_breaking_commit():
    cause = _locate(RP.ending_at_head([A], [A, B]))
    _assert_not_env(cause)
    assert cause.label in (RC.PEER, RC.OWN) and B.sha[:10] in repr(cause), cause


def test_e1_env_still_reads_when_the_node_is_green_at_the_pinned_head():
    cause = RC.locate_test_red(NODE, closer="A10", before=("0" * 40, "v"),
                               events=RP.ending_at_head([A], [A, B]),
                               probe=lambda node, code, vault: False, cluster_of=lambda s, t: None)
    assert cause.label == RC.ENV


@pytest.mark.parametrize("selected, code_ev, want", [
    ([A, B], [A, B], [A, B]),        # the head selects the test: unchanged
    ([], [A, B], [B]),               # nothing selects it: the head alone
    ([A], [A, B], [A, B]),
    ([], [], []),                    # no window
])
def test_e1_the_window_always_ends_at_the_head(selected, code_ev, want):
    assert RP.ending_at_head(selected, code_ev) == want


# ------------------------------------------------------------------ E2 (CL-673): a re-run starts at the tip
def _rerun(tmp_path, rerun_of="F1-J1"):
    path = tmp_path / "q.jsonl"
    job = CQ.Job("F1-J2", "F1-X", "A1", "c1991be5aaaa", "2026-11-11T21:09:00Z", rerun_of=rerun_of)
    return path, job


def _assert_runs_at_tip(pin, tip):
    assert pin == tip, pin


def test_e2_plant_a_rerun_runs_at_its_queue_time_pin(tmp_path):
    path, job = _rerun(tmp_path)
    with pytest.raises(AssertionError):
        _assert_runs_at_tip(job.at_head, "40717a76bbbb")     # the code before: start() read job.at_head


def _carried(pin, tip):
    """CL-861: the tip carries every pin these worlds use (the ancestry case is CL-861's own test)."""
    return True


def test_e2_twin_a_rerun_is_repinned_to_the_tip_and_the_record_says_so(tmp_path):
    tool, (path, job) = _tool(), _rerun(tmp_path)
    pin = tool.repin_at_start(path, job, "40717a76bbbb", lambda: "2026-11-12T14:00:00Z", _carried)
    _assert_runs_at_tip(pin, "40717a76bbbb")
    rows = CQ.read(path)
    assert rows == [{"event": "repinned", "id": "F1-J2", "from": "c1991be5aaaa", "at_head": "40717a76bbbb",
                     "t": "2026-11-12T14:00:00Z", "by": rows[0]["by"]}]
    assert CQ.fold(rows) == {}                                 # a row with no submitted job creates none
    CQ.write(path, {"event": "submitted", "id": "F1-J2", "cluster": "F1-X", "session": "A1",
                    "at_head": "c1991be5aaaa", "t": "2026-11-11T21:09:00Z", "rerun_of": "F1-J1"})
    CQ.write(path, rows[0])
    assert CQ.fold(CQ.read(path))["F1-J2"].at_head == "40717a76bbbb"   # status and report read the repin
    path.write_text("".join(__import__("json").dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert tool.repin_at_start(path, job, "40717a76bbbb", lambda: "t", _carried) == "40717a76bbbb"
    assert len(CQ.read(path)) == 1                             # a retried attempt does not repin again


def test_e2_a_first_close_now_moves_to_the_tip_too(tmp_path):
    """Was `test_e2_a_first_close_keeps_its_submitted_pin`, which pinned E2's "a first close keeps its submitted
    pin". Superseded 2026-11-19 by CL-861 (Hussain via amos-assistant: "first runs at the tip, under CL-673's
    rule"; research/R-CL861-first-run-pin-and-machine-stop.md P1): a first run moves exactly as a re-run does."""
    tool, (path, job) = _tool(), _rerun(tmp_path, rerun_of=None)
    assert tool.repin_at_start(path, job, "40717a76bbbb", lambda: "t", _carried) == "40717a76bbbb"
    assert [r["from"] for r in CQ.read(path)] == ["c1991be5aaaa"]


def test_e2_a_rerun_at_the_tip_already_writes_nothing(tmp_path):
    tool, (path, job) = _tool(), _rerun(tmp_path)
    assert tool.repin_at_start(path, job, "c1991be5aaaabbbb", lambda: "t", _carried) == "c1991be5aaaa"
    assert CQ.read(path) == []


def test_e2_the_runner_starts_the_close_at_the_pin_it_was_given():
    src = (REPO / "tools" / "close_queue.py").read_text(encoding="utf-8")
    start = src[src.index("    def start(job: CQ.Job) -> dict:"):src.index("    def alive(job: CQ.Job)")]
    # CL-861: every run asks the tip (was: only `if job.rerun_of`), through the guarded lookups
    assert "pin = repin_at_start(path, job, _quiet(working_tip, live), _now," in start
    assert "clean_tree(pin" in start and '["--gates-at", pin]' in start and "job.at_head" not in start


# ------------------------------------------------------------------ E3 (CL-675): submit pins the tip
TIP, BEHIND, AHEAD = "40717a76" + "c" * 32, "447d72eb" + "d" * 32, "9999aaaa" + "e" * 32


def _anc(a, b):
    return a == BEHIND and b == TIP


def _assert_pins_tip_when_behind(pin_fn):
    assert pin_fn(None, BEHIND, TIP, _anc)[0] == TIP


def test_e3_plant_the_submit_pins_its_own_trees_head():
    with pytest.raises(AssertionError):
        _assert_pins_tip_when_behind(lambda at, tree_head, tip, anc: (at or tree_head, None))


def test_e3_twin_a_tree_behind_the_tip_pins_the_tip_and_says_so():
    tool = _tool()
    _assert_pins_tip_when_behind(tool.submit_pin)
    assert "behind" in tool.submit_pin(None, BEHIND, TIP, _anc)[1]


@pytest.mark.parametrize("at, tree_head, want_pin", [
    ("abc1234", BEHIND, "abc1234"),    # an explicit --at stands
    (None, TIP, TIP),                  # at the tip
    (None, TIP[:10], TIP[:10]),        # the same commit, spelled short
])
def test_e3_explicit_and_current_pins_are_unchanged(at, tree_head, want_pin):
    pin, said = _tool().submit_pin(at, tree_head, TIP, _anc)
    assert pin == want_pin and said is None


def test_e3_a_tree_with_commits_the_tip_lacks_is_refused_and_names_the_sync():
    pin, said = _tool().submit_pin(None, AHEAD, TIP, _anc)
    assert pin is None and "worktree.py sync" in said and "Nothing was queued" in said


def test_e3_a_refused_pin_queues_nothing(monkeypatch, capsys):
    tool = _tool()
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import handoff_check as HC
    from adaptive_apex.governance import session_binding as SB
    calls = []
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(HC, "verify", lambda *a, **k: {})
    monkeypatch.setattr(HC, "head_commit", lambda: AHEAD[:10])
    monkeypatch.setattr(AS, "current", lambda *a, **k: SimpleNamespace(session="A1", state="OPEN", key="F1-X#1"))
    monkeypatch.setattr(AS, "load", lambda *a, **k: {})
    monkeypatch.setattr(tool, "_live", lambda: REPO)
    monkeypatch.setattr(tool, "working_tip", lambda live: TIP)
    monkeypatch.setattr(tool, "_is_ancestor", _anc)
    monkeypatch.setattr(tool, "ensure_runner", lambda live=None: True)
    monkeypatch.setattr(tool.subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=AHEAD + "\n", returncode=0))
    monkeypatch.setattr(CQ, "submit", lambda *a, **k: calls.append(k) or {"id": "F1-J1"})
    assert tool.cmd_submit(SimpleNamespace(cluster="F1-X", session="A1", at=None)) == 1
    assert calls == [] and "REFUSED" in capsys.readouterr().out
