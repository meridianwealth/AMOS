"""F160 / CL-1448 (session A5, 2026-12-11; research/R-CL1448-close-only-park.md).

A cluster whose rows are all built and fold-noted owes only its close. When that close is held on Hussain's act
(F330: R-CL1411-1 waits on his R1+V1 spend), the cluster could not be parked: `release --waits-on` refused a park
with no open rows (CL-1035), and a plain release was handed straight back by the next pick (A14, 2026-12-11).

The fix: a park records the open rows the dispatcher READ, and an empty reading is a reading, so a close-only
cluster parks on what its close waits for. A park whose rows were never read (`open_rows` None) is still refused.

Plants: RED on HEAD = a close-only park is refused, and the cluster is handed again. GREEN twins = a park
without its reading is still refused; a row joining the close-only cluster, a ruling recorded on the waited row,
or the waited row's fold (the close runner) lifts it.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import dispatcher as D
from adaptive_apex.governance import handoff_check as HC

REPO = Path(__file__).resolve().parents[1]
K = "F330-SHADOW-SLICE-OFF-PREREG"
ONE = {K: 1}
WAIT = "act: Hussain approves the R1+V1 spend for R-CL1411-1"


@pytest.fixture
def board(tmp_path, monkeypatch):
    b = tmp_path / "board"
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: AS.store_dir(root or b) / AS.LEDGER_NAME)
    AS.hand(K, "A14", by="amos-assistant", on="2026-12-11", rows=["CL-1411", "CL-1435"], root=b, jobs={})
    return b


def _pick(parked):
    batch = D.Batch("B-2026-12-11c", "2026-12-11", (K,), "yes", D.BATCH_WRITER)
    return D.pick_next(batch, [[K]], blocked={}, finished=set(), held={}, known=set(ONE), tiers=ONE, alone=set(),
                       building=set(), gate={3: (1, 2)}, parked=parked)


def _parked(b, open_rows=(), open_now=("CL-1411", "CL-1435")):
    """`read_world`'s park reading: the dispatcher reads the cluster's rows less the fold-noted, here none left."""
    return AS.parked_reading(AS._rows(AS.ledger_path(b)), open_of=lambda k: set(open_rows), finished=set(),
                             open_now=set(open_now))


# ---- the plant ---------------------------------------------------------------------------------------------------

def test_plant_a_close_only_cluster_parks_on_what_its_close_waits_for(board):
    """RED on HEAD: refused, 'a park records the cluster's open rows at the release'."""
    row = AS.release(K, by="amos-assistant", on="2026-12-11", why="close held on his spend", root=board,
                     waits_on=[WAIT], open_rows=[])
    assert row["parked"] == {"waits_on": [WAIT], "rows": []}


def test_plant_the_parked_close_only_cluster_is_not_handed_again(board):
    AS.release(K, by="amos-assistant", on="2026-12-11", why="close held on his spend", root=board,
               waits_on=[WAIT], open_rows=[])
    parked = _parked(board)
    assert K in parked
    p = _pick(parked)
    assert p.cluster is None and any(k == K and "PARKED" in why for k, why in p.skipped)


def test_plant_the_release_cli_parks_a_fold_noted_cluster(board, monkeypatch):
    """The CLI route (CL-1439's `_park_rows`): the dispatcher reads no open rows, and the park is written."""
    spec = importlib.util.spec_from_file_location("_cl1448_tools_assignments", REPO / "tools" / "assignments.py")
    TA = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(TA)
    monkeypatch.setattr(TA, "_carry_gate", lambda cluster, no_note: (None, ""))
    monkeypatch.setattr(TA, "_open_rows", lambda cluster: ["CL-1411", "CL-1435"])
    monkeypatch.setattr(HC, "noted_reader", lambda repo=None: (lambda c, rows: set(rows)))
    monkeypatch.setattr(D, "_register_by_cluster", lambda: {K: ["1411", "1435"]})
    assert TA.main(["release", K, "--by", "amos-assistant", "--on", "2026-12-11", "--why", "close held",
                    "--waits-on", WAIT]) == 0
    assert AS._rows(AS.ledger_path(board))[-1]["parked"]["rows"] == []


# ---- the green twins ---------------------------------------------------------------------------------------------

def test_twin_a_park_whose_rows_were_never_read_is_still_refused(board):
    with pytest.raises(AS.AssignmentRefused):
        AS.release(K, by="amos-assistant", on="2026-12-11", why="x", root=board, waits_on=[WAIT])


def test_twin_a_row_joining_lifts_the_close_only_park(board):
    AS.release(K, by="amos-assistant", on="2026-12-11", why="x", root=board, waits_on=[WAIT], open_rows=[])
    assert K not in _parked(board, open_rows=("CL-1450",))


def test_twin_the_waited_rows_fold_lifts_a_ruling_wait(board):
    AS.release(K, by="amos-assistant", on="2026-12-11", why="x", root=board, waits_on=["R-CL1411-1"], open_rows=[])
    assert K in _parked(board)
    assert K not in _parked(board, open_now=("CL-1435",))          # the close runner folded CL-1411


def test_twin_a_ruled_event_lifts_it(board):
    AS.release(K, by="amos-assistant", on="2026-12-11", why="x", root=board, waits_on=["R-CL1411-1"], open_rows=[])
    AS.record_ruled(K, "CL-1411", addendum=1740, by="amos-assistant", on="2026-12-12", root=board)
    assert _parked(board) == {}


def test_twin_a_plain_release_is_still_handed_again(board):
    AS.release(K, by="amos-assistant", on="2026-12-11", why="x", root=board)
    assert _parked(board) == {}
    assert _pick({}).cluster == K
