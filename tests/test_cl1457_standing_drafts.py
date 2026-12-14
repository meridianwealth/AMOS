"""CL-1457 (F74): a standing red that no row owns is DRAFTED once for the door, never logged or excused by the tool,
and its owner cell never names a session from file history (R-CL1457-1, PROVISIONAL).

Plants are RED on 2137241f (the module does not exist); twins are GREEN after the build.
Research and pre-registration: `research/R-CL1457-standing-reds-drafted.md` sections 3 and 4.
"""
from __future__ import annotations

import re

from adaptive_apex.governance import red_routing as RR

SESSION = re.compile(r"\b(A\d{1,2}|adaptive-apex-oneclick-prod-\w+|amos-assistant)\b")


def _route(node, key=RR.UNOWNED, age=1, owner=""):
    return RR.Route(node=node, owner=owner, key=key, kind=RR.RED, age=age)


def test_plant_an_unowned_red_a_close_read_unknown_is_drafted_with_decide_cells():
    from adaptive_apex.governance import standing_drafts as SD
    node = "tests/test_x.py::test_y"
    drafts = SD.select([_route(node)], {node: 1})
    assert [d.node for d in drafts] == [node]
    j = SD.door_draft(drafts[0])
    assert j["owner_module"].startswith("<decide") and j["cluster"].startswith("<decide")
    assert not any(SESSION.search(str(v)) for v in j.values())


def test_twin_an_owned_red_is_not_drafted():
    from adaptive_apex.governance import standing_drafts as SD
    node = "tests/test_x.py::test_y"
    assert SD.select([_route(node, key=RR.DECLARED, owner="CL-1")], {node: 3}) == []


def test_plant_a_red_read_by_five_closes_is_drafted_once():
    from adaptive_apex.governance import standing_drafts as SD
    node = "gate:scripts/mc_x.py"
    drafts = SD.select([_route(node, age=1)], {"scripts/mc_x.py": 5})
    assert len(drafts) == 1 and drafts[0].closes == 5
    ev = SD.advance([], {d.node for d in drafts}, {node}, on="t1")
    ev2 = ev + SD.advance(ev, {d.node for d in drafts}, {node}, on="t2")
    assert [e["state"] for e in ev2] == ["DRAFTED"]


def test_twin_an_unowned_red_of_age_one_no_close_read_is_not_drafted():
    from adaptive_apex.governance import standing_drafts as SD
    assert SD.select([_route("tests/test_x.py::test_y", age=1)], {}) == []
    assert len(SD.select([_route("tests/test_x.py::test_y", age=2)], {})) == 1


def test_plant_a_draft_nothing_reads_red_is_withdrawn_and_its_draft_event_kept():
    from adaptive_apex.governance import standing_drafts as SD
    ev = SD.advance([], {"n"}, {"n"}, on="t1")
    ev = ev + SD.advance(ev, set(), set(), on="t2")
    assert [(e["state"], e["on"]) for e in ev] == [("DRAFTED", "t1"), ("WITHDRAWN", "t2")]
    ev = ev + SD.advance(ev, {"n"}, {"n"}, on="t3")
    assert SD.current(ev) == {"n": "DRAFTED"} and len(ev) == 3


def test_twin_a_draft_a_later_close_still_reads_stays_drafted():
    from adaptive_apex.governance import standing_drafts as SD
    ev = SD.advance([], {"n"}, {"n"}, on="t1")
    assert SD.advance(ev, set(), {"n"}, on="t2") == []


def test_plant_candidates_are_the_open_rows_naming_the_file():
    from adaptive_apex.governance import standing_drafts as SD
    rows = {"CL-10": "`tests/test_x.py` is read", "CL-11": "`tests/test_x_other.py`", "CL-12": "nothing"}
    d = SD.select([_route("tests/test_x.py::test_y", age=2)], {}, rows)[0]
    assert d.candidates == ("CL-10",)
    assert "CANDIDATE" in SD.door_draft(d)["today"] and "CL-10" in SD.door_draft(d)["today"]


def test_twin_with_no_row_naming_the_file_the_draft_says_so_and_names_no_one():
    from adaptive_apex.governance import standing_drafts as SD
    d = SD.select([_route("tests/test_x.py::test_y", age=2)], {}, {"CL-12": "nothing"})[0]
    assert d.candidates == ()
    assert "no OPEN row names this file" in SD.door_draft(d)["today"]
