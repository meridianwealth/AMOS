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

**LIMITS.** One turn is assumed (bisection's own premise); two causes in one window locate only the first, and
the confirming re-run cannot see that. A repo commit is in the timeline only if `test_select` selects the test
from its paths, so a red caused by data the selector cannot see reads UNKNOWN at worst, never a wrong PEER. A
commit with no `Commit-Session` trailer reads UNKNOWN. The probe budget (`MAX_PROBES`) bounds the cost, not the
window.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

OWN, PEER, ENV, UNKNOWN = "OWN", "PEER", "ENV", "UNKNOWN"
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


def probes_needed(n: int) -> int:
    return 2 + (math.ceil(math.log2(n)) if n > 1 else 0) + 2


def find_turn(n: int, red_at: Callable[[int], Optional[bool]], max_probes: int = MAX_PROBES) -> dict:
    """Locate the first state that reads red among states 0..n, where state 0 is the window's start and state n
    the head. `red_at(i)` is True (red), False (green) or None (the probe could not run). Returns {"turn": k,
    "probes": [...]} with k in 1..n, or {"label": ENV|UNKNOWN, "why": ..., "probes": [...]}."""
    probes: List[str] = []

    def probe(i: int) -> Optional[bool]:
        r = red_at(i)
        probes.append(f"{i}:{'red' if r else 'green' if r is False else 'no run'}")
        return r

    head = probe(n)
    if head is None:
        return {"label": UNKNOWN, "why": "the probe at the head could not run", "probes": probes}
    if head is False:
        return {"label": ENV, "why": "green on a clean probe at the same commits: the red came from what the "
                                     "close read beyond them (a live store, an unsaved vault edit) or a flake",
                "probes": probes}
    if n < 1:
        return {"label": UNKNOWN, "why": "no commit in the window to locate a turn in", "probes": probes}
    if probes_needed(n) > max_probes:
        return {"label": UNKNOWN, "why": f"{n} commits in the window need {probes_needed(n)} probes, over the "
                                         f"budget of {max_probes}", "probes": probes}
    start = probe(0)
    if start is None:
        return {"label": UNKNOWN, "why": "the probe at the window's start could not run", "probes": probes}
    if start:
        return {"label": UNKNOWN, "why": "already red at the window's start (the hand-out day): the turn is older "
                                         "than this close reads", "probes": probes}
    lo, hi = 0, n
    while hi - lo > 1:
        mid = (lo + hi) // 2
        r = probe(mid)
        if r is None:
            return {"label": UNKNOWN, "why": f"the probe at state {mid} could not run", "probes": probes}
        lo, hi = (lo, mid) if r else (mid, hi)
    if probe(lo) is not False or probe(hi) is not True:
        return {"label": UNKNOWN, "why": f"the turn between states {lo} and {hi} did not reproduce on the "
                                         "confirming re-run (a flake, or more than one cause)", "probes": probes}
    return {"turn": hi, "probes": probes}


def label_event(e: Event, closer: str, cluster_of: Callable[[str, int], Optional[str]]) -> Tuple[str, str]:
    """(label, evidence) for the commit that turned a red red."""
    if not e.session:
        return UNKNOWN, f"turned red by {e.repo} commit {e.sha[:10]}, which names no Commit-Session"
    if e.session == closer:
        return OWN, f"turned red by this session's own {e.repo} commit {e.sha[:10]}"
    return PEER, (f"turned red by {e.repo} commit {e.sha[:10]} of {e.session}"
                  + (f" ({cluster_of(e.session, e.t)})" if cluster_of(e.session, e.t) else ""))


def locate_test_red(node: str, *, closer: str, before: Tuple[str, str], events: Sequence[Event],
                    probe: Callable[[str, str, str], Optional[bool]],
                    cluster_of: Callable[[str, int], Optional[str]], max_probes: int = MAX_PROBES) -> Cause:
    """One failing test node's cause. `probe(node, code_sha, vault_sha)` runs the node at that state."""
    states = [state_at(before, events, i) for i in range(len(events) + 1)]
    r = find_turn(len(events), lambda i: probe(node, *states[i]), max_probes)
    if "turn" not in r:
        return Cause(node, "test", r["label"], r["why"], probes=r["probes"])
    e = events[r["turn"] - 1]
    label, why = label_event(e, closer, cluster_of)
    return Cause(node, "test", label, why, commit=e.sha, repo=e.repo, session=e.session,
                 cluster=cluster_of(e.session, e.t) if e.session else None, probes=r["probes"])


# ------------------------------------------------------------------ gates (pure: no new runs)
def _gate_name(item: str) -> str:
    return item.split(":", 1)[0].split(" (", 1)[0].strip()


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


# ------------------------------------------------------------------ the estate's readers (impure)
def _git(repo, *args: str) -> str:
    import subprocess
    from adaptive_apex.governance import git_env
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=git_env.scrubbed())
    return r.stdout if r.returncode == 0 else ""


def day_start(day: str) -> int:
    """Epoch seconds of `day` (YYYY-MM-DD) at 00:00 UTC. From the date, never from a clock."""
    import datetime as _dt
    return int(_dt.datetime.fromisoformat(day).replace(tzinfo=_dt.timezone.utc).timestamp())


def history(repo, head: str, t0: int, label: str) -> Tuple[Optional[str], List[Event]]:
    """(the newest first-parent commit before t0, the first-parent commits at or after t0, oldest first)."""
    rows = _git(repo, "log", "--first-parent", "--reverse",
                "--format=%H%x1f%ct%x1f%(trailers:key=Commit-Session,valueonly,separator=%x2c)", head)
    before, events = None, []
    for ln in rows.splitlines():
        parts = ln.split("\x1f")
        if len(parts) < 3:
            continue
        sha, t, who = parts[0], int(parts[1] or 0), parts[2].strip().split(",")[0].strip() or None
        if t < t0:
            before = sha
        else:
            events.append(Event(label, sha, t, who))
    return before, events


def cluster_of_from(state) -> Callable[[str, int], Optional[str]]:
    """The cluster a session held at an instant, from the board: handed on or before that day and not closed
    before it. The newest such hand wins; None when the board records none."""
    import datetime as _dt

    def cluster_of(session: str, t: int) -> Optional[str]:
        day = _dt.datetime.fromtimestamp(t, _dt.timezone.utc).date().isoformat()
        best = None
        for key, hist in (state or {}).items():
            for x in hist:
                if x.session == session and (x.handed_on or "") <= day and (
                        x.state == "OPEN" or (x.closed_on or "9999") >= day):
                    if best is None or (x.handed_on or "") >= best[0]:
                        best = (x.handed_on or "", key)
        return best[1] if best else None
    return cluster_of


def default_probe(repo, vault) -> Callable[[str, str, str], Optional[bool]]:
    """Run one node in a clean worktree at a code commit over a saved vault at a vault commit."""
    from pathlib import Path
    from adaptive_apex.governance import handoff_check as HC
    from adaptive_apex.governance import vault_path as VP

    def probe(node: str, code: str, vsha: str) -> Optional[bool]:
        try:
            with HC.HeadWorktree(Path(repo), code) as wt:
                if wt is None:
                    return None
                with VP.gate_environment(source=vault, rev=vsha) as env:
                    ok, _tail, failed = HC.run_pytest([node], wt, env=env)
        except Exception:                                   # noqa: BLE001 - a probe that cannot run says so
            return None
        if ok:
            return False
        f = node.split("::")[0]
        return True if any(x == node or x == f for x in failed) else None
    return probe


def close_causes(v: dict, *, closer: str, handed_on: str, repo, vault=None, state=None, vault_head: Optional[str] = None,
                 probe: Optional[Callable[[str, str, str], Optional[bool]]] = None,
                 select_tests: Optional[Callable[[Sequence[str]], Iterable[str]]] = None,
                 log: Callable[[str], None] = print) -> List[Cause]:
    """The causes of a NOT CLOSED close's reds, from its own verdict `v` (`handoff_check.verify`). Test reds are the
    unexcused node ids of `v["reds"]`, at most `MAX_REDS`; gate reds come from `v["gates"]`. Never raises past a
    red: a red whose location failed reads UNKNOWN with the reason."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import vault_path as VP
    state = state if state is not None else AS.load()
    cluster_of = cluster_of_from(state)
    out: List[Cause] = []
    reds = [n for n in (v.get("reds") or {}) if n not in (v.get("excused") or {})]
    if reds:
        head = v.get("head") or _git(repo, "rev-parse", "HEAD").strip()
        vroot = vault if vault is not None else VP.vault_root()
        vhead = vault_head or _git(vroot, "rev-parse", "HEAD").strip()   # a replay pins the vault as it was
        t0 = day_start(handed_on)
        cb, code_ev = history(repo, head, t0, "code")
        vb, vault_ev = history(vroot, vhead, t0, "vault")
        if select_tests is None:
            from adaptive_apex.governance import test_select as TS
            select_tests = lambda paths: TS.select(list(paths), repo)["tests"]  # noqa: E731
        paths_of = {e.sha: _git(repo, "show", "--name-only", "--format=", e.sha).split() for e in code_ev}
        run = probe or default_probe(repo, vroot)
        for node in reds[:MAX_REDS]:
            f = node.split("::")[0]
            mine = [e for e in code_ev if f in set(select_tests(paths_of.get(e.sha) or []))]
            events = merge_timeline(mine, vault_ev)
            if cb is None or vb is None:
                out.append(Cause(node, "test", UNKNOWN, "no commit before the hand-out day to start the window at"))
                continue
            log(f"  red cause: locating {node} over {len(events)} commit(s) ({len(mine)} code, "
                f"{len(vault_ev)} vault)")
            out.append(locate_test_red(node, closer=closer, before=(cb, vb), events=events, probe=run,
                                       cluster_of=cluster_of))
        for node in reds[MAX_REDS:]:
            out.append(Cause(node, "test", UNKNOWN, f"not located: over the {MAX_REDS}-red budget"))
    g = v.get("gates") or {}
    if g.get("blocks") or g.get("named") or g.get("peer"):
        rng = g.get("range") or {}
        own = set(rng.get("commits") or [])
        between = [s for s in _git(repo, "rev-list", "--first-parent", f"{rng.get('base')}..{rng.get('head')}")
                   .split() if s not in own] if rng.get("base") and rng.get("head") else []
        facts = []
        for s in between:
            meta = _git(repo, "log", "-1", "--format=%ct%x1f%(trailers:key=Commit-Session,valueonly,separator=%x2c)",
                        s).strip().split("\x1f")
            facts.append({"sha": s, "t": int(meta[0] or 0) if meta and meta[0] else 0,
                          "session": (meta[1].split(",")[0].strip() if len(meta) > 1 else "") or None,
                          "paths": _git(repo, "show", "--name-only", "--format=", s).split()})
        from adaptive_apex.governance import release_gates as RG
        index = RG.gate_index(repo)
        out += gate_causes(g, closer=closer, commits=facts, cluster_of=cluster_of,
                           selects=lambda paths, gate: gate in RG.select(list(paths), index)["gates"])
    return out
