"""MX-07 Phase A — the hash-chained receipts store (Builder Track G-03).

THE GAP, NAMED (R3): the estate had no receipts mechanism at all — fills
emitted `rcp` as a "pending" disclosure, `learned` stayed empty by law 10
(no entry without a receipt), and nothing could prove after the fact that
a recorded event had not been altered. Prior art on disk is a different
shape: data/health/append_only_snapshots.json guards whole files with
{length, sha256}; it cannot localise a tamper to a row. R-gate record:
apex_wiring_charter_v41/charter/research/R-G03.md.

WHAT THIS DOES BEYOND WHAT ANY CHECK REQUIRES: the chain is consultable
by ANY writer for ANY event kind (fill, lesson, drill, ...) — it is the
estate's receipt authority, not a fills accessory. Verification walks the
whole chain and distinguishes EMPTY / VALID / TAMPERED / TORN, so a
reader can disclose the exact posture instead of a boolean.

PHASE A HONESTY: rows carry `signed: false`, deliberately and visibly —
the signature layer (passkey per MX-07 step2) is a ruled follow-on
(R-G03 questions 2). Absence of a signature is stated as absence, never
simulated.

DETERMINISM: no wall-clock reads — every timestamp is threaded in from
the event's own record. Canonicalisation is pinned (sorted keys, compact
separators, ensure_ascii, allow_nan=False) and golden-vectored in
tests/test_receipts_chain.py; if the same row ever hashes differently
across interpreters, that test fails before anything trusts the chain.
"""

from __future__ import annotations

import hashlib
import json
import os
from typing import Optional

CHAIN_BASENAME = "chain.jsonl"
GENESIS = "0" * 64

#: Verification postures — words, not booleans, per the estate's rule
#: that a reader discloses what it found.
EMPTY = "EMPTY"
VALID = "VALID"
TAMPERED = "TAMPERED"
TORN = "TORN"


def chain_path(root: str) -> str:
    return os.path.join(root, "data", "receipts", CHAIN_BASENAME)


def _canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _row_hash(seq: int, prev_hash: str, t: str, kind: str, event: dict,
              signed: bool = False) -> str:
    # `signed` is INSIDE the hashed material — the V-gate's byte-flip
    # harness found it escapable outside (seed 20260916, trial 29:
    # renaming the key silently dropped the field). A signature claim
    # that can be altered without breaking the chain is a backdoor.
    material = {"seq": seq, "prev_hash": prev_hash, "t": t,
                "kind": kind, "event": event, "signed": signed}
    return hashlib.sha256(_canonical(material)).hexdigest()


def _read_rows(path: str):
    """Rows plus a torn-tail flag. A final line that does not parse is a
    torn write, not a chain break — the distinction matters to posture."""
    rows, torn = [], False
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().split("\n")
    except OSError:
        return [], False
    lines = [l for l in lines if l != ""] or []
    for i, line in enumerate(lines):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            if i == len(lines) - 1:
                torn = True
            else:
                rows.append({"_unparseable": line})
            break
    return rows, torn


def verify(path: str) -> dict:
    """Walk the chain. Returns {posture, rows, bad_seq, reason}.
    EMPTY is its own posture — an empty ledger is never 'valid with zero
    rows implied' (V-gate invariant 5)."""
    rows, torn = _read_rows(path)
    if not rows and not torn:
        return {"posture": EMPTY, "rows": 0, "bad_seq": None,
                "reason": "no receipts exist"}
    prev = GENESIS
    for i, r in enumerate(rows):
        if "_unparseable" in r:
            return {"posture": TAMPERED, "rows": len(rows), "bad_seq": i,
                    "reason": "unparseable row inside the chain"}
        if "signed" not in r:
            return {"posture": TAMPERED, "rows": len(rows), "bad_seq": i,
                    "reason": f"row {i} carries no signed field"}
        expect = _row_hash(r.get("seq"), r.get("prev_hash"), r.get("t"),
                           r.get("kind"), r.get("event"),
                           signed=r.get("signed"))
        if r.get("prev_hash") != prev or r.get("hash") != expect \
                or r.get("seq") != i:
            return {"posture": TAMPERED, "rows": len(rows), "bad_seq": i,
                    "reason": "hash/prev_hash/seq mismatch at row "
                              f"{i}"}
        prev = r["hash"]
    if torn:
        return {"posture": TORN, "rows": len(rows), "bad_seq": len(rows),
                "reason": "trailing partial line (torn write) after a "
                          "valid chain"}
    return {"posture": VALID, "rows": len(rows), "bad_seq": None,
            "reason": "chain verifies end to end"}


def append(path: str, *, t: str, kind: str, event: dict) -> dict:
    """Append one receipt. Refuses to extend a chain that does not
    verify — a receipt on a broken chain would launder the break."""
    state = verify(path)
    if state["posture"] not in (EMPTY, VALID):
        raise ValueError(
            f"receipts chain is {state['posture']} ({state['reason']}) — "
            "refusing to append; repair is an operator act")
    rows, _ = _read_rows(path)
    seq = len(rows)
    prev = rows[-1]["hash"] if rows else GENESIS
    h = _row_hash(seq, prev, t, kind, event, signed=False)
    row = {"seq": seq, "prev_hash": prev, "hash": h, "t": t,
           "kind": kind, "event": event, "signed": False}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    return row


def receipt_id(row: dict) -> str:
    return "rcp:" + row["hash"][:12]


def find(path: str, *, kind: str, key: str, value) -> Optional[dict]:
    """First receipt whose event[key] == value, or None. Linear scan —
    honest at the estate's current scale; an index is a later act."""
    rows, _ = _read_rows(path)
    for r in rows:
        if r.get("kind") == kind and isinstance(r.get("event"), dict) \
                and r["event"].get(key) == value:
            return r
    return None
