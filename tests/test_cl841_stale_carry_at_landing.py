"""F118 / CL-841: a fold may not LAND a promotion carry citing the fault it folds.

CL-753's guard is a test, and the commit route runs no test, so eight folds in nine days landed a stale carry and
the next promotion was refused (replay of 248 commits, `research/R-CL841-stale-carry-at-landing.md`). The commit
route now reads the pair it lands (`promotion.carried_landing_reasons`, called by `tools/safe_commit.py`).

RED plant: a fold of CL-999 landing while a carry cites CL-999 is refused. GREEN twins: the same fold retiring
its carry in the same commit lands; a stale carry already at HEAD is inherited, never refused; a commit touching
neither file is not read.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from adaptive_apex.governance import promotion as P  # noqa: E402

IR, CF = P.ID_REGISTRY_REL, P.CARRIED_REL


def _registry(*ids):
    rows = "".join(f'    "{i}": FOLDED_DONE,\n' for i in ids)
    return f'FOLDED_DONE = "x"\n\nCL_DISPOSITION: dict = {{\n{rows}}}\n'


def _carried(*pairs):
    return json.dumps({"carried": [{"node": n, "fault": f} for n, f in pairs], "seeded": "s"}, indent=1) + "\n"


def _head(ir, cf):
    return {IR: ir, CF: cf}.get


def test_cl841_a_fold_landing_a_stale_carry_is_refused():
    head = _head(_registry("1"), _carried(("tests/test_x.py::t", "CL-999")))
    out = P.carried_landing_reasons({IR: _registry("1", "999")}, head)
    assert len(out) == 1 and "CL-999" in out[0] and "tools/carried.py retire CL-999" in out[0]


def test_cl841_the_same_fold_retiring_its_carry_in_the_same_commit_lands():
    head = _head(_registry("1"), _carried(("tests/test_x.py::t", "CL-999")))
    assert P.carried_landing_reasons({IR: _registry("1", "999"), CF: _carried()}, head) == []


def test_cl841_a_re_point_to_an_open_fault_lands():
    head = _head(_registry("1"), _carried(("tests/test_x.py::t", "CL-999")))
    landed = {IR: _registry("1", "999"), CF: _carried(("tests/test_x.py::t", "CL-1000"))}
    assert P.carried_landing_reasons(landed, head) == []


def test_cl841_a_config_edit_adding_a_carry_for_a_folded_fault_is_refused():
    head = _head(_registry("1", "999"), _carried())
    out = P.carried_landing_reasons({CF: _carried(("tests/test_x.py::t", "CL-999"))}, head)
    assert len(out) == 1 and "CL-999" in out[0]


def test_cl841_a_stale_carry_already_at_head_is_inherited_not_refused(capsys):
    head = _head(_registry("1", "999"), _carried(("tests/test_x.py::t", "CL-999")))
    assert P.carried_landing_reasons({IR: _registry("1", "999", "5")}, head) == []
    assert "inherited and not refused: CL-999" in capsys.readouterr().out


def test_cl841_a_commit_touching_neither_file_is_not_read():
    def boom(path):
        raise AssertionError("read")
    assert P.carried_landing_reasons({"tools/other.py": "x = 1\n"}, boom) == []


def test_cl841_an_unreadable_table_is_said_and_refuses_nothing(capsys):
    head = _head(_registry("1"), _carried(("n", "CL-999")))
    spread = 'CL_DISPOSITION: dict = {**OTHER, "999": "x"}\n'
    assert P.carried_landing_reasons({IR: spread}, head) == []
    assert "not checked" in capsys.readouterr().out


def test_cl841_a_mutated_table_is_unmeasured_never_guessed():
    assert P.disposition_keys(_registry("1") + 'CL_DISPOSITION["2"] = "x"\n') is None
    assert P.disposition_keys(_registry("1") + 'CL_DISPOSITION.update({"2": "x"})\n') is None
    assert P.disposition_keys(None) == set()


def test_cl841_the_source_read_equals_the_imported_table():
    from adaptive_apex.governance.id_registry import CL_DISPOSITION
    with open(os.path.join(HERE, IR), encoding="utf-8") as fh:
        assert P.disposition_keys(fh.read()) == {str(k) for k in CL_DISPOSITION}


def test_cl841_the_commit_route_runs_the_check():
    with open(os.path.join(HERE, "tools", "safe_commit.py"), encoding="utf-8") as fh:
        src = fh.read()
    assert "PR.carried_landing_reasons(texts" in src
