r"""Who OWNS a cluster — the assignments ledger (F91 / CL-305, addendum 773).

THE GAP, NAMED BEFORE THE BUILD (R3)
=====================================
Hussain, ruled 2026-10-17 (addendum 773), verbatim: *"I need to hold each
session, accountable for its action and its tests and its responsibility, I
dont want sessions to finish the job half done"*. Before this module:
- a cluster was handed to a session by SendMessage alone;
- its DONE was accepted on the session's word;
- a fault logged later into its mechanism became an open row that nobody held.

F10 / CL-284 sat overnight like that. `fold_claims` records who is EDITING a
file and is released at the fold, so it cannot say who still OWES a cluster
its rows.

WHAT THIS IS
=============
One append-only ledger, `data/governance/assignments/assignments.jsonl`,
written through the locked append (CL-100). Its events:

    handed     cluster, session, by, rows (the cluster's open rows then), on
    row_added  cluster, session (the OPEN assignment's, inherited), row, by, on
    closed     cluster, session, by, verdict (the verifier's), on
    reopened   cluster, session, by, verdict, on
    ruled      cluster, row, addendum, by, on   (CL-314, addendum 792)
    withdrawn  cluster, session, moved_to, rows, by, why, on   (CL-343)
    row_moved  cluster, row, moved_to, session, by, why, on   (CL-388)
    pooled     cluster, ruling, quote, by, why, on   (CL-911)
    unpooled   cluster, ruling, quote, by, why, on   (CL-911)

`pooled` records that HUSSAIN took a cluster out of the hand (F160 / CL-911).
Before it, his word lived only in the free text of a release row, and a
release reads as "free to hand": F19-LOOP-MAIN-REFACTOR, pooled by his "yes"
on 2026-11-19 (ledger note 60393503), was handed again by the dispatcher at
six close submits over the next day. The event is a property of the CLUSTER,
not of an assignment, so it stands whether or not a hand is open and across
every later release; `fold_pooled` reads it, `hand` (the one writer) refuses
a pooled cluster to everyone, and only `unpooled`, which cites his word
again, ends it. Both events name the ruling where his word is on the record
(a ledger addendum or the commit of a dated ledger note) and quote it.

`withdrawn` RETIRES A KEY, never work (CL-343, R-F91-8 provisional). A key
the door issued wrongly, or a cluster renamed, moves its OPEN assignment to a
SUCCESSOR key. Before it, `closed` was the only way out of OPEN, and the
nightly re-verified that close against a cluster that no longer exists,
reopened it every night and named its moved rows orphans. Accountability does
not leave with the key: the event needs a reason and a successor, a withdrawn
key is never handed again, the nightly names any open row of it that the
successor's current assignment does not hold (WITHDRAWN_UNHELD), and the
scoreboard counts the work once, under the successor.

`row_moved` moves ONE row's accountability out of a cluster (CL-388,
R-F91-9 provisional). Before it, a row re-clustered by ruling (CL-384, from
F35 to F111 under addendum 873) stayed in its old assignment's `all_rows`
forever, so the old cluster's check R read it open and the assignment could
never close. The board stays the owner of MEMBERSHIP; the event records
where ACCOUNTABILITY went, the fold takes the row out of the current
assignment's `all_rows` (into `moved_out`), credits it to the successor's
assignment when that one is OPEN (`moved_in`), and nothing is deleted. The
verifier names a board move with no event, and an event the board
contradicts; the nightly names a moved open row its successor does not
hold (MOVED_UNHELD).

`ruled` is the ASSISTANT's record that Hussain ruled a row. It moves no
assignment and is not the owning session's progress. `fold_ruled` reads the
newest one per row, and the nightly names a ruled row that no assignment
holds (`assignment_health`, RULED_UNHELD).

The state is a FOLD of the ledger, never stored. A cluster's newest `handed`
starts an assignment; `closed` and `reopened` move it. A `handed` on a cluster
with an OPEN assignment to another session is REFUSED. Re-handing is a
deliberate act, recorded as `closed` with by=<who> and a reason first.

The assistant's hand-off record is `handoffs.jsonl` beside it. That is one row
per received report, with the five FIX_DRILL sections (2026-10-15) as
non-empty strings; `none` is a statement, not an omission.

Coordination state like the claims ledger. It is never committed (.gitignore),
so a stash or reset can never rewind who owes what. ~~Its loss is a STATED GAP:
there is no snapshot branch yet (R-F91-5, PROVISIONAL).~~ *(Corrected
2026-10-20, prod-49, read against the code: F58 / CL-167 closed that gap. The
ledger is an E-class store (`live_stores.classify`), so the evidence branch
snapshots it at every addendum and weekly (nine captures from 2026-10-17), and
the nightly's append-only monitor watches it from a baseline outside the tree:
truncation, an in-place edit and deletion each read RED. What remains is the
rows written since the newest snapshot: their loss is DETECTED, not
recoverable. Pinned by Q14 in `tests/test_f91_session_accountability.py`.)*

THE SCOREBOARD
===============
`scoreboard` folds the ledger per session:
- handed: assignments ever handed to the session;
- finished: CLOSED and not since reopened;
- half_finished: OPEN and STALLED, or OPEN with its claim released (the nightly
  marks these; this fold reads them from the health record when given);
- reopened: assignments ever reopened by the nightly.

The sitting (`adaptive_apex/alerts/rulings.py`) and the assistant read the
same fold.

DETERMINISM: every date is threaded in; nothing reads a clock.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from adaptive_apex.governance.locked_append import append_line, pair_lock

REPO = Path(__file__).resolve().parents[2]
STORE_REL = os.path.join("data", "governance", "assignments")
LEDGER_NAME = "assignments.jsonl"
HANDOFFS_NAME = "handoffs.jsonl"
EVENTS = ("handed", "row_added", "closed", "reopened", "ruled", "withdrawn", "row_moved", "bound", "unbound",
          "pooled", "unpooled")
#: CL-911: who may write `pooled` and `unpooled`. A pooling is Hussain's word, relayed by the one session he gives
#: it to (addendum 1134), exactly as a batch is (`dispatcher.BATCH_WRITER`); his own terminal (no observed Claude
#: Code session) is allowed.
POOL_WRITER = "amos-assistant"
#: F140 / CL-756 (2026-11-17, session A9): the words every release before this build wrote as its `closed`
#: verdict. A `closed` row carrying them is READ as a release (`is_release`), so no ledger row is rewritten.
#: A release is still written as a `closed` row (now also with `"release": true`) so that code built before
#: CL-756, which the adopted release and the nightly may still run, reads it as ended and pooled, never OPEN.
RELEASE_MARK = "released unverified, deliberately"
#: R-F91-7's closure (addendum 3): a door event on or after this date must
#: carry `logged_by`; an older unstamped row is LEGACY and named as such.
LOGGER_STAMP_FROM = "2026-10-20"
#: FIX_DRILL.md, 2026-10-15 HAND-OFF: the report's five sections, in order.
SECTIONS = ("landed", "rulings", "provisionals", "still_open", "suite")


class AssignmentRefused(Exception):
    """Nothing was written; the message says why."""


def store_dir(root: Optional[os.PathLike] = None) -> Path:
    """The board's folder. With no `root`, the LIVE tree's: from a linked
    worktree that is the main tree's (ARCH-06 §28.F, F119 / CL-428), so every
    agent reads and writes one board, never a copy beside its own tree."""
    if root is not None:
        return Path(root)
    from adaptive_apex.governance import live_root as _LR
    return _LR.live_root(REPO) / STORE_REL


def ledger_path(root=None) -> Path:
    return store_dir(root) / LEDGER_NAME


def handoffs_path(root=None) -> Path:
    return store_dir(root) / HANDOFFS_NAME


def _rows(path: Path) -> List[dict]:
    if not path.exists():
        return []
    from adaptive_apex.governance import jsonl_rows as _jr
    return _jr.rows(path)


@dataclass
class Assignment:
    cluster: str
    session: str
    handed_on: str
    handed_by: str
    rows: List[str]
    number: int                         #: the n-th hand-out of this cluster
    state: str = "OPEN"                 #: OPEN | CLOSED | WITHDRAWN (CL-343)
    added: List[str] = field(default_factory=list)
    closed_on: Optional[str] = None
    reopened: int = 0
    #: CL-756: ended by a RELEASE, not a close: pooled, held by nobody, never reopened onto its releaser.
    #: The state reads CLOSED (every reader of "not OPEN" stays as it was); this says which kind of end.
    released: bool = False
    events: List[dict] = field(default_factory=list)
    close_only: bool = False            #: addendum 7: handed only to close a finished build
    built_by: Optional[str] = None      #: the session that built it (close-only hands)
    built_on: Optional[str] = None      #: that session's hand date
    moved_to: Optional[str] = None      #: CL-343: the successor key of a withdrawn one
    #: CL-388: rows whose accountability a `row_moved` took out ->
    #: {"moved_to", "on", "by"}; a later `row_added` of the row puts it back
    moved_out: Dict[str, dict] = field(default_factory=dict)
    #: CL-388: rows a `row_moved` INTO this cluster credited while this
    #: assignment was OPEN -> {"moved_from", "on", "by"}. The same event, read
    #: twice: no second row is written, so the door event that logged the row
    #: stays the only `row_added` (`handoff_check._row_home` reads its logger)
    moved_in: Dict[str, dict] = field(default_factory=dict)

    @property
    def key(self) -> str:
        return f"{self.cluster}#{self.number}"

    @property
    def all_rows(self) -> List[str]:
        out = dict.fromkeys(list(self.rows) + list(self.added)
                            + [f"CL-{r}" if r.isdigit() else r for r in self.moved_in])
        return [r for r in out if _norm(r) not in self.moved_out]


def is_release(e: dict) -> bool:
    """CL-756: a `closed` row written by a release: `"release": true`, or (every release before CL-756) a
    failing verdict carrying `RELEASE_MARK`."""
    if e.get("event") != "closed":
        return False
    v = e.get("verdict") or {}
    return bool(e.get("release")) or (not v.get("passed") and RELEASE_MARK in (v.get("missing") or []))


def fold(events: Iterable[dict]) -> Dict[str, List[Assignment]]:
    """cluster -> its assignments in ledger order (the last is current)."""
    by: Dict[str, List[Assignment]] = {}
    for e in events:
        ev = e["event"]
        if ev in ("ruled", "bound", "unbound", "pooled", "unpooled"):
            # `ruled` is the assistant's record (`fold_ruled` reads it); `bound`
            # binds a SESSION to a tree, not a cluster (`session_binding` reads it);
            # `pooled` is a property of the CLUSTER, not of a hand (`fold_pooled`)
            continue
        c = e["cluster"]
        hist = by.setdefault(c, [])
        cur = hist[-1] if hist else None
        if ev == "handed":
            hist.append(Assignment(cluster=c, session=e["session"], handed_on=e["on"],
                                   handed_by=e.get("by", ""), rows=list(e.get("rows") or []),
                                   number=len(hist) + 1, events=[e],
                                   close_only=bool(e.get("close_only")),
                                   built_by=e.get("built_by"), built_on=e.get("built_on")))
        elif cur is None:
            continue                     # an event before any hand-out: ignored, named by `orphans`
        elif ev == "row_added":
            if e.get("row") and e["row"] not in cur.added:
                cur.added.append(e["row"])
            cur.moved_out.pop(_norm(e.get("row")), None)   # CL-388: logged back in
            cur.events.append(e)
        elif ev == "row_moved":
            if e.get("row"):
                r = _norm(e["row"])
                if e.get("corrects"):
                    # CL-826: a correction re-points a recorded move, so the WRONG target loses its credit
                    old = (by.get((e.get("corrects") or {}).get("moved_to") or "") or [None])[-1]
                    if old is not None:
                        old.moved_in.pop(r, None)
                cur.moved_out[r] = {"moved_to": e.get("moved_to"), "on": e.get("on"),
                                    "by": e.get("by")}
                cur.moved_in.pop(r, None)
                tgt = (by.get(e.get("moved_to") or "") or [None])[-1]
                if tgt is not None and tgt.state == "OPEN":
                    tgt.moved_in[r] = {"moved_from": c, "on": e.get("on"), "by": e.get("by")}
                    tgt.moved_out.pop(r, None)
            cur.events.append(e)
        elif ev == "closed":
            cur.state, cur.closed_on = "CLOSED", e["on"]
            cur.released = is_release(e)
            cur.events.append(e)
        elif ev == "reopened":
            cur.state, cur.closed_on, cur.released = "OPEN", None, False
            cur.reopened += 1
            cur.events.append(e)
        elif ev == "withdrawn":
            cur.state, cur.moved_to = "WITHDRAWN", e.get("moved_to")
            cur.events.append(e)
    return by


def load(root=None) -> Dict[str, List[Assignment]]:
    return fold(_rows(ledger_path(root)))


def current(cluster: str, root=None, state=None) -> Optional[Assignment]:
    hist = (state if state is not None else load(root)).get(cluster) or []
    return hist[-1] if hist else None


def open_owner(cluster: str, root=None, state=None) -> Optional[str]:
    a = current(cluster, root, state)
    return a.session if a is not None and a.state == "OPEN" else None


def owner_check(cluster: Optional[str], assign_to: Optional[dict], root=None
                ) -> List[tuple]:
    """The door's owner rule, as (code, message) pairs; empty = conforms.
    Lives here, not in the door, so a gate can test it without importing the
    door (HC-39d: nothing under scripts/ imports `log_fault`)."""
    owner = open_owner(cluster, root) if cluster else None
    at = assign_to or {}
    if owner and at:
        return [("OWNER_CONFLICT", f"{cluster} is OPEN to {owner}: the row INHERITS that "
                                   f"session — drop `assign_to` (or close the assignment first)")]
    if not owner and not at:
        return [("OWNER_UNNAMED", f"{cluster} has no OPEN assignment: name the owner with "
                                  f"`\"assign_to\": {{\"session\": ..., \"handed_by\": ...}}` — "
                                  f"no orphan rows (addendum 773)")]
    if at and not (str(at.get("session", "")).strip() and str(at.get("handed_by", "")).strip()):
        return [("OWNER_FIELDS", "`assign_to` needs both `session` and `handed_by`")]
    if at and not owner:
        # F191 / CL-730: the draft says what the write would refuse - a new hand to a busy session
        try:
            busy = busy_hands(str(at["session"]).strip(), root)
        except AssignmentRefused as exc:
            return [("OWNER_BUSY", str(exc))]
        if busy:
            return [("OWNER_BUSY", one_hand_words(str(at["session"]).strip(), busy, cluster or ""))]
    return []


def close_jobs(root=None) -> dict:
    """The close queue, folded (`close_queue.fold`), under `root`'s live tree. An unreadable queue raises
    AssignmentRefused: an unread close cannot free a session (fail closed, as `dispatcher.read_world`)."""
    from adaptive_apex.governance import close_queue as CQ
    try:
        return CQ.fold(CQ.read(CQ.record_path(root)))
    except Exception as exc:          # noqa: BLE001 - named in the refusal
        raise AssignmentRefused(f"the close queue could not be read ({type(exc).__name__}: {exc}): "
                                "whether the session is free is unknown, so nothing is handed (CL-730)")


def busy_hands(session: str, root=None, jobs: Optional[dict] = None, state=None, open_of=None) -> List[tuple]:
    """F191 / CL-730: `dispatcher.busy_hands` over this board: (hand key, why) per OPEN hand of `session`
    still its work. Empty = the session is free for a hand. `open_of`: the rows open now (CL-1046)."""
    from adaptive_apex.governance import dispatcher as DP
    return DP.busy_hands(session, state if state is not None else load(root),
                         jobs if jobs is not None else close_jobs(root), open_of)


def one_hand_words(session: str, busy: List[tuple], cluster: str = "") -> str:
    held = ", ".join(k + why for k, why in busy)
    return (f"ONE HAND PER SESSION (CL-692 / R-CL667-1, CL-730): {session} still holds {held}; "
            f"{('hand ' + cluster + ' to a free session, or ') if cluster else ''}submit that close or "
            f"release that hand first")


def _append(root, row: dict) -> dict:
    p = ledger_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    append_line(str(p), json.dumps(row, sort_keys=True))
    return row


def _stamp(row: dict, logged_by: str = "", logger_session_id: str = "") -> dict:
    """The door's LOGGER stamp (R-F91-7): who ran the door, beside the owner."""
    if logged_by:
        row["logged_by"] = logged_by
    if logger_session_id:
        row["logger_session_id"] = logger_session_id
    return row


def hand(cluster: str, session: str, *, by: str, on: str, rows: Iterable[str],
         root=None, why: str = "", close_only: bool = False,
         logged_by: str = "", logger_session_id: str = "",
         tree: str = "", line: Optional[dict] = None, standing=None,
         jobs: Optional[dict] = None, live_clusters=None, open_of=None) -> dict:
    """Write a `handed` row. Refused while another session holds it OPEN, and
    refused to a session on rung 2 of the sanction ladder (R-LAW-4, ledger
    addendum 943; F121 / CL-448). `standing` is that session's
    `sanction_ladder.Standing`; by default it is read from the refusal record
    under `root`'s live tree.

    ONE HAND PER SESSION (F191 / CL-730; Hussain's rule, one cluster per
    context, CL-692 / R-CL667-1, ledger 1e4cc20b): refused while `session`
    holds any OPEN hand that `dispatcher.busy_hands` reads as still its work,
    i.e. with no close QUEUED, RUNNING or CLOSED. Here, the one writer, so the
    CLI, the fault door and `ruling_record.assign` cannot hand around the
    dispatcher's check. `jobs` is `close_queue.fold`'s; by default the close
    queue under `root`'s live tree is read, under the board's lock. There is
    no override: release the other hand (`release`) or submit its close.
    `open_of` (F160 / CL-1046): the clusters' rows open now (`dispatcher.live_open_of`), so a close whose rows
    folded after the runner's stale snapshot frees its owner; None reads the snapshot, as before.

    `close_only` (addendum 7) marks a hand whose only job is to close a build
    another session finished: the row carries the builder (`built_by`,
    `built_on`) as `builder_of` resolves it when the hand is made, and the
    verifier reads that builder's report and addendum. The stamp is what the
    hand believed then: the verifier re-resolves the builder at the close
    (F144 / CL-583), so a builder who reports after the hand is still found.
    Refused when there is no previous assignment to have built it.

    CL-939: refused when `cluster` is a NEW key whose number another key holds
    (`number_taken`, the door's one check, read here under the board's lock)."""
    if not cluster or not session or not by or not on:
        raise AssignmentRefused("a hand-out names the cluster, the session, who handed it and the date")
    from adaptive_apex.governance import sanction_ladder as LAD
    st = standing if standing is not None else LAD.live_standing(session, on=on, live=root)
    if st is not None and st.hands_refused:
        raise AssignmentRefused(LAD.refusal_words(st, "hand"))
    p = ledger_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    ctext = _issuing_clusters_text(root, live_clusters)
    with pair_lock(str(p)):
        taken = number_taken(_rows(p), cluster, clusters_text=ctext)
        if taken:
            raise AssignmentRefused(f"{cluster}: {taken}")
        cur = current(cluster, root)
        pl = fold_pooled(_rows(p)).get(cluster)
        if pl is not None:               # CL-911: the one writer, so no route hands around his pooling
            raise AssignmentRefused(pooled_words(cluster, pl))
        if cur is not None and cur.state == "WITHDRAWN":
            raise AssignmentRefused(f"{cluster} was withdrawn on "
                                    f"{cur.events[-1].get('on')} and moved to "
                                    f"{cur.moved_to}: hand the successor (CL-343)")
        if cur is not None and cur.state == "OPEN":
            if cur.session == session:
                raise AssignmentRefused(f"{cluster} is already OPEN to {session} "
                                        f"(since {cur.handed_on})")
            raise AssignmentRefused(f"{cluster} is OPEN to {cur.session} (since "
                                    f"{cur.handed_on}); close it first, with a reason")
        busy = busy_hands(session, root, jobs, open_of=open_of)
        if busy:
            raise AssignmentRefused(one_hand_words(session, busy, cluster))
        row = {"event": "handed", "cluster": cluster, "session": session, "by": by,
               "rows": sorted(set(rows), key=_rowkey), "on": on}
        if close_only:
            b = builder_of(cluster, root)
            if b is None:
                raise AssignmentRefused(f"{cluster}: no earlier holder reported a build (a "
                                        f"five-section hand-off on record) - nothing to close")
            row.update(close_only=True, built_by=b[0], built_on=b[1])
        if why:
            row["why"] = why
        # ARCH-06 §28.F(i) and 28.D (v1.7, addendum 932; F119 / CL-428): the
        # hand records the TREE the session works in and the LINE as read at
        # the hand (HEAD, live-ready, the newest promotion attempt)
        if tree:
            row["tree"] = tree
        if line:
            row["line"] = line
        return _append(root, _stamp(row, logged_by, logger_session_id))


def bind(session: str, tree: str, *, by: str, on: str, why: str, role: str = "engineering",
         root=None) -> dict:
    """A `bound` row: `session` is bound to `tree` (ARCH-06 §28.F(i), F119 /
    CL-428) — the one way a session changes tree (`rebind`), and the way a
    ROLE is bound (the assistant to the integration checkout). It moves no
    assignment. Refused without a reason, or for a role
    `session_binding.ROLES` does not name."""
    from adaptive_apex.governance import session_binding as SB
    if not session or not tree or not by or not on or not (why or "").strip():
        raise AssignmentRefused("a binding names the session, the tree, who bound it, the date and why")
    if role not in SB.ROLES:
        raise AssignmentRefused(f"role {role!r} is not one of {SB.ROLES}")
    row = {"event": "bound", "cluster": "", "session": session, "tree": tree, "role": role,
           "by": by, "why": why, "on": on}
    return _append(root, row)


def unbind(session: str, tree: str, *, by: str, on: str, why: str, root=None) -> dict:
    """An `unbound` row: `session` is no longer bound to `tree` — written by
    `governance/worktrees.py` remove, after the tree is gone (F119 / CL-429)."""
    if not session or not tree or not by or not on or not (why or "").strip():
        raise AssignmentRefused("an unbinding names the session, the tree, who, the date and why")
    return _append(root, {"event": "unbound", "cluster": "", "session": session, "tree": tree,
                          "by": by, "why": why, "on": on})


def door_tree(session: str, given: str = "", *, root=None, main_tree=None) -> tuple:
    """(tree, why) the fault door records on the `handed` row it writes for
    `session` (F27 / CL-642; ARCH-06 §28.F(i): "the hand records the TREE the
    session works in").

    * a tree GIVEN in the draft's `assign_to` is resolved to its git toplevel
      and, for an engineering hand, refused if it is the shared tree (CL-580,
      the same rule `tools/assignments.py hand` applies);
    * else the session's own ENGINEERING binding on the board is carried
      onto the hand, so the hand is self-describing — never the assistant's
      governance binding and never a shared-tree migration binding, either of
      which would rebind the session ENGINEERING to the shared tree;
    * else no tree, said in `why` — a fault for a cluster held for Hussain
      must stay loggable, and a binding is never invented.

    It never UNbinds: `session_binding.bindings` already keeps a binding
    across a hand with no tree. That was CL-642's routing finding: the
    sessions that read "bound to no tree" had read their session-start
    snapshot, taken before either their binding or the door's hand existed."""
    from adaptive_apex.governance import live_root as _LR
    from adaptive_apex.governance import session_binding as SB
    if given:
        top, _ = SB.where(given)
        if top is None:
            raise AssignmentRefused(f"{given} is not inside a git working tree")
        if SB.is_shared_tree(top):
            raise AssignmentRefused(
                f"{top} is the shared tree: a new hand binds the session's own worktree "
                "(28.F(v), CL-580). Make one with `py -3.14 tools/worktree.py add`, then name it")
        return top, "given in the draft"
    main = main_tree if main_tree is not None else _LR.live_root(REPO)
    b = SB.bindings(_rows(ledger_path(root)), main).get(session)
    if b is not None and b.tree and b.role == SB.ENGINEERING and b.source != "migration" \
            and not SB.is_shared_tree(b.tree):
        return b.tree, f"carried from {session}'s {b.source} binding of {b.on}"
    return "", (f"NOT RECORDED: {session} has no engineering worktree binding on the board; "
                "bind it (`tools/assignments.py rebind`) before it lands")


def builder_of(cluster: str, root=None) -> Optional[tuple]:
    """Addendum 8: (session, hand date) of the NEWEST earlier assignment whose
    own session reported the build - a five-section record for the cluster
    on/after that hand - or the `built_by` a close-only hand already carries.
    A hand that reported nothing (a plain re-hand later released) is skipped."""
    return builder_from(load(root).get(cluster) or [], handoffs(root), cluster)


def reports_hand(r: dict, a) -> bool:
    """Whether hand-off record `r` reports the build of assignment `a`.

    A record that names its hand (`for_hand`, F144 / CL-583) reports exactly
    that hand. One that does not is read by addendum 8's rule: same session,
    recorded on or after the hand date. That rule cannot tell two hands of
    one session apart when the record post-dates both, which is why a record
    may name its hand; the rule is unchanged where it does not."""
    if r.get("session") != a.session:
        return False
    named = r.get("for_hand")
    if named:
        return str(named) == a.handed_on
    return str(r.get("on", "")) >= a.handed_on


def builder_from(assigns, records, cluster: str) -> Optional[tuple]:
    """F144 / CL-583: addendum 8's builder over an explicit board history.

    The NEWEST non-close-only assignment in `assigns` whose own session has a
    five-section record reporting it. A close-only hand is never the builder,
    even when its session reported (that is the closer's report), and its
    carried `built_by` no longer ends the walk: the carry was computed when it
    was made, so a builder who reported AFTER it (the 2026-11-09 F10 shape,
    codex-f10-20261106 under section 28.F) was unreachable. The newest carry
    is the fallback only, so no history that resolved before resolves to
    nothing now."""
    recs = [r for r in records if r.get("cluster") == cluster
            and all(str((r.get("sections") or {}).get(s, "")).strip() for s in SECTIONS)]
    carried = None
    for a in reversed(list(assigns)):
        if a.close_only:
            if carried is None and a.built_by:
                carried = (a.built_by, a.built_on)
            continue
        if any(reports_hand(r, a) for r in recs):
            return a.session, a.handed_on
    return carried


def add_row(cluster: str, row_id: str, *, by: str, on: str, root=None,
            logged_by: str = "", logger_session_id: str = "") -> dict:
    """A row logged into a cluster with an OPEN assignment INHERITS its session."""
    p = ledger_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    with pair_lock(str(p)):
        owner = open_owner(cluster, root)
        if owner is None:
            raise AssignmentRefused(f"{cluster} has no OPEN assignment: name an owner")
        return _append(root, _stamp({"event": "row_added", "cluster": cluster,
                                     "session": owner, "row": row_id, "by": by, "on": on},
                                    logged_by, logger_session_id))


def close(cluster: str, *, by: str, on: str, verdict: dict, root=None,
          why: str = "") -> dict:
    """`closed`, written only on a PASSING verdict — or, with `why`, as the
    deliberate act of re-handing (the verdict then says it was not verified)."""
    if not verdict.get("passed") and not why:
        raise AssignmentRefused("close refused: the verifier did not pass — "
                                + "; ".join(verdict.get("missing") or ["no verdict"]))
    p = ledger_path(root)
    with pair_lock(str(p)):
        cur = current(cluster, root)
        if cur is None or cur.state != "OPEN":
            raise AssignmentRefused(f"{cluster} has no OPEN assignment to close")
        row = {"event": "closed", "cluster": cluster, "session": cur.session, "by": by,
               "on": on, "verdict": _brief(verdict)}
        if why:
            row["why"] = why
        return _append(root, row)


def number_taken(events: Iterable[dict], key: str, *, clusters_text: Optional[str] = None,
                 retiring: Optional[str] = None) -> Optional[str]:
    """F27 / CL-939: why ISSUING `key` would give its cluster number a second key, or None.

    CL-657 made the cluster numbers one space, checked at the fault door only; a row move, a move
    correction, a withdrawal and a hand issue keys too (measured 2026-11-20: three of the board's five
    shared numbers were made by `row_moved`, research/R-CL939-move-number-space.md). A key already on the
    board (any event naming it) or in `clusters_text` (the live tree's `tools/fold_clusters.py`) is ISSUED
    and passes, so keys that already share a number stay workable; a key not of the form F<n>-<NAME> is not
    a numbered key and passes. `retiring` is a key the act retires (a withdrawal's source), whose number
    may pass to its successor. The readers are the door's own, shared through `cluster_numbers` (the board
    may not import the door, HC-39d)."""
    from adaptive_apex.governance import cluster_numbers as FI
    n = FI.cluster_number(key)
    if n is None:
        return None
    issued = set()
    for e in events:
        for v in e.values():
            if isinstance(v, str) and FI.cluster_number(v) is not None:
                issued.add(v)
    if clusters_text:
        try:
            issued |= {k for k in FI.cluster_keys(clusters_text) if FI.cluster_number(k) is not None}
        except Exception:                          # noqa: BLE001 - the board half still runs (LIMIT, the note)
            pass
    if key in issued:
        return None
    holders = sorted(k for k in issued if FI.cluster_number(k) == n and k not in (key, retiring))
    if not holders:
        return None
    nxt = FI.next_cluster_number(sorted(issued))
    return (f"F{n} is taken by {', '.join(holders)}: a cluster number is issued once (CL-657, CL-939); "
            f"name the new key F{nxt}-<NAME>, the next free number")


def _issuing_clusters_text(root=None, live_clusters=None) -> Optional[str]:
    """CL-939: the cluster table the number check reads - `live_clusters` when given, else the LIVE tree's
    `tools/fold_clusters.py` for the live board (root None); a planted board (a `root`) reads none, so a
    test stays hermetic. Unreadable reads as None (the board half of the check still runs)."""
    path = live_clusters
    if path is None and root is None:
        from adaptive_apex.governance import live_root as _LR
        path = _LR.live_root(REPO) / "tools" / "fold_clusters.py"
    if path is None:
        return None
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError:
        return None


def withdraw(cluster: str, *, moved_to: str, by: str, on: str, why: str,
             root=None, live_clusters=None) -> dict:
    """`withdrawn` (CL-343): retire a KEY, moving its OPEN assignment to the
    successor `moved_to`. Refused without a reason, without a successor, onto
    itself, or with nothing OPEN. The event carries the rows it moves; the
    successor is handed as usual, and the nightly names any open row of the
    old key that the successor does not hold. CL-939: refused when `moved_to`
    is a NEW key whose number another key holds (the withdrawn key's own
    number may pass to its successor)."""
    if not str(why).strip() or not str(moved_to).strip() or not by or not on:
        raise AssignmentRefused("a withdrawal names the successor key, who withdrew it, "
                                "the date and a reason")
    if moved_to == cluster:
        raise AssignmentRefused(f"{cluster} cannot be withdrawn onto itself")
    p = ledger_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    ctext = _issuing_clusters_text(root, live_clusters)
    with pair_lock(str(p)):
        taken = number_taken(_rows(p), moved_to, clusters_text=ctext, retiring=cluster)
        if taken:
            raise AssignmentRefused(f"{moved_to}: {taken}")
        cur = current(cluster, root)
        if cur is None or cur.state != "OPEN":
            raise AssignmentRefused(f"{cluster} has no OPEN assignment to withdraw")
        return _append(root, {"event": "withdrawn", "cluster": cluster,
                              "session": cur.session, "moved_to": moved_to,
                              "rows": sorted(set(cur.all_rows), key=_rowkey),
                              "by": by, "on": on, "why": why})


def move_row(cluster: str, row: str, *, moved_to: str, by: str, on: str, why: str,
             root=None, board_rows: Optional[Iterable[str]] = None, live_clusters=None) -> dict:
    """`row_moved` (CL-388): move ONE row's accountability out of `cluster`'s
    current assignment to `moved_to`. Refused without a reason, a successor,
    who moved it or the date; onto itself; when the source has no assignment
    or a WITHDRAWN one (withdraw moves the whole key); when the current
    assignment does not hold the row; and, when `board_rows` (the successor's
    rows on the board) is given, when the board does not place the row
    there - the board owns membership, so a move it does not show is refused.
    The successor is handed as usual; the nightly names a moved open row it
    does not hold (MOVED_UNHELD). CL-939: refused when `moved_to` is a NEW key
    whose number another key holds (`number_taken`)."""
    if not (str(why).strip() and str(moved_to).strip() and str(row).strip() and by and on):
        raise AssignmentRefused("a row move names the row, the successor cluster, who moved "
                                "it, the date and a reason")
    if moved_to == cluster:
        raise AssignmentRefused(f"{row} cannot be moved from {cluster} onto itself")
    if board_rows is not None and _norm(row) not in {_norm(r) for r in board_rows}:
        raise AssignmentRefused(f"the board does not place {row} in {moved_to}: move it on the "
                                f"board (the ruling's own route) first - the board owns membership")
    p = ledger_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    ctext = _issuing_clusters_text(root, live_clusters)
    with pair_lock(str(p)):
        taken = number_taken(_rows(p), moved_to, clusters_text=ctext)
        if taken:
            raise AssignmentRefused(f"{moved_to}: {taken}")
        cur = current(cluster, root)
        if cur is None:
            raise AssignmentRefused(f"{cluster} has no assignment to move {row} out of")
        if cur.state == "WITHDRAWN":
            raise AssignmentRefused(f"{cluster} was withdrawn to {cur.moved_to}: its rows moved "
                                    f"with the key (CL-343)")
        if _norm(row) not in {_norm(r) for r in cur.all_rows}:
            raise AssignmentRefused(f"{cluster}'s current assignment ({cur.key}) does not hold "
                                    f"{row}: nothing to move")
        return _append(root, {"event": "row_moved", "cluster": cluster, "row": row,
                              "moved_to": moved_to, "session": cur.session, "by": by,
                              "on": on, "why": why})


def correct_move(cluster: str, row: str, *, recorded_to: str, moved_to: str, by: str, on: str, why: str,
                 root=None, board_rows: Optional[Iterable[str]] = None, live_clusters=None) -> dict:
    """CL-826: re-point a RECORDED row move (`row_moved`) whose successor was wrong or collided.
    `move_row` refuses a row already moved out, so before this the only route was a raw `_append`
    (addendum 1294): no holds-check and no record that it was a correction.

    Refused without a reason, who corrects it or the date; unless `cluster`'s current assignment records
    `row` as moved out TO `recorded_to` (the caller must name what the board says now, so a correction
    from a stale belief is refused); onto the recorded target again; back onto `cluster` itself (that is
    `add_row`, the row logged back in); and, when `board_rows` is given, when the board does not place the
    row in `moved_to`. Written as a `row_moved` carrying `corrects` (the move it replaces), so the record
    says it was a correction; the fold drops the wrong target's credit."""
    if not (str(why).strip() and str(moved_to).strip() and str(recorded_to).strip() and str(row).strip()
            and by and on):
        raise AssignmentRefused("a move correction names the row, the target recorded now, the corrected "
                                "target, who corrects it, the date and a reason")
    if moved_to == cluster:
        raise AssignmentRefused(f"{row} back onto {cluster} is not a correction: log it back in "
                                f"(add_row)")
    if moved_to == recorded_to:
        raise AssignmentRefused(f"{row} is already recorded as moved to {moved_to}: nothing to correct")
    if board_rows is not None and _norm(row) not in {_norm(r) for r in board_rows}:
        raise AssignmentRefused(f"the board does not place {row} in {moved_to}: move it on the board "
                                f"first - the board owns membership")
    p = ledger_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    ctext = _issuing_clusters_text(root, live_clusters)
    with pair_lock(str(p)):
        taken = number_taken(_rows(p), moved_to, clusters_text=ctext)      # CL-939
        if taken:
            raise AssignmentRefused(f"{moved_to}: {taken}")
        cur = current(cluster, root)
        if cur is None:
            raise AssignmentRefused(f"{cluster} has no assignment")
        rec = cur.moved_out.get(_norm(row))
        if rec is None:
            raise AssignmentRefused(f"{cluster}'s current assignment ({cur.key}) records no move of {row}: "
                                    f"use `move` for a first move")
        if rec.get("moved_to") != recorded_to:
            raise AssignmentRefused(f"{row} is recorded as moved to {rec.get('moved_to')}, not "
                                    f"{recorded_to}: read the board before correcting it")
        return _append(root, {"event": "row_moved", "cluster": cluster, "row": row,
                              "moved_to": moved_to, "session": cur.session, "by": by,
                              "on": on, "why": why,
                              "corrects": {"moved_to": recorded_to, "on": rec.get("on"),
                                           "by": rec.get("by")}})


def release(cluster: str, *, by: str, on: str, why: str, root=None,
            waits_on: Optional[Sequence[str]] = None, open_rows: Optional[Sequence[str]] = None) -> dict:
    """F140 / CL-756: end the OPEN hand WITHOUT closing it. The cluster returns to the pool, held by nobody,
    for the dispatcher to offer and the nightly to name ORPHAN while rows are open; it is never reopened onto
    the releaser, because nothing was claimed finished. `close` stays the act that claims a verified finish.

    F160 / CL-1035: `waits_on` PARKS the release: what every open row waits on, each in a form the pick can
    check (`wait_refusal`), with `open_rows`, the cluster's open rows at this moment. The dispatcher then does not
    hand the cluster again until the record moves (`parked_reading`). Without it the release is as before."""
    if not why:
        raise AssignmentRefused("release refused: say why the hand is given back")
    parked = None
    if waits_on is not None:
        waits = [str(w).strip() for w in waits_on]
        bad = [w for w in waits if wait_refusal(w)] or ([] if waits else ["(none)"])
        if bad:
            raise AssignmentRefused("release refused: a park names each wait as R-CLn-k (a ruling), CL-n (a row), "
                                    "a cluster key (F<n>-NAME) or 'act: <what he does>'; got "
                                    + ", ".join(repr(b) for b in bad) + " (CL-1035)")
        # ~~`if not open_rows:`~~ (struck 2026-12-11, F160 / CL-1448, session A5): an EMPTY reading is a reading.
        # A cluster whose rows are all built and fold-noted owes only its close; when that close waits on his act
        # it must park too, or the pick hands it straight back (F330 to A14). Rows never read stay refused.
        if open_rows is None:
            raise AssignmentRefused("release refused: a park records the cluster's open rows at the release, so "
                                    "a row joining or folding lifts it (CL-1035); an empty reading is recorded as "
                                    "empty, for a cluster that owes only its close (CL-1448)")
        parked = {"waits_on": waits, "rows": sorted(str(r) for r in open_rows)}
    p = ledger_path(root)
    with pair_lock(str(p)):
        cur = current(cluster, root)
        if cur is None or cur.state != "OPEN":
            raise AssignmentRefused(f"{cluster} has no OPEN assignment to release")
        row = {"event": "closed", "release": True, "cluster": cluster, "session": cur.session,
               "by": by, "on": on, "why": why,
               "verdict": {"passed": False, "missing": [RELEASE_MARK]}}
        if parked is not None:
            row["parked"] = parked
        return _append(root, row)


# --------------------------------------------------------------------------
# F160 / CL-1035: a release PARKED on what it waits for
# --------------------------------------------------------------------------

_WAIT_FORMS = (r"R-CL(\d+)-\d+", r"CL-(\d+)", r"F\d+-[A-Z0-9][A-Z0-9-]*", r"act:\s*\S.*")


def wait_refusal(w: str) -> Optional[str]:
    """Pure (CL-1035). Why `w` is not a wait the pick can check, or None. Free text is refused: the fault was a
    release whose reason lived in a sentence no reader parses (as CL-911's was a ruling in a sentence)."""
    import re
    if any(re.fullmatch(f, str(w or "").strip()) for f in _WAIT_FORMS):
        return None
    return f"{w!r} is not R-CLn-k, CL-n, a cluster key or 'act: TEXT'"


def _wait_row(w: str) -> Optional[str]:
    import re
    m = re.fullmatch(r"R-CL(\d+)-\d+|CL-(\d+)", w)
    return f"CL-{int(m.group(1) or m.group(2))}" if m else None


def fold_parked(events: Iterable[dict]) -> Dict[str, Tuple[int, dict]]:
    """Pure (CL-1035). cluster -> (index, its parked release row) for every cluster whose LAST board event is a
    parked release. Any later event on the cluster (a hand, a row added or moved, a `ruled`, a pooling, a plain
    release) ends the park: the pick then reads the cluster afresh, as it does today."""
    out: Dict[str, Tuple[int, dict]] = {}
    for i, e in enumerate(events):
        k = e.get("cluster")
        if not k:
            continue
        if e.get("event") == "closed" and e.get("release") and e.get("parked"):
            out[k] = (i, e)
        else:
            out.pop(k, None)
    return out


def parked_reading(events: Sequence[dict], *, open_of, finished: Iterable[str],
                   open_now: Optional[Iterable[str]]) -> Dict[str, str]:
    """Pure (CL-1035). cluster -> the words the pick prints, for each park that STANDS: the cluster's open rows
    (`open_of(key)`, a set or None) are the rows recorded at the release; no named row (`CL-n`, or a ruling's
    `R-CLn-k`) has closed (`open_now`, the register's open rows) or been recorded `ruled` on the board since,
    on any cluster; and no named cluster is `finished`. Any of those is the record moving, and the cluster is
    read afresh. An unreadable register (`open_of` None, or `open_now` None) stands no park: the pick is then
    today's, never a cluster parked on a reading nobody made. `act: TEXT` waits lift only by the record moving."""
    finished = set(finished)
    open_now = None if open_now is None else set(open_now)
    out: Dict[str, str] = {}
    for k, (i, e) in fold_parked(events).items():
        pk = e.get("parked") or {}
        rows = open_of(k)
        if rows is None or open_now is None or set(rows) != set(pk.get("rows") or []):
            continue
        ruled_since = {str(x.get("row")) for x in events[i + 1:] if x.get("event") == "ruled"}
        met = []
        for w in pk.get("waits_on") or []:
            r = _wait_row(w)
            if r is not None and (r not in open_now or r in ruled_since):
                met.append(w)
            elif r is None and not w.startswith("act:") and w in finished:
                met.append(w)
        if met:
            continue
        out[k] = (f"PARKED at its release ({e.get('by')}, {e.get('on')}): every open row waits on "
                  f"{', '.join(pk.get('waits_on') or [])}; handed again when the record moves (CL-1035)")
    return out


# --------------------------------------------------------------------------
# CL-911: a cluster POOLED by ruling
# --------------------------------------------------------------------------

def fold_pooled(events: Iterable[dict]) -> Dict[str, dict]:
    """Pure (CL-911). cluster -> its STANDING `pooled` event: the newest one no later `unpooled` ended. A
    release, a close and a hand do not end it; only `unpooled` does."""
    out: Dict[str, dict] = {}
    for e in events:
        if e.get("event") == "pooled" and e.get("cluster"):
            out[e["cluster"]] = e
        elif e.get("event") == "unpooled":
            out.pop(e.get("cluster"), None)
    return out


def load_pooled(root=None) -> Dict[str, dict]:
    return fold_pooled(_rows(ledger_path(root)))


def pooled_words(cluster: str, e: dict) -> str:
    """The one sentence every reader of a pooling prints (the hand's refusal, the pick's skip, `status`)."""
    return (f"{cluster} is POOLED by Hussain's ruling ({e.get('ruling')}, {e.get('on')}: \"{e.get('quote')}\"): "
            f"handed to nobody until {POOL_WRITER} records `unpool` with his word (CL-911)")


def ruling_ref(text) -> Optional[str]:
    """Pure (CL-911). The canonical form of where his word is on the record, or None: `addendum N`, or the
    commit of a dated ledger note (7 to 40 hex digits). Free text is refused: the whole fault was a ruling that
    lived in a sentence."""
    import re
    t = str(text or "").strip()
    m = re.fullmatch(r"(?i)addendum\s+(\d+)", t)
    if m:
        return f"addendum {int(m.group(1))}"
    if re.fullmatch(r"[0-9a-fA-F]{7,40}", t):
        return t.lower()
    return None


def pool_refusal(*, cluster: str, ruling, quote: str, by: str, on: str, why: str, actor: Optional[str],
                 known: Optional[Iterable[str]], standing: Optional[dict], want: str) -> Optional[str]:
    """Pure (CL-911): why a `pooled` (`want="pooled"`) or `unpooled` row may not be written, or None. `actor`
    is the OBSERVED Claude Code session running the act (None from Hussain's own terminal); `known` the board's
    cluster keys (None: not checked); `standing` the cluster's standing `pooled` event or None."""
    if actor is not None and actor != POOL_WRITER:
        return (f"a pooling is recorded by {POOL_WRITER} alone, on Hussain's word (CL-911); this act runs in "
                f"the session named {actor!r}: send it the ruling")
    if not (str(cluster).strip() and by and on and str(why).strip()):
        return "a pooling names the cluster, who records it, the date and a reason"
    if ruling_ref(ruling) is None:
        return ("--ruling names where his word is on the record: `addendum N`, or the commit of the dated "
                f"ledger note; got {ruling!r}")
    if not str(quote or "").strip():
        return "--quote carries Hussain's word VERBATIM"
    if known is not None and cluster not in set(known):
        return f"no cluster {cluster!r} on the board (tools/fold_clusters.py)"
    if want == "pooled" and standing is not None:
        return (f"{cluster} is already POOLED ({standing.get('ruling')}, {standing.get('on')}): "
                "nothing to record")
    if want == "unpooled" and standing is None:
        return f"{cluster} is not pooled: nothing to end"
    return None


def _pool_event(want: str, cluster: str, *, ruling, quote: str, by: str, on: str, why: str,
                actor: Optional[str], known: Optional[Iterable[str]], root=None) -> dict:
    p = ledger_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    with pair_lock(str(p)):
        why_not = pool_refusal(cluster=cluster, ruling=ruling, quote=quote, by=by, on=on, why=why,
                               actor=actor, known=known, standing=fold_pooled(_rows(p)).get(cluster),
                               want=want)
        if why_not:
            raise AssignmentRefused(why_not)
        return _append(root, {"event": want, "cluster": cluster, "ruling": ruling_ref(ruling),
                              "quote": str(quote).strip(), "by": by, "on": on, "why": why})


def pool(cluster: str, *, ruling, quote: str, by: str, on: str, why: str, actor: Optional[str],
         known: Optional[Iterable[str]] = None, root=None) -> dict:
    """`pooled` (CL-911): record that Hussain took `cluster` out of the hand. It does NOT end an open hand:
    `release` does, and may come after, so there is no moment at which the cluster is free and unpooled."""
    return _pool_event("pooled", cluster, ruling=ruling, quote=quote, by=by, on=on, why=why, actor=actor,
                       known=known, root=root)


def unpool(cluster: str, *, ruling, quote: str, by: str, on: str, why: str, actor: Optional[str],
           known: Optional[Iterable[str]] = None, root=None) -> dict:
    """`unpooled` (CL-911): his word that the cluster may be handed again. It hands nothing."""
    return _pool_event("unpooled", cluster, ruling=ruling, quote=quote, by=by, on=on, why=why, actor=actor,
                       known=known, root=root)


def reopen(cluster: str, *, by: str, on: str, verdict: dict, root=None) -> dict:
    p = ledger_path(root)
    with pair_lock(str(p)):
        cur = current(cluster, root)
        if cur is None or cur.state != "CLOSED":
            raise AssignmentRefused(f"{cluster} is not CLOSED")
        if cur.released:            # CL-756: the ruled reopen is for a CLOSE that no longer verifies
            raise AssignmentRefused(f"{cluster} was RELEASED, not closed: it is pooled, never reopened "
                                    "onto its releaser (CL-756)")
        return _append(root, {"event": "reopened", "cluster": cluster,
                              "session": cur.session, "by": by, "on": on,
                              "verdict": _brief(verdict)})


def record_ruled(cluster: str, row: str, *, addendum, by: str, on: str, root=None) -> dict:
    """`ruled` (CL-314, addendum 792): the assistant records that a row was
    RULED. Every field is required, and the same (row, addendum) twice is
    refused."""
    ad = str(addendum).strip()
    if not (str(cluster).strip() and str(row).strip() and ad.isdigit() and by and on):
        raise AssignmentRefused("a ruling names the cluster, the row, the addendum number, "
                                "who records it and the date")
    p = ledger_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    with pair_lock(str(p)):
        for e in _rows(p):
            if (e.get("event") == "ruled" and _norm(e.get("row")) == _norm(row)
                    and str(e.get("addendum")) == ad):
                raise AssignmentRefused(f"{row}'s ruling in addendum {ad} is already recorded "
                                        f"(on {e.get('on')})")
        return _append(root, {"event": "ruled", "cluster": cluster, "row": row,
                              "addendum": ad, "by": by, "on": on})


def fold_ruled(events: Iterable[dict]) -> Dict[str, dict]:
    """The fold field: row (normalised: '314' for CL-314) -> its NEWEST `ruled` event."""
    out: Dict[str, dict] = {}
    for e in events:
        if e.get("event") == "ruled":
            out[_norm(e.get("row"))] = e
    return out


def load_ruled(root=None) -> Dict[str, dict]:
    return fold_ruled(_rows(ledger_path(root)))


def _norm(r) -> str:
    return str(r or "").strip().replace("CL-", "")


def _brief(verdict: dict) -> dict:
    out = {"passed": bool(verdict.get("passed")),
           "missing": list(verdict.get("missing") or []),
           "head": verdict.get("head")}
    if verdict.get("excused"):
        out["excused"] = dict(verdict["excused"])      # node id -> {row, cluster} (R-F91-7)
    if verdict.get("reds"):
        out["reds"] = dict(verdict["reds"])            # node id -> where it was red (CL-337)
    return out


def _rowkey(r: str):
    s = str(r).replace("CL-", "")
    return (0, int(s)) if s.isdigit() else (1, s)


# --------------------------------------------------------------- hand-offs
def _board_keys() -> set:
    """The cluster keys on the board, `tools/fold_clusters.py`'s `CLUSTERS`.
    Empty where the board cannot be read, so the ledger's own keys still
    decide.

    ~~read through `handoff_check.cluster_table`~~ *(struck 2026-10-29, the
    same day: that import put `handoff_check` and, behind it, the release
    machinery and the gate scripts into the import closure of every standing
    loop that imports this module, and the F98 store-write census read 31
    in-place writers there; prod-07's bisect.)* The board is now loaded by
    path, as `handoff_check._tools_module` loads it and under the same module
    name, so both read one module object and agree on what a key is; the
    board module imports only the standard library at load."""
    try:
        import importlib.util
        import sys
        name = "_hc_fold_clusters"
        mod = sys.modules.get(name)
        if mod is None:
            spec = importlib.util.spec_from_file_location(name, REPO / "tools" / "fold_clusters.py")
            mod = importlib.util.module_from_spec(spec)
            if str(REPO) not in sys.path:
                sys.path.insert(0, str(REPO))
            sys.modules[name] = mod          # before exec: its dataclasses look themselves up
            try:
                spec.loader.exec_module(mod)
            except BaseException:
                sys.modules.pop(name, None)
                raise
        return {c.key for c in mod.CLUSTERS}
    except Exception:                                   # noqa: BLE001
        return set()


def nearest_keys(key: str, known: Iterable[str]) -> List[str]:
    """The full keys a short or mistyped key most likely means (CL-452): the
    key with an assignment's `#n` taken off, when that is known; else every
    known key that starts with it and a hyphen (`F75` -> `F75-WEEKLY-...`);
    else the closest spellings by `difflib` (at most three)."""
    known = sorted(set(known))
    base = str(key).split("#", 1)[0].strip()
    if base != key and base in known:
        return [base]
    pre = [k for k in known if k.startswith(base + "-")]
    if pre:
        return pre
    import difflib
    return difflib.get_close_matches(base, known, n=3, cutoff=0.6)


def handoff_key_check(cluster: str, *, known: Iterable[str]) -> Optional[str]:
    """None where `cluster` is a key the close can find a report under, else
    the refusal's words, naming the nearest full key(s).

    CL-452 (F91, 2026-10-29). Check H of the hand-off close
    (`handoff_check.check_handoff`) matches the report's cluster EXACTLY, so a
    report recorded under `F75`, `F02` or an assignment's `KEY#2` is never
    found: on 2026-10-28 F75's close read H FAIL with its report on file."""
    if cluster in set(known):
        return None
    near = nearest_keys(cluster, known)
    return (f"{cluster!r} is not a cluster on the board nor a key in the assignment "
            f"ledger, so the hand-off close (check H, which matches the key exactly) "
            f"would never find this report; "
            + (f"the full key is {near[0]}" if len(near) == 1
               else f"did you mean one of {', '.join(near)}" if near
               else "record it under the cluster's full key")
            + " (CL-452)")


def handoff_digest(row: dict) -> str:
    """F272 / CL-1438: a hand-off record's name, the first 12 hex digits of the sha256 of the record exactly as the
    store writes it (`json.dumps(row, sort_keys=True)`). A correction names the record it replaces by this."""
    import hashlib
    return hashlib.sha256(json.dumps(row, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def uncorrected_handoffs(records: Iterable[dict]) -> List[dict]:
    """F272 / CL-1438: the hand-off records no LATER record of the same cluster and session names in `corrects`.

    The store is append-only and a session files one report per landing, so the reports of one hand ADD to each
    other: a later "none" is not a retraction of an earlier id, and reading only the newest record would drop a
    self-resolved reading still in force (measured 2026-12-11 on the live store: F160, F257, F147 and others carry an
    id in an early record and "none" after it). A record is taken back only by name, as `correct_move` takes back a
    move (CL-826): order is kept, the corrected record stays in the store for anyone reading the history."""
    rows = list(records)
    gone = set()
    for i, r in enumerate(rows):
        c = r.get("corrects")
        if not c:
            continue
        for j in range(i):
            p = rows[j]
            if (p.get("cluster") == r.get("cluster") and p.get("session") == r.get("session")
                    and handoff_digest(p) == c):
                gone.add(j)
    return [r for k, r in enumerate(rows) if k not in gone]


def record_handoff(cluster: str, session: str, *, on: str, sections: Dict[str, str],
                   by: str, tests: Iterable[str] = (), root=None,
                   board: Optional[Iterable[str]] = None,
                   for_hand: Optional[str] = None, corrects: Optional[str] = None) -> dict:
    """The assistant's record that it RECEIVED the five-section report.

    *(2026-10-29, CL-452.)* The key must be a cluster on the board or a key
    in this ledger, else nothing is written and the refusal names the nearest
    full key. `board` is the board's keys; by default the live board's.

    *(F144 / CL-583.)* `for_hand` names the hand date of the reporting
    session's own ordinary hand of this cluster that the report covers; it is
    refused unless that hand exists. Optional: without it the record is read
    by addendum 8's on-or-after rule, as every record before it is.

    *(F272 / CL-1438.)* `corrects` names, by `handoff_digest`, an earlier
    record of the same cluster and session that this one REPLACES; the close
    then reads this record in its place (`uncorrected_handoffs`). Refused
    unless that record exists. Without it the record adds to the earlier ones."""
    missing = [s for s in SECTIONS if not str(sections.get(s, "")).strip()]
    if missing:
        raise AssignmentRefused(f"the report lacks section(s) {missing}: each says "
                                f"'none' when empty (FIX_DRILL.md 2026-10-15)")
    known = set(load(root)) | set(board if board is not None else _board_keys())
    why = handoff_key_check(cluster, known=known)
    if why:
        raise AssignmentRefused(why)
    if for_hand:
        mine = [a.handed_on for a in load(root).get(cluster) or []
                if a.session == session and not a.close_only]
        if for_hand not in mine:
            raise AssignmentRefused(f"{session} holds no ordinary hand of {cluster} dated "
                                    f"{for_hand}; its hands: {mine or 'none'}")
    if corrects:
        prior = [r for r in uncorrected_handoffs(handoffs(root))
                 if r.get("cluster") == cluster and r.get("session") == session]
        if corrects not in {handoff_digest(r) for r in prior}:
            raise AssignmentRefused(
                f"no standing hand-off record of {cluster} from {session} is named {corrects}; its records: "
                + (", ".join(f"{handoff_digest(r)} ({r.get('on')})" for r in prior) or "none"))
    p = handoffs_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    row = {"cluster": cluster, "session": session, "on": on, "by": by,
           "sections": {s: str(sections[s]) for s in SECTIONS},
           "tests": sorted(set(tests))}
    if for_hand:
        row["for_hand"] = for_hand
    if corrects:
        row["corrects"] = corrects
    append_line(str(p), json.dumps(row, sort_keys=True))
    return row


def handoffs(root=None) -> List[dict]:
    return _rows(handoffs_path(root))


def orphan_handoffs(root=None, board: Optional[Iterable[str]] = None) -> List[dict]:
    """Every recorded report whose key the close can never find (CL-452), each
    with the nearest full key(s): the reports written before the refusal
    existed. The record is append-only, so an orphan is re-recorded under its
    full key, never edited."""
    known = set(load(root)) | set(board if board is not None else _board_keys())
    return [{"cluster": r.get("cluster"), "session": r.get("session"), "on": r.get("on"),
             "nearest": nearest_keys(str(r.get("cluster")), known)}
            for r in handoffs(root) if r.get("cluster") not in known]


# -------------------------------------------------------------- scoreboard
def scoreboard(state: Dict[str, List[Assignment]],
               half_finished: Iterable[str] = (), standings=None) -> Dict[str, Dict[str, int]]:
    """Per session: handed / finished / half_finished / reopened, and — when
    `standings` (session -> `sanction_ladder.Standing`) is given — refusals and
    rung, read from the refusal record (R-LAW-4, addendum 943; F121 / CL-448).

    `half_finished` is the cluster keys the nightly read as STALL or
    RELEASED_OPEN; an OPEN assignment not among them is in progress."""
    half = set(half_finished)
    out: Dict[str, Dict[str, int]] = {}
    for cluster, hist in state.items():
        for a in hist:
            if a.state == "WITHDRAWN":
                continue                 # CL-343: the work is counted once, under the successor
            s = out.setdefault(a.session, {"handed": 0, "finished": 0, "in_progress": 0,
                                           "half_finished": 0, "reopened": 0})
            s["handed"] += 1
            s["reopened"] += a.reopened
            if a.state == "CLOSED" and not a.released:     # CL-756: a release is not a finish
                s["finished"] += 1
            elif a is hist[-1] and cluster in half:
                s["half_finished"] += 1
            elif a is hist[-1]:
                s["in_progress"] += 1
    if standings is not None:
        for name in set(out) | set(standings):
            row = out.setdefault(name, {"handed": 0, "finished": 0, "in_progress": 0,
                                        "half_finished": 0, "reopened": 0})
            st = standings.get(name)
            row["refusals"] = st.refusals if st is not None else 0
            row["rung"] = st.rung if st is not None else -1
    return dict(sorted(out.items()))


def render_scoreboard(board: Dict[str, Dict[str, int]]) -> List[str]:
    if not board:
        return ["no assignments recorded"]
    return [f"{s}: handed {v['handed']}, finished {v['finished']}, in progress "
            f"{v['in_progress']}, half-finished {v['half_finished']}, reopened "
            f"{v['reopened']}"
            + (f", refusals {v['refusals']}, rung {'none' if v['rung'] < 0 else v['rung']}"
               if "rung" in v else "")
            for s, v in board.items()]
