"""THE GOVERNING TEXT IN BOTH COPIES — does the vault working copy say what the vault's git
record says, for the architecture and the decisions? (F238 / CL-1222, session A13, 2026-12-10)

THE GAP, NAMED (R3). Two readers read two copies of the same governing text and nothing
compares them. A session or Obsidian reads the vault WORKING COPY; a gate reads the
COMMITTED copy (`vault_path.committed_copy`, a detached checkout of HEAD). Measured
2026-12-09 (audit W01.01) and again 2026-12-10:
  * `01-architecture/S03-purpose-and-scope.md` line 18 reads "self-amendment without
    accountability" in the working copy and "self-amendment" at HEAD; no ledger record and
    no section 51 amendment stands behind the working copy's words (CLAUDE.md G1: the
    committed text governs);
  * four ARCH-06 amendments the ledger records as RATIFIED (addenda 245 and 256) are
    untracked in `03-decisions`, so every committed-copy reader sees them as absent.
CL-890 (F238, `tools/fold_clusters.register_copies`) built the same comparison for the
fault register's Status cells. Nothing did it for the governing text, so both
disagreements stood for three months with no reader naming either.

WHAT THIS ANSWERS. Per file under `GOVERNING_DIRS`, whether the two copies disagree IN
SUBSTANCE: a line added or removed once whitespace and line endings are set aside
(`git diff HEAD --ignore-all-space --ignore-cr-at-eol --numstat`), a file present only in
the working copy (untracked), or one present only at HEAD (deleted). A re-padded table or
CRLF/LF difference is NOT a disagreement: on 2026-12-10 `S21-decision-architecture.md`
differed only so.

WHAT THE CHECK DOES NOT REQUIRE, and this does: it never says which copy is right. A
stale residue, an unratified edit and a ratified file nobody committed are the same bytes
to git; the ledger is the record of ratification (S13 (b)), so each disagreement is named
with both readings' sizes and the route, and the alert (`alerts/rules.governing_copies`)
asks a session to settle it against the ledger.

THE RECORD, AND WHO WRITES IT. The alerts loop (`scripts/loop_alerts.cycle`) calls
`observe(root, now=...)` before the rules run, as it does for the disk sample (F182 /
CL-717); `observe` writes `STORE_REL` under the estate root, and the rule reads only that
record (`read`). So the rules stay readers of records under `root`, and a test estate
that writes no record is not read against the live vault. A comparison runs at most every
`OBSERVE_EVERY_S` (a priori: the disk sample's 15 minutes; a governing-text edit is not a
minutes-scale event); when its state is unchanged the record keeps the state's first-seen
`at` and only `checked_at` moves.

Determinism: no clock read here; `now` is threaded in. The inputs are the working copy's
bytes and git objects. Git runs through `vault_path`'s scrubbed environment (no prompt, no
inherited GIT_* pointing elsewhere).
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

#: The record the alerts loop writes and the rule reads, under the estate root.
STORE_REL = "data/health/governing_copies.json"
#: At most one comparison per this many seconds (a priori; see the docstring).
OBSERVE_EVERY_S = 15 * 60

#: The vault directories whose text governs (G1, S13): the architecture, and the dated
#: decision and amendment records. Other directories are registers and views.
GOVERNING_DIRS: Tuple[str, ...] = ("01-architecture", "03-decisions")

MODIFIED, UNTRACKED, DELETED = "MODIFIED", "UNTRACKED", "DELETED"


@dataclass(frozen=True)
class Disagreement:
    path: str           # vault-relative, forward slashes
    kind: str           # MODIFIED | UNTRACKED | DELETED
    added: int          # substantive lines only the working copy carries
    removed: int        # substantive lines only HEAD carries


@dataclass(frozen=True)
class GoverningCopies:
    head: str                         # the vault commit compared, "" when unread
    items: Tuple[Disagreement, ...]
    unread: str = ""                  # why the comparison could not run; never read as agreement

    def fingerprint(self) -> str:
        """One key per STATE of disagreement, so an alert keyed on it fires once per state."""
        text = "\n".join(f"{d.kind}|{d.path}|{d.added}|{d.removed}" for d in self.items)
        return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _git(vault: Path, *args: str) -> str:
    from adaptive_apex.governance import vault_path as VP
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(vault),
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=VP._git_env())
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:3])} failed: {(r.stderr or r.stdout).strip()[:200]}")
    return r.stdout


def compare(vault=None, dirs: Tuple[str, ...] = GOVERNING_DIRS) -> GoverningCopies:
    """Every substantive disagreement between the vault working copy and its HEAD under
    `dirs`. A vault git cannot read is returned as `unread`, named, with no items."""
    from adaptive_apex.governance import vault_path as VP
    v = Path(vault) if vault is not None else VP.vault_root()
    try:
        head = _git(v, "rev-parse", "HEAD").strip()
        num = _git(v, "diff", "HEAD", "--ignore-all-space", "--ignore-cr-at-eol",
                   "--numstat", "--", *dirs)
        others = _git(v, "ls-files", "--others", "--exclude-standard", "--", *dirs)
        gone = _git(v, "ls-files", "--deleted", "--", *dirs)
    except (OSError, RuntimeError) as exc:
        return GoverningCopies("", (), unread=f"{type(exc).__name__}: {exc}"[:300])
    deleted = {p.strip() for p in gone.splitlines() if p.strip()}
    items: List[Disagreement] = []
    for line in num.splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        a, r, path = parts
        if a == "-" or r == "-":           # binary: any difference is substance
            items.append(Disagreement(path, DELETED if path in deleted else MODIFIED, 0, 0))
            continue
        if int(a) + int(r) == 0:
            continue                       # whitespace or line endings only
        items.append(Disagreement(path, DELETED if path in deleted else MODIFIED,
                                  int(a), int(r)))
    for path in others.splitlines():
        path = path.strip()
        if not path:
            continue
        try:
            n = len((v / path).read_text(encoding="utf-8", errors="replace").splitlines())
        except OSError:
            n = 0
        items.append(Disagreement(path, UNTRACKED, n, 0))
    return GoverningCopies(head[:12], tuple(sorted(items, key=lambda d: (d.path, d.kind))))


def _as_dict(gc: GoverningCopies, now: float) -> dict:
    return {"at": now, "head": gc.head, "unread": gc.unread, "fingerprint": gc.fingerprint(),
            "items": [{"path": d.path, "kind": d.kind, "added": d.added, "removed": d.removed}
                      for d in gc.items]}


def read(root: str) -> Optional[dict]:
    """The record `observe` wrote under `root`, or None when there is none yet.
    Unparseable bytes raise: the rule names that, never reads it as agreement."""
    p = os.path.join(root, STORE_REL)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def from_record(rec: dict) -> GoverningCopies:
    return GoverningCopies(str(rec.get("head") or ""),
                           tuple(Disagreement(str(i["path"]), str(i["kind"]), int(i["added"]),
                                              int(i["removed"])) for i in rec.get("items") or ()),
                           str(rec.get("unread") or ""))


def observe(root: str, *, now: float, vault=None, write: bool = True) -> Optional[dict]:
    """Compare the two copies and write the record when its state changed; return what
    was written (None when not due or unchanged). Not due within `OBSERVE_EVERY_S` of
    the record's last observation, read from the record's own `checked_at`."""
    try:
        prev = read(root)
    except (OSError, ValueError):
        prev = None
    if prev and now - float(prev.get("checked_at", prev.get("at", float("-inf")))) < OBSERVE_EVERY_S:
        return None
    rec = _as_dict(compare(vault), now)
    same = bool(prev) and all(prev.get(k) == rec[k] for k in ("head", "unread", "fingerprint"))
    if same:
        rec = dict(prev)                   # the state's first-seen time stands
    rec["checked_at"] = now
    if write:
        from adaptive_apex.runtime import durable_replace
        os.makedirs(os.path.dirname(os.path.join(root, STORE_REL)), exist_ok=True)
        durable_replace.write_text(os.path.join(root, STORE_REL),
                                   json.dumps(rec, sort_keys=True, indent=1) + "\n")
    return rec
