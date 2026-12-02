r"""WHICH INSTRUCTION FILES DID A SESSION RECEIVE? The reader of a record that already exists, and
the digest that outlives it. F171 / CL-691, R-CL691-1 option L2 (PROVISIONAL, session A12,
2026-12-02; research/R-CL691-1-session-routing-four-steps.md).

THE GAP, NAMED (R3). CL-691 asked for a record of which instruction files each session loaded,
by way of an InstructionsLoaded hook. Measured on this machine, the record ALREADY EXISTS: every
segment of a Claude Code transcript (`~/.claude/projects/<project>/<session>.jsonl`) carries an
`instructions` attachment naming each file loaded with its path, its type (Project, AutoMem, ...)
and its whole content: 2,818 of them across 2,681 estate transcripts. What was missing was a
READER, and KEEPING: Claude Code deletes transcripts older than `cleanupPeriodDays`, *"The default
is 30 days"* (vendor docs, grade A). So `scripts/measure_cutover.py` still INFERS which CLAUDE.md
a session loaded from its first prompt's token size (R-F171 section 1), and the before window of
that measurement is already being swept away.

WHAT IT DOES. `digest` turns transcript lines into one row per `instructions` attachment:
session id, the record's uuid, its time, the tree (`cwd`), and per file its path, type, sha256 of
the content and characters. Content is NOT kept, only its hash (CLAUDE.md and POINTERS.md are in
git, and a hash names the version). A line that does not parse is counted and named, never
dropped silently. `keep` appends to `data/governance/instruction_loads.jsonl` (a live store, out
of git) only the rows not already there, keyed by (session, uuid), through `locked_append`, so it
can be run any number of times. `read` and `summary` read the kept store back.

WHAT THE CHECK DOES NOT REQUIRE, and this does. A hook would log loads from the day it was wired;
this reads the 30 days already on disk, keeps them, and gives a consumer (the cut-over
measurement, a replay) the file a session actually received instead of a proxy. It needs no
`.claude` change.

LIMITS, stated.
  * The transcript format is Claude Code's own and undocumented. A format change reads as zero
    `instructions` rows for new sessions, which `summary` shows as a gap in days, not as a pass.
  * Only what Claude Code records: lazily loaded nested files would appear as further
    attachments if any existed; there are none in this estate (R-CL691-1 step 1).
  * Nothing schedules `keep`. It is run by hand (`tools/instruction_loads.py keep`) or by whoever
    wires it into a standing run, and anything older than 30 days on that day is already gone.
Reads no clock: `since` is a parameter.
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

RECORD_REL = os.path.join("data", "governance", "instruction_loads.jsonl")
KIND = "instruction_load"
ESTATE_GLOB = "C--dev-AdaptiveApex-*"


def projects_dir() -> Path:
    return Path(os.path.expanduser("~")) / ".claude" / "projects"


def transcripts(projects: Optional[Path] = None, pattern: str = ESTATE_GLOB) -> List[Path]:
    base = projects_dir() if projects is None else Path(projects)
    return sorted(Path(p) for p in glob.glob(str(base / pattern / "*.jsonl")))


def record_path(live) -> Path:
    return Path(live) / RECORD_REL


def digest(lines: Iterable[str], source: str = "?") -> Tuple[List[dict], List[Tuple[str, int]]]:
    """(rows, bad): one row per `instructions` attachment; bad lists (source, line number)."""
    rows: List[dict] = []
    bad: List[Tuple[str, int]] = []
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            bad.append((source, i))
            continue
        a = r.get("attachment") if isinstance(r, dict) else None
        if not isinstance(a, dict) or a.get("type") != "instructions":
            continue
        files = []
        for f in a.get("files") or []:
            if isinstance(f, dict):
                c = f.get("content") or ""
                files.append({"path": f.get("path"), "type": f.get("type"),
                              "sha256": hashlib.sha256(c.encode("utf-8")).hexdigest(),
                              "chars": len(c)})
        rows.append({"kind": KIND, "session": r.get("sessionId"), "uuid": r.get("uuid"),
                     "at": r.get("timestamp"), "tree": r.get("cwd"), "files": files})
    return rows, bad


def read(live) -> List[dict]:
    p = record_path(live)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def keep(live, rows: Iterable[dict]) -> int:
    """Append the rows not already kept, keyed by (session, uuid). Returns how many were added."""
    from adaptive_apex.governance import locked_append
    have = {(r.get("session"), r.get("uuid")) for r in read(live)}
    p = record_path(live)
    p.parent.mkdir(parents=True, exist_ok=True)
    added = 0
    for r in rows:
        k = (r.get("session"), r.get("uuid"))
        if k in have:
            continue
        locked_append.append_line(p, json.dumps(r, sort_keys=True, ensure_ascii=False))
        have.add(k)
        added += 1
    return added


def scan(paths: Iterable[Path]) -> Dict[str, object]:
    """Digest every transcript; unreadable files and unparseable lines are counted and named."""
    rows: List[dict] = []
    bad: List[Tuple[str, int]] = []
    unreadable: List[str] = []
    for p in paths:
        try:
            lines = Path(p).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            unreadable.append(str(p))
            continue
        r, b = digest(lines, source=str(p))
        rows += r
        bad += b
    return {"rows": rows, "bad": bad, "unreadable": unreadable}


def summary(rows: Iterable[dict], since: Optional[str] = None) -> Dict[str, object]:
    """Per (tree, file type, path): segments that loaded it and the distinct versions (hashes)."""
    seen: Dict[Tuple[str, str, str], set] = {}
    count: Dict[Tuple[str, str, str], int] = {}
    days = set()
    n = 0
    for r in rows:
        at = str(r.get("at") or "")
        if since and at < since:
            continue
        n += 1
        days.add(at[:10])
        for f in r.get("files") or []:
            k = (str(r.get("tree")), str(f.get("type")), str(f.get("path")))
            seen.setdefault(k, set()).add(f.get("sha256"))
            count[k] = count.get(k, 0) + 1
    return {"segments": n, "days": sorted(d for d in days if d),
            "files": [{"tree": k[0], "type": k[1], "path": k[2], "segments": count[k],
                       "versions": len(seen[k])} for k in sorted(count)]}
