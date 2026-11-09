"""F144 / CL-583: a close-only hand's carried builder no longer hides a
builder who reported after it; a report may name the hand it covers.

Plants go RED on the shipped code before this fold (the carry returned first);
each has a twin that must stay as it was."""
from types import SimpleNamespace

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import handoff_check as HC
from tests.test_f91_session_accountability import KEY, _q7_ledger


def _report(led, session, on, names="addendum 901", for_hand=None):
    kw = {"for_hand": for_hand} if for_hand else {}
    AS.record_handoff(KEY, session, on=on, by="a", root=led, board=[KEY],
                      sections={s: (names if s == "landed" else "none") for s in AS.SECTIONS}, **kw)


def _f10_shape(led, *, late_report=True):
    """s0 builds and reports; s1 builds and is released unreported; s2 is
    handed close-only (the board stamps s0, the only reporter then); s1's
    report arrives after the close-only hand (section 28.F's report file)."""
    AS.hand(KEY, "s0", by="a", on="2026-11-01", rows=["CL-901"], root=led)
    _report(led, "s0", "2026-11-01", names="addendum 900")
    AS.close(KEY, by="a", on="2026-11-02", verdict={"passed": False}, root=led, why="re-hand")
    AS.hand(KEY, "s1", by="a", on="2026-11-02", rows=[], root=led)
    AS.close(KEY, by="a", on="2026-11-03", verdict={"passed": False}, root=led, why="re-hand")
    AS.hand(KEY, "s2", by="a", on="2026-11-03", rows=[], root=led, close_only=True)
    if late_report:
        _report(led, "s1", "2026-11-04")


def test_plant_a_builder_who_reports_after_the_close_only_hand_is_found(tmp_path):
    led = tmp_path / "led"
    _f10_shape(led)
    a = AS.current(KEY, root=led)
    assert (a.built_by, a.built_on) == ("s0", "2026-11-01")      # the stamp, made before s1 reported
    assert AS.builder_of(KEY, led) == ("s1", "2026-11-02")


def test_twin_with_no_late_report_the_builder_is_the_stamp(tmp_path):
    led = tmp_path / "led"
    _f10_shape(led, late_report=False)
    assert AS.builder_of(KEY, led) == ("s0", "2026-11-01")


def test_plant_the_verifier_reads_the_re_resolved_builder_and_names_the_stamp(tmp_path):
    led = tmp_path / "led"
    _f10_shape(led)
    v = HC.verify(KEY, state=AS.load(led), open_rows=set(),
                  clusters={KEY: SimpleNamespace(key=KEY, rows=("901",), files=("pkg.py",))},
                  ledger=_q7_ledger(), handoff_rows=AS.handoffs(led), known_cl=lambda i: True,
                  is_commit_f=lambda t: t in ("a1b2c3d", "e5f6a7b"), is_ancestor_f=lambda t: True,
                  select_f=lambda f, extra=(): ["tests/test_q.py"], exists_f=lambda t: True,
                  at_head_f=lambda fs: (True, []), tests_f=lambda ts: (True, "ok", []),
                  open_rows_f=lambda: {})
    assert v["close_only"].startswith("built by s1 (handed 2026-11-02)"), v["close_only"]
    assert "the hand stamped s0" in v["close_only"], v["close_only"]
    assert v["checks"]["A"][0] and "addendum 901" in v["checks"]["A"][1], v["checks"]["A"]
    assert v["checks"]["H"][0], v["checks"]["H"]


def test_a_close_only_session_that_reports_is_never_the_builder(tmp_path):
    led = tmp_path / "led"
    _f10_shape(led, late_report=False)
    _report(led, "s2", "2026-11-05")                              # the closer's own report
    assert AS.builder_of(KEY, led) == ("s0", "2026-11-01")


def test_plant_a_named_report_attributes_to_its_own_hand(tmp_path):
    led = tmp_path / "led"
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=[], root=led)
    AS.close(KEY, by="a", on="2026-11-02", verdict={"passed": False}, root=led, why="x")
    AS.hand(KEY, "s1", by="a", on="2026-11-03", rows=[], root=led)   # held again, built nothing
    AS.close(KEY, by="a", on="2026-11-04", verdict={"passed": False}, root=led, why="x")
    _report(led, "s1", "2026-11-04", for_hand="2026-11-01")
    assert AS.builder_of(KEY, led) == ("s1", "2026-11-01")


def test_twin_an_unnamed_report_keeps_addendum_8s_rule(tmp_path):
    led = tmp_path / "led"
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=[], root=led)
    AS.close(KEY, by="a", on="2026-11-02", verdict={"passed": False}, root=led, why="x")
    AS.hand(KEY, "s1", by="a", on="2026-11-03", rows=[], root=led)
    AS.close(KEY, by="a", on="2026-11-04", verdict={"passed": False}, root=led, why="x")
    _report(led, "s1", "2026-11-04")
    assert AS.builder_of(KEY, led) == ("s1", "2026-11-03")       # the stated ambiguity, unchanged


def test_a_report_naming_a_hand_the_session_never_held_is_refused(tmp_path):
    led = tmp_path / "led"
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=[], root=led)
    with pytest.raises(AS.AssignmentRefused, match="holds no ordinary hand"):
        _report(led, "s1", "2026-11-02", for_hand="2026-10-30")
    assert AS.handoffs(led) == []
