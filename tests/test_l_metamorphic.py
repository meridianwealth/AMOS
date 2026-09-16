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

NOW = 1.7893e9


def _strip_seq(obj):
    o = copy.deepcopy(obj)
    o.get("meta", {}).pop("seq", None)
    return o


def test_same_inputs_build_byte_identical_l_except_seq():
    a = l_emitter.build_l(now=NOW)
    b = l_emitter.build_l(now=NOW)
    assert a is not None and b is not None
    assert json.dumps(_strip_seq(a), sort_keys=True) == \
        json.dumps(_strip_seq(b), sort_keys=True)
    assert b["meta"]["seq"] == a["meta"]["seq"] + 1   # the ONLY difference


def test_one_extra_fill_moves_exactly_fills_and_recon(monkeypatch):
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
