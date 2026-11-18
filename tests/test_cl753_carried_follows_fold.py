"""F118 / CL-753: no carried entry cites a FOLDED fault, so a fold cannot leave the promotion refused.

`promotion.carried_problems` refuses a carry whose fault is not open, and a fault stops being open when it is
folded (`id_registry.CL_DISPOSITION`). Folds never touched the carried set, so on 2026-11-16 thirteen entries
cited folded faults (CL-595 x10, CL-386, CL-582, CL-630) and every promotion of the head was refused. This test
reads the COMMITTED pair (config and the disposition table) and is one import step from id_registry, so a fold's
focused set runs it: a fold that leaves a stale carry fails before it lands. `tools/carried.py` is the fix route.

RED plant: a carry citing a folded fault is found. GREEN twin: the same carry citing an open fault is not.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))

from adaptive_apex.governance import promotion as P  # noqa: E402
from adaptive_apex.governance.id_registry import CL_DISPOSITION  # noqa: E402

import carried  # noqa: E402


def _committed():
    with open(os.path.join(HERE, P.CARRIED_REL), encoding="utf-8") as fh:
        return json.load(fh)["carried"]


def test_no_carried_entry_cites_a_folded_fault():
    stale = P.stale_carries(_committed(), CL_DISPOSITION)
    assert stale == [], ("carried entries cite folded faults; retire or re-point them with "
                         f"tools/carried.py: {[(e['fault'], e['node']) for e in stale]}")


def test_a_carry_citing_a_folded_fault_is_found():
    """RED plant."""
    assert P.stale_carries([{"node": "gate:scripts/mc_x.py", "fault": "CL-595"}], {"595"})


def test_the_same_carry_citing_an_open_fault_is_not():
    """GREEN twin."""
    assert P.stale_carries([{"node": "gate:scripts/mc_x.py", "fault": "CL-587"}], {"595"}) == []


def test_retire_removes_only_that_faults_carries_and_records_why():
    doc = {"carried": [{"node": "a", "fault": "CL-1"}, {"node": "b", "fault": "CL-2"}], "seeded": "x."}
    new, nodes = carried.retire(doc, "CL-1", why="fixed", session="T", on="2026-11-16")
    assert nodes == ["a"] and new["carried"] == [{"node": "b", "fault": "CL-2"}]
    assert new["seeded"].endswith("(fixed; session T, tools/carried.py).")


def test_re_point_keeps_the_node_and_changes_only_the_fault():
    doc = {"carried": [{"node": "a", "fault": "CL-1"}], "seeded": "x."}
    new, _ = carried.retire(doc, "CL-1", why="still red", session="T", on="2026-11-16", to="CL-9")
    assert new["carried"] == [{"node": "a", "fault": "CL-9"}]


def test_the_committed_file_round_trips_in_its_own_format():
    carried.load()     # raises SystemExit on a format the tool would churn


# F118 / CL-842 (session A7, 2026-11-18): the format is git's, not one checkout's. Git stores the file LF; a
# worktree under core.autocrlf=true holds CRLF, the promotion's export LF, the live tree a mixed copy. The tool
# required CRLF, so it refused everywhere but one checkout. RED plant: the committed doc, LF-encoded, loads.
# GREEN twins: CRLF and mixed copies load too, and a real format drift still refuses.

def _root_with(tmp_path, data: bytes):
    p = tmp_path / P.CARRIED_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return tmp_path


def _committed_doc():
    with open(os.path.join(HERE, P.CARRIED_REL), encoding="utf-8") as fh:
        return json.load(fh)


def test_cl842_an_lf_checkout_loads(tmp_path):
    lf = (json.dumps(_committed_doc(), indent=1) + "\n").encode("utf-8")
    assert b"\r" not in lf
    _, doc = carried.load(_root_with(tmp_path, lf))
    assert doc == _committed_doc()


def test_cl842_crlf_and_mixed_checkouts_load_too(tmp_path):
    lf = (json.dumps(_committed_doc(), indent=1) + "\n").encode("utf-8")
    crlf = lf.replace(b"\n", b"\r\n")
    lines = lf.split(b"\n")
    mixed = b"\n".join(lines[:3]) + b"\r\n" + b"\n".join(lines[3:])
    for i, data in enumerate((crlf, mixed)):
        _, doc = carried.load(_root_with(tmp_path / str(i), data))
        assert doc == _committed_doc()


def test_cl842_a_real_format_drift_still_refuses(tmp_path):
    import pytest
    drift = (json.dumps(_committed_doc(), indent=2) + "\n").encode("utf-8")
    with pytest.raises(SystemExit, match="does not round-trip"):
        carried.load(_root_with(tmp_path, drift))


def test_cl842_a_write_emits_the_bytes_git_stores():
    out = carried._dump({"carried": [], "seeded": "x"})
    assert b"\r" not in out and out.endswith(b"}\n")
