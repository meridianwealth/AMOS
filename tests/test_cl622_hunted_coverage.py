"""F142 / CL-622 — the rule programme's coverage counts only the rules the hunt runs.

`rule_programme.coverage` counted every ADMITTED candidate on a cell, so nr7_close, paused from data day
2026-11-10 (R-CL614-1, `rule_library.PAUSED`), read as a designed rule on daily equities. The plant is that
reading; the twins are what must not move: a register with nothing held reads as before, a pause dated after the
day asked holds nothing, and the CL-577 gate's own reading of daily equities (FULL) stands, because opex_week and
rsi2_trend are two hunted rules there. `scripts/mc_cl622_hunted_coverage.py` checks the same over seeded worlds.
"""

from __future__ import annotations

import pytest

from adaptive_apex.research import family_scope as fs
from adaptive_apex.research import rule_library as rl
from adaptive_apex.research import rule_programme as rp


def _doc(*cands, target=2):
    return {"target_designed_per_cell": target, "target_basis": "a reason", "candidates": list(cands)}


def _adm(cid, family, markets=("equity",), intervals=("1d",)):
    return {"id": cid, "structure": f"s-{cid}", "family": family, "state": "ADMITTED", "dated": "2026-11-06",
            "markets": list(markets), "intervals": list(intervals), "evidence": "e"}


def _cell(prog, iv, m, holds=None):
    return {(c.interval, c.market): c for c in rp.coverage(prog, holds=holds)}[(iv, m)]


def test_plant_a_held_family_is_not_counted_as_designed():
    prog = rp.programme_from(_doc(_adm("A", "fam_a"), _adm("B", "fam_b")))
    cell = _cell(prog, "1d", "equity", holds={"fam_b": "paused (planted)"})
    assert cell.designed == ("fam_a",)
    assert cell.state == rp.THIN
    assert cell.held == (("fam_b", "paused (planted)"),)


def test_twin_nothing_held_reads_as_the_admitted_fold():
    prog = rp.programme_from(_doc(_adm("A", "fam_a"), _adm("B", "fam_b")))
    for holds in (None, {}):
        cell = _cell(prog, "1d", "equity", holds=holds)
        assert cell.designed == ("fam_a", "fam_b") and cell.state == rp.FULL and cell.held == ()


def test_a_short_cell_owes_the_held_rule_by_name_and_reason():
    prog = rp.programme_from(_doc(_adm("A", "fam_a"), _adm("B", "fam_b")))
    work = [o for o in rp.owed(prog, holds={"fam_b": "reopens when X"})
            if (o.interval, o.market) == ("1d", "equity")]
    assert len(work) == 1 and work[0].act == "RESEARCH"
    assert "fam_b" in work[0].detail and "reopens when X" in work[0].detail


def test_the_shipped_pause_holds_nr7_from_its_data_day_and_not_before():
    prog = rp.load(".")
    after = rp.hunt_holds(prog, "2026-11-10", root=".")
    before = rp.hunt_holds(prog, "2026-11-06", root=".")
    assert "nr7_close" in after and "R-CL614-1" in after["nr7_close"]
    assert "nr7_close" not in before
    cell = _cell(prog, "1d", "equity", holds=after)
    assert cell.designed == ("opex_week", "rsi2_trend")
    assert cell.state == rp.FULL            # the CL-577 gate's I5 reading, unmoved
    assert [f for f, _ in cell.held] == ["nr7_close"]
    assert "nr7_close" in _cell(prog, "1d", "equity", holds=before).designed


def test_every_admitted_family_is_wired_so_only_the_pause_holds_today():
    holds = rp.hunt_holds(rp.load("."), "2026-11-11", root=".")
    assert set(holds) == set(f for f in rl.PAUSED), holds


def test_an_unwired_family_is_held_with_what_it_misses(monkeypatch):
    monkeypatch.setattr(rp, "wiring_gaps", lambda family, root=".": ["loop_background.EFFECTS"]
                        if family == "fam_b" else [])
    prog = rp.programme_from(_doc(_adm("A", "fam_a"), _adm("B", "fam_b")))
    holds = rp.hunt_holds(prog, "2026-11-11", root=".")
    assert holds == {"fam_b": "not hunted: missing from loop_background.EFFECTS"}
    assert rp.hunt_holds(prog, "2026-11-11", root=".", wiring=False) == {}


def test_every_pause_is_one_the_hunt_applies():
    for family in rl.PAUSED:
        assert family in fs.PROGRAMME_FAMILIES, family


def test_a_pause_the_hunt_would_not_apply_is_refused(monkeypatch):
    monkeypatch.setitem(rl.PAUSED, "rsi2_trend", {"from": "2026-11-01", "why": "w", "reopen_when": "r"})
    with pytest.raises(rp.ProgrammeMisuse, match="rsi2_trend"):
        rp.hunt_holds(rp.load("."), "2026-11-11", root=".", wiring=False)


def test_the_line_says_when_the_hunt_state_was_not_read():
    prog = rp.load(".")
    assert "hunt state not read" in rp.summary_line(prog)
    line = rp.summary_line(prog, holds=rp.hunt_holds(prog, "2026-11-11", root="."), as_of="2026-11-11")
    assert "hunted as of 2026-11-11" in line and "1 held (nr7_close)" in line


def test_a_holds_entry_naming_no_admitted_family_is_refused():
    prog = rp.programme_from(_doc(_adm("A", "fam_a")))
    with pytest.raises(rp.ProgrammeMisuse, match="ghost"):
        rp.coverage(prog, holds={"ghost": "x"})
