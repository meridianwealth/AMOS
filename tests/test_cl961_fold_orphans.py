"""CL-961 (F74): a close whose hand folded the LAST open carrier of a register item that still reads OPEN is refused.

THE GAP (research/R-CL961-fold-orphans.md). CL-771 named an OPEN non-CL register item that no open clustered CL row
carries (`tools/fold_clusters.py` `unowned_items`), but only AFTER the fact: `--check` and the board's nightly read it,
and nothing at the fold refused, closed or re-carried it, so the count grew 3 -> 11 -> 13 (measured on this tree,
2026-11-29). A fold reaches the record two ways, by hand before the close or by the close runner after it from the
fold note (`fold_runner`), and both go through the close's check R. So check R now also refuses a hand whose rows
were the last carriers of an item left OPEN, naming the item and the two honest exits: close the item with its
evidence, or give its residue an open carrier.

THE REAL PLANT replays this session's own fold: vault 059ed25 wrote CL-804's Status FIXED (F156, addendum 1369)
and left G35 / CP-GATE-NORMALISE OPEN with CL-804 its only carrier. On the parent of this build, check R read that
hand as "every row folded".
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import handoff_check as HC                    # noqa: E402
from adaptive_apex.governance.id_registry import DEFAULT_VAULT, vault_present  # noqa: E402

#: the vault commit of CL-804's Status cell (session A6, F156): the fold that orphaned CP-GATE-NORMALISE
FOLD_VAULT = "059ed25"


def _fc():
    spec = importlib.util.spec_from_file_location("fold_clusters_cl961", ROOT / "tools" / "fold_clusters.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _a(rows, cluster="F156-X"):
    return SimpleNamespace(all_rows=rows, cluster=cluster, moved_out={})


def _c(rows, key="F156-X"):
    return SimpleNamespace(key=key, rows=tuple(rows))


ORPHAN = {"qid": "CP-GATE-NORMALISE", "register": "open-items.md", "line": 261, "members": ["804"]}


# ---------------------------------------------------------------- check R, pure


def test_plant_a_hand_that_folded_an_items_last_carrier_is_refused():
    """RED on the parent: check R had no orphan reading and passed this hand."""
    ok, detail = HC.check_rows(_c(["804"]), _a(["CL-804"]), set(), {"F156-X": _c(["804"])}, orphans=[ORPHAN])
    assert ok is False
    assert "CP-GATE-NORMALISE" in detail and "CL-804" in detail
    # the two honest exits are named, never a third
    assert "close it with its evidence" in detail and "open carrier" in detail


def test_twin_an_orphan_another_hand_made_does_not_refuse_this_hand():
    """GREEN both ways: the past orphan is CL-771's (--check, the nightly), not this hand's fold."""
    other = dict(ORPHAN, members=["62", "83"])
    assert HC.check_rows(_c(["804"]), _a(["CL-804"]), set(), {"F156-X": _c(["804"])},
                         orphans=[other]) == (True, "every row folded")


def test_twin_no_orphan_reads_as_before():
    """The default (no orphans given) is byte-identical to the reading before this build."""
    assert HC.check_rows(_c(["804"]), _a(["CL-804"]), set(), {"F156-X": _c(["804"])}) == (True, "every row folded")
    assert HC.check_rows(_c(["804"]), _a(["CL-804"]), set(), {"F156-X": _c(["804"])}, orphans=[]) \
        == (True, "every row folded")


def test_an_open_row_and_an_orphan_are_both_named():
    ok, detail = HC.check_rows(_c(["804", "805"]), _a(["CL-804", "CL-805"]), {"805"},
                               {"F156-X": _c(["804", "805"])}, orphans=[ORPHAN])
    assert ok is False
    assert "open row(s) ['CL-805']" in detail and "CP-GATE-NORMALISE" in detail


def test_a_row_folded_into_the_open_item_itself_is_an_orphan_too():
    """The circular fold (CL-771's fifteen): a row disposed INTO the item it carried moves handable work into an
    unhandable row. It is a member like any other, so it refuses the same way."""
    circ = {"qid": "CR-DATA-GATE", "register": "open-items.md", "line": 316, "members": ["39", "814"]}
    ok, detail = HC.check_rows(_c(["814"]), _a(["CL-814"], "F03-X"), set(), {"F03-X": _c(["814"])},
                               orphans=[circ])
    assert ok is False and "CR-DATA-GATE" in detail


# ---------------------------------------------------- the reader, on the real vault


needs_vault = pytest.mark.skipif(not vault_present(), reason="vault absent (granted by --add-dir)")


@pytest.fixture(scope="module")
def at_fold():
    from adaptive_apex.governance.id_registry import build_index_at
    return build_index_at(DEFAULT_VAULT, FOLD_VAULT)


@needs_vault
def test_plant_the_real_fold_of_cl804_is_refused_at_its_own_vault(at_fold):
    """RED on the parent: the CL-804 hand closed with CP-GATE-NORMALISE left OPEN and nothing said."""
    fc = _fc()
    orphans = fc.unowned_items(at_fold, live=fc.open_rows(at_fold))
    hit = [u for u in orphans if u["qid"] == "CP-GATE-NORMALISE"]
    assert hit and hit[0]["members"] == ["804"]
    ok, detail = HC.check_rows(_c(["804"]), _a(["CL-804"]), set(), {"F156-X": _c(["804"])}, orphans=orphans)
    assert ok is False and "CP-GATE-NORMALISE" in detail


@needs_vault
def test_twin_while_its_carrier_is_open_the_item_is_owned(at_fold):
    """GREEN both ways: the same vault with CL-804 read open (as on the commit before its fold) owns the item;
    `live` is the close's own reading, after a fold note's rows are subtracted (CL-676)."""
    fc = _fc()
    live = set(fc.open_rows(at_fold)) | {"804"}
    assert "CP-GATE-NORMALISE" not in {u["qid"] for u in fc.unowned_items(at_fold, live=live)}


@needs_vault
def test_a_fold_note_row_counts_folded_for_the_orphan_reading(at_fold):
    """The runner's fold lands AFTER the close: a row the note disposes is subtracted from `live` before R reads
    it, so a note-only fold that would orphan an item is refused before it lands, not named the night after."""
    fc = _fc()
    live = set(fc.open_rows(at_fold)) | {"804"}
    noted = {"804"}
    assert "CP-GATE-NORMALISE" in {u["qid"] for u in fc.unowned_items(at_fold, live=live - noted)}


def test_verify_hands_check_r_the_orphans_computed_on_its_own_live_set(monkeypatch):
    """The wiring: verify computes the orphans over the SAME live set R reads (after the note's subtraction), and
    an injected `orphans_f` is the seam a test plants."""
    seen = {}

    def orphans_f(live):
        seen["live"] = set(live)
        return [ORPHAN]

    calls = {}
    real = HC.check_rows

    class _AfterR(Exception):
        pass

    def spy(*a, **k):
        calls["orphans"] = k.get("orphans")
        calls["R"] = real(*a, **k)
        raise _AfterR                                   # the later legs are not this test's

    monkeypatch.setattr(HC, "check_rows", spy)
    a = SimpleNamespace(all_rows=["CL-804"], cluster="F156-X", moved_out={}, session="A6", handed_on="2026-11-20")
    monkeypatch.setattr(HC.AS, "current", lambda cluster, state=None: a)
    with pytest.raises(_AfterR):
        HC.verify("F156-X", state={"F156-X": [a]}, clusters={"F156-X": _c(["804"])}, open_rows=set(),
                  done=set(), ledger="", handoff_rows=[], known_cl=lambda t: True, is_commit_f=lambda t: True,
                  is_ancestor_f=lambda *x: True, run_tests=False, head="abc", orphans_f=orphans_f)
    assert seen["live"] == set()
    assert calls["orphans"] == [ORPHAN]
    assert calls["R"][0] is False
