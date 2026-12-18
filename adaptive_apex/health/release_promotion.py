"""F119 CL-427 — the checker's half of the live-ready line (ARCH-06 §28.B,
28.C and 28.E v1.7; R-GIT-3, ruled by Hussain in ledger addendum 931).

THE GAP, NAMED BEFORE THE BUILD (R3). `tools/promote.py` moves the line only
on a pass, and `tools/release.py build` exports only what the chain and a tag
promoted (CL-426). Both bind a session that USES the tools. One Windows
account runs everything, so a session can still `git branch -f live-ready`,
`git tag -f` or `git tag -d` a promotion tag, or edit the chain; and nothing
attempted a promotion unless someone ran the tool, so a red line could stand
for days with nobody told. Before this module nothing read any of it.

WHAT THIS DOES. Two acts a night, both from `scripts/run_health_checker.py`:
- `promotion_receipt` asks `HC.release.promotion`, reading what must agree —
  the `refs/heads/live-ready` ref, the `live/` tags, the promotion chain, the
  release stamps and the release state:
    * the chain verifies, and its row at the previous night's anchor still has
      the hash that night recorded (`ANCHOR seq=N head=H`, the F109 pattern);
    * the ref names the newest PROMOTE row's commit (a ref moved by hand, or a
      compare-and-swap that failed after its row, is named);
    * every PROMOTE row's tag exists and peels to its commit, and every `live/`
      tag has a row (a tag deleted, re-pointed or made by hand is named);
    * each PROMOTE row descends from the one before (the line never rewound);
    * the current release was built from a promoted commit — a release built
      `--unpromoted` and ADOPTED is named; a release built before CL-426
      carries no promotion record and is named LEGACY, never a finding;
    * THE DAY (28.E): the newest attempt on the chain — PROMOTED, nothing to
      promote, or FAILED with its new failures and their attributed modules —
      and whether any attempt was made in the two days up to tonight. A
      failed newest attempt, or no attempt at all in that window once the
      chain exists, is a RED DAY.
  RED on a RED day, AMBER on a record that contradicts itself, GREEN
  otherwise; SKIPPED while the chain is empty and no ref exists. The carried
  set's entries that now pass are listed (delete them).
- `start_daily_attempt` starts ONE promotion attempt of the committed HEAD
  (`tools/promote.py run HEAD --session nightly`) as a DETACHED process, only
  on the LIVE tree (`live_tree.is_live_tree`: an estate copy, a worktree and a
  benchmark never start one), only when no attempt is running and none was
  made for that HEAD tonight. The attempt takes about an hour (the sealed
  suite in two lanes, the changed-module gates, the replay); the nightly task
  has a one-hour limit it already exceeds, so it never waits. Tonight's
  receipt therefore reads the attempt the PREVIOUS night started.

WHAT IT DOES NOT DO. It moves, refuses and restores nothing. It cannot see a
consistent rewrite made before the first night anchors the chain. Born in
SHADOW (H68): it measures and may not alarm until the detector gate adopts it.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from .ledger import CheckReceipt, LEDGER_BASENAME

QUESTION = "HC.release.promotion"
COMPONENT = (50, "Harness itself")
_ANCHOR = re.compile(r"ANCHOR seq=(\d+) head=([0-9a-f]{64})")
#: 28.E: "at least once a day". The window a night looks back over for an
#: attempt is two run days (tonight's and the previous), because tonight's
#: attempt is started AFTER tonight's receipt is written. Chosen from that
#: ordering, not tuned.
ATTEMPT_WINDOW_DAYS = 2
NIGHTLY_SESSION = "nightly"


def _receipt(run_on: str, outcome: str, note: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def prior_anchor(health_root: str, before: str) -> Optional[Tuple[int, str]]:
    path = os.path.join(health_root, LEDGER_BASENAME)
    best = None
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if QUESTION not in line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if row.get("question_id") != QUESTION or str(row.get("run_on")) >= before:
                    continue
                m = _ANCHOR.search(str(row.get("detail") or ""))
                if m:
                    best = (int(m.group(1)), m.group(2))
    except OSError:
        return None
    return best


def _days_back(run_on: str, n: int) -> List[str]:
    d = _dt.date.fromisoformat(run_on)
    return [(d - _dt.timedelta(days=i)).isoformat() for i in range(n)]


def audit(repo, live, *, run_on: str, anchor: Optional[Tuple[int, str]] = None) -> dict:
    """{findings, red_day, day, head, notes} — injectable for tests and gates."""
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance import promotion as P
    from adaptive_apex.reporting import receipts as RC
    rows, post = P.read_acts(live)
    findings: List[str] = []
    notes: List[str] = []
    head = {"seq": rows[-1]["seq"], "hash": rows[-1]["hash"]} if rows and post["posture"] == RC.VALID else {}
    if post["posture"] not in (RC.VALID, RC.EMPTY):
        findings.append(f"the promotion chain reads {post['posture']}: {post['reason']}")
    if anchor and rows:
        seq, h = anchor
        if seq >= len(rows):
            findings.append(f"the chain is SHORTER than the last anchor (seq {seq}, now {len(rows)} rows): rows removed")
        elif rows[seq].get("hash") != h:
            findings.append(f"the chain's row {seq} no longer has the hash the last night anchored ({h[:12]}): "
                            "the chain was rewritten")
    elif anchor and not rows:
        findings.append(f"the chain is EMPTY but a previous night anchored row {anchor[0]}: the chain was removed")
    promos = [r for r in rows if r.get("kind") == P.PROMOTE]
    tip = P.live_ready_tip(repo)
    tags = P.tags(repo)
    # the ref against the chain
    if promos:
        last = promos[-1]["event"].get("commit")
        if tip != last:
            findings.append(f"live-ready names {str(tip)[:12]} but the newest promotion row is {str(last)[:12]}: "
                            "the ref was moved past the tool, or a promotion's swap failed after its row")
    elif tip:
        findings.append(f"live-ready names {tip[:12]} and the chain records no promotion: the ref was made by hand")
    # tags against rows, and the line's order
    named = {}
    prev = None
    for r in promos:
        ev = r.get("event") or {}
        t, c = ev.get("tag"), ev.get("commit")
        named[t] = c
        if tags.get(t) is None:
            findings.append(f"promotion row {r['seq']} names tag {t}, which no longer exists: deleted by hand")
        elif tags[t] != c:
            findings.append(f"tag {t} peels to {tags[t][:12]}, not the promoted {str(c)[:12]}: re-pointed by hand")
        if prev and c and not P.is_ancestor(repo, prev, c):
            findings.append(f"promotion row {r['seq']} ({str(c)[:12]}) does not descend from the one before "
                            f"({prev[:12]}): the line was rewound")
        prev = c or prev
    for t, c in sorted(tags.items()):
        if t not in named:
            findings.append(f"tag {t} ({c[:12]}) has no promotion row: made by hand")
    # the current release
    cur = (LR.release_state(live) or {}).get("current")
    if cur:
        st = LR.stamp(LR.releases_dir(live) / cur) or {}
        pr = st.get("promotion")
        if pr is None:
            notes.append(f"current release {cur} is LEGACY (built before CL-426, no promotion record)")
        elif pr.get("status") != "PROMOTED":
            findings.append(f"current release {cur} was built {pr.get('status')} ({pr.get('said')}) and is ADOPTED: "
                            "28.A(ii) reads the live-ready line as the only export source")
        else:
            notes.append(f"current release {cur} was built from promotion {pr.get('tag')}")
    # the day
    window = set(_days_back(run_on, ATTEMPT_WINDOW_DAYS))
    attempts = [r for r in rows if r.get("kind") in (P.PROMOTE, P.FAIL, P.REFUSED)]
    newest = attempts[-1] if attempts else None
    recent = [r for r in attempts if str(r.get("t")) in window]
    day, red = "NO ATTEMPT YET", False
    if newest is not None:
        ev = newest.get("event") or {}
        if newest["kind"] == P.PROMOTE:
            day = f"PROMOTED {str(ev.get('commit'))[:12]} as {ev.get('tag')} on {newest.get('t')}"
            if ev.get("stale_carried"):
                notes.append(f"carried entries that now PASS, to delete: {ev['stale_carried']}")
        elif newest["kind"] == P.FAIL:
            red = True
            rec = ev.get("record") or {}
            att = rec.get("attributions") or {}
            nf = ev.get("new_failures") or []
            shown = "; ".join(f"{n} <- {att.get(n) or 'no changed module'}" for n in nf[:6])
            day = (f"RED DAY: the attempt on {str(ev.get('commit'))[:12]} ({newest.get('t')}) FAILED — "
                   f"{len(nf)} uncarried failure(s){': ' + shown if shown else ''}; "
                   + " | ".join(str(x) for x in (ev.get("reasons") or [])[:3]))
            # F74 / CL-958: every failing node gets an owner and a kind; an UNOWNED red is a finding every
            # night it holds (it changes no outcome: the day is RED already)
            try:
                routed, unowned = route_day(repo, live, ev, [r for r in attempts if r.get("kind") == P.FAIL])
                notes.append(routed)
                findings.extend(unowned)
            except Exception as exc:                    # noqa: BLE001 - a routing read never breaks the receipt
                notes.append(f"ROUTED (CL-958): unreadable ({type(exc).__name__}: {exc})")
        else:
            reasons = " ".join(str(x) for x in ev.get("reasons") or [])
            if "nothing to promote" in reasons:
                day = f"NOTHING TO PROMOTE: {str(ev.get('commit'))[:12]} is the line already ({newest.get('t')})"
            else:
                red = True
                day = f"RED DAY: the attempt on {str(ev.get('commit'))[:12]} was REFUSED ({newest.get('t')}): {reasons[:200]}"
    # F119 / CL-953: an attempt KILLED before its verdict is a LOST attempt, never "no attempt": the
    # chain's LOST rows in the window, and a marker still on disk whose pid is dead (not yet reaped)
    lost = [dict(r.get("event") or {}, found=r.get("t")) for r in rows if r.get("kind") == P.LOST
            and window & {str((r.get("event") or {}).get("started_on")), str(r.get("t"))}]
    stale = P.lost_attempt(live)
    if stale is not None:
        lost.append(dict(stale, started_on=stale.get("on"), found=None))
    lost_text = "; ".join(
        f"the attempt on {str(x.get('commit'))[:12]} started {x.get('started_on')} was LOST (pid {x.get('pid')}, "
        f"killed before a verdict; its log last written {x.get('log_last_written') or 'unknown'}: "
        f"{x.get('log_last_line') or 'no log line'})"
        + ("" if x.get("found") else " [its marker is still on disk]") for x in lost)
    if newest is not None:
        if not recent:
            red = True
            if lost:
                day = (f"RED DAY: no promotion VERDICT in the {ATTEMPT_WINDOW_DAYS} run days up to {run_on} "
                       f"(28.E: at least once a day): {len(lost)} attempt(s) LOST — {lost_text}; "
                       f"the newest verdict was {newest.get('t')} — " + day)
            else:
                day = (f"RED DAY: no promotion attempt in the {ATTEMPT_WINDOW_DAYS} run days up to {run_on} "
                       f"(28.E: at least once a day); the newest was {newest.get('t')} — " + day)
        elif lost:
            notes.append(f"LOST (CL-953): {lost_text}")
    elif lost:
        red = True
        day = f"RED DAY: no promotion verdict yet: {len(lost)} attempt(s) LOST — {lost_text}"
    from adaptive_apex.governance import git_env
    hd = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True,
                        env=git_env.scrubbed()).stdout.strip()
    base = tip or (P.anchor(repo, live)[0])
    if base and hd:
        lag = subprocess.run(["git", "-C", str(repo), "rev-list", "--count", f"{base}..{hd}"], capture_output=True,
                             text=True, env=git_env.scrubbed()).stdout.strip()
        notes.append(f"HEAD {hd[:12]} is {lag} commit(s) past {'live-ready' if tip else 'the anchor'} {base[:12]}")
    return {"findings": findings, "red_day": red, "day": day, "head": head, "notes": notes,
            "rows": len(rows), "posture": post["posture"], "tip": tip}


def live_open_rows(repo, live) -> dict:
    """{"CL-n": declaring cells} for the OPEN fault rows, read from the vault — on the LIVE tree only. A worktree,
    an estate copy or a test's scratch repository reads none, so it never reads the live register."""
    from adaptive_apex.governance import live_tree as LT
    if not LT.is_live_tree(str(repo)):
        return {}
    from adaptive_apex.governance import red_routing as RR
    from adaptive_apex.governance.id_registry import build_index
    return RR.open_rows_from_index(build_index())


#: The seam the receipt reads the open rows through (tests hand in their own).
OPEN_ROWS = live_open_rows


def route_day(repo, live, ev: dict, failed: List[dict]) -> Tuple[str, List[str]]:
    """F74 / CL-958: (the ROUTED line, a finding per UNOWNED red) for a FAILED attempt's event `ev`.
    `failed` is every FAIL row of the chain, oldest first (the node's age counts back from the newest)."""
    from adaptive_apex.governance import red_routing as RR
    rec = ev.get("record") or {}
    nf = ev.get("new_failures") or []

    def source_of(path: str) -> str:
        try:
            return (Path(repo) / path).read_text(encoding="utf-8", errors="replace")[:4000]
        except OSError:
            return ""
    attempts = [(r.get("event") or {}).get("new_failures") or [] for r in reversed(failed)]
    routes = RR.route(nf, rec, open_rows=OPEN_ROWS(repo, live), source_of=source_of, failed_attempts=attempts)
    return RR.summary(routes)


def reading_for(repo: str, live: Optional[str] = None, *, run_on: str,
                anchor: Optional[Tuple[int, str]] = None,
                health_root: Optional[str] = None) -> Tuple[str, str, str]:
    from adaptive_apex.governance import promotion as P
    live = live or repo
    note = f"live-ready ref, live/ tags, promotion chain and release stamps of {live}"
    rows, _ = P.read_acts(live)
    if not rows and not P.live_ready_tip(repo) and not P.tags(repo) and P.lost_attempt(live) is None:
        return "SKIPPED", note, "no promotion was ever attempted: the chain is empty and no live-ready ref or tag exists"
    if anchor is None:
        anchor = prior_anchor(health_root or os.path.join(live, "data", "health"), run_on)
    a = audit(repo, live, run_on=run_on, anchor=anchor)
    tail = (f"ANCHOR seq={a['head']['seq']} head={a['head']['hash']}" if a["head"]
            else "ANCHOR none (chain empty or broken)")
    body = (f"{a['day']} || live-ready {str(a['tip'])[:12] if a['tip'] else 'ABSENT'}; chain {a['posture']}, "
            f"{a['rows']} row(s); " + "; ".join(a["notes"]) + f" || {tail}")
    if a["red_day"]:
        return "RED", note, (f"{len(a['findings'])} finding(s): " + "; ".join(a["findings"]) + " || "
                             if a["findings"] else "") + body
    if a["findings"]:
        return "AMBER", note, f"{len(a['findings'])} finding(s): " + "; ".join(a["findings"]) + " || " + body
    return "GREEN", note, body


def promotion_receipt(run_on: str, repo: str = ".", shadow: bool = False, **kw) -> CheckReceipt:
    try:
        outcome, note, detail = reading_for(os.path.abspath(repo), run_on=run_on, **kw)
    except Exception as exc:                     # a question never takes the nightly down
        return _receipt(run_on, "ERROR", "promotion records", f"{type(exc).__name__}: {str(exc)[:200]}")
    if shadow and outcome in ("AMBER", "RED"):
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; "
                                      f"it would read {outcome}: " + detail)
    return _receipt(run_on, outcome, note, detail)


# ------------------------------------------------------------ the daily attempt (28.E)
def should_attempt(repo, live, *, run_on: str) -> Tuple[bool, str]:
    """(start one?, why). Never on a tree that is not the live one."""
    from adaptive_apex.governance import live_tree as LT
    from adaptive_apex.governance import promotion as P
    if not LT.is_live_tree(str(repo)):
        return False, "not the live tree (an estate copy, a worktree or a benchmark): no attempt is started"
    cur = P.running_attempt(live)
    if cur is not None:
        return False, f"an attempt is running (pid {cur.get('pid')}, {str(cur.get('commit'))[:12]})"
    hd = P.resolve_commit(repo, "HEAD")
    rows, _ = P.read_acts(live)
    for r in P.attempts_on(rows, run_on):
        if (r.get("event") or {}).get("commit") == hd:
            return False, f"HEAD {hd[:12]} was already attempted on {run_on} ({r['kind']})"
    return True, f"HEAD {hd[:12]} not yet attempted on {run_on}"


#: Windows: run the attempt outside the nightly's job and console, so the
#: task's one-hour limit cannot take it down with the nightly (measured
#: 2026-10-28: the nightly already runs past that limit; the scheduler's own
#: documentation does not say whether its limit kills a child, so the child
#: is detached rather than trusted to survive).
_DETACHED = 0x00000008 | 0x00000200 | 0x01000000   # DETACHED_PROCESS | NEW_PROCESS_GROUP | BREAKAWAY_FROM_JOB


def start_daily_attempt(repo, live, *, run_on: str, python: Optional[str] = None,
                        spawn=None) -> Tuple[bool, str]:
    """Start the attempt detached, or say why not. `spawn` is the seam tests
    use; by default a detached `tools/promote.py run HEAD` with its output
    in a dated log beside the chain."""
    ok, why = should_attempt(repo, live, run_on=run_on)
    if not ok:
        return False, why
    argv = [python or sys.executable, os.path.join(str(repo), "tools", "promote.py"), "run", "HEAD",
            "--session", NIGHTLY_SESSION, "--on", run_on]
    log = Path(live) / "data" / "governance" / "promotion_runs" / f"{run_on}.log"
    if spawn is not None:
        spawn(argv, log)
        return True, why
    log.parent.mkdir(parents=True, exist_ok=True)
    fh = open(log, "a", encoding="utf-8")
    kw = {"cwd": str(repo), "stdout": fh, "stderr": subprocess.STDOUT, "stdin": subprocess.DEVNULL,
          "env": dict(os.environ, PYTHONIOENCODING="utf-8")}
    if os.name == "nt":
        try:
            subprocess.Popen(argv, creationflags=_DETACHED, **kw)
        except OSError:            # the job forbids breakaway: start it detached inside the job
            subprocess.Popen(argv, creationflags=_DETACHED & ~0x01000000, **kw)
    else:
        subprocess.Popen(argv, start_new_session=True, **kw)
    return True, why + f"; started detached, log {log}"


# ------------------------------------------------------------ the bound trees (28.F(iii), CL-429)
QUESTION_TREES = "HC.governance.bound_trees"


def trees_receipt(run_on: str, repo: str = ".", shadow: bool = False, events=None) -> CheckReceipt:
    """`HC.governance.bound_trees` (ARCH-06 §28.F(iii) v1.7): what the board
    and git disagree on about trees — a bound tree git no longer knows
    (removed or moved by hand), a session tree no session is bound to, a
    prunable tree, and a tree holding a junction or link. AMBER on any,
    GREEN otherwise; ERROR when git or the board cannot be read. Born in
    SHADOW (H68). It refuses and removes nothing."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance import worktrees as WT
    note = "git worktree list against the board's bindings (tools/worktree.py list)"
    try:
        main = LR.live_root(os.path.abspath(repo))
        evs = list(events) if events is not None else AS._rows(AS.ledger_path())
        au = WT.audit(main, evs)
    except Exception as exc:                     # a question never takes the nightly down
        return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                            component_label=COMPONENT[1], question_id=QUESTION_TREES, outcome="ERROR",
                            seed=None, inputs_note=note, detail=f"{type(exc).__name__}: {str(exc)[:200]}")
    body = f"{len(au.trees)} tree(s): " + " | ".join(au.trees[:6]) + (" ..." if len(au.trees) > 6 else "")
    if au.findings:
        outcome, detail = "AMBER", f"{len(au.findings)} finding(s): " + "; ".join(au.findings) + " || " + body
    else:
        outcome, detail = "GREEN", body
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; "
                                      "it would read AMBER: " + detail)
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION_TREES, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


# ------------------------------------------------- the observed session (28.F(iii), CL-649)
QUESTION_IDENTITY = "HC.governance.session_identity"
#: Nights of history one reading covers: a week, so a night the nightly misses
#: is read on the next (chosen a priori from the weekly adoption cadence, 28.E).
IDENTITY_WINDOW_DAYS = 7
_TRAILER = re.compile(r"^(Commit-Route|Commit-Session|Session-Observed):\s*(.*)$")
_OBSERVED = re.compile(r"^(?P<name>.+?) \((?P<source>[^,]+), pid (?P<pid>\d+)\)$")


def identity_findings(commits: Sequence[Tuple[str, str]]) -> Tuple[List[str], dict]:
    """(findings, counts) over (sha, message) pairs: what the commit route
    DECLARED (`Commit-Session`) against what it OBSERVED running the commit
    (`Session-Observed`, F119 / CL-643). A finding is a commit whose observed
    session carries a generated name (the route refuses that, so it landed
    another way) or whose observed name is not the declared one (28.F(iii):
    detected, not prevented). A routed commit with no observed trailer is
    UNOBSERVED and counted, never a finding (a plain terminal, or a commit
    made before the trailer existed)."""
    out, n = [], {"routed": 0, "observed": 0, "unobserved": 0}
    for sha, msg in commits:
        paras = (msg or "").replace("\r\n", "\n").rstrip("\n").split("\n\n")
        tr = {}
        for ln in (paras[-1].splitlines() if len(paras) > 1 else []):
            m = _TRAILER.match(ln)
            if m:
                tr[m.group(1)] = m.group(2).strip()
        if tr.get("Commit-Route") != "safe_commit":
            continue
        n["routed"] += 1
        obs = tr.get("Session-Observed")
        if not obs or obs == "unobserved":
            n["unobserved"] += 1
            continue
        n["observed"] += 1
        m = _OBSERVED.match(obs)
        if not m:
            out.append(f"{sha[:10]}: Session-Observed unreadable ({obs[:60]})")
            continue
        if m.group("source").startswith("generated"):
            out.append(f"{sha[:10]}: landed by a session with a generated name ({m.group('name')}, "
                       f"pid {m.group('pid')})")
        declared = tr.get("Commit-Session")
        if declared and declared != m.group("name"):
            out.append(f"{sha[:10]}: declared {declared} from the session named {m.group('name')} "
                       f"(pid {m.group('pid')})")
    return out, n


def _commits_since(repo: str, since: str) -> List[Tuple[str, str]]:
    from adaptive_apex.governance import git_env
    r = subprocess.run(["git", "-C", repo, "log", f"--since={since}", "--format=%H%x00%B%x1e"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=git_env.scrubbed())
    if r.returncode != 0:
        raise RuntimeError((r.stderr or "git log failed").strip()[:200])
    out = []
    for rec in r.stdout.split("\x1e"):
        rec = rec.strip("\n")
        if "\x00" in rec:
            sha, body = rec.split("\x00", 1)
            out.append((sha.strip(), body))
    return out


def identity_receipt(run_on: str, repo: str = ".", shadow: bool = False,
                     commits: Optional[Sequence[Tuple[str, str]]] = None) -> CheckReceipt:
    """`HC.governance.session_identity` (ARCH-06 §28.F(iii) v1.7; F119 /
    CL-649): over the last `IDENTITY_WINDOW_DAYS` of history, every routed
    commit's declared session against the session the route observed running
    it. AMBER on any finding, GREEN otherwise; ERROR when git cannot be read.
    Born in SHADOW (H68). It refuses and rewrites nothing."""
    note = (f"git log since {IDENTITY_WINDOW_DAYS} days before {run_on}: Commit-Session against "
            "Session-Observed (adaptive_apex/governance/session_identity.py)")

    def rec(outcome, detail):
        return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                            component_label=COMPONENT[1], question_id=QUESTION_IDENTITY,
                            outcome=outcome, seed=None, inputs_note=note, detail=detail)
    try:
        if commits is None:
            since = (_dt.date.fromisoformat(run_on) - _dt.timedelta(days=IDENTITY_WINDOW_DAYS)).isoformat()
            commits = _commits_since(os.path.abspath(repo), since)
        found, n = identity_findings(commits)
    except Exception as exc:                     # a question never takes the nightly down
        return rec("ERROR", f"{type(exc).__name__}: {str(exc)[:200]}")
    body = f"{n['routed']} routed commit(s): {n['observed']} observed, {n['unobserved']} unobserved"
    if not found:
        return rec("GREEN", body)
    detail = f"{len(found)} finding(s): " + "; ".join(found[:8]) + (" ..." if len(found) > 8 else "") + " || " + body
    if shadow:
        return rec("SKIPPED", "SHADOW — not adopted by the detector gate, so not raised; it would read AMBER: "
                   + detail)
    return rec("AMBER", detail)


# ------------------------------------------------- the rollback drill (F119 / CL-1303, CL-1302)
QUESTION_ROLLBACK = "HC.release.rollback"


def rollback_receipt(run_on: str, repo: str = ".", shadow: bool = False, scratch_base=None,
                     verify=None, env_check=None) -> CheckReceipt:
    """`HC.release.rollback` (F119 / CL-1303, CL-1302): could a rollback be taken tonight, and would it restore
    every loop? RED when it could not (no previous, the previous fails verification, its interpreter would not
    launch, or the swap fails when rehearsed on a COPY of the state and chain); AMBER when it could but the
    previous release has no one-pass run on the stores since the current was adopted, or the pair differs on a
    loop (either way: a loop the previous fails is a rollback that does not restore it, a loop the current
    fails is a defect that reached every loop at once). GREEN otherwise. About 7 s (two verifies and the
    rehearsal). Born in SHADOW (H68). It rolls back, adopts and refuses nothing.
    `adaptive_apex/governance/rollback_drill.py` carries the rules."""
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance import rollback_drill as D
    note = "release state, previous folder and interpreter verified, swap rehearsed on a copy, newest one-pass runs"
    try:
        r = D.reading(LR.live_root(os.path.abspath(repo)), on=run_on, scratch_base=scratch_base,
                      verify=verify, env_check=env_check)
    except Exception as exc:                     # a question never takes the nightly down
        return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                            component_label=COMPONENT[1], question_id=QUESTION_ROLLBACK, outcome="ERROR",
                            seed=None, inputs_note=note, detail=f"{type(exc).__name__}: {str(exc)[:200]}")
    reds = [f.text for f in r["findings"] if f.level == D.RED]
    ambers = [f.text for f in r["findings"] if f.level == D.AMBER]
    body = " | ".join(r["legs"] + [f.text for f in r["findings"] if f.level == D.NOTE])
    if reds or ambers:
        outcome = "RED" if reds else "AMBER"
        detail = f"{len(reds) + len(ambers)} finding(s): " + "; ".join(reds + ambers) + " || " + body
    else:
        outcome, detail = "GREEN", body or "no release is current"
    if shadow and outcome in ("RED", "AMBER"):
        outcome, detail = "SKIPPED", (f"SHADOW — not adopted by the detector gate, so not raised; "
                                      f"it would read {outcome}: " + detail)
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION_ROLLBACK, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)
