"""F03 / CL-1441: a bare screening-register key speaks for a suffixed listing
only where that listing is the ONE listing of its base the reader can see.

`screening_stage.resolve` tried `sym.split(".")[0]` for any suffixed listing, so
a bare row written for one listing (ISUS, a London fund; SPY, a US fund) was
read for every listing sharing the base, across exchanges and issuers (SU.PA is
Schneider Electric, SU.TO Suncor). Research: research/R-F03-11-bare-key-and-fx-session.md.

Plants are RED on the tree before the build; twins are GREEN on both.
"""
from __future__ import annotations

import pytest

from adaptive_apex.research import screening_stage as ss


def _reg(**rows):
    return {k: {"instrument": k, "verdict": v, "basis": f"plant {k}"} for k, v in rows.items()}


# ───────────────────────────── plants: a namesake is not read across listings

def test_plant_a_bare_FAIL_is_not_read_for_a_namesake_listing():
    scr = ss.resolve("SU.PA", {}, register=_reg(SU="FAIL"), listings={"SU.PA", "SU.TO"})
    assert scr.status != ss.FAIL, "SU's row was never a screen of Schneider Electric"
    assert scr.creation_allowed


def test_plant_a_bare_PASS_does_not_admit_a_namesake_to_testing():
    scr = ss.resolve("SU.TO", {}, register=_reg(SU="PASS"), listings={"SU.PA", "SU.TO"})
    assert scr.status != ss.PASS
    assert not scr.testing_allowed and scr.testing_held


def test_plant_the_refused_read_names_the_bare_key_and_the_namesakes():
    scr = ss.resolve("SU.PA", {}, register=_reg(SU="PASS"), listings={"SU.PA", "SU.TO"})
    assert "SU" in scr.detail and "SU.TO" in scr.detail


def test_plant_a_suffixed_register_key_is_a_namesake_without_a_listing_set():
    """With no listing set, the register's own keys are what the reader sees."""
    scr = ss.resolve("SU.PA", {}, register=_reg(SU="PASS", **{"SU.TO": "FAIL"}))
    assert scr.status != ss.PASS


def test_plant_the_forward_hold_passes_the_universe(monkeypatch, tmp_path):
    from adaptive_apex.testing import forward_holds as fh
    monkeypatch.setattr(fh, "_universe", lambda root: {"SU.PA": {}, "SU.TO": {}})
    monkeypatch.setattr(ss, "read_register", lambda path: _reg(SU="PASS"))
    held = fh.screening_held([{"strategy_id": "S-1", "instrument": "SU.PA"}], root=str(tmp_path))
    assert "S-1" in held, "an unscreened namesake must be held WAITING ON SCREENING"


def test_plant_pass_equities_reads_the_universe_as_its_listing_set():
    from adaptive_apex.research import family_scope as fs
    uni = {"equities_singles": [{"symbol": "SU.PA", "sector": "Industrials"},
                                {"symbol": "SU.TO", "sector": "Energy"}]}
    assert fs.pass_equities(uni, _reg(SU="PASS")) == ()


# ───────────────────────────── twins: the reads the fallback was written for

def test_twin_one_listing_of_the_base_still_reads_the_bare_row():
    scr = ss.resolve("SPY.US", {}, register=_reg(SPY="FAIL", **{"AAPL.US": "PASS"}))
    assert scr.status == ss.FAIL and scr.source == "register"
    assert not scr.creation_allowed


def test_twin_a_listing_with_its_own_row_reads_its_own_row():
    scr = ss.resolve("SU.TO", {}, register=_reg(SU="PASS", **{"SU.TO": "FAIL"}))
    assert scr.status == ss.FAIL


def test_twin_a_bare_instrument_reads_its_bare_row():
    scr = ss.resolve("ISUS", {}, register=_reg(ISUS="PASS"))
    assert scr.status == ss.PASS


def test_plant_the_universe_string_answers_when_the_bare_read_is_refused():
    scr = ss.resolve("SU.PA", {"screening": "PASS - screened 2026"}, register=_reg(SU="FAIL"),
                     listings={"SU.PA", "SU.TO"})
    assert scr.status == ss.PASS and scr.source == "universe"


@pytest.mark.parametrize("sym", ["SPY.US", "ISUS.LSE"])
def test_twin_without_a_listing_set_a_lone_listing_reads_the_bare_row(sym):
    reg = _reg(SPY="FAIL", ISUS="PASS")
    assert ss.resolve(sym, {}, register=reg).source == "register"
