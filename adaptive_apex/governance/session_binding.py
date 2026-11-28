r"""ONE SESSION, ONE TREE — ARCH-06 §28.F (i), (ii) and (v), v1.7, ruled by
Hussain in ledger addendum 932 (R-GIT-4 as amended by the simulation);
F119 / CL-428. The reference model is `research/R-GIT-4-WORKTREE-SESSION-BINDING.md`
§3–§4; every row of its attack matrix is a test in `tests/test_session_binding.py`.

THE GAP, NAMED BEFORE THE BUILD (R3). The commit route and the claim route
asked WHO a session says it is and never WHERE it acts from: any session could
land or claim from any folder, two sessions could land from one tree, and a
worktree's own control records would fork into a second copy. 28.F(ii) rules
those acts REFUSED by the route.

THE BINDING (28.F(i)). A session's identity is its declared name AND the tree
it was handed on. Read from the board (`governance/assignments.py`), newest
first:
  * a `handed` row carrying `tree` binds its session to that tree;
  * a `bound` row (`tools/assignments.py rebind`, or `bind` for a role) binds
    or re-binds it — the ONE way a session changes tree;
  * MIGRATION (28.F(v)): a session still holding an OPEN hand dated on or
    before `AMENDMENT_ON` with no tree on any row is bound to the SHARED tree
    (the main working tree), by name, until its last such hand closes; after
    that the shared tree takes no engineering commit from it.
A `bound` row with role `assistant` binds the assistant to the shared tree —
the integration checkout — for the GOVERNANCE RECORD only (`ASSISTANT_PATHS`,
measured 2026-10-28: over 14 days every one of amos-assistant's route commits
touched only `MILESTONE_LEDGER.md`, `research/`, `FIX_DRILL.md` and
`CLAUDE.md`). R-F119-1 (self-resolved, then RATIFIED by Hussain 2026-10-28,
"yes", ledger addendum 960): 28.F(v)'s "takes no ENGINEERING commit" does not
reach the assistant's governance records, and the role is confined to those
paths so it cannot carry code.

THE CHECK (28.F(ii)), in order — the first that fails is the refusal:
  no session declared · a tree of ANOTHER repository (`--git-common-dir`) · no
  binding (never handed, or a hand that records no tree) · this tree bound to
  another session · this session bound to another tree (the shared tree after
  migration; a tree moved without a rebind reads unbound) · the assistant's
  role outside its paths. Every refusal names the clause (`CLAUSE`).

WHAT IT CANNOT DO (28.G). One Windows account types every command, so the check
reads what is DECLARED and where it is SAID FROM, never who said it: a peer that
declares a session's name from that session's own tree is ALLOWED — R-GIT-4's
known limit, detected by the trailer and the nightly, never prevented here.
Determinism: no clock is read; the date of a hand is the board's.
"""
from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

CLAUSE = "ARCH-06 §28.F (v1.7, ledger addendum 932)"
#: The amendment's date: a hand dated on or before it with no tree is a
#: pre-amendment hand (28.F(v)). Ruled 2026-10-28 (addendum 932); the
#: amendment and the hands of that day are one act, so the day itself counts
#: (R-F119-2, RATIFIED by Hussain 2026-10-28, "yes", ledger addendum 961).
AMENDMENT_ON = "2026-10-28"
ENGINEERING, ASSISTANT = "engineering", "assistant"
ROLES = (ENGINEERING, ASSISTANT)
#: The governance record the assistant's role may commit (measured, above).
ASSISTANT_PATHS = ("MILESTONE_LEDGER.md", "CLAUDE.md", "FIX_DRILL.md", "research/")
#: CL-580 (F119; Hussain 2026-11-09, "do it", ledger addendum of that date): an
#: engineering hand or rebind dated AFTER this day may not bind its session to the
#: SHARED tree. Hands from 2026-10-29 to this day recorded the shared tree as their
#: tree, which 28.F(v) did not foresee, so every session committed in one checkout;
#: those hands are under way and finish where they are, which is why the day itself
#: is kept. Chosen a priori: the day of his word, the last day such a hand was made.
SHARED_TREE_HANDS_UNTIL = "2026-11-09"


def refusal(reason: str) -> str:
    return f"REFUSED under {CLAUSE}: {reason}"


def canon(path) -> str:
    """One spelling per tree: absolute, normalised, case-folded on Windows, no
    trailing separator. `os.path.normpath`, never `Path.resolve()` (CL-244 §3:
    resolve escapes a junction)."""
    return os.path.normcase(os.path.normpath(os.path.abspath(str(path))))


@dataclass(frozen=True)
class Binding:
    session: str
    tree: str
    role: str
    on: str
    source: str              # "handed", "bound" or "migration"


def bindings(events: Iterable[dict], main_tree) -> Dict[str, Binding]:
    """{session: its binding} from the board's rows, in ledger order."""
    from adaptive_apex.governance import assignments as AS
    evs = list(events)
    out: Dict[str, Binding] = {}
    for e in evs:
        if e.get("event") == "handed" and e.get("tree"):
            out[e["session"]] = Binding(e["session"], e["tree"], ENGINEERING, e.get("on", ""), "handed")
        elif e.get("event") == "bound" and e.get("tree"):
            out[e["session"]] = Binding(e["session"], e["tree"], e.get("role") or ENGINEERING,
                                        e.get("on", ""), "bound")
        elif e.get("event") == "unbound" and e.get("session") in out                 and canon(out[e["session"]].tree) == canon(e.get("tree") or ""):
            # the tree was removed through the tool (F119 / CL-429): no binding
            # until a new hand or a rebind gives one
            out[e["session"]] = Binding(e["session"], "", ENGINEERING, e.get("on", ""), "unbound")
    state = AS.fold(evs)
    for hist in state.values():
        a = hist[-1]
        if a.state != "OPEN" or a.session in out:
            continue
        if str(a.handed_on) <= AMENDMENT_ON:
            out[a.session] = Binding(a.session, str(main_tree), ENGINEERING, a.handed_on, "migration")
    return out


def binds_the_shared_tree_late(b: Binding, main_tree) -> bool:
    """CL-580: True for an ENGINEERING binding made by a hand or a rebind dated
    after `SHARED_TREE_HANDS_UNTIL` that names the shared tree. A migration
    binding is the 28.F(v) grandfather and the assistant's role is the
    governance record (R-F119-1); neither is this."""
    return (b.role == ENGINEERING and b.source in ("handed", "bound")
            and canon(b.tree) == canon(main_tree) and str(b.on) > SHARED_TREE_HANDS_UNTIL)


def is_shared_tree(path) -> bool:
    """True when `path` is inside the repository's MAIN working tree, read from
    git itself (the toplevel is the parent of the common git dir), never from a
    configured path."""
    top, common = where(path)
    return top is not None and canon(top) == canon(Path(common).parent)


def open_sessions(events: Iterable[dict]) -> set:
    from adaptive_apex.governance import assignments as AS
    return {h[-1].session for h in AS.fold(list(events)).values() if h[-1].state == "OPEN"}


def where(cwd) -> Tuple[Optional[str], Optional[str]]:
    """(toplevel, common git dir) of the tree `cwd` is in, both absolute."""
    from adaptive_apex.governance import git_env
    r = subprocess.run(["git", "-C", str(cwd), "rev-parse", "--show-toplevel", "--git-common-dir"],
                       capture_output=True, text=True, env=git_env.scrubbed())
    if r.returncode != 0:
        return None, None
    lines = r.stdout.strip().splitlines()
    if len(lines) < 2:
        return None, None
    top, common = lines[0].strip(), lines[1].strip()
    if not os.path.isabs(common):
        common = os.path.join(str(cwd), common)
    return top, os.path.normpath(common)


@dataclass
class Verdict:
    ok: bool
    reason: str = ""
    binding: Optional[Binding] = None
    tree: Optional[str] = None

    @property
    def message(self) -> str:
        return "ALLOWED" if self.ok else refusal(self.reason)


def check(session: Optional[str], cwd, *, events: Sequence[dict], main_tree,
          paths: Optional[Iterable[str]] = None) -> Verdict:
    """28.F(ii) for one act from `cwd` by `session`. `main_tree` is the
    repository's main working tree (`live_root`); `paths` are the paths a
    commit lands (None for a claim)."""
    if not session:
        return Verdict(False, "no session is declared (--session or AMOS_SESSION): a landing is "
                              "bound to a session and its tree")
    top, common = where(cwd)
    if top is None:
        return Verdict(False, f"{cwd} is not inside a git working tree")
    if canon(common) != canon(Path(main_tree) / ".git"):
        return Verdict(False, f"{top} is not a worktree of THIS repository (its common git dir is "
                              f"{common}, not {Path(main_tree) / '.git'}); a separate clone cannot land",
                       tree=top)
    bs = {s: x for s, x in bindings(events, main_tree).items() if x.tree}
    b = bs.get(session)
    here = canon(top)
    others = sorted(s for s, x in bs.items() if s != session and canon(x.tree) == here)
    if b is None:
        if session not in open_sessions(events):
            return Verdict(False, f"{session} has no hand on the board: a session is handed its "
                                  "cluster and its tree before it lands", tree=top)
        return Verdict(False, f"{session}'s hand records no tree and it holds no pre-amendment hand: "
                              "rebind it to its worktree (`tools/assignments.py rebind`)", tree=top)
    if binds_the_shared_tree_late(b, main_tree):
        return Verdict(False, f"{session} was bound to the shared tree on {b.on}, after "
                              f"{SHARED_TREE_HANDS_UNTIL} (28.F(v), CL-580): a new hand binds the "
                              "session's own worktree (`tools/worktree.py add`, then hand or rebind "
                              "with that tree)", b, top)
    if canon(b.tree) != here:
        if others:
            return Verdict(False, f"this tree ({top}) is bound to {', '.join(others)}; {session} is "
                                  f"bound to {b.tree}", b, top)
        if here == canon(main_tree):
            return Verdict(False, f"the shared tree takes no engineering commit from {session} "
                                  f"(28.F(v)): it is bound to {b.tree}", b, top)
        return Verdict(False, f"this tree ({top}) is unbound — moved or never handed; {session} is "
                              f"bound to {b.tree}: rebind it, never move a tree without one", b, top)
    if b.role == ASSISTANT and paths is not None:
        bad = sorted(p for p in paths if not any(
            p == a or (a.endswith("/") and p.replace("\\", "/").startswith(a)) for a in ASSISTANT_PATHS))
        if bad:
            return Verdict(False, f"the assistant's binding covers the governance record only "
                                  f"({', '.join(ASSISTANT_PATHS)}), not {', '.join(bad[:6])}", b, top)
    return Verdict(True, "", b, top)


def check_here(session: Optional[str], cwd, *, paths=None, root=None) -> Verdict:
    """`check` against the LIVE board (the main tree's, from any worktree)."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import live_root as LR
    top, _ = where(cwd)
    main = LR.live_root(top or cwd)
    events = AS._rows(AS.ledger_path(root))
    return check(session, cwd, events=events, main_tree=main, paths=paths)


#: CL-676 step 4 (RULED by Hussain, "yes", ledger 1493bd2b): the close runner's stamp, written by the runner when it
#: takes its lock - {"pid": ..., "create_time": ...}. The lock file itself is held locked, so the stamp is a sidecar.
RUNNER_STAMP_REL = "data/governance/close_queue.runner.json"


def runner_refusal(paths, *, stamp: Optional[dict], chain: Sequence[int], creation) -> Optional[str]:
    """CL-676 step 4: None when an act under the declared name `close-runner` may proceed, else the refusal.
    The ONE amendment to 28.F's binding, as ruled: the name is admitted only (a) when the runner's stamp names a
    process, (b) that process is the acting process or one of its ancestors (`chain`, the acting pid first), alive
    with the stamped create time (`creation(pid)`, whole seconds as `session_identity.creation_time` gives them),
    and (c) every path a commit lands is one of the fold's two files. A claim (`paths` None) needs (a) and (b).
    Pure: the stamp, the ancestry and the clock-free creation reader are passed in."""
    from adaptive_apex.governance import fold_runner as FR
    why = f"{FR.RUNNER_NAME} is the close runner's name (CL-676, 28.F as amended by ruling 1493bd2b)"
    if not stamp or not stamp.get("pid"):
        return f"REFUSED: {why}, and no runner has stamped {RUNNER_STAMP_REL}: no close runner is running"
    pid = int(stamp["pid"])
    if pid not in list(chain):
        return (f"REFUSED: {why}; the runner stamped pid {pid}, which is neither this process nor an ancestor "
                f"of it: only the close runner itself acts under that name")
    try:
        born = creation(pid)
        same = born is not None and abs(float(born) - float(stamp.get("create_time"))) < 2.0
    except (TypeError, ValueError):
        same = False
    if not same:
        return f"REFUSED: {why}; pid {pid} is not the process the runner stamped (it ended, and its pid was reused)"
    if paths is not None:
        bad = sorted(str(p).replace("\\", "/") for p in paths
                     if str(p).replace("\\", "/") not in FR.FOLD_PATHS)
        if bad:
            return (f"REFUSED: {why}; it lands only the fold's two files ({', '.join(FR.FOLD_PATHS)}), "
                    f"not {', '.join(bad[:6])}")
    return None


def _runner_reading(est_main, paths) -> Optional[str]:
    """`runner_refusal` over the live stamp, this process's ancestry and the process table."""
    import json
    from adaptive_apex.governance import session_identity as SI
    try:
        stamp = json.loads((Path(est_main) / RUNNER_STAMP_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        stamp = None
    table = SI.process_table() or {}
    chain = [os.getpid()] + list(SI.ancestors(os.getpid(), table))
    return runner_refusal(paths, stamp=stamp, chain=chain, creation=SI.creation_time)


def in_estate(repo, estate_root=None) -> bool:
    """Is `repo` a tree of THIS estate's repository: does its common git dir
    equal the estate main tree's `.git`? `estate_root` is the tree that owns
    the tool (default: this module's own). A worktree of the estate is in it;
    another repository (a test's scratch, the vault) and a separate CLONE are
    not. The ONE definition, read by `route_refusal` below and by the commit
    route's choice of guards (F21 / CL-865: the route used to decide that by
    whether `--repo` was typed, so `--repo` naming the estate, or an empty
    `--repo`, landed here with the estate's guards off)."""
    from adaptive_apex.governance import live_root as LR
    est = Path(estate_root) if estate_root is not None else Path(__file__).resolve().parents[2]
    top, common = where(repo)
    return top is not None and canon(common) == canon(Path(LR.live_root(est)) / ".git")


def route_refusal(session: Optional[str], repo, *, paths=None, estate_root=None,
                  events: Optional[Sequence[dict]] = None, identity=None) -> Optional[str]:
    """The commit route's and the claim route's one call: None when the act
    may proceed, else the refusal text (naming the clause).

    SCOPE: the rule binds a landing or claim in THIS estate's repository — the
    one whose main tree owns the tool (`estate_root`, default the tool's own
    repository). A repository with another common git dir (a test's scratch
    repository, the vault through `--repo`) is outside it and is never refused
    here; a separate CLONE of the estate is outside it too, because nothing it
    commits reaches the estate repository (R-GIT-4 §4: the clone's landing is
    refused by `check`'s common-dir rule when asked against the estate)."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import live_root as LR
    est = Path(estate_root) if estate_root is not None else Path(__file__).resolve().parents[2]
    est_main = LR.live_root(est)
    if not in_estate(repo, estate_root=est):
        return None
    from adaptive_apex.governance import fold_runner as _FR
    if session == _FR.RUNNER_NAME:                              # CL-676 step 4: the runner's one admission
        return _runner_reading(est_main, paths)
    # F119 / CL-643: WHO runs the act, observed from its own process ancestry
    # (`session_identity`): a session whose name Claude Code generated holds no
    # hand and is refused; another declared name is DETECTED and printed, never
    # refused (28.F(iii)); two live sessions under one name were detected too
    # until CL-656 (below)
    from adaptive_apex.governance import session_identity as SI
    # CL-656 (ruled, addendum 1147): this route also REFUSES while another live
    # session runs under the acting session's own name
    r = identity if identity is not None else SI.live_reading(session, refuse_namesakes=True)
    if r.refusal:
        return r.refusal
    for d in r.detections:
        print(f"SESSION IDENTITY: {d}", file=sys.stderr)
    evs = list(events) if events is not None else AS._rows(AS.ledger_path())
    v = check(session, repo, events=evs, main_tree=est_main, paths=paths)
    return None if v.ok else v.message


def actor_refusal(*, identity=None) -> Optional[str]:
    """F119 / CL-643 (Hussain, via amos-assistant, 2026-11-11: "make sure the
    build is properly routed"): the refusal for an act whose `--session` names
    the RECIPIENT, not the actor — `assignments.py hand`, `bind`, `rebind` and
    `report` (recorded by the assistant for another session) and
    `worktree.py add` (made for the session it binds). Only the ACTOR is
    checked: the Claude Code session running the act must have a declared
    name (R-CL643-1, RATIFIED by Hussain 2026-11-11). The tree check of
    `route_refusal` does not apply — it would read the recipient's binding —
    and another declared name is not a finding here, because acting for
    another session is what these commands are for. None when allowed,
    including an act from no Claude Code session (Hussain's own terminal)."""
    from adaptive_apex.governance import session_identity as SI
    r = identity if identity is not None else SI.live_reading(None)
    return r.refusal
