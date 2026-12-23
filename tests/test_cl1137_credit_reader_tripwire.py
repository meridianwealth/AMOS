"""F283 / CL-1137 (session A2): the tripwire on the return router's unread credits.

`router_credits.jsonl` has no reader, and two research rounds found none
should be built yet (research/R-CL1134-router-maturation-legs.md sections 5
to 8). These tests pin the tripwire that re-opens that research when a group
holds INFORMING_COUNT matured outcomes (grade D, A13's e4), and one test reads
the LIVE store (declared in tests/live_state_tests.json) and turns RED then.
"""
from __future__ import annotations

import json
from pathlib import Path

from adaptive_apex.prospecting import credit_reader_tripwire as tw

ROOT = Path(__file__).resolve().parents[1]


def _row(on, groups):
    """A router_credits row: groups = {patch: [strategy ids]}."""
    return {"boundary_on": on, "credits": {
        g: {"raw": 0.0, "shrunk": 0.0, "n_outcomes": len(ids), "basis": "",
            "members": [{"strategy_id": s, "contribution": 0.0, "strength": 1.0}
                        for s in ids]}
        for g, ids in groups.items()}}


def test_plant_a_group_at_the_informing_count_trips():
    """RED plant: 13 distinct matured strategies in one group trip the wire."""
    rows = [_row("2029-01-01", {"equity/US/semis": [f"S-{i}" for i in range(13)],
                                "crypto/L1": ["S-x"]})]
    rep = tw.reading(rows)
    assert rep["tripped"] == ["equity/US/semis"]
    assert "CL-1137 TRIPWIRE" in tw.message(rep)


def test_twin_one_short_of_the_count_is_quiet_with_its_reason():
    """GREEN twin: the same path at 12 stays quiet and says why."""
    rows = [_row("2029-01-01", {"equity/US/semis": [f"S-{i}" for i in range(12)]})]
    rep = tw.reading(rows)
    assert rep["tripped"] == []
    assert "12 matured outcome(s) < 13" in rep["quiet_because"]


def test_a_strategy_routed_again_at_a_later_boundary_counts_once():
    """recorded_outcomes routes every MATURED strategy again at each later
    boundary, so summing n_outcomes over rows would trip on repeats."""
    ids = [f"S-{i}" for i in range(7)]
    rows = [_row("2029-01-01", {"g": ids}), _row("2029-04-01", {"g": ids})]
    assert sum(r["credits"]["g"]["n_outcomes"] for r in rows) == 14
    rep = tw.reading(rows)
    assert rep["by_group"] == {"g": 7} and rep["tripped"] == []


def test_distinct_strategies_accrue_across_boundaries():
    rows = [_row("2029-01-01", {"g": [f"S-{i}" for i in range(7)]}),
            _row("2029-04-01", {"g": [f"S-{i}" for i in range(13)]})]
    assert tw.reading(rows)["tripped"] == ["g"]


def test_a_row_without_members_counts_its_n_outcomes_never_summed():
    rows = [{"boundary_on": "2029-01-01", "credits": {"g": {"n_outcomes": 9}}},
            {"boundary_on": "2029-04-01", "credits": {"g": {"n_outcomes": 9}}}]
    assert tw.reading(rows)["by_group"] == {"g": 9}


def test_absent_store_is_quiet_with_its_reason_never_a_measured_zero(tmp_path):
    rows = tw.read_rows(tmp_path / "router_credits.jsonl")
    assert rows is None
    rep = tw.reading(rows)
    assert rep["tripped"] == [] and "absent" in rep["quiet_because"]


def test_todays_store_shape_with_empty_credits_and_a_torn_line(tmp_path):
    p = tmp_path / "router_credits.jsonl"
    p.write_text(json.dumps({"boundary_on": "2026-10-01", "credits": {},
                             "routed": {"routed": 0}}) + "\n{torn\n",
                 encoding="utf-8")
    rep = tw.reading(tw.read_rows(p))
    assert rep["rows"] == 2 and rep["unreadable"] == 1
    assert rep["tripped"] == [] and "0 matured" in rep["quiet_because"]


def test_the_count_carries_its_basis():
    assert tw.INFORMING_COUNT == 13
    assert "derived from data" in tw.BASIS and "e4" in tw.BASIS


def test_tripwire_live_router_credits_below_the_informing_count():
    """LIVE STATE (tests/live_state_tests.json). RED means CL-1137's reader is
    due: research it again through the four steps and retire this test then."""
    rep = tw.reading(tw.read_rows(ROOT / tw.STORE))
    assert not rep["tripped"], tw.message(rep)
