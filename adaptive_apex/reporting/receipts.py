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

ONE WRITER AT A TIME (F113 / CL-393, 2026-10-26). An append reads the tail
and writes the row after it; until this fold nothing spanned the two, so two
processes that read one tail both wrote the same seq on the same prev_hash,
the chain read TAMPERED from that row on, and every later append was
refused. Measured with real processes (`scripts/mc_cl393_receipt_chain_lock.py`,
plant `--plant-head`): six writers forked the chain within its first five
rows and 174 of 180 appends were refused, in 2 of 2 worlds. Now `append`
holds `locked_append.pair_lock` (an OS lock on `<path>.rwlock`) across
verify, read and write, and `append_once` holds the same lock across the
find that decides whether an event is already receipted — the backfill's
find-then-append was the same race one step earlier, and it receipted one
event twice.

What the lock gives beyond the check (each pinned by a plant in the gate):
the lock file sits BESIDE the chain, so a release writing through its
`data/` junction and a tool writing through the live path take ONE lock
(a lock keyed by the path string forked the chain in 2 of 2 worlds); it is
an OS lock, released when its holder dies, so a killed writer does not wedge
the chain (a lock that is a file's existence blocked the next append past
10 s). What it does NOT give: safety against a writer that bypasses this
module, a lock on a network share (SQLite's locking page warns those are
unreliable), or atomicity of the single write against a power cut — a
partial last line still reads TORN and refuses, and repair stays an
operator act. Research: `research/R-CL393-receipt-chain-lock.md`.
"""

from __future__ import annotations

import hashlib
import json
import os
from typing import Optional, Tuple

from adaptive_apex.governance.locked_append import pair_lock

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
    verify — a receipt on a broken chain would launder the break.

    Holds the chain's lock from the verify to the fsync (CL-393), so the
    seq and prev_hash it computes are the tail it writes after. Raises
    `locked_append.AppendLockTimeout` if the lock is not had in 30 s:
    nothing is written then, never an unlocked write."""
    with pair_lock(path):
        return _append_locked(path, t=t, kind=kind, event=event)


def append_once(path: str, *, t: str, kind: str, event: dict,
                key: str) -> Tuple[dict, bool]:
    """(row, appended): the receipt of the event whose `event[key]` this
    one carries, appending it only if no receipt of that `kind` holds it.

    The find and the append run under ONE hold of the chain's lock, so two
    writers receipting the same event cannot both find it absent (CL-393:
    the backfill's unlocked find-then-append did exactly that). Refuses a
    chain that does not verify, as `append` does — a find on a broken chain
    would answer from rows nobody may trust."""
    if key not in event:
        raise KeyError(f"event carries no {key!r}: nothing to receipt once by")
    with pair_lock(path):
        state = verify(path)
        if state["posture"] not in (EMPTY, VALID):
            raise ValueError(
                f"receipts chain is {state['posture']} ({state['reason']}) — "
                "refusing to append; repair is an operator act")
        hit = find(path, kind=kind, key=key, value=event[key])
        if hit is not None:
            return hit, False
        return _append_locked(path, t=t, kind=kind, event=event), True


def _append_locked(path: str, *, t: str, kind: str, event: dict) -> dict:
    """The append's body; the caller holds `pair_lock(path)`."""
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
