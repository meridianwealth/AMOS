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

THE BRANCH A TREE LEAVES BEHIND (F119 / CL-594, 2026-11-10). `remove` deleted
the tree and KEPT its `s/<session>` branch, so the same session's next `add`
was refused for good ("branch ... already exists"), while `remove` and
`rebind` refuse a tree git does not know: no verb could leave the state, and
the session had to delete the branch with git by hand — the act 28.F(iv)
exists to close. Since then every state of a session branch has an exit
through this tool, and none loses a commit:
  LANDED    every commit on the branch is on the working line, as an ancestor
            or as a patch-equivalent commit (`git cherry`'s "-"): `remove`
            deletes it after the tree goes, and `add` clears it before making
            the new tree — each by a compare-and-swap on the sha it read
            (`update-ref -d <ref> <sha>`), so a branch that moved meanwhile is
            left alone.
  UNLANDED  refused by both, as before, unless the act says `park`: the branch
            is then MOVED to `refs/parked/s/<session>/<date>-<sha12>` in ONE
            ref transaction (both refs or neither), so the commits stay
            reachable — git's gc never prunes a commit a ref reaches — and the
            route's own advice for a tree with commits of its own ("read them,
            move them onto the working line by the route, and re-create the
            tree") can be followed with the tool alone.
  CHECKED OUT in a tree git still lists (its folder present or gone): `add`
            refuses and names that tree; `remove` of it is the exit.
A deleted branch's reflog goes with it (git-branch(1)); every clear and park is
written on the board row the act already writes, with the sha.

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
#: CL-594: where an unlanded session branch is kept when its tree is re-made (never under refs/heads/).
PARK_PREFIX = "refs/parked/"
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
    """Commits on the tree's HEAD that the working line does not hold — as an
    ancestor or, since CL-594, as a patch-equivalent commit (`unlanded_commits`)."""
    head = _g(tree, "rev-parse", "HEAD").stdout.strip()
    return unlanded_commits(main, head)


def unlanded_commits(main, sha: str) -> List[str]:
    """CL-594: the commits reachable from `sha` that the working line holds
    neither as ancestors nor as a patch-equivalent commit (`git cherry`'s "-";
    git-cherry(1)). A merge commit off the line always counts: cherry does not
    compare merges. A cherry that fails counts every commit (the safe side)."""
    _ref, tip = working_line(main)
    rng = _g(main, "rev-list", f"{tip}..{sha}", check=False).stdout.split()
    if not rng:
        return []
    merges = set(_g(main, "rev-list", "--merges", f"{tip}..{sha}", check=False).stdout.split())
    ch = _g(main, "cherry", tip, sha, check=False)
    if ch.returncode != 0:
        return rng
    equiv = {ln[2:].strip() for ln in ch.stdout.splitlines() if ln.startswith("- ")}
    return [c for c in rng if c in merges or c not in equiv]


@dataclass
class BranchState:
    """One session branch as git holds it now (CL-594)."""
    ref: str
    sha: str = ""
    trees: List[Tree] = field(default_factory=list)
    unlanded: List[str] = field(default_factory=list)

    @property
    def exists(self) -> bool:
        return bool(self.sha)


def branch_state(main, session: str) -> BranchState:
    ref = f"refs/heads/{BRANCH_PREFIX}{session}"
    r = _g(main, "rev-parse", "--verify", "--quiet", ref + "^{commit}", check=False)
    if r.returncode != 0:
        return BranchState(ref)
    sha = r.stdout.strip()
    return BranchState(ref, sha, [t for t in list_trees(main) if t.branch == ref],
                       unlanded_commits(main, sha))


def park_ref(session: str, on: str, sha: str) -> str:
    return f"{PARK_PREFIX}{BRANCH_PREFIX}{session}/{on}-{sha[:12]}"


def clear_branch(main, st: BranchState, *, session: str, on: str, park: bool) -> str:
    """CL-594: delete a LANDED branch, or move an UNLANDED one under `refs/parked/`
    when `park` says so; returns the note for the board row. Both are compare-
    and-swap on the sha read (`git update-ref`, one transaction for the park:
    "if all <ref>s can be locked with matching <old-oid>s simultaneously, all
    modifications are performed. Otherwise, no modifications are performed",
    git-update-ref(1)). Refuses a branch a tree still has checked out."""
    if not st.exists:
        return ""
    if st.trees:
        raise WorktreeRefused(refusal(f"{st.ref} is checked out in {st.trees[0].path}: remove or rebind that "
                                      "tree with tools/worktree.py first"))
    if not st.unlanded:
        _g(main, "update-ref", "-m", f"worktree tool: clear landed {st.ref}", "-d", st.ref, st.sha)
        return f"cleared landed {st.ref} at {st.sha[:12]}"
    if not park:
        raise WorktreeRefused(refusal(
            f"{st.ref} holds {len(st.unlanded)} commit(s) the working line lacks (e.g. {st.unlanded[0][:9]}) "
            f"and no tree: read them, then repeat with --park, which keeps them under "
            f"{park_ref(session, on, st.sha)} (never deleted) — or land them by the route first"))
    dest = park_ref(session, on, st.sha)
    # bytes, never text: a text-mode pipe on Windows writes "\r\n" and git reads "start\r" (measured)
    tx = f"start\ncreate {dest} {st.sha}\ndelete {st.ref} {st.sha}\nprepare\ncommit\n".encode("utf-8")
    r = subprocess.run(["git", "-C", str(main), "update-ref", "-m", f"worktree tool: park {st.ref}", "--stdin"],
                       input=tx, capture_output=True, env=git_env.scrubbed())
    if r.returncode != 0:
        why = (r.stderr or r.stdout).decode("utf-8", errors="replace").strip()
        raise WorktreeRefused(refusal(f"parking {st.ref} failed, nothing moved: {why}"))
    return f"parked {st.ref} ({len(st.unlanded)} unlanded commit(s)) at {st.sha[:12]} as {dest}"


def _registered(main, path) -> Optional[Tree]:
    c = canon(path)
    for t in list_trees(main):
        if canon(t.path) == c:
            return t
    return None


def _noted(why: str, notes: Sequence[str]) -> str:
    return f"{why} [{'; '.join(notes)}]" if notes else why


def add(main, session: str, *, by: str, on: str, why: str, path=None, root=None,
        park: bool = False, notes: Optional[list] = None) -> Path:
    """A plain worktree for `session` at the working line's tip, bound on the board.

    CL-594: a branch left by an earlier tree no longer refuses for good — a
    LANDED one is cleared first, an UNLANDED one is parked when `park` says so
    (`clear_branch`); one still checked out in a tree git lists is refused,
    naming it. What was cleared or parked is appended to `notes` and to the
    board row's reason."""
    from adaptive_apex.governance import assignments as AS
    if not session or not (why or "").strip():
        raise WorktreeRefused(refusal("a worktree is added for a named session, with a reason"))
    p = Path(path) if path else default_path(main, session)
    if p.exists():
        raise WorktreeRefused(refusal(f"{p} already exists"))
    _ref, tip = working_line(main)
    branch = f"{BRANCH_PREFIX}{session}"
    st = branch_state(main, session)
    if st.exists and st.trees:
        raise WorktreeRefused(refusal(f"branch {branch} already exists, checked out in {st.trees[0].path}"
                                      f"{' (git lists it prunable: its folder is gone)' if st.trees[0].prunable else ''}"
                                      f": rebind it, or remove that tree with tools/worktree.py remove first"))
    done = [n for n in [clear_branch(main, st, session=session, on=on, park=park)] if n]
    _g(main, "worktree", "add", "-q", "-b", branch, str(p), tip)
    top = _g(p, "rev-parse", "--show-toplevel").stdout.strip()
    AS.bind(session, top, by=by, on=on, why=_noted(why, done), root=root)
    if notes is not None:
        notes.extend(done)
    return Path(top)


def clear(main, session: str, *, on: str, park: bool = False) -> str:
    """CL-594: clear (or, with `park`, park) a session branch that no tree has
    checked out, without making a new tree. Returns the note; '' when there is
    no such branch."""
    st = branch_state(main, session)
    if not st.exists:
        return ""
    return clear_branch(main, st, session=session, on=on, park=park)


def remove(main, path, *, by: str, on: str, why: str, root=None, park: bool = False,
           notes: Optional[list] = None) -> List[str]:
    """Remove ONE worktree, or refuse and change nothing. Returns the sessions
    it unbound.

    CL-594: the tree's `s/<session>` branch goes with it once the tree is
    gone — deleted when LANDED, parked when `park` says so and it is not,
    KEPT (and said so in `notes`) when a tree whose folder was already gone
    leaves commits the working line lacks and `park` is not given. A tree
    whose folder is present and whose branch is unlanded is still refused
    unless `park` is given."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import session_binding as SB
    if not (why or "").strip():
        raise WorktreeRefused(refusal("a removal names why"))
    t = _registered(main, path)
    if t is None:
        raise WorktreeRefused(refusal(f"{path} is not a worktree of this repository"))
    if t.main:
        raise WorktreeRefused(refusal("the main working tree is never removed"))
    session = (t.branch[len(f"refs/heads/{BRANCH_PREFIX}"):]
               if t.branch.startswith(f"refs/heads/{BRANCH_PREFIX}") else "")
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
        if extra and not (park and session):
            raise WorktreeRefused(refusal(f"{t.path}'s branch holds {len(extra)} commit(s) the working "
                                          f"line lacks (e.g. {extra[0][:9]}): land them first"
                                          + (", or repeat with --park, which keeps them under "
                                             f"{PARK_PREFIX}{BRANCH_PREFIX}{session}/ (never deleted)"
                                             if session else "")))
        shutil.rmtree(t.path)
    _g(main, "worktree", "prune")
    if _registered(main, t.path) is not None:
        raise WorktreeRefused(refusal(f"git still lists {t.path} after the prune"))
    done = []
    if session:
        st = branch_state(main, session)
        if st.exists and not st.trees:
            if st.unlanded and not park:
                done.append(f"kept {st.ref} at {st.sha[:12]}: {len(st.unlanded)} commit(s) the working line "
                            "lacks; tools/worktree.py clear --park keeps them under refs/parked/")
            else:
                done.append(clear_branch(main, st, session=session, on=on, park=park))
    evs = AS._rows(AS.ledger_path(root))
    gone = [s for s, b in SB.bindings(evs, main).items() if b.tree and canon(b.tree) == canon(t.path)]
    for s in gone:
        AS.unbind(s, t.path, by=by, on=on, why=_noted(why, done), root=root)
    if notes is not None:
        notes.extend(done)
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
    #: CL-594: every session branch no tree has checked out, and every parked ref, each with its exit.
    #: Lines, never findings: the nightly's `HC.governance.bound_trees` grades `findings` only.
    branches: List[str] = field(default_factory=list)


def orphan_branches(main) -> List[str]:
    """CL-594: one line per `s/<session>` branch no worktree has checked out, naming the tool act that
    leaves the state, and one per parked ref."""
    out = _g(main, "for-each-ref", "--format=%(refname) %(objectname)",
             f"refs/heads/{BRANCH_PREFIX}", PARK_PREFIX, check=False).stdout
    held = {t.branch for t in list_trees(main)}
    lines = []
    for ln in out.splitlines():
        ref, _, sha = ln.partition(" ")
        if ref.startswith(PARK_PREFIX):
            lines.append(f"{ref} at {sha[:12]}: parked; read with git show, land by the route")
            continue
        if ref in held:
            continue
        session = ref[len(f"refs/heads/{BRANCH_PREFIX}"):]
        n = len(unlanded_commits(main, sha))
        lines.append(f"{ref} at {sha[:12]}: no tree; "
                     + (f"landed — tools/worktree.py clear {session} deletes it" if not n else
                        f"{n} commit(s) the working line lacks — tools/worktree.py clear {session} --park keeps them"))
    return lines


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
    a.branches = orphan_branches(main)
    return a
