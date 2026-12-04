"""THE ADDENDUM NUMBER ISSUER, and the ledger landing's rebase (F21 / CL-1069, session A5, 2026-12-04).

**THE GAP, NAMED BEFORE THE BUILD (R3).** A ledger addendum's number was chosen by hand: read the newest at HEAD,
write `## Addendum N+1`, cite N+1 in the build commit, the vault cell and the fold, then land through
`tools/safe_commit.py`. Nothing reserved N+1. A peer that landed first took it, and the landing was refused as a
new duplicate (`ledger_stage.prove_stageable`). Or the peer only moved the line, and a blob built on the older
ledger was refused as a stale base (`safe_commit.plan`). The builder then synced, renumbered by hand and landed
again, and every citation already made stayed wrong. A13 measured 5 landings lost in one day (CL-1061). The note
is `research/R-CL1069-addendum-number-race.md`.

**WHAT THIS DOES.**
  1. `take`: ISSUES the next number under one lock: one more than the highest number either the working line's
     ledger carries or this store ever issued. A number is never handed back, even when released, because it may
     already be cited. That is the PostgreSQL / Oracle sequence discipline: gaps are the documented price. The
     store is `<git-common-dir>/amos-addendum-numbers/numbers.jsonl`. Every linked worktree shares it, as the
     landing turn's lock does, and no `git clean -x` reaches it.
  2. `landing_reasons`: a NEW addendum in a landing whose number another session holds is REFUSED, naming the
     holder. A number nobody took lands as before, with a hint (`landing_notes`), so addenda already in flight
     are not broken.
  3. `rebase`: re-applies the caller's OWN ledger change (base -> mine) onto the ledger as it stands inside the
     landing turn (head), on BYTES. It is accepted only when both sides are pure end-of-file appends, or when
     `git merge-file` merges cleanly, or when its ONLY conflicts are two pure insertions at one point (two dated
     notes at the end of one block), which are ordered as an append is: the line's lines first, then the
     caller's. It never uses `--union`, whose own documentation warns of random order. In every case
     case the result's lines must equal, as a multiset of byte lines, HEAD's lines plus the caller's delta.

**WHAT IT DOES NOT DO.** It never renumbers. A hand-picked number that collides is still refused, and the remedy is
`take`. It sets no expiry on a reservation. An abandoned one is a gap, listed by `status`, never reissued. It does
not stop a commit outside the route.
"""
from __future__ import annotations

import collections
import json
import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence

LEDGER = "MILESTONE_LEDGER.md"
STORE_DIRNAME = "amos-addendum-numbers"
STORE_NAME = "numbers.jsonl"

TAKE, RELEASE = "take", "release"
OPEN, LANDED, RELEASED = "OPEN", "LANDED", "RELEASED"


class Refused(ValueError):
    """The issuer refused; nothing was written."""


# ------------------------------------------------------------------ the store

def store_path(repo) -> Path:
    """The ONE store for the repository and every linked worktree: under git's common dir."""
    from adaptive_apex.governance.git_env import git_common_dir
    d = git_common_dir(repo)
    if not d:
        raise Refused(f"not a git repository: {repo}")
    return Path(d) / STORE_DIRNAME / STORE_NAME


def read_rows(path) -> List[dict]:
    p = Path(path)
    if not p.is_file():
        return []
    out = []
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            row = json.loads(ln)
        except ValueError:
            continue                    # a torn line is skipped, never guessed
        if isinstance(row, dict) and isinstance(row.get("n"), int):
            out.append(row)
    return out


def ledger_numbers(text: Optional[str]) -> List[int]:
    from adaptive_apex.governance.citation_check import split_addenda
    return [a.number for a in split_addenda(text or "")]


def next_number(head_text: Optional[str], rows: Sequence[dict]) -> int:
    """One more than every number the line's ledger carries and every number ever issued."""
    used = set(ledger_numbers(head_text)) | {r["n"] for r in rows if r.get("act") == TAKE}
    return (max(used) if used else 0) + 1


def holders(rows: Sequence[dict]) -> dict:
    """{n: the TAKE row} for every number issued and not released."""
    held = {}
    for r in rows:
        if r.get("act") == TAKE:
            held[r["n"]] = r
        elif r.get("act") == RELEASE and r["n"] in held and held[r["n"]].get("session") == r.get("session"):
            del held[r["n"]]
    return held


def take(path, head_text: Optional[str], session: str, *, at: str, purpose: str = "") -> int:
    """Issue the next number to `session`. `at` is the caller's clock (S8), never read here."""
    from adaptive_apex.governance.locked_append import append_line, pair_lock
    if not session:
        raise Refused("a number is issued to a SESSION: pass --session or set AMOS_SESSION")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with pair_lock(path):
        n = next_number(head_text, read_rows(path))
        append_line(path, json.dumps({"act": TAKE, "n": n, "session": session, "at": at,
                                      "purpose": purpose}, sort_keys=True))
    return n


def release(path, n: int, session: str, *, at: str, why: str) -> None:
    """Record an issued number as abandoned. It is NOT reissued: it may already be cited."""
    from adaptive_apex.governance.locked_append import append_line, pair_lock
    path = Path(path)
    with pair_lock(path):
        held = holders(read_rows(path))
        if n not in held:
            raise Refused(f"addendum {n} is not held by anyone")
        if held[n].get("session") != session:
            raise Refused(f"addendum {n} is held by {held[n].get('session')}, not {session}")
        append_line(path, json.dumps({"act": RELEASE, "n": n, "session": session, "at": at,
                                      "why": why}, sort_keys=True))


def status(rows: Sequence[dict], head_text: Optional[str]) -> List[dict]:
    """Every issued number and its state: OPEN (not on the line yet), LANDED, RELEASED (a gap)."""
    landed = set(ledger_numbers(head_text))
    released = {(r["n"], r.get("session")) for r in rows if r.get("act") == RELEASE}
    out = []
    for r in rows:
        if r.get("act") != TAKE:
            continue
        st = LANDED if r["n"] in landed else RELEASED if (r["n"], r.get("session")) in released else OPEN
        out.append({**r, "state": st})
    return out


# ------------------------------------------------------------ the landing's reading

def _new_numbers(head_text: str, new_text: str) -> List[int]:
    from adaptive_apex.governance.ledger_stage import _new_addenda, _norm
    return sorted({a.number for a in _new_addenda(_norm(head_text), _norm(new_text))})


def landing_reasons(head_text: str, new_text: str, session: Optional[str], rows: Sequence[dict]) -> List[str]:
    """Refusals: a NEW addendum whose number ANOTHER session holds."""
    held = holders(rows)
    out = []
    for n in _new_numbers(head_text, new_text):
        h = held.get(n)
        if h is not None and h.get("session") != session:
            out.append(f"addendum {n} is HELD by {h.get('session')} (issued {h.get('at')}): take your own "
                       f"number with `py -3.14 tools/addendum_number.py take --session {session or 'ID'}` "
                       f"and write it before citing it (CL-1069)")
    return out


def landing_notes(head_text: str, new_text: str, session: Optional[str], rows: Sequence[dict]) -> List[str]:
    """Hints, never refusals: a NEW addendum whose number nobody was issued."""
    held = holders(rows)
    return [f"addendum {n} was not issued by tools/addendum_number.py take; a peer may write it too. Take "
            f"the number before citing it next time (CL-1069)"
            for n in _new_numbers(head_text, new_text) if n not in held]


# ---------------------------------------------------------------------- rebase

@dataclass(frozen=True)
class Rebase:
    data: Optional[bytes]   # the bytes to land, or None when refused
    kind: str               # UNMOVED, APPENDED, MERGED, REFUSED
    why: str = ""


def _lines(b: bytes) -> List[bytes]:
    return b.splitlines(keepends=True)


def _bare(ln: bytes) -> bytes:
    """A line without its terminator. A line that gains a newline only because it stopped being the last line
    is not a change of its content."""
    return ln.rstrip(b"\r\n")


def _proved(base: bytes, mine: bytes, head: bytes, out: bytes) -> Optional[str]:
    """None when `out` is HEAD's lines plus exactly the caller's delta, as a multiset of byte lines."""
    B, M, H, O = (collections.Counter(_lines(x)) for x in (base, mine, head, out))
    add, drop = M - B, B - M
    want = H + add
    if any(want[k] < v for k, v in drop.items()):
        return "a line the caller's change removes is not on the line as it stands"
    want = want - drop
    if O == want:
        return None
    # the one tolerated difference: the old last line of a file that ended without a newline
    Ob = collections.Counter(_bare(k) for k in O.elements())
    Wb = collections.Counter(_bare(k) for k in want.elements())
    if Ob == Wb:
        return None
    return (f"the rebased bytes are not the line's ledger plus exactly your change "
            f"({sum((O - want).values())} extra line(s), {sum((want - O).values())} missing)")


_M_HEAD, _M_BASE, _M_SEP, _M_MINE = (b"<<<<<<< cl1069-head", b"||||||| cl1069-base", b"=======",
                                     b">>>>>>> cl1069-mine")


def _insertions_only(merged: bytes) -> Optional[bytes]:
    """Resolve a diff3 merge whose EVERY conflict is two pure insertions at one point (an empty base section):
    the line's lines first, then the caller's, which is the end-of-file append's order. Any conflict with a base
    section (a line both sides changed) is None: refused."""
    out, sect, parts = [], None, {}
    for ln in merged.splitlines(keepends=True):
        bare = ln.rstrip(b"\r\n")
        if bare == _M_HEAD:
            sect, parts = "head", {"head": [], "base": [], "mine": []}
        elif sect and bare == _M_BASE:
            sect = "base"
        elif sect and bare == _M_SEP:
            sect = "mine"
        elif sect and bare == _M_MINE:
            if parts["base"]:
                return None
            out += parts["head"] + parts["mine"]
            sect = None
        elif sect:
            parts[sect].append(ln)
        else:
            out.append(ln)
    return None if sect else b"".join(out)


def _merge_file(base: bytes, mine: bytes, head: bytes) -> Optional[bytes]:
    """A clean 3-way merge, or one whose only conflicts are insertions at one point (`_insertions_only`).
    Never `--union`."""
    from adaptive_apex.governance.git_env import scrubbed
    with tempfile.TemporaryDirectory(prefix="cl1069-") as d:
        paths = []
        for name, data in (("head", head), ("base", base), ("mine", mine)):
            p = os.path.join(d, name)
            with open(p, "wb") as fh:
                fh.write(data)
            paths.append(p)
        r = subprocess.run(["git", "merge-file", "-p", "--diff3", "-L", "cl1069-head", "-L", "cl1069-base",
                            "-L", "cl1069-mine", *paths], capture_output=True, env=scrubbed())
    if r.returncode == 0:
        return r.stdout
    return _insertions_only(r.stdout) if r.returncode > 0 else None


def rebase(base: bytes, mine: bytes, head: bytes) -> Rebase:
    """The caller built `mine` on `base`; the line now carries `head`. Re-apply base->mine onto head."""
    if head == base:
        return Rebase(mine, "UNMOVED")
    if mine == base:
        return Rebase(None, "REFUSED", "your ledger carries no change of its own")
    if mine.startswith(base) and head.startswith(base) and (not base or base.endswith(b"\n")):
        tail = mine[len(base):]
        sep = b"" if not head or head.endswith(b"\n") else (b"\r\n" if head.endswith(b"\r") else b"\n")
        out, kind = head + sep + tail, "APPENDED"
    else:
        out = _merge_file(base, mine, head)
        if out is None:
            return Rebase(None, "REFUSED", "your change and the line's overlap (git merge-file conflict); "
                                            "sync and rebuild it by hand")
        kind = "MERGED"
    why = _proved(base, mine, head, out)
    if why:
        return Rebase(None, "REFUSED", why)
    return Rebase(out, kind)
