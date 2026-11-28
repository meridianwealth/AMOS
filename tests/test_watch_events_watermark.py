"""The operator watchers' --state watermark.

WHY THIS FILE EXISTS. `--state` was added on 2026-09-17 so that a monitor
which must be RE-ARMED every 30 minutes does not reprint its baseline on
every arm and bury a real event in its own noise. The first version wrote
the watermark ONCE, at arm time. That is not enough, and it failed in use
within the hour: the targeting watcher reported a genuine table change,
advanced its in-memory digest, left the FILE holding the startup value,
and the next arm re-reported the same change as "CHANGED WHILE
UNWATCHED". The operator was told twice about one event, which is the
exact failure --state existed to prevent.

So the contract these tests pin is two-sided, and BOTH sides are needed:
  * an arm whose watermark matches says NOTHING;
  * a watermark that MOVES is written down at the moment it moves, not
    only at the next arm.

`test_a_live_event_is_not_re_reported_by_the_next_arm` is the regression
proper — it fails against the arm-time-only version.
"""

from __future__ import annotations

import json
import pathlib



import pytest

from scripts import watch_events


def _read(state: pathlib.Path):
    return json.loads(state.read_text(encoding="utf-8"))


def test_no_state_path_always_speaks(capsys):
    """The pre-existing contract is untouched when --state is absent."""
    watch_events._baseline("", "pass", 12, "[baseline] 12", "moved from {prior}")
    watch_events._baseline("", "pass", 12, "[baseline] 12", "moved from {prior}")
    assert capsys.readouterr().out.count("[baseline] 12") == 2


def test_first_arm_speaks_and_writes_the_watermark(tmp_path, capsys):
    state = tmp_path / "w.json"
    watch_events._baseline(str(state), "pass", 12,
                           "[baseline] 12", "moved from {prior}")
    assert "[baseline] 12" in capsys.readouterr().out
    assert _read(state) == {"pass": 12}


def test_rearm_on_an_unchanged_watermark_says_nothing(tmp_path, capsys):
    state = tmp_path / "w.json"
    watch_events._baseline(str(state), "pass", 12, "[baseline] 12", "moved")
    capsys.readouterr()
    watch_events._baseline(str(state), "pass", 12, "[baseline] 12", "moved")
    assert capsys.readouterr().out == ""


def test_rearm_on_a_moved_watermark_reports_the_move(tmp_path, capsys):
    """The gap between arms is the one thing suppression could hide."""
    state = tmp_path / "w.json"
    state.write_text(json.dumps({"pass": 12}), encoding="utf-8")
    watch_events._baseline(str(state), "pass", 13,
                           "[baseline] 13", "MOVED WHILE UNWATCHED: {prior} -> 13")
    assert "MOVED WHILE UNWATCHED: 12 -> 13" in capsys.readouterr().out


def test_an_unreadable_state_file_is_treated_as_absent(tmp_path, capsys):
    """A corrupt watermark must not silence the watcher."""
    state = tmp_path / "w.json"
    state.write_text("{not json", encoding="utf-8")
    watch_events._baseline(str(state), "pass", 12, "[baseline] 12", "moved")
    assert "[baseline] 12" in capsys.readouterr().out


def test_a_live_event_is_not_re_reported_by_the_next_arm(tmp_path, capsys,
                                                         monkeypatch):
    """THE REGRESSION (2026-09-18).

    Arm the watcher, let a pass row land so it emits a live event, then
    arm a SECOND watcher against the same state file. The second arm must
    be SILENT, because the first wrote the advanced watermark down at the
    moment it moved. Against the arm-time-only version the second arm
    prints "ARRIVED WHILE UNWATCHED" and this fails.

    Driven through `_pass_tick` rather than the `while True` loop: a
    thread running an endless loop outlives the test, and when
    monkeypatch restores the module constant at teardown that stray
    thread starts reporting the REAL ledger into another test's output.
    That happened, and it is why the loop body is a separate function.
    """
    passes = tmp_path / "bg_passes.jsonl"
    passes.write_text(json.dumps({"strategy_id": "S-1"}) + "\n", encoding="utf-8")
    state = tmp_path / "w.json"
    monkeypatch.setattr(watch_events, "PASSES", passes)

    seen = len(watch_events._rows(passes))
    watch_events._baseline(str(state), "pass", seen,
                           f"[baseline] {seen}", "moved from {prior}")
    assert _read(state) == {"pass": 1}, "arm did not write its watermark"
    capsys.readouterr()

    with passes.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"strategy_id": "S-2"}) + "\n")
    seen = watch_events._pass_tick(seen, str(state))

    assert seen == 2
    assert "S-2" in capsys.readouterr().out, \
        "the live event itself must still be reported once"
    assert _read(state) == {"pass": 2}, \
        "the watermark was not written when it MOVED — the 2026-09-18 defect"

    watch_events._baseline(str(state), "pass", 2,
                           "[baseline] 2", "ARRIVED WHILE UNWATCHED: {prior}")
    assert capsys.readouterr().out == "", \
        "the next arm re-reported an event the operator was already told about"


def test_a_quiet_tick_writes_nothing_and_says_nothing(tmp_path, capsys,
                                                      monkeypatch):
    """The watermark file must not be rewritten on every poll."""
    passes = tmp_path / "bg_passes.jsonl"
    passes.write_text(json.dumps({"strategy_id": "S-1"}) + "\n", encoding="utf-8")
    state = tmp_path / "w.json"
    monkeypatch.setattr(watch_events, "PASSES", passes)

    watch_events._persist(str(state), "pass", 1)
    stamp = state.stat().st_mtime_ns
    assert watch_events._pass_tick(1, str(state)) == 1
    assert capsys.readouterr().out == ""
    assert state.stat().st_mtime_ns == stamp


def test_targeting_tick_persists_the_digest_when_the_table_is_rewritten(
        tmp_path, capsys, monkeypatch):
    """The same contract on the watcher the defect was found in."""
    table = tmp_path / "targeting_table.json"
    table.write_text(json.dumps(
        {"generated_on": "2026-09-17",
         "rows": [{"instrument": "AMD.US"}]}), encoding="utf-8")
    state = tmp_path / "w.json"
    monkeypatch.setattr(watch_events, "TABLE", table)

    digest, names, _ = watch_events._table_state()
    watch_events._baseline(str(state), "targeting", digest, "armed", "moved")
    capsys.readouterr()

    table.write_text(json.dumps(
        {"generated_on": "2026-09-18",
         "rows": [{"instrument": "AMD.US"}, {"instrument": "ABBN.SW"}]}),
        encoding="utf-8")
    digest, names = watch_events._targeting_tick(digest, names, str(state))

    assert "TARGETING TABLE CHANGED" in capsys.readouterr().out
    assert _read(state) == {"targeting": digest}
    watch_events._baseline(str(state), "targeting", digest, "armed",
                           "CHANGED WHILE UNWATCHED: {prior}")
    assert capsys.readouterr().out == ""


def test_red_tick_persists_the_count_when_receipts_land(tmp_path, capsys,
                                                        monkeypatch):
    ledger = tmp_path / "harness_ledger.jsonl"
    ledger.write_text(json.dumps({"outcome": "GREEN"}) + "\n", encoding="utf-8")
    state = tmp_path / "w.json"
    monkeypatch.setattr(watch_events, "LEDGER", ledger)

    watch_events._baseline(str(state), "red", 0, "armed", "moved")
    capsys.readouterr()
    with ledger.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"outcome": "RED", "question_id": "Q26.P1",
                             "detail": "funnel starving"}) + "\n")

    assert watch_events._red_tick(0, str(state)) == 1
    assert "Q26.P1" in capsys.readouterr().out
    assert _read(state) == {"red": 1}
    watch_events._baseline(str(state), "red", 1, "armed",
                           "MOVED WHILE UNWATCHED: {prior}")
    assert capsys.readouterr().out == ""


def test_persist_is_a_no_op_without_a_state_path(tmp_path):
    """No --state means nothing is written, anywhere."""
    watch_events._persist("", "pass", 5)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("key", ["red", "targeting", "pass"])
def test_each_mode_keys_its_own_watermark(tmp_path, key, capsys):
    """Three watchers, three state files, no cross-talk on a shared key."""
    state = tmp_path / f"{key}.json"
    watch_events._persist(str(state), key, "v1")
    assert _read(state) == {key: "v1"}
    watch_events._baseline(str(state), key, "v1", "spoke", "moved")
    assert capsys.readouterr().out == ""
