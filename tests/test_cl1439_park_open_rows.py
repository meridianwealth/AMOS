"""F160 / CL-1439 (session A5, 2026-12-11; research/R-CL1439-park-open-rows.md).

A park (CL-1035) records the cluster's open rows at the release, and the dispatcher lifts it the moment its own
reading of those rows differs. The writer (`tools/assignments.py release --waits-on`) read the register's open rows
only; the dispatcher (`read_world` -> `open_rows_reader`) reads them less the rows a committed fold note disposes
(CL-1019). So every park of a cluster with a fold note was born lapsed: F43 was handed and re-parked five times on
2026-12-11, F217 three times, with nothing on the record moving.

The fix: the park's rows are read by the dispatcher's own reader (`dispatcher.live_open_of` with
`handoff_check.noted_reader`, the reader the hand CLI already uses for CL-1046), and a park the dispatcher's reading
cannot be made for is REFUSED, named, rather than written born lapsed.

Plants: RED on HEAD = a park written by the CLI for a fold-noted cluster does not stand under the dispatcher's
reading. GREEN twins = a cluster with no fold note parks as before; a row really closed after the park still lifts
it; the two readers the dispatcher holds answer the same rows.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import dispatcher as D
from adaptive_apex.governance import handoff_check as HC

REPO = Path(__file__).resolve().parents[1]
K = "F43-TRUSTED-PREFIX-UNENFORCED"
REGISTER = {"957", "1115", "1200", "1266", "1267"}          # the register's open rows (no CL_DISPOSITION yet)
NOTED = {"957", "1115", "1266", "1267"}                     # disposed by the committed fold note (addendum 1715)


def _tools_assignments():
    spec = importlib.util.spec_from_file_location("_cl1439_tools_assignments", REPO / "tools" / "assignments.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _table_row(key, rows):
    class _C:
        pass
    c = _C()
    c.key, c.rows = key, tuple(rows)
    return c


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A board in tmp_path; the register reads REGISTER open, the fold note disposes `state['noted']`."""
    b = tmp_path / "board"
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: AS.store_dir(root or b) / AS.LEDGER_NAME)
    state = {"open": set(REGISTER), "noted": set(NOTED), "note_fails": False, "register_fails": False}
    table = {K: _table_row(K, sorted(REGISTER, key=int)), "F5-PLAIN": _table_row("F5-PLAIN", ["5", "6"])}
    monkeypatch.setattr(HC, "cluster_table", lambda: table)
    monkeypatch.setattr(HC, "live_open_rows", lambda: set(state["open"]) | {"5", "6"})

    def by_cluster():
        if state["register_fails"]:
            raise OSError("planted: the register could not be read")
        live = set(state["open"]) | {"5", "6"}
        return {k: [r for r in c.rows if r in live] for k, c in table.items()}

    def noted(cluster, rows):
        if state["note_fails"]:
            raise ValueError("planted: the fold note could not be read")
        return set(rows) & state["noted"] if cluster == K else set()

    real = D.live_open_of
    monkeypatch.setattr(D, "_register_by_cluster", by_cluster)
    monkeypatch.setattr(HC, "noted_reader", lambda repo=None: noted)
    monkeypatch.setattr(D, "live_open_of", lambda read=None, noted=None: real(read=read or by_cluster, noted=noted))
    TA = _tools_assignments()
    monkeypatch.setattr(TA, "_carry_gate", lambda cluster, no_note: (None, ""))
    AS.hand(K, "A11", by="amos-assistant", on="2026-12-11", rows=[f"CL-{r}" for r in sorted(REGISTER)],
            root=b, jobs={})
    AS.hand("F5-PLAIN", "A12", by="amos-assistant", on="2026-12-11", rows=["CL-5", "CL-6"], root=b, jobs={})
    return TA, b, state, table, noted, by_cluster


def _dispatchers_parks(b, state, table, noted):
    """`read_world`'s own park reading: `open_rows_reader` over the register rows, less the fold-noted."""
    live = set(state["open"]) | {"5", "6"}
    open_in = lambda c, rows: tuple(r for r in c.rows if r in rows)    # noqa: E731 - fold_clusters.open_in's shape
    open_of = D.open_rows_reader(table, live, open_in, noted=noted)
    cl = lambda rows: None if rows is None else {f"CL-{r}" for r in rows}  # noqa: E731
    return AS.parked_reading(AS._rows(AS.ledger_path(b)), open_of=lambda k: cl(open_of(k)), finished=set(),
                             open_now=cl(live))


def _release(TA, key, wait):
    return TA.main(["release", key, "--by", "amos-assistant", "--on", "2026-12-11", "--why", "nothing buildable",
                    "--waits-on", wait])


# ---- the plant ---------------------------------------------------------------------------------------------------

def test_plant_a_fold_noted_clusters_park_stands_under_the_dispatchers_reading(world):
    """RED on HEAD: the CLI recorded all five register rows, the dispatcher reads one, so the park never stood."""
    TA, b, state, table, noted, _ = world
    assert _release(TA, K, "R-CL1200-1") == 0
    assert K in _dispatchers_parks(b, state, table, noted), "the park is born lapsed (CL-1439)"


def test_plant_the_park_records_the_rows_the_dispatcher_reads(world):
    TA, b, *_ = world
    _release(TA, K, "R-CL1200-1")
    assert AS._rows(AS.ledger_path(b))[-1]["parked"]["rows"] == ["CL-1200"]


def test_plant_an_unreadable_fold_note_refuses_the_park_and_names_it(world, capsys):
    """The writer does not write a park the dispatcher's reading could not be made for: refused, nothing written."""
    TA, b, state, *_ = world
    state["note_fails"] = True
    before = len(AS._rows(AS.ledger_path(b)))
    assert _release(TA, K, "R-CL1200-1") != 0
    assert len(AS._rows(AS.ledger_path(b))) == before
    out = capsys.readouterr()
    assert "CL-1439" in (out.out + out.err)


# ---- the green twins ---------------------------------------------------------------------------------------------

def test_twin_a_cluster_without_a_fold_note_parks_as_before(world):
    TA, b, state, table, noted, _ = world
    assert _release(TA, "F5-PLAIN", "F118-PEER") == 0
    assert AS._rows(AS.ledger_path(b))[-1]["parked"]["rows"] == ["CL-5", "CL-6"]
    assert "F5-PLAIN" in _dispatchers_parks(b, state, table, noted)


def test_twin_the_record_moving_after_the_park_still_lifts_it(world):
    TA, b, state, table, noted, _ = world
    _release(TA, K, "R-CL1200-1")
    state["open"].discard("1200")                       # the waited row closed: the record moved
    assert K not in _dispatchers_parks(b, state, table, noted)


def test_twin_a_row_newly_fold_noted_after_the_park_lifts_it(world):
    TA, b, state, table, noted, _ = world
    _release(TA, "F5-PLAIN", "F118-PEER")
    state["noted"] |= {"5"}                              # a fold note landed since: noted only for K in this world
    assert "F5-PLAIN" in _dispatchers_parks(b, state, table, noted)


def test_plant_an_unreadable_register_refuses_the_park(world):
    TA, b, state, *_ = world
    state["register_fails"] = True
    assert _release(TA, K, "R-CL1200-1") != 0


def test_twin_the_two_dispatcher_readers_answer_the_same_rows(world):
    """`read_world`'s `open_rows_reader` and the tool routes' `live_open_of` read one set of rows per cluster."""
    _, _, state, table, noted, by_cluster = world
    live = set(state["open"]) | {"5", "6"}
    open_in = lambda c, rows: tuple(r for r in c.rows if r in rows)    # noqa: E731
    a = D.open_rows_reader(table, live, open_in, noted=noted)
    bb = D.live_open_of(read=by_cluster, noted=noted)
    for k in table:
        assert sorted(a(k)) == sorted(bb(k))


def test_twin_a_plain_release_is_untouched(world):
    TA, b, *_ = world
    assert TA.main(["release", K, "--by", "amos-assistant", "--on", "2026-12-11", "--why", "session reason"]) == 0
    assert "parked" not in AS._rows(AS.ledger_path(b))[-1]
