"""F263 / CL-989: the experiment-exit register (PROVISIONAL R-CL989-2; research/R-CL989-experiment-exit.md)."""
import json
from pathlib import Path

from adaptive_apex.governance import experiment_exits as EE

ROOT = Path(__file__).resolve().parents[1]


def _store(tmp_path, rel, rows):
    p = tmp_path / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _fc_rows(start="2026-11-13"):
    return [{"kind": "figure_check", "act": "reserved", "run_id": "a", "on": start},
            {"kind": "figure_check", "act": "checked", "run_id": "a", "on": start, "cost_usd": 0.05,
             "counts": {"VERIFIED": 3, "WRONG": 1, "STALE": 0, "UNVERIFIABLE": 2}},
            {"kind": "figure_check", "act": "skipped", "on": "2026-11-21",
             "reason": "window_closed: the 7-day experiment ran 2026-11-13 to 2026-11-20"}]


def test_plant_window_ended_and_undecided_reads_due(tmp_path):
    """RED plant: the CL-989 state, an ended window with no ruling, must be raised."""
    _store(tmp_path, "data/governance/figure_checks.jsonl", _fc_rows())
    d = EE.due("2026-12-02", tmp_path, "## Addendum 1\n\nnothing.")
    assert [x.ex_id for x in d] == ["EX-FIGURE-CHECK"]
    assert d[0].ended == "2026-11-20" and d[0].days_over == 12
    assert "1 WRONG" in d[0].summary and "USD 0.050000" in d[0].summary and "1 presentation(s)" in d[0].summary
    line = EE.lines(d)
    assert len(line) == 1 and "EXPERIMENT EXIT DUE EX-FIGURE-CHECK" in line[0]


def test_twin_ruled_disposition_clears(tmp_path):
    """GREEN twin: the same store, a ledger paragraph naming the id and RULED."""
    _store(tmp_path, "data/governance/figure_checks.jsonl", _fc_rows())
    ledger = "## Addendum 1\n\n*Dated note* EX-FIGURE-CHECK RULED by Hussain: drop."
    assert EE.due("2026-12-02", tmp_path, ledger) == []
    assert EE.lines([]) == []


def test_bare_mention_does_not_clear(tmp_path):
    _store(tmp_path, "data/governance/figure_checks.jsonl", _fc_rows())
    ledger = "## Addendum 1\n\nEX-FIGURE-CHECK raised to the coordinator.\n\nRULED: something else."
    assert [x.ex_id for x in EE.due("2026-12-02", tmp_path, ledger)] == ["EX-FIGURE-CHECK"]


def test_window_not_ended_and_empty_store_not_due(tmp_path):
    _store(tmp_path, "data/governance/figure_checks.jsonl", _fc_rows())
    assert EE.due("2026-11-19", tmp_path, "") == []
    assert EE.due("2026-12-02", tmp_path / "nowhere", "") == []


def test_stop_report_summary(tmp_path):
    rows = [{"kind": "coordinator_check", "act": "would_block", "mode": "report", "on": "2026-11-13",
             "at": "2026-11-13T18:43:57+00:00"},
            {"kind": "coordinator_check", "act": "would_note", "mode": "report", "on": "2026-11-14",
             "at": "2026-11-14T09:00:00+00:00"}]
    _store(tmp_path, "data/governance/coordinator_checks.jsonl", rows)
    d = EE.due("2026-12-02", tmp_path, "")
    assert [x.ex_id for x in d] == ["EX-COORD-STOP-REPORT"]
    assert "1 would-block and 1 would-note" in d[0].summary and "mode(s) report" in d[0].summary


def test_spend_counts_each_run_once():
    rows = _fc_rows() + [{"kind": "figure_check", "act": "reserved", "run_id": "b", "on": "2026-11-14"}]
    assert EE.spend(rows, 0.046) == 0.096


def test_receipt_amber_and_shadow(tmp_path):
    _store(tmp_path, "data/governance/figure_checks.jsonl", _fc_rows())
    assert EE.receipt("2026-12-02", tmp_path, "", shadow=False).outcome == "AMBER"
    r = EE.receipt("2026-12-02", tmp_path, "", shadow=True)
    assert r.outcome == "SKIPPED" and "would read AMBER" in r.detail
    assert EE.receipt("2026-11-19", tmp_path, "", shadow=False).outcome == "GREEN"


def test_census_no_undeclared_windowed_module():
    """Under-collection guard: a new hook or governance module with a window or a report/block mode pair
    must be declared in EXPERIMENTS or exempted by name with its reason."""
    assert EE.census(str(ROOT)) == []
    for e in EE.EXPERIMENTS:
        assert (ROOT / e.source).exists(), e.source
    for rel in EE.EXEMPT:
        assert (ROOT / rel).exists(), rel


def test_census_finds_a_planted_undeclared_window(tmp_path):
    (tmp_path / "tools" / "hooks").mkdir(parents=True)
    (tmp_path / "adaptive_apex" / "governance").mkdir(parents=True)
    (tmp_path / "tools" / "hooks" / "new_trial.py").write_text("WINDOW_DAYS = 7\n", encoding="utf-8")
    assert EE.census(str(tmp_path)) == ["tools/hooks/new_trial.py"]


def _hook():
    import importlib.util
    spec = importlib.util.spec_from_file_location("session_start_cl989", ROOT / "tools" / "hooks" / "session_start.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_session_start_raises_due_exit_to_the_coordinator_only(tmp_path, monkeypatch):
    """Plant: the CL-989 state reaches amos-assistant's session start as one line; twin: any other session,
    and a RULED ledger, see none."""
    from adaptive_apex.governance import live_root
    _store(tmp_path, "data/governance/figure_checks.jsonl", _fc_rows())
    (tmp_path / "MILESTONE_LEDGER.md").write_text("## Addendum 1\n\nnothing.\n", encoding="utf-8")
    monkeypatch.setattr(live_root, "live_root", lambda p: str(tmp_path))
    hook = _hook()
    got = hook.experiment_exit_lines("amos-assistant", str(tmp_path), "2026-12-02")
    assert len(got) == 1 and got[0].startswith("EXPERIMENT EXIT DUE EX-FIGURE-CHECK")
    assert hook.experiment_exit_lines("A15", str(tmp_path), "2026-12-02") == []
    (tmp_path / "MILESTONE_LEDGER.md").write_text("## Addendum 1\n\nEX-FIGURE-CHECK RULED by Hussain: drop.\n",
                                                  encoding="utf-8")
    assert hook.experiment_exit_lines("amos-assistant", str(tmp_path), "2026-12-02") == []


def test_a_note_describing_the_rule_does_not_clear(tmp_path):
    """Trial 2's plant P4, as it happened: addendum 1526 named both ids and RULED in one paragraph."""
    _store(tmp_path, "data/governance/figure_checks.jsonl", _fc_rows())
    ledger = ("## Addendum 1\n\n`EXPERIMENTS` declares `EX-FIGURE-CHECK` and `EX-COORD-STOP-REPORT`; a line "
              "clears when a ledger paragraph names the id AND says RULED.")
    assert [x.ex_id for x in EE.due("2026-12-02", tmp_path, ledger)] == ["EX-FIGURE-CHECK"]
