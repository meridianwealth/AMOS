"""Where the live tree is, and the evidence branch's two readers — the
store-free half of F58 (CL-404, 2026-10-27).

MOVED, not written: `_git`, `is_live_tree`, `_live_tree_of` and `home` are
`live_stores.py`'s, byte for byte, and `live_stores` re-imports them under the
same names; `evidence_newest` and `evidence_manifest` are what
`evidence_snapshot.newest` and `manifest` now delegate to.

WHY A MODULE OF ITS OWN. `adaptive_apex/health/loop_stages.py` derives what
each standing loop reads from its import closure, by the store names the
closure's modules spell. `live_stores` spells the creation loop's dedup stores
(`GUARDED`), so the receipt chain's anchor importing it made the tester loop
read as LEARNING from `bg_progress.jsonl` — measured by
`tests/test_health_loop_stages.py` the first time it ran after the anchor
landed. This module names no store.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from typing import Dict, Optional

#: the evidence branch (`evidence_snapshot` re-imports these)
BRANCH = "evidence/live-stores"
REF = "refs/heads/" + BRANCH
MANIFEST = "MANIFEST.json"


def _git(repo: str, *args: str) -> Optional[str]:
    try:
        p = subprocess.run(["git", "-C", repo, *args], capture_output=True)
    except OSError:                                            # pragma: no cover
        return None
    if p.returncode != 0:
        return None
    return p.stdout.decode("utf-8", errors="replace")


def is_live_tree(repo: str) -> bool:
    """Is `repo` the working tree that OWNS its git directory — the one
    whose `data/` holds the live stores?

    FOUND BY RUNNING, 2026-10-12, the same day the route was built: the
    nightly smoke test and the health benchmark run the real nightly in an
    ESTATE COPY with `GIT_DIR` pointed at the REAL `.git`
    (`tests/test_health_nightly_smoke.py`, `health/benchmark.py`
    `make_estate_copy`). The first build let that copy write a snapshot onto
    the real evidence branch — dated by the test's fixed run day, holding
    the copy's stores, which in the benchmark are PLANTED — and leave a
    baseline directory under the real git dir per copy. A copy, a worktree
    or a planted estate is never the live tree: its toplevel is not the
    directory that holds the common git dir."""
    repo = _live_tree_of(repo)
    common = _git(repo, "rev-parse", "--git-common-dir")
    top = _git(repo, "rev-parse", "--show-toplevel")
    if common is None or top is None:
        return False
    common = common.strip()
    if not os.path.isabs(common):
        common = os.path.join(repo, common)
    common = os.path.normcase(os.path.abspath(common))
    top = os.path.normcase(os.path.abspath(top.strip()))
    # CL-358 (2026-10-23): an estate copy now carries its OWN repository, a
    # private clone at `<copy>/.git` (`git_env.private_clone`), instead of
    # the live GIT_DIR. Its toplevel holds its common dir, so the test below
    # would read it as live; the clone's mark keeps it what it was — a copy.
    from adaptive_apex.governance.git_env import CLONE_MARK
    if os.path.exists(os.path.join(common, CLONE_MARK)):
        return False
    return os.path.basename(common) == ".git" and os.path.dirname(common) == top


def _live_tree_of(repo: str) -> str:
    """CL-244's release model (addendum 717/783): a RELEASE is a frozen export
    beside the repo whose `data/` is a junction onto the live tree's and which
    has no `.git`. Asked about a release, every reader here answers for the
    live tree its stamp names — the 2026-10-15 inventory found this guard
    otherwise raising "not a git working tree" from a release root, which the
    manager records as NOT JUDGED and fails OPEN. Anything that is not a
    release is its own live tree, exactly as before."""
    try:
        from adaptive_apex.governance import live_root as _LR
        if _LR.is_release(repo):
            return str(_LR.live_root(repo))
    except Exception:
        pass
    return repo


def home(repo: str) -> str:
    """Where F58's OUT-OF-TREE records live: under git's common directory,
    which no working-tree operation touches — `stash --all` and `clean -x`
    included, the two that delete an ignored store (git-stash and git-clean
    documentation; the CL-167 break test reproduced both). One subdirectory
    per working tree, so a worktree's copies never share a floor with the
    live tree's."""
    repo = _live_tree_of(repo)            # a release answers for its live tree
    common = _git(repo, "rev-parse", "--git-common-dir")
    top = _git(repo, "rev-parse", "--show-toplevel")
    if common is None or top is None:
        raise RuntimeError(f"{repo}: not a git working tree")
    common = common.strip()
    if not os.path.isabs(common):
        common = os.path.join(repo, common)
    key = hashlib.sha1(os.path.normcase(os.path.abspath(top.strip())).encode()).hexdigest()[:12]
    return os.path.join(os.path.abspath(common), "amos-live-stores", key)


def evidence_newest(repo: str) -> Optional[str]:
    """The newest snapshot commit on the evidence branch, or None."""
    p = subprocess.run(["git", "-C", repo, "rev-parse", "--verify", "--quiet", REF + "^{commit}"],
                       capture_output=True)
    return p.stdout.decode("utf-8", "replace").strip() or None


def evidence_manifest(repo: str, commit: str) -> Dict[str, dict]:
    """The snapshot's per-store manifest (path -> {rows, bytes, ...}), or {}."""
    p = subprocess.run(["git", "-C", repo, "show", f"{commit}:{MANIFEST}"], capture_output=True)
    if p.returncode != 0:
        return {}
    return json.loads(p.stdout.decode("utf-8"))["stores"]
