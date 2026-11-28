"""What of the release-estate family sits in the temp folder now, READ ONLY (F140 / CL-731, 2026-11-16, session A9).

Split out of `estate_copies.py`, which MAKES and removes estate copies for the close and the release: the alerts
loop's disk page (`alerts/rules.disk_space`) only needs this census, and importing `estate_copies` for it put the
close machinery and `scratch.make_root`'s in-place write into the alerts and executor loops' closure (CL-731's
second route; CL-601's rule). `estate_copies` re-exports every name here unchanged."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Dict, Optional

from adaptive_apex.governance.scratch_owner import OWNER_FILE, owner   # noqa: F401 - OWNER_FILE re-read by tests

#: `_hermetic_release`'s base: an estate copy plus a commit export linked to it.
INVENTORY = "amos-release-inventory-"
#: `_compared_suite`'s base: the previous release's commit, linked to the twin's copy.
BASE = "amos-release-base-"
#: `replay_against_current`'s two replay files.
REPLAY = "amos-replay-"
#: `tools/promote.py`'s candidate export for the replay (linked to the live tree; promote unlinks it).
PROMOTE_REPLAY = "amos-promote-replay-"
PREFIXES = (INVENTORY, BASE, REPLAY, PROMOTE_REPLAY)


def family(name: str) -> Optional[str]:
    return next((p for p in PREFIXES if name.startswith(p)), None)


def census(base=None) -> Dict[str, Dict[str, int]]:
    """{prefix: {"folders", "owned", "unreadable"}}: what of this family sits in
    the temp folder now. Reads names and owner records only, never sizes (a
    size scan over the backlog ran past 300 s, the row's own measurement)."""
    base = Path(base) if base is not None else Path(tempfile.gettempdir())
    out = {p: {"folders": 0, "owned": 0, "unreadable": 0} for p in PREFIXES}
    try:
        it = list(os.scandir(base))
    except OSError:
        return out
    for e in it:
        p = family(e.name)
        if not p or not e.is_dir(follow_symlinks=False):
            continue
        out[p]["folders"] += 1
        try:
            os.listdir(e.path)
        except OSError:
            out[p]["unreadable"] += 1
            continue
        if owner(e.path) is not None:
            out[p]["owned"] += 1
    return out
