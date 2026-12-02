"""F142 / CL-996: `scripts/mc_cl577_rule_programme.py` read RED in every nightly promotion since 2026-11-21.

The cause, measured 2026-12-02 (research/R-CL996-cl577-gate-register-drift.md):
  * I5 pinned two STATES of the register: "1d fx owes RESEARCH" and "1h crypto is CLOSED". Wave 3 (111def18,
    2026-11-18) admitted abnormal_fall_fx on fx 1d and 8h, and wave 4 closed the rest, so the register a ruling
    moved could never read GREEN again. I5 now checks the RULE ("every short cell owes work") on the live register
    and proves the rule on a planted register with an empty cell, so a ruled register change cannot red it and a
    broken `owed` still does (plant --plant noowe).
  * I1 and I4 read "checked 0" / "no listing record" only where the gate's world is absent (a worktree has no
    data/cache): on the live stores both read OK. The gate now says so and exits release_gates.HARNESS_ERROR_RC
    (ERROR, still failing) instead of a RED that names the rule programme.

Plants read RED on HEAD ed6ca500/88437fee; twins read GREEN on both.
"""
from __future__ import annotations

import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import scripts.mc_cl577_rule_programme as g  # noqa: E402
from adaptive_apex.governance import release_gates as RG  # noqa: E402
from adaptive_apex.research import rule_programme as rp  # noqa: E402

_SHORT_DOC = {"target_designed_per_cell": 2, "target_basis": "planted", "candidates": [
    {"id": "P1", "structure": "S1", "state": "ADMITTED", "dated": "2026-12-02", "markets": ["equity"],
     "intervals": ["1d"], "family": "planted_family", "evidence": "planted"}]}


# ---------------------------------------------------------------------------------------------- plants (RED on HEAD)
def test_i5_reads_the_ruled_register_green():
    """PLANT: the committed register, every cell FULL or CLOSED since wave 4, reads GREEN on I5."""
    ok, res = g.i5_register(None)
    assert ok, res


def test_i5_proves_an_empty_cell_owes_research_on_a_planted_register():
    """PLANT: the rule "an empty cell owes research" is checked on a planted register, since the live one has no
    empty cell left to check it on."""
    ok, res = g.i5_register(None)
    assert "RESEARCH 1d fx" in res["planted_owed"], res
    assert res["planted_unaccounted"] == [], res


def test_i5_names_a_short_live_cell_that_owes_nothing(monkeypatch):
    """PLANT: a live register with a short cell, and an `owed` that forgets it, reads RED with the cell named."""
    monkeypatch.setattr(rp, "load", lambda root=".": rp.programme_from(_SHORT_DOC))
    monkeypatch.setattr(rp, "owed", lambda prog, holds=None: ())
    ok, res = g.i5_register(None)
    assert not ok
    assert "1d fx" in res["unaccounted"], res


def test_an_absent_world_is_named_not_read_as_the_rule_programme(monkeypatch):
    """PLANT: with no bars under data/cache (a worktree), the gate exits the harness code and names the cause."""
    monkeypatch.setattr(g, "_bars", lambda sym, n=1500: [])
    why = g.absent_world()
    assert why and "no daily bars" in why, why


def test_main_exits_the_harness_code_on_an_absent_world(monkeypatch, capsys):
    monkeypatch.setattr(g, "absent_world", lambda: "no daily bars for SPY.US under data/cache")
    assert g.main([]) == RG.HARNESS_ERROR_RC
    assert "VERDICT ERROR" in capsys.readouterr().out


# ---------------------------------------------------------------------------------------------- twins (GREEN on both)
def test_i5_still_reads_red_when_a_refused_structure_may_return():
    ok, _ = g.i5_register("reprop")
    assert not ok


def test_i5_reads_red_when_owed_forgets_a_short_cell():
    """The new plant: `owed` returns nothing, so the planted empty cell owes nothing and I5 reads RED."""
    ok, res = g.i5_register("noowe")
    assert not ok, res


def test_a_present_world_is_not_named_absent(monkeypatch):
    monkeypatch.setattr(g, "_bars", lambda sym, n=1500: [("2026-12-01", 1.0)] * 300)
    from adaptive_apex.series import range_input as ri
    monkeypatch.setattr(ri, "_venues", lambda: {"SPY": {"exchange": "NYSE ARCA", "type": "ETF"}})
    assert g.absent_world() is None


@pytest.mark.parametrize("plant", ["noowe"])
def test_the_new_plant_is_registered(plant):
    assert any(f"--plant {plant}" in line for line in g.R24["red"])
