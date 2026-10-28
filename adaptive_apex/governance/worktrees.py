r"""THE ONE WORKTREE TOOL — ARCH-06 §28.F (i), (iii) and (iv), v1.7, ruled by
Hussain in ledger addendum 932 (R-GIT-4 as amended); F119 / CL-429. The CLI is
`tools/worktree.py`; the reasons are `research/R-GIT-4-WORKTREE-SESSION-BINDING.md`
§1.2 (E1, E6) and §3, and `research/R-F119-s28-release-flow.md` part 4.

THE GAP, NAMED BEFORE THE BUILD (R3). 28.F gives every agent its own plain
worktree. The only way to remove one was git's own command, which DELETES the
store behind any junction it finds, forced or not (R-GIT-4 E6, measured), and
nothing read the board's trees against the trees git knows — a bound tree
removed by hand, or a worktree no session is bound to, was named by nothing.

WHAT THIS DOES.
  `add`     a plain worktree on a new `s/<session>` branch at the WORKING
            LINE's tip, beside the repository (`wt-<session>`), with no link of
            any kind onto the live stores, and binds the session to it on the
            board (`assignments.bind`). The secrets file is NOT copied: the
            live root resolves to the main tree from a worktree
            (`live_root.main_tree_of`), so `.env` stays one copy.
  `remove`  REFUSES a tree that is not a linked worktree of this repository,
            the main tree, a tree holding any junction or symlink, a tree with
            uncommitted, untracked or ignored work (caches aside), and a tree
            whose branch holds commits the working line lacks. Then deletes it
            with `shutil.rmtree` — which does not follow a junction on Python
            3.12+ (R-GIT-4 E6, measured on 3.14), and there is none, refused
            above — runs `git worktree prune`, and records `unbound` for every
            session bound to it. NEVER the plain removal command.
  `rebind`  `git worktree move` and a `bound` row, in one act.
  `sync`    fast-forwards the tree to the working line's tip (`merge
            --ff-only`): git refuses when an uncommitted edit would be
            overwritten, and names the files — the textual conflict, reported
            by git itself.
  `audit`   (28.F(iii)) every bound tree git no longer knows (removed or moved
            by hand), every linked worktree no session is bound to, and every
            tree with a junction: the nightly's `HC.governance.bound_trees`.

DETERMINISM. No clock is read; every act takes `on`. LIMITS: one account runs
everything, so a tree removed or moved by hand is DETECTED by `audit` the next
night, never prevented (28.G).
"""
from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from adaptive_apex.governance import git_env

CLAUSE = "ARCH-06 §28.F(iv) (v1.7, ledger addendum 932)"
PREFIX = "wt-"
BRANCH_PREFIX = "s/"
#: Ignored files that are never work: interpreter and test caches.
CACHE_PARTS = ("__pycache__", ".pytest_cache", ".mypy_cache")


class WorktreeRefused(Exception):
    """Nothing was changed; the message names the clause and why."""


def refusal(reason: str) -> str:
    return f"REFUSED under {CLAUSE}: {reason}"


def _g(repo, *args, check=True) -> subprocess.CompletedProcess:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       env=git_env.scrubbed(), encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise WorktreeRefused(f"git {' '.join(args)}: {(r.stderr or r.stdout).strip()}")
    return r


def canon(p) -> str:
    return os.path.normcase(os.path.normpath(os.path.abspath(str(p))))


def working_line(main) -> tuple:
    """(ref, tip) of the branch the main tree has checked out: the working line."""
    ref = _g(main, "symbolic-ref", "-q", "HEAD").stdout.strip()
    return ref, _g(main, "rev-parse", "--verify", ref + "^{commit}").stdout.strip()


def default_path(main, session: str) -> Path:
    return Path(os.path.abspath(str(main))).parent / f"{PREFIX}{session}"


@dataclass
class Tree:
    path: str
    head: str = ""
    branch: str = ""
    prunable: bool = False
    main: bool = False


def list_trees(main) -> List[Tree]:
    """Every worktree git knows, from `git worktree list --porcelain`."""
    out, cur = [], None
    for line in _g(main, "worktree", "list", "--porcelain").stdout.splitlines():
        if line.startswith("worktree "):
            cur = Tree(line[len("worktree "):].strip())
            out.append(cur)
        elif cur is not None and line.startswith("HEAD "):
            cur.head = line[5:].strip()
        elif cur is not None and line.startswith("branch "):
            cur.branch = line[7:].strip()
        elif cur is not None and line.startswith("prunable"):
            cur.prunable = True
    if out:
        out[0].main = True
    return out


def links_in(root) -> List[str]:
    """Every junction or symlink under `root`, never followed (the `.git` file
    of a worktree is a file, not a link)."""
    found, stack = [], [str(root)]
    while stack:
        d = stack.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    p = e.path
                    if e.is_symlink() or (hasattr(os.path, "isjunction") and os.path.isjunction(p)):
                        found.append(p)
                    elif e.is_dir(follow_symlinks=False) and e.name != ".git":
                        stack.append(p)
        except OSError:
            continue
    return sorted(found)


def uncommitted(tree) -> List[str]:
    """Tracked changes, untracked files and IGNORED files, caches aside: an
    ignored file in a worktree is a session's own output, and removing the tree
    deletes it."""
    out = _g(tree, "status", "--porcelain", "--untracked-files=all", "--ignored=matching").stdout
    rows = []
    for line in out.splitlines():
        p = line[3:].strip().strip('"')
        if any(part in CACHE_PARTS for part in Path(p).parts) or p.endswith(".pyc"):
            continue
        rows.append(line)
    return rows


def unlanded(main, tree) -> List[str]:
    """Commits on the tree's HEAD that the working line does not hold."""
    _ref, tip = working_line(main)
    head = _g(tree, "rev-parse", "HEAD").stdout.strip()
    out = _g(main, "rev-list", f"{tip}..{head}", check=False).stdout.split()
    return out


def _registered(main, path) -> Optional[Tree]:
    c = canon(path)
    for t in list_trees(main):
        if canon(t.path) == c:
            return t
    return None


def add(main, session: str, *, by: str, on: str, why: str, path=None, root=None) -> Path:
    """A plain worktree for `session` at the working line's tip, bound on the board."""
    from adaptive_apex.governance import assignments as AS
    if not session or not (why or "").strip():
        raise WorktreeRefused(refusal("a worktree is added for a named session, with a reason"))
    p = Path(path) if path else default_path(main, session)
    if p.exists():
        raise WorktreeRefused(refusal(f"{p} already exists"))
    _ref, tip = working_line(main)
    branch = f"{BRANCH_PREFIX}{session}"
    if _g(main, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", check=False).returncode == 0:
        raise WorktreeRefused(refusal(f"branch {branch} already exists: a tree for {session} was made "
                                      "before; rebind or remove it first"))
    _g(main, "worktree", "add", "-q", "-b", branch, str(p), tip)
    top = _g(p, "rev-parse", "--show-toplevel").stdout.strip()
    AS.bind(session, top, by=by, on=on, why=why, root=root)
    return Path(top)


def remove(main, path, *, by: str, on: str, why: str, root=None) -> List[str]:
    """Remove ONE worktree, or refuse and change nothing. Returns the sessions
    it unbound."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import session_binding as SB
    if not (why or "").strip():
        raise WorktreeRefused(refusal("a removal names why"))
    t = _registered(main, path)
    if t is None:
        raise WorktreeRefused(refusal(f"{path} is not a worktree of this repository"))
    if t.main:
        raise WorktreeRefused(refusal("the main working tree is never removed"))
    if os.path.isdir(t.path):
        links = links_in(t.path)
        if links:
            raise WorktreeRefused(refusal(f"{t.path} holds {len(links)} junction(s) or link(s) "
                                          f"(e.g. {links[0]}): removing it could delete what they reach "
                                          "(R-GIT-4 E6). Unlink each by hand, say so, and remove again"))
        dirty = uncommitted(t.path)
        if dirty:
            raise WorktreeRefused(refusal(f"{t.path} holds uncommitted work ({len(dirty)} path(s), e.g. "
                                          f"{dirty[0].strip()}): land it or delete it yourself first"))
        extra = unlanded(main, t.path)
        if extra:
            raise WorktreeRefused(refusal(f"{t.path}'s branch holds {len(extra)} commit(s) the working "
                                          f"line lacks (e.g. {extra[0][:9]}): land them first"))
        shutil.rmtree(t.path)
    _g(main, "worktree", "prune")
    if _registered(main, t.path) is not None:
        raise WorktreeRefused(refusal(f"git still lists {t.path} after the prune"))
    evs = AS._rows(AS.ledger_path(root))
    gone = [s for s, b in SB.bindings(evs, main).items() if b.tree and canon(b.tree) == canon(t.path)]
    for s in gone:
        AS.unbind(s, t.path, by=by, on=on, why=why, root=root)
    return gone


def rebind(main, session: str, new_path, *, by: str, on: str, why: str, root=None) -> Path:
    """`git worktree move` of the session's bound tree, and the `bound` row."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import session_binding as SB
    b = SB.bindings(AS._rows(AS.ledger_path(root)), main).get(session)
    if b is None or b.source in ("migration", "unbound"):
        raise WorktreeRefused(refusal(f"{session} is bound to no worktree of its own to move"))
    if _registered(main, b.tree) is None:
        raise WorktreeRefused(refusal(f"{session}'s tree {b.tree} is not a worktree git knows"))
    _g(main, "worktree", "move", b.tree, str(new_path))
    top = _g(new_path, "rev-parse", "--show-toplevel").stdout.strip()
    AS.bind(session, top, by=by, on=on, why=why, root=root)
    return Path(top)


def sync(main, tree) -> tuple:
    """(ok, git's own words): fast-forward the tree to the working line."""
    _ref, tip = working_line(main)
    r = _g(tree, "merge", "--ff-only", tip, check=False)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


@dataclass
class Audit:
    findings: List[str] = field(default_factory=list)
    trees: List[str] = field(default_factory=list)


def audit(main, events: Sequence[dict]) -> Audit:
    """28.F(iii): what the board and git disagree on about trees."""
    from adaptive_apex.governance import session_binding as SB
    a = Audit()
    trees = list_trees(main)
    known = {canon(t.path): t for t in trees}
    bound: Dict[str, List[str]] = {}
    for s, b in SB.bindings(events, main).items():
        if not b.tree:                       # unbound through the tool: nothing to compare
            continue
        bound.setdefault(canon(b.tree), []).append(s)
        if canon(b.tree) not in known:
            a.findings.append(f"{s} is bound to {b.tree}, which git no longer knows: removed or moved by hand "
                              "(28.F(iv): only `tools/worktree.py` removes a tree)")
    for t in trees:
        who = bound.get(canon(t.path), [])
        a.trees.append(f"{t.path} [{'main' if t.main else t.branch or 'detached'}] -> {', '.join(who) or 'UNBOUND'}")
        if t.main:
            continue
        if t.prunable:
            a.findings.append(f"git lists {t.path} as prunable: its folder was deleted without the tool")
            continue
        if not who and t.branch.startswith(f"refs/heads/{BRANCH_PREFIX}"):
            a.findings.append(f"{t.path} ({t.branch}) is a session tree no session is bound to")
        if os.path.isdir(t.path):
            links = links_in(t.path)
            if links:
                a.findings.append(f"{t.path} holds {len(links)} junction(s) or link(s), e.g. {links[0]}: "
                                  "28.F rules no link of any kind onto the live stores")
    return a
