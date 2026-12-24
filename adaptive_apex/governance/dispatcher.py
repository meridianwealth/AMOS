"""THE LIVE DISPATCHER — the next cluster of an APPROVED batch for a free
session, and the one-act hand (F160 / CL-658; research
`research/R-LIVE-DISPATCHER.md`, the build's own note
`research/R-CL658-live-dispatcher.md`).

Hussain, in the assistant session, 2026-11-11: *"okay give it to A10 to build
it"*, after the research note measured what a dispatcher is worth. Its finding
governs the shape of this module:

  * the PICK is the next approved cluster in `tools/fold_clusters.py --waves`
    build order (`build_waves`, flattened), **regardless of conflict** — a
    ready-first pick measured -2.3% and starved clusters (C4 fails), so it is
    not built here;
  * conflict is NOT decided at hand time: the claim taken at build start
    (`adaptive_apex/governance/fold_claims.py` `decide`) is the truth and
    waits or yields. The advisor only FORECASTS whether that claim would wait
    now, so the session knows to research while it does (option B);
  * the value is the HAND IN ONE ACT — worktree, hand with tree, binding —
    so Hussain's part shrinks to `/clear` (-8.5% to -11.6% makespan at
    0.75 to 1.0 h hand latency, D).

TWO DESIGN CHOICES ARE HUSSAIN'S AND UNANSWERED. Both are built as the stated
defaults and are PROVISIONAL (R-CL658-1 and R-CL658-2 in the build's note):

  R-CL658-1 the approved batch's FORM: a dated, ordered list of cluster keys
            with his word quoted verbatim, appended to `BATCH_REL` by the
            assistant alone (`write_batch` refuses any other Claude Code
            session). The dispatcher NEVER hands outside the current batch.
  R-CL658-2 what STARTS a session: RULED by Hussain 2026-11-11, option
            (b), "yes to both" (ledger note under addendum 1151): `/clear`,
            and the SessionStart hook, whose matchers gained `clear`, prints
            `start_lines` ("YOUR NEXT CLUSTER ..."). The /build-method
            skill's tool (`tools/build_method.py`) prints the same line, so a
            session that begins there reads it too.

CL-667 (Hussain, 2026-11-12, "hand it to A10 to fix it as i need to test the
dispatcher"; note `research/R-CL667-dispatch-on-submit.md`): the hand also
runs at the moment an owner's close is accepted into the queue
(`hand_on_submit`, called by `tools/close_queue.py submit`), and every hand,
the assistant's verb included, holds `hand_lock` around its read and its act,
so two at once never take the same premise. A red that comes back to a
session already on its next cluster stays on its start text
(`red_back_lines`).

What it does NOT do, stated: it never writes the claims ledger (the session
claims at build start), never decides a conflict, never hands a cluster that
is OPEN to anyone, never hands a cluster POOLED by his ruling (CL-911: the
board's `pooled` event, `assignments.fold_pooled`), never folds anything
(stage c, "the close does the fold", is not built), and never forecasts
touch sets (stage d).

CL-897: the start text is RE-READ, not replayed. `start_lines` reads each hold
a hand row was written with against the board, the close queue and the ruled
record as they stand now (`hold_reading`), and a hand whose own close is
already submitted is no longer printed as a cluster to begin.

Determinism: no clock is read in here; every date is a parameter.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple
from adaptive_apex.governance.locked_append import open_append

REPO = Path(__file__).resolve().parents[2]

#: The approved batches: one JSON row per act, append-only. A live store, kept
#: out of git like its neighbours (the assignments board and the claims ledger).
BATCH_REL = os.path.join("data", "governance", "dispatch", "batches.jsonl")
#: The words every dispatched hand carries in its `why`, so the start hook and
#: the nightly can tell a dispatched hand from a hand typed by the assistant.
DISPATCH_TAG = "dispatched from batch"
#: Who may write a batch (R-CL658-1, PROVISIONAL). Hussain's own terminal (no
#: Claude Code session in the process chain) is allowed, as `actor_refusal` is.
BATCH_WRITER = "amos-assistant"
#: F160 / CL-1025 (2026-12-02): the words a RULING hold is written with. They said "RESEARCH ONLY to station 3
#: (ruling-blocked)" until this build, which Hussain had ruled the opposite of: a ruling-held cluster is built on
#: PROVISIONAL rulings by the four steps (ledger note 0766b79b), "a ruling never parks a build" (addendum 1483);
#: only a kept kind (`provisional_build.kept_kinds`) waits at the ask. The name is kept for its readers; no ';'
#: (the hand and start lines split on it).
RESEARCH_ONLY = ("RULING-HELD: research it by the four steps, then BUILD the recommendation PROVISIONAL "
                 "(fold_claim --provisional NOTE, READY on ask_readiness), only a kept kind waits at the ask")
#: CL-1025: the words every ruling hold was written with before, verbatim. READ ONLY: never written again; a
#: hand row carrying them is read, and printed, as `RESEARCH_ONLY` (the board is append-only, never rewritten).
LEGACY_RULING_HOLD = "RESEARCH ONLY to station 3 (ruling-blocked)"
#: CL-681: a hold that is NOT a ruling (ALONE's wave to itself; formerly the tier gate) has its own words, so a
#: session is never sent looking for a ruling already given (R2). Hand rows written before carry RESEARCH_ONLY.
ORDER_HOLD = "RESEARCH ONLY to station 3 (held by the build order, not by a ruling)"


#: F167 / CL-682: research a held hand does is lost at a clear if it lives in the session's scratchpad
CARRY_WORDS = ("commit the research note under research/ as you go and record it with "
               "`scripts/fix_loop.py progress --note`; a scratchpad does not survive a clear")


def hold_words(pick) -> str:
    """The research-only words for `pick`: a ruling hold or a build-order hold (CL-681)."""
    return ORDER_HOLD if getattr(pick, "hold", "ruling") == "order" else RESEARCH_ONLY


class DispatchRefused(Exception):
    """A dispatcher act the record does not allow; the words say why."""


# --------------------------------------------------------------------------
# the approved batch (R-CL658-1, provisional)
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Batch:
    batch_id: str
    on: str
    clusters: Tuple[str, ...]
    quote: str
    by: str
    why: str = ""


def batch_path(root=None) -> Path:
    return Path(root or REPO) / BATCH_REL


def read_rows(path) -> List[dict]:
    """Every row of a dispatcher record. Each line goes through
    `jsonl_rows.lines` (F98 / CL-732, CL-544 / CL-672): a hard stop's NUL run
    is split off, so the row a restarted writer appended straight onto it is
    read and the fragment the stop cut is dropped. A line with no NUL is
    unchanged, and garbage on it still refuses, named by its line number."""
    from adaptive_apex.governance import jsonl_rows as _jsonl_rows
    p = Path(path)
    if not p.exists():
        return []
    out = []
    with open(p, encoding="utf-8", errors="replace") as fh:
        for i, raw in enumerate(fh):
            for line in _jsonl_rows.lines([raw], str(p)):
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except ValueError as exc:     # a torn row is named, never skipped silently
                    raise DispatchRefused(f"{p}: row {i + 1} is not JSON ({exc})") from exc
    return out


def batches(rows: Iterable[dict]) -> Dict[str, Batch]:
    """{batch_id: Batch} of every approved batch not later withdrawn."""
    out: Dict[str, Batch] = {}
    for r in rows:
        if r.get("event") == "approved":
            out[r["batch_id"]] = Batch(r["batch_id"], r["on"], tuple(r["clusters"]),
                                       r["quote"], r["by"], r.get("why", ""))
        elif r.get("event") == "withdrawn":
            out.pop(r.get("batch_id"), None)
    return out


def current_batch(rows: Iterable[dict]) -> Optional[Batch]:
    """The NEWEST approved batch still standing, in ledger order, or None.
    One batch governs at a time: a new approval supersedes the last."""
    rows = list(rows)
    live = batches(rows)
    for r in reversed(rows):
        if r.get("event") == "approved" and r.get("batch_id") in live:
            return live[r["batch_id"]]
    return None


def batch_refusal(*, batch_id: str, on: str, clusters: Sequence[str], quote: str,
                  by: str, actor: Optional[str], known: Iterable[str],
                  existing: Iterable[str]) -> Optional[str]:
    """Pure: why a batch row may not be written, or None. `actor` is the
    OBSERVED Claude Code session running the act (None from Hussain's own
    terminal); `known` the board's cluster keys; `existing` batch ids."""
    if actor is not None and actor != BATCH_WRITER:
        return (f"a batch is written by {BATCH_WRITER} alone (R-CL658-1, provisional); "
                f"this act runs in the session named {actor!r}")
    if by != BATCH_WRITER and actor is not None:
        return f"--by must be {BATCH_WRITER}"
    if not batch_id or not on or not (quote or "").strip():
        return "a batch names its id, its date and Hussain's word VERBATIM (the quote)"
    if batch_id in set(existing):
        return f"batch {batch_id!r} already exists: a batch is never rewritten, approve a new one"
    if not clusters:
        return "a batch names at least one cluster"
    dup = sorted({c for c in clusters if list(clusters).count(c) > 1})
    if dup:
        return f"a cluster appears twice: {', '.join(dup)}"
    unknown = [c for c in clusters if c not in set(known)]
    if unknown:
        return f"not on the board (tools/fold_clusters.py): {', '.join(unknown)}"
    return None


def write_batch(path, *, batch_id: str, on: str, clusters: Sequence[str], quote: str,
                by: str, actor: Optional[str], known: Iterable[str], why: str = "") -> dict:
    from adaptive_apex.governance.locked_append import pair_lock
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with pair_lock(str(p)):
        rows = read_rows(p)
        why_not = batch_refusal(batch_id=batch_id, on=on, clusters=clusters, quote=quote, by=by,
                                actor=actor, known=known,
                                existing=[r.get("batch_id") for r in rows])
        if why_not:
            raise DispatchRefused(why_not)
        row = {"event": "approved", "batch_id": batch_id, "on": on, "clusters": list(clusters),
               "quote": quote, "by": by}
        if why:
            row["why"] = why
        with open_append(p, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row


def withdraw_batch(path, *, batch_id: str, on: str, by: str, why: str,
                   actor: Optional[str]) -> dict:
    from adaptive_apex.governance.locked_append import pair_lock
    if actor is not None and actor != BATCH_WRITER:
        raise DispatchRefused(f"a batch is withdrawn by {BATCH_WRITER} alone (R-CL658-1, provisional)")
    if not (why or "").strip():
        raise DispatchRefused("a withdrawal says why")
    p = Path(path)
    with pair_lock(str(p)):
        if batch_id not in batches(read_rows(p)):
            raise DispatchRefused(f"no standing batch {batch_id!r}")
        row = {"event": "withdrawn", "batch_id": batch_id, "on": on, "by": by, "why": why}
        with open_append(p, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row


# --------------------------------------------------------------------------
# is the session free
# --------------------------------------------------------------------------

def _window_end(h) -> Optional[str]:
    if h.state == "CLOSED":
        return h.closed_on
    if h.state == "WITHDRAWN":
        return (h.events[-1] if h.events else {}).get("on")
    return None


def closes_of(a, jobs: dict, hist: Sequence = ()) -> Tuple[list, list]:
    """CL-668: (the closes that belong to board hand `a`, the closes the record cannot place against it).
    `hist` is the cluster's assignments in board order (`assignments.fold`'s list); without it only `a` is known.

    A cluster can be handed more than once, so matching a close by cluster key reads an earlier hand's close as a
    later hand's (F160#1's CLOSED close freed F160#2 on 2026-11-12, and the first live hand followed). The rule:
      * a close naming a hand (`Job.hand`, written at submit since CL-668) belongs to that hand only;
      * a close naming none (written before; a re-run is placed as its original) belongs to the ONE hand of its
        cluster held by its own SESSION whose window, hand date to close or withdrawal date, contains its submit
        date. `close_queue.submit` refuses all but the owner, and the board writes a close when it FINISHES, so
        the true hand is always among those. Two such hands cannot be told apart, because the board's hand rows
        carry a date and no time (261 of 261 on 2026-11-12). That close is returned UNPLACED and counts for no
        hand (fail-closed: the session reads busy, and says why). None: it is no hand's."""
    mine, unplaced = [], []
    hands = list(hist) or [a]
    by_id = {j.id: j for j in jobs.values()}
    for j in jobs.values():
        if j.cluster != a.cluster:
            continue
        if j.hand:
            if j.hand == a.key:
                mine.append(j)
            continue
        src, seen = j, set()
        while src.rerun_of and src.rerun_of in by_id and src.id not in seen and not src.hand:
            seen.add(src.id)
            src = by_id[src.rerun_of]
        if src.hand:
            if src.hand == a.key:
                mine.append(j)
            continue
        day = (src.submitted or "")[:10]
        fits = [h for h in hands if h.session == src.session and h.handed_on <= day
                and (_window_end(h) is None or day <= _window_end(h))]
        if a in fits:
            (mine if len(fits) == 1 else unplaced).append(j)
    return mine, unplaced


def hand_busy(a, hist, jobs: dict, open_of=None) -> Optional[str]:
    """None when OPEN hand `a` has a close of its own QUEUED, RUNNING or CLOSED (handed back), else the words
    saying why it is still the session's work. The one per-hand reading behind `freedom` and `building`.

    F265 / CL-1001, R-CL1001-1 option A, R1 (PROVISIONAL, research/R-CL1001-1-stale-close-authority.md): an active
    close whose rows are open does not hand the work back. The close is certain to fail R, and building the rows is
    the owner's work: the hand reads busy, so no second hand goes to the owner meanwhile (`freedom`,
    `assignments.hand`), and an owner who also holds another busy hand shows in `extra_hands`, the case where the
    stale close is cancelled and its hand released (REOPEN_ROUTE).

    F160 / CL-1046: WHICH rows are open is read NOW where the caller can read them. `open_of(cluster)` -> the
    cluster's rows open now (`open_rows_reader`, `live_open_of`), None when unread. `Job.stale` is only the
    runner's snapshot from the close's last turn, cleared at its next turn, so it named rows folded since: A5's
    F160 (-269) and A3's F142 (-274) read busy on 2026-12-03 while `close_queue.cancel_refusal` read them "no
    longer stale". With rows read: busy while a close of its own is active and a row is open (the rows named are
    the ones open now, a row joined after the snapshot included, `held_reading`'s REOPENED), free once they fold.
    Without a reader, or an unread one: the snapshot, fail-closed, as before (unread is never read as folded)."""
    from adaptive_apex.governance import close_queue as CQ
    mine, _unplaced = closes_of(a, jobs, hist)
    active = sorted((j for j in mine if j.state in CQ.ACTIVE), key=lambda j: j.submitted or "")
    rows_now = open_of(a.cluster) if (open_of is not None and active) else None
    if rows_now is not None:
        j, rows = active[-1], sorted({str(r).replace("CL-", "") for r in rows_now}, key=_rowkey)
    else:
        stale = [j for j in active if j.stale]
        j, rows = (stale[-1], sorted(set(stale[-1].stale), key=_rowkey)) if stale else (None, [])
    if rows:
        named = ", ".join(f"CL-{r}" for r in rows)
        return (f" ({REOPENED}: its close {j.id} is {j.state} while {named} "
                f"{'is' if len(rows) == 1 else 'are'} open; the owner builds them and the close keeps its "
                "place, CL-1001)")
    return _hand_busy_by_closes(a, hist, jobs)


def _hand_busy_by_closes(a, hist, jobs: dict) -> Optional[str]:
    """`hand_busy` read from the closes' states alone, as before F265's R1: `close_standing` reads this, so a stale
    close still names its joined rows on the start lines."""
    from adaptive_apex.governance import close_queue as CQ
    mine, unplaced = closes_of(a, jobs, hist)
    if any(j.state in CQ.ACTIVE for j in mine):
        return None
    last = max(mine, key=lambda j: j.submitted or "", default=None)
    if last is not None and last.state == CQ.DONE and last.outcome in (CQ.CLOSED, CQ.ALREADY):
        return None                      # closed; the board catches up at the close's own write
    if last is not None and last.state == CQ.DONE:
        return f" (its close came back {last.outcome}: the owner acts on it)"
    if unplaced:
        return (f" (no close submitted for this hand; {', '.join(j.id for j in unplaced)} "
                "cannot be placed against it, CL-668)")
    return " (no close submitted for this hand)"


def building(state: dict, jobs: dict, open_of=None) -> set:
    """CL-670: the clusters whose OPEN hand is still being built (`hand_busy` is not None), whoever holds it.
    `open_of`: the rows open now (CL-1046, `hand_busy`)."""
    return {k for k, hist in state.items()
            if hist and hist[-1].state == "OPEN" and hand_busy(hist[-1], hist, jobs, open_of) is not None}


def freedom(session: str, state: dict, jobs: dict, open_of=None) -> Tuple[bool, str]:
    """(free, why) for `session`. `state` is `assignments.fold`'s; `jobs` is
    `close_queue.fold`'s. A session is FREE when every OPEN hand it holds has
    its close submitted and not yet come back red: the queue event is what
    frees a session (the research's design, section 3). A close counts for a
    hand only by `closes_of` (CL-668), never by cluster key alone. `open_of`: the rows open now (CL-1046)."""
    busy = busy_hands(session, state, jobs, open_of)
    if busy:
        return False, f"{session} still holds {', '.join(k + why for k, why in busy)}"
    return True, f"{session} holds no open hand without a submitted close"


def busy_hands(session: str, state: dict, jobs: dict, open_of=None) -> List[Tuple[str, str]]:
    """F191 / CL-730: (hand key, why) for every OPEN hand `session` holds that `hand_busy` reads as still its
    work. Empty = free. The one reading behind `freedom`, `assignments.hand`'s refusal and the nightly's
    EXTRA_HANDS, so the rule (one cluster per context, CL-692 / R-CL667-1) cannot read two ways. `open_of`: the
    cluster's rows open now (CL-1046, `hand_busy`); None reads the runner's stale snapshot, as before."""
    out = []
    for key, hist in sorted(state.items()):
        a = hist[-1] if hist else None
        if a is None or a.state != "OPEN" or a.session != session:
            continue
        why = hand_busy(a, hist, jobs, open_of)
        if why is not None:
            out.append((a.key, why))
    return out


#: F265 / CL-1001: the words a REOPENED cluster's skip and proposal carry, the route that returns it to the pool.
REOPENED = "REOPENED"
REOPEN_ROUTE = ("its stale close is skipped by the runner (CL-1001); the owner builds the open rows when free and "
                "the close keeps its place; if the owner is busy elsewhere, amos-assistant cancels the close "
                "(tools/close_queue.py cancel, refused while the register's two copies disagree) and releases the "
                "hand (tools/assignments.py release), and the successor's close keeps the cancelled one's place "
                "(R-CL1001-1 option A, PROVISIONAL)")


def _rowkey(r) -> Tuple[int, str]:
    s = str(r).replace("CL-", "")
    return (int(s) if s.isdigit() else 0, s)


def held_reading(a, hist, jobs: dict, open_rows: Optional[Sequence[str]]) -> Tuple[str, str]:
    """Pure (F265 / CL-1001). (kind, words) for OPEN hand `a`, read from its OWN closes (`closes_of`) AND the
    cluster's open rows now, never from the OPEN state alone:
      REOPENED     a close of its own is QUEUED or RUNNING while rows are open: the close is certain to fail R and
                   the open rows are work nobody is building;
      CLOSING      a close of its own is active and no row is open;
      IN_PROGRESS  no active close and rows are open: the holder's build;
      CLOSE_OWED   no active close and no row open: folded, the close not submitted (or it came back red);
      UNREAD       the open rows could not be read: the hand reads as OPEN, as before."""
    from adaptive_apex.governance import close_queue as CQ
    mine, _unplaced = closes_of(a, jobs, hist)
    act = sorted((j for j in mine if j.state in CQ.ACTIVE), key=lambda j: j.submitted or "")
    if open_rows is None:
        return "UNREAD", f"OPEN to {a.session} (its open rows could not be read)"
    rows = sorted({str(r).replace("CL-", "") for r in open_rows}, key=_rowkey)
    named = ", ".join(f"CL-{r}" for r in rows)
    if act and rows:
        j = act[-1]
        return REOPENED, (f"OPEN to {a.session}, {REOPENED}: its close {j.id} is {j.state} while {named} "
                          f"{'is' if len(rows) == 1 else 'are'} open, so it is certain to fail R; {REOPEN_ROUTE}")
    if act:
        return "CLOSING", f"OPEN to {a.session}, closing: {act[-1].id} is {act[-1].state} and no row is open"
    if rows:
        return "IN_PROGRESS", f"OPEN to {a.session}, in progress: {named} open, no close of its own active"
    return "CLOSE_OWED", (f"OPEN to {a.session}, every row folded and no close of its own active: "
                          f"the close is owed{(hand_busy(a, hist, jobs) or '').rstrip()}")


def held_readings(state: dict, jobs: dict, open_of) -> Dict[str, Tuple[str, str]]:
    """F265 / CL-1001: cluster -> `held_reading` for every cluster whose last hand is OPEN. `open_of(key)` is the
    cluster's open rows now, None when unread or the cluster is not on the board."""
    out = {}
    for k, hist in state.items():
        a = hist[-1] if hist else None
        if a is not None and a.state == "OPEN":
            out[k] = held_reading(a, hist, jobs, open_of(k))
    return out


#: F238 / CL-1683: what a finished cluster reads when its rows are built and fold-noted but no close settled them.
RELEASED_CLOSE_OWED = "CLOSE OWED"


def _owed_since(hist) -> str:
    """The date (YYYY-MM-DD) of the cluster's newest board event, or "" for a cluster never handed."""
    if not hist:
        return ""
    ons = [str(e.get("on") or "")[:10] for a in hist for e in (getattr(a, "events", None) or [])]
    ons = [o for o in ons if len(o) == 10]
    return max(ons) if ons else str(getattr(hist[-1], "handed_on", "") or "")[:10]


def _days(since: str, on: str) -> Optional[int]:
    import datetime as _dt
    try:
        return (_dt.date.fromisoformat(on[:10]) - _dt.date.fromisoformat(since[:10])).days
    except (TypeError, ValueError):
        return None


@dataclass(frozen=True)
class OwedClose:
    """F238 / CL-1683: one finished cluster whose close is owed and positioned nowhere (`owed_closes`)."""
    key: str
    rows: Tuple[str, ...]                  # "CL-n", the rows the fold note ALONE disposes
    last: str                              # "A4 CLOSED", or "" when never handed
    since: str                             # YYYY-MM-DD of its newest board event, or ""
    age: Optional[int]                     # days from `since` to the threaded date, or None
    builder: Optional[Tuple[str, str]]     # (session, hand date), `assignments.builder_from`'s

    def words(self) -> str:
        """The long form, for `pick_next`'s skipped line and `propose_batch`'s excluded line."""
        last = f"last hand {self.last}" if self.last else "never handed"
        if self.since:
            last += f" {self.since}" + (f", {self.age} day{'' if self.age == 1 else 's'} ago"
                                        if self.age is not None else "")
        by = (f"built by {self.builder[0]} (handed {self.builder[1]})" if self.builder else
              "no builder's report on record, so a close-only hand is refused: the coordinator routes it")
        return (f"{RELEASED_CLOSE_OWED}: {', '.join(self.rows)} built and fold-noted, never closed ({last}, no close "
                f"active); {by}; a close-only hand by {BATCH_WRITER} runs its close (addendum 7, CL-1683)")

    def brief(self) -> str:
        """The short form, one per cluster on `close_owed_line`."""
        age = f"{self.age}d" if self.age is not None else (self.since or "age unread")
        by = f"built by {self.builder[0]}" if self.builder else "NO BUILDER ON RECORD"
        return f"{self.key} ({age}; {', '.join(self.rows)}; {by})"


def owed_closes(owed: Dict[str, Sequence[str]], state: dict, jobs: dict,
                builder=None, on: Optional[str] = None) -> Dict[str, OwedClose]:
    """Pure (F238 / CL-1683). cluster -> `OwedClose`, for every cluster in `owed` (`fold_clusters.close_owed`: every
    row folded, and some rows folded by the committed fold note ALONE, their `CL_DISPOSITION` never written) that
    no hand holds OPEN and no close of the cluster's is QUEUED or RUNNING. Nothing is positioned to settle those
    rows: the 2026-12-22 stale sweep cancelled their closes (R-CL1001-1 option A) or the hand was released without
    one, and the board read the cluster `done`, so the dispatcher never offered it again and the close's checks
    never ran on the build (38 clusters measured 2026-12-24, research/data/R-SWEEPSETTLE/).

    An OPEN hand is `held_reading`'s (its own CLOSE_OWED kind); an active close is the close's. `builder(key)` is
    `assignments.builder_from`'s (session, date) or None, named so the close-only hand (addendum 7) can be made:
    none on record means `assignments.hand --close-only` refuses, and the words say so.

    `on` (YYYY-MM-DD, threaded, never the wall clock: S8) gives the AGE, the days since the cluster's newest board
    event (amos-assistant, 2026-12-24: a close owed must never sit unnamed, so its age is said where the
    coordinator reads it, `close_owed_line`). None: no age."""
    from adaptive_apex.governance import close_queue as CQ
    active = {getattr(j, "cluster", None) for j in (jobs or {}).values()
              if getattr(j, "state", None) in CQ.ACTIVE}
    out: Dict[str, OwedClose] = {}
    for key, rows in owed.items():
        hist = state.get(key) or []
        if (hist and hist[-1].state == "OPEN") or key in active:
            continue
        since = _owed_since(hist)
        b = builder(key) if builder is not None else None
        out[key] = OwedClose(
            key=key, rows=tuple(f"CL-{str(r).replace('CL-', '')}" for r in sorted(rows, key=_rowkey)),
            last=f"{hist[-1].session} {hist[-1].state}" if hist else "", since=since,
            age=_days(since, on) if (on and since) else None,
            builder=tuple(b) if b else None)
    return out


def released_close_owed(owed: Dict[str, Sequence[str]], state: dict, jobs: dict,
                        builder=None, on: Optional[str] = None) -> Dict[str, str]:
    """Pure (F238 / CL-1683). `owed_closes`, each as its words: what `pick_next` and `propose_batch` print."""
    return {k: o.words() for k, o in owed_closes(owed, state, jobs, builder=builder, on=on).items()}


def close_owed_line(owed: Dict[str, OwedClose]) -> Optional[str]:
    """Pure (F238 / CL-1683). The ONE line the coordinator's session start prints while any cluster owes a close
    nothing is positioned to run, each with its age, oldest first; None when none does. Asked by amos-assistant,
    2026-12-24, so a cancelled close can never strand a build unnamed. Short per cluster, so the hook's budget
    (`session_start.fit`) is not spent on it: 29 clusters measured 2026-12-24 read about 2,000 characters."""
    if not owed:
        return None
    keys = sorted(owed, key=lambda k: (-(owed[k].age if owed[k].age is not None else -1), k))
    return (f"{RELEASED_CLOSE_OWED} ({len(keys)}): built and fold-noted, never closed, no hand OPEN and no close "
            f"active; for {BATCH_WRITER} to hand close-only (addendum 7, CL-1683), oldest first: "
            + "; ".join(owed[k].brief() for k in keys))


def read_close_owed(on: str, *, live=None, assign_root=None) -> Dict[str, OwedClose]:
    """IO (F238 / CL-1683): `owed_closes` over the live register, board and close queue, for the start hook. `on`
    is the caller's date (S8). Raises on an unreadable record; the hook names it in its unread list."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import close_queue as CQ
    from adaptive_apex.governance import live_root as LR
    live = Path(live) if live is not None else Path(LR.live_root(REPO))
    fc = _tools_module("fold_clusters")      # CL-731: the board module, never handoff_check's
    with fc.one_read():
        owed_rows = fc.close_owed()
    if not owed_rows:
        return {}
    state = AS.fold(AS._rows(AS.ledger_path(assign_root)))
    jobs = CQ.fold(CQ.read(CQ.record_path(live)))
    recs = AS.handoffs(assign_root)
    return owed_closes(owed_rows, state, jobs, on=on,
                       builder=lambda k: AS.builder_from(state.get(k) or [], recs, k))


@dataclass
class Proposal:
    """F265 / CL-1001: a DRAFT batch, never an approval: what may be put to Hussain and what is left out, why."""
    available: List[Tuple[str, str, str]] = field(default_factory=list)   # (key, kind, words), in build order
    excluded: List[Tuple[str, str]] = field(default_factory=list)         # (key, reason)
    finished: int = 0


def propose_batch(keys: Sequence[str], waves: Sequence[Sequence[str]], *, blocked: Dict[str, List[str]],
                  finished: Iterable[str], held: Dict[str, Tuple[str, str]],
                  pooled: Optional[Dict[str, str]] = None, deferred: Optional[Dict[str, List[str]]] = None,
                  disputed: Optional[Dict[str, List[str]]] = None,
                  researched: Optional[Dict[str, List[str]]] = None,
                  open_of=None, parked: Optional[Dict[str, str]] = None,
                  owed: Optional[Dict[str, str]] = None) -> Proposal:
    """Pure (F265 / CL-1001). The batch the coordinator puts to Hussain, drafted from the register (`keys`, the
    board; `open_of`, its open rows) and `waves_view` (`waves`, `blocked`), with every cluster left out NAMED with
    its reason. Hand-drafting from assignment state left out every cluster OPEN to anyone, so 26 of 28 with a
    queued close and newly joined rows were read as owned (measured 2026-11-30, vault CL-1001).

    `held` is `held_readings`: a REOPENED cluster is AVAILABLE (kind REOPENED, its words naming the stale close and
    the route back to the pool); any other OPEN hand is excluded with its own reading (in progress, closing, close
    owed). Kinds: BUILD (ready in `waves`), REOPENED, RESEARCH (ruling-blocked, no recorded note citing every open
    row), and none other. Excluded: pooled, deferred, disputed, held, researched (waiting only on rulings), and a
    cluster with no open row that is not finished. Finished clusters are counted, not listed. A cluster PARKED at
    its release (`parked`, CL-1035) is excluded with its words until the record moves. A finished cluster whose
    close is OWED and positioned nowhere (`owed`, `released_close_owed`, F238 / CL-1683) is excluded with its
    words, never counted finished: no build is put to him, and the coordinator sees the close it owes."""
    pooled, deferred, disputed = dict(pooled or {}), dict(deferred or {}), dict(disputed or {})
    parked = dict(parked or {})
    owed = dict(owed or {})
    researched, finished = dict(researched or {}), set(finished)
    rank = {k: (n, i) for n, w in enumerate(waves, 1) for i, k in enumerate(w)}
    out = Proposal()
    avail = []
    for pos, key in enumerate(keys):
        rows = open_of(key) if open_of is not None else None
        if key in owed:                                  # CL-1683: before `finished`, which it is a part of
            out.excluded.append((key, owed[key]))
            continue
        if key in finished:
            out.finished += 1
            continue
        kind, words = held.get(key, ("", ""))
        if key in pooled:
            out.excluded.append((key, f"POOLED by his ruling ({pooled[key]})"))
        elif key in disputed:
            out.excluded.append((key, f"{DISPUTED} ({'; '.join(disputed[key])})"))
        elif key in deferred:
            out.excluded.append((key, f"DEFERRED by his ruling ({', '.join(deferred[key])})"))
        elif key in held and kind != REOPENED:
            out.excluded.append((key, words))
        elif key in parked and key not in held:          # CL-1035
            out.excluded.append((key, parked[key]))
        elif kind == REOPENED:
            extra = (f"; ruling-held by {', '.join(blocked[key])}: four steps, then a PROVISIONAL build (CL-1025)"
                     if key in blocked else "")
            avail.append(((0, rank.get(key, (len(waves) + 1, pos))), key, REOPENED, words + extra))
        elif key in blocked and key in researched:
            out.excluded.append((key, f"{RESEARCHED} ({', '.join(researched[key])}): waits only on "
                                      f"{', '.join(blocked[key])}"))
        elif key in blocked:
            avail.append(((2, (0, pos)), key, "RESEARCH",       # CL-1025: the kind's name kept for its readers
                          f"ruling-held by {', '.join(blocked[key])}: four steps, then a PROVISIONAL build"))
        elif key in rank:
            avail.append(((1, rank[key]), key, "BUILD", f"ready, wave {rank[key][0]}"))
        else:
            out.excluded.append((key, "no open row" if not rows else "not in the build waves"))
    out.available = [(k, kind, w) for _o, k, kind, w in sorted(avail, key=lambda t: t[0])]
    return out


def proposal_lines(p: Proposal) -> List[str]:
    """F265 / CL-1001: the draft as `tools/dispatch.py batch propose` prints it."""
    out = [f"DRAFT BATCH (not approved; for amos-assistant to put to Hussain): {len(p.available)} available, "
           f"{len(p.excluded)} excluded, {p.finished} finished"]
    out += [f"  {kind:<8} {k}: {w}" for k, kind, w in p.available]
    out.append("EXCLUDED, with the reason:")
    out += [f"  {k}: {why}" for k, why in p.excluded]
    out.append("clusters: " + " ".join(k for k, _kind, _w in p.available))
    return out


def extra_hands(state: dict, jobs: dict, open_of=None) -> Dict[str, List[str]]:
    """F191 / CL-730: session -> its busy hand keys, for every session holding MORE than one. A hand written
    before the writer refused (2026-11-16: A2, A7 and A10 held three each) or around it shows here. `open_of`: the
    rows open now (CL-1046)."""
    sessions = {h[-1].session for h in state.values() if h and h[-1].state == "OPEN"}
    out = {}
    for s in sorted(sessions):
        busy = busy_hands(s, state, jobs, open_of)
        if len(busy) > 1:
            out[s] = [k for k, _ in busy]
    return out


# --------------------------------------------------------------------------
# the pick: the next approved cluster in --waves order
# --------------------------------------------------------------------------

@dataclass
class Pick:
    cluster: Optional[str]
    wave: Optional[int] = None
    research_only: bool = False
    hold: str = "ruling"               # CL-681: "ruling" or "order", which words a research-only hand carries
    blocked_by: List[str] = field(default_factory=list)
    skipped: List[Tuple[str, str]] = field(default_factory=list)
    why: str = ""
    #: CL-751: READY clusters OUTSIDE the batch, in build order. Named for the coordinator, never handed
    #: (R-CL658-1, RATIFIED, dated note under addendum 1151: "the dispatcher never hands outside it").
    outside: List[str] = field(default_factory=list)
    #: F247 / CL-947: handed for a PROVISIONAL build past its open ruling (Hussain, ledger 0766b79b)
    provisional: bool = False


#: CL-751: the skip words for a ruling-blocked cluster whose every open row a recorded research note cites.
RESEARCHED = "researched on record"


def cites_row(text: str, row: str) -> bool:
    """Pure (CL-751). Does `text` cite register row `row` ("401", "04") by its own id: CL-401 or CL401, leading
    zeros free, never as part of a longer id (CL-4010, CL-1401, XCL-401)?"""
    import re
    num = str(row).lstrip("0") or "0"
    pat = (r"(?<![A-Za-z0-9])CL-?0*" + re.escape(num) + r"(?!\d)") if num.isdigit() else \
        (r"(?<![A-Za-z0-9])CL-?" + re.escape(str(row)) + r"(?![A-Za-z0-9])")
    return re.search(pat, text or "") is not None


def researched_clusters(rows_of: Dict[str, Sequence[str]], notes_of: Dict[str, Sequence[str]],
                        read) -> Dict[str, List[str]]:
    """Pure (CL-751). cluster key -> its recorded notes, for every cluster whose EVERY open row (`rows_of`) is
    cited by at least one of its recorded notes (`notes_of`, the fix loop's `hand_research` record), the text read
    with `read(path)` (None: the note is absent, and counts as absent, never as present).

    Per ROW, not per cluster: a row that joined after the note re-opens the research offer (F11's CL-782,
    measured 2026-11-18). A citation is not a reading of the note's depth; the skip names the notes, so a
    wrong skip is visible (research/R-CL751-CL822-dispatch-idle-hands.md, pre-mortem 1)."""
    out: Dict[str, List[str]] = {}
    for key, rows in rows_of.items():
        notes = list(notes_of.get(key) or [])
        rows = [str(r) for r in rows]
        if not rows or not notes:
            continue
        text = "\n".join(t for t in (read(n) for n in notes) if t)
        if text and all(cites_row(text, r) for r in rows):
            out[key] = notes
    return out


def pick_next(batch: Optional[Batch], waves: Sequence[Sequence[str]], *,
              blocked: Dict[str, List[str]], finished: Iterable[str],
              held: Dict[str, str], known: Iterable[str],
              tiers: Optional[Dict[str, int]] = None, alone: Iterable[str] = (),
              building: Iterable[str] = (), gate: Optional[Dict[int, Sequence[int]]] = None,
              deferred: Optional[Dict[str, List[str]]] = None, trading=None,
              researched: Optional[Dict[str, List[str]]] = None,
              pooled: Optional[Dict[str, str]] = None,
              disputed: Optional[Dict[str, List[str]]] = None,
              provisional: Optional[Dict[str, str]] = None,
              held_why: Optional[Dict[str, Tuple[str, str]]] = None,
              parked: Optional[Dict[str, str]] = None,
              owed: Optional[Dict[str, str]] = None) -> Pick:
    """Pure. The first cluster of `batch` in build-wave order that is on the
    board, not finished, not OPEN to any session (`held`: key -> session) and
    READY. When no batch cluster is ready, the first ruling-blocked one is
    offered as a ruling hold (`RESEARCH_ONLY`'s words; until CL-1025 they said research only to station 3, which
    Hussain had ruled the opposite of: the four steps, then a PROVISIONAL build, ledger 0766b79b). Never a
    cluster outside the batch. `waves` is `build_waves` as lists of keys.

    The two gates `--waves` prints (CL-669, CL-670; `research/R-CL667-dispatch-on-submit.md` H10, H11), applied
    when `tiers` is given (`read_world` always gives it, pinned by a test):
      * TIER GATE (Hussain 2026-10-06, `fold_clusters.TIER_GATE`): a cluster of a gated tier is not handed for
        BUILD while any READY cluster (in `waves`) of a tier it waits on is unfinished, held or not; it is offered
        research only, naming them. The gate gates builds only, as `build_waves` reads the ruling.
      * ALONE, a wave to itself: while an `alone` cluster is `building` (its OPEN hand has no close of its own
        submitted), nothing else is handed for build, only research. The alone cluster itself is handed when its
        turn comes: its CLAIM (`fold_claims.decide`) waits on every active holder, and with no NEW hand made the
        builds in flight finish and release, so the wait is bounded. Gating its hand on "nothing else building"
        was refuted by the live board: 55 open hands, many stale, against 2 claims held (H11 amended).

    DEFERRED (CL-703): a cluster in `deferred` (key -> its rows, `deferred_clusters`) is one whose every open
    row he ruled while holding its question to a named later occasion. It is skipped, for build AND for
    research: research-only is the hand for a question waiting on him NOW, and this one he stood down
    (R-CL221-1 (iv), addendum 1060). It comes back when the record changes, never on a reading of ours.

    TRADING ORDER (F168 / CL-683, R-CL683-1, ledger note under addendum 1251): `trading` is
    `trading_constraint.order_for`'s reading, or None while no weekly record exists, when the order above stands
    unchanged (the ruling's part 4). Given, it sorts AHEAD of the tier and wave order, for build and for research
    alike: clusters on today's CONSTRAINT first, then, while the pipeline share of hands is under the floor,
    trading-pipeline clusters before estate ones. A priority, not a block: it never holds a cluster back.

    RESEARCHED (F160 / CL-751): a ruling-blocked cluster in `researched` (key -> its notes, `researched_clusters`)
    has every open row cited by a recorded research note: it is skipped, named with its notes and the rulings it
    waits on, never handed again for research already done. None (a caller with no research record) offers it.

    THE HOLD THAT STOPS THE BATCH IS THE REASON (F160 / CL-822): a READY cluster held back by a building ALONE
    cluster is offered (research only, the build-order hold) BEFORE any ruling-blocked cluster: it builds the moment
    the ALONE hand closes, where a ruling-blocked one stops at station 3; and its why names the ALONE cluster.

    DISPUTED (F238 / CL-890): a cluster in `disputed` (key -> one line per row, `RegisterCopies.by_cluster`) holds
    a fault row that reads one way in the vault working copy and another at the vault's HEAD. It is skipped, for
    build and for research, and never named OUTSIDE: which copy is right cannot be read from the bytes, and a hand
    is a session's whole window. It comes back the moment the two copies agree.

    OUTSIDE (CL-751): every READY cluster outside the batch, not held, not finished, is named on `Pick.outside`
    in build order, and in the why when nothing is handed. Named, never handed (R-CL658-1, ratified).

    POOLED (F160 / CL-911): a cluster in `pooled` (key -> where his word is on the record, from the board's
    `pooled` event, `assignments.fold_pooled`) is one HUSSAIN took out of the hand. It is skipped for build AND
    for research, held or not, in the batch or outside it, until an `unpooled` event ends it: a release is not a
    pooling and a pooling is not a release. While it is pooled it holds nothing else back either: a pooled ALONE
    cluster whose last hand is still OPEN (its release owed) is not read as building. When nothing is left to
    hand, the why names the pooled clusters, so the occasion he pooled them for is in front of the coordinator.
    None (a caller with no board) pools nothing.

    PROVISIONAL (F247 / CL-947, Hussain's direction, ledger 0766b79b): a ruling-blocked, RESEARCHED cluster in
    `provisional` (key -> the READY notes it is admitted on, `provisional_build.admit`, outside the three kinds he
    kept) is handed for a PROVISIONAL BUILD instead of skipped: after every READY cluster, before any hold or
    research-only offer, and held back like any build while an ALONE cluster is building. None admits nothing.

    PARKED (F160 / CL-1035): a cluster in `parked` (key -> its words, `assignments.parked_reading`) was RELEASED
    naming what every open row waits on (his act, a ruling, a row, a peer cluster), and nothing on the record has
    moved since. It is skipped for build and research, never named OUTSIDE, and named in the why when nothing is
    left to hand, with the release that parked it, so a wake nobody recorded stays in front of the coordinator
    (the lost-wakeup risk, research/R-CL1035-parked-release.md). Unlike a pooling it needs no word of his and
    ends by itself: any later board event on the cluster, a row joining or folding, a named row closed or
    ruled, a named cluster finished. None (a caller with no board) parks nothing."""
    if batch is None:
        return Pick(None, why="no approved batch stands: the dispatcher hands nothing outside one")
    finished, known = set(finished), set(known)
    alone, building = set(alone), set(building)
    deferred = dict(deferred or {})
    researched = dict(researched or {})
    pooled = dict(pooled or {})
    disputed = dict(disputed or {})
    provisional = dict(provisional or {})
    parked = {k: w for k, w in dict(parked or {}).items() if k not in pooled}    # CL-1035: a pooling reads first
    owed = dict(owed or {})                         # F238 / CL-1683: finished, its close owed, positioned nowhere
    prov: List[str] = []
    in_batch = set(batch.clusters)
    outside = [k for w in waves for k in w
               if k not in in_batch and k not in held and k not in finished and k not in deferred
               and k not in blocked and k not in pooled and k not in disputed and k not in parked]
    gate = {} if tiers is None else dict(gate if gate is not None else {3: (1, 2)})
    tiers = tiers or {}
    rank = {k: (n, i) for n, w in enumerate(waves, 1) for i, k in enumerate(w)}
    skipped: List[Tuple[str, str]] = []
    ready: List[Tuple[Tuple[int, int], str]] = []
    research: List[str] = []
    for pos, key in enumerate(batch.clusters):
        if key not in known:
            skipped.append((key, "not on the board"))
        elif key in owed:                               # CL-1683: before `done`; no build to hand, a close owed
            skipped.append((key, owed[key]))
        elif key in finished:
            skipped.append((key, "done"))
        elif key in pooled:                             # CL-911: before `held`, so a hand still OPEN is named
            skipped.append((key, f"POOLED by his ruling ({pooled[key]}): never handed by the dispatcher, "
                                 f"{BATCH_WRITER} hands it after an `unpool` with his word (CL-911)"
                                 + (f"; its hand is still OPEN to {held[key]} and its release is owed"
                                    if key in held else "")))
        elif key in held:
            # F265 / CL-1001: the hand's reading (`held_readings`), never the OPEN state alone; a REOPENED cluster
            # is still not handed here, because the board refuses a second hand while one is OPEN (`assignments.hand`)
            skipped.append((key, (held_why or {}).get(key, ("", f"OPEN to {held[key]}"))[1]))
        elif key in parked:                             # CL-1035: released naming its waits, record unmoved
            skipped.append((key, parked[key]))
        elif key in disputed:
            skipped.append((key, f"{DISPUTED} ({'; '.join(disputed[key])}): not handed until they agree"))
        elif key in deferred:
            skipped.append((key, f"DEFERRED to an occasion by his ruling ({', '.join(deferred[key])}): "
                                 "neither built nor researched until he takes it up again"))
        elif key in blocked and key in researched and key in provisional:
            prov.append(key)
        elif key in blocked and key in researched:
            skipped.append((key, f"{RESEARCHED} ({', '.join(researched[key])} cites every open row): "
                                 f"waits only on {', '.join(blocked[key])}, nothing to hand until he rules"))
        elif key in blocked:
            research.append(key)
        elif key in rank:
            ready.append((rank[key], key))
        else:
            skipped.append((key, "not in the build waves (no open row)"))
    held_back: Dict[str, List[str]] = {}
    alone_building = sorted(k for k in building if k in alone and k not in pooled)   # CL-911
    # THE TIER ORDER IS A PRIORITY, NOT A BLOCK - RULED by Hussain 2026-11-12 (dated note under addendum 1169):
    # "it shouldnt block tier 3 till tier 1 and 2 are built ... tier 3 doesnt have to wait for 1 and 2 to finish
    # building but tier 1 and 2 should be delegated first". Every approved tier-1/2 cluster free to hand goes before
    # any gated tier; once none is left to hand, the gated tier is handed for BUILD at once, whatever is in flight.
    # It supersedes the block of 2026-10-06 as built for CL-669 and its two refinements of the same day.
    def first(key_):                                # CL-683: () when no weekly record exists
        return trading.key(key_) if trading is not None else ()

    def order(item):
        (wave_i, pos), key_ = item
        return first(key_) + (1 if tiers.get(key_, 0) in gate else 0, wave_i, pos)

    def trading_why(key_):
        w = trading.why(key_) if trading is not None else ""
        return f"; {w}" if w else ""

    for (wave, _), key in sorted(ready, key=order):
        if alone_building:
            held_back[key] = [f"{', '.join(alone_building)} is ALONE and building: a wave to itself"]
            continue
        lower = tiers.get(key, 0) in gate and any(tiers.get(k, 0) not in gate for _r, k in ready)
        return Pick(key, wave=wave, skipped=skipped, outside=outside,
                    why=f"the first approved cluster in build order (wave {wave})"
                        + ("" if tiers.get(key, 0) not in gate or lower else
                           f"; no tier-1/2 cluster is left to hand, so tier {tiers.get(key)} is handed to build "
                           "(Hussain 2026-11-12: a priority, not a block)") + trading_why(key))
    for key in prov:                                # F247 / CL-947: after every READY cluster
        if alone_building:
            held_back[key] = [f"{', '.join(alone_building)} is ALONE and building: a wave to itself"]
            continue
        return Pick(key, provisional=True, blocked_by=list(blocked[key]), skipped=skipped, outside=outside,
                    why=f"a PROVISIONAL BUILD past {', '.join(blocked[key])} on {provisional[key]} (READY on the "
                        "four steps; Hussain's direction, ledger 0766b79b): claim it with --provisional, record "
                        "each ruling as PROVISIONAL, he reviews it after" + trading_why(key))
    if held_back:                                   # CL-822: the hold that stops the batch, before a ruling's
        key = min((rank.get(k, (len(waves) + 1, 0)), k) for k in held_back)[1]
        return Pick(key, research_only=True, hold="order", blocked_by=list(held_back[key]), skipped=skipped,
                    outside=outside,
                    why=f"no approved cluster may be built now; {ORDER_HOLD}: {held_back[key][0]}")
    if research:
        key = min(enumerate(research), key=lambda t: first(t[1]) + (t[0],))[1]
        return Pick(key, research_only=True, blocked_by=list(blocked[key]), skipped=skipped, outside=outside,
                    why=f"no approved cluster is ready; {RESEARCH_ONLY} by "
                        f"{', '.join(blocked[key])}" + trading_why(key))
    n_res = sum(1 for k in batch.clusters if k in researched and k in blocked and k in known
                and k not in finished and k not in held and k not in deferred and k not in pooled)
    left = [k for k in batch.clusters if k in pooled and k in known and k not in finished]   # CL-911
    waiting = [f"{k} ({parked[k]})" for k in batch.clusters if k in parked and k in known
               and k not in finished and k not in held]                                       # CL-1035
    closes = [k for k in batch.clusters if k in owed and k in known]                          # CL-1683
    return Pick(None, skipped=skipped, outside=outside,
                why=f"batch {batch.batch_id} has nothing left to hand"
                    + (f"; {n_res} ruling-blocked cluster(s) researched and waiting only on rulings" if n_res else "")
                    + (f"; POOLED by his ruling and waiting on his word, for {BATCH_WRITER} to put to him: "
                       f"{', '.join(left)}" if left else "")
                    + (f"; PARKED, each until the record moves: {'; '.join(waiting)}" if waiting else "")
                    + (f"; {RELEASED_CLOSE_OWED}, built and never closed, for {BATCH_WRITER} to hand close-only "
                       f"(addendum 7, CL-1683): {', '.join(closes)}" if closes else "")
                    + (f"; READY OUTSIDE the batch, never handed (R-CL658-1, ratified), for amos-assistant to put "
                       f"to Hussain: {', '.join(outside)}" if outside else ""))


def deferred_clusters(clusters, live, deferred_ids, open_in) -> Dict[str, List[str]]:
    """Pure (CL-703). cluster key -> its open rows, for every cluster whose EVERY open row is DEFERRED
    (`rulings.deferred_ids`). A cluster with any other open row is still handed: the deferral holds one
    question, not the unrelated rows filed beside it, and its deferred row stays on `deferred_watch`."""
    out: Dict[str, List[str]] = {}
    for c in clusters:
        rows = [f"CL-{r}" for r in open_in(c, live)]
        if rows and all(r in deferred_ids for r in rows):
            out[c.key] = rows
    return out


# --------------------------------------------------------------------------
# the claim forecast: would its build-start claim wait NOW
# --------------------------------------------------------------------------

def _base(unit: str) -> str:
    path, sep, name = unit.partition("::")
    return os.path.basename(path.replace("\\", "/")) + (sep + name if sep else "")


@dataclass
class Forecast:
    verb: str                                  # claim | wait | yield
    holders: List[str] = field(default_factory=list)
    bookkeeping: List[str] = field(default_factory=list)
    note: str = ("a FORECAST at basename level from the cluster's open rows; the claim "
                 "taken at build start (tools/fold_claim.py) is the truth")


def forecast(claims_state, session: str, cluster: str, units: Iterable[str],
             bookkeeping: Iterable[str]) -> Forecast:
    """Pure. `fold_claims.decide` against the claims held NOW, with both sides
    reduced to basenames: `claim_units` names files by basename and the
    claims ledger by repo path. A basename shared by two files reads as a
    collision, the conservative direction. `bookkeeping` names the fold's
    shared files, whose holders the fold (not the build) will wait on."""
    from adaptive_apex.governance import fold_claims as FC
    st = FC.State(waiting=dict(claims_state.waiting))
    for k, h in claims_state.active.items():
        st.active[k] = FC.Holding(h.session, h.cluster, {_base(u) for u in h.units}, h.alone,
                                  seq=h.seq)
    want = {_base(u) for u in units}
    d = FC.decide(st, session, cluster, want)
    books = {os.path.basename(b) for b in bookkeeping}
    bk = sorted({f"{h.session}/{h.cluster} on {_base(u)}"
                 for h in claims_state.active.values()
                 if (h.session, h.cluster) != (session, cluster)
                 for u in h.units if _base(u).partition("::")[0] in books})
    return Forecast(d.verb, ["/".join(x) for x in d.holders], bk)


# --------------------------------------------------------------------------
# what the start hook prints (R-CL658-2, provisional)
# --------------------------------------------------------------------------

def dispatched_hands(events: Iterable[dict], session: str) -> List[dict]:
    """The `handed` rows of `session`'s OPEN hands that the dispatcher wrote."""
    from adaptive_apex.governance import assignments as AS
    evs = list(events)
    state = AS.fold(evs)
    out = []
    for key, hist in sorted(state.items()):
        a = hist[-1] if hist else None
        if a is None or a.state != "OPEN" or a.session != session:
            continue
        row = next((e for e in reversed(evs) if e.get("event") == "handed"
                    and e.get("cluster") == key and e.get("session") == session), None)
        if row is not None and DISPATCH_TAG in (row.get("why") or ""):
            out.append(row)
    return out


#: CL-897: the words a hand row's `why` names its ALONE holder with (`pick_next`'s build-order hold).
_ALONE_HOLDER = r"([A-Za-z0-9-]+(?:, [A-Za-z0-9-]+)*) is ALONE and building"
#: CL-897: the tier gate's hold was written with the RULING words before CL-681, and the gate itself was made a
#: priority, not a block, by Hussain on 2026-11-12 (dated note under addendum 1169): no such hold stands.
TIER_GATE_WORDS = "by the tier gate"


def hold_reading(row: dict, state: dict, jobs: dict, ruled: Dict[str, dict]) -> Tuple[str, str]:
    """Pure (CL-897). (the hold words that STAND now, a note saying what was re-read) for a `handed` row.

    The row's `why` is what was true at the hand. Read against the record as it stands:
      * a BUILD-ORDER hold names the ALONE cluster(s) that were building; it stands while any of them is still
        `building` (an OPEN hand with no close of its own submitted), and is RELEASED when none is;
      * a hold by the TIER GATE never stands: the gate was made a priority (2026-11-12);
      * a RULING hold names its rows; it is released when the board carries a `ruled` event, dated on or after
        the hand, for every one of them (`assignments.fold_ruled`, the assistant's record of his ruling);
      * a hold that names nothing readable stands as written, and the note says it was not re-read.
    Released is a reading for the session's first minute, never the grant: the claim taken at build start
    (`fold_claims.decide`, with the rulings queue) is still what decides."""
    import re
    from adaptive_apex.governance import assignments as AS
    why = row.get("why") or ""
    if ORDER_HOLD in why:
        m = re.search(_ALONE_HOLDER, why)
        if m is None:
            return ORDER_HOLD, "the hold is as written at the hand: it names no holder to read again"
        names = m.group(1).split(", ")
        live = [k for k in names if k in building(state, jobs)]
        if live:
            return ORDER_HOLD, f"read now: {', '.join(live)} is ALONE and still building"
        return "", (f"the build-order hold written at the hand NO LONGER STANDS: {', '.join(names)} is not "
                    "building now (released, closed or its close submitted), so this hand may be BUILT")
    written = next((w for w in (RESEARCH_ONLY, LEGACY_RULING_HOLD) if w in why), None)   # CL-1025: either words
    if written is not None:
        m = re.search(re.escape(written) + r" by ([^;]+)", why)
        by = m.group(1) if m else ""
        if TIER_GATE_WORDS in "by " + by:
            return "", ("the tier-gate hold written at the hand NO LONGER STANDS: the tier order is a priority, "
                        "not a block (Hussain 2026-11-12, dated note under addendum 1169)")
        rows = re.findall(r"CL-\d+", by)
        if not rows:
            return RESEARCH_ONLY, "the hold is as written at the hand: it names no row to read again"
        on = row.get("on") or ""
        done = {r: ruled[AS._norm(r)] for r in rows
                if AS._norm(r) in ruled and (ruled[AS._norm(r)].get("on") or "") >= on}
        if len(done) == len(rows):
            return "", ("the ruling hold written at the hand NO LONGER STANDS on the board's record: "
                        + ", ".join(f"{r} RULED (addendum {e.get('addendum')}, {e.get('on')})"
                                    for r, e in done.items())
                        + "; the claim at build start reads the rulings queue itself")
        return RESEARCH_ONLY, "read now: no ruling on the board's record for " + ", ".join(
            r for r in rows if r not in done)
    return "", ""


def close_standing(a, hist, jobs: dict):
    """Pure (CL-897). (the close that hands OPEN hand `a` back, rows added after its submit day, rows added ON
    its submit day), or (None, [], []) when `hand_busy` reads the hand as still the session's work.

    The board's rows carry a date and no time (`closes_of`), so a row added on the submit's own day cannot be
    ordered against the submit: it is returned apart, and the caller says so, never guesses."""
    from adaptive_apex.governance import close_queue as CQ
    if _hand_busy_by_closes(a, hist, jobs) is not None:     # F265 R1: a stale close still names its joined rows
        return None, [], []
    mine, _unplaced = closes_of(a, jobs, hist)
    active = [j for j in mine if j.state in CQ.ACTIVE]
    j = (max(active, key=lambda x: x.submitted or "") if active
         else max(mine, key=lambda x: x.submitted or "", default=None))
    if j is None:
        return None, [], []
    day = (j.submitted or "")[:10]
    keep = set(a.all_rows)
    later, same = [], []
    for e in a.events:
        if e.get("event") != "row_added" or e.get("row") not in keep:
            continue
        (later if (e.get("on") or "") > day else same if (e.get("on") or "") == day else []).append(e["row"])
    return j, list(dict.fromkeys(later)), list(dict.fromkeys(same))


def start_lines(events: Iterable[dict], session: Optional[str],
                batch_rows: Iterable[dict] = (), jobs: Optional[dict] = None,
                open_rows: Optional[Iterable[str]] = None) -> List[str]:
    """`YOUR NEXT CLUSTER` lines for the dispatched OPEN hands of `session`,
    else nothing: a session typed its hand in by the assistant reads its hands
    on the OPEN HANDS line, as before. Clauses, not commands (addendum 940).

    CL-897: with `jobs` (`close_queue.fold`'s, which both callers give), the lines are READ NOW:
      * a hand whose own close is QUEUED, RUNNING or CLOSED is not a cluster to begin; all of them go on ONE
        closing line, unless a row joined the hand after the submit, when the hand is printed with those rows;
      * the hold words are `hold_reading`'s, not the hand row's: a hold that no longer stands is said to be
        released, with what was read.
    Without `jobs` (the queue could not be read) every dispatched hand is printed with the words it was handed
    with, as before CL-897: unread is never read as released.

    F160 / CL-952 (R-CL897-1 amended to C7, research/R-CL911-CL897-four-step-redo.md): `open_rows`, the register's
    OPEN fault rows (`open_rows_now`, both copies unioned, "CL-N" or "N"), given by the two printers. A row that
    joined a SUBMITTED hand is printed as work only while it is open there; a hand whose joined rows are all
    closed goes on the closing line, with those rows named. It is a parameter, never read here, because this
    module is in the loops' import closure (CL-731). None (the register unread): the joined rows print as before,
    because unread is never read as closed. Limit: a row folded into another register's row reads closed."""
    if not session:
        return []
    from adaptive_apex.governance import assignments as AS
    reg_open = None if open_rows is None else {AS._norm(r) for r in open_rows}
    live = batches(batch_rows)
    evs = list(events)
    state = AS.fold(evs) if jobs is not None else {}
    ruled = AS.fold_ruled(evs) if jobs is not None else {}
    out, submitted = [], []
    for row in dispatched_hands(evs, session):
        why = row.get("why") or ""
        bid = why.split(DISPATCH_TAG, 1)[1].strip().split(",")[0].strip() if DISPATCH_TAG in why else ""
        b = live.get(bid)
        word = f' (Hussain, {b.on}: "{b.quote}")' if b else ""
        rows, tail = list(row.get("rows") or []), ""
        if jobs is None:
            hold = next((f"; {said}; {CARRY_WORDS}" for w, said in ((ORDER_HOLD, ORDER_HOLD),
                                                                     (RESEARCH_ONLY, RESEARCH_ONLY),
                                                                     (LEGACY_RULING_HOLD, RESEARCH_ONLY))
                         if w in why), "")    # CL-1025: an old row's ruling hold is printed in the ruled words
        else:
            hist = state.get(row["cluster"]) or []
            j, later, same = close_standing(hist[-1], hist, jobs) if hist else (None, [], [])
            built: List[str] = []
            if j is not None and reg_open is not None:            # CL-952: joined rows read against the register
                built = [r for r in later + same if AS._norm(r) not in reg_open]
                later = [r for r in later if r not in built]
                same = [r for r in same if r not in built]
            if j is not None and not later and not same:
                submitted.append(f"{row['cluster']} ({j.id} {j.outcome or j.state}"
                                 + (f"; the rows that joined it are closed in the register: {', '.join(built)}"
                                    if built else "") + ")")
                continue
            if j is not None:
                rows = later + same
                tail = (f"; its close {j.id} is {j.outcome or j.state}, and rows joined the hand "
                        + (f"after that submit: {', '.join(later)}" if later else "")
                        + (" and " if later and same else "")
                        + (f"on the submit's own day, which the board (a date, no time) cannot order: "
                           f"{', '.join(same)}" if same else "")
                        + (f"; joined and since closed in the register: {', '.join(built)}" if built else ""))
            words, note = hold_reading(row, state, jobs, ruled)
            hold = (f"; {words}; {CARRY_WORDS}" if words else "") + (f"; {note}" if note else "")
        out.append(f"YOUR NEXT CLUSTER: {row['cluster']}, rows {', '.join(rows) or 'none open'}"
                   f", dispatched {row.get('on')} {DISPATCH_TAG} {bid}{word}"
                   + hold + tail
                   + f"; tree {row.get('tree') or 'NOT RECORDED'}. It begins with the /build-method skill; "
                     "the claim taken at build start decides any wait, and research runs while it waits.")
    if submitted:
        out.append("CLOSE SUBMITTED, nothing to begin there (OPEN on the board until the close finishes; a red "
                   "comes back as RED BACK): " + ", ".join(submitted))
    return out


# --------------------------------------------------------------------------
# the world as read now (IO), and the one-act hand
# --------------------------------------------------------------------------

@dataclass
class Reading:
    session: str
    free: bool
    free_why: str
    batch: Optional[Batch]
    pick: Pick
    rows: List[str] = field(default_factory=list)
    forecast: Optional[Forecast] = None
    unread: List[str] = field(default_factory=list)
    #: F191 / CL-730: the close queue `free` was read from (`close_queue.fold`'s), so the hand's own one-hand
    #: check reads the same queue. None: `dispatch` reads it again, under the same hand lock.
    jobs: Optional[dict] = None
    #: F168 / CL-683: `trading_constraint.order_for`'s reading `pick` was made with, None while no weekly record
    #: exists (or it could not be read, then named in `unread`); `trading_note` says which.
    trading: Optional[object] = None
    trading_note: str = ""
    #: F238 / CL-890: one line per fault row the register's two copies read differently (`copies_view`), every
    #: row and not the batch's alone, so a stale cell anywhere is named at every dispatch.
    disputes: List[str] = field(default_factory=list)
    #: F265 / CL-1001: the draft batch (`propose_batch`) from the same reading, when `read_world` is asked for it
    proposal: Optional[Proposal] = None
    #: F160 / CL-1046: the rows-open-now reader `free` and the REOPENED readings were made with
    #: (`open_rows_reader`), so `dispatch`'s one-hand re-check reads the same rows. None: the stale snapshot.
    open_of: Optional[object] = None


#: F238 / CL-890: the words a disputed cluster's skip and the dispatch's own lines carry.
DISPUTED = "the register's two copies disagree"


def copies_view(fc):
    """F238 / CL-890: `fold_clusters.register_copies()`, the register read in the working copy AND at the vault's
    HEAD. A seam, as `waves_view` is: a test plants its own. The dispatcher reads open rows from the working copy
    (F100 / CL-342: the door writes there first), and a cell left there by an old edit handed F29 out as live work
    on 2026-11-19 with nothing saying the committed register read FIXED. The bytes cannot say which copy is right
    (a residue and an edit about to be committed are the same bytes), so the dispatcher does not choose: it hands
    no cluster holding a disputed row, and names every disputed row."""
    return fc.register_copies()


def waves_view(fc, live_rows=None):
    """(build waves, ruling-blocked, the sitting's read error or None) — the
    two-layer view `--waves` prints. CL-645 (F27, session A4, in flight on
    2026-11-11) names it `fold_clusters.next_view`; read there once it exists,
    so the dispatcher and `--status` cannot order the waves differently, and
    computed the same way here until then."""
    nv = getattr(fc, "next_view", None)
    if callable(nv):
        return nv()
    try:
        qids, err = fc.ruling_queue_ids(), None
    except Exception as exc:          # noqa: BLE001 - returned and named by the caller
        qids, err = set(), exc
    blocked = fc.ruling_blocked(qids, live_rows)
    return fc.build_waves(set(blocked)), blocked, err


def _tools_module(name: str):
    """`tools/<name>.py`, loaded once under the SAME module key `handoff_check._tools_module` uses (`_hc_<name>`),
    so a process that loads it both ways holds one copy. F140 / CL-731 (2026-11-16, session A9): `read_world`
    borrowed handoff_check's loader, and that lazy import put the close (`release_gates`, 28 `mc_` gates) into
    the alerts and executor loops' closure through `clear_rule.red_returned` (CL-601's mechanism, second route)."""
    import importlib.util
    import sys
    path = REPO / "tools" / f"{name}.py"
    key = f"_hc_{name}"
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    sys.modules[key] = mod          # before exec: a dataclass looks its own module up (handoff_check's note)
    try:
        spec.loader.exec_module(mod)
    except BaseException:
        sys.modules.pop(key, None)
        raise
    return mod


def open_rows_now() -> Optional[set]:
    """F160 / CL-952: the register's OPEN fault rows as the dispatcher reads them (`read_world`'s reading): the
    working copy's `open_rows()` unioned with the vault HEAD copy's (`copies_view`, CL-890), for the two printers
    of `start_lines` to pass in as `open_rows`. None when either copy cannot be read: a row closed in one copy may
    be open in the other, and unread is never read as closed. IO; never called by `start_lines` itself."""
    try:
        fc = _tools_module("fold_clusters")   # CL-731: the dispatcher's own loader, as read_world uses
        with fc.one_read():
            rows = set(fc.open_rows())
            copies = copies_view(fc)
        if copies.unread or copies.open_committed is None:
            return None
        return rows | set(copies.open_committed)
    except Exception:                         # noqa: BLE001 - None: the caller prints the lines as before
        return None


def _register_by_cluster() -> Optional[Dict[str, List[str]]]:
    """F160 / CL-1046: cluster key -> its rows open now, from `open_rows_now` (both copies), or None unread. IO."""
    rows = open_rows_now()
    if rows is None:
        return None
    fc = _tools_module("fold_clusters")
    return {c.key: list(fc.open_in(c, rows)) for c in fc.CLUSTERS}


def live_open_of(read=None, noted=None):
    """F160 / CL-1046: `open_of(cluster)` -> the cluster's rows open now, for `hand_busy`'s callers outside
    `read_world` (the hand CLI, `assignments.hand`). `read()` -> {cluster: rows} or None (default
    `_register_by_cluster`, both register copies, CL-890); it is called once, at the first ask, so a hand that reads
    no active close reads no register. `noted(cluster, rows)`: the rows a committed fold note disposes, subtracted
    as check R reads them (`handoff_check.noted_reader`, CL-1019); given by the tool routes, because this module is
    in the loops' import closure (CL-731). A register that cannot be read, a cluster not on the board, or a note
    that cannot be read answers None: the runner's snapshot then stands (unread is never read as folded)."""
    memo: Dict[str, object] = {}

    def open_of(cluster):
        if "by" not in memo:
            try:
                memo["by"] = (read or _register_by_cluster)()
            except Exception:                 # noqa: BLE001 - unread: the snapshot stands
                memo["by"] = None
        by = memo["by"]
        rows = None if by is None else by.get(cluster)
        if not rows or noted is None:
            return None if rows is None else list(rows)
        try:
            done = set(noted(cluster, set(rows)) or ())
        except Exception:                     # noqa: BLE001 - an unread note never frees a hand
            return None
        return [r for r in rows if r not in done]
    return open_of


def open_rows_reader(table: dict, live_rows, open_in, *, noted=None, unread: Optional[List[str]] = None):
    """Pure but for `noted` (F265 / CL-1001, CL-1019). `open_of(key)` -> the cluster's open rows (`open_in(cluster,
    live_rows)`), None for a key not on the board, less the rows `noted(key, rows)` says its committed fold note
    disposes: check R's own reading (`handoff_check.noted_rows`, CL-676), so a cluster built, fold-noted and closed
    reads CLOSING, not REOPENED. `noted` is a parameter, given by the tool routes, because this module is in the
    loops' import closure (CL-731). None, or a note that cannot be read (named once in `unread`): nothing is
    subtracted, the reading of before."""
    memo: Dict[str, List[str]] = {}

    def open_of(k):
        if k not in table:
            return None
        if k not in memo:
            rows = list(open_in(table[k], live_rows))
            if rows and noted is not None:
                try:
                    done = set(noted(k, set(rows)) or ())
                    rows = [r for r in rows if r not in done]
                except Exception as exc:          # noqa: BLE001 - named; the rows then read as before
                    if unread is not None:
                        unread.append(f"{k}'s fold note ({type(exc).__name__}: {exc}): its rows read open")
            memo[k] = rows
        return list(memo[k])
    return open_of


def read_world(session: str, *, live=None, assign_root=None, notes=None, provisional=None,
               propose: bool = False, noted=None) -> Reading:
    """Everything `next` needs, read once, from the live records: the batch,
    the board, the close queue, the claims, the waves and the sitting.

    `notes` (F160 / CL-751): cluster key -> the research notes recorded on its hand (the fix loop's
    `recorded_notes`, given by the two tool routes, `tools/dispatch.py` and `tools/close_queue.py`). It is a
    parameter, not an import, because this module is in the alerts and executor loops' import closure (CL-731)
    and the census follows lazy imports. None: no research record, and a researched cluster may be offered.

    `provisional` (F247 / CL-947): `provisional_build.dispatch_reader(live)`'s `admit_for`, given by the same two
    routes for the same reason. Each researched ruling-blocked batch cluster it ADMITS is handed for a
    provisional build (`pick_next`); a refusal leaves it skipped as before. None: none is admitted.

    `noted` (F265 / CL-1019): `handoff_check.noted_reader()`, given by the same routes: the rows a committed fold
    note disposes are not read open (`open_rows_reader`), as check R reads them. None: they are, as before."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import close_queue as CQ
    from adaptive_apex.governance import fold_claims as FC
    from adaptive_apex.governance import live_root as LR
    live = Path(live) if live is not None else Path(LR.live_root(REPO))
    fc = _tools_module("fold_clusters")      # CL-731: not handoff_check's, which put the close in the loops' reach
    unread: List[str] = []
    events = AS._rows(AS.ledger_path(assign_root))
    state = AS.fold(events)
    try:
        jobs = CQ.fold(CQ.read(CQ.record_path(live)))
    except Exception as exc:          # noqa: BLE001 - named: freedom then reads every hand busy
        jobs = {}
        unread.append(f"the close queue ({type(exc).__name__}: {exc})")
    batch = current_batch(read_rows(batch_path(live)))
    disputes: List[str] = []
    disputed: Dict[str, List[str]] = {}
    with fc.one_read():
        live_rows = fc.open_rows()
        finished = fc.done_keys()
        try:                                                        # F238 / CL-1683: the same view as `finished`
            owed_rows = fc.close_owed()
        except Exception as exc:          # noqa: BLE001 - named in `unread`; such a cluster then reads done
            owed_rows = {}
            unread.append(f"the owed closes ({type(exc).__name__}: {exc}): a built, never-closed cluster reads done")
        try:                                                        # F238 / CL-890
            copies = copies_view(fc)
            if copies.unread:
                unread.append(f"{copies.unread}: whether the working copy agrees with it is UNVERIFIED")
            else:
                # a row open in EITHER copy keeps its cluster unfinished, and the cluster is then skipped by name
                live_rows = set(live_rows) | set(copies.open_committed or ())
                disputes = copies.lines()
                disputed = copies.by_cluster(fc.CLUSTERS)
                finished = set(finished) - set(disputed)
        except Exception as exc:          # noqa: BLE001 - named in `unread`; the reading is then the working copy's
            unread.append(f"the register's two copies ({type(exc).__name__}: {exc}): agreement UNVERIFIED")
        B, blocked, err = waves_view(fc, live_rows)
        if err is not None:
            unread.append(f"the rulings sitting ({type(err).__name__}: {err}): readiness UNVERIFIED")
        waves = [[c.key for c in w] for w in B]
        try:                                                        # CL-703
            from adaptive_apex.alerts import rulings as RL
            deferred = deferred_clusters([c for c in fc.CLUSTERS if c.key not in finished], live_rows,
                                         RL.deferred_ids(), fc.open_in)
        except Exception as exc:          # noqa: BLE001 - named in `unread`, as the sitting is
            deferred = {}
            unread.append(f"the deferred rulings ({type(exc).__name__}: {exc}): a deferred cluster may be handed")
    held = {k: h[-1].session for k, h in state.items() if h and h[-1].state == "OPEN"}
    # CL-911: the clusters his ruling took out of the hand, read from the same board rows as `held`
    pooled = {k: f"{e.get('ruling')}, {e.get('on')}" for k, e in AS.fold_pooled(events).items()}
    table = {c.key: c for c in fc.CLUSTERS}
    # F168 / CL-683 (R-CL683-1): the constraint and the floor, read from the weekly trading record; none yet, the
    # present order stands (its part 4), and an unreadable record is named and leaves the order as it was
    trading, trading_note = None, ""
    try:
        from adaptive_apex.governance import trading_constraint as TCN
        trading = TCN.order_for(TCN.read_record(live), {k: c.files for k, c in table.items()}, events)
        trading_note = (trading.line() if trading is not None else
                        "TRADING CONSTRAINT: no weekly record yet, so the present order stands (R-CL683-1, part 4)")
    except Exception as exc:          # noqa: BLE001 - named in `unread`; the order is then the present one
        trading = None
        unread.append(f"the weekly trading record ({type(exc).__name__}: {exc}): the present order stands")
    # CL-751: per open row, is the research of a ruling-blocked batch cluster already on record? Notes are read
    # from the LIVE root, where committed notes land; one missing there counts as absent
    researched: Dict[str, List[str]] = {}
    if notes is not None and (batch is not None or propose):
        def _text(rel):
            try:
                return (live / rel).read_text(encoding="utf-8", errors="replace")
            except OSError:
                return None
        try:
            keys = [k for k in (table if propose else batch.clusters) if k in blocked and k in table]
            researched = researched_clusters({k: list(fc.open_in(table[k], live_rows)) for k in keys},
                                             {k: list(notes(k) or []) for k in keys}, _text)
        except Exception as exc:          # noqa: BLE001 - named in `unread`; the offer is then today's
            researched = {}
            unread.append(f"the research record ({type(exc).__name__}: {exc}): a researched cluster may be offered")
    # F247 / CL-947: which researched ruling-blocked clusters may be built PROVISIONALLY (ledger 0766b79b)
    admitted: Dict[str, str] = {}
    if provisional is not None and researched:
        for k in sorted(researched):
            if k not in blocked or k not in table:
                continue
            try:
                adm = provisional(k, list(blocked[k]), list(researched[k]),
                                  [f"CL-{r}" for r in fc.open_in(table[k], live_rows)])
            except Exception as exc:      # noqa: BLE001 - named in `unread`; the cluster then stays skipped
                unread.append(f"the provisional admission of {k} ({type(exc).__name__}: {exc}): it is not handed")
                continue
            if adm.admitted:
                admitted[k] = ", ".join(adm.notes)
    # F265 / CL-1001: each OPEN hand read against its own closes AND the cluster's open rows now, less the rows its
    # committed fold note disposes (CL-1019, check R's reading, given by the tool routes as `noted`)
    open_of = open_rows_reader(table, live_rows, fc.open_in, noted=noted, unread=unread)
    held_why = held_readings(state, jobs, open_of)
    # F238 / CL-1683: a finished cluster whose rows rest on the fold note alone, with no hand OPEN and no close
    # active, owes a close nothing is positioned to run; read from the same register view as `finished`
    owed: Dict[str, str] = {}
    try:
        recs = AS.handoffs(assign_root) if owed_rows else []
        owed = released_close_owed({k: v for k, v in owed_rows.items() if k in finished}, state, jobs,
                                   builder=lambda k: AS.builder_from(state.get(k) or [], recs, k))
    except Exception as exc:          # noqa: BLE001 - named in `unread`; such a cluster then reads done, as before
        owed = {}
        unread.append(f"the owed closes ({type(exc).__name__}: {exc}): a built, never-closed cluster reads done")
    # F160 / CL-1046: free and building read the SAME rows now, never the runner's stale snapshot alone
    free, why = freedom(session, state, jobs, open_of=open_of)
    # F160 / CL-1035: each release PARKED on what it waits for, standing while the record has not moved; read from
    # the same board rows and register as everything above, so a park and its wake are one reading
    try:
        def _cl(rows):                # the register reads bare ids; a park records them as `CL-n`
            return None if rows is None else {r if str(r).startswith("CL-") else f"CL-{r}" for r in rows}
        parked = AS.parked_reading(events, open_of=lambda k: _cl(open_of(k)), finished=finished,
                                   open_now=_cl(live_rows))
    except Exception as exc:          # noqa: BLE001 - named in `unread`; nothing is then parked, as before
        parked = {}
        unread.append(f"the parked releases ({type(exc).__name__}: {exc}): a parked cluster may be handed")
    # CL-669 / CL-670: the tier gate and ALONE, which `--waves` prints, are ALWAYS given here
    pick = pick_next(batch, waves, blocked=blocked, finished=finished, held=held, known=table,
                     tiers={k: c.tier for k, c in table.items()},
                     alone={k for k, c in table.items() if c.alone},
                     building=building(state, jobs, open_of=open_of), gate=dict(getattr(fc, "TIER_GATE", {3: (1, 2)})),
                     deferred=deferred, trading=trading, researched=researched, pooled=pooled,
                     disputed=disputed, provisional=admitted, held_why=held_why, parked=parked, owed=owed)
    out = Reading(session, free, why, batch, pick, unread=unread, open_of=open_of, trading=trading,
                  trading_note=trading_note,
                  disputes=disputes)
    if propose:
        out.proposal = propose_batch(list(table), waves, blocked=blocked, finished=finished, held=held_why,
                                     pooled=pooled, deferred=deferred, disputed=disputed,
                                     researched=researched if notes is not None else None, open_of=open_of,
                                     parked=parked, owed=owed)
    if pick.cluster:
        c = table[pick.cluster]
        # F238 / CL-1683: with the rows its fold note alone disposes, so the note stays a note of this hand
        with fc.one_read():
            out.rows = [f"CL-{r}" for r in fc.hand_rows(c, set(live_rows))]
        claims = FC.fold(FC.load(str(live / FC.LEDGER_REL)))
        bk = set(fc.SHARED_WRITES) | {"tools/fold_clusters.py", "adaptive_apex/health/benchmark.py"}
        out.forecast = forecast(claims, session, pick.cluster, fc.claim_units(c),
                                [b for b in bk if not b.startswith("vault:") and b.endswith(".py")])
    return out


def hand_why(batch: Batch, pick: Pick) -> str:
    return (f"{DISPATCH_TAG} {batch.batch_id}, {pick.why}"
            + (f"; {hold_words(pick)}" if pick.research_only else ""))


def not_a_builder(session: str) -> Optional[str]:
    """F160 / CL-1491: why the dispatcher never hands `session` a build, or None for a builder. The coordinator
    (`BATCH_WRITER`) writes the batches and the governance record and builds nothing (R-F119-1, RATIFIED,
    addendum 960). It is read from the NAME, never the board binding: the board reads amos-assistant
    `engineering` (its 2026-11-03 bind, and the tree this dispatcher added it at F175's submit, 2026-12-21)."""
    if session == BATCH_WRITER:
        return (f"{session} builds nothing (R-F119-1, addendum 960): the dispatcher hands builds to building "
                "sessions only (CL-1491); a cluster it holds for a pool or a close is no build")
    return None


def dispatch(session: str, *, by: str, on: str, main, live=None, assign_root=None,
             line: Optional[dict] = None, reading: Optional[Reading] = None) -> dict:
    """THE ONE ACT: the session's own worktree (added, or the bound one
    synced), then the hand with its tree, citing the batch. Refused when the
    session is not free, no batch stands, or nothing in it is left to hand.
    Returns what was done, for the tool to print."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import session_binding as SB
    from adaptive_apex.governance import worktrees as WT
    why_not = not_a_builder(session)              # F160 / CL-1491: before any reading, tree or hand
    if why_not:
        raise DispatchRefused(why_not)
    r = reading or read_world(session, live=live, assign_root=assign_root)
    if not r.free:
        raise DispatchRefused(f"not free: {r.free_why}")
    if r.batch is None or not r.pick.cluster:
        raise DispatchRefused(r.pick.why)
    if r.pick.cluster not in r.batch.clusters:      # belt and braces: never outside the batch
        raise DispatchRefused(f"{r.pick.cluster} is not in batch {r.batch.batch_id}")
    # F191 / CL-730: the writer re-checks one hand per session against the queue this reading used; asked
    # here too, BEFORE a tree is added, so a refusal leaves no bound tree without a hand
    jobs = r.jobs if r.jobs is not None else AS.close_jobs(live)
    busy = AS.busy_hands(session, assign_root, jobs, open_of=r.open_of)          # CL-1046: the reading's rows
    if busy:
        raise DispatchRefused(f"not free: {AS.one_hand_words(session, busy, r.pick.cluster)}")
    done = []
    b = SB.bindings(AS._rows(AS.ledger_path(assign_root)), main).get(session)
    own = bool(b is not None and b.tree and b.source in ("handed", "bound")
               and os.path.isdir(b.tree) and not SB.is_shared_tree(b.tree))
    if own:
        tree = b.tree
        ok, words = WT.sync(main, tree)
        done.append(f"tree {tree} kept (bound {b.on}); sync: {'fast-forwarded' if ok else 'NOT synced - ' + words[-200:]}")
    elif b is not None and b.tree and b.source in ("handed", "bound") and not os.path.isdir(b.tree):
        raise DispatchRefused(f"{session} is bound to {b.tree}, which is gone: "
                              "clear it with tools/worktree.py first")
    else:
        notes: list = []
        try:
            tree = str(WT.add(main, session, by=by, on=on, root=assign_root, notes=notes,
                              why=f"{DISPATCH_TAG} {r.batch.batch_id}: own tree for {r.pick.cluster} (28.F)"))
        except WT.WorktreeRefused as exc:
            raise DispatchRefused(f"no tree for {session}, nothing handed: {exc}") from exc
        done.append(f"tree {tree} ADDED and bound" + (f" ({'; '.join(notes)})" if notes else ""))
    row = AS.hand(r.pick.cluster, session, by=by, on=on, rows=r.rows, root=assign_root,
                  why=hand_why(r.batch, r.pick), tree=tree, line=line, jobs=jobs, open_of=r.open_of)
    done.append(f"HANDED {r.pick.cluster} -> {session} ({on}, by {by}); rows {row['rows'] or 'none open'}")
    return {"cluster": r.pick.cluster, "tree": tree, "row": row, "done": done, "reading": r}


# --------------------------------------------------------------------------
# CL-667: one lock for every hand, and the hand at the owner's own submit
# --------------------------------------------------------------------------

#: How long a hand waits for another hand already in flight. CHOSEN A PRIORI (R1): one hand in a scratch repository
#: measured 0.57 s, the estate's own worktree checkout is larger and NOT measured, and five minutes covers a slow
#: checkout behind a slow sync (`research/R-CL667-dispatch-on-submit.md`, measured section). Not a decision-path
#: number: on a timeout nothing is handed, the submit stands, and the assistant can hand with the verb.
HAND_LOCK_TIMEOUT_S = 300.0
HAND_LOCK_NAME = "hand.lock"
#: What a session does after a hand, in the words every dispatcher line prints. A cleared session waits for a
#: prompt, so `/clear` alone starts nothing (amos-assistant, 2026-11-12); `/build-method` is the first act.
#: RETIRED 2026-11-12: `TIER_GATE_EXEMPT`, the named, dated list (F149 and F164, with F140 ruled the same day) that
#: let a tier-1/2 cluster stop holding tier 3. Hussain ruled the same day (dated note under addendum 1169) that the
#: tier order is a PRIORITY, NOT A BLOCK: nothing holds a tier-3 build back any more, so an exemption from holding
#: means nothing. The rulings that made the list stay on the record under addendum 1169.
NEXT_STEP = "/clear, then /build-method"
#: The submit trigger's last line (amos-assistant, 2026-11-12): the clear is Hussain's act, asked through the
#: assistant (addendum 1134), never at the session's own terminal. A9 waited about three hours on F138 because its
#: ask went only to its terminal.
REPORT_HAND = ("NEXT: report this hand to amos-assistant (SendMessage) so Hussain clears this session; "
               "do not ask for the clear at this terminal (addendum 1134)")
#: The `by` of a hand the submit trigger writes: the act is the dispatcher's, prompted by the owner's own submit.
SUBMIT_BY = "dispatcher at {session}'s close submit {job}"


def hand_lock_path(live=None) -> Path:
    return batch_path(live).with_name(HAND_LOCK_NAME)


class _HandLock:
    """The ONE lock every dispatcher hand takes around its read and its hand (CL-667): the assistant's verb and
    the submit trigger alike. Without it, two hands read the same premise ("cluster C is free") and each acts
    on it, which is write skew (`research/R-CL667-dispatch-on-submit.md`, Research). The board's own lock
    in `assignments.hand` remains the fence: a late writer is refused, never doubled."""

    def __init__(self, live=None, timeout: float = HAND_LOCK_TIMEOUT_S):
        self.path, self.timeout, self._cm = hand_lock_path(live), timeout, None

    def __enter__(self):
        from adaptive_apex.governance.locked_append import pair_lock
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._cm = pair_lock(str(self.path), timeout=self.timeout)
        return self._cm.__enter__()

    def __exit__(self, *exc):
        return self._cm.__exit__(*exc)


def hand_lock(live=None, timeout: float = HAND_LOCK_TIMEOUT_S) -> _HandLock:
    return _HandLock(live, timeout)


def red_back_lines(events: Iterable[dict], jobs: dict, session: Optional[str]) -> List[str]:
    """CL-667, H6: for each OPEN hand of `session` whose NEWEST close came back without closing, one line,
    WHETHER OR NOT the assistant has relayed it. A session handed new work at its submit still owns the red;
    `close_queue.session_lines` stops printing a red once it is relayed, so this line is what keeps it in front
    of the owner at every start until the close is resubmitted. Clauses, not commands (addendum 940)."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import close_queue as CQ
    if not session:
        return []
    state = AS.fold(list(events))
    mine = sorted(k for k, h in state.items() if h and h[-1].state == "OPEN" and h[-1].session == session)
    out = []
    for key in mine:
        own, _unplaced = closes_of(state[key][-1], jobs, state[key])   # CL-668: this hand's closes only
        last = max(own, key=lambda j: j.submitted or "", default=None)
        if last is None or last.state != CQ.DONE or last.outcome in (CQ.CLOSED, CQ.ALREADY):
            continue
        others = [k for k in mine if k != key]
        out.append(f"RED BACK: {key}'s close {last.id} came back {last.outcome} "
                   f"({'relayed' if last.reported else 'not yet relayed'}); the red is this session's, and is read "
                   f"before {', '.join(others) if others else 'any other work'} - `tools/close_queue.py status "
                   f"--session {session} --all` has the failing checks and each red's cause; an OWN red is fixed "
                   "and the cluster resubmitted, PEER, ENV and UNKNOWN are not")
    return out


def hand_on_submit(session: str, *, owner: Optional[str], job_id: str, on: str, main, live=None,
                   assign_root=None, line: Optional[dict] = None, read=None, act=None,
                   timeout: float = HAND_LOCK_TIMEOUT_S, notes=None, provisional=None,
                   noted=None, close_only: bool = False, built_by: Optional[str] = None) -> List[str]:
    """CL-667: the hand at the moment the owner's close is ACCEPTED into the queue. Called by
    `tools/close_queue.py submit` only after the queue row is written, so a refused submit never reaches it (H2).
    It hands only when the reading, taken under the hand lock, says the session is FREE (`freedom`: every open
    hand has an active or closed close, H3), and only the current batch's next cluster (`pick_next`, R-CL658-1, H8).
    It never raises: whatever goes wrong is one `NEXT: nothing handed` line, and the submit stands (H7).
    `read` and `act` default to `read_world` and `dispatch`; tests pass their own. `notes` (CL-751) is the
    research record `read_world` takes, passed to the default reader only. `close_only` and `built_by`
    (F160 / CL-1491) are the submitted hand's own: a close-only submit, and any submit by the coordinator
    (`not_a_builder`), hand nothing."""
    if owner != session:
        return [f"NEXT: nothing handed - {session} submitted a close owned by {owner or 'nobody'}; the dispatcher "
                "hands only to the owner, at the owner's own submit"]
    # F160 / CL-1491: owning the close is not building it. A close-only hand (addendum 7) closes a build another
    # session finished, and the coordinator builds nothing (R-F119-1); before this, both read as a free builder.
    if close_only:
        return [f"NEXT: nothing handed - {session} submitted a close-only hand; the build was "
                f"{built_by or 'another session'}'s, and the dispatcher hands at a builder's own submit (CL-1491). "
                "A builder with nothing open takes its next cluster with `tools/dispatch.py hand`"]
    why_not = not_a_builder(session)
    if why_not:
        return [f"NEXT: nothing handed - {why_not}"]
    try:
        with hand_lock(live, timeout):
            r = (read(session, live=live, assign_root=assign_root) if read is not None else
                 read_world(session, live=live, assign_root=assign_root, notes=notes, provisional=provisional,
                            noted=noted))
            unread = [f"COULD NOT READ: {u}" for u in r.unread] + dispute_lines(r)
            if not r.free:
                return unread + [f"NEXT: no new cluster - {r.free_why}"]
            if r.batch is None or not r.pick.cluster:
                return unread + [f"NEXT: nothing handed - {r.pick.why}; amos-assistant hands any further work"]
            done = (act or dispatch)(session, by=SUBMIT_BY.format(session=session, job=job_id), on=on,
                                     main=main, live=live, assign_root=assign_root, line=line, reading=r)
    except Exception as exc:              # noqa: BLE001 - H7: the submit stands, and the reason is printed
        return [f"NEXT: nothing handed - {type(exc).__name__}: {exc}; the submit stands, and amos-assistant "
                "can hand it with `tools/dispatch.py hand`"]
    pick = done["reading"].pick
    return unread + list(done["done"]) + [
        f"NEXT: {NEXT_STEP}: your next cluster is {done['cluster']}"
        + (f" ({hold_words(pick)})" if pick.research_only else "")
        + f", in tree {done['tree']}; the start hook prints it as YOUR NEXT CLUSTER",
        REPORT_HAND]


def dispute_lines(r) -> List[str]:
    """F238 / CL-890: one line per disputed row, with what settles it. `getattr`: a test's stand-in reading
    carries no `disputes`."""
    return [f"REGISTER COPIES DISAGREE: {d}. Whichever is right, make them agree: commit the working-copy cell "
            "through tools/safe_commit.py, or restore that one row to the committed bytes; until then its cluster "
            "is not handed and its close reads the row open" for d in (getattr(r, "disputes", None) or [])]


def render(r: Reading) -> List[str]:
    """The advisor's words, for `tools/dispatch.py next`."""
    out = [f"SESSION {r.session}: {'FREE' if r.free else 'NOT FREE'} - {r.free_why}"]
    if r.batch is None:
        out.append("BATCH: none stands - the dispatcher hands nothing (R-CL658-1, ratified)")
    else:
        out.append(f'BATCH {r.batch.batch_id} ({r.batch.on}, {len(r.batch.clusters)} cluster(s)): '
                   f'Hussain: "{r.batch.quote}"')
    if r.trading_note:
        out.append(r.trading_note)
    for k, why in r.pick.skipped:
        out.append(f"  skipped {k}: {why}")
    if r.pick.cluster:
        out.append(f"NEXT: {r.pick.cluster}"
                   + (f" (wave {r.pick.wave})" if r.pick.wave else "")
                   + f", rows {', '.join(r.rows) or 'none open'} - {r.pick.why}")
        f = r.forecast
        if f is not None:
            if f.verb == "claim":
                out.append("  CLAIM FORECAST: would be granted now")
            else:
                out.append(f"  CLAIM FORECAST: would {f.verb.upper()} on {', '.join(f.holders)} - "
                           "the session researches (stations 1-6) while it waits")
            if f.bookkeeping:
                out.append(f"  FOLD FORECAST: the bookkeeping files are held by {'; '.join(f.bookkeeping)}")
            out.append(f"  ({f.note})")
    else:
        out.append(f"NEXT: nothing - {r.pick.why}")
    if r.pick.outside:                                                   # CL-751
        out.append(f"READY OUTSIDE THE BATCH, never handed (R-CL658-1, ratified): {', '.join(r.pick.outside)}")
    for u in r.unread:
        out.append(f"COULD NOT READ: {u}")
    out.extend(dispute_lines(r))
    return out
