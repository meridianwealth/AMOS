r"""ONE GATE, IN AN ESTATE COPY, FROM A SESSION'S OWN TREE — F119 / CL-605 (2026-11-10).

THE GAP, NAMED BEFORE THE BUILD (R3). ARCH-06 §28.F gives each session a plain
worktree with NO link onto the live stores (R-GIT-4 E1: a checkout in a
junctioned worktree rewrote the live tree's tracked files). A gate that reads
the live cache (`scripts/mc_f04_shape_map.py` samples 60 files of
`data/cache`) therefore cannot run in a worktree at all, and no tool ran one
gate anywhere else: sessions measured such gates through hand-built exports
(ledger addendum 1108: "measured in a hermetic estate-copy export of
117b3378 with history carried"), or not at all before the close.

WHAT THIS DOES. It reuses the close's OWN gate harness — nothing new is
built between a commit and a verdict:
  1. `snapshot(tree)`: the tree's working state (tracked edits and every
     untracked file `.gitignore` admits) as ONE commit parented on the tree's
     HEAD, built in a PRIVATE index (`GIT_INDEX_FILE`, as the commit route
     builds every landing). No ref moves, the tree's own index is not
     touched, and a clean tree reads its HEAD. The commit is unreferenced:
     git's gc prunes it after `gc.pruneExpire` (git-gc(1)).
  2. `run(commit, gates)`: `tools/release.py` `_hermetic_release(commit,
     with_artifacts=True)` — the estate copy (code, config, the stores
     without the intraday bars, never `.env`; the live `artifacts/` and the
     declared gate state copied in) with the commit exported beside it and
     linked to the COPY — then `sealed_suite.carry_history` and
     `release_gates.run_gates`, exactly as `handoff_check.run_fold_gates`
     runs a close's gates, inside `repo_watch.watched`. The copy is removed
     after, junctions first and only when every one points inside it.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The verdict is the CLOSE's
reading of the same bytes (same export, same runner, same slot pool), so a
session learns before landing what the close will say — not merely whether
the gate can start. And it runs any gate, not only the cache readers.

WHAT IT NEVER DOES. It writes no gate verdict to `gate_verdicts` (a reading
on an unlanded snapshot must never be reused by a close), never writes a
live store (the gates run against the COPY), and moves no ref.

LIMITS, STATED. The copy is the live stores AS COPIED at the run, not the
stores the close will read later (Software Engineering at Google ch. 14, B:
a copy trades fidelity for safety). An untracked file under a junctioned
folder (`data/`, `artifacts/`) is not in the export: those folders are the
copy's, as in a release. Each run copies the estate (minutes, measured in
`research/R-CL594-CL605-tree-lifecycle-and-gate-copy.md`).
"""
from __future__ import annotations

import datetime as _dt
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from adaptive_apex.governance import git_env

REPO = Path(__file__).resolve().parents[2]
SNAPSHOT_SUBJECT = "gate snapshot (CL-605): the working state of a session tree, never landed"
#: The prefix `tools/release.py` `_hermetic_release` gives its base folder; only such a folder is removed.
BASE_PREFIX = "amos-release-inventory-"


class GateCopyRefused(Exception):
    """Nothing ran; the message says why."""


def _g(repo, *args, env=None, check=True) -> str:
    e = git_env.scrubbed()
    e.update(env or {})
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=e,
                       encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise GateCopyRefused(f"git {' '.join(args[:3])}: {(r.stderr or r.stdout).strip()[:300]}")
    return r.stdout.strip()


def snapshot(tree) -> str:
    """The tree's working state as an unreferenced commit on its HEAD, or HEAD itself when clean."""
    tree = Path(tree)
    head = _g(tree, "rev-parse", "--verify", "HEAD^{commit}")
    td = tempfile.mkdtemp(prefix="gate_snapshot_")
    try:
        env = {"GIT_INDEX_FILE": os.path.join(td, "index")}
        _g(tree, "read-tree", head, env=env)
        _g(tree, "add", "-A", "--", ".", env=env)
        t = _g(tree, "write-tree", env=env)
        if t == _g(tree, "rev-parse", f"{head}^{{tree}}"):
            return head
        return _g(tree, "commit-tree", t, "-p", head, "-m", SNAPSHOT_SUBJECT, env=env)
    finally:
        shutil.rmtree(td, ignore_errors=True)


def _release_tool():
    path = REPO / "tools" / "release.py"
    name = "_gate_copy_release"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    sys.modules[name] = mod          # before exec: a dataclass looks its module up (handoff_check's finding)
    try:
        spec.loader.exec_module(mod)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return mod


def _junction_target(p: str) -> Optional[str]:
    try:
        t = os.readlink(p)
    except OSError:
        return None
    if t.startswith("\\\\?\\"):          # a junction reads back with the extended-length prefix (measured)
        t = t[4:]
    return os.path.realpath(t)


def remove_copy(base) -> Optional[str]:
    """Remove a base folder `_hermetic_release` made: every junction under it first (the link only), and
    only when each points INSIDE the base; else nothing is deleted and the reason is returned."""
    from adaptive_apex.governance import worktrees as WT
    base = Path(base)
    if not base.name.startswith(BASE_PREFIX) or not base.is_dir():
        return f"{base} is not a folder this tool made"
    root = os.path.normcase(os.path.realpath(str(base)))
    links = WT.links_in(base)
    for link in links:
        tgt = _junction_target(link)
        if tgt is None or not os.path.normcase(tgt).startswith(root + os.sep):
            return f"{link} points outside the copy ({tgt}); nothing removed"
    for link in links:
        try:
            os.rmdir(link) if os.name == "nt" else os.unlink(link)
        except OSError as exc:
            return f"{link} would not unlink ({exc}); nothing more removed"
    if WT.links_in(base):
        return "a link survived the unlinking; nothing more removed"
    shutil.rmtree(base, ignore_errors=True)
    return None


def run(commit: str, gates: Sequence[str], *, on: Optional[str] = None, live=None,
        python: Optional[str] = None, keep: bool = False) -> Dict[str, object]:
    """Run each gate at `commit` in a fresh estate copy, as a close runs its gates. Returns
    {"commit", "results": {gate: result}, "copy", "removed"}."""
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance import release_gates as RG
    from adaptive_apex.governance import repo_watch
    from adaptive_apex.governance import sealed_suite as SS
    if not gates:
        raise GateCopyRefused("name at least one gate")
    bad = [g for g in gates if not (g.replace("\\", "/").startswith("scripts/") and g.endswith(".py"))]
    if bad:
        raise GateCopyRefused(f"a gate is a script under scripts/: {bad[0]}")
    live = Path(live) if live else LR.live_root(REPO)
    on = on or _dt.date.today().isoformat()
    full = _g(live, "rev-parse", "--verify", f"{commit}^{{commit}}")
    rt = _release_tool()
    where = rt._hermetic_release(full, _dt.date.fromisoformat(on), with_artifacts=True)
    base = Path(where).parents[1]
    results: Dict[str, dict] = {}
    try:
        carried = SS.carry_history(live, Path(where), full)
        if not carried.get("clean", False):
            # the export's `data/` and `artifacts/` are the COPY's (live content, not the commit's) and the
            # export leaves `legend/` out: a close reads the same (measured on the first e2e run)
            print(f"  history carried; the clone reads {len(carried.get('modified') or [])}+ path(s) differing "
                  "from the commit (the copy's stores, legend/ left out), as a close's does", flush=True)
        sel = {"gates": {g.replace("\\", "/"): ["CL-605: one gate in an estate copy"] for g in gates}}
        with repo_watch.watched("worktree_gate_copy", live):
            results = RG.run_gates(Path(where), sel, python=python or sys.executable, on=on)
    finally:
        removed = None if keep else remove_copy(base)
    return {"commit": full, "results": results, "copy": str(base),
            "removed": (not keep and removed is None), "left": removed}


def verdict_lines(res: Dict[str, object]) -> List[str]:
    out = []
    for g, r in sorted((res.get("results") or {}).items()):
        v = r.get("verdict", "?")
        out.append(f"  {g}: {v}" + (f" ({r.get('why')})" if r.get("why") else ""))
        tail = str(r.get("tail") or "").strip().splitlines()[-6:]
        out.extend(f"      {ln}" for ln in tail)
    return out
