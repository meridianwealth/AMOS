"""Build CLAIMS — which session may edit which file, or which FUNCTION of the hub, now.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Concurrent fold sessions in this one
working tree had no record of who was editing what. `tools/fold_clusters.py`
packed WAVES by file, so sixteen clusters that name `scripts/loop_background.py`
queued behind each other for a whole file most of whose 2,587 lines none of
them touch, and nothing stopped two sessions that DID edit the same function:
the break test (`scripts/mc_wave_claims.py`, research note
`research/R-WAVE-CLAIMS.md`) reproduced a same-function, disjoint-lines edit
that git merges cleanly and detects not at all (case 4), and measured the
honour system at 3.0 conflicting concurrent hub edits per programme (P3h).
`scripts/fix_loop.py take` records that a session took a ROW; it has no
surface, so it could not say any of this.

**WHAT THIS DOES.** An append-only ledger (one JSON row per act, through
`locked_append.append_line`, read-decide-append under `locked_append.pair_lock`
so two claimants cannot both win) whose fold says, at any moment, which
session holds which UNITS:

  * a unit is a repo-relative path (the whole file), or ``path::name`` — a
    top-level function or class, or ``path::module::NAME`` for a module-level
    constant, claimed BY NAME;
  * the IMPORT BLOCK is never claimable: it is a shared append region, every
    session may add to it (`<imports>`), and anchored appends keep it safe
    (break test case 3: a hunk lifted with a peer's line as context refuses);
  * a NEW top-level name (absent at HEAD) is the session's own helper and is
    not "outside" its claim.

THE DEADLOCK RULE, from the break test (unmodified incremental extension hung
on seed 3): **wait only on a holder that is not itself waiting.** A request
that overlaps a holder which is itself waiting does not wait: the requester
YIELDS — its own holdings for that cluster are released and the row records
the union to re-claim with. Measured cost 0.28 aborts and 0.9h per programme.

`touched_symbols` maps a diff to the top-level names it edits (by `ast`, on
the two whole texts); `check_commit` is what `tools/safe_commit.py` asks at
commit time, and it REFUSES an edit outside the session's claim or inside
another session's.

**WHAT IT DOES NOT DO.** It does not see semantic coupling between two
different functions (`run_cell_pipeline` calls `judge_survivor`) — that is
suite attribution cost, stated in the note. It does not stop a session that
commits without `tools/safe_commit.py`. A lock is advisory: it governs the
sessions that ask it. No wall clock is read here: ordering is ledger order and
the date on a row is passed in from the CLI edge.

**CL-437 (F91, 2026-10-28): A CLAIM ON A PROVEN APPEND-ONLY RECORD IS RECORDED,
NEVER EXCLUSIVE.** A session claiming `MILESTONE_LEDGER.md` whole made every
peer's claim on it WAIT and refused every peer's addendum commit, although the
route lands the ledger only after `ledger_stage.prove_stageable` has run on the
exact bytes committed (no HEAD line lost, no new duplicate heading, every
travelling addendum's seams) and refuses a moved HEAD: the claim protected
nothing the proof does not, and delayed three ruling records in one day. A file
in `PROVEN_APPEND_RECORDS` collides with nothing in `overlap` and refuses no
peer in `check_commit`; a claim naming it is still written to the ledger, so
who said they were editing it stays on the record. Membership is a CLASS, not
a filename: a record joins only when the commit route runs a no-line-lost proof
on it, and `tests/test_cl437_append_record_claims.py` holds every member to its
proof. Every other file, append-only by rule or not, keeps the exclusive claim.
"""
from __future__ import annotations

import ast
import difflib
import json
import os
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set, Tuple

from adaptive_apex.governance.locked_append import append_line, pair_lock

#: The ledger, under `data/` in a SUBFOLDER: `health/store_liveness.py` walks
#: only the top level of each `data/<folder>`, and a claims ledger is written
#: on no cadence, so a liveness deadline learned from it would be noise.
#: Git-ignored: a stash or reset must never rewind who holds what.
LEDGER_REL = os.path.join("data", "governance", "fold_claims", "claims.jsonl")

IMPORTS = "<imports>"
DOCSTRING = "<docstring>"
SEP = "::"

VERBS = ("claim", "wait", "yield", "release")

#: CL-437: append-only records the commit route PROVES on the bytes it lands,
#: each mapped to the proof that protects it (`module.function` under
#: `adaptive_apex.governance`). A claim on a member never collides and never
#: refuses; add a record only with the route's proof wired for it.
PROVEN_APPEND_RECORDS: Dict[str, str] = {
    "MILESTONE_LEDGER.md": "ledger_stage.prove_stageable",
}


def proven_append_record(path: str) -> bool:
    """True when `path` is a record the commit route proves (CL-437)."""
    return norm_path(path) in PROVEN_APPEND_RECORDS


# --------------------------------------------------------------------------
# units
# --------------------------------------------------------------------------

#: F91 / CL-1680: the prefix `tools/fold_clusters.py` SHARED_WRITES spells a vault file with.
VAULT_PREFIX = "vault:"


def _is_absolute(p: str) -> bool:
    return p.startswith("/") or (len(p) > 2 and p[1] == ":" and p[2] == "/")


def _vault_setting() -> Tuple[str, ...]:
    """The values of every setting `vault_path.vault_root` reads (its ENV and AGREEING_ENVS), named through
    `vault_path` itself, never spelled here: the cache key of `_vault_prefixes`, so a change to ANY of them, not
    only the first, re-reads the roots (F91 / CL-1680 follow-up, session A12, 2026-12-24)."""
    from adaptive_apex.governance import vault_path as VP
    return tuple(os.environ.get(k, "") for k in (VP.ENV,) + tuple(VP.AGREEING_ENVS))


def _vault_prefixes(setting: Tuple[str, ...]) -> Tuple[str, ...]:
    """The vault roots an absolute claim path is read against, slash-spelled, case-folded, '/'-terminated: the
    root `vault_path.vault_root` resolves now, and the default home vault. Cached on the setting's value."""
    hit = _VAULT_PREFIXES.get(setting)
    if hit is not None:
        return hit
    from adaptive_apex.governance import vault_path as VP
    roots = [VP.default_vault()]
    try:
        roots.append(VP.vault_root())
    except Exception:                                  # noqa: BLE001 - a bad setting is vault_root's to refuse
        pass
    out = []
    for r in roots:
        s = os.path.abspath(str(r)).replace("\\", "/").rstrip("/") + "/"
        out.append(s.casefold())
    hit = tuple(sorted(set(out), key=len, reverse=True))
    _VAULT_PREFIXES[setting] = hit
    return hit


_VAULT_PREFIXES: Dict[Tuple[str, ...], Tuple[str, ...]] = {}


def norm_path(p: str) -> str:
    """The ONE spelling a claimed or committed path compares by.

    F91 / CL-1680 (session A12, 2026-12-24): a vault file is spelled VAULT-RELATIVE, the spelling the commit route
    asks `check_commit` with (`safe_commit --repo <vault>` passes the path relative to the vault). The `vault:`
    prefix and an absolute path under the vault root (`AMOS_VAULT`, else `~/Documents/AMOS-vault`; compared
    case-folded, as Windows paths are) both map to it; before this, each spelling was its own unit and a claim
    under either guarded nothing (A11, measured: 18 absolute and 5 `vault:` units on the live ledger). Any other
    absolute path is left as given, and `validate_units` refuses it at claim time."""
    if not p:
        return p
    p = p.replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    if p.startswith(VAULT_PREFIX):
        return norm_path(p[len(VAULT_PREFIX):].lstrip("/"))
    if _is_absolute(p):
        folded = p.casefold()
        for root in _vault_prefixes(_vault_setting()):
            if folded.startswith(root):
                return norm_path(p[len(root):])
    return p


def split_unit(u: str) -> Tuple[str, Optional[str]]:
    """'a/b.py::fn' -> ('a/b.py', 'fn'); 'a/b.py' -> ('a/b.py', None)."""
    if SEP in u:
        path, name = u.split(SEP, 1)
        return norm_path(path), name
    return norm_path(u), None


def unit(path: str, name: Optional[str] = None) -> str:
    return norm_path(path) if name is None else f"{norm_path(path)}{SEP}{name}"


def validate_units(units: Iterable[str]) -> List[str]:
    """Reasons a requested unit set is malformed (the import block, a blank)."""
    out = []
    for u in units:
        path, name = split_unit(u)
        if not path:
            out.append(f"{u!r}: no path")
        elif _is_absolute(path):
            # F91 / CL-1680: no commit is ever checked under an absolute path, so a claim spelled with one
            # would be granted and guard nothing; the vault's own root is already mapped by `norm_path`
            out.append(f"{u!r}: an absolute path outside the vault root guards nothing (the commit route "
                       "checks repo-relative or vault-relative paths); spell it relative to its repository")
        elif name in (IMPORTS, DOCSTRING):
            out.append(f"{u!r}: the {name} region is shared, never claimed")
    return out


def name_key(name: Optional[str]) -> Optional[str]:
    """CL-640 (F91, 2026-11-11): the ONE key a claimed or touched name is
    compared by. ``module::NAME`` and ``NAME`` are one binding: Python binds a
    def, a class and an assignment in the same module namespace ("If a name is
    bound at the module level, it is a global variable", Language Reference
    4.2.1), so the two spellings can never name two things a commit could edit
    apart. `touched_symbols` spells a constant ``module::NAME``; a claim spelled
    ``path::NAME`` was granted and then matched nothing, so it refused no peer
    and refused its own holder (106 of 1,029 named claims on the live ledger,
    research/R-CL639-CL640-claim-route.md). A pseudo-name (``module::<expr>``)
    is a statement class, not a binding, and is never aliased."""
    if name and name.startswith("module::"):
        rest = name[len("module::"):]
        if rest.isidentifier():
            return rest
    return name


def canonical_units(units: Iterable[str], source_of) -> Tuple[List[str], List[str]]:
    """CL-640: (units, notes). A named unit on a Python file is spelled the way
    `touched_symbols` names what a commit edits: a module-level binding as
    ``path::module::NAME``, a def or class as ``path::NAME``. ``source_of(path)``
    returns the file's text or None (absent, not Python): such a unit is kept as
    given. A name the file does not bind is kept and NOTED — it guards that name
    once it is created (a new helper), never silently nothing."""
    out, notes = [], []
    for u in units:
        p, n = split_unit(u)
        src = source_of(p) if (n and p.endswith(".py")) else None
        if src is None or n in (IMPORTS, DOCSTRING):
            out.append(unit(p, n))
            continue
        try:
            names = toplevel_names(src)
        except SyntaxError:
            out.append(unit(p, n))
            notes.append(f"{unit(p, n)}: the file does not parse; the name is kept as given")
            continue
        key = name_key(n)
        if key in names:
            out.append(unit(p, key))
        elif f"module::{key}" in names:
            out.append(unit(p, f"module::{key}"))
        else:
            out.append(unit(p, n))
            notes.append(f"{unit(p, n)}: not a top-level name of the file now; it guards "
                         "that name only once the name is created")
    return sorted(set(out)), notes


def overlap(a: Iterable[str], b: Iterable[str]) -> Set[str]:
    """The units of `a` that collide with `b`: the same unit, or a whole file
    against any part of it. A proven append-only record collides with nothing
    (CL-437). Names compare by `name_key` (CL-640)."""
    bs = {split_unit(x) for x in b}
    bs = {(p, name_key(n)) for p, n in bs if not proven_append_record(p)}
    whole_b = {p for p, n in bs if n is None}
    parts_b = {p for p, n in bs}
    hit = set()
    for x in a:
        p, n = split_unit(x)
        n = name_key(n)
        if proven_append_record(p):
            continue
        if (p, n) in bs or p in whole_b or (n is None and p in parts_b):
            hit.add(x)
    return hit


# --------------------------------------------------------------------------
# the ledger and its fold
# --------------------------------------------------------------------------

@dataclass
class Holding:
    session: str
    cluster: str
    units: Set[str]
    alone: bool = False
    head: str = ""
    researched_at: str = ""
    seq: int = 0              # ledger row index of the FIRST claim: who started first


@dataclass
class State:
    active: Dict[Tuple[str, str], Holding] = field(default_factory=dict)
    #: (session, cluster) -> {"want": [...], "holders": [[s, c], ...]}
    waiting: Dict[Tuple[str, str], dict] = field(default_factory=dict)
    #: F247 / CL-1521: (session, cluster) -> {"at", "on", "context"} of the NEWEST row of each held or waiting
    #: key: when its own session last wrote to this ledger, and from which Claude Code window. `at` is "" on a
    #: row written before CL-1521 (a date only). `claim_liveness` reads it beside the heartbeat and turn ends.
    acted: Dict[Tuple[str, str], dict] = field(default_factory=dict)

    def holdings_on(self, path: str) -> List[Tuple[Holding, Optional[str]]]:
        path = norm_path(path)
        out = []
        for h in self.active.values():
            for u in h.units:
                p, n = split_unit(u)
                if p == path:
                    out.append((h, n))
        return out


def load(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    from adaptive_apex.governance import jsonl_rows as _jr
    return _jr.rows(path)


def fold(rows: List[dict]) -> State:
    st = State()
    for i, r in enumerate(rows):
        k = (r["session"], r["cluster"])
        v = r["verb"]
        if v in ("claim", "wait"):
            # F247 / CL-1521: the newest row of a live key, kept so a reader can say when it last acted; a
            # wait row without `context` keeps the window an earlier row of the key named
            prev_a = st.acted.get(k, {})
            st.acted[k] = {"at": r.get("at", ""), "on": r.get("on", ""),
                           "context": r.get("context") or prev_a.get("context", "")}
        if v == "claim":
            prev = st.active.get(k)
            st.active[k] = Holding(
                session=k[0], cluster=k[1], units=set(r.get("units", [])),
                alone=bool(r.get("alone")), head=r.get("head", ""),
                researched_at=r.get("researched_at", ""),
                seq=prev.seq if prev else i)
            st.waiting.pop(k, None)
        elif v == "wait":
            # CL-701: `alone` reserves (a wait row before CL-701 has none, so it
            # reserves nothing until its claimant polls again); `seq` is the
            # FIRST wait row of this episode, kept across re-waits: the queue
            # order among waiting alone claims.
            prev_w = st.waiting.get(k)
            st.waiting[k] = {"want": r.get("units", []),
                             "holders": [h for h in r.get("holders", [])
                                         if tuple(h) in st.active or tuple(h) in st.waiting],
                             "alone": bool(r.get("alone")),
                             "seq": prev_w.get("seq", i) if prev_w else i}
            # F247 / CL-930: what the wait was asked under travels with it, so a re-claim finds it
            for extra in ("ruling_check", "provisional"):
                if r.get(extra):
                    st.waiting[k][extra] = r[extra]
        elif v in ("release", "yield"):
            st.active.pop(k, None)
            st.waiting.pop(k, None)
            st.acted.pop(k, None)
            # F247 / CL-930: a wait is RE-READ when one it waits on goes: the released key leaves every
            # waiter's holders, so the board never names a holder that holds nothing. An empty list is a
            # waiter whose way is clear (`tools/fold_claim.py status` says to re-claim); it keeps its place.
            for w in st.waiting.values():
                if any(tuple(h) == k for h in w["holders"]):
                    w["holders"] = [h for h in w["holders"] if tuple(h) != k]
        else:
            raise ValueError(f"row {i}: unknown verb {v!r}")
    return st


@dataclass
class Decision:
    verb: str                 # claim | wait | yield
    units: List[str]          # what the claim holds after it (or wants)
    holders: List[List[str]]  # [[session, cluster], ...] in the way
    reason: str = ""


def _reaches(st: State, start: Tuple[str, str], target: Tuple[str, str]) -> bool:
    """F247 / CL-1466: does the waiting claim `start` wait on `target`, directly or through other waits?

    Read from the recorded waits-for edges: each waiting claim's `holders` list (its holders and the
    reservations it waits behind, pruned by `fold` when one of them releases). An edge that is not recorded
    yet is made only when its waiter polls again, and that poll meets the same rules, so a reservation this
    walk lets bind cannot close a cycle. A key that is not waiting has no edges."""
    seen: Set[Tuple[str, str]] = set()
    stack = [tuple(start)]
    while stack:
        n = stack.pop()
        if n == target:
            return True
        if n in seen:
            continue
        seen.add(n)
        stack.extend(tuple(h) for h in st.waiting.get(n, {}).get("holders", []))
    return False


def decide(st: State, session: str, cluster: str, want: Iterable[str],
           alone: bool = False) -> Decision:
    """Pure. The union of what the session holds for `cluster` and `want` is
    granted when nothing else holds an overlapping unit; otherwise it WAITS on
    the holders — unless one of them is itself waiting, when it YIELDS.

    CL-701 (F91, 2026-11-13): a WAITING ALONE claim RESERVES. For a NEW
    claimant (no active holding for this session and cluster), every claim
    waiting with `alone` that began waiting before the claimant's own wait
    (ledger order, `seq`) is in the way, so the claimant waits behind it rather
    than being granted past it and starving it. An ACTIVE holder extending its
    own claim is not new: it is what the alone claim waits on, and binding it
    would deadlock the two.

    F247 / CL-930 (2026-11-20): an ORDINARY waiting claim reserves too, but only the units it WANTS: a new
    claimant whose request overlaps them waits behind it (a FIFO lock queue, Gray & Reuter 1993 ch. 7-8;
    gate `scripts/mc_f247_wait_reserves.py`). A new claimant on other units passes it, as before.

    ~~No cycle can pass through a reservation: only a
    claimant holding nothing waits on one, and nothing waits on a key that
    holds nothing.~~ *(struck 2026-12-22, F247 / CL-1466: an extending claim now
    meets reservations too; see below.)* An ALONE claimant holding nothing WAITS
    where the deadlock rule would make it yield, since a yield records no place
    and so reserves nothing (live claims ledger rows 2370-2376).

    F247 / CL-1466 (2026-12-22): the reservation binds EVERY claimant, new or extending, and a waiter that
    also holds reserves the units it wants like any other. Until then both were exempt (`if mine is None`,
    `wk in st.active`), a blanket deadlock guard, so between two extending holders there was no queue: the
    one that polled first after a release took the unit (live claims ledger rows 5577-5592; 98 of 1,745
    extending grants passed an earlier waiter). The guard is kept, made exact: a reservation is SKIPPED
    when its waiter reaches this claimant through the recorded waits (`_reaches`), directly (it waits on
    what this claimant holds) or through others, because waiting on it would close a cycle. That is
    PostgreSQL's lock manager (`src/backend/storage/lmgr/README`: conflicting requests are "granted in order
    of arrival", and a holder is put "just ahead of the first such waiter" whose request conflicts with what
    it holds); research/R-CL1466-extender-wait-order.md, gate `scripts/mc_cl1466_extender_wait.py`."""
    k = (session, cluster)
    mine = st.active.get(k)
    union = sorted(set(mine.units if mine else ()) | set(want))
    holders = []
    for hk, h in st.active.items():
        if hk == k:
            continue
        if alone or h.alone or overlap(union, h.units):
            holders.append(list(hk))
    reserved = []
    # F247 / CL-1466: every claimant meets the queue, and a waiter that also holds keeps its place in it
    my_seq = st.waiting.get(k, {}).get("seq")
    for wk, w in st.waiting.items():
        if wk == k:
            continue
        if my_seq is not None and w.get("seq", -1) >= my_seq:
            continue                       # it queued after this claimant
        # F247 / CL-930: an ORDINARY wait reserves the units it wants (a FIFO lock queue); an ALONE wait
        # reserves everything (CL-701)
        if not (w.get("alone") or overlap(union, w.get("want", []))):
            continue
        if _reaches(st, wk, k):
            continue                       # CL-1466: it waits, through the record, on this claimant
        reserved.append(list(wk))
    if not holders and not reserved:
        return Decision("claim", union, [], "granted")
    # F247 / CL-1466 trial 2: YIELD only when waiting would close a cycle, i.e. a waiting holder in the way
    # REACHES this claimant through recorded waits. Until then any waiting holder made it yield, the
    # approximation of the rule's recorded purpose (research/R-WAVE-CLAIMS.md: break hold-and-wait "at the
    # moment a cycle would close"); with extenders queued, that approximation raised yields 57% (trial 1).
    stuck = [h for h in holders if tuple(h) in st.waiting and _reaches(st, tuple(h), k)]
    if stuck and not (alone and mine is None):
        return Decision(
            "yield", union, holders,
            "a holder in the way is itself waiting "
            f"({', '.join('/'.join(h) for h in stuck)}): waiting would close a "
            "cycle, so this request YIELDS — its holdings for the cluster are "
            "released; re-claim with the union declared once the holders finish")
    why = []
    if holders:
        why.append("held by " + ", ".join("/".join(h) for h in holders))
    if reserved:
        al = [h for h in reserved if st.waiting.get(tuple(h), {}).get("alone")]
        od = [h for h in reserved if h not in al]
        if al:
            why.append("reserved by the waiting ALONE claim of "
                       + ", ".join("/".join(h) for h in al)
                       + " (CL-701: it is granted first once its holders release)")
        if od:
            why.append("reserved by the earlier waiting claim of "
                       + ", ".join("/".join(h) for h in od)
                       + " on units this claim wants (CL-930, CL-1466: it is granted first once its holders "
                       "release)")
    return Decision("wait", union, holders + reserved, "; ".join(why))


#: F247 / CL-1603: the reason written on the row that drops a stopped waiter's place
GONE_KIND = "the waiting session is not running: the session registry shows no live process for its name or window"


def gone_waiters(st: State, reading: Optional[dict], besides: Optional[str] = None) -> Dict[Tuple[str, str], dict]:
    """F247 / CL-1603. Pure: {key: evidence} for each PURE waiter (waiting, holding nothing for the key) whose
    session the registry `reading` shows STOPPED. `reading` is taken at the CLI edge (`tools/fold_claim.py`,
    `session_identity.read_registry` + `is_alive`, the creation time checked so a reused pid is not the session):
    {"names": the names of every live entry, "windows": the session ids of every live entry, "complete": False when
    any registry file could not be read}.

    STOPPED is the operating system's word, never silence: the key's recorded window (`acted[k]["context"]`, the
    Claude Code session the wait was made in) has no live entry, AND no live entry carries the session's name. A
    session that cleared runs under its name in a new window, and reads live. Nothing is read as stopped when the
    reading is absent or incomplete, when the wait recorded no window (a row before CL-692, or a claim made
    outside Claude Code: no process ties it), or for `besides` (the claimant itself, running by definition).

    A waiter that also HOLDS for the key is never returned: its holding is a dead HOLDER's, which
    `scripts/fix_loop.py dead-holders` reports and nothing releases (CL-615), because a holder may have work in its
    worktree; a pure waiter holds nothing, and dropping it costs only its place (research/R-CL1603-dead-waiter.md:
    the asymmetry Hunt et al. 2010 do not need, since a crashed ZooKeeper client loses both)."""
    if not reading or not reading.get("complete"):
        return {}
    names = set(reading.get("names") or ())
    windows = set(reading.get("windows") or ())
    out: Dict[Tuple[str, str], dict] = {}
    for k in st.waiting:
        if k in st.active or k[0] == besides or k[0] in names:
            continue
        win = (st.acted.get(k) or {}).get("context") or ""
        if not win or win in windows:
            continue
        out[k] = {"window": win, "source": reading.get("source", "")}
    return out


def _drop_gone_rows(ledger: str, st: State, reading: Optional[dict], *, by: str, on: str, at: str,
                    notices_live: Optional[str], besides: Optional[str] = None) -> List[List[str]]:
    """F247 / CL-1603: append one drop row per gone waiter of `st` and tell every claim queued behind it. The
    CALLER holds the ledger's lock. A drop is a `release` row of the waiter's key, so every reader of the
    ledger folds it as before, carrying `dropped` {by, why, window, source}: who dropped it, on what reading.
    Telling never blocks the drop (`release`'s own rule)."""
    gone = gone_waiters(st, reading, besides=besides)
    dropped = []
    live = notices_live if notices_live is not None else live_of_ledger(ledger)
    for k, ev in gone.items():
        row = {"verb": "release", "session": k[0], "cluster": k[1], "units": [], "on": on,
               "dropped": {"by": by, "why": GONE_KIND, "window": ev["window"], "source": ev["source"]}}
        if at:
            row["at"] = at
        if live:
            try:
                from adaptive_apex.governance import session_state as SS
                told = []
                for ws, wc in SS.waiters_on(st, k[0], k[1]):
                    if (ws, wc) in gone:
                        continue
                    SS.post_notice(live, to=ws, frm=by, kind="claim_wait_dropped", on=on, at=at,
                                   ref=f"{k[0]}/{k[1]}",
                                   text=(f"{k[0]}'s waiting claim for {k[1]}, which your claim for {wc} queued "
                                         f"behind, was dropped: the session registry shows {k[0]} not running "
                                         f"(window {ev['window']}). Claim again now: py -3.14 tools/fold_claim.py "
                                         f"claim {wc} --session {ws} (with the same units). F247 / CL-1603."))
                    told.append([ws, wc])
                if told:
                    row["told"] = told
            except Exception as exc:                  # noqa: BLE001 - telling must never block the drop
                row["told_error"] = f"{type(exc).__name__}: {exc}"[:200]
        append_line(ledger, json.dumps(row, sort_keys=True))
        dropped.append([k[0], k[1]])
    return dropped


def drop_gone(ledger: str, reading: Optional[dict], *, by: str, on: str, at: str = "",
              notices_live: Optional[str] = None) -> List[List[str]]:
    """F247 / CL-1603: drop every pure waiter the registry `reading` shows stopped, under the ledger's lock, and
    tell the claims queued behind each. Returns the dropped keys. `claim` and `release` do the same before they
    decide, so a queue with any live member clears itself; this is the same act for a caller that neither claims
    nor releases (`tools/fold_claim.py drop-gone`)."""
    with pair_lock(ledger):
        st = fold(load(ledger))
        return _drop_gone_rows(ledger, st, reading, by=by, on=on, at=at, notices_live=notices_live)


def claim(ledger: str, session: str, cluster: str, want: Iterable[str], *,
          on: str, head: str = "", researched_at: str = "",
          alone: bool = False, deferred: Optional[Dict[str, str]] = None,
          context: Optional[str] = None, ruling_check: Optional[str] = None,
          provisional: Optional[dict] = None, at: str = "", gone: Optional[dict] = None,
          notices_live: Optional[str] = None) -> Decision:
    """Read-decide-append under one lock. Returns what was recorded.

    `gone` (F247 / CL-1603): the session registry's reading, taken at the CLI edge. Before deciding, every PURE
    waiter it shows stopped is dropped (`gone_waiters`, `_drop_gone_rows`) under the same lock, and the claims
    queued behind it are told, so one stopped session no longer holds the queue behind it. None drops nothing,
    as before. `decide` itself is unchanged and reads no registry.

    `at` (F247 / CL-1521): the UTC time of day the act was made, ISO-8601, passed in from the CLI edge (S8: no
    clock is read here) and written on the row beside the date `on`, so the record says WHEN within a day a
    holder or waiter last acted. Empty writes no `at`, as before.

    `ruling_check` (F247 / CL-930): how the claim passed the rulings check when it did not read it plainly —
    "overridden" (`--no-ruling-check`, Hussain's to type) — written on the claim OR wait row, so the record
    says the check was skipped and a wait keeps the override for its re-claim. `provisional` (F247 / CL-947):
    the provisional-build admission (`provisional_build.Admission.record`), written the same way.

    `context` (F172 / CL-692): the calling Claude Code session's id, the context window the claim was made in,
    written on the row so `clear_rule` can tell a second build in one window from a first.

    `deferred` (CL-639): {row: its open clause} for each ruling-blocked row the
    claim was granted past because its open part waits on this build's
    measurement (`claim_readiness`); written on the granted row so the record
    says which owed parts the build ran under."""
    want = sorted({norm_unit(u) for u in want})
    bad = validate_units(want)
    if bad:
        raise ValueError("; ".join(bad))
    with pair_lock(ledger):
        st = fold(load(ledger))
        if gone is not None and _drop_gone_rows(ledger, st, gone, by=session, on=on, at=at,
                                                notices_live=notices_live, besides=session):
            st = fold(load(ledger))           # F247 / CL-1603: decide on the queue without the stopped waiters
        d = decide(st, session, cluster, want, alone=alone)
        k = (session, cluster)
        row = {"verb": d.verb, "session": session, "cluster": cluster,
               "units": d.units, "on": on}
        if at:
            row["at"] = at                    # F247 / CL-1521
        if context:
            row["context"] = context
        if d.verb in ("claim", "wait"):
            if ruling_check:
                row["ruling_check"] = ruling_check
            if provisional:
                row["provisional"] = provisional
        if d.verb == "claim":
            row.update(head=head, researched_at=researched_at, alone=alone)
            if deferred:
                row["deferred"] = dict(sorted(deferred.items()))
        else:
            row["holders"] = d.holders
        if d.verb == "wait":
            row["alone"] = alone              # CL-701: a waiting alone claim reserves
        if d.verb == "wait" and st.waiting.get(k, {}).get("holders") == d.holders \
                and st.waiting[k].get("want") == d.units \
                and st.waiting[k].get("alone") == alone \
                and st.waiting[k].get("ruling_check") == (ruling_check or None) \
                and st.waiting[k].get("provisional") == (provisional or None):
            return d          # already recorded as waiting on exactly these
        if d.verb == "yield" and k not in st.active and k not in st.waiting:
            row["note"] = "held nothing; recorded so the yield is on the record"
        append_line(ledger, json.dumps(row, sort_keys=True))
        return d


def live_of_ledger(ledger: str) -> Optional[str]:
    """The live root a claims ledger sits in, when it sits at `LEDGER_REL`; otherwise None."""
    p = os.path.normpath(os.path.abspath(ledger))
    rel = os.path.normpath(LEDGER_REL)
    if p.lower().endswith(os.sep + rel.lower()):
        return p[: -len(rel) - 1]
    return None


def release(ledger: str, session: str, cluster: str, *, on: str,
            notices_live: Optional[str] = None, at: str = "", gone: Optional[dict] = None) -> bool:
    """Release a holding (or a wait). F250 / CL-926 part (4), ruled (R), ledger 199f1283: a release of an ACTIVE
    holding TELLS every session the fold records as waiting on it (`session_state.notify_release`), and the release
    row names them in `told`. *(F252 / CL-1632, 2026-12-23, A15:)* a release of a WAITING claim tells the same way:
    the claims queued behind it record it among their `holders`, and before this they were never told. The notices go to the live root the ledger sits in (`live_of_ledger`) or to
    `notices_live`; a ledger elsewhere tells nobody. Telling never blocks the release: a failure to post is
    recorded on the row as `told_error` and the release stands. `at` (F247 / CL-1521): as in `claim`.
    `gone` (F247 / CL-1603): as in `claim`, applied AFTER the release row, so a waiter told here whose session has
    stopped is dropped and the claims behind it are told in the same act."""
    with pair_lock(ledger):
        st = fold(load(ledger))
        k = (session, cluster)
        if k not in st.active and k not in st.waiting:
            return False
        row = {"verb": "release", "session": session, "cluster": cluster,
               "units": sorted(st.active[k].units) if k in st.active else [],
               "on": on}
        if at:
            row["at"] = at                    # F247 / CL-1521
        live = notices_live if notices_live is not None else live_of_ledger(ledger)
        # ~~`if k in st.active and live:`~~ (F252 / CL-1632, 2026-12-23, session A15): a WAITING claim reserves its
        # place (CL-930), and the claims queued behind it list it among their `holders`; its release (A3/F268 at
        # 19:11:30Z) told none of them, so A4/F118 sat at the head of the queue untold. Both kinds now tell.
        if (k in st.active or k in st.waiting) and live:
            try:
                from adaptive_apex.governance import session_state as SS
                told = SS.notify_release(live, st, session, cluster, on=on)
                if told:
                    row["told"] = told
            except Exception as exc:                  # noqa: BLE001 - telling must never block a release
                row["told_error"] = f"{type(exc).__name__}: {exc}"[:200]
        append_line(ledger, json.dumps(row, sort_keys=True))
        # F247 / CL-1603: a release is the moment a stopped waiter it told becomes the head of the queue; with the
        # registry's reading, every pure waiter it shows stopped is dropped here and the claims behind it told
        if gone is not None:
            _drop_gone_rows(ledger, fold(load(ledger)), gone, by=session, on=on, at=at,
                            notices_live=live, besides=session)
        return True


def norm_unit(u: str) -> str:
    p, n = split_unit(u)
    return unit(p, n)


# --------------------------------------------------------------------------
# what a diff touches — top-level names, by ast
# --------------------------------------------------------------------------

def _names(node: ast.stmt, first: bool) -> Tuple[str, ...]:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return (node.name,)
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return (IMPORTS,)
    if isinstance(node, ast.Expr):
        if first and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            return (DOCSTRING,)
        src = ast.unparse(node.value)
        if src.startswith("sys.path."):      # path setup lives in the import block
            return (IMPORTS,)
        return ("module::<expr>",)
    if isinstance(node, ast.Assign):
        ns = tuple(f"module::{t.id}" for t in node.targets if isinstance(t, ast.Name))
        return ns or ("module::<assign>",)
    if isinstance(node, (ast.AnnAssign, ast.AugAssign)):
        t = node.target
        return (f"module::{t.id}",) if isinstance(t, ast.Name) else ("module::<assign>",)
    if isinstance(node, ast.If) and "__name__" in ast.unparse(node.test):
        return ("module::__main__",)
    if isinstance(node, ast.Try) and all(
            isinstance(s, (ast.Import, ast.ImportFrom)) for s in node.body):
        return (IMPORTS,)
    return (f"module::<{type(node).__name__.lower()}>",)


def owners(source: str) -> List[Tuple[str, ...]]:
    """Per line (0-based), the top-level names that own it. A line between two
    nodes belongs to the NEXT node (a comment above a def is the def's); lines
    after the last node belong to the last. Raises SyntaxError."""
    lines = source.splitlines()
    tree = ast.parse(source)
    own: List[Tuple[str, ...]] = [()] * len(lines)
    prev_end = 0                                   # 1-based last line owned
    last: Tuple[str, ...] = ()
    for i, node in enumerate(tree.body):
        end = node.end_lineno or node.lineno
        names = _names(node, i == 0)
        # the gap since the previous node (comments, decorators, blanks) and
        # the node itself
        for ln in range(prev_end + 1, end + 1):
            if ln - 1 < len(own):
                own[ln - 1] = names
        prev_end, last = max(prev_end, end), names
    for ln in range(prev_end + 1, len(lines) + 1):
        own[ln - 1] = last
    return own


def toplevel_names(source: str) -> Set[str]:
    return {n for t in owners(source) for n in t}


def touched_symbols(old: str, new: str) -> Tuple[Set[str], Set[str]]:
    """(names the edit touches, of which NEW at this commit). Raises
    SyntaxError when either side does not parse — the caller treats the file
    as touched WHOLE."""
    a, b = old.splitlines(), new.splitlines()
    oa, ob = owners(old) if old else [], owners(new) if new else []
    touched: Set[str] = set()
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        # A blank line carries no meaning and, in a gap, would be charged to
        # the NEXT node — a false touch on a name the edit never came near.
        for i in range(i1, i2):
            if a[i].strip():
                touched.update(oa[i])
        for j in range(j1, j2):
            if b[j].strip():
                touched.update(ob[j])
    before = toplevel_names(old) if old else set()
    return touched, {t for t in touched if t not in before}


# --------------------------------------------------------------------------
# the commit-time check
# --------------------------------------------------------------------------

def reserved_by_waiting(st: State, session: Optional[str], path: str,
                        touched: Optional[Set[str]]) -> List[str]:
    """F91 / CL-985: reasons to refuse committing UNHELD units of `path` that
    another session's waiting claim WANTS - the commit-side twin of the
    reservation `decide` applies to a new claimant (CL-701, CL-930).

    The committer's units are `path` whole (`touched=None`) or `path::name`
    per touched name, the import block excepted; they collide with a wait's
    wanted units by `overlap` (so a proven append-only record collides with
    nothing, CL-437). As in `decide`, a wait that queued AFTER the committer's
    own earliest wait does not bind it, a waiting session is never bound by
    its own wait, and ~~a wait whose key also holds is a holder, not a waiter.~~ *(struck
    2026-12-22, F247 / CL-1466:)* a wait whose key also holds reserves the units it wants and does not
    hold yet, as `decide` now has it.
    An ALONE wait reserves here only the units it wants: `decide`'s wider
    reach (an ALONE wait binds every new claim) orders CLAIMS, and refusing
    every unclaimed commit while one waits would stop the estate, which no
    ruling asked."""
    path = norm_path(path)
    if touched is None:
        units = [path]
    else:
        units = [f"{path}{SEP}{t}" for t in touched if t and t != IMPORTS]
    if not units:
        return []
    mine = [w.get("seq", 0) for k, w in st.waiting.items() if k[0] == session]
    my_seq = min(mine) if mine else None
    out = []
    for wk, w in sorted(st.waiting.items(), key=lambda kv: kv[1].get("seq", 0)):
        if wk[0] == session:
            continue
        if my_seq is not None and w.get("seq", -1) >= my_seq:
            continue
        # F247 / CL-1466: a waiter that also holds reserves the units it wants and does not yet hold (its
        # held units are refused by the holding check, with the holder named)
        held = st.active[wk].units if wk in st.active else set()
        hit = overlap(units, [u for u in w.get("want", []) if u not in held])
        if hit:
            kind = "ALONE " if w.get("alone") else ""
            out.append(f"{', '.join(sorted(hit))} is reserved by the waiting {kind}claim of "
                       f"{wk[0]}/{wk[1]} (CL-985: the commit route honours the reservation the "
                       f"claim route does, CL-701/CL-930); commit it once that claim is granted "
                       f"and released, or ask {wk[0]} through amos-assistant")
    return out


def check_commit(st: State, session: Optional[str], path: str,
                 touched: Optional[Set[str]], new: Set[str] = frozenset()
                 ) -> List[str]:
    """Reasons to REFUSE committing `path` with these touched names.

    `touched=None` means the file is touched WHOLE (not Python, or unparseable).
    The import block is always allowed; a NEW name is the session's own helper
    unless another session has claimed that very name. A proven append-only
    record is refused only for want of a session (CL-437).
    """
    path = norm_path(path)
    # CL-640: every name compares by its one key, whichever spelling claimed it
    held = [(h, name_key(n)) for h, n in st.holdings_on(path)]
    if touched is not None:
        touched = {name_key(t) for t in touched}
    new = {name_key(t) for t in new}
    if not held:
        # F91 / CL-985 (2026-11-30, session A14): ~~`return []`~~ - a path nobody
        # holds can still be RESERVED by a waiting claim (CL-701, CL-930), and the
        # claim route honoured that while this route did not (ca36d8d0 landed the
        # units A3's waiting ALONE claim wanted). See `reserved_by_waiting`.
        return reserved_by_waiting(st, session, path, touched)
    if session is None:
        who = sorted({f"{h.session}/{h.cluster}" for h, _ in held})
        return [f"{path} is claimed ({', '.join(who)}); pass --session to "
                "commit it under your own claim"]
    if proven_append_record(path):
        # CL-437: the route's proof on the committed bytes is the protection.
        return []
    out = []
    mine_whole, mine = False, set()
    for h, n in held:
        if h.session == session:
            if n is None:
                mine_whole = True
            else:
                mine.add(n)
            continue
        if n is None:
            out.append(f"{path} is claimed WHOLE by {h.session}/{h.cluster}")
        elif touched is None:
            out.append(f"{path}: {h.session}/{h.cluster} holds {n} and this "
                       "edit could not be mapped to functions (touched whole)")
        elif n in touched:
            out.append(f"{path}::{n} is claimed by {h.session}/{h.cluster}")
    if mine_whole:
        return out
    # A file someone holds is a CLAIMED file: every editor of it must hold
    # what it touches, or a third session could claim the same name meanwhile.
    if touched is None:
        out.append(f"{path}: this edit could not be mapped to functions — "
                   "claim the file whole to commit it")
        return out
    outside = sorted(t for t in touched
                     if t not in mine and t != IMPORTS and t not in new)
    if outside:
        out.append(f"{path}: edit OUTSIDE your claim — {', '.join(outside)}; "
                   "extend it with `tools/fold_claim.py claim` first")
    return out
