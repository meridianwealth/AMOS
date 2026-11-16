"""F118 / CL-565: mc_cl404's H1 reads "no cited receipt missing after the next sync".

A section 46.3 repair RULED by Hussain, "1" (ledger 266a429c), carried as
amendment 5 of `artifacts/mc_cl404_receipt_chain_anchor/preregistration.md`.
H1 read the raw disk at a world's end, before any writer ran a sync, so it was
RED on every run while the chain behaved as ruled (amendment 4's trace: every
receipt missing at the end was back at the next sync).

The RED plant is the gate's own `no-anchor` plant on the real path: the mirror
is never written, a rewind loses cited receipts for good, and H1 must still
fail. The GREEN twin is the same world with the shipped heal policy. The
synthetic pair pins the reading itself: dangling at the end and healed at the
sync passes; still missing after the sync fails; a world with no after-sync
measure fails (never read as clean).
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "scripts"))

import mc_cl404_receipt_chain_anchor as gate  # noqa: E402

SEED, WORLD = 20261027, 0      # the gate's first fixed seed; world 0 is even (no divergence plant)


def test_h1_fails_when_the_mirror_is_never_written_on_the_real_path():
    """RED plant: the no-anchor plant loses cited receipts for good, so H1
    still fails under the after-sync reading."""
    m = gate.run_world("H", SEED, WORLD, "no-anchor")
    assert m["DANGLING_AFTER_SYNC"] > 0
    v = gate.h1_verdict([m])
    assert v["ok"] is False and v["worlds_failed"] == 1


def test_h1_holds_on_the_same_world_with_the_shipped_heal():
    """GREEN twin: the same seed and world through the shipped policy."""
    m = gate.run_world("H", SEED, WORLD, None)
    v = gate.h1_verdict([m])
    assert v["ok"] is True and v["worlds_failed"] == 0


def test_a_receipt_missing_at_the_end_and_healed_at_the_sync_passes_h1():
    """The repair itself: the end-of-world reading is kept, descriptive only."""
    v = gate.h1_verdict([{"DANGLING": 5, "DANGLING_AFTER_SYNC": 0}])
    assert v["ok"] is True
    assert v["worlds_dangling_at_end"] == 1
    assert "DANGLING_AFTER_SYNC" in v["reads"]


def test_a_receipt_still_missing_after_the_sync_fails_h1():
    v = gate.h1_verdict([{"DANGLING": 0, "DANGLING_AFTER_SYNC": 0},
                         {"DANGLING": 3, "DANGLING_AFTER_SYNC": 3}])
    assert v["ok"] is False and v["worlds_failed"] == 1


def test_a_world_without_the_after_sync_measure_fails_h1_and_no_worlds_is_not_a_pass():
    assert gate.h1_verdict([{"DANGLING": 0}])["ok"] is False
    assert gate.h1_verdict([])["ok"] is False
