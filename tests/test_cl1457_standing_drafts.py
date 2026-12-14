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


# ---- the WRITE path (amos-assistant, 2026-12-15: `run` without --dry-run crashed on its first append, because
# locked_append.append_line refuses a row carrying its own newline). Plant RED on 6e604f05: run the tool for real
# against a temporary live root, twice, and read back what it wrote.

def _tool():
    import importlib.util
    from pathlib import Path
    p = Path(__file__).resolve().parents[1] / "tools" / "standing_drafts.py"
    spec = importlib.util.spec_from_file_location("standing_drafts_tool", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _promotions(root, failing_per_attempt):
    import json
    d = root / "data" / "governance"
    d.mkdir(parents=True, exist_ok=True)
    rows = [{"event": {"new_failures": f, "record": {}}} for f in failing_per_attempt]
    (d / "promotion_acts.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_plant_run_writes_one_event_row_per_line_and_the_door_json(tmp_path, monkeypatch):
    import json
    from adaptive_apex.governance import id_registry
    monkeypatch.setattr(id_registry, "build_index", lambda: None)
    monkeypatch.setattr(RR, "open_rows_from_index", lambda index: {})
    t = _tool()
    node = "tests/test_x.py::test_y"
    _promotions(tmp_path, [[node], [node]])                     # age 2: standing without a close
    assert t.main(["run", "--live", str(tmp_path), "--on", "2026-12-15T10:00:00Z"]) == 0
    ev = (tmp_path / t.EVENTS_REL).read_text(encoding="utf-8").splitlines()
    assert [json.loads(x)["state"] for x in ev] == ["DRAFTED"]
    drafts = list((tmp_path / t.DRAFTS_REL).glob("*.json"))
    assert len(drafts) == 1 and json.loads(drafts[0].read_text(encoding="utf-8"))["cluster"].startswith("<decide")
    _promotions(tmp_path, [[node], [node], ["tests/test_other.py::test_z"]])
    assert t.main(["run", "--live", str(tmp_path), "--on", "2026-12-16T10:00:00Z"]) == 0
    ev = (tmp_path / t.EVENTS_REL).read_text(encoding="utf-8").splitlines()
    assert [json.loads(x)["state"] for x in ev] == ["DRAFTED", "WITHDRAWN"]


def test_twin_dry_run_writes_nothing(tmp_path, monkeypatch):
    from adaptive_apex.governance import id_registry
    monkeypatch.setattr(id_registry, "build_index", lambda: None)
    monkeypatch.setattr(RR, "open_rows_from_index", lambda index: {})
    t = _tool()
    _promotions(tmp_path, [["tests/test_x.py::test_y"]] * 2)
    assert t.main(["run", "--live", str(tmp_path), "--on", "2026-12-15T10:00:00Z", "--dry-run"]) == 0
    assert not (tmp_path / t.EVENTS_REL).exists()
