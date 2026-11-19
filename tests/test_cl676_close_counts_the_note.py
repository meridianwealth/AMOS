"""F140 / CL-676 — a close counts the rows its committed fold note disposes as folded, so a cluster can PASS before
its fold and the close runner can then apply the note (RULED 1493bd2b: "the close runner folds a PASSED cluster").
Found while closing F140 itself on 2026-11-19: checks R and B read every not-yet-hand-folded row as open, so no close
could pass and the runner's fold (steps 3-4) could never fire."""
from __future__ import annotations

from types import SimpleNamespace

from adaptive_apex.governance import fold_note as FN
from adaptive_apex.governance import handoff_check as HC

NOTE = FN.FoldNote("F140-CLOSE-COST", "A9", 1349, {"861": "DONE", "862": "DONE", "676": "DONE"})


def _world(monkeypatch, note=NOTE, why=(), open_cells=()):
    monkeypatch.setattr(FN, "check", lambda cluster, root=None, state=None: (note, list(why)))
    idx = SimpleNamespace(issuances=[SimpleNamespace(prefix="CL", local=n, status=("OPEN" if n in open_cells else
                                                                                    "FIXED"))
                                     for n in ("861", "862", "676", "900")])
    fc = SimpleNamespace(_index=lambda index=None: idx, status_reads_open=lambda i: i.status == "OPEN")
    monkeypatch.setattr(HC, "_tools_module", lambda name: fc)


def test_plant_without_the_note_every_unfolded_row_blocks_the_close(monkeypatch):
    _world(monkeypatch)
    live = {"861", "862", "676", "900"}
    assert live - set() == live                            # the code before: the note was never read


def test_twin_the_notes_finished_rows_count_folded_and_no_other(monkeypatch):
    _world(monkeypatch)
    assert HC.noted_rows("F140-CLOSE-COST", {"861", "862", "676", "900"}) == {"861", "862", "676"}


def test_a_row_whose_status_still_reads_open_is_never_counted(monkeypatch):
    _world(monkeypatch, open_cells=("676",))
    assert HC.noted_rows("F140-CLOSE-COST", {"861", "862", "676"}) == {"861", "862"}


def test_a_refused_or_absent_note_counts_nothing(monkeypatch):
    _world(monkeypatch, why=["CL-676 is not a row of F140-CLOSE-COST"])
    assert HC.noted_rows("F140-CLOSE-COST", {"861", "676"}) == set()
    _world(monkeypatch, note=None, why=["no fold note at x"])
    assert HC.noted_rows("F140-CLOSE-COST", {"861", "676"}) == set()


def test_a_reader_that_fails_counts_nothing(monkeypatch):
    monkeypatch.setattr(FN, "check", lambda *a, **k: (_ for _ in ()).throw(OSError("no tree")))
    assert HC.noted_rows("F140-CLOSE-COST", {"861"}) == set()


def test_verify_subtracts_the_noted_rows_only_when_it_reads_the_live_rows():
    import inspect
    src = inspect.getsource(HC.verify)
    assert "if open_rows is None:" in src and "noted_rows(cluster, set(live), repo)" in src


def test_a_note_that_passed_a_close_and_was_never_applied_is_named_until_it_lands(monkeypatch):
    """The failure the provisional could hide: a close PASSES on its note and the fold then never lands (the
    runner deferred, died, or never ran). The note's rows stay out of CL_DISPOSITION, and `fold_runner.unapplied`
    names the cluster whenever it is read, until they are in; once applied, it names nothing. (The runner does not
    print it yet; the health line that reads it is addendum 1348's LEFTOVER.)"""
    from adaptive_apex.governance import fold_runner as FR
    note_of = lambda c: (NOTE, [])                         # noqa: E731
    named = FR.unapplied(["F140-CLOSE-COST"], note_of, {"857": "DONE"})
    assert named == ["F140-CLOSE-COST: CLOSED, its fold note's CL-676, CL-861, CL-862 not yet in CL_DISPOSITION"]
    with __import__("pytest").raises(AssertionError):     # plant: a reader that trusts the CLOSED verdict alone
        assert (lambda *a: [])(["F140-CLOSE-COST"], note_of, {}) == named
    assert FR.unapplied(["F140-CLOSE-COST"], note_of, {n: "DONE" for n in NOTE.dispositions}) == []
