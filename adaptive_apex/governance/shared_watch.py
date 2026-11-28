"""THE SHARED-FILE WATCHER — a copy of every change, and an alarm on loss
(F150 / CL-621).

The vault register and the ledger are written by every session, by Obsidian
and by Codex, and none of them is committed at once: a peer's edit lives only
in the working copy until its commit. When a writer empties or shrinks one of
them, every uncommitted edit since the last copy is gone. On 2026-11-10 the
register's last copy before the 11:15 emptying was 09:58:56, taken by the
alerts loop's once-a-minute shape snapshot, which copies SOUND content only and
only the registers; edits in between were lost for good (ledger addendum 1112:
"Not recoverable: any other session's uncommitted edit to that file between
09:58:56 and 11:15").

WHAT THIS DOES. A standing loop (`scripts/loop_shared_watch.py`, registered in
`scripts/daemon_manager.py` `LOOPS`) stats each watched file every POLL_S
seconds; a changed (mtime, size) is read and hashed, and a new content is
copied, compressed, into its own folder under STORE_REL — every content, sound
or not, because the copy before a loss is the one that matters and a damaged
copy is evidence of what the writer did. A content that LOST LINES against the
previous copy, or is EMPTY, is re-read after SETTLE_S (a writer mid-replace can
show a short read) and, if it stands, recorded as one event row. The alerts
rule `shared_file_loss` pages P1 on an event until a later copy has at least
the lines the file had before it. Every writer is seen, not only Claude Code:
the cost is one stat per file per poll, not a process per tool call
(research/R-CLAUDE-CODE-FEATURES-2026-11-10.md section 9, T3).

R1, every figure with its basis:
  POLL_S = 1.0 s — chosen a priori: the unrecoverable window is one poll, and a
    stat of three files a second is negligible; the 2026-11-10 loss window was
    76 minutes.
  SETTLE_S = 0.5 s — chosen a priori: a whole-file replace of the 8 MB ledger
    completes well inside it on this machine's disk.
  LOSS = any line lost, or empty — derived from data: over the register's 599
    commits and the ledger's 797 since 2026-10-01, lines fell 5 times; four were
    deliberate register retirements (2026-09-24, addendum 398) and one was the
    ledger losing 134 lines inside an unrelated commit (df8d333b, 2026-10-03).
    Both files are append-only by rule, so every loss is worth a look.
  KEEP = 60 copies a file, the ledger 20 — chosen a priori: the register's
    copies are ~0.3 MB compressed, the ledger's ~2 MB; together under 60 MB.
    The copy before a loss is never pruned while its event stands.

THE LIMIT, carried with the build: a loss and a peer's edit inside the same
second are not separated; a writer that ADDS a line while deleting others is
not a loss by count; and this sees the files only while the loop runs, which is
why it is a managed loop (a stopped loop is a P0 page).

The clock is read by the loop and threaded in (`stamp`). No module-level I/O.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

STORE_REL = os.path.join("data", "governance", "shared_watch")
EVENTS = "events.jsonl"
HEARTBEAT = "heartbeat.json"
POLL_S = 1.0
SETTLE_S = 0.5
KEEP_DEFAULT = 60
KEEP = {"ledger": 20}

LOST_LINES, EMPTIED, VANISHED = "LOST_LINES", "EMPTIED", "VANISHED"


@dataclass(frozen=True)
class Watched:
    name: str            # folder name under the store: "ledger", "register-open-items"
    path: str


def watched_files(live: str, vault: Optional[Path] = None) -> List[Watched]:
    """The ledger of the live tree and every site register of the vault. The
    vault's location is the one resolver's (`vault_path.vault_root`)."""
    from adaptive_apex.governance import live_root, register_shape as RS
    out = [Watched("ledger", str(live_root.ledger_path(live)))]
    if vault is None:
        from adaptive_apex.governance import vault_path
        vault = vault_path.vault_root()
    for reg in RS.site_registers():
        out.append(Watched("register-" + reg.replace(".md", ""), str(RS._register_path(Path(vault), reg))))
    return out


@dataclass
class Seen:
    stat: Tuple[int, int]
    sha: str
    lines: int
    copy: str


@dataclass
class Watcher:
    root: str                                    # the live tree; the store is under it
    files: Sequence[Watched]
    read: Callable[[str], bytes]
    sleep: Callable[[float], None] = time.sleep
    seen: Dict[str, Seen] = field(default_factory=dict)

    def store(self, name: str) -> Path:
        return Path(self.root) / STORE_REL / name

    def _stat(self, path: str) -> Optional[Tuple[int, int]]:
        try:
            st = os.stat(path)
        except OSError:
            return None
        return (st.st_mtime_ns, st.st_size)

    def _copy(self, w: Watched, data: bytes, sha: str, lines: int, stamp: str, verdict: str) -> str:
        d = self.store(w.name)
        d.mkdir(parents=True, exist_ok=True)
        name = f"{stamp.replace(':', '').replace('-', '')}-{sha[:12]}.gz"
        from adaptive_apex.runtime import durable_replace
        durable_replace.write_bytes(str(d / name), gzip.compress(data, compresslevel=6))
        _append(d / "index.jsonl", {"stamp": stamp, "file": name, "sha256": sha, "bytes": len(data),
                                    "lines": lines, "verdict": verdict, "path": w.path})
        return name

    def step(self, stamp: str) -> List[dict]:
        """One poll over every file. Returns the event rows written."""
        events = []
        for w in self.files:
            st = self._stat(w.path)
            if w.name not in self.seen:          # a restart starts from its own last copy,
                last = _rows(self.store(w.name) / "index.jsonl")   # so a loss while down is seen
                if last:
                    r = last[-1]
                    self.seen[w.name] = Seen((-1, -1), str(r.get("sha256") or ""),
                                             int(r.get("lines") or 0), str(r.get("file") or ""))
            prev = self.seen.get(w.name)
            if st is None:
                if prev is not None and prev.lines > 0:
                    events.append(self._event(w, VANISHED, prev, 0, stamp, None))
                    self.seen[w.name] = Seen((0, 0), "", 0, prev.copy)
                continue
            if prev is not None and prev.stat == st:
                continue
            try:
                data = self.read(w.path)
            except OSError:
                continue                         # a reader refused: the next poll reads it
            sha = hashlib.sha256(data).hexdigest()
            if prev is not None and sha == prev.sha:
                prev.stat = st
                continue
            lines = data.count(b"\n")
            kind = None
            if prev is not None and prev.lines > 0 and (len(data) == 0 or lines < prev.lines):
                self.sleep(SETTLE_S)             # a writer mid-replace can read short
                try:
                    again = self.read(w.path)
                except OSError:
                    again = data
                if again != data:
                    data, sha, lines = again, hashlib.sha256(again).hexdigest(), again.count(b"\n")
                    st = self._stat(w.path) or st
                if len(data) == 0:
                    kind = EMPTIED
                elif lines < prev.lines:
                    kind = LOST_LINES
            copy = self._copy(w, data, sha, lines, stamp, kind or "ok")
            if kind is not None:
                events.append(self._event(w, kind, prev, lines, stamp, copy))
            self.seen[w.name] = Seen(st, sha, lines, copy)
            _prune(self.store(w.name), KEEP.get(w.name, KEEP_DEFAULT), self.root)
        return events

    def _event(self, w: Watched, kind: str, prev: Seen, lines: int, stamp: str,
               copy: Optional[str]) -> dict:
        row = {"kind": kind, "at": stamp, "file": w.name, "path": w.path,
               "lines_before": prev.lines, "lines_after": lines,
               "copy_before": prev.copy, "copy_after": copy}
        _append(Path(self.root) / STORE_REL / EVENTS, row)
        return row


def _append(path: Path, row: dict) -> None:
    """One row, stamped with the release that wrote it (addendum 717, ruling 1)."""
    from adaptive_apex.governance import live_root, locked_append
    path.parent.mkdir(parents=True, exist_ok=True)
    locked_append.append_line(path, json.dumps(live_root.stamp_row(row), sort_keys=True,
                                               ensure_ascii=False))


def _rows(path: Path) -> List[dict]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return []
    out = []
    for line in _jsonl_rows.lines(text.splitlines()):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict):
            out.append(r)
    return out


def _pinned(root: str) -> set:
    """Copies an OPEN event still needs: never pruned."""
    return {(e["file"], e.get("copy_before")) for e in open_events(root)}


def _prune(d: Path, keep: int, root: str) -> None:
    rows = _rows(d / "index.jsonl")
    if len(rows) <= keep:
        return
    pinned = {c for f, c in _pinned(root) if f == d.name}
    live = {r["file"] for r in rows[-keep:]} | pinned
    for r in rows[:-keep]:
        if r.get("file") not in live:
            try:
                (d / r["file"]).unlink()
            except OSError:
                pass


def open_events(root: str) -> List[dict]:
    """Every loss event no later copy has made good: a later copy of the same
    file with at least `lines_before` lines closes it. Read by the alert rule."""
    store = Path(root) / STORE_REL
    out = []
    index_cache: Dict[str, List[dict]] = {}
    for e in _rows(store / EVENTS):
        name = e.get("file")
        if name not in index_cache:
            index_cache[name] = _rows(store / str(name) / "index.jsonl")
        later = [r for r in index_cache[name] if str(r.get("stamp")) > str(e.get("at"))]
        if any(int(r.get("lines") or 0) >= int(e.get("lines_before") or 0) for r in later):
            continue
        out.append(e)
    return out


def copies(root: str, name: str) -> List[dict]:
    """The index rows of one file's kept copies, newest first, each with its
    copy's path."""
    d = Path(root) / STORE_REL / name
    out = []
    for r in reversed(_rows(d / "index.jsonl")):
        p = d / str(r.get("file"))
        if p.is_file():
            out.append(dict(r, copy_path=str(p)))
    return out


def read_copy(path: str) -> bytes:
    with gzip.open(path, "rb") as fh:
        return fh.read()


def write_heartbeat(root: str, *, stamp: str, files: Sequence[Watched], polls: int) -> None:
    from adaptive_apex.runtime import durable_replace
    p = Path(root) / STORE_REL / HEARTBEAT
    p.parent.mkdir(parents=True, exist_ok=True)
    durable_replace.write_json(str(p), {"stamp": stamp, "polls": polls,
                                        "files": [w.name for w in files]})
