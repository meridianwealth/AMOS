"""F21 / CL-1069: the addendum number issuer and the ledger landing's rebase.

Plants (RED on HEAD before the build, where `addendum_number` did not exist and the route renumbered by hand) and
their healthy twins on the same path. research/R-CL1069-addendum-number-race.md.
"""
from __future__ import annotations

import json
import threading

import pytest

from adaptive_apex.governance import addendum_number as AN
from adaptive_apex.governance import ledger_stage as LSTG

HEAD = ("# Ledger\n\n## Addendum 1621 — a\r\nbody a\r\nRULINGS: none\r\nFILES. x\r\n\r\n"
        "## Addendum 1622 — b\nbody b\nRULINGS: none\nFILES. y\n")


def _block(n: int, who: str) -> str:
    return f"\n## Addendum {n} — {who}\nbody {who}\nRULINGS: none\nFILES. {who}\n"


# --------------------------------------------------------------------- issuing

def test_plant_two_sessions_reading_the_newest_by_hand_collide():
    """RED plant: today's practice. Both read 1622 and write 1623; the second landing is a new duplicate."""
    n_a = max(AN.ledger_numbers(HEAD)) + 1
    n_b = max(AN.ledger_numbers(HEAD)) + 1
    landed = HEAD + _block(n_a, "A")
    v = LSTG.prove_stageable(landed, landed + _block(n_b, "B"), mine=[n_b])
    assert not v.ok and v.new_duplicates == (1623,)


def test_twin_two_sessions_taking_numbers_never_collide(tmp_path):
    store = tmp_path / "numbers.jsonl"
    n_a = AN.take(store, HEAD, "A", at="t1")
    n_b = AN.take(store, HEAD, "B", at="t2")
    assert (n_a, n_b) == (1623, 1624)
    landed = HEAD + _block(n_a, "A")
    assert LSTG.prove_stageable(landed, landed + _block(n_b, "B"), mine=[n_b]).ok


def test_concurrent_takes_issue_distinct_numbers(tmp_path):
    store = tmp_path / "numbers.jsonl"
    got, errs = [], []

    def worker(i):
        try:
            got.append(AN.take(store, HEAD, f"S{i}", at=f"t{i}"))
        except Exception as exc:          # pragma: no cover - reported below
            errs.append(exc)

    ts = [threading.Thread(target=worker, args=(i,)) for i in range(12)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert not errs
    assert sorted(got) == list(range(1623, 1635))


def test_a_released_number_is_never_reissued(tmp_path):
    store = tmp_path / "numbers.jsonl"
    n = AN.take(store, HEAD, "A", at="t1")
    AN.release(store, n, "A", at="t2", why="abandoned")
    assert AN.take(store, HEAD, "B", at="t3") == n + 1
    states = {r["n"]: r["state"] for r in AN.status(AN.read_rows(store), HEAD)}
    assert states == {n: AN.RELEASED, n + 1: AN.OPEN}


def test_release_by_another_session_is_refused(tmp_path):
    store = tmp_path / "numbers.jsonl"
    n = AN.take(store, HEAD, "A", at="t1")
    with pytest.raises(AN.Refused):
        AN.release(store, n, "B", at="t2", why="not mine")


def test_the_issuer_never_goes_below_the_line(tmp_path):
    store = tmp_path / "numbers.jsonl"
    AN.take(store, HEAD, "A", at="t1")                    # 1623
    moved = HEAD + _block(1623, "A") + _block(1630, "hand")
    assert AN.take(store, moved, "B", at="t2") == 1631


def test_take_needs_a_session(tmp_path):
    with pytest.raises(AN.Refused):
        AN.take(tmp_path / "n.jsonl", HEAD, "", at="t")


def test_a_torn_store_line_is_skipped(tmp_path):
    store = tmp_path / "numbers.jsonl"
    store.write_text(json.dumps({"act": "take", "n": 1640, "session": "A"}) + "\n{torn\n", encoding="utf-8")
    assert AN.next_number(HEAD, AN.read_rows(store)) == 1641


# --------------------------------------------------------------- landing reading

def test_plant_a_hand_picked_number_another_session_holds_is_refused(tmp_path):
    store = tmp_path / "numbers.jsonl"
    AN.take(store, HEAD, "A", at="t1")                    # A holds 1623
    new = HEAD + _block(1623, "B")
    reasons = AN.landing_reasons(HEAD, new, "B", AN.read_rows(store))
    assert len(reasons) == 1 and "HELD by A" in reasons[0]


def test_twin_the_holder_lands_its_own_number(tmp_path):
    store = tmp_path / "numbers.jsonl"
    AN.take(store, HEAD, "A", at="t1")
    new = HEAD + _block(1623, "A")
    rows = AN.read_rows(store)
    assert AN.landing_reasons(HEAD, new, "A", rows) == []
    assert AN.landing_notes(HEAD, new, "A", rows) == []


def test_an_unissued_number_lands_with_a_hint_only():
    new = HEAD + _block(1623, "B")
    assert AN.landing_reasons(HEAD, new, "B", []) == []
    assert len(AN.landing_notes(HEAD, new, "B", [])) == 1


def test_a_released_number_held_by_nobody_is_not_refused(tmp_path):
    store = tmp_path / "numbers.jsonl"
    n = AN.take(store, HEAD, "A", at="t1")
    AN.release(store, n, "A", at="t2", why="abandoned")
    assert AN.landing_reasons(HEAD, HEAD + _block(n, "B"), "B", AN.read_rows(store)) == []


# ----------------------------------------------------------------------- rebase

B = HEAD.encode("utf-8")


def test_plant_a_ledger_built_on_a_moved_line_drops_the_peers_block():
    """RED plant: landing `mine` as built would drop the peer's 1623, which the stager refuses."""
    head = B + _block(1623, "peer").encode()
    mine = B + _block(1624, "me").encode()
    v = LSTG.prove_stageable(head.decode(), mine.decode(), mine=[1624])
    assert not v.ok and v.lost


def test_twin_rebase_appends_mine_after_the_peers_block():
    head = B + _block(1623, "peer").encode()
    mine = B + _block(1624, "me").encode()
    r = AN.rebase(B, mine, head)
    assert r.kind == "APPENDED"
    assert r.data == head + _block(1624, "me").encode()
    assert LSTG.prove_stageable(head.decode(), r.data.decode(), mine=[1624]).ok


def test_rebase_carries_a_dated_note_inside_an_existing_block():
    head = B + _block(1623, "peer").encode()
    mine = B.replace(b"body a\r\n", b"body a\r\n*Dated note under 1621:* corrected.\r\n")
    r = AN.rebase(B, mine, head)
    assert r.kind == "MERGED"
    assert b"*Dated note under 1621:* corrected.\r\n" in r.data and r.data.endswith(_block(1623, "peer").encode())
    assert LSTG.prove_stageable(head.decode(), r.data.decode(), notes_under=[1621]).ok


def test_rebase_keeps_every_byte_of_mixed_line_endings():
    head = B + _block(1623, "peer").encode()
    mine = B + _block(1624, "me").encode().replace(b"\n", b"\r\n")
    r = AN.rebase(B, mine, head)
    assert r.data.startswith(head) and r.data.endswith(_block(1624, "me").encode().replace(b"\n", b"\r\n"))


def test_rebase_refuses_an_overlap_with_the_peers_strike():
    head = B.replace(b"body a\r\n", b"~~body a~~ body A\r\n")
    mine = B.replace(b"body a\r\n", b"body a\r\n*Dated note:* x\r\n")
    r = AN.rebase(B, mine, head)
    assert r.kind == "REFUSED" and r.data is None


def test_two_notes_at_one_point_land_the_lines_note_first():
    peer = B.replace(b"body a\r\n", b"body a\r\nPEER note, landed first.\r\n")
    mine = B.replace(b"body a\r\n", b"body a\r\nMY note, landing second.\r\n")
    r = AN.rebase(B, mine, peer)
    assert r.kind == "MERGED"
    assert b"PEER note, landed first.\r\nMY note, landing second.\r\n" in r.data
    assert b"<<<<<<<" not in r.data and b"=======" not in r.data


def test_insertions_only_refuses_a_conflict_with_a_base_section():
    merged = (b"a\n<<<<<<< cl1069-head\nX\n||||||| cl1069-base\nold\n=======\nY\n>>>>>>> cl1069-mine\nb\n")
    assert AN._insertions_only(merged) is None
    clean = merged.replace(b"old\n", b"")
    assert AN._insertions_only(clean) == b"a\nX\nY\nb\n"


def test_rebase_on_an_unmoved_line_is_the_callers_bytes():
    mine = B + b"x\n"
    assert AN.rebase(B, mine, B) == AN.Rebase(mine, "UNMOVED")


def test_the_proof_refuses_a_merge_that_moved_other_lines():
    head = B + _block(1623, "peer").encode()
    mine = B + _block(1624, "me").encode()
    bad = head.replace(b"body peer\n", b"") + _block(1624, "me").encode()
    assert AN._proved(B, mine, head, bad) is not None
    assert AN._proved(B, mine, head, head + _block(1624, "me").encode()) is None


def test_rebase_onto_a_line_ending_without_a_newline():
    base = b"## Addendum 1\nRULINGS: none\nFILES. a\n"
    head = base + b"\n## Addendum 2\nRULINGS: none\nFILES. b"      # no final newline
    mine = base + b"\n## Addendum 3\nRULINGS: none\nFILES. c\n"
    r = AN.rebase(base, mine, head)
    assert r.kind == "APPENDED" and r.data == head + b"\n" + mine[len(base):]
