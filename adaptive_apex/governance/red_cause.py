"""Who turned a close's red red: OWN, PEER, ENV or UNKNOWN (F140 / CL-599).

THE GAP (R3). A NOT CLOSED close named its failing checks and nothing about where a red came from. In the record of
2026-11-06..09 (`artifacts/close_speed_replay_2026-11-09/close_handling_replay_timings.csv`), one of six NOT CLOSED
closes failed on its own cluster's work and four on peers' or the environment's, which the owner cannot fix, and each
bounced through the assistant to an owner who could only wait. F142 and F10 failed on the SAME test,
`test_every_row_built_today_is_one_line`: F142's own register row turned it red, and for F10 that was a peer's. A
rule that excused a red because it is "red at HEAD as well" would have passed F142 wrongly, which is why the cause
is MEASURED here and never excuses anything.

WHAT A LABEL IS, AND IS NOT. A label is evidence about who should act. **It never changes a verdict**: only an
exact-node fault row excuses a red (R-F91-7), and a PEER label is a draft of that row, never the row.

  OWN      the commit that turned it red carries the closing session's `Commit-Session`
  PEER     that commit carries another session's; the commit, the session and the cluster it held are named
  ENV      the red does not reproduce on a clean probe at the SAME commits (code and saved vault), or a gate
           timed out or errored: the environment the close read, a live store or flakiness, never the code
  UNKNOWN  no turn could be located: red already at the window's start, the turn did not reproduce on the
           confirming re-run, a probe could not run, or the probe budget would be exceeded

HOW A TEST RED IS LOCATED. Culprit finding by bisection (git-bisect's model) over ONE timeline that merges the code
repository's first-parent commits with the vault's: the 2026-11-09 F142/F10 red was turned by a VAULT commit, so
a code-only search would have named the wrong commit or none. Each probe runs the one failing node in a clean
`HeadWorktree` at the code commit over a saved vault copy at the vault commit. The window starts at the hand-out
day; a red already there is older than this close and reads UNKNOWN. Two guards from the flake-aware culprit
finding literature (Henderson et al., ICST 2023): the head is probed first, so a red that does not reproduce reads
ENV rather than sending a bisection after a flake, and the located pair is re-run once and must reproduce.

HOW A GATE RED IS READ. No new runs: check G already ran each gate at the fold's head and base and attributed it
by (parent, commit) pairs (CL-441). A gate the window reads as the fold's own regression is OWN; one red at base
and head is UNKNOWN (older than the fold); one attributed NOT the fold's is PEER when every commit between base and
head that selects it belongs to one other session, ENV when no such commit exists, else UNKNOWN with the
candidates; a timeout or an error is ENV.

THIS MODULE IS PURE (CL-599 / the F98 census, 2026-11-10). The alerts layer reads a close's causes through
`close_queue`, so whatever this module imports a standing loop reaches. The probe, the git readers and the board
lookup live in `red_cause_probe.py`, which only the close (`tools/handoff_check.py`) imports: with them here, the
alerts and executor loops' closure reached `handoff_check`, the release export and the gate scripts, and
`tests/test_f98_store_writes.py` read a dozen in-place writes as theirs.

**LIMITS.** One turn is assumed (bisection's own premise); two causes in one window locate only the first, and
the confirming re-run cannot see that. A repo commit is in the timeline only if `test_select` selects the test
from its paths, so a red caused by data the selector cannot see reads UNKNOWN at worst, never a wrong PEER. A
commit with no `Commit-Session` trailer reads UNKNOWN. The probe budget (`MAX_PROBES`) bounds the cost, not the
window.

*(Dated correction, 2026-11-19, F233 / CL-878, session A13:)* `MAX_PROBES` bounds the probe COUNT, not the cost. A
probe is about 35 s of checkout and vault copy plus the node itself, 2 s to 285 s measured, so a red runs from
minutes to hours (`research/R-CL878-close-localisation-cost.md`). What CL-878 adds: each red's time and probes are
printed and carried on its cause (`Cause.seconds`); a turn an EARLIER close located for the same node is tried
first as a `hint` and re-proved here, never taken (38% of the record's probes were spent re-locating such turns);
and the selector runs once per commit per close (`red_cause_probe.close_causes`). No time budget decides a label.
That would be a new number gating CL-611's re-run, so it is Hussain's to set.

*(Dated note, 2026-12-02, F233 / CL-987, session A5:)* a gate the window read as the fold's own regression was
labelled OWN on ANY green-to-red pair, even when a later pair's state, carrying that commit, read GREEN (F182 -247:
da3d8f64, then 1fb578b6). `contradicted_turns` finds such turns; `handoff_check.attribution_of` reads a gate whose
every turn is contradicted UNATTRIBUTED (which blocks exactly as FOLD does: no verdict moves), and `gate_causes`
labels it UNKNOWN with the contradicting state named. Not ENV, and not excused: a commit can make a gate flaky (Lam
et al. 2020; Haben et al. 2023). The test path's hint has the same flaw (CL-1015): its fix gives back CL-878's saving
and waits on R-CL1015-1 (`research/R-CL987-CL1015-turn-persistence.md`).

*(Dated note, 2026-12-21, F233 / CL-1348, session A11:)* a probe at a state where the failing node DOES NOT EXIST
returned None, which reads "could not run", so a red in a test added after the hand-out day read UNKNOWN at state 0
before any bisection (19 causes in 17 NOT_CLOSED runs of the live record, `research/R-CL1348-absent-node-window.md`).
A probe now returns `ABSENT` there, read from the commit's own text (`node_absent_in`, conservatively: only a
missing file, or a file that never names the node's function or class, is absent). An absent node cannot be red, so
`find_turn` reads ABSENT as before the turn, recorded as "absent", never as green. A turn whose lower state is absent
is the commit that ADDED the node, already red ("arrived red" on the cause): that commit landed the red, and its
session is named, with the evidence saying so. **Limit:** a test file renamed or moved reads absent before the move,
so a red older than the move is named on the move. A probe that truly cannot run is still None and still UNKNOWN.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

OWN, PEER, ENV, UNKNOWN = "OWN", "PEER", "ENV", "UNKNOWN"
#: CL-1348: what a probe returns at a state where the failing node does not exist. Not red (it cannot fail there),
#: not green (it never ran), not None (nothing failed to run): the turn is at or after the commit that adds it.
ABSENT = "absent"
LABELS = (OWN, PEER, ENV, UNKNOWN)
#: How a cause reaches the close queue's record: one line of the close's own output, so a runner killed and
#: restarted reads it from the output file exactly as it reads the verdict.
CAUSE_PREFIX = "RED CAUSE "
#: At most this many reds are located per close (a priori: the record's NOT CLOSED closes carried one or two
#: unexcused reds; a close with more has a broader problem than attribution answers).
MAX_REDS = 4
#: At most this many probes per red (a priori: 2 endpoint probes + ceil(log2 n) + 2 confirming re-runs covers a
#: window of 1,000 commits in 14; a probe is one test node in a fresh worktree, under a minute to a few minutes).
MAX_PROBES = 14
#: CL-609: probes for refining a located code commit over the commits the test filter left out, on top of
#: MAX_PROBES. A priori: log2(64) + 2 confirming runs; the CL-599 gate's first P6 run (2026-11-10) showed that
#: sharing MAX_PROBES left too few, and the label fell back to an unproven commit (wrong-PEER 12.5% at flake 0).
REFINE_PROBES = 8
#: F233 / CL-878: the most probes a HINT (a turn an earlier close already located for the same node) may add before
#: bisection: its pair (states hint-1 and hint) and the pair's one confirming re-run, the same flake guard the
#: bisection's located pair gets. Structural, not tuned: a hint that fails costs at most this much more than today.
HINT_PROBES = 4


@dataclass(frozen=True)
class Event:
    """One commit on the merged timeline."""
    repo: str                   # "code" or "vault"
    sha: str
    t: int                      # committer time, epoch seconds
    session: Optional[str]      # its Commit-Session trailer, if any


@dataclass
class Cause:
    red: str                    # a test node id or a gate path
    kind: str                   # "test" or "gate"
    label: str
    evidence: str
    commit: Optional[str] = None
    repo: Optional[str] = None
    session: Optional[str] = None
    cluster: Optional[str] = None
    candidates: List[str] = field(default_factory=list)
    probes: List[str] = field(default_factory=list)
    seconds: Optional[float] = None     # CL-878: how long this red's localisation took (None when untimed)


# ------------------------------------------------------------------ the timeline and the search (pure)
def merge_timeline(code: Iterable[Event], vault: Iterable[Event]) -> List[Event]:
    """Both histories in one order: committer time, then code before vault, then sha (a total order, so the same
    inputs always give the same timeline)."""
    return sorted(list(code) + list(vault), key=lambda e: (e.t, e.repo != "code", e.sha))


def state_at(before: Tuple[str, str], events: Sequence[Event], i: int) -> Tuple[str, str]:
    """(code sha, vault sha) after the first `i` events, starting from `before`."""
    code, vault = before
    for e in events[:i]:
        if e.repo == "code":
            code = e.sha
        else:
            vault = e.sha
    return code, vault


def _mark(r) -> str:
    return "absent" if r == ABSENT else "red" if r else "green" if r is False else "no run"


def node_absent_in(node: str, text: Optional[str]) -> bool:
    """CL-1348: True when a test file's text at a commit (None: the file is not in that commit) cannot hold `node`.
    Conservative by construction: a node is absent only when its file is missing, or when a name the node id needs
    (its class, its function, a parametrised id's base name) appears NOWHERE in the text. A name built at runtime,
    inherited or assigned is present by this reading, so the probe runs it, exactly as before this build."""
    if text is None:
        return True
    # the parameter id is cut FIRST: it may itself hold "::" (break test F233#1, B2: PowerShell ids in
    # tests/test_cl1204_credential_law.py read absent when split there)
    names = node.split("[", 1)[0].split("::")[1:]
    return any(n and n not in text for n in names)


def probes_needed(n: int) -> int:
    return 2 + (math.ceil(math.log2(n)) if n > 1 else 0) + 2


def find_turn(n: int, red_at: Callable[[int], Optional[bool]], max_probes: int = MAX_PROBES,
              layout: Optional[Callable[[int], Optional[bool]]] = None, hint: Optional[int] = None,
              hint_stale: bool = False) -> dict:
    """Locate the first state that reads red among states 0..n, where state 0 is the window's start and state n
    the head. `red_at(i)` is True (red), False (green) or None (the probe could not run). Returns {"turn": k,
    "probes": [...]} with k in 1..n, or {"label": ENV|UNKNOWN, "why": ..., "probes": [...]}.

    F233 / CL-878: `hint` is a state an EARLIER close located as this node's turn. After the head and start probes
    its pair (hint-1 green, hint red) is probed and re-run once; only a pair that reproduces both times is the
    turn. Anything else falls through to the unchanged bisection, at most `HINT_PROBES` probes later. A hint is
    tried even when the window is over the bisection budget, where a failed hint reads UNKNOWN, never the hint.
    It is a prior to test (Henderson et al. 2023; Najafi et al. 2019), never a label to reuse (Haben et al. 2023).

    F233 / CL-1015, R-CL1015-1 option R (PROVISIONAL): `hint_stale` says the suite's own record read the node GREEN
    after the hint (`stale_hint`). A stale hint is not re-proved as a pair: it only NARROWS the bisection to the
    states after it (hint-1 probed green, then bisection over (hint-1, n]), because a culprit belongs to one
    last-pass to first-fail range (Ziftci and Reardon 2017; SafeRevert). Without a green on record the hint is
    tried as before, so a re-turn the suite never ran is still named the old turn: the stated limit.

    F233 / CL-1348: `red_at(i)` may return `ABSENT` (the node does not exist at state i). It is recorded as
    "absent" and read as NOT red, so a window that starts before the node existed bisects instead of stopping at
    state 0. A turn whose lower state read ABSENT on the confirming re-run carries "arrived": True."""
    probes: List[str] = []
    seen: Dict[int, object] = {}

    def probe(i: int) -> Optional[bool]:
        r = red_at(i)
        probes.append(f"{i}:{_mark(r)}")
        seen[i] = r
        return False if r == ABSENT else r

    head = probe(n)
    if seen[n] == ABSENT:
        return {"label": UNKNOWN, "why": "the failing node does not exist at the head on a clean probe: the close "
                                         "ran a node this commit does not carry", "probes": probes}
    if head is None:
        return {"label": UNKNOWN, "why": "the probe at the head could not run", "probes": probes}
    if head is False:
        return {"label": ENV, "why": "green on a clean probe at the same commits: the red came from what the "
                                     "close read beyond them (a live store, an unsaved vault edit) or a flake",
                "probes": probes}
    if layout is not None:
        # CL-610: the close and every probe above run in a LINKED tree (data/ and artifacts/ joined onto the live
        # stores, as a release reads them). One run of the head state in an UNLINKED clean tree tells a red that
        # layout makes from one the code makes; green there is ENV, never a turn to look for
        lr = layout(n)
        probes.append(f"{n}:unlinked {_mark(lr)}")
        if lr is False:
            return {"label": ENV, "why": "red in the close's linked tree and green in an unlinked clean tree at the "
                                         "same commits: the layout (data/ and artifacts/ joined onto the live "
                                         "stores) causes it, not a commit", "probes": probes}
    if n < 1:
        return {"label": UNKNOWN, "why": "no commit in the window to locate a turn in", "probes": probes}
    hinted = hint is not None and 1 <= hint <= n
    over = probes_needed(n) > max_probes
    over_why = f"{n} commits in the window need {probes_needed(n)} probes, over the budget of {max_probes}"
    if over and not hinted:
        return {"label": UNKNOWN, "why": over_why, "probes": probes}
    start = probe(0)
    if start is None:
        return {"label": UNKNOWN, "why": "the probe at the window's start could not run", "probes": probes}
    if start:
        return {"label": UNKNOWN, "why": "already red at the window's start (the hand-out day): the turn is older "
                                         "than this close reads", "probes": probes}
    lo = 0
    if hinted and hint_stale:
        # CL-1015 (R-CL1015-1 option R): GREEN on record after the hint, so the turn of today's red is at or after it
        if probe(hint - 1) is False:
            lo = hint - 1
            if probes_needed(n - lo) > max_probes:
                return {"label": UNKNOWN, "why": f"an earlier close's turn at state {hint}, GREEN since in the suite "
                                                 f"record, narrows the window to {n - lo} commits, which need "
                                                 f"{probes_needed(n - lo)} probes, over the budget of {max_probes}",
                        "probes": probes}
        elif over:
            return {"label": UNKNOWN, "why": f"an earlier close's turn at state {hint} is GREEN since in the suite "
                                             f"record and its parent did not read green here, and " + over_why,
                    "probes": probes}
    elif hinted:
        if probe(hint - 1) is False and probe(hint) is True and probe(hint - 1) is False and probe(hint) is True:
            return {"turn": hint, "probes": probes, "hinted": True, **({"arrived": True} if seen.get(hint - 1) == ABSENT
                                                                         else {})}
        if over:
            return {"label": UNKNOWN, "why": f"an earlier close's turn at state {hint} did not reproduce here, and "
                                             + over_why, "probes": probes}
    narrowed = lo > 0
    hi = n
    while hi - lo > 1:
        mid = (lo + hi) // 2
        r = probe(mid)
        if r is None:
            return {"label": UNKNOWN, "why": f"the probe at state {mid} could not run", "probes": probes}
        lo, hi = (lo, mid) if r else (mid, hi)
    if probe(lo) is not False or probe(hi) is not True:
        return {"label": UNKNOWN, "why": f"the turn between states {lo} and {hi} did not reproduce on the "
                                         "confirming re-run (a flake, or more than one cause)", "probes": probes}
    out = {"turn": hi, "probes": probes}
    if narrowed:
        out["narrowed_by"] = hint
    if seen.get(lo) == ABSENT:
        out["arrived"] = True
    return out


def stale_hint(node: str, hint_t: float, rows: Iterable[dict]) -> Optional[str]:
    """F233 / CL-1015 (R-CL1015-1 option R, PROVISIONAL): why an earlier close's turn for `node` at time `hint_t` is
    STALE, or None. `rows` are the suite's own run records (`test_durations.read()`): a run after `hint_t` that ran
    the node's whole file on a clean tree, with its failed list whole and the node not in it, read the node GREEN.
    One green is enough (k = 1, chosen a priori): a false green only costs probes, because the search then runs over
    the states after the hint and names no commit it does not prove. The record carries the code commit only, so a
    green is dated, not placed on the (code, vault) timeline."""
    f = node.split("::", 1)[0]
    greens = [r for r in rows
              if (r.get("t") or 0) > hint_t and f in (r.get("files") or {}) and r.get("clean")
              and r.get("whole_files") and not r.get("failed_cut") and node not in (r.get("failed") or [])]
    if not greens:
        return None
    return f"{len(greens)} clean whole-file run{'s' if len(greens) != 1 else ''} read it GREEN after the hint"


def hint_is_stale(node: str, hint_sha: Optional[str], events: Sequence[Event], rows: Iterable[dict]) -> bool:
    """`stale_hint` at the hint commit's own committer time, found among this window's `events`; a hint the window
    does not hold is never stale (it is not tried either)."""
    e = next((x for x in events if hint_sha and x.sha == hint_sha), None)
    return e is not None and stale_hint(node, float(e.t), rows) is not None


def label_event(e: Event, closer: str, cluster_of: Callable[[str, int], Optional[str]]) -> Tuple[str, str]:
    """(label, evidence) for the commit that turned a red red."""
    if not e.session:
        return UNKNOWN, f"turned red by {e.repo} commit {e.sha[:10]}, which names no Commit-Session"
    if e.session == closer:
        return OWN, f"turned red by this session's own {e.repo} commit {e.sha[:10]}"
    return PEER, (f"turned red by {e.repo} commit {e.sha[:10]} of {e.session}"
                  + (f" ({cluster_of(e.session, e.t)})" if cluster_of(e.session, e.t) else ""))


def refine_code_turn(node: str, prev_code: str, e: Event, vault: str, *,
                     between: Callable[[str, str], Sequence[Event]],
                     probe: Callable[[str, str, str], Optional[bool]], budget: int = REFINE_PROBES
                     ) -> Tuple[Optional[Event], List[str], str, List[Event]]:
    """CL-609: the timeline holds only the code commits `test_select` selects, so the located code event is the
    first SELECTED commit at or after the true one (8d99d74d named for 8c6ff884 on CL-601). Bisect the UNFILTERED
    first-parent commits after `prev_code` up to `e` (state 0 green and the last state red, both already read),
    with the vault held where the turn found it, and confirm the pair. Returns (event, probes, note); the note says
    why the refinement could not run or did not reproduce. The event is None when it did not: the caller then
    holds rather than names an unproven commit (the CL-599 gate's P6)."""
    cands = list(between(prev_code, e.sha))
    if len(cands) <= 1:
        return e, [], "", cands
    m = len(cands)
    need = (math.ceil(math.log2(m)) if m > 1 else 0) + 2
    if need > budget:
        return None, [], f"not refined: {m} unselected commits need {need} probes, over the budget", cands
    probes: List[str] = []

    def red(j: int) -> Optional[bool]:
        code = prev_code if j == 0 else cands[j - 1].sha
        r = probe(node, code, vault)
        probes.append(f"refine {j}:{_mark(r)}")
        return False if r == ABSENT else r      # CL-1348: absent is before the turn
    lo, hi = 0, m
    while hi - lo > 1:
        mid = (lo + hi) // 2
        r = red(mid)
        if r is None:
            return None, probes, f"not refined: the probe at commit {mid} of {m} could not run", cands
        lo, hi = (lo, mid) if r else (mid, hi)
    if red(lo) is not False or red(hi) is not True:
        return None, probes, "not refined: the refined turn did not reproduce on the confirming re-run", cands
    found = cands[hi - 1]
    note = "" if found.sha == e.sha else f"; refined from the selected commit {e.sha[:10]} over {m} unselected commits"
    return found, probes, note, cands


def locate_test_red(node: str, *, closer: str, before: Tuple[str, str], events: Sequence[Event],
                    probe: Callable[[str, str, str], Optional[bool]],
                    cluster_of: Callable[[str, int], Optional[str]], max_probes: int = MAX_PROBES,
                    layout_probe: Optional[Callable[[str, str, str], Optional[bool]]] = None,
                    between: Optional[Callable[[str, str], Sequence[Event]]] = None,
                    hint_sha: Optional[str] = None, hint_stale: bool = False) -> Cause:
    """One failing test node's cause. `probe(node, code_sha, vault_sha)` runs the node at that state in the close's
    linked layout; `layout_probe` runs it in an unlinked clean tree (CL-610); `between(a, b)` lists the unfiltered
    first-parent code commits after a up to b, oldest first (CL-609). `hint_sha` (CL-878) is the commit an earlier
    close located as this node's turn; it is a hint only when it is one of `events`."""
    states = [state_at(before, events, i) for i in range(len(events) + 1)]
    hint = next((i + 1 for i, e in enumerate(events) if hint_sha and e.sha == hint_sha), None)
    r = find_turn(len(events), lambda i: probe(node, *states[i]), max_probes,
                  layout=(lambda i: layout_probe(node, *states[i])) if layout_probe else None, hint=hint,
                  hint_stale=hint_stale)
    if "turn" not in r:
        return Cause(node, "test", r["label"], r["why"], probes=r["probes"])
    k = r["turn"]
    # CL-1015: a stale hint (GREEN since in the suite record) is searched past, never "re-proved"
    note = ("; an earlier close's turn, re-proved here" if r.get("hinted")
            else f"; an earlier close's turn at {str(hint_sha)[:10]} is GREEN since in the suite record, so only the "
                 f"states after it were searched" if r.get("narrowed_by") else "")
    if r.get("arrived"):
        # CL-1348: the state before the turn did not carry the node, so this commit ADDED it, already red
        note += "; the node did not exist before this commit: it arrived red"
    e, probes = events[k - 1], list(r["probes"])
    if e.repo == "code" and between is not None:
        found, more, rnote, cands = refine_code_turn(node, states[k - 1][0], e, states[k][1], between=between,
                                                     probe=probe)
        note = rnote if found is None else note + rnote
        probes += more
        if found is None:
            # hold, never guess: one session across every candidate names the session, not a commit
            who = {c.session for c in cands}
            names = [c.sha[:10] for c in cands]
            if len(who) == 1 and None not in who:
                s = next(iter(who))
                lab = OWN if s == closer else PEER
                return Cause(node, "test", lab, f"turned red by one of {len(cands)} code commits, all by {s}; "
                                                f"{note}", repo="code", session=s,
                             cluster=cluster_of(s, e.t), candidates=names, probes=probes)
            return Cause(node, "test", UNKNOWN, f"turned red by one of {len(cands)} code commits by "
                                                f"{', '.join(sorted(str(x) for x in who))}; {note}",
                         repo="code", candidates=names, probes=probes)
        e = found
    label, why = label_event(e, closer, cluster_of)
    return Cause(node, "test", label, why + note, commit=e.sha, repo=e.repo, session=e.session,
                 cluster=cluster_of(e.session, e.t) if e.session else None, probes=probes)


# ------------------------------------------------------------------ gates (pure: no new runs)
def _gate_name(item: str) -> str:
    return item.split(":", 1)[0].split(" (", 1)[0].strip()


def contradicted_turns(pairs: Sequence[dict], *, failing: Iterable[str], green: str = "GREEN"
                       ) -> Dict[str, List[str]]:
    """F233 / CL-987: each turn of a gate's (parent, commit) pairs (`handoff_check.attribute_fold_gates`, first-parent
    order, oldest first) that a LATER pair contradicts: turn commit -> the later commits whose parent or own state
    read `green`. Such a state carries the turning commit and passed, so the turn is not shown to cause the head's
    red (F182 -247: da3d8f64 GREEN->RED, then 1fb578b6 GREEN->GREEN). A turn with no later GREEN is not here: it
    persisted, or nothing after it ran. A later green is weak evidence of innocence (Gruber et al. 2021; Haben et al.
    2023), so a contradicted turn reads UNKNOWN, never ENV or PEER."""
    failing = set(failing)
    out: Dict[str, List[str]] = {}
    for i, p in enumerate(pairs):
        if p.get("at_parent") in failing or p.get("at_commit") not in failing:
            continue
        later = [q["commit"] for q in pairs[i + 1:] if green in (q.get("at_parent"), q.get("at_commit"))]
        if later:
            out[p["commit"]] = later
    return out


def gate_causes(detail: dict, *, closer: str, commits: Sequence[dict],
                selects: Callable[[Sequence[str], str], bool],
                cluster_of: Callable[[str, int], Optional[str]]) -> List[Cause]:
    """The causes of check G's reds from its own detail (`read_fold_gates`'s `blocks`, `named`, `peer`).
    `commits` are the commits between the fold's base and head that are NOT the fold's own, each {sha, session,
    t, paths}; `selects(paths, gate)` says whether a commit's paths select the gate."""
    out: List[Cause] = []
    for item in detail.get("blocks") or []:
        g = _gate_name(item)
        if "no result" in item:
            out.append(Cause(g, "gate", UNKNOWN, f"no result at the fold's head: {item[:200]}"))
        elif any(w in item for w in ("TIMEOUT", "ERROR")):
            out.append(Cause(g, "gate", ENV, f"timed out or errored, not a verdict on the code: {item[:200]}"))
        elif ((detail.get("attribution") or {}).get(g) or {}).get("verdict") == "UNATTRIBUTED" and \
                contradicted_turns(detail["attribution"][g].get("pairs") or [], failing=("RED", "TIMEOUT", "ERROR")):
            # CL-987: every turn the window found was contradicted by a later GREEN state carrying it; the close
            # still blocks (UNATTRIBUTED, as FOLD did), but no fold commit is named as the cause
            ct = contradicted_turns(detail["attribution"][g]["pairs"], failing=("RED", "TIMEOUT", "ERROR"))
            said = "; ".join(f"{c[:10]} turned it failing, then {', '.join(x[:10] for x in later)} (carrying it) "
                             f"read GREEN" for c, later in ct.items())
            out.append(Cause(g, "gate", UNKNOWN, f"no fold commit is shown to cause it: {said}; a flake under load "
                                                 f"or a later turn. Still blocking: {item[:160]}",
                             candidates=[c[:10] for c in ct]))
        else:
            out.append(Cause(g, "gate", OWN, f"the fold's own regression by its (parent, commit) window: "
                                             f"{item[:200]}"))
    for item in detail.get("named") or []:
        out.append(Cause(_gate_name(item), "gate", UNKNOWN, f"red at base and head, older than the fold: "
                                                            f"{item[:200]}"))
    for item in detail.get("peer") or []:
        g = _gate_name(item)
        hit = [c for c in commits if selects(c.get("paths") or [], g)]
        who = sorted({c.get("session") or "?" for c in hit})
        if not hit:
            out.append(Cause(g, "gate", ENV, "no commit between the fold's base and head selects it, so the "
                                             "bytes it reads did not change: the environment changed"))
        elif len(who) == 1 and who[0] != "?" and who[0] != closer:
            c = hit[-1]
            out.append(Cause(g, "gate", PEER, f"only {who[0]} changed what it reads between the fold's base and "
                                              f"head", commit=c["sha"], repo="code", session=who[0],
                             cluster=cluster_of(who[0], int(c.get("t") or 0)),
                             candidates=[x["sha"][:10] for x in hit]))
        else:
            out.append(Cause(g, "gate", UNKNOWN, f"{len(hit)} commit(s) by {', '.join(who)} select it",
                             candidates=[x["sha"][:10] for x in hit]))
    return out


# ------------------------------------------------------------------ the record line and the fault draft
def line(c: Cause) -> str:
    return CAUSE_PREFIX + json.dumps(asdict(c), sort_keys=True)


def parse(text: str) -> List[dict]:
    """Every cause a close printed, in order; a torn line is skipped, never guessed."""
    out = []
    for ln in text.splitlines():
        if ln.startswith(CAUSE_PREFIX):
            try:
                out.append(json.loads(ln[len(CAUSE_PREFIX):]))
            except ValueError:
                continue
    return out


def summary(c: dict) -> str:
    return f"[{c.get('label')}] {c.get('red')}: {c.get('evidence')}"


def peer_draft(c: dict, *, closer_cluster: str) -> dict:
    """The exact-node fault row a PEER red owes, as the door's draft JSON (`tools/log_fault.py --draft`). The cells
    the door makes the invoker decide are left as `<decide>`; the door refuses them until a session fills them."""
    who = f"{c.get('session')}" + (f" ({c.get('cluster')})" if c.get("cluster") else "")
    return {
        "fault": f"**[GOVERNANCE]** `{c.get('red')}` reads red since {c.get('repo')} commit "
                 f"{str(c.get('commit') or '')[:10]} by {who}",
        "where": "`<decide: the module the fix changes>`",
        "today": f"The {closer_cluster} close read it red and could not close; its own work does not cause it",
        "evidence": f"located by the close's culprit finding (adaptive_apex/governance/red_cause.py): "
                    f"{c.get('evidence')}; probes {', '.join(c.get('probes') or [])}",
        "why": "<decide>", "owner": "eng", "needs_ruling": "no",
        "fault_class": "<decide>", "class_comment": "<decide>",
        "owner_module": "<decide>", "cluster": c.get("cluster") or "<decide>",
    }

