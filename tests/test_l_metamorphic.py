"""Phase 1.4 (GAP CLOSURE): determinism and perturbation as INVARIANTS.

Determinism: the same stores + the same threaded `now` must build the
same L — byte-identical except meta.seq, which is a monotonic counter BY
DESIGN (CR-023) and is asserted to be exactly the only difference.

Perturbation (metamorphic): appending ONE venue fill moves exactly the
keys that derive from the fills store — {fills, recon} — and nothing
else. A key that moves without a reason is a hidden coupling; a key that
fails to move is a dead wire.
"""

import copy
import json

import pytest

from adaptive_apex.reporting import l_emitter
from tests.frozen_stores import frozen_stores

NOW = 1.7893e9


def _strip_seq(obj):
    o = copy.deepcopy(obj)
    o.get("meta", {}).pop("seq", None)
    return o


def test_same_inputs_build_byte_identical_l_except_seq():
    # F25 (2026-09-22): both builds read ONE frozen snapshot of the stores.
    # Without it the three loops write between the two builds and a key
    # differs for a reason that has nothing to do with determinism - the pair
    # flaked four times in four days and passed every time it was re-run
    # alone. "Same inputs" has to MEAN the same inputs.
    with frozen_stores():
        a = l_emitter.build_l(now=NOW)
        b = l_emitter.build_l(now=NOW)
    assert a is not None and b is not None
    assert json.dumps(_strip_seq(a), sort_keys=True) == \
        json.dumps(_strip_seq(b), sort_keys=True)
    # CL-112 (F22, 2026-10-09): ~~`assert b["meta"]["seq"] == a["meta"]["seq"]
    # + 1   # the ONLY difference`~~ is struck. It asserted EXCLUSIVE use of a
    # counter the running loops share — the emit lock deliberately gives no
    # caller that (`_emit_lock_acquire`: "on timeout the emit proceeds WITHOUT
    # the lock") — so it failed whenever an emitter ran between the builds:
    # three consecutive runs at 30004 against 30003 on 2026-10-06, with the
    # live counter advancing about every three seconds. Determinism is the
    # byte-identity above. The counter's own contract (one per emit, never
    # backwards) is asserted where the counter can be owned exclusively:
    # `tests/test_emit_seq.py`, on a temporary path.


def test_one_extra_fill_moves_exactly_fills_and_recon(monkeypatch):
    # F25: the baseline and the perturbed build must see the SAME stores, or a
    # loop's write between them reads as a key the fill moved. The freeze is
    # the whole property: one appended fill is the only difference allowed.
    with frozen_stores():
        _run_perturbation(monkeypatch)


def _run_perturbation(monkeypatch):
    base = l_emitter.build_l(now=NOW)
    real_tail = l_emitter._tail_jsonl

    def tail(path, n=300):
        rows = real_tail(path, n)
        if rows is not None and "fills_unattributed" in str(path):
            rows = rows + [{"venue": "kraken", "fill_id": "TEST-PERTURB-1",
                            "symbol": "XXBTZUSD", "side": "buy",
                            "executed_at": "1789000000.0",
                            "quantity": 0.0001, "price": 50000.0,
                            "notional": 5.0, "fee": 0.004,
                            "fee_bps": 80.0, "captured_on": "2026-09-15",
                            "status": "HELD: perturbation test row"}]
        return rows

    real_count = l_emitter._count_lines

    def count(path):
        n = real_count(path)
        if n is not None and "fills_unattributed" in str(path):
            n += 1                      # the same appended row, both doors
        return n

    monkeypatch.setattr(l_emitter, "_tail_jsonl", tail)
    monkeypatch.setattr(l_emitter, "_count_lines", count)
    perturbed = l_emitter.build_l(now=NOW)
    moved = sorted(
        k for k in base
        if k != "meta" and json.dumps(base[k], sort_keys=True)
        != json.dumps(perturbed.get(k), sort_keys=True))
    assert moved == ["fills", "recon"], (
        f"one fill moved {moved} — expected exactly ['fills', 'recon']")


def test_a_loop_writing_between_the_two_builds_cannot_move_a_key(tmp_path, monkeypatch):
    """F25's own proof: the freeze is what makes 'same inputs' true.

    A store is appended to BETWEEN the two builds - which is exactly what the
    three loops do all day, and exactly what made this pair flake four times
    in four days. Inside the freeze the second build must still see the first
    build's bytes, so the two remain identical but for seq. Without the
    freeze this test is the flake, deliberately reproduced.

    CL-587 (F118, 2026-11-17): the "loop" wrote the LIVE
    `data/health/watcher_cadence.jsonl` and restored it from a copy taken
    before. The sealed suite's write fence refused that (a test may not write
    a live store), and in the live tree the restore would erase any row the
    real watcher appended in between: it writes every 5 minutes. The
    perturbation now goes to an estate of the test's own (`_cadence_estate`),
    frozen by the same freeze, so the property is proved without touching a
    live store.
    """
    moved = _moved_by_a_write_between_builds(tmp_path, monkeypatch, freeze=True)
    assert moved == [], \
        f"a write between the builds moved {moved} — the freeze is not holding"


#: The cadence rows of the test's own estate: a watcher on its 5-minute beat.
_CADENCE_ROWS = [{"epoch": NOW - 300.0 * (12 - i), "day": "2026-09-14", "alarms": 0}
                 for i in range(12)]


def _cadence_estate(tmp_path):
    """An estate root holding only the watcher's cadence store (CL-587)."""
    store = tmp_path / "estate" / "data" / "health" / "watcher_cadence.jsonl"
    store.parent.mkdir(parents=True)
    store.write_text("".join(json.dumps(r) + "\n" for r in _CADENCE_ROWS), encoding="utf-8")
    return tmp_path / "estate", store


def _moved_by_a_write_between_builds(tmp_path, monkeypatch, *, freeze: bool):
    """Build L twice over the test's own estate with a loop's append between
    the builds; the keys that moved. The freeze covers the estate's `data/`."""
    import contextlib
    import os
    import tests.frozen_stores as FS
    root, store = _cadence_estate(tmp_path)
    monkeypatch.setattr(FS, "DATA", os.path.join(str(root), "data") + os.sep)
    with (FS.frozen_stores() if freeze else contextlib.nullcontext()):
        a = l_emitter.build_l(root=str(root), now=NOW)
        with open(store, "a", encoding="utf-8") as fh:          # a loop writes
            fh.write(json.dumps({"epoch": NOW + 3600.0, "day": "2026-09-14",
                                 "alarms": 99, "note": "F25 perturbation"}) + "\n")
        b = l_emitter.build_l(root=str(root), now=NOW)
    assert a is not None and b is not None
    return sorted(k for k in set(a) | set(b) if k != "meta" and
                  json.dumps(a.get(k), sort_keys=True) != json.dumps(b.get(k), sort_keys=True))


def test_cl587_plant_without_the_freeze_the_same_write_moves_alive(tmp_path, monkeypatch):
    """RED plant (CL-587): the perturbation is one the comparison CAN see -
    unfrozen, the loop's append moves the `alive` key - so the frozen test's
    empty answer is the freeze holding, not a write nothing reads."""
    assert _moved_by_a_write_between_builds(tmp_path, monkeypatch, freeze=False) == ["alive"]
