r"""HC.governance.assignments — is every handed build being FINISHED by its
session? (F91 / CL-305, addendum 773)

Hussain, verbatim (addendum 773): *"what i dont want is for it to not leave
any build unfinished for the next session to pick it up"*. The assignments
ledger (`adaptive_apex/governance/assignments.py`) records who owns a cluster,
and the verifier (`adaptive_apex/governance/handoff_check.py`) decides DONE.
This module is the nightly that watches both.

FOUR CONDITIONS, each named with the session it belongs to
=============================================================
  STALL          an OPEN assignment with no PROGRESS for N run days or more.
                 PROGRESS is any of:
                 - an assignments event;
                 - a commit after the hand-out whose message names the cluster
                   key or one of its CL ids;
                 - a claims-ledger row by the owning session on the cluster.
                 An assignment whose every open row waits in the rulings queue
                 reads WAITING_ON_RULING, never STALL (R-F91-4). The wait is
                 the assistant's to carry, not the session's.
  ORPHAN         a cluster with open rows whose newest assignment is CLOSED
                 and none OPEN: a row landed after the build was finished, and
                 nobody holds it.
  RELEASED_OPEN  the owning session released its claim on the cluster (and
                 did not re-claim) while the assignment is OPEN and rows are
                 open: the editing stopped and the work did not finish.
  REOPENED       a CLOSED assignment the verifier no longer passes. The nightly
                 writes `reopened` (the checker-reopens shape of addendum 665,
                 ruling 2). That act is the RULED behaviour, so it happens even
                 while this question is in shadow; only the alarm is shadowed.
  RULED_UNHELD   (CL-314, ruled by Hussain, addendum 792) a row the assistant
                 recorded as RULED (`ruled` on the assignments ledger) that is:
                 - still unsettled: a CL id among the live open rows, or any
                   non-CL id, which no record settles;
                 - held by no assignment that covers it, where covers means on
                   its cluster or with the row among its rows, and held means
                   OPEN now or CLOSED on or after the ruling day;
                 - ruled at least RULED_UNHELD_DAYS before `run_on`.
                 Addendum 773 §5: a ruled row is handed back in the same turn
                 as the ruling, and never parked. The session field reads
                 UNASSIGNED. A row held and closed with the row still open is
                 ORPHAN's to name, not this condition's.
  WITHDRAWN_UNHELD (CL-343) an open row of a withdrawn KEY that the
                 successor's current assignment does not hold.
  MOVED_UNHELD   (CL-388) an open row a `row_moved` took out of a cluster's
                 current assignment that the successor holds neither on the
                 board nor in its current (not withdrawn) assignment: the move
                 left the row with nobody. The session field is the one that
                 moved it out.
  EXTRA_HANDS    (F191 / CL-730) a session holding MORE than one OPEN hand that
                 is still its work (`dispatcher.busy_hands`: no close QUEUED,
                 RUNNING or CLOSED), against Hussain's one cluster per context
                 (CL-692 / R-CL667-1). `assignments.hand` refuses a new one
                 since CL-730; this names any written before or around it. The
                 receipt is keyed by SESSION, in the cluster field.
  LEFTOVER_LOST  (CL-773, register I61) an addendum from 700 on whose
                 LEFTOVERS block holds an untagged line, an id that no longer
                 resolves, or a RULING tag the sitting cannot see. EVERY block
                 is read, not only closing addenda; it names (keyed
                 `addendum-N`, the heading's session) and reopens nothing.

N = 3 run days (R-F91-1, PROVISIONAL), derived from data: git log since
2026-10-01 has 156 gaps between consecutive commits naming the same cluster,
p90 68.2 h and p95 93.4 h. It equals `receipt_findings.AMBER_PERSISTENCE_DAYS`.

WHAT IT WRITES
===============
One receipt per condition, `HC.governance.assignments.<KIND>.<cluster>`, under
the ARCHITECTURE checker. The work-order inlet drops CAPABILITY receipts
(`order_freshness.mechanical_receipt_keeps`), so a CAPABILITY receipt here
would file no order. It also writes one summary receipt,
`HC.governance.assignments`, and `data/health/assignments_health.json`. The
alert rule, the digest line and the scoreboard's half-finished column read
that file. In SHADOW every AMBER reads SKIPPED with "would read AMBER", and
the record says `shadow: true`, so nothing pages.

DETERMINISM: `run_on` is threaded in, and git and the ledgers are read as
records.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from adaptive_apex.governance import assignments as AS

from .ledger import CheckReceipt

QUESTION = "HC.governance.assignments"
COMPONENT = (50, "Harness itself")
CHECKER = "ARCHITECTURE"
STALL_DAYS = 3            # R-F91-1, derived (see the docstring)
#: CL-314 (addendum 792). Chosen a priori: R-F91-1's unit, and the smallest
#: unit the nightly resolves. This is prod-18's proposal, which Hussain
#: accepted as stated. A ruling and a hand-out on the same date read silent.
RULED_UNHELD_DAYS = 1
RECORD = os.path.join("data", "health", "assignments_health.json")
KINDS = ("STALL", "SECOND_LOOK", "ORPHAN", "RELEASED_OPEN", "REOPENED", "RULED_UNHELD",
         "EXCUSE_STALE", "WITHDRAWN_UNHELD", "MOVED_UNHELD", "RUNG_TWO_HOLDING", "EXTRA_HANDS",
         "UNOWNED_ITEM", "LEFTOVER_LOST", "STOPPED_HOLDER")
#: CL-773: the first addendum under the LEFTOVERS tag rule. Primary source: ledger
#: addendum 700 (2026-10-13), which ruled the tags; a block before it was under no tag
#: rule, so reading it would name lines no rule bound.
LEFTOVER_RULE_ADDENDUM = 700
UNASSIGNED = "UNASSIGNED"
REPO = Path(__file__).resolve().parents[2]


def _days(a: str, b: str) -> int:
    return (_dt.date.fromisoformat(b) - _dt.date.fromisoformat(a)).days


def git_progress_days(cluster: str, rows: Iterable[str], since: str, until: str,
                      repo: Path = REPO) -> List[str]:
    """Dates of commits from `since` to `until` whose message names the key
    or one of the rows (a row is matched as CL-<n> exactly)."""
    pats = [re.escape(cluster)] + [rf"\bCL-{re.escape(str(r).replace('CL-', ''))}\b" for r in rows]
    rx = re.compile("|".join(pats))
    r = subprocess.run(["git", "log", f"--since={since} 00:00", f"--until={until} 23:59:59",
                        "--format=%ad%x1f%B%x1e", "--date=short"], cwd=str(repo),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = []
    for rec in r.stdout.split("\x1e"):
        if "\x1f" not in rec:
            continue
        d, body = rec.strip().split("\x1f", 1)
        if rx.search(body):
            out.append(d.strip())
    return out


# ---------------------------------------------------- R5 (CL-350, addendum 829)
#: A subject that LEADS with an F-number, after an optional record prefix -
#: the CL-339 subject rule applied to commits. "First F-number anywhere in the
#: subject" was measured and rejected: it counted mentions such as
#: "Addendum 816 ...: R-F97-3 RULED ... F10 ..." (research/f91_progress_rule).
_LEADS = re.compile(r"^(?:(?:Dated note under addendum \d+|Addendum \d+|Presentation list|Register)"
                    r"(?: \([^)]*\))?: )?(F\d+)(?![0-9A-Za-z])")
_SESSION_PREFIX = "adaptive-apex-oneclick-"


def _norm_session(s: Optional[str]) -> Optional[str]:
    return s[len(_SESSION_PREFIX):] if s and s.startswith(_SESSION_PREFIX) else s


def commit_session(message: str) -> Optional[str]:
    """The `Commit-Session` trailer safe_commit stamps (CL-350), or None for a
    LEGACY commit. Only the trailer block is read: a session named in prose is
    not a session."""
    from adaptive_apex.governance.safe_commit import SESSION_TRAILER_KEY
    paras = (message or "").replace("\r\n", "\n").rstrip("\n").split("\n\n")
    for ln in (paras[-1].splitlines() if len(paras) > 1 else []):
        if ln.startswith(f"{SESSION_TRAILER_KEY}:"):
            return ln.split(":", 1)[1].strip() or None
    return None


def commit_kind(c: dict, cluster: str, rows: Iterable[str], owner: str) -> str:
    """R-F91-2 as REDESIGNED (R5), RATIFIED by Hussain in addendum 829:
    PROGRESS when the commit is the owner's (or LEGACY) and names the cluster
    by full key, own CL id, or a subject that leads with its F-number; WEAK
    when the owner's (or a legacy) commit names it only by the short F-number
    elsewhere; '' for another session's commit, in any form."""
    sess = _norm_session(c.get("session"))
    if sess is not None and sess != _norm_session(owner):
        return ""
    num = re.match(r"(F\d+)-", cluster)
    num = num.group(1) if num else ""
    pats = [re.escape(cluster)] + [rf"\bCL-{re.escape(str(r).replace('CL-', ''))}\b" for r in rows]
    body = c.get("body") or ""
    lead = _LEADS.match(c.get("subject") or "")
    leads = bool(num and lead and lead.group(1) == num)
    if sess is None and c.get("vault"):
        # a LEGACY VAULT commit (no trailer): the old rule never read the
        # vault, so it is read strictly - its fold LEADS with the cluster; one
        # naming a row id may be another session's act (vault 93c1d0c, a
        # ruling recorded on F07's row, hid F07's real stall when it counted)
        if leads:
            return "PROGRESS"
        return "WEAK" if re.search("|".join(pats), body) or (
            num and re.search(rf"(?<![A-Za-z0-9-]){num}(?![0-9A-Za-z])", body)) else ""
    if re.search("|".join(pats), body) or leads:
        return "PROGRESS"
    if num and re.search(rf"(?<![A-Za-z0-9-]){num}(?![0-9A-Za-z])", body):
        return "WEAK"
    return ""


def progress_signals(cluster: str, rows: Iterable[str], owner: str,
                     commits: Iterable[dict]) -> tuple:
    """(progress days, {day: [weak commit ids]}) for one cluster's owner."""
    rows = list(rows)
    prog, weak = set(), {}
    for c in commits:
        k = commit_kind(c, cluster, rows, owner)
        if k == "PROGRESS":
            prog.add(c["day"])
        elif k == "WEAK":
            weak.setdefault(c["day"], []).append(c["sha"])
    return prog, weak


def git_commits(since: str, until: str, repos: Iterable[Path],
                vault: Optional[Path] = None) -> List[dict]:
    """Every commit in `repos` from `since` to `until`: sha (prefixed by the
    repo's folder name when more than one is read), day, subject, body and its
    `Commit-Session`. The vault is read too: its fold rows are commits."""
    repos = [Path(r) for r in repos]
    out: List[dict] = []
    for repo in repos:
        if not (repo / ".git").exists():
            continue
        r = subprocess.run(["git", "log", f"--since={since} 00:00", f"--until={until} 23:59:59",
                            "--format=%h%x1f%ad%x1f%B%x1e", "--date=short"], cwd=str(repo),
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        tag = (repo.name + ":") if len(repos) > 1 else ""
        for rec in r.stdout.split("\x1e"):
            if "\x1f" not in rec:
                continue
            h, d, body = rec.strip().split("\x1f", 2)
            out.append({"sha": tag + h.strip(), "day": d.strip(), "subject": body.split("\n", 1)[0],
                        "body": body, "session": commit_session(body),
                        "vault": vault is not None and repo.resolve() == Path(vault).resolve()})
    return out


def claims_rows(repo: Path = REPO) -> List[dict]:
    from adaptive_apex.governance.fold_claims import LEDGER_REL, load
    p = repo / LEDGER_REL
    return load(str(p)) if p.exists() else []


def assess(run_on: str, *, state: Dict[str, List[AS.Assignment]],
           clusters: Dict[str, object], open_rows: set,
           verify_f: Callable[[str], dict],
           progress_f: Callable[[str, Sequence[str], str, str], List[str]],
           claims: Sequence[dict], ruling_rows: set = frozenset(),
           reopen_f: Optional[Callable[[str, dict], None]] = None,
           ruled: Optional[Dict[str, dict]] = None,
           weak_f: Optional[Callable[[str, Sequence[str], str, str], Dict[str, List[str]]]] = None,
           red_f: Optional[Callable[[List[str]], set]] = None,
           noted_f: Optional[Callable[[str, set], set]] = None) -> dict:
    """Pure over its inputs (except `reopen_f`, the ruled act). Returns
    {findings, half_finished, waiting_on_ruling, checked}.

    `noted_f(cluster, open rows)` (F91 / CL-1002, 2026-11-30, session A14): the rows the cluster's committed
    fold note disposes, the close's own reader (`handoff_check.noted_rows`, CL-676). They are subtracted from
    the cluster's open rows here as check R subtracts them, so a finished cluster waiting on the close runner
    no longer reads RELEASED_OPEN or ORPHAN (F235 read RELEASED_OPEN on CL-869 for ten nights). STALL reads the
    hand, not its rows, and is unchanged: a hand whose rows are all disposed still owes its close. Without it
    nothing is subtracted, as before."""
    findings: List[dict] = []
    waiting: List[str] = []
    for cluster, hist in sorted(state.items()):
        a = hist[-1]
        c = clusters.get(cluster)
        rows_all = [str(r).replace("CL-", "") for r in (list(getattr(c, "rows", ()) or ()) + a.all_rows)]
        open_now = sorted({r for r in rows_all if r in open_rows})
        if open_now and noted_f is not None:                    # CL-1002: as check R reads it
            done = set(noted_f(cluster, set(open_now)) or ())
            open_now = [r for r in open_now if r not in done]
        findings += moved_unheld(cluster, a, state=state, clusters=clusters, open_rows=open_rows)
        if a.state == "WITHDRAWN":
            # CL-343: a retired KEY is never re-verified (its cluster is gone);
            # its open rows must be held by the successor's current assignment
            succ = (state.get(a.moved_to or "") or [None])[-1]
            sc = clusters.get(a.moved_to or "")
            held = set()
            if succ is not None and succ.state != "WITHDRAWN":
                held = {str(r).replace("CL-", "") for r in
                        list(getattr(sc, "rows", ()) or ()) + succ.all_rows}
            unheld = [r for r in open_now if r not in held]
            if unheld:
                findings.append({"kind": "WITHDRAWN_UNHELD", "cluster": cluster,
                                 "session": a.session,
                                 "detail": f"{cluster} was withdrawn by {a.session} and moved "
                                           f"to {a.moved_to}, which holds no assignment for "
                                           f"open row(s) {['CL-' + r for r in unheld]}"})
            continue
        if a.state == "CLOSED":
            if open_now:
                findings.append({"kind": "ORPHAN", "cluster": cluster, "session": a.session,
                                 "detail": f"{cluster} was {'released' if a.released else 'closed'} by "
                                           f"{a.session} on {a.closed_on} "
                                           f"and now holds open row(s) "
                                           f"{['CL-' + r for r in open_now]} with no owner"})
            if a.released:
                # F140 / CL-756: a RELEASE is pooled, not finished: nothing to verify and no one to reopen
                # it onto. Its open rows are named ORPHAN above; the dispatcher offers it.
                continue
            v = verify_f(cluster)
            if not v.get("passed"):
                if reopen_f is not None:
                    reopen_f(cluster, v)
                findings.append({"kind": "REOPENED", "cluster": cluster, "session": a.session,
                                 "detail": f"{cluster}, closed by {a.session} on {a.closed_on}, "
                                           f"no longer verifies: " + "; ".join(v.get("missing") or [])[:300]})
            continue
        # OPEN
        if open_now and all(r in ruling_rows for r in open_now):
            waiting.append(cluster)
        else:
            days = [a.handed_on] + [str(e.get("on")) for e in a.events if e.get("on")]
            days += progress_f(cluster, open_now or rows_all, a.handed_on, run_on)
            days += [str(r.get("on")) for r in claims
                     if r.get("cluster") == cluster and r.get("session") == a.session
                     and str(r.get("on", "")) >= a.handed_on]
            last = max(d for d in days if d and d <= run_on)
            gap = _days(last, run_on)
            if gap >= STALL_DAYS:
                # R5 (CL-350): a WEAK commit in the silent window - a mention
                # that may be work under another name - reads SECOND_LOOK in
                # place of the stall, its commits attached; it never adds one
                weak = []
                if weak_f is not None:
                    for d, shas in sorted((weak_f(cluster, open_now or rows_all, a.handed_on,
                                                  run_on) or {}).items()):
                        if last < d <= run_on:
                            weak += list(shas)
                if weak:
                    findings.append({"kind": "SECOND_LOOK", "cluster": cluster, "session": a.session,
                                     "detail": f"{cluster} OPEN to {a.session} since {a.handed_on}: "
                                               f"no progress for {gap} day(s) (last {last}; N = "
                                               f"{STALL_DAYS}), but {len(weak)} commit(s) name it "
                                               f"in passing - look at: {', '.join(weak[:8])}"})
                else:
                    findings.append({"kind": "STALL", "cluster": cluster, "session": a.session,
                                     "detail": f"{cluster} OPEN to {a.session} since {a.handed_on}: "
                                               f"no progress for {gap} day(s) (last {last}; N = {STALL_DAYS})"})
        rel = [r for r in claims if r.get("cluster") == cluster and r.get("session") == a.session
               and str(r.get("on", "")) >= a.handed_on]
        # R-F91-4 (RATIFIED, addendum 826): a cluster whose every open row waits
        # on a ruling is WAITING_ON_RULING - its released claim is not half-done
        if rel and rel[-1].get("verb") == "release" and open_now and cluster not in waiting:
            findings.append({"kind": "RELEASED_OPEN", "cluster": cluster, "session": a.session,
                             "detail": f"{a.session} released its claim on {cluster} on "
                                       f"{rel[-1].get('on')} with row(s) "
                                       f"{['CL-' + r for r in open_now]} still open"})
    findings += ruled_unheld(run_on, state=state, ruled=ruled or {}, open_rows=open_rows)
    if red_f is not None:
        findings += excuse_stale(run_on, state=state, red_f=red_f)
    half = sorted({f["cluster"] for f in findings if f["kind"] in ("STALL", "RELEASED_OPEN")})
    return {"findings": findings, "half_finished": half, "waiting_on_ruling": waiting,
            "checked": sorted(state)}


def rung_two_holding(state: Dict[str, List[AS.Assignment]], standings: dict) -> List[dict]:
    """R-LAW-4 (ledger addendum 943; F121 / CL-448): *"the nightly's F91
    question names a session on rung 2 with an open hand"*. The rung is read
    from the shell law's refusal record only (`sanction_ladder`), never from
    a trailer or an attribution."""
    out = []
    for cluster, hist in sorted(state.items()):
        if not hist or hist[-1].state != "OPEN":
            continue
        st = standings.get(hist[-1].session)
        if st is not None and st.rung >= 2:
            out.append({"kind": "RUNG_TWO_HOLDING", "cluster": cluster, "session": st.session,
                        "detail": (f"on rung {st.rung} of the sanction ladder ({st.refusals} refused "
                                   f"act(s) in 14 days: {', '.join(st.ids)}) and holding {cluster} "
                                   "OPEN; the record goes to Hussain (addendum 943)")})
    return out


def extra_hands_findings(state: Dict[str, List[AS.Assignment]], jobs: dict) -> List[dict]:
    """F191 / CL-730: one EXTRA_HANDS finding per session holding more than one busy hand. `jobs` is
    `close_queue.fold`'s; the reading is `dispatcher.extra_hands`, the dispatcher's own."""
    from adaptive_apex.governance import dispatcher as DP
    return [{"kind": "EXTRA_HANDS", "cluster": s, "session": s,
             "detail": (f"{s} holds {len(keys)} OPEN hands with no close submitted ({', '.join(keys)}); "
                        "one cluster per context (CL-692 / R-CL667-1): release all but one")}
            for s, keys in sorted(DP.extra_hands(state, jobs).items())]


_HEAD_SESSION = re.compile(r"\bsession ([A-Za-z0-9][A-Za-z0-9-]*)")


def leftover_findings(ledger: str, *, known_cl: Callable[[str], bool],
                      active_f: Optional[Callable[[str], Optional[bool]]] = None,
                      ruling_f: Optional[Callable[[str], Optional[bool]]] = None,
                      since: int = LEFTOVER_RULE_ADDENDUM) -> List[dict]:
    """CL-773 (F91, register I61): one LEFTOVER_LOST per addendum, from `since`
    on, whose LEFTOVERS block holds an untagged line, an id that no longer
    resolves, or a RULING tag the sitting cannot see (FIX_DRILL.md's
    2026-10-13 addition, rule 4: *"The nightly reads the block"*).

    It reads EVERY block - a dated note, a row finished mid-cluster, a release -
    where REOPENED re-verifies one closing addendum per CLOSED cluster. It
    reads the structured block only, never free text (I61: 672's keyword scan
    made 24 false hits in 60 rows). The FIXED-in-diff leg is the close's
    (`handoff_check.verify`): a build's diff is history and cannot change after
    it, so re-reading it nightly adds nothing. Register I61 keeps the question
    in shadow until the detector gate admits it, so it NAMES and reopens
    nothing; the session is the one the addendum's heading names."""
    from adaptive_apex.governance import handoff_check as HC
    out = []
    for n, _d, text in HC.addendum_blocks(ledger):
        if n < since or HC.leftovers_lines(text) is None:
            continue
        ok, why = HC.check_leftovers(text, known_cl, active_f=active_f, ruling_f=ruling_f)
        if ok:
            continue
        m = _HEAD_SESSION.search(text.splitlines()[0] if text else "")
        out.append({"kind": "LEFTOVER_LOST", "cluster": f"addendum-{n}",
                    "session": _norm_session(m.group(1)) if m else UNASSIGNED,
                    "detail": f"addendum {n}'s LEFTOVERS block: {why}: tag each line "
                              f"(FIX_DRILL.md, 2026-10-13) in a dated note under it"})
    return out


def stopped_holder_findings(state: Dict[str, List[AS.Assignment]],
                            registry: Optional[Dict[str, str]]) -> List[dict]:
    """CL-818: one STOPPED_HOLDER per OPEN hand whose session the session registry does not read as
    running, so the work is held by nobody. The registry is `build_progress.registry_names` ({name: LIVE |
    UNREAD}; absent = not running), the reading `stall_reader` already makes on demand.

    GUARDED (research/R-CL818-826-843-dead-holders-and-move-correction.md, differential 1a): with no
    registry, or none of its entries LIVE, the reading is UNMEASURED and names nothing, so a night with no
    session up, or a machine stop, is never read as every holder dying. An UNREAD name is not named.
    Silence alone is not used: live sessions have been quiet 43-68 h and come back (the note's
    measurement), so no time threshold enters here."""
    if not registry or "LIVE" not in registry.values():
        return []
    from adaptive_apex.governance.stall_reader import norm_session
    running = {norm_session(k) for k in registry}
    out: List[dict] = []
    for cluster, hist in sorted(state.items()):
        a = hist[-1]
        if a.state != "OPEN" or norm_session(a.session) in running:
            continue
        out.append({"kind": "STOPPED_HOLDER", "cluster": cluster, "session": a.session,
                    "detail": f"{cluster} OPEN to {a.session} since {a.handed_on}, a session the "
                              f"registry does not read as running: held by nobody at work"})
    return out


def _session_registry() -> Optional[Dict[str, str]]:
    """The registry at the edge: None when its folder is absent (UNMEASURED)."""
    from adaptive_apex.governance import build_progress as BP
    from adaptive_apex.governance import shell_law as SL
    return BP.registry_names(SL.SESSIONS_DIR, BP.pid_alive) if os.path.isdir(SL.SESSIONS_DIR) else None


def unowned_findings(items: Sequence[dict]) -> List[dict]:
    """CL-771 (F202): one UNOWNED_ITEM per OPEN register item no cluster can
    own (`tools/fold_clusters.py` `unowned_items`). The board reads clusters,
    and clusters hold CL rows only, so such an item reached no session and no
    nightly condition; it is named here under its own id, with no owner."""
    return [{"kind": "UNOWNED_ITEM", "cluster": u["qid"], "session": "nobody",
             "detail": f"{u['qid']} ({u.get('register')}:{u.get('line')}) reads OPEN and no "
                       f"OPEN CL row in a cluster carries it"
                       + (f" (its CL members {['CL-' + m for m in u.get('members') or []]} "
                          f"are all closed)" if u.get("members") else "")
                       + ": close it with evidence, or give it a CL row through the door"}
            for u in items]


def moved_unheld(cluster: str, a: AS.Assignment, *, state: Dict[str, List[AS.Assignment]],
                 clusters: Dict[str, object], open_rows: set) -> List[dict]:
    """CL-388: each open row `a` moved out whose successor holds it nowhere."""
    out = []
    for row, mv in sorted((getattr(a, "moved_out", None) or {}).items()):
        if row not in open_rows:
            continue                                       # folded: nothing to hold
        to = str(mv.get("moved_to") or "")
        succ = (state.get(to) or [None])[-1]
        held = {str(r).replace("CL-", "") for r in list(getattr(clusters.get(to), "rows", ()) or ())}
        if succ is not None and succ.state != "WITHDRAWN":
            held |= {AS._norm(r) for r in succ.all_rows}
        if succ is None or succ.state == "WITHDRAWN" or row not in held:
            out.append({"kind": "MOVED_UNHELD", "cluster": cluster, "session": a.session,
                        "detail": f"CL-{row} was moved out of {cluster} to {to} on "
                                  f"{mv.get('on')} (by {mv.get('by')}), and {to} "
                                  + ("has no assignment" if succ is None else
                                     "is withdrawn" if succ.state == "WITHDRAWN" else
                                     "does not hold it on the board or in its assignment")
                                  + f": hand it (tools/assignments.py hand {to})"})
    return out


def ruled_unheld(run_on: str, *, state: Dict[str, List[AS.Assignment]],
                 ruled: Dict[str, dict], open_rows: set) -> List[dict]:
    """CL-314: each ruled, unsettled row that no covering assignment held, at
    least RULED_UNHELD_DAYS after its ruling (see the docstring)."""
    out = []
    for row, e in sorted(ruled.items()):
        on, cluster = str(e.get("on", "")), str(e.get("cluster", ""))
        if not on or on > run_on or _days(on, run_on) < RULED_UNHELD_DAYS:
            continue
        is_cl = str(e.get("row", "")).strip().startswith("CL-") or row.isdigit()
        if is_cl and row not in open_rows:
            continue                                       # settled
        held = False
        for c, hist in state.items():
            for a in hist:
                # CL-388: a cluster no longer covers a row its assignment moved out
                covers = ((c == cluster and row not in (getattr(a, "moved_out", None) or {}))
                          or row in {AS._norm(r) for r in a.all_rows})
                if covers and (a.state == "OPEN" or (a.closed_on or "") >= on):
                    held = True
        if not held:
            out.append({"kind": "RULED_UNHELD", "cluster": cluster or row, "session": UNASSIGNED,
                        "detail": f"{e.get('row')} was RULED in addendum {e.get('addendum')} on "
                                  f"{on} (recorded by {e.get('by')}) and no session holds it "
                                  f"after {_days(on, run_on)} day(s): hand it "
                                  f"(tools/assignments.py hand {cluster or '<cluster>'})"})
    return out


def excuse_stale(run_on: str, *, state: Dict[str, List[AS.Assignment]],
                 red_f: Callable[[List[str]], set]) -> List[dict]:
    """R-F91-7's closure, E6: an excused node id still red STALL_DAYS or more
    after its FIRST excuse (a re-logged row never restarts the count), named
    with the session that holds the debt."""
    from adaptive_apex.governance.handoff_check import excuse_anchor
    nids = sorted({n for hist in state.values() for a in hist for e in a.events
                   if e.get("event") == "closed"
                   for n in ((e.get("verdict") or {}).get("excused") or {})})
    due = []
    for n in nids:
        anc = excuse_anchor(n, state)
        if anc and _days(anc["on"], run_on) >= STALL_DAYS:
            due.append((n, anc))
    red = red_f([n for n, _ in due]) if due else set()
    out = []
    for n, anc in due:
        if n not in red:
            continue
        holder = AS.current(anc.get("cluster") or "", state=state)
        out.append({"kind": "EXCUSE_STALE", "cluster": anc.get("cluster") or "?",
                    "session": holder.session if holder else UNASSIGNED,
                    "detail": f"{n} was excused from {anc['excused_cluster']}'s close on "
                              f"{anc['on']} by {anc.get('row')} and is still red after "
                              f"{_days(anc['on'], run_on)} day(s) (N = {STALL_DAYS})"})
    return out


def receipts_from(run_on: str, result: dict, shadow: bool) -> List[CheckReceipt]:
    note = ("assignments ledger, the verifier (handoff_check), git log, the claims ledger, "
            "the rulings queue")
    out = []
    for f in result["findings"]:
        detail = f"[{f['session']}] {f['detail']}"
        outcome = "AMBER"
        if shadow:
            outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not "
                                          "raised; it would read AMBER: " + detail)
        out.append(_receipt(run_on, f"{QUESTION}.{f['kind']}.{f['cluster']}", outcome, note, detail))
    n = len(result["findings"])
    if not result["checked"]:
        out.append(_receipt(run_on, QUESTION, "SKIPPED", note,
                            "no assignment is recorded yet: nothing to grade"))
    else:
        by = {}
        for f in result["findings"]:
            by[f["kind"]] = by.get(f["kind"], 0) + 1
        summary = (f"{len(result['checked'])} cluster(s) assigned; " +
                   (", ".join(f"{k} {v}" for k, v in sorted(by.items())) or "no condition") +
                   (f"; waiting on a ruling: {result['waiting_on_ruling']}"
                    if result["waiting_on_ruling"] else ""))
        outcome = "AMBER" if n else "GREEN"
        if shadow and n:
            outcome, summary = "SKIPPED", "SHADOW — it would read AMBER: " + summary
        out.append(_receipt(run_on, QUESTION, outcome, note, summary))
    return out


def _receipt(run_on, qid, outcome, note, detail) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker=CHECKER, component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=qid, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def write_record(result: dict, run_on: str, shadow: bool, scoreboard: dict,
                 repo: Path = REPO) -> Path:
    p = repo / RECORD
    p.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps({"run_on": run_on, "shadow": shadow, **result,
                       "scoreboard": scoreboard}, indent=1, sort_keys=True)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(body, encoding="utf-8")
    os.replace(tmp, p)
    return p


def assignments_receipts(run_on: str, repo: str = ".", shadow: bool = True,
                         run_tests: bool = True, live: bool = True) -> List[CheckReceipt]:
    """The nightly's entry point; never raises (an ERROR receipt instead).
    `live` False (an estate copy): conditions are read, nothing is reopened
    and no record is written."""
    root = Path(repo).resolve()
    try:
        from adaptive_apex.governance import handoff_check as HC
        state = AS.load()
        ruled = AS.load_ruled()
        if not state and not ruled:
            return receipts_from(run_on, {"findings": [], "checked": [],
                                          "waiting_on_ruling": [], "half_finished": []}, shadow)
        clusters = HC.cluster_table()
        # its own name: this once rebound the `live` PARAMETER, so an estate
        # copy reopened assignments and wrote the record (fixed with CL-314)
        open_now = HC.live_open_rows()
        try:
            ruling = {str(q).replace("CL-", "") for q in HC._tools_module("fold_clusters").ruling_queue_ids()}
        except Exception:
            ruling = set()

        # R5 (CL-350): whose commit it is, read from both repositories
        from adaptive_apex.governance.id_registry import DEFAULT_VAULT
        _cache: Dict[tuple, List[dict]] = {}

        def _signals(c, rows, s, u):
            if (s, u) not in _cache:
                _cache[(s, u)] = git_commits(s, u, [root, DEFAULT_VAULT], vault=DEFAULT_VAULT)
            owner = (state.get(c) or [None])[-1]
            return progress_signals(c, rows, owner.session if owner else "", _cache[(s, u)])

        def reopen(cluster, v):
            AS.reopen(cluster, by=f"nightly {QUESTION}", on=run_on, verdict=v)

        # F91 / CL-1002: the close's own reader of a fold note's rows (`handoff_check.noted_rows`, CL-676), so
        # the nightly reads "is this row open" as check R does; one register index serves every cluster's call
        _idx: list = []

        def _noted(cluster, live_rows):
            fc = HC._tools_module("fold_clusters")
            if not _idx:
                from adaptive_apex.governance.id_registry import build_index
                _idx.append(build_index())
            with fc.one_read(_idx[0]):
                return HC.noted_rows(cluster, live_rows, root)

        result = assess(run_on, state=state, clusters=clusters, open_rows=open_now,
                        verify_f=lambda c: HC.verify(c, state=state, clusters=clusters,
                                                     open_rows=open_now, run_tests=run_tests,
                                                     # CL-625: the tests one step out (handoff_check NIGHTLY_ARM), not the closure
                                                     select_f=lambda fs, extra=(): HC.select_tests(
                                                         fs, extra=extra, closure=False)),
                        progress_f=lambda c, rows, s, u: sorted(_signals(c, rows, s, u)[0]),
                        weak_f=lambda c, rows, s, u: _signals(c, rows, s, u)[1],
                        claims=claims_rows(root), ruling_rows=ruling,
                        reopen_f=reopen if live else None, ruled=ruled,
                        red_f=(lambda ns: set(HC.run_pytest(ns, root)[2]) if ns else set())
                        if run_tests else None,
                        noted_f=_noted)
        from adaptive_apex.governance import sanction_ladder as LAD
        standings = LAD.live_standings(on=run_on, live=root)
        result["findings"] += rung_two_holding(state, standings)
        result["findings"] += extra_hands_findings(state, AS.close_jobs())    # CL-730; unreadable -> ERROR
        result["findings"] += stopped_holder_findings(state, _session_registry())    # CL-818
        result["findings"] += unowned_findings(                               # CL-771; unreadable -> ERROR
            HC._tools_module("fold_clusters").unowned_items())
        readers = HC.live_leftover_readers(open_now)                          # CL-773; unreadable -> ERROR
        result["findings"] += leftover_findings(
            HC.ledger_at_head(root), known_cl=readers["known_cl"],
            active_f=readers["active_f"], ruling_f=readers["ruling_f"])
        board = AS.scoreboard(AS.load(), result["half_finished"], standings=standings)
        if live:
            write_record(result, run_on, shadow, board, root)
        return receipts_from(run_on, result, shadow)
    except Exception as exc:                                   # pragma: no cover
        return [_receipt(run_on, QUESTION, "ERROR", "assignment_health",
                         f"the assignments question could not run: {exc!r}")]
