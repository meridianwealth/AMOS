"""CL-505: a cluster's mechanism is read against the rows a window is handed.

The mechanism text is written once, when a cluster is formed, and the door
joins later rows without touching it (CL-166, by design). Before this fold
`--cluster` and `tools/gen_build_orders.py` printed that text as the work's
mechanism even where every row it was written for had folded. Now each
cluster records the rows its mechanism was written for (`founded_on`), the
views say which those are and whether they are folded, and every open row is
printed in its own words. Whether a late row shares the mechanism is left to
the reader: a hand reading found about half did and half did not
(`research/R-CL505-cluster-mechanism-reading.md`).
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import tools.fold_clusters as FC                        # noqa: E402
from adaptive_apex.governance import fault_intake as FI  # noqa: E402

CLUSTERS_FILE = REPO / "tools" / "fold_clusters.py"


def _c(rows, founded, key="F99-PLANTED", mechanism="the founding defect"):
    return FC.Cluster(key=key, mechanism=mechanism, rows=tuple(rows),
                      files=("scripts/x.py",), tier=3, founded_on=tuple(founded))


@pytest.fixture
def faults(monkeypatch):
    """Each row's Fault cell, planted: no register is read."""
    cells = {"1": "fault one", "2": "fault two", "3": "fault three"}
    monkeypatch.setattr(FC, "row_fault", lambda r, index=None: cells.get(r))
    return cells


# ------------------------------------------------------------ the map's record

def test_every_cluster_records_what_its_mechanism_was_written_for():
    """Backfilled from git for all clusters; a prefix of `rows`, because the
    door only ever APPENDS a joined row."""
    for c in FC.CLUSTERS:
        assert c.founded_on, c.key
        assert tuple(c.rows[:len(c.founded_on)]) == tuple(c.founded_on), c.key


def test_the_door_and_the_tool_read_the_same_founded_on():
    src = CLUSTERS_FILE.read_text(encoding="utf-8")
    assert FI._cluster_founded(src) == {c.key: tuple(c.founded_on)
                                        for c in FC.CLUSTERS}


# ------------------------------------------------------------ the readings

def test_a_mechanism_written_for_folded_rows_reads_so(faults):
    m = FC.mechanism_reading(_c(["1", "2"], ["1"]), live={"2"})
    assert m["reading"] == "WRITTEN_FOR_FOLDED"
    assert m["founded_folded"] == ("1",)
    assert m["open"] == ("2",) and m["joined_later"] == ("2",)
    assert m["faults"] == {"2": "fault two"}


def test_a_mechanism_with_a_founding_row_still_open_describes_open_work(faults):
    m = FC.mechanism_reading(_c(["1", "2", "3"], ["1", "2"]), live={"2", "3"})
    assert m["reading"] == "DESCRIBES_OPEN"
    assert m["joined_later"] == ("3",)


def test_an_unrecorded_founding_set_is_never_guessed(faults):
    m = FC.mechanism_reading(_c(["1", "2"], []), live={"2"})
    assert m["reading"] == "UNRECORDED" and m["joined_later"] == ()


def test_a_finished_cluster_has_no_open_work_to_read(faults):
    assert FC.mechanism_reading(_c(["1"], ["1"]), live=set())["reading"] \
        == "NO_OPEN_ROWS"


# ------------------------------------------------------------ what is printed

def test_the_view_never_claims_a_folded_mechanism_misdescribes_the_work(faults):
    """The first draft printed 'it describes none of the open work', which is
    FALSE for a late sibling (F74's rows share its mechanism): the head says
    it is unknown and hands the rows over."""
    lines = FC.mechanism_lines(_c(["1", "2"], ["1"]), live={"2"})
    assert "WRITTEN FOR CL-1, ALL FOLDED" in lines[0]
    assert "UNKNOWN" in lines[0] and "describes none" not in lines[0]
    assert "the founding defect" in lines[0]
    assert lines[1].startswith("OPEN ROWS, EACH IN ITS OWN WORDS")
    assert lines[2] == "  CL-2 [joined later]: fault two"


def test_every_open_row_is_printed_and_an_unreadable_one_says_so(faults):
    lines = FC.mechanism_lines(_c(["1", "2", "4"], ["1"]), live={"1", "2", "4"})
    assert lines[2] == "  CL-1 [founding]: fault one"
    assert lines[3] == "  CL-2 [joined later]: fault two"
    assert "CL-4 [joined later]: (the row cannot be read" in lines[4]


def test_a_summary_width_trims_the_mechanism_and_each_fault(faults, monkeypatch):
    monkeypatch.setattr(FC, "row_fault", lambda r, index=None: "f" * 50)
    lines = FC.mechanism_lines(_c(["1"], ["1"], mechanism="m" * 50),
                               live={"1"}, width=10)
    assert lines[0].endswith("m" * 10 + "…")
    assert lines[2].endswith("f" * 10 + "…")


def test_a_closed_cluster_prints_only_its_mechanism(faults):
    assert FC.mechanism_lines(_c(["1"], ["1"]), live=set()) == \
        ["mechanism: the founding defect"]


# ------------------------------------------------------------ the door

def test_a_new_cluster_is_founded_on_its_first_row():
    src = CLUSTERS_FILE.read_text(encoding="utf-8")
    out = FI.add_cluster(src, {"key": "F999-PLANTED", "mechanism": "m",
                               "files": ["scripts/x.py"], "tier": 3}, "9999")
    assert FI._cluster_founded(out)["F999-PLANTED"] == ("9999",)
    ast.parse(out)


def test_a_join_leaves_what_the_mechanism_was_written_for():
    src = CLUSTERS_FILE.read_text(encoding="utf-8")
    out = FI.add_to_cluster(src, "F27-FAULT-INTAKE", "9999")
    assert FI._cluster_rows(out)["F27-FAULT-INTAKE"][-1] == "9999"
    assert FI._cluster_founded(out) == FI._cluster_founded(src)


def test_a_join_that_moved_founded_on_is_refused(monkeypatch):
    """The plant: a join whose readback shows founded_on changed refuses."""
    src = CLUSTERS_FILE.read_text(encoding="utf-8")
    real = FI._cluster_founded
    calls = {"n": 0}

    def moved(s):
        calls["n"] += 1
        got = real(s)
        if calls["n"] == 1:                      # the AFTER read comes first
            got = dict(got, **{"F27-FAULT-INTAKE": ("9999",)})
        return got
    monkeypatch.setattr(FI, "_cluster_founded", moved)
    with pytest.raises(FI.IntakeRefused, match="founded_on"):
        FI.add_to_cluster(src, "F27-FAULT-INTAKE", "9999")
