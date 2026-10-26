"""F113 / CL-393 — the receipt chain's append under a lock.

Each race is run with REAL processes through the gate's own arenas
(`scripts/mc_cl393_receipt_chain_lock.py`), the built module as the twin and
the pre-fold pattern as the plant, on one seed per test. The plants are
asserted to FIRE, so a test that went quiet because its arena stopped racing
fails rather than passes. The in-process tests pin the API's edges.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import mc_cl393_receipt_chain_lock as G  # noqa: E402
from adaptive_apex.governance.locked_append import pair_lock  # noqa: E402
from adaptive_apex.reporting import receipts  # noqa: E402

SEED = 20261026
#: the postures a lost race leaves: a fork, or a line torn by interleaved writes
BROKEN = (receipts.TAMPERED, receipts.TORN)


# ------------------------------------------------------------ the races ---

def test_six_writers_do_not_fork_the_chain(tmp_path):
    r = G.i1_no_fork(str(tmp_path), SEED, None)
    assert r["ok"], r
    assert r["rows"] == G.P * G.K and r["refused"] == 0


def test_the_pre_fold_append_forks_it_in_the_same_arena(tmp_path):
    r = G.i1_no_fork(str(tmp_path), SEED, "head")
    # Interleaved unlocked writes either fork the chain (TAMPERED) or tear its
    # last line (TORN); both refuse every later append. Measured 2026-10-26:
    # the junction twin read TORN on 1 of 5 live-tree runs, so TAMPERED alone
    # was this test's own false invariant.
    assert not r["ok"] and r["posture"] in BROKEN and r["refused"] > 0, r


def test_concurrent_backfills_receipt_each_event_once(tmp_path):
    r = G.i2_one_receipt(str(tmp_path), SEED, None)
    assert r["ok"] and r["duplicates"] == 0 and r["rows"] == G.M, r


def test_an_unlocked_find_then_append_receipts_one_event_twice(tmp_path):
    r = G.i2_one_receipt(str(tmp_path), SEED, "find-then-append")
    assert not r["ok"] and r["duplicates"] > 0, r


@pytest.mark.skipif(os.name != "nt", reason="the release model's junction is a Windows directory junction")
def test_a_junction_spelling_and_the_real_path_take_one_lock(tmp_path):
    r = G.i4_spellings(str(tmp_path), SEED, None)
    assert r["ok"], r


@pytest.mark.skipif(os.name != "nt", reason="the release model's junction is a Windows directory junction")
def test_a_lock_keyed_by_the_path_string_lets_the_junction_fork_it(tmp_path):
    r = G.i4_spellings(str(tmp_path), SEED, "lock-by-spelling")
    assert not r["ok"] and r["posture"] in BROKEN and r["refused"] > 0, r


def test_a_killed_lock_holder_does_not_block_the_next_append(tmp_path):
    r = G.i5_dead_holder(str(tmp_path), SEED, None)
    assert r["ok"] and r["waited_s"] <= G.DEAD_WAIT_S, r


def test_a_lock_that_is_a_files_existence_is_left_behind_by_a_killed_holder(tmp_path):
    r = G.i5_dead_holder(str(tmp_path), SEED, "lockfile-exists")
    assert not r["ok"] and not r["appended"], r


# ------------------------------------------------------------ the edges ---

def test_a_real_torn_tail_still_reads_torn_and_refuses(tmp_path):
    assert G.i6_torn_tail(str(tmp_path), SEED, None)["ok"]
    assert not G.i6_torn_tail(str(tmp_path / "plant"), SEED, "drop-torn-tail")["ok"]


def test_the_locked_append_writes_the_same_bytes_as_the_pre_fold_one(tmp_path):
    assert G.i7_same_bytes(str(tmp_path), SEED)["ok"]


def test_append_waits_for_a_lock_another_thread_holds(tmp_path):
    path = str(tmp_path / "chain.jsonl")
    held, done = threading.Event(), {}

    def holder():
        with pair_lock(path):
            held.set()
            time.sleep(0.4)
            done["released"] = time.monotonic()

    t = threading.Thread(target=holder)
    t.start()
    held.wait(5)
    receipts.append(path, t="2026-10-26", kind="fill", event={"a": 1})
    appended = time.monotonic()
    t.join()
    assert appended >= done["released"], "the append ran while another thread held the chain's lock"
    assert receipts.verify(path)["posture"] == receipts.VALID


def test_append_once_returns_the_existing_receipt_and_appends_a_new_one(tmp_path):
    path = str(tmp_path / "chain.jsonl")
    row, new = receipts.append_once(path, t="2026-10-26", kind="fill",
                                    event={"fill_id": "A", "p": "1"}, key="fill_id")
    again, new2 = receipts.append_once(path, t="2026-10-27", kind="fill",
                                       event={"fill_id": "A", "p": "2"}, key="fill_id")
    other, new3 = receipts.append_once(path, t="2026-10-26", kind="lesson",
                                       event={"fill_id": "A"}, key="fill_id")
    assert (new, new2, new3) == (True, False, True)
    assert again == row and again["event"]["p"] == "1"
    assert receipts.verify(path)["rows"] == 2


def test_append_once_refuses_a_broken_chain_and_an_event_without_its_key(tmp_path):
    path = str(tmp_path / "chain.jsonl")
    receipts.append(path, t="2026-10-26", kind="fill", event={"fill_id": "A"})
    with pytest.raises(KeyError):
        receipts.append_once(path, t="2026-10-26", kind="fill", event={"x": 1}, key="fill_id")
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    row = json.loads(lines[0])
    row["event"]["fill_id"] = "B"                     # a tamper the hash no longer covers
    Path(path).write_text(json.dumps(row, sort_keys=True) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        receipts.append_once(path, t="2026-10-26", kind="fill",
                             event={"fill_id": "C"}, key="fill_id")


def test_the_backfill_receipts_each_event_once_across_reruns(tmp_path):
    import receipt_events
    fills = tmp_path / "data" / "forward" / "fills_unattributed.jsonl"
    fills.parent.mkdir(parents=True)
    fills.write_text("".join(json.dumps({"fill_id": f"F{i}", "executed_at": 1790000000 + i,
                                         "venue": "kraken", "symbol": "BTC-USD", "side": "buy",
                                         "quantity": 1, "price": 2, "fee": 0}) + "\n"
                             for i in range(3)), encoding="utf-8")
    first = receipt_events.run(str(tmp_path))
    second = receipt_events.run(str(tmp_path))
    assert (first["chained"], second["chained"]) == (3, 0)
    assert second["posture"] == receipts.VALID and second["rows"] == 3
