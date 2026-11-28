"""C11 (charter build order, 2026-09-19; B-022 / B-023): the inbox's
read / saved / archived state as a LEDGER fold, not a device's memory.

The page's Read / Save / Archive marks persisted per device (localStorage,
B-022's first fix) and were lost on any other device. A mark is now a
signed PREFERENCE record on the bridge's append-only inputs ledger
(``object: "preference"``, payload ``{kind: "inbox_state", v: 1, key, st}``)
and this projection folds the NEWEST valid record per key. The page reads
the fold back through ``L.inboxState``; its device memory is a convenience
until the ledger echoes, never the record.

Read side only (reporting/ is an observer prefix): nothing here writes and
nothing here reads a clock — order is the ledger's own.
"""
from __future__ import annotations

import json
from typing import Optional

from adaptive_apex.reporting.runs_projection import read_rows


def inputs_ledger_path(charter_root: str) -> str:
    """The bridge's append-only inputs ledger (charter law 6). Spelled here
    so the emitter's closure never reaches the executor (an observer reads
    stores; it never imports a runner — pinned by AST in the emitter's
    tests)."""
    import os
    return os.path.join(charter_root, "state", "inputs.jsonl")

OBJECT = "preference"
KIND = "inbox_state"
VERSION = 1
#: The states the page offers, and nothing else — an unknown word is
#: refused, never rendered.
STATES = ("unread", "read", "saved", "archived")
#: The key is the item's title, sliced as the page slices it (a priori: the
#: emitted inbox carries no id — B-023 notes it; the title is the key the
#: page already used for its device memory).
KEY_CHARS = 120


def validate(record: dict) -> tuple:
    """(state dict, None) or (None, reason); a non-inbox preference is
    simply not ours (None, None)."""
    if not isinstance(record, dict) or record.get("object") != OBJECT:
        return None, None
    raw = record.get("payload")
    try:
        p = json.loads(raw) if isinstance(raw, str) else None
    except json.JSONDecodeError:
        p = None
    if not isinstance(p, dict) or p.get("kind") != KIND:
        return None, None                  # another preference; not ours
    if p.get("v") != VERSION:
        return None, f"inbox_state v{p.get('v')!r} is not v{VERSION}"
    key = p.get("key")
    if not isinstance(key, str) or not key.strip():
        return None, "inbox_state names no key"
    st = p.get("st")
    if st not in STATES:
        return None, f"state {st!r} is not one of {STATES}"
    return {"key": key[:KEY_CHARS], "st": st, "id": str(record.get("id")),
            "at": record.get("ts"), "requester": record.get("requester"),
            "sim": bool(record.get("sim"))}, None


def fold(rows: list) -> dict:
    """Newest valid record per key, in ledger order. Returns
    {states: {key: {...}}, count, refused[-5:]}."""
    states, refused, count = {}, [], 0
    for r in rows:
        v, why = validate(r)
        if v is None:
            if why:
                refused.append({"id": str(r.get("id")), "why": why})
            continue
        count += 1
        states[v["key"]] = v
    return {"states": states, "count": count, "refused": refused[-5:]}


def project(charter_root: str) -> dict:
    """What the emitter carries as `inboxState`. An absent ledger is a
    STATED absence (the `runs` shape), never an omitted key — SLICE names
    the key and the emitter's own census pins that every named key is
    emitted."""
    import os
    path = inputs_ledger_path(charter_root)
    if not os.path.exists(path):
        return {"store": "absent — no inputs ledger on the bridge yet",
                "count": 0, "keys": 0, "states": {}, "refused": [],
                "note": "no mark can be read back until the bridge has "
                        "filed one; a device's own memory stands in and "
                        "the page says so"}
    rows, torn = read_rows(path)
    f = fold(rows)
    return {"store": "present" + (" — torn tail line, reported" if torn else ""),
            "count": f["count"], "keys": len(f["states"]),
            "states": f["states"], "refused": f["refused"],
            "note": ("the newest signed inbox_state per item title (sliced to "
                     f"{KEY_CHARS}) on the bridge's ledger; a device's own memory "
                     "is a convenience until this reads back")}
