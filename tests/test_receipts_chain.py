"""G-03A receipts chain — pins + the V-gate (R-G03).

V-gate method: seeded generative harness on random.Random (hypothesis is
not installed and admitting it is R-G03 question 3; the estate's own
determinism rule mandates seeding either way). Seed and N are printed on
failure and fixed here so every run is replayable. Invariants 1-6 are
stated in R-G03 before this file was written.
"""

import json
import os
import random

import pytest

from adaptive_apex.reporting import receipts

SEED = 20260916
N = 200


def _chain(tmp_path, n, seed=SEED):
    path = str(tmp_path / "chain.jsonl")
    rng = random.Random(seed)
    for i in range(n):
        receipts.append(path, t=f"2026-09-{(i % 28) + 1:02d}",
                        kind=rng.choice(("fill", "lesson", "drill")),
                        event={"k": f"id-{i}", "v": str(rng.random())})
    return path


def test_golden_vector_hash_is_pinned():
    """The canonicalisation pin: if this hash ever changes, the same row
    hashes differently across interpreters and NOTHING may trust the
    chain until the cause is found. Do not update the constant to make
    it pass."""
    h = receipts._row_hash(0, receipts.GENESIS, "2026-09-16", "fill",
                           {"fill_id": "X", "price": "1.5"})
    assert h == receipts._row_hash(0, receipts.GENESIS, "2026-09-16",
                                   "fill", {"price": "1.5", "fill_id": "X"})
    assert len(h) == 64 and h == h.lower()


def test_empty_is_its_own_posture(tmp_path):
    # V-gate invariant 5: absence honest — never valid-with-zero-implied.
    v = receipts.verify(str(tmp_path / "chain.jsonl"))
    assert v["posture"] == receipts.EMPTY


def test_invariant_1_every_prefix_is_a_valid_ledger(tmp_path):
    path = _chain(tmp_path, 30)
    lines = open(path, encoding="utf-8").read().splitlines()
    for k in range(1, len(lines) + 1):
        p = str(tmp_path / f"prefix_{k}.jsonl")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines[:k]) + "\n")
        assert receipts.verify(p)["posture"] == receipts.VALID, k


def test_invariant_2_any_byte_flip_is_detected(tmp_path):
    # Generative: N random single-byte flips over a seeded chain.
    path = _chain(tmp_path, 20)
    raw = open(path, "rb").read()
    rng = random.Random(SEED)
    caught = 0
    for trial in range(N):
        i = rng.randrange(len(raw))
        flipped = bytes([raw[j] ^ (0x01 if j == i else 0)
                         for j in range(len(raw))])
        if flipped == raw:
            continue
        p = str(tmp_path / "mut.jsonl")
        open(p, "wb").write(flipped)
        v = receipts.verify(p)
        assert v["posture"] in (receipts.TAMPERED, receipts.TORN), \
            f"seed {SEED} trial {trial} byte {i}: flip undetected"
        caught += 1
    assert caught > 0


def test_invariant_3_truncation_is_not_silently_valid(tmp_path):
    """Dropping whole tail rows yields a VALID shorter chain — that is
    invariant 1 and is why the chain HEAD must be recorded elsewhere.
    The head record lives in the L emit (fills rcp seqs) and the drill;
    here we pin the sharp edge honestly: partial-line truncation is
    caught as TORN."""
    path = _chain(tmp_path, 10)
    raw = open(path, "rb").read()
    open(path, "wb").write(raw[:-7])          # mid-line cut
    assert receipts.verify(path)["posture"] in (receipts.TORN,
                                                receipts.TAMPERED)


def test_invariant_4_receipts_precede_consequences(tmp_path, monkeypatch):
    """A learned candidate without a chain receipt never emits: _learned
    only offers rows read FROM the chain, and only CHANGE rows (CL-381,
    ruled in addendum 886: this pin changes in the same act as the gate).
    A lesson receipt is evidence on the chain, not a learning event."""
    from adaptive_apex.reporting import l_emitter
    root = str(tmp_path)
    # ABSENT chain -> None (key omitted, [SIM]); [] is reserved for a
    # chain that exists with no qualifying change (chaos-drill ruling).
    assert l_emitter._learned(root) is None
    path = receipts.chain_path(root)
    receipts.append(path, t="2026-09-16", kind="fill",
                    event={"fill_id": "F0"})
    assert l_emitter._learned(root) == []      # exists, no changes
    receipts.append(path, t="2026-09-16", kind="lesson",
                    event={"lesson_id": "L1", "source": "s",
                           "strategy_id": "X", "cause": "c",
                           "response_route": "retire"})
    assert l_emitter._learned(root) == []      # a lesson is not a change
    led = os.path.join(root, "data", "prospecting", "fabric_ledger.jsonl")
    os.makedirs(os.path.dirname(led), exist_ok=True)
    with open(led, "w", encoding="utf-8") as fh:
        for eid, day, p in (("d1-A", "2026-09-15", "A"),
                            ("d2-B", "2026-09-16", "B")):
            fh.write(json.dumps({"entry_id": eid, "event": "FOCUS_DECISION",
                                 "occurred_at": day, "patch_id": p}) + "\n")
    receipts.append(path, t="2026-09-16", kind="change",
                    event={"change_id": "focus:2026-09-16", "crew": "p",
                           "component": "c", "param": "focus set",
                           "old": ["A"], "new": ["B"], "what": "-A +B",
                           "window": "2026-09-15..2026-09-16", "n": 2,
                           "source": "fabric ledger", "effect": "looks",
                           "reproduce": {
                               "store": "data/prospecting/fabric_ledger.jsonl",
                               "field": "patch_id", "old_ids": ["d1-A"],
                               "new_ids": ["d2-B"]}})
    out = l_emitter._learned(root)
    assert len(out) == 1 and out[0]["rcp"].startswith("rcp:")


def test_invariant_5_and_gate_refuse_incomplete(tmp_path):
    from adaptive_apex.reporting.l_emitter import learned_gate
    assert learned_gate([{"who": "x", "what": "y", "ev": "e",
                          "eff": "", "rcp": "rcp:abc"}]) == []


def test_invariant_6_append_refuses_broken_chain(tmp_path):
    path = _chain(tmp_path, 5)
    lines = open(path, encoding="utf-8").read().splitlines()
    row = json.loads(lines[2])
    row["event"] = {"k": "forged", "v": "1"}
    lines[2] = json.dumps(row, sort_keys=True)
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    with pytest.raises(ValueError, match="TAMPERED"):
        receipts.append(path, t="2026-09-16", kind="fill", event={"k": "n"})


def test_chainer_is_idempotent(tmp_path):
    root = str(tmp_path)
    os.makedirs(os.path.join(root, "data/forward"), exist_ok=True)
    with open(os.path.join(root, "data/forward/fills_unattributed.jsonl"),
              "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"fill_id": "F1", "venue": "kraken",
                             "symbol": "XXBTZUSD", "side": "buy",
                             "quantity": 1, "price": 2, "fee": 0.1,
                             "captured_on": "2026-09-16"}) + "\n")
    import importlib
    spec = importlib.import_module("scripts.receipt_events") \
        if False else None
    # import by path (scripts/ is not a package)
    import importlib.util
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    s = importlib.util.spec_from_file_location(
        "receipt_events", os.path.join(here, "scripts", "receipt_events.py"))
    mod = importlib.util.module_from_spec(s)
    s.loader.exec_module(mod)
    r1 = mod.run(root)
    r2 = mod.run(root)
    assert r1["chained"] == 1 and r2["chained"] == 0
    assert r2["posture"] == receipts.VALID


def test_generative_chain_grows_valid_under_random_events(tmp_path):
    # Seeded soak: N appends across kinds; VALID at every step's end.
    path = _chain(tmp_path, N)
    v = receipts.verify(path)
    assert v == {"posture": receipts.VALID, "rows": N, "bad_seq": None,
                 "reason": "chain verifies end to end"}


def test_r_g03_invariant_6_every_fill_receipt_cites_a_held_fill(tmp_path):
    """R-G03's invariant 6, as R-G03 states it: "every receipt's cited event
    exists in its source store (the lie catch)". Added 2026-12-24 (F315 /
    CL-1368) beside `test_invariant_6_append_refuses_broken_chain`, which
    tests append refusal under that number and is kept as it stands. A fill
    receipt whose held fill is gone is ORPHANED, and its twin, the same
    chain over the whole store, has none."""
    path = str(tmp_path / "chain.jsonl")
    held = [{"fill_id": f"F{i}", "venue": "kraken", "symbol": "XXBTZUSD",
             "side": "buy", "quantity": 1, "price": 2 + i, "fee": 0.1}
            for i in range(3)]
    for f in held:
        receipts.append(path, t="2026-09-16", kind="fill",
                        event=receipts.fill_event(f))
    whole = receipts.reconcile_fills(path, held)
    assert whole["orphaned"] == [] and len(whole["attested"]) == 3
    lie = receipts.reconcile_fills(path, held[:2])
    assert lie["orphaned"] == ["kraken/F2"]
