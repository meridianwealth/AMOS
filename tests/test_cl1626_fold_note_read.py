"""CL-1626 (F238, session A8): `tools/fold_clusters.py` reads a row folded when its cluster's committed fold
note disposes it, as check R does.

THE FAULT (vault row CL-1626, measured at 1cde5c25, research/data/R-FOLDREAD/): `open_rows` took "folded" from
`CL_DISPOSITION` and the Status cell only. Since CL-676 a builder records the fold in the cluster's fold note and
the close runner writes `CL_DISPOSITION` only after the close passes, so a built, noted, close-queued row read
open to `open_rows`, `open_in`, `done_keys` and `--status` (98 clusters' "to do") while `handoff_check`'s check R
read the same cluster "every row folded". Two owners of one fact disagreeing is the finding (R4 clause (a)).

THE PLANTS are planted worlds (an index of fake rows, a note text, an assignments state), so each verdict is a
function of this commit alone (CL-335). Each is RED on 5bc27906 / e01aabc9 (no reader of the notes; the
`notes=` seams do not exist); each twin is the same path on a healthy world and passes on both.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
CLUSTER = "F9626-PLANTED-FOLD-NOTE"
#: fake ids far above the register's, so no real CL_DISPOSITION line can hold them
NOTED_FIXED, NOTED_OPEN, BARE_FIXED, DISPOSED_FIXED = "96261", "96262", "96263", "96264"


def _fc():
    spec = importlib.util.spec_from_file_location("fold_clusters_cl1626", ROOT / "tools" / "fold_clusters.py")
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
    return SimpleNamespace(issuances=[_Row(NOTED_FIXED, "FIXED 2026-12-23"), _Row(NOTED_OPEN, "OPEN"),
                                      _Row(BARE_FIXED, "FIXED 2026-12-23"),
                                      _Row(DISPOSED_FIXED, "FIXED 2026-12-23")])


def _note(rows, cluster=CLUSTER):
    return json.dumps({"schema": "fold-note-1", "cluster": cluster, "session": "A8", "addendum": 1,
                       "dispositions": {r: "DONE" for r in rows}}, indent=1, sort_keys=True) + "\n"


def _state(rows=(NOTED_FIXED, NOTED_OPEN)):
    return {CLUSTER: [SimpleNamespace(all_rows=[f"CL-{r}" for r in rows], state="OPEN", session="A8")]}


@pytest.fixture
def disp(monkeypatch):
    from adaptive_apex.governance import id_registry as IR
    monkeypatch.setitem(IR.CL_DISPOSITION, DISPOSED_FIXED, "DONE")
    return IR.CL_DISPOSITION


def test_plant_a_row_its_committed_note_disposes_reads_folded(disp):
    """RED on HEAD: the note was never read, so the noted FIXED row read open."""
    fc = _fc()
    live = fc.open_rows(_index(), notes={CLUSTER: _note([NOTED_FIXED, NOTED_OPEN])}, state=_state())
    assert NOTED_FIXED not in live


def test_plant_a_noted_row_whose_status_reads_open_stays_open(disp):
    """CL-770 kept: a note records a fold, the cell says whether the row is finished."""
    fc = _fc()
    live = fc.open_rows(_index(), notes={CLUSTER: _note([NOTED_FIXED, NOTED_OPEN])}, state=_state())
    assert NOTED_OPEN in live
    assert BARE_FIXED in live and DISPOSED_FIXED not in live


def test_plant_a_refused_note_disposes_nothing(disp):
    """A note naming a row outside its cluster's hand is refused WHOLE (check R's rule): nothing reads folded."""
    fc = _fc()
    live = fc.open_rows(_index(), notes={CLUSTER: _note([NOTED_FIXED, BARE_FIXED])}, state=_state())
    assert NOTED_FIXED in live and BARE_FIXED in live


def test_plant_done_keys_reads_a_fully_noted_cluster_done(disp):
    """The board pass: `done_keys` under a view whose notes are planted."""
    fc = _fc()
    cl = fc.Cluster(key=CLUSTER, mechanism="planted", rows=(NOTED_FIXED,), files=(), tier=1)
    fc.CLUSTERS = [cl]
    with fc.one_read(_index(), notes={CLUSTER: _note([NOTED_FIXED])}, state=_state([NOTED_FIXED])):
        assert fc.done_keys() == {CLUSTER}
        assert fc.open_in(cl) == ()


def test_plant_register_copies_reads_noted_rows_folded_in_both_copies(disp):
    """The dispatcher unions `open_committed` into its open rows (CL-890): it must apply the same note."""
    fc = _fc()
    copies = fc.register_copies(_index(), _index(), commit="c0ffee",
                                notes={CLUSTER: _note([NOTED_FIXED, NOTED_OPEN])}, state=_state())
    assert NOTED_FIXED not in copies.open_working and NOTED_FIXED not in copies.open_committed
    assert NOTED_OPEN in copies.open_committed and not copies.disagreements


def test_plant_the_live_reading_reads_the_notes_at_the_working_line(disp, monkeypatch):
    """No planted index: `open_rows()` reads the register AND the notes committed at the line (`line_notes`)."""
    fc = _fc()
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import fold_note as FN
    from adaptive_apex.governance import id_registry as IR
    monkeypatch.setattr(IR, "build_index", _index)
    monkeypatch.setattr(FN, "line_notes", lambda repo=None: {CLUSTER: _note([NOTED_FIXED, NOTED_OPEN])})
    monkeypatch.setattr(AS, "load", lambda root=None: _state())
    live = fc.open_rows()
    assert NOTED_FIXED not in live and NOTED_OPEN in live
    assert fc.notes_unread() == ""
    with fc.one_read():
        assert fc.noted_folded() == {NOTED_FIXED}


def test_plant_unread_notes_are_named_and_rows_read_as_before(disp, monkeypatch):
    """R4 (b): notes that cannot be read are SAID, and nothing is subtracted."""
    fc = _fc()
    from adaptive_apex.governance import fold_note as FN
    from adaptive_apex.governance import id_registry as IR
    monkeypatch.setattr(IR, "build_index", _index)

    def boom(repo=None):
        raise LookupError("detached main tree")
    monkeypatch.setattr(FN, "line_notes", boom)
    live = fc.open_rows()
    assert NOTED_FIXED in live
    assert "UNREAD" in fc.notes_unread() and "detached main tree" in fc.notes_unread()


def test_twin_a_planted_index_reads_no_live_notes(disp, monkeypatch):
    """GREEN before and after: a planted world is the world it planted (no live note leaks in)."""
    fc = _fc()
    from adaptive_apex.governance import fold_note as FN
    monkeypatch.setattr(FN, "line_notes", lambda repo=None: {CLUSTER: _note([NOTED_FIXED])}, raising=False)
    live = fc.open_rows(_index())
    assert {NOTED_FIXED, NOTED_OPEN, BARE_FIXED} <= live and DISPOSED_FIXED not in live


def test_plant_handoff_check_line_notes_is_the_one_reader(monkeypatch):
    """The close's `line_notes` and the board's are one function (moved, not copied)."""
    from adaptive_apex.governance import fold_note as FN
    from adaptive_apex.governance import handoff_check as HC
    monkeypatch.setattr(FN, "line_notes", lambda repo=None: {"F1-X": "t"})
    assert HC.line_notes() == {"F1-X": "t"}
