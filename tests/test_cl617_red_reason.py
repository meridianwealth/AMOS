"""F140 / CL-617: a close keeps each red's REASON, not only its node id.

`handoff_check.run_pytest` runs pytest with -rfE, whose short summary prints
`FAILED <node> - <reason>`; before this fold the match kept only the node, so
the run file carried a bare summary line and neither red of 2026-11-10's F140
close could say why it was red (both reads ended in a guess)."""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.governance import handoff_check as HC

MARK = "PLANTED-REASON-CL617"


def _scratch(tmp_path: Path, body: str) -> Path:
    d = tmp_path / "probe"
    d.mkdir()
    (d / "test_probe.py").write_text(body, encoding="utf-8")
    return d


def test_a_red_carries_pytests_own_reason(tmp_path):
    """The plant: a failing test's assertion text reaches the close."""
    d = _scratch(tmp_path, f"def test_red():\n    assert 0, {MARK!r}\n")
    ok, _tail, failed = HC.run_pytest(["test_probe.py"], d)
    assert not ok
    assert failed == ["test_probe.py::test_red"]          # the node ids are unchanged
    assert MARK in HC.red_reasons(failed)["test_probe.py::test_red"]


def test_a_green_run_carries_no_reason(tmp_path):
    """The twin: same path, healthy; nothing invented."""
    d = _scratch(tmp_path, "def test_green():\n    assert 1\n")
    ok, _tail, failed = HC.run_pytest(["test_probe.py"], d)
    assert ok and failed == [] and HC.red_reasons(failed) == {}


def test_the_named_reds_line_prints_the_reason():
    reds = {"t.py::a": "HEAD_AND_LIVE", "t.py::b": "LIVE_ONLY"}
    line = HC._named_reds(["t.py::a", "t.py::b"], reds,
                          {"t.py::a": "subprocess.TimeoutExpired: timed out after 840 seconds"})
    assert "t.py::a [" in line and "TimeoutExpired" in line
    assert "t.py::b [" in line                             # a red with no reason stays named


def test_the_named_reds_line_is_unchanged_without_reasons():
    reds = {"t.py::a": "HEAD_AND_LIVE"}
    assert HC._named_reds(["t.py::a"], reds) == f"t.py::a [{HC.READING_WORDS['HEAD_AND_LIVE']}]"


def test_a_long_reason_is_cut_and_says_so():
    long = "x" * (HC.REASON_CHARS * 3)
    line = HC._named_reds(["t.py::a"], {"t.py::a": "LIVE_ONLY"}, {"t.py::a": long})
    assert line.endswith("...") and len(line) < HC.REASON_CHARS + 120


def test_reds_without_a_reason_list_read_as_none():
    """A caller's own stub (tests_f) returns a plain list: no reasons, no error."""
    assert HC.red_reasons(["t.py::a"]) == {}
    assert HC.red_reasons(None) == {}


def test_a_long_node_id_still_carries_its_reason(tmp_path):
    """Found by running: close F148-20261110T174311Z-26 printed no reason for
    six reds. pytest drops a short-summary line's "- <reason>" when the node id
    alone fills the terminal width, and a piped run is 80 columns wide; every
    R-24 node id there is longer than that."""
    name = "test_" + "a_name_long_enough_to_fill_a_piped_terminal_line_" * 2
    d = _scratch(tmp_path, f"def {name}():\n    assert 0, {MARK!r}\n")
    ok, _tail, failed = HC.run_pytest(["test_probe.py"], d)
    assert not ok and len(failed[0]) > 80
    assert MARK in HC.red_reasons(failed)[failed[0]]
