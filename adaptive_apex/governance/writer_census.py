"""Which live stores were written by more than one release at once? — F107 /
CL-1281 (with CL-1238, CL-1354).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Every row a standing loop writes is
stamped with the release of the code that wrote it (`live_root.stamp_row`),
and nothing read the stamp. A release cutover that leaves the old process
running shows in a store as a RETURN: rows of release B, then rows of release
A again after B had written. Measured by A6 as audit R12 on 2026-12-09: 14
stores show it, the Stage 1 paper book among them, and no census named them.

**WHAT THIS DOES.** `release_runs(path)` reads a JSONL store's `release`
stamps in file order as runs (release, first row, last row, rows);
`returns(runs)` lists each run whose release had already written before a
different release did — a second writer, or a rollback. `census(data_dir)`
does both for every `*.jsonl` under a data directory (the series cache
excluded, as R12's scan did). `rollback_pairs(live)` reads the release acts,
and a return whose (from, to) pair a `rollback` act names is ANNOTATED
`rollback_act`, never removed from the count: the 2026-11-19 rollback act is
on the record and was never acted on (ledger, "No ensure ran in between"),
so the b88fad4 rows after 9af1181 that day are survivors, not a rollback. A
label that explained them away would be R4 clause (c)'s failure.

**WHAT IT DOES NOT DO — stated.**
* A row stamped with no release (a working-tree writer) is skipped, so a
  return through the working tree is not seen.
* It reads the order of rows, not their time: a store whose rows carry no
  write time cannot say WHEN the second writer wrote. The loop lock
  (`runtime/loop_lock.py`) is what makes the file order the write order
  for a loop's own stores going forward: one process per loop per store.
* A rollback and a second writer leave the same shape. A release act carries
  a date, not a time, so it cannot place a return inside its window: hence an
  annotation, and every return counted.
* It is a READING. No alert or health question reads it yet (stated in the
  addendum as a LEFTOVER), and it judges no performance: the Stage 1 cohort
  question it raises is Hussain's (C08), not this module's.

DETERMINISM: pure over files; no clock, no randomness.
"""
from __future__ import annotations

import json
import os
import re
from typing import Dict, Iterable, List, Optional, Set, Tuple

#: `"release": "r..."` as `json.dumps` writes it, with or without a space; a
#: regex so a 400 MB store is read without parsing every row.
_REL = re.compile(rb'"release"\s*:\s*"([^"]+)"')
#: as R12's scan (CL-1281's measurement): stores above this are skipped, and named
MAX_BYTES = 400 * 1024 * 1024
EXCLUDE_DIRS = ("cache",)


def release_runs(path: str) -> List[dict]:
    """Runs of one release in file order: [{release, first, last, rows}]
    (1-based row numbers; rows with no stamp are skipped)."""
    runs: List[dict] = []
    with open(path, "rb") as fh:
        for n, line in enumerate(fh, 1):
            m = _REL.search(line)
            if not m:
                continue
            rel = m.group(1).decode("utf-8", "replace")
            if runs and runs[-1]["release"] == rel:
                runs[-1]["last"] = n
                runs[-1]["rows"] += 1
            else:
                runs.append({"release": rel, "first": n, "last": n, "rows": 1})
    return runs


def returns(runs: Iterable[dict], rollbacks: Optional[Set[Tuple[str, str]]] = None) -> List[dict]:
    """Each run whose release had written before another release did, with
    `rollback_act` True when a recorded rollback act names (X, Y): an
    annotation, never a reason to drop the return."""
    rollbacks = rollbacks or set()
    seen: Set[str] = set()
    out: List[dict] = []
    prev = None
    for r in runs:
        if r["release"] in seen and prev is not None:
            out.append(dict(r, after=prev["release"],
                            rollback_act=(prev["release"], r["release"]) in rollbacks))
        seen.add(r["release"])
        prev = r
    return out


def rollback_pairs(live_root: str) -> Set[Tuple[str, str]]:
    """(from release, to release) for every `rollback` act in the live tree's
    release record; empty when it cannot be read."""
    try:
        with open(os.path.join(live_root, "data", "governance", "releases.json"), encoding="utf-8") as fh:
            st = json.load(fh)
    except (OSError, ValueError):
        return set()
    return {(h.get("from"), h.get("release_id")) for h in (st.get("history") or ())
            if isinstance(h, dict) and h.get("act") == "rollback" and h.get("from")}


def census(data_dir: str, *, rollbacks: Optional[Set[Tuple[str, str]]] = None,
           max_bytes: int = MAX_BYTES) -> Dict[str, object]:
    """{"stores": {rel path: {releases, returns}}, "skipped": [...]}, for the
    stores with at least one return; `skipped` names the stores too large to read."""
    stores: Dict[str, dict] = {}
    skipped: List[str] = []
    for dirpath, dirnames, filenames in os.walk(data_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_DIRS)
        for f in sorted(filenames):
            if not f.endswith(".jsonl"):
                continue
            p = os.path.join(dirpath, f)
            rel = os.path.relpath(p, data_dir).replace(os.sep, "/")
            try:
                if os.path.getsize(p) > max_bytes:
                    skipped.append(rel)
                    continue
                runs = release_runs(p)
            except OSError:
                skipped.append(rel)
                continue
            back = returns(runs, rollbacks)
            if back:
                stores[rel] = {"releases": sorted({r["release"] for r in runs}), "returns": back}
    return {"stores": stores, "skipped": skipped}
