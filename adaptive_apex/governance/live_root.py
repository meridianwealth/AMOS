"""Which tree is the LIVE one, and what code identity does this root carry?
CL-244's full fix, the release model (ledger addenda 717 and 783).

THE GAP, NAMED BEFORE THE BUILD (R3). Every standing loop derives its root
from its own `__file__` and treats that root as three things at once: the
code it runs, the `data/` it writes, and the git working tree whose `.git`,
`.env` and `MILESTONE_LEDGER.md` it reads. While the loops ran from the
working tree the three coincided. A RELEASE — a frozen, non-git export of a
tested commit beside the repo — breaks the coincidence on purpose: its code
is its own, its `data/` is a junction onto the live tree's, and it has no
`.git` and no `.env`. The 2026-10-15 path inventory (addendum 783) found two
readers that fail OPEN in that state: the CL-167 store guard (`live_stores.home`
raises "not a git working tree", the manager records NOT JUDGED and starts
the loop unchecked) and the nightly's live-tree test. This module is the ONE
place that answers "where is the live tree?" so those readers can ask it.

WHAT THIS DOES.
* `stamp(root)` reads the release's version stamp, `RELEASE.json`, or None.
* `live_root(root)` is the working tree that OWNS the live stores: a release's
  stamp names it; a LINKED worktree answers its repository's main tree (F119 /
  CL-428, ARCH-06 §28.F v1.7); a main git working tree is its own live root.
* `code_identity(root)` is what a record row should carry for "which code
  ran": in a release the release id and the commit it was exported from; in a
  tree the HEAD commit. Replaces the eight bare `git rev-parse HEAD` sites one
  by one as they are reached (`scripts/run_specifications.py` `code_hash`,
  `scripts/daemon_manager.py` `_head_commit` first).
* `release_state(live)` is the live tree's record of releases: which is
  CURRENT, which was previous, where they live — under `data/governance/`, a
  live store, never in the release.

WHAT IT DOES NOT DO. It resolves no data path: a release's `data/` reaches
the live stores through a directory junction and every existing repo-relative
literal keeps working unchanged (694 of them, addendum 717). It reads no
clock. It never writes a stamp — `release.py` does, once, at export.
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Optional

STAMP = "RELEASE.json"
STATE_REL = os.path.join("data", "governance", "releases.json")
#: The default releases folder: a SIBLING of the live tree under the same
#: parent (`C:\dev\AdaptiveApex\releases\`), as the 2026-10-15 amendment put
#: it — outside the working tree so no git operation in the tree can touch a
#: release, and beside it so a reader finds it without a setting.
RELEASES_DIRNAME = "releases"
CURRENT_LINK = "current"


def root_of(start) -> Path:
    """The root that owns `start` (a file or directory): the nearest ancestor
    holding `RELEASE.json` or `.git`. Junctions are NOT resolved here, so a
    file reached through a release keeps the release as its root."""
    p = Path(os.path.abspath(str(start)))
    if p.is_file():
        p = p.parent
    for cand in (p, *p.parents):
        if (cand / STAMP).is_file() or (cand / ".git").exists():
            return cand
    raise LookupError(f"{start}: under no release and no git working tree")


def stamp(root) -> Optional[dict]:
    p = Path(root) / STAMP
    if not p.is_file():
        return None
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def is_release(root) -> bool:
    return stamp(root) is not None


def main_tree_of(root) -> Optional[Path]:
    """For a LINKED git worktree, the MAIN working tree of the repository it
    belongs to; None for anything else (a main tree, a release, a folder).

    ARCH-06 §28.F (v1.7, addendum 932; F119 / CL-428): *"The one resolver of
    'where is the live tree' answers the main working tree when asked from a
    worktree, so the control records ... are one copy for every agent."* Read
    from FILES, the way git itself finds them (git-worktree(1), "DETAILS"): a
    linked worktree's `.git` is a FILE reading `gitdir: <path>`, that git dir
    holds `commondir` (relative to it), and the common dir is the main tree's
    `.git`. No git process, and no `Path.resolve()` (it escapes junctions,
    CL-244 §3): `os.path.normpath` over the joined text only."""
    g = Path(os.path.abspath(str(root))) / ".git"
    if not g.is_file():
        return None
    try:
        first = g.read_text(encoding="utf-8").strip().splitlines()[0]
    except (OSError, IndexError):
        return None
    if not first.startswith("gitdir:"):
        return None
    gitdir = first[len("gitdir:"):].strip()
    if not os.path.isabs(gitdir):
        gitdir = os.path.join(str(g.parent), gitdir)
    cd = os.path.join(gitdir, "commondir")
    try:
        with open(cd, encoding="utf-8") as fh:
            rel = fh.read().strip()
    except OSError:
        return None
    common = os.path.normpath(rel if os.path.isabs(rel) else os.path.join(gitdir, rel))
    if os.path.basename(common).lower() != ".git" or not os.path.isdir(common):
        return None                 # a bare repository's worktree: no main working tree
    return Path(os.path.dirname(common))


def live_root(root=None) -> Path:
    """The working tree whose `data/` holds the live stores. A release names
    it in its stamp; a LINKED worktree answers its repository's main tree
    (§28.F, `main_tree_of`); anything else is its own live root."""
    r = Path(os.path.abspath(str(root))) if root is not None else root_of(__file__)
    s = stamp(r)
    if s is not None:
        lr = s.get("live_root")
        if not lr:
            raise ValueError(f"{r / STAMP}: the stamp names no live_root")
        return Path(lr)
    main = main_tree_of(r)
    return main if main is not None else r


def release_id(root=None) -> Optional[str]:
    r = Path(os.path.abspath(str(root))) if root is not None else root_of(__file__)
    s = stamp(r)
    return s.get("release_id") if s else None


def _git_head(root: Path) -> Optional[str]:
    try:
        out = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or None
    except Exception:
        return None


def code_identity(root=None) -> dict:
    """{"kind": "release" | "tree", "release_id", "commit", "root"}. In a
    release both the id and the commit come from the stamp and no git is
    run; in a tree the commit is HEAD and the release id is None. A tree
    whose git cannot answer reads commit None — never a made-up value."""
    r = Path(os.path.abspath(str(root))) if root is not None else root_of(__file__)
    s = stamp(r)
    if s is not None:
        return {"kind": "release", "release_id": s.get("release_id"),
                "commit": s.get("commit"), "root": str(r)}
    return {"kind": "tree", "release_id": None, "commit": _git_head(r), "root": str(r)}


def code_hash(root=None) -> str:
    """The one string a record row carries: the release id in a release, the
    HEAD commit in a tree, "unknown" where neither can be read — the same
    fallback word `scripts/run_specifications.py` `code_hash` used, so old
    readers keep working."""
    ident = code_identity(root)
    return ident["release_id"] or ident["commit"] or "unknown"


_HERE: dict = {}


def release_id_here() -> Optional[str]:
    """The release id of the code THIS PROCESS runs — the root that holds this
    very module — or None in the working tree. Addendum 717, ruling 1 (*"Every
    record row carries the release id"*) and ruling 3 (*"the release id is
    recorded on its rows"*): every record writer stamps `"release"` with this
    value, so a row written by a release names it and a row written by the
    tree says so with None. Computed once per process: the code a process
    runs cannot change under it, and a stamp is read once, not per row."""
    if "id" not in _HERE:
        try:
            _HERE["id"] = release_id(root_of(__file__))
        except Exception:
            _HERE["id"] = None
    return _HERE["id"]


def stamp_row(row: dict) -> dict:
    """`row` with `"release"` set to this process's release id unless the
    writer already set one (a replay stamping the release it replays)."""
    row = dict(row)
    row.setdefault("release", release_id_here())
    return row


def env_file(root=None) -> Path:
    """The `.env` the live tree holds. A release never carries one."""
    return live_root(root) / ".env"


def ledger_path(root=None) -> Path:
    """The live tree's `MILESTONE_LEDGER.md` — the record, which a release's
    exported copy is a frozen snapshot of."""
    return live_root(root) / "MILESTONE_LEDGER.md"


# ------------------------------------------------------------ release state
def releases_dir(live) -> Path:
    st = release_state(live)
    return Path(st["releases_dir"]) if st.get("releases_dir") else Path(live).parent / RELEASES_DIRNAME


def release_state(live) -> dict:
    p = Path(live) / STATE_REL
    if not p.is_file():
        return {"current": None, "previous": None, "history": []}
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def write_release_state(live, state: dict) -> None:
    p = Path(live) / STATE_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=1, sort_keys=True)
    try:
        from adaptive_apex.runtime.durable_replace import replace as durable_replace
        durable_replace(str(tmp), str(p))
    except ImportError:                                 # pragma: no cover
        os.replace(tmp, p)


def current_release(live) -> Optional[Path]:
    """The release the live tree's state names CURRENT, or None before the
    first adoption (the loops then run from the tree, as before)."""
    st = release_state(live)
    cur = st.get("current")
    if not cur:
        return None
    return releases_dir(live) / cur
