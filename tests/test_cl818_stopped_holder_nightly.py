"""F91 / CL-818: the nightly names a hand held by a session that is not running (STOPPED_HOLDER).
research/R-CL818-826-843-dead-holders-and-move-correction.md, differential 1(a), guarded.

Before this, `stall_reader` read STOPPED_HOLDER only when the coordinator acted, and the nightly's KINDS had
no dead-holder kind: a dead single hand surfaced only as STALL after three run days.
"""
from __future__ import annotations

from adaptive_apex.governance import assignments as AS
from adaptive_apex.health import assignment_health as AH

DEAD = "adaptive-apex-oneclick-prod-0d"


def _state(tmp_path):
    AS.hand("F139-SUITE-TIME-ONE-RUNNER", DEAD, by="a", on="2026-11-11", rows=["CL-554"], root=tmp_path)
    AS.hand("F91-SESSION-ACCOUNTABILITY", "A2", by="a", on="2026-11-13", rows=["CL-818"], root=tmp_path)
    AS.hand("F22-HARNESS-HYGIENE", "A5", by="a", on="2026-11-13", rows=["CL-830"], root=tmp_path)
    AS.hand("F05-SPAWN-ROUTE", "adaptive-apex-oneclick-prod-2f", by="a", on="2026-11-01", rows=["CL-9"],
            root=tmp_path)
    AS.close("F05-SPAWN-ROUTE", by="a", on="2026-11-02", verdict={"passed": True, "missing": []},
             root=tmp_path)
    return AS.load(tmp_path)


def test_plant_a_hand_held_by_a_session_not_running_is_named(tmp_path):
    f = AH.stopped_holder_findings(_state(tmp_path), {"A2": "LIVE", "A5": "UNREAD"})
    assert [(x["kind"], x["cluster"], x["session"]) for x in f] == [
        ("STOPPED_HOLDER", "F139-SUITE-TIME-ONE-RUNNER", DEAD)]
    assert "does not read as running" in f[0]["detail"] and "STOPPED_HOLDER" in AH.KINDS


def test_twin_running_and_unread_holders_and_closed_hands_are_silent(tmp_path):
    st = _state(tmp_path)
    reg = {"A2": "LIVE", "A5": "UNREAD", "prod-0d": "LIVE"}      # the short name, as the registry carries it
    assert AH.stopped_holder_findings(st, reg) == []


def test_plant_no_live_entry_reads_unmeasured_and_names_nothing(tmp_path):
    st = _state(tmp_path)
    for reg in (None, {}, {"A2": "UNREAD", "A5": "UNREAD"}):
        assert AH.stopped_holder_findings(st, reg) == [], reg
