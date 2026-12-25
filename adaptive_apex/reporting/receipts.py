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

A REWOUND CHAIN STILL VERIFIES (F58 / CL-404, 2026-10-27). `verify` walks
from GENESIS, so every PREFIX of a valid chain is itself VALID: a chain a git
checkout, a `clean -x` or a restore of an older tree has cut back reads
exactly as healthy as the one it replaced. This is the truncation weakness of
any hash chain kept by one party (Schneier & Kelsey 1999; Crosby & Wallach
2009, whose auditors keep earlier commitments for this reason; Certificate
Transparency's clients keep the last signed head, RFC 9162). Measured on the
live chain of 18 rows (`research/R-CL404-receipt-chain-store.md` §2): a
rewind to 9 rows or fewer lost both `run` receipts for good and left three
cited receipt ids dangling, and the backfill then re-receipted the remaining
events under NEW ids.

So, when `HEAL_POLICY` is "heal" — the fold shipped "off" by the gate's
pre-registered rule, and ruling R-CL404-2 turned it on (ledger addendum 927,
2026-10-28; see the constant) — every append first brings the chain and an
out-of-tree MIRROR of it into agreement, under the same lock (`_sync_anchor`). The mirror lives under
git's common directory (`live_tree.home`), which no working-tree operation
reaches, and holds exactly the bytes this module wrote:

    SAME / FIRST     nothing to do (FIRST takes the mirror)
    CAUGHT_UP        the chain verifies and has grown past the mirror (a write
                     the mirror missed): the mirror is raised to it
    HEALED           the chain is a strict BYTE PREFIX of the mirror (a
                     rewind, or deleted): the missing bytes are written back,
                     and nothing else — every restored byte is one this
                     module once wrote, the chain's own hashes prove it
    BEHIND           as HEALED, under `HEAL_POLICY = "refuse"`: refused
    DIVERGED         neither is a prefix of the other: refused, an operator
                     act (`accept`, or restore by hand) — healing over a
                     divergence would discard rows somebody wrote

Every heal, catch-up, refusal and accept is a row in the anchor's own event
file beside the mirror. `HEAL_POLICY` is the one-word revert ("refuse" stops
at BEHIND, "off" restores the behaviour before this fold). A chain outside a
live tree (a test's tmp root, an estate copy carrying its private clone) is
UNANCHORED and behaves exactly as before.

What the anchor does NOT give: protection from an actor who can write the
mirror too — the same account can rewind both together, and no local anchor
can see that (Parno et al. 2011, Memoir; Matetic et al. 2017, ROTE); the
weekly evidence snapshot is then the only witness, to its own date.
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


# ------------------------------------------------ the out-of-tree anchor (CL-404)
#: "heal" restores a strict byte prefix from the mirror; "off" is the
#: behaviour before CL-404 (no mirror is read or written); "refuse" refuses a
#: chain behind the mirror and exists for the gate's comparison arm ONLY —
#: with the mirror written first it wedges on a writer's crash (Memoir's
#: wedge, measured: thousands of refusals of chains that had lost nothing).
#:
#: "off" BY THE PRE-REGISTERED RULE, not by preference (the research note
#: §4): the gate's D1 adopts "heal" only if every invariant holds, and H1
#: ("no cited receipt off the FINAL chain") failed on every run, because a
#: rewind on a world's last step is read before any append can heal it — no
#: local design can pass it without a git hook that does not exist. Every
#: receipt the gate saw missing was back at the next sync. Turning this to
#: "heal" is RULING R-CL404-2, raised for Hussain with that evidence.
#:
#: RULED 2026-10-28, ledger addendum 927 (Hussain, "yes"): "heal". The fold
#: shipped "off" by D1 as above; the ruling adopts "heal" on the measured
#: record (0 receipts lost for good, 0 invented, 0 false refusals in 1,800
#: heal worlds; "off" lost 6,790 in 600 of 600). H1's wording is unchanged by
#: the ruling: a rewind on a world's last step is still read short until the
#: next append. "off" remains the one-word revert.
HEAL_POLICY = "heal"
MIRROR = "chain.mirror.jsonl"
ANCHOR_EVENTS = "anchor_events.jsonl"
SAME, FIRST, CAUGHT_UP, HEALED = "SAME", "FIRST", "CAUGHT_UP", "HEALED"
BEHIND, DIVERGED, UNANCHORED, AHEAD = "BEHIND", "DIVERGED", "UNANCHORED", "AHEAD"
_ANCHOR_CACHE: dict = {}


def anchor_dir(path: str) -> Optional[str]:
    """Where the mirror of the chain at `path` lives, or None (UNANCHORED).

    Only the chain at `<root>/data/receipts/chain.jsonl` of a LIVE tree is
    anchored: `live_tree.is_live_tree` reads a release as the live tree it
    names (so a write through the release's `data/` junction and one through
    the live path share one mirror) and an estate copy as not live (so a copy
    never writes the real anchor — the is_live_tree lesson of 2026-10-12)."""
    p = os.path.abspath(path)
    d = os.path.dirname(p)
    if (os.path.basename(p) != CHAIN_BASENAME or os.path.basename(d) != "receipts"
            or os.path.basename(os.path.dirname(d)) != "data"):
        return None
    root = os.path.dirname(os.path.dirname(d))
    key = os.path.normcase(root)
    if key not in _ANCHOR_CACHE:
        try:
            from adaptive_apex.governance import live_tree as LT    # names no store (CL-404)
            _ANCHOR_CACHE[key] = (os.path.join(LT.home(root), "receipts")
                                  if LT.is_live_tree(root) else None)
        except Exception:
            _ANCHOR_CACHE[key] = None
    return _ANCHOR_CACHE[key]


def _bytes(path: str) -> Optional[bytes]:
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except FileNotFoundError:
        return None


def _rows_in(data: Optional[bytes]) -> int:
    return (data or b"").count(b"\n")


def _write_whole(path: str, data: bytes) -> None:
    from adaptive_apex.runtime.durable_replace import replace
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    replace(tmp, path)


def _append_bytes(path: str, data: bytes) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "ab") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())


def _anchor_event(adir: str, row: dict) -> None:
    from adaptive_apex.governance.locked_append import append_line
    append_line(os.path.join(adir, ANCHOR_EVENTS), json.dumps(row, sort_keys=True))


def _snapshot_rows(path: str) -> Optional[int]:
    """Rows the newest evidence snapshot holds for this chain, or None when it
    holds none or cannot be read (then nothing is refused on it)."""
    try:
        # `live_tree`, never `live_stores` or `evidence_snapshot`: those spell the
        # loops' stores, and a loop importing this module would then read, in
        # `health/loop_stages.py`'s derivation, as learning from them (CL-404)
        from adaptive_apex.governance import live_tree as LT
        root = LT._live_tree_of(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(path)))))
        tip = LT.evidence_newest(root)
        entry = (LT.evidence_manifest(root, tip) if tip else {}).get("data/receipts/" + CHAIN_BASENAME)
        return int(entry["rows"]) if entry else None
    except Exception:
        return None


def _sync_anchor(path: str, *, t: str) -> str:
    """Bring the chain and its mirror into agreement. The caller holds
    `pair_lock(path)`. Returns the state; raises ValueError on BEHIND (under
    "refuse") and on DIVERGED, writing nothing to the chain."""
    if HEAL_POLICY == "off":
        return UNANCHORED
    adir = anchor_dir(path)
    if adir is None:
        return UNANCHORED
    mpath = os.path.join(adir, MIRROR)
    disk = _bytes(path) or b""
    mir = _bytes(mpath)
    whole = _trimmed_mirror(mir)
    if whole is not mir:
        # A power cut inside the mirror's write: the partial row never reached
        # the chain (the mirror is written first), so no caller received it.
        _write_whole(mpath, whole)
        _anchor_event(adir, {"t": t, "state": "MIRROR_TAIL_TRIMMED",
                             "bytes_trimmed": len(mir) - len(whole)})
        mir = whole
    plan = _plan_anchor(disk, mir, lambda: _snapshot_rows(path))
    base = {"t": t, "rows_chain": _rows_in(disk), "rows_mirror": _rows_in(mir)}
    if plan["refuse"] is not None:
        _anchor_event(adir, {**base, **plan["event"]})
        raise ValueError(plan["refuse"])
    if plan["mirror"] is not None:
        _write_whole(mpath, plan["mirror"])
    if plan["heal"] is not None:
        _append_bytes(path, plan["heal"])
        _anchor_event(adir, {**base, **plan["event"],
                             "posture_after": verify(path)["posture"]})
    elif plan["event"] is not None:
        _anchor_event(adir, {**base, **plan["event"]})
    return plan["state"]


def _trimmed_mirror(mir: Optional[bytes]) -> Optional[bytes]:
    """The mirror with a partial final row cut (the same object when whole)."""
    if mir and not mir.endswith(b"\n"):
        return mir[: mir.rfind(b"\n") + 1]
    return mir


def _plan_anchor(disk: bytes, mir: Optional[bytes], snapshot_rows) -> dict:
    """What the sync DOES to a chain of these bytes against a (trimmed) mirror
    — the one decision, pure: it reads nothing but `snapshot_rows()` (called
    only when the mirror is missing) and writes nothing. `_sync_anchor`
    executes it; `append_readiness` reads it without executing (F116 /
    CL-405), so the alert and the append can never disagree about a refusal.

    Returns {state, refuse (the ValueError text, or None), event (the anchor
    event's own fields, or None for no event), mirror (the bytes the mirror
    becomes, or None), heal (the bytes appended to the chain, or None)}."""
    out = {"state": None, "refuse": None, "event": None, "mirror": None, "heal": None}
    rows_chain, rows_mirror = _rows_in(disk), _rows_in(mir)
    if mir is None:
        # A missing mirror must not anchor a rewound chain (fail-closed, the
        # literature's E3): the newest evidence snapshot is the second witness.
        short = snapshot_rows()
        if short is not None and short > rows_chain:
            out.update(state=BEHIND, event={
                "state": BEHIND, "refused": True,
                "reason": f"no mirror, and the newest evidence snapshot holds {short} rows"},
                refuse=(f"receipts chain has {rows_chain} rows, below the {short} the newest "
                        "evidence snapshot holds, and its anchor is missing — refusing to append; "
                        "restore it (tools/evidence_snapshot.py restore) or accept it — an operator act"))
            return out
        out["state"] = FIRST
        if verify_bytes(disk)["posture"] in (EMPTY, VALID):
            out.update(mirror=disk, event={"state": FIRST})
        return out
    if disk == mir:
        out["state"] = SAME
        return out
    if disk.startswith(mir):
        # Raised only to a chain that verifies: a torn or tampered tail never
        # enters the mirror, so a later repair of it is never healed back.
        out["state"] = CAUGHT_UP
        if verify_bytes(disk)["posture"] == VALID:
            out.update(mirror=disk, event={"state": CAUGHT_UP})
        return out
    if mir.startswith(disk):
        if HEAL_POLICY != "heal":
            out.update(state=BEHIND, event={"state": BEHIND, "refused": True},
                       refuse=(f"receipts chain is BEHIND its anchor ({rows_chain} of "
                               f"{rows_mirror} rows) — refusing to append; restore it or "
                               "accept it (tools/receipt_anchor.py) — an operator act"))
            return out
        if verify_bytes(mir)["posture"] != VALID:
            out.update(state=BEHIND, event={"state": BEHIND, "refused": True,
                                            "reason": "mirror does not verify"},
                       refuse=("receipts chain is BEHIND its anchor and the mirror does "
                               "not verify — refusing to heal; an operator act"))
            return out
        out.update(state=HEALED, heal=mir[len(disk):],
                   event={"state": HEALED, "bytes_restored": len(mir) - len(disk)})
        return out
    out.update(state=DIVERGED, event={"state": DIVERGED, "refused": True},
               refuse=(f"receipts chain has DIVERGED from its anchor ({rows_chain} rows on "
                       f"disk, {rows_mirror} in the mirror, neither a prefix of the other) — "
                       "refusing to append; repair is an operator act (tools/receipt_anchor.py)"))
    return out



def anchor_posture(path: str) -> dict:
    """READ-only: how the chain stands against its mirror, in words —
    SAME, BEHIND (a rewind not yet healed), AHEAD (the mirror missed a
    write), DIVERGED, FIRST (no mirror yet) or UNANCHORED."""
    adir = anchor_dir(path) if HEAL_POLICY != "off" else None
    if adir is None:
        return {"posture": UNANCHORED, "rows_chain": None, "rows_mirror": None}
    with pair_lock(path):
        disk = _bytes(path) or b""
        mir = _bytes(os.path.join(adir, MIRROR))
    out = {"rows_chain": _rows_in(disk), "rows_mirror": _rows_in(mir)}
    if mir is None:
        return {"posture": FIRST, **out}
    if disk == mir:
        return {"posture": SAME, **out}
    if disk.startswith(mir):
        return {"posture": AHEAD, **out}
    if mir.startswith(disk):
        return {"posture": BEHIND, **out}
    return {"posture": DIVERGED, **out}


#: Why `append_readiness` reads a chain as refusing (F116 / CL-405): the
#: posture `verify` would give the chain the append writes after, the anchor
#: state the sync refuses on, or the lock the writers could not take.
LOCKED, UNDECODABLE = "LOCKED", "UNDECODABLE"


def append_readiness(path: str, *, timeout: float = 30.0) -> dict:
    """READ-only: would the NEXT `append` (or `append_once`) on this chain be
    refused, and why. F116 / CL-405: before this, a chain that stopped taking
    receipts was read by nothing that tells anybody.

    It runs the append's own decision — `_plan_anchor` on the same bytes, then
    `verify` of the chain the plan would leave — and executes none of it: no
    mirror, chain, event or lock file is written, and a chain folder that does
    not exist is not created. So it answers the precondition, not a posture
    word, and the two differ both ways under `HEAL_POLICY = "heal"`:

        a VALID chain can refuse   DIVERGED from its mirror; or no mirror and
                                   the newest evidence snapshot holds more rows
        a TORN chain can proceed   its partial tail is a byte prefix of the
                                   mirror's row, which the next append heals

    The lock is taken for the two reads with the WRITERS' timeout (30 s), so a
    lock nobody releases reads LOCKED exactly when an append would time out;
    where no lock file exists yet, none is created and the reads are unlocked.

    Returns {ready, cause, reason, rows, bad_seq, anchor, heal_pending,
    chain_sha256 (of the bytes read; None when LOCKED)}:
    `cause` is None when ready, else TAMPERED, TORN, BEHIND, DIVERGED,
    UNDECODABLE or LOCKED; `anchor` is the plan's state (SAME, FIRST, HEALED,
    ... or UNANCHORED). OSError reading the files propagates: an unreadable
    chain is the caller's diagnostic, never a reading of ready."""
    from adaptive_apex.governance.locked_append import AppendLockTimeout
    out = {"ready": True, "cause": None, "reason": "the next append would be taken",
           "rows": 0, "bad_seq": None, "anchor": UNANCHORED, "heal_pending": False,
           "chain_sha256": None}
    adir = anchor_dir(path) if HEAL_POLICY != "off" else None
    mpath = os.path.join(adir, MIRROR) if adir is not None else None

    def _read():
        return _bytes(path) or b"", (_bytes(mpath) if mpath is not None else None)

    if os.path.exists(os.path.abspath(path) + ".rwlock"):
        try:
            with pair_lock(path, timeout=timeout):
                disk, mir = _read()
        except AppendLockTimeout as exc:
            out.update(ready=False, cause=LOCKED, reason=str(exc)[:300])
            return out
    else:
        # No lock file: no append through this module has ever held this
        # chain's lock, and `pair_lock` would CREATE one (the gate's I2 caught
        # exactly that). Read unlocked; the one race left is a FIRST writer
        # mid-write, read as a transient refusal at the next poll at worst.
        disk, mir = _read()
    out["chain_sha256"] = hashlib.sha256(disk).hexdigest()
    after = disk
    try:
        if mpath is not None:
            plan = _plan_anchor(disk, _trimmed_mirror(mir), lambda: _snapshot_rows(path))
            out["anchor"] = plan["state"]
            if plan["refuse"] is not None:
                out.update(ready=False, cause=plan["state"], reason=plan["refuse"],
                           rows=_rows_in(disk))
                return out
            if plan["heal"] is not None:
                after = disk + plan["heal"]
                out["heal_pending"] = True
        state = verify_bytes(after)
    except UnicodeDecodeError as exc:
        out.update(ready=False, cause=UNDECODABLE, rows=_rows_in(disk),
                   reason=f"the chain does not decode as UTF-8 ({exc.reason} at byte "
                          f"{exc.start}) — every append raises on it; an operator act")
        return out
    out.update(rows=state["rows"], bad_seq=state["bad_seq"])
    if state["posture"] not in (EMPTY, VALID):
        out.update(ready=False, cause=state["posture"], reason=state["reason"])
    return out


def accept(path: str, *, reason: str, on: str) -> dict:
    """A person's act: take the chain as it now is as its anchor — after a
    deliberate repair, or to resolve DIVERGED. Refuses a chain that does not
    verify, and an empty reason. Logged in the anchor's event file."""
    if not reason.strip():
        raise ValueError("an accept needs its reason")
    adir = anchor_dir(path)
    if adir is None:
        raise ValueError(f"{path}: not an anchored chain (not the live tree's)")
    with pair_lock(path):
        state = verify(path)
        if state["posture"] not in (EMPTY, VALID):
            raise ValueError(f"the chain is {state['posture']}: repair it before accepting")
        mpath = os.path.join(adir, MIRROR)
        old = _bytes(mpath)
        disk = _bytes(path) or b""
        _write_whole(mpath, disk)
        row = {"t": on, "state": "ACCEPTED", "reason": reason,
               "rows_mirror_before": _rows_in(old), "rows_chain": _rows_in(disk)}
        _anchor_event(adir, row)
    return row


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
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return [], False
    return _rows_of_text(text)


def _text_of(data: bytes) -> str:
    """The text `open(path, encoding="utf-8")` would read from these bytes:
    strict UTF-8 (an undecodable byte raises, as the file read does) and
    universal newlines. `verify_bytes` and `verify` then agree byte for byte."""
    return data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")


def _rows_of_text(text: str):
    rows, torn = [], False
    # CL-672: a NUL run is split off first, so the receipt a restarted writer
    # glued onto it is read; `lines` is the identity on an undamaged chain,
    # and the second pass below is that identity (the torn check counts the
    # same list it walks).
    from adaptive_apex.governance import jsonl_rows as _jsonl_rows
    lines = list(_jsonl_rows.lines([l for l in text.split("\n") if l != ""]))
    for i, line in enumerate(_jsonl_rows.lines(lines)):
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
    return _verify_rows(*_read_rows(path))


def verify_bytes(data: Optional[bytes]) -> dict:
    """`verify` of the chain these bytes would be (None or b"" is EMPTY).
    Raises UnicodeDecodeError where reading the file would (F116 / CL-405:
    `append_readiness` verifies the chain a heal WOULD produce, unwritten)."""
    return _verify_rows(*_rows_of_text(_text_of(data or b"")))


def _verify_rows(rows, torn) -> dict:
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
        _sync_anchor(path, t=t)
        return _append_locked(path, t=t, kind=kind, event=event)


def append_once(path: str, *, t: str, kind: str, event: dict,
                key: str, match_keys: Tuple[str, ...] = ()) -> Tuple[dict, bool]:
    """(row, appended): the receipt of the event whose `event[key]` this
    one carries, appending it only if no receipt of that `kind` holds it.

    `match_keys` (F315 / CL-1368) are further event fields the found receipt
    must share: fills pass ("venue",), so a fill of another venue reusing an
    id gets its own receipt. The row returned for a FOUND receipt is the
    receipt as written; whether it still agrees with the event is the
    caller's to compare (`reconcile_fills` for fills) — a receipt is never
    rewritten to follow its source.

    The find and the append run under ONE hold of the chain's lock, so two
    writers receipting the same event cannot both find it absent (CL-393:
    the backfill's unlocked find-then-append did exactly that). Refuses a
    chain that does not verify, as `append` does — a find on a broken chain
    would answer from rows nobody may trust."""
    if key not in event:
        raise KeyError(f"event carries no {key!r}: nothing to receipt once by")
    with pair_lock(path):
        # healed BEFORE the find (CL-404): an event whose receipt a rewind cut
        # off is found again, never receipted a second time under a new id
        _sync_anchor(path, t=t)
        state = verify(path)
        if state["posture"] not in (EMPTY, VALID):
            raise ValueError(
                f"receipts chain is {state['posture']} ({state['reason']}) — "
                "refusing to append; repair is an operator act")
        hit = find(path, kind=kind, key=key, value=event[key],
                   match={k: event.get(k) for k in match_keys})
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
    data = (json.dumps(row, sort_keys=True) + "\n").encode("utf-8")
    # The MIRROR takes the row FIRST, the chain second (CL-404, amendment 3 of
    # the gate's pre-registration). Written the other way, a writer killed
    # between the two fsyncs left a chain row the mirror lacked, and a rewind
    # before the next append healed it away — a cited run receipt, lost: the
    # gate's first run read RED on exactly that (24 of 300 worlds). Mirror
    # first, a crash leaves the MIRROR one row ahead, and the next sync heals
    # a row the module fully formed and no caller ever received. A failed
    # mirror write leaves the chain ahead instead, which the next sync reads
    # as CAUGHT_UP. Only an EXISTING mirror is extended: a missing one is taken
    # whole at the next sync (FIRST), never started from this one row.
    adir = anchor_dir(path) if HEAL_POLICY != "off" else None
    mpath = os.path.join(adir, MIRROR) if adir is not None else None
    if mpath is not None and os.path.exists(mpath):
        try:
            _append_bytes(mpath, data)
        except OSError:
            pass
    _append_bytes(path, data)
    return row


def receipt_id(row: dict) -> str:
    return "rcp:" + row["hash"][:12]


def find(path: str, *, kind: str, key: str, value,
         match: Optional[dict] = None) -> Optional[dict]:
    """First receipt whose event[key] == value, or None. Linear scan —
    honest at the estate's current scale; an index is a later act.

    `match` (F315 / CL-1368) narrows the find by further event fields: a
    venue's fill ids are the VENUE's, so a fill is found by (venue, fill_id),
    never by the id alone. `find` does NOT verify the chain: a caller that
    shows a receipt as attestation reads `verify` (or `reconcile_fills`)."""
    rows, _ = _read_rows(path)
    for r in rows:
        ev = r.get("event")
        if r.get("kind") == kind and isinstance(ev, dict) \
                and ev.get(key) == value \
                and all(ev.get(k) == v for k, v in (match or {}).items()):
            return r
    return None


# ------------------------------------------- the fill a receipt attests (CL-1368)
#: The fields a fill receipt has carried since CR-017 (the 14 receipts on the
#: live chain carry exactly these).
FILL_FIELDS = ("fill_id", "venue", "symbol", "side", "quantity", "price", "fee")
#: The further fields the venue book reads off a held fill — its time, its
#: quote currency and its price unit (`testing/venue_book.py` `_day`,
#: `_quote`, `_price_unit`). Receipted from F315 / CL-1368 on; a receipt
#: written before carries none of them, and attests only what it carries.
FILL_BOOK_FIELDS = ("executed_at", "quote_ccy", "price_units_per_money_unit")
#: The word a receipt records for a field the held row does not carry, so
#: that ADDING the field to the row later is a contradiction, not a silence
#: (a price unit added after receipting moves the book 100x).
ABSENT = "<absent>"

ATTESTED, DRIFTED, UNRECEIPTED, CONFLICT = (
    "ATTESTED", "DRIFTED", "UNRECEIPTED", "CONFLICT")
UNATTESTED = "UNATTESTED"


def fill_event(f: dict) -> dict:
    """The receipt payload of one held fill — the one definition the backfill
    writes and `reconcile_fills` compares against. The economic fields keep
    their CR-017 form (`str(...)` of quantity, price, fee), so a receipt
    written before this fold reconciles field for field."""
    ev = {"fill_id": f.get("fill_id"), "venue": f.get("venue"),
          "symbol": f.get("symbol"), "side": f.get("side"),
          "quantity": str(f.get("quantity")), "price": str(f.get("price")),
          "fee": str(f.get("fee"))}
    for k in FILL_BOOK_FIELDS:
        ev[k] = str(f[k]) if k in f else ABSENT
    return ev


def fill_key(ev: dict) -> str:
    """`venue/fill_id`, the venue lower-cased as the book reads it."""
    return f"{str(ev.get('venue') or '').lower()}/{ev.get('fill_id')}"


def reconcile_fills(path: str, held) -> dict:
    """Cross the chain's fill receipts against the held fills they attest —
    R-G03's invariant 6, built (F315 / CL-1368).

    Every held fill (with a `fill_id`) is, by (venue, fill_id):
      ATTESTED     a receipt carries it, and every field the receipt carries
                   equals the held row's (`fill_event` form);
      DRIFTED      receipts carry the key and none of them agrees: the row
                   changed after it was receipted — `drifted[key]` names each
                   field as {field: [receipt, held]};
      UNRECEIPTED  no receipt yet: the capture held it after the last
                   backfill. The venue's word, unattested — not a fault;
      CONFLICT     two held rows carry the key with different payloads (OMS11:
                   one execution id, two payloads, quarantines).
    and every fill receipt whose key no held row carries is ORPHANED: the lie
    catch, "a receipt citing a fill absent from the fills store is a
    violation" (R-G03's 'Lie' break-test) — a held fill deleted after it was
    receipted.

    A chain that does not verify attests NOTHING: `attestable` is False,
    every held fill reads UNATTESTED, and no drift or orphan is computed from
    rows nobody may trust. `unattested_fields` names the fields the book reads
    that some matching receipt does not carry (a receipt written before this
    fold), so a reading says what it does not attest. Reads only."""
    state = verify(path)
    held_rows = [f for f in (held or []) if isinstance(f, dict) and f.get("fill_id")]
    out = {"posture": state["posture"], "reason": state.get("reason"),
           "attestable": state["posture"] in (EMPTY, VALID),
           "by_fill": {}, "attested": [], "drifted": {}, "unreceipted": [],
           "conflicting": [], "orphaned": [], "unattested_fields": [],
           "receipt_of": {}}
    if not out["attestable"]:
        for f in held_rows:
            out["by_fill"][fill_key(f)] = UNATTESTED
        return out
    rows, _ = _read_rows(path)
    by_key: dict = {}
    for r in rows:
        ev = r.get("event")
        if r.get("kind") == "fill" and isinstance(ev, dict) and ev.get("fill_id"):
            by_key.setdefault(fill_key(ev), []).append(r)
    payloads: dict = {}
    for f in held_rows:
        payloads.setdefault(fill_key(f), []).append(fill_event(f))
    unattested = set()
    for key in sorted(payloads):
        evs = payloads[key]
        if any(e != evs[0] for e in evs[1:]):
            out["by_fill"][key] = CONFLICT
            out["conflicting"].append(key)
            continue
        ev = evs[0]
        recs = by_key.get(key) or []
        if not recs:
            out["by_fill"][key] = UNRECEIPTED
            out["unreceipted"].append(key)
            continue
        diffs = []
        for r in recs:
            carried = r["event"]
            d = {k: [carried[k], ev.get(k)] for k in carried
                 if k in ev and carried[k] != ev[k]}
            if not d:
                out["by_fill"][key] = ATTESTED
                out["attested"].append(key)
                out["receipt_of"][key] = r
                unattested |= {k for k in FILL_BOOK_FIELDS if k not in carried}
                break
            diffs.append(d)
        else:
            out["by_fill"][key] = DRIFTED
            out["drifted"][key] = diffs[0]
            out["receipt_of"][key] = recs[0]
    out["orphaned"] = sorted(k for k in by_key if k not in payloads)
    out["unattested_fields"] = sorted(unattested)
    return out
