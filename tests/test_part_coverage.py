"""F3 / Q2 (charter build order addendum 21, 2026-09-20; B-031): how many
registry parts the health estate measures - tested, named by a capability
row, receipted on the ledger's newest day - counted from the records, per
crew, with an absent record reading None, never zero."""

import json
import os

from adaptive_apex.reporting import part_coverage as pc
from adaptive_apex.reporting import l_emitter as e


REG = [["alpha/a.py", "d", "Make", "fine", 0], ["alpha/b.py", "d", "Make", "watch", 0],
       ["health/c.py", "d", "Health", "fine", 0], ["testing/d.py", "d", "Prove", "watch", 0]]
MATRIX = {"rows": [{"implementation_refs": ["adaptive_apex/alpha/a.py", "adaptive_apex\\health\\c.py"]},
                   {"implementation_refs": []}]}
LEDGER = [{"run_on": "2026-09-19", "checker": "CAPABILITY", "question_id": "CAP.G8.adaptive_apex/testing/d.py", "outcome": "AMBER"},
          {"run_on": "2026-09-20", "checker": "CAPABILITY", "question_id": "CAP.G8.adaptive_apex/health/c.py", "outcome": "AMBER"},
          {"run_on": "2026-09-20", "checker": "CAPABILITY", "question_id": "CAP.G5.hunt_config", "outcome": "GREEN"},
          {"run_on": "2026-09-20", "checker": "ALIVE", "question_id": "CAP.G8.adaptive_apex/alpha/a.py", "outcome": "GREEN"}]


def test_three_ladders_are_counted_from_their_own_records():
    c = pc.coverage(REG, MATRIX, LEDGER)
    assert (c["total"], c["tested"], c["named"], c["receipted"], c["unnamed"]) == (4, 2, 2, 1, 2)
    assert c["unnamed_sample"] == ["alpha/b.py", "testing/d.py"] and c["day"] == "2026-09-20"
    assert c["per_crew"] == {"Health": [1, 1, 1, 1], "Make": [2, 1, 1, 0], "Prove": [1, 0, 0, 0]}
    assert c["matrix_rows"] == 2


def test_only_the_newest_day_and_only_module_keyed_capability_receipts_count():
    r = pc.receipted_modules(LEDGER)
    assert r["day"] == "2026-09-20" and set(r["modules"]) == {"adaptive_apex/health/c.py"}
    assert pc.receipted_modules([]) == {"day": "", "modules": {}}


def test_absent_records_read_none_never_zero():
    c = pc.coverage(REG, None, None)
    assert c["named"] is None and c["unnamed"] is None and c["receipted"] is None
    assert "capability matrix absent" in c["note"] and "harness ledger absent" in c["note"]
    assert c["tested"] == 2
    a = pc.coverage(None, MATRIX, LEDGER)
    assert a["total"] is None and a["note"].startswith("absent")


def test_a_name_match_is_not_a_reference():
    reg = [["alpha/a.py", "d", "Make", "fine", 0], ["alpha/a_extra.py", "d", "Make", "fine", 0]]
    c = pc.coverage(reg, {"rows": [{"implementation_refs": ["adaptive_apex/alpha/a.py"]}]}, [])
    assert c["named"] == 1 and c["unnamed_sample"] == ["alpha/a_extra.py"]


def test_emitter_declares_the_key_and_projects_from_the_census(tmp_path):
    assert "partCoverage" in e.SLICE
    assert set(e.SECTION_SOURCES["partCoverage"]) >= {pc.CAPABILITY_MATRIX, pc.HARNESS_LEDGER}
    root = str(tmp_path)
    os.makedirs(os.path.join(root, "data", "health"))
    with open(os.path.join(root, pc.CAPABILITY_MATRIX), "w", encoding="utf-8") as fh:
        json.dump(MATRIX, fh)
    c = pc.project(root, REG)
    assert c["named"] == 2 and c["receipted"] is None
