r"""THE RELEASE TOOL'S TEMPORARY ESTATES: owned, removed, swept — F137 / CL-537 (2026-11-13).

THE GAP, NAMED BEFORE THE BUILD (R3). `tools/release.py` `_hermetic_release`
copies the estate (code, config, the stores without the intraday bars) into a
`tempfile.mkdtemp` folder and exports a commit beside it, linked to the copy by
junctions. `_compared_suite` and `replay_against_current` make two more kinds of
folder. Their callers include the close (`handoff_check.run_fold_gates` and
`attribute_fold_gates`), the release gate (`_gate_body`, `_twin_identity`), the
promotion (`tools/promote.py`) and `inventory --hermetic`. Of all of them, only
`gate_copy.run` removed what it made. Python's own documentation says it plainly:
*"The user of mkdtemp() is responsible for deleting the temporary directory"*.
Measured on 2026-11-13 in this account's temp folder:
  * 558 `amos-release-inventory-` folders; 543 of them are readable and each holds
    a whole estate copy, and two copies sampled measured 2.1 and 2.5 GB;
  * 337 `amos-release-base-` folders and 25 `amos-replay-` folders;
  * 26 to 105 new copies a day over the last eight days;
  * C: at 661 GB free.
Nothing removed the copies, and nothing counted them.

WHAT THIS DOES.
  * `make(prefix)` makes the folder directly under the system temp folder,
    through `scratch.make_root`. The owner record (pid and create time) is
    written before anything else goes in.
  * `remove(path)` is called by the run that made the folder, in a `finally`.
    It unlinks every junction under the folder first (the LINK only, never the
    target's contents), proves that none is left, and then removes the rest
    with `scratch.remove_tree`, which clears read-only files and RETURNS what it
    could not remove. It refuses, and removes nothing, when the folder carries
    none of the prefixes below, or when a junction points anywhere other than
    inside this folder or inside another folder of this family beside it. (The
    compared suite's base export links into the twin's estate copy.)
  * `sweep()` runs at every `make`. It removes a folder of this family only when
    its owner record names a process that is DEFINITELY dead
    (`loop_record.process_alive`), so a close that was killed leaves its copy
    for the next run to collect. A folder with no owner record (every folder
    made before this build) or an owner of unknown state is kept and counted.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The row asks that the copies stop
piling up. This module also makes a KILLED run's copy collectable, which a
`finally` alone cannot do. It refuses a removal that would cross a junction out
of the family, and it reports what it could not remove, where `rmtree(...,
ignore_errors=True)` would have said nothing.

WHAT IT NEVER DOES. It never deletes a folder it did not make. The folders made
before this build carry no owner record and are only counted, by `census()`;
removing them is the operator's act, through `tools/scratch_sweep.py`, on
Hussain's word (F161's stance, R-F161 section 4).
"""
from __future__ import annotations

import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Dict, Iterator, List, Mapping, Optional

from adaptive_apex.governance import scratch

#: `_hermetic_release`'s base: an estate copy plus a commit export linked to it.
INVENTORY = "amos-release-inventory-"
#: `_compared_suite`'s base: the previous release's commit, linked to the twin's copy.
BASE = "amos-release-base-"
#: `replay_against_current`'s two replay files.
REPLAY = "amos-replay-"
#: `tools/promote.py`'s candidate export for the replay (linked to the live tree; promote unlinks it).
PROMOTE_REPLAY = "amos-promote-replay-"
PREFIXES = (INVENTORY, BASE, REPLAY, PROMOTE_REPLAY)


def _family(name: str) -> Optional[str]:
    return next((p for p in PREFIXES if name.startswith(p)), None)


def _junction_target(p: str) -> Optional[str]:
    try:
        t = os.readlink(p)
    except OSError:
        return None
    if t.startswith("\\\\?\\") or t.startswith("\\??\\"):   # a junction reads back with this prefix (measured)
        t = t[4:]
    return os.path.realpath(t)


def _inside(path: str, root: str) -> bool:
    path, root = os.path.normcase(path), os.path.normcase(root)
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


def make(prefix: str, base=None) -> Path:
    """A fresh folder of the family under `base` (the system temp folder by
    default), its owner recorded first; dead owners' folders swept before."""
    if prefix not in PREFIXES:
        raise ValueError(f"{prefix!r} is not a release estate prefix")
    sweep(base)
    root = scratch.make_root(prefix, base)
    for bucket in _OPEN:
        bucket.append(root)
    return root


#: The `collected()` scopes open in this process, innermost last.
_OPEN: List[List[Path]] = []


@contextmanager
def collected(*, keep: bool = False) -> Iterator[List[Path]]:
    """Every folder `make` creates while the block runs is removed when it
    ends, raised or not, newest first (a base export links into an older
    copy), unless `keep`. What could not be removed is printed, never silent,
    and kept on `collected.last_left` as {path: why}."""
    bucket: List[Path] = []
    _OPEN.append(bucket)
    try:
        yield bucket
    finally:
        _OPEN.remove(bucket)
        collected.last_left = {}
        if not keep:
            for root in reversed(bucket):
                why = remove(root)
                if why:
                    collected.last_left[str(root)] = why
                    print(f"  estate copy NOT removed: {why}", flush=True)


collected.last_left = {}


def owning_root(path) -> Optional[Path]:
    """The family folder `path` lies in (itself or an ancestor), or None."""
    p = Path(path)
    for q in (p, *p.parents):
        if _family(q.name):
            return q
    return None


def remove(path, *, siblings: bool = True, prefixes=PREFIXES) -> Optional[str]:
    """Remove the family folder that holds `path`: junctions first (the link
    only), then everything else. Returns None when it is gone, else WHY it is
    not (nothing is removed on a refusal; a partial removal names what is left).

    A junction may point inside the folder, or (with `siblings`) inside another
    folder of the family in the same parent; any other target refuses the
    whole removal."""
    root = owning_root(path)
    if root is not None and any(root.name.startswith(p) for p in prefixes) and not os.path.lexists(root):
        return None                                   # already removed (an inner scope's, or a peer's sweep)
    if root is None or not any(root.name.startswith(p) for p in prefixes) or not root.is_dir():
        return f"{path} is not a folder this tool made"
    from adaptive_apex.governance import worktrees as WT
    real = os.path.realpath(str(root))
    parent = os.path.dirname(real)
    links = WT.links_in(root)
    for link in links:
        tgt = _junction_target(link)
        ok = tgt is not None and (_inside(tgt, real) or (
            siblings and _inside(tgt, parent) and
            _family(Path(os.path.relpath(tgt, parent)).parts[0]) is not None))
        if not ok:
            return f"{link} points outside the copy ({tgt}); nothing removed"
    for link in links:
        try:
            os.rmdir(link) if os.name == "nt" else os.unlink(link)
        except OSError as exc:
            return f"{link} would not unlink ({exc}); nothing more removed"
    if WT.links_in(root):
        return "a link survived the unlinking; nothing more removed"
    left = scratch.remove_tree(root)
    return None if not left else f"{len(left)} path(s) left, first {left[0]}"


def _alive(rec: Mapping) -> Optional[bool]:
    from adaptive_apex.research.loop_record import process_alive
    return process_alive(rec)


def sweep(base=None, *, alive: Callable[[Mapping], Optional[bool]] = _alive) -> Dict[str, list]:
    """Remove every family folder under `base` whose owner is DEFINITELY dead.
    No owner record (a folder made before CL-537), or an owner whose state
    cannot be told: kept and listed."""
    base = Path(base) if base is not None else Path(tempfile.gettempdir())
    out: Dict[str, list] = {"removed": [], "live": [], "unowned": [], "unknown": [], "left": []}
    try:
        entries = [e for e in os.scandir(base) if _family(e.name) and e.is_dir(follow_symlinks=False)]
    except OSError:
        return out
    for e in entries:
        rec = scratch.owner(e.path)
        if rec is None:
            out["unowned"].append(e.path)
            continue
        state = alive(rec)
        if state is False:
            why = remove(e.path)
            (out["left"] if why else out["removed"]).append(e.path)
        elif state is True:
            out["live"].append(e.path)
        else:
            out["unknown"].append(e.path)
    return out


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
        p = _family(e.name)
        if not p or not e.is_dir(follow_symlinks=False):
            continue
        out[p]["folders"] += 1
        try:
            os.listdir(e.path)
        except OSError:
            out[p]["unreadable"] += 1
            continue
        if scratch.owner(e.path) is not None:
            out[p]["owned"] += 1
    return out


@contextmanager
def held(path, *, keep: bool = False) -> Iterator[Optional[Path]]:
    """`with held(where):` removes the family folder holding `where` when the
    block ends, raised or not, unless `keep`. What could not be removed is
    printed (never silent) and kept on `held.last_left`."""
    try:
        yield owning_root(path) if path is not None else None
    finally:
        held.last_left = None
        if path is not None and not keep:
            why = remove(path)
            held.last_left = why
            if why:
                print(f"  estate copy NOT removed: {why}", flush=True)


held.last_left = None
