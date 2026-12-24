"""CL-1683 (F238, session A8): a cluster built and fold-noted whose close was cancelled or never submitted reads
CLOSE OWED to the dispatcher, never `done`.

THE FAULT (vault row CL-1683, measured 2026-12-24, research/data/R-SWEEPSETTLE/): since CL-1626 a row its
committed fold note disposes reads folded, so `fold_clusters.done_keys` reads a built, noted cluster done while
its `CL_DISPOSITION` lines are not yet written. When its close is cancelled (the 2026-12-22 stale sweep) or the
hand is released without one, `dispatcher.pick_next` prints `skipped KEY: done` and `propose_batch` counts it
finished, so nothing ever runs the close: 38 such clusters on the live board.

THE PLANTS are planted worlds (fake rows, a note text, a board history, a close queue), so each verdict is a
function of this commit alone (CL-335). RED on 819bb4a4: `fold_clusters.close_owed`, `released_close_owed` and
the `owed=` seams do not exist. Each twin is the same path on a healthy world.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from adaptive_apex.governance import dispatcher as D

ROOT = Path(__file__).resolve().parents[1]
OWED, SETTLED, BUILDING = "F96831-PLANTED-OWED", "F96832-PLANTED-SETTLED", "F96833-PLANTED-BUILDING"
#: fake ids far above the register's, so no real CL_DISPOSITION line can hold them
NOTED, DISPOSED, OPEN_ROW = "96831", "96832", "96833"


def _fc():
    spec = importlib.util.spec_from_file_location("fold_clusters_cl1683", ROOT / "tools" / "fold_clusters.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class _Row:
    def __init__(self, local, status):
        self.prefix, self.local, self.is_active, self._s = "CL", local, True, status

    def cell(self, name):
        assert name == "Status"
        return self._s


def _index():
    return SimpleNamespace(issuances=[_Row(NOTED, "FIXED 2026-12-23"), _Row(DISPOSED, "FIXED 2026-12-22"),
                                      _Row(OPEN_ROW, "OPEN")])


def _note(rows, cluster):
    return json.dumps({"schema": "fold-note-1", "cluster": cluster, "session": "A8", "addendum": 1,
                       "dispositions": {r: "DONE" for r in rows}}, indent=1, sort_keys=True) + "\n"


def _hand(session="A8", state="CLOSED", rows=()):
    return SimpleNamespace(all_rows=[f"CL-{r}" for r in rows], state=state, session=session)


@pytest.fixture
def disp(monkeypatch):
    from adaptive_apex.governance import id_registry as IR
    monkeypatch.setitem(IR.CL_DISPOSITION, DISPOSED, "DONE")
    return IR.CL_DISPOSITION


def _world(fc):
    fc.CLUSTERS = [fc.Cluster(key=OWED, mechanism="planted", rows=(NOTED, DISPOSED), files=(), tier=1),
                   fc.Cluster(key=SETTLED, mechanism="planted", rows=(DISPOSED,), files=(), tier=1),
                   fc.Cluster(key=BUILDING, mechanism="planted", rows=(OPEN_ROW,), files=(), tier=1)]
    state = {OWED: [_hand(rows=(NOTED, DISPOSED))]}
    return fc.one_read(_index(), notes={OWED: _note([NOTED], OWED)}, state=state)


# ---- fold_clusters: the register's reading ---------------------------------------------------------------------

def test_plant_close_owed_names_a_done_cluster_whose_rows_rest_on_the_note_alone(disp):
    """RED on HEAD: no reader told a noted-only fold from a settled one; both read `done`."""
    fc = _fc()
    with _world(fc):
        assert OWED in fc.done_keys()                     # unchanged: every row folded
        assert fc.close_owed() == {OWED: (NOTED,)}


def test_twin_a_settled_cluster_and_an_open_one_owe_no_close(disp):
    fc = _fc()
    with _world(fc):
        owed = fc.close_owed()
        assert SETTLED in fc.done_keys() and SETTLED not in owed
        assert BUILDING not in fc.done_keys() and BUILDING not in owed


# ---- dispatcher: who is positioned to settle it ----------------------------------------------------------------

def _job(cluster, state):
    return SimpleNamespace(cluster=cluster, state=state, submitted="2026-12-22T00:00:00Z")


def test_plant_a_released_hand_with_no_active_close_owes_a_close():
    """RED on HEAD: the cluster read `done` and nothing named the close it owed."""
    owed = D.released_close_owed({OWED: (NOTED,)}, {OWED: [_hand()]},
                                 {"J1": _job(OWED, "CANCELLED")}, builder=lambda k: ("A8", "2026-12-21"))
    assert list(owed) == [OWED]
    w = owed[OWED]
    assert w.startswith(D.RELEASED_CLOSE_OWED) and f"CL-{NOTED}" in w
    assert "built by A8" in w and D.BATCH_WRITER in w and "close-only" in w


@pytest.mark.parametrize("state", ["QUEUED", "RUNNING"])
def test_twin_an_active_close_is_positioned_to_settle_it(state):
    assert D.released_close_owed({OWED: (NOTED,)}, {OWED: [_hand()]}, {"J1": _job(OWED, state)}) == {}


def test_twin_an_open_hand_is_held_readings_not_this():
    assert D.released_close_owed({OWED: (NOTED,)}, {OWED: [_hand(state="OPEN")]}, {}) == {}


def test_plant_no_builder_on_record_is_named_not_handed():
    w = D.released_close_owed({OWED: (NOTED,)}, {OWED: [_hand()]}, {}, builder=lambda k: None)[OWED]
    assert "no builder's report on record" in w and "refused" in w


def _batch(keys):
    return D.Batch("B-2026-12-24-planted", "2026-12-24", tuple(keys), "yes", D.BATCH_WRITER)


def _pick(**kw):
    tiers = {OWED: 1, SETTLED: 1}
    return D.pick_next(_batch([OWED, SETTLED]), [], blocked={}, finished={OWED, SETTLED}, held={},
                       known=set(tiers), tiers=tiers, alone=set(), building=set(), gate={3: (1, 2)}, **kw)


def test_plant_pick_next_names_close_owed_not_done():
    """RED on HEAD: `skipped OWED: done`."""
    words = D.released_close_owed({OWED: (NOTED,)}, {OWED: [_hand()]}, {}, builder=lambda k: ("A8", "2026-12-21"))
    p = _pick(owed=words)
    why = dict(p.skipped)
    assert why[OWED] == words[OWED] and why[SETTLED] == "done"
    assert p.cluster is None and D.RELEASED_CLOSE_OWED in p.why and OWED in p.why


def test_twin_pick_next_without_owed_reads_done_as_before():
    p = _pick()
    assert dict(p.skipped) == {OWED: "done", SETTLED: "done"}
    assert D.RELEASED_CLOSE_OWED not in p.why


def test_plant_propose_batch_excludes_close_owed_with_its_words_never_counted_finished():
    """RED on HEAD: counted among the finished, so the coordinator's draft never showed it."""
    words = {OWED: f"{D.RELEASED_CLOSE_OWED}: CL-{NOTED} ..."}
    prop = D.propose_batch([OWED, SETTLED], [], blocked={}, finished={OWED, SETTLED}, held={}, owed=words)
    assert prop.finished == 1 and prop.available == []
    assert prop.excluded == [(OWED, words[OWED])]


# ---- the coordinator's start text: every owed close named with its age (amos-assistant, 2026-12-24) ------------

def _aged_hand(on):
    return SimpleNamespace(all_rows=[f"CL-{NOTED}"], state="CLOSED", session="A8", handed_on="2026-12-20",
                           events=[{"event": "handed", "on": "2026-12-20"}, {"event": "closed", "on": on}])


def test_plant_the_words_carry_the_age_from_the_threaded_date():
    w = D.released_close_owed({OWED: (NOTED,)}, {OWED: [_aged_hand("2026-12-22")]}, {}, on="2026-12-24")[OWED]
    assert "2026-12-22, 2 days ago" in w


def test_plant_close_owed_line_names_each_oldest_first():
    state = {OWED: [_aged_hand("2026-12-22")], SETTLED: [_aged_hand("2026-12-23")]}
    owed = D.owed_closes({OWED: (NOTED,), SETTLED: (NOTED,)}, state, {}, on="2026-12-24",
                         builder=lambda k: ("A8", "2026-12-20") if k == OWED else None)
    line = D.close_owed_line(owed)
    assert line.startswith(f"{D.RELEASED_CLOSE_OWED} (2)") and D.BATCH_WRITER in line
    assert line.index(OWED) < line.index(SETTLED)
    assert f"{OWED} (2d; CL-{NOTED}; built by A8)" in line and f"{SETTLED} (1d; CL-{NOTED}; NO BUILDER ON RECORD)" in line


def test_twin_no_owed_close_prints_no_line():
    assert D.close_owed_line({}) is None


def _hook():
    spec = importlib.util.spec_from_file_location("session_start_cl1683", ROOT / "tools" / "hooks" / "session_start.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_plant_the_coordinators_start_text_carries_the_line():
    H = _hook()
    owed = D.owed_closes({OWED: (NOTED,)}, {OWED: [_aged_hand("2026-12-22")]}, {}, on="2026-12-24")
    seen = []
    lines = H.close_owed_lines("amos-assistant", str(ROOT), "2026-12-24", reader=lambda d: seen.append(d) or owed)
    assert seen == ["2026-12-24"] and len(lines) == 1 and f"{OWED} (2d;" in lines[0]


def test_twin_a_builders_start_text_reads_nothing():
    H = _hook()
    assert H.close_owed_lines("A8", str(ROOT), "2026-12-24", reader=lambda d: pytest.fail("read")) == []


# ---- a new hand carries the rows its close must settle (F22 hand #15, CL-1669, amos-assistant 2026-12-24) -------

def test_plant_a_new_hand_carries_the_rows_its_note_alone_disposes(disp):
    """RED on HEAD: a hand took the open rows only, so a re-hand (or a close-only hand) left the noted row out."""
    fc = _fc()
    with _world(fc):
        owed_c = next(c for c in fc.CLUSTERS if c.key == OWED)
        assert fc.open_in(owed_c) == ()                    # unchanged: the noted row is not open WORK
        assert fc.hand_rows(owed_c) == (NOTED,)


def test_twin_a_settled_row_is_not_carried_and_an_open_row_is(disp):
    fc = _fc()
    with _world(fc):
        by = {c.key: c for c in fc.CLUSTERS}
        assert fc.hand_rows(by[SETTLED]) == ()
        assert fc.hand_rows(by[BUILDING]) == (OPEN_ROW,)


def test_plant_the_note_is_accepted_against_a_hand_of_those_rows(disp):
    """The disagreement the assistant found: the hand reader left CL-n out and `fold_note` refused the note as
    "not a row of the current hand". Against a hand built from `hand_rows` the same note is accepted."""
    from adaptive_apex.governance import fold_note as FN
    fc = _fc()
    note, why = FN.parse(_note([NOTED], OWED))
    assert not why, why
    with _world(fc):
        rows = [f"CL-{r}" for r in fc.hand_rows(next(c for c in fc.CLUSTERS if c.key == OWED))]
    kw = dict(filed_as=OWED, disposition={}, folded_done="DONE")
    assert FN.refusals(note, cluster_rows=rows, **kw) == []
    assert FN.refusals(note, cluster_rows=[], **kw)        # HEAD's open-rows-only hand: refused
