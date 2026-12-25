"""The four tiers, read from the source records — NO new statistics (CL-89 component 2).

Every candidate here is a condition some OTHER module already decided and wrote:
the kill switch's own file, the live lifecycle's own state, the daemon manager's
own table, the work orders the health estate filed, the fix-class-I tasks the
owner-task projection already derives, the T2 status the tester wrote, the drift
verdicts the venue-fee loop computed, the freshness readings, the ledger's own
RULINGS line. This module attaches a TIER and a DEDUP KEY (the source's own id)
and nothing else. Where a source cannot be read, that is returned as a named
diagnostic, never as "nothing is wrong".

Tiers (addendum 536, rulings resolved 2026-10-03):
  P0 PAGE    kill switch tripped; a live entry stuck past its timeout; a managed
             daemon not running (the caller passes liveness, measured by the
             manager's own pid files); Tier-3 circuit breaker — NO persisted record
             exists for it today (risk_switches.evaluate_circuit_breaker returns a
             state and writes nothing), so it is listed in DIAGNOSTICS as
             unobservable, not silently absent. A ZERO-TOLERANCE raw RED on the
             nightly report (F201 / I59 P3, added 2026-11-19 — R-CL114-2
             provisional): telling, never freezing.
  P1 ATTEND  a LOOP FROZEN by the freeze board (F201 / CL-114, 2026-11-19);
             an OPEN money-path work order; a fix-class-I task (input from
             Hussain); a T2 verdict (any state other than holding at T1); a cost
             DRIFT or ABSENT line; a stale series in the traded universe; a ruling
             raised by the newest addendum; a run-room EXECUTOR FAULT from the
             executor's own fault log (F52 / CL-153, added 2026-10-08 —
             self-resolved, the tier marked provisional in its addendum); a vault
             register RE-RENDERED by an editor or no longer parsing (F46 /
             CL-146, added 2026-10-09 — self-resolved, provisional likewise);
             a T2 cost-fidelity reading proving the registry wrong on VENUE
             fills (CL-258, added 2026-10-15, R-CL258-1 provisional — paper
             readings never page: the twin's own model charges them).
             A TESTER STATION FAILING: T0, T1 or T2 exiting non-zero on each of
             the newest 3 tester cycles (R-F97-1, RULED 2026-10-19, addendum 810).
             THE RECEIPT CHAIN REFUSING its next append (F116 / CL-405, added
             2026-10-28 — R-CL405-1 provisional): `receipts.append_readiness`'s
             word, the append's own decision read without executing it.
             THE LIVE DISK FILLING (F182 / CL-717, added 2026-11-13 —
             R-CL717-1 provisional): `health/disk_watch.py`'s tier, P1 when a
             volume the estate writes is under 5 % free or fills within 7
             days while under 40 %, P0 under 3 % or within 24 h while under
             20 % (the thresholds' provenance is that module's).
             THE HOST CLOCK BEYOND TOLERANCE (F298 / CL-1288, added 2026-12-24):
             `health/host_clock.py`'s tier, P1 when the newest MEASURED offset
             (the median of at least 3 NTP servers) is beyond the live path's
             1.0 s skew tolerance; thin, stale or absent readings are
             diagnostics and the digest's line, never a page.
             THE BACKUP NOT COPYING OFF THE DISK (F104 / CL-1073, added
             2026-12-04, R-CL1073-1 provisional): `governance/backup.py`'s own
             `reading`, told once per episode when the copy or push was refused
             or failed, went stale, or a drill failed; the OVERDUE states and
             NEVER_RUN are not told. Before, the watcher graded it RED 20 days
             running and nothing sent it.
  P2 DIGEST  `digest()` — one message a day, from the nightly report's own words.
  P3 RECORD  everything else: never a candidate.

Nothing from a GREEN run is a candidate, by construction: only a tripped switch,
an open order, a non-holding state, a DRIFT, a stale reading or an unresolved
RULINGS line produces one. No overall number is ever composed (by ruling).

Constants with their provenance:
  STUCK_ENTRY_S = 4 h — chosen a priori: the book trades daily bars and an entry
  submitted at a close that has not filled four hours later is CL-63's stuck
  position, not a slow fill; the lifecycle itself carries no timeout (addendum
  447 F1), which is why the number lives here and is stated.
  T2_HOLD_STATE = "HOLDING_AT_T1" — derived from data: the state every non-verdict
  row in data/tester/t2_status.json carried on 2026-10-03 (10 of 15).
"""
from __future__ import annotations

import json
import os
import re
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

P0, P1, P2, P3 = "P0", "P1", "P2", "P3"
STUCK_ENTRY_S = 4 * 3600
T2_HOLD_STATE = "HOLDING_AT_T1"
RULINGS_LINE = re.compile(r"^RULINGS[.:]\s*(.*)$", re.M | re.I)
RULINGS_NONE = re.compile(r"\b(none|no ruling|nothing (?:is )?raised|all .*?(?:resolved|ruled|ratified)|resolved|ratified)\b", re.I)
FIX_CLASS_INPUT = "I"


@dataclass(frozen=True)
class Candidate:
    tier: str
    key: str            # the source's OWN id — the dedup key
    source_id: str
    title: str
    lines: Tuple[str, ...]
    source: str         # the file the condition was read from
    component_no: int   # the health estate's component for any receipt
    #: F285 / CL-1356: keeps an existing unresolved key open and opens nothing (`queue.plan`)
    sustain_only: bool = False


def _read_json(p: str) -> Optional[dict]:
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _read_jsonl(p: str) -> Optional[List[dict]]:
    if not os.path.exists(p):
        return None
    out: List[dict] = []
    with open(p, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


# ---------------------------------------------------------------- P0 -------

def kill_switch(root: str, *, prior_bad_polls: int = 0,
                lock_dir: Optional[str] = None) -> Tuple[List[Candidate], List[str]]:
    # Read through the BOT's reader (F73 / CL-251), never re-parsed here.
    # Since CL-230 a missing or unreadable global switch STOPS the live loop,
    # so it is told; before, it was only a note here and a watcher receipt
    # nobody is sent. R-CL251-1, RATIFIED 2026-10-15 with the wording its
    # break test forced (ledger addendum 715): P0 ONLY while a live order
    # runner holds the account lock, or on two consecutive bad alert polls;
    # otherwise P1. `prior_bad_polls` is how many polls in a row before this
    # one read it bad (kept by `evaluate`). The escalation is its OWN key:
    # under the P1 key the queue would hold a P0 for its 30-minute repeat
    # interval, and the P1 key stays on the record beside it so it is never
    # reported resolved while the switch is still broken.
    from adaptive_apex.runtime.kill_switch import KillSwitch
    from adaptive_apex.runtime import account_lock
    p = os.path.join(root, "data", "kill_switch.json")
    ks = KillSwitch(path=p).observe()
    if ks["state"] in ("MISSING", "UNREADABLE"):
        why = str(ks.get("reason") or ks["status"])
        runners = account_lock.holders_elsewhere(
            lock_dir or os.path.join(root, account_lock.DEFAULT_DIR))
        lines = (f"{ks['state']}: {why[:200]}",
                 "the live loop halts and cancels on this reading",
                 'a person re-arms by writing {"enabled": true}, `true` the JSON literal')
        base = f"kill_switch_unreadable:{ks['status']}"
        out = []
        if runners or prior_bad_polls >= 1:
            on = (f"a live order runner holds the account lock ({', '.join(runners)})"
                  if runners else f"bad on {prior_bad_polls + 1} consecutive alert polls")
            out.append(Candidate(P0, base + ":P0", ks["status"],
                                 "KILL SWITCH UNREADABLE - TRADING STOPPED",
                                 lines + (f"P0 because {on}",), "data/kill_switch.json", 46))
        if not runners or prior_bad_polls >= 1:
            out.append(Candidate(P1, base, ks["status"],
                                 "KILL SWITCH UNREADABLE - TRADING STOPPED",
                                 lines, "data/kill_switch.json", 46))
        return out, []
    if ks["state"] == "TRIPPED":
        ks = ks["record"]
        # `KillSwitchMonitor` writes `fired_by` and `condition`, never
        # `tripped_by`, so every monitor fire alerted as "unnamed".
        fault = str(ks.get("tripped_by") or ks.get("condition")
                    or ks.get("fired_by") or "unnamed")
        return [Candidate(P0, f"kill_switch:{fault}", fault, "KILL SWITCH TRIPPED",
                          (f"fault: {fault}", f"detail: {str(ks.get('detail') or '')[:200]}",
                           "all new orders halted; re-arm is a signed run-room act"),
                          "data/kill_switch.json", 46)], []
    return [], []


def stuck_entry(root: str, *, now: float) -> Tuple[List[Candidate], List[str]]:
    p = os.path.join(root, "data", "live_state.json")
    d = _read_json(p)
    if d is None:
        return [], []                    # no live book yet: nothing to be stuck
    life = (d.get("state") or {}).get("lifecycle") or {}
    if life.get("state") != "ENTRY_SUBMITTED":
        return [], []
    since = life.get("entry_ts")
    age = None if since is None else now - float(since)
    if age is None or age > STUCK_ENTRY_S:
        sym = str(life.get("symbol") or "?")
        oid = str(life.get("entry_order_id") or "no-order-id")
        return [Candidate(P0, f"stuck_entry:{sym}:{oid}", oid, "LIVE ENTRY STUCK",
                          (f"{sym} in ENTRY_SUBMITTED for "
                           + ("an unknown time (no entry_ts)" if age is None else f"{age/3600:.1f} h")
                           + f" (timeout {STUCK_ENTRY_S//3600} h, a priori)",
                           "CL-63: a stuck entry reads as a quiet strategy to every consumer"),
                          "data/live_state.json", 37)], []
    return [], []


def live_halted(root: str) -> Tuple[List[Candidate], List[str]]:
    """F16 / CL-808 (c), register L12 (c): a live engine that has HALTED pages
    a person. Two halts are persisted in the live state and nothing else read
    them: the lifecycle's ERROR state (`live_lifecycle.mark_error`: a HALT
    after repeated unfilled entries, a short fill below the minimum, a zero
    fill the trade ledger contradicts, ...) and the bot's `refusal_halt`
    after repeated permanent refusals. Each waits on an authorised person to
    re-enable it, so each is P0, like `stuck_entry`. The key carries a digest
    of the reason, so a NEW reason is a new page and a standing one is not
    repeated (Knight Capital, SEC 2013-222: alerts that reach no one who acts
    are not a control; ESMA RTS 6 Art 16)."""
    p = os.path.join(root, "data", "live_state.json")
    d = _read_json(p)
    if d is None:
        return [], []                    # no live book yet: nothing has halted
    st = d.get("state") or {}
    life = st.get("lifecycle") or {}
    out: List[Candidate] = []
    sym = str(life.get("symbol") or "?")
    if life.get("state") == "ERROR":
        why = str(life.get("last_error") or "no reason recorded")
        out.append(Candidate(P0, f"live_halt:lifecycle:{sym}:{_digest(why)}", sym,
                             "LIVE ENGINE HALTED",
                             (f"{sym} lifecycle in ERROR: {why[:240]}",
                              "no order is sent until an authorised person re-enables it",
                              "CL-63: a halted engine reads as a quiet strategy to every consumer"),
                             "data/live_state.json", 37))
    halt = st.get("refusal_halt")
    if halt:
        out.append(Candidate(P0, f"live_halt:refusal:{_digest(str(halt))}", "refusal_halt",
                             "LIVE SUBMITTING HALTED",
                             (f"venue refusals: {str(halt)[:240]}",
                              "no order is sent until an authorised person re-enables it "
                              "(reset_refusal_halt)"),
                             "data/live_state.json", 37))
    return out, []


#: F201 / CL-114 (2026-11-19). How old the nightly's report may be before its
#: zero-tolerance list is no longer read as tonight's: two run days, the
#: freeze board's own FRESH window reused (`freeze_board.FRESH_DAYS`).
def zero_tolerance(root: str, *, day: str) -> Tuple[List[Candidate], List[str]]:
    """I59 P3 (F201, R-CL114-2 provisional): a ZERO-TOLERANCE raw RED named on
    the nightly report (`full_assurance.is_zero_tolerance`) pages at P0 the
    night it happens, whatever the authority ladder does with the freeze.
    Telling the owner and freezing a loop are two decisions; this is only the
    first, and carries no freeze power. One key per question, so a standing
    breach is one page, not one a night (Beyer et al. 2016, B: "Every page
    should be actionable")."""
    from adaptive_apex.health.freeze_board import FRESH_DAYS
    import datetime as _dt
    p = os.path.join(root, "data", "health", "full_assurance_report.json")
    rep = _read_json(p)
    if rep is None:
        return [], [f"full-assurance report absent or unreadable: {p}"]
    try:
        age = (_dt.date.fromisoformat(day[:10])
               - _dt.date.fromisoformat(str(rep.get("run_on"))[:10])).days
    except ValueError:
        return [], [f"full-assurance report carries no readable run_on: {p}"]
    if age > FRESH_DAYS:
        return [], [f"full-assurance report is {age} days old: zero-tolerance list not read"]
    return [Candidate(P0, f"zero_tolerance:{q}", q, "ZERO-TOLERANCE BREACH",
                      (f"{q} read RED on the nightly of {rep.get('run_on')}",
                       "an invariant with no tolerated rate: told at once; whether it "
                       "FREEZES a loop is still the authority ladder's (H12)"),
                      "data/health/full_assurance_report.json", 50)
            for q in rep.get("zero_tolerance_red") or []], []


def frozen_loops(root: str, *, day: str) -> Tuple[List[Candidate], List[str]]:
    """F201 / CL-114: one P1 per freeze in force on a FRESH board, read from
    the board the loops themselves read. A stale board freezes nothing
    (fail-open), so it pages nothing either; the health question HC.freeze
    names a board not written. Hussain, 2026-10-06: "if a certain part of the
    estate gets frozen i want the health checker to cleanly highlight it"."""
    from adaptive_apex.health.freeze_board import FRESH_DAYS
    import datetime as _dt
    p = os.path.join(root, "data", "health", "freeze_board.json")
    if not os.path.exists(p):
        return [], [f"freeze board absent: {p}"]
    b = _read_json(p)
    if b is None:
        return [], [f"freeze board unreadable: {p}"]
    try:
        age = (_dt.date.fromisoformat(day[:10])
               - _dt.date.fromisoformat(str(b.get("run_on"))[:10])).days
    except ValueError:
        return [], [f"freeze board carries no readable run_on: {p}"]
    if age > FRESH_DAYS:
        return [], []
    return [Candidate(P1, f"freeze:{f.get('act')}:{f.get('question_id')}",
                      str(f.get("question_id")), "LOOP FROZEN",
                      (f"{f.get('loop')}: {f.get('act')} frozen since {f.get('since')}",
                       f"by {f.get('question_id')}: {str(f.get('reason', ''))[:200]}",
                       "the loop skips that act until the RED clears; what it skipped "
                       "is in data/health/freeze_refusals.jsonl"),
                      "data/health/freeze_board.json", int(f.get("component_no") or 50))
            for f in b.get("freezes") or []], []


def _digest(text: str) -> str:
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:10]


def _decision_rows(root: str) -> List[dict]:
    from adaptive_apex.governance import deploy_gate as _DG
    p = os.path.join(root, _DG.DECISIONS)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    out = []
    for l in _jsonl_rows.lines(lines):
        try:
            r = json.loads(l)
        except ValueError:
            continue
        if isinstance(r, dict):
            out.append(r)
    return out


def down_cause(root: str, name: str, *, guard_rows: Optional[List[dict]] = None,
               decisions: Optional[List[dict]] = None) -> str:
    """F120 / CL-1263 (R-CL1263-1, PROVISIONAL, session A6, 2026-12-11): the
    manager's newest RECORDED reason a loop is not running, for the down page.

    Its newest deploy decision when that is not an act (a launch refusal, a
    tampered release, a hold, a verdict the gate could not judge), and its
    newest live-store guard refusal when that is dated on or after the loop's
    newest recorded act (an older one was cleared by the start that followed
    it). Neither: the line says so, so the person knows the record was read.
    Raises OSError when the decisions record cannot be read."""
    from adaptive_apex.governance import deploy_gate as _DG
    rows = [r for r in (decisions if decisions is not None else _decision_rows(root))
            if r.get("loop") == name]
    acts = [r for r in rows if r.get("action") in _DG.ACTS]
    act_day = str(acts[-1].get("at") or "")[:10] if acts else ""
    parts, notes = [], []
    if rows and rows[-1].get("action") not in _DG.ACTS:
        r = rows[-1]
        parts.append(f"the manager's newest decision for it: {r.get('action')} at {r.get('at')}"
                     + (f" ({r.get('release')})" if r.get("release") else "")
                     + f" — {str(r.get('note') or '')[:240]}")
    if guard_rows is None:
        try:
            from adaptive_apex.governance import store_floor as _SF
            guard_rows = _SF.refusal_rows(root)
        except Exception:                           # not a git tree: the guard record unresolvable
            guard_rows = None
            notes.append("the live-store guard's refusal record could not be resolved from this root")
    mine = [g for g in (guard_rows or []) if g.get("loop") == name
            and str(g.get("on") or "") >= act_day]
    if mine:
        g = mine[-1]
        parts.append(f"the live-store guard refused it ({g.get('action')}, {g.get('on')}): "
                     f"{str(g.get('reason') or '')[:240]}")
    if not parts:
        parts.append("no recorded refusal names a cause (data/daemon/deploy_decisions.jsonl and the "
                     "guard's refusals read): the loop started and then stopped; read its log")
    return "; ".join(parts + notes)


def daemons_down(daemon_alive: Optional[Dict[str, bool]], root: Optional[str] = None
                 ) -> Tuple[List[Candidate], List[str]]:
    if daemon_alive is None:
        return [], ["daemon liveness not supplied by the caller"]
    out, diags = [], []
    decisions = None
    if root is not None and any(not v for v in daemon_alive.values()):
        try:
            decisions = _decision_rows(root)
        except OSError as exc:
            diags.append(f"deploy decisions unreadable, the down page names no cause: "
                         f"{type(exc).__name__}: {exc}")
    for name in sorted(daemon_alive):
        if not daemon_alive[name]:
            lines = [f"{name} has no live pid after the manager's ensure cycle",
                     "the elevated ensure restarts it within five minutes; "
                     "this page says it did not"]
            if decisions is not None:
                lines.append("why: " + down_cause(root, name, decisions=decisions))
            out.append(Candidate(P0, f"daemon:{name}", name, "DAEMON NOT RUNNING",
                                 tuple(lines), "scripts/daemon_manager.py (pid files)", 49))
    return out, diags


#: F129 / CL-540. How long a managed loop must read down before it is paged: two of
#: the scheduled ensure's five-minute cycles plus one notifier poll. DERIVED from
#: `data/alerts/outbox.jsonl` on 2026-11-04: 122 daemon pages resolved, 118 of them
#: inside this window, so it keeps a page for what the manager could not restart
#: (scripts/mc_cl540_daemon_pages.py I6). Hussain, 2026-11-04: *"all the self resolved ones why is it
#: reporting to me if nothing's needed from me. it makes a real problem get missed"*.
DAEMON_PAGE_AFTER_S = 660
_DOWN_SINCE: Dict[str, Dict[str, float]] = {}


def daemon_persistence(root: str, daemon_alive: Optional[Dict[str, bool]], *, now: float,
                       after_s: float = DAEMON_PAGE_AFTER_S
                       ) -> Tuple[Optional[Dict[str, bool]], List[Tuple[str, float]]]:
    """What the page rule may read, and which loops came back unpaged.

    Returns `daemon_alive` with a loop reading down for less than `after_s` shown
    alive, and (name, seconds down) for each loop that came back inside the window.
    Kept per root in this process, like the kill switch's consecutive-bad count: a
    notifier restart restarts the clock, which delays a page and suppresses none.
    A crash-looping loop that a poll happens to catch alive also restarts the clock:
    the same direction, and stated in research/R-CL539-CL540-what-reaches-the-phone.md."""
    if daemon_alive is None:
        return None, []
    since = _DOWN_SINCE.setdefault(os.path.abspath(root), {})
    shown: Dict[str, bool] = {}
    healed: List[Tuple[str, float]] = []
    for name, alive in daemon_alive.items():
        if alive:
            t0 = since.pop(name, None)
            if t0 is not None and now - t0 < after_s:
                healed.append((name, now - t0))
            shown[name] = True
        else:
            t0 = since.setdefault(name, now)
            shown[name] = now - t0 < after_s
    return shown, healed


# ---------------------------------------------------------------- P1 -------

def money_path_orders(root: str) -> Tuple[List[Candidate], List[str]]:
    p = os.path.join(root, "data", "health", "work_orders.jsonl")
    rows = _read_jsonl(p)
    if rows is None:
        return [], [f"work orders absent: {p}"]
    newest: Dict[str, dict] = {}
    for r in rows:
        newest[str(r.get("order_id"))] = r            # newest row per id wins
    out = []
    for oid, r in sorted(newest.items()):
        if str(r.get("status", "")).upper() == "OPEN" and r.get("money_path") is True:
            out.append(Candidate(P1, oid, oid, "MONEY-PATH WORK ORDER OPEN",
                                 (f"{oid} · lenses {', '.join(r.get('lenses') or [])} · severity {r.get('severity')}",
                                  f"findings: {', '.join((r.get('finding_ids') or [])[:3])}",
                                  "the run room's work-order shelf carries the closure chain"),
                                 "data/health/work_orders.jsonl", int(r.get("origin_component_no") or 50)))
    return out, []


#: R-F97-1 (RULED by Hussain, "yes for both", dated note under ledger addendum
#: 810): a tester station that exits non-zero on each of the newest N cycles
#: pages at P1, read from the station's OWN record — independent of the nightly
#: and of the authority gate. N = 3 is HC.repeat_failure's run-of-3, borrowed.
#: Measured on 2026-10-19 over 1,263 cycles: the T1 station failed 139 cycles
#: running from 2026-10-14 while the nightly read AMBER and its work order sat
#: unpaged (money_path false); this rule, replayed, fires at the run's third
#: cycle and never before it.
STATION_FAILING_N = 3
_STATIONS = (("t0_rc", "t0_parity_run.py", 34), ("t1_rc", "t1_paper_run.py", 35),
             ("t2_rc", "t2_live_run.py", 39))


def tester_station_failing(root: str, *, n: int = STATION_FAILING_N
                           ) -> Tuple[List[Candidate], List[str]]:
    """One P1 per tester station whose rc is non-zero on each of the newest `n`
    rows of `data/tester/loop_progress.jsonl`. An rc of None is a FREEZE skip
    (I27, the station not run by the freeze board) and never a failure. The key
    names the station and the row the run began on, so one run is one alert
    for the queue's repeat and ack, and a new run is a new alert."""
    p = os.path.join(root, "data", "tester", "loop_progress.jsonl")
    if not os.path.exists(p):
        return [], [f"tester progress absent: {p}"]
    with open(p, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    # The WHOLE log (about 1,300 rows on 2026-10-19): a read window would cut a
    # long run short and slide its key every poll, re-paging the same failure.
    rows = []
    for l in _jsonl_rows.lines(lines):
        if l.strip():
            try:
                rows.append(json.loads(l))
            except ValueError:
                continue            # a torn last line is not a station verdict
    out: List[Candidate] = []
    for key, script, comp in _STATIONS:
        run = 0
        for r in reversed(rows):
            if r.get(key) in (0, None):
                break
            run += 1
        if run < n:
            continue
        onset = rows[len(rows) - run]
        onset_no = len(rows) - run + 1
        tail = str((rows[-1].get("station_tails") or {}).get(script, {}).get("tail") or "").strip()
        last_line = tail.splitlines()[-1][:200] if tail else "no tail recorded"
        out.append(Candidate(
            P1, f"tester_station:{key}:{onset.get('cycle_on')}:{onset_no}", script,
            "TESTER STATION FAILING",
            (f"{script} exited non-zero on each of the newest {run} tester cycles "
             f"(since cycle {onset_no}, data day {onset.get('cycle_on')})",
             f"newest error: {last_line}",
             "the station's own record: data/tester/loop_progress.jsonl"),
            "data/tester/loop_progress.jsonl", comp))
    return out, []


def loop_recorded_error(root: str, *, n: int = STATION_FAILING_N
                        ) -> Tuple[List[Candidate], List[str]]:
    """F211 / CL-1248 (session A6, 2026-12-18; R-CL1248-1 PROVISIONAL, note
    research/R-CL1248-loop-recorded-error.md): one P1 per standing loop whose
    progress ledger ENDS in `n` or more cycles on which the loop wrote its own
    failure into an error-named field (`loop_error.error_fields`: `error`,
    `errors`, `*_error`, `*_errors`, at any depth). Before this nothing paged
    it: the fabric's `presence_refresh_error` ("loud, never fatal") stood on
    176 cycles from 2026-12-08, and of 100 pages sent since, none named it.

    The unit is the LOOP episode, never the field: replayed on every cycle on
    record, that is 3 pages where one per field would be 16. `n` is the
    sibling station rule's STATION_FAILING_N, borrowed. The ledger is read
    from its tail (creation's is 117 MB), and the key names the onset row's
    day and byte offset, which an append never moves, so one episode is one
    alert for the queue's repeat and ack, and a new episode is a new alert.
    Return codes are not read here (tester_station_failing pages them).

    F119 / CL-1302 (R-CL1302-1 RULED, addendum 1863): when the run is the
    loop's first error episode on its onset release (`loop_error.attribute`,
    O5''), the page carries `loop_error.adoption_line` second: "first error
    episode on release X (adopted D); rollback readiness: HC.release.rollback",
    never a cause. The key is unchanged, so one episode is still one alert."""
    from adaptive_apex.health import loop_stages as _LS
    from adaptive_apex.health import loop_error as _RF
    out: List[Candidate] = []
    for r in _RF.loop_error_runs(root, n=n):
        more = f" (+{len(r.fields) - 6} more)" if len(r.fields) > 6 else ""
        adopt = _RF.adoption_line(r)
        out.append(Candidate(
            P1, f"loop_error:{r.loop}:{r.onset_day}:{r.onset_offset}", r.loop,
            "LOOP RECORDING ITS OWN FAILURE",
            (f"the {r.loop} loop wrote an error onto each of its newest {r.length} "
             f"cycles (since the cycle of {r.onset_day})",)
            + ((adopt,) if adopt else ())
            + (f"fields: {', '.join(r.fields[:6])}{more}",
               f"newest error: {r.newest_error}",
               f"the loop's own record: {r.ledger}"),
            r.ledger, _LS.LOOPS[r.loop]["component"][0]))
    return out, []


#: CL-726 RULED by Hussain, "yes" (ledger note e7e288b4, 2026-11-16, "CL-726 RULED"):
#: the nightly's page fires after ONE failed or missing night, not R-F97-1's run of 3.
#: A once-a-day task loses a full day of health readings per failed night; replayed
#: on the live record, 1 pages on 2026-11-13 where 3 paged on 11-15.
NIGHTLY_FAILING_N = 1


def nightly_task_failing(root: str, *, day: Optional[str] = None, n: int = NIGHTLY_FAILING_N
                         ) -> Tuple[List[Candidate], List[str]]:
    """F120 / CL-726 (session A6, 2026-11-16): a P1 when the health nightly fails
    or goes missing, read from the WATCHER's record
    (`data/health/nightly_task/task_results.jsonl`, `health/nightly_task.py`
    `record`), so it pages whether or not the nightly could run. Before this,
    only the next nightly read that record, and 2026-11-13 to 11-16 (one cut at
    the limit, then three 0x1 exits at cmd's redirect) paged nothing.

    FAILED: the task ended non-zero on each of its newest `n` recorded runs
    (NIGHTLY_FAILING_N, ruled). The key names the run's first night, so one run
    is one alert. MISSING: given the data `day`, no run is recorded on that day
    or the day before it: a night passed with nothing recorded (the task did not
    start, or the watcher did not see it end). A calendar day, not a tuned number:
    a run recorded yesterday or today is the newest a healthy estate can owe. The
    key names the newest recorded run, so one gap is one alert."""
    import datetime as _dtm
    from adaptive_apex.health import nightly_task as NT
    p = os.path.join(root, NT.STORE_REL)
    rel = NT.STORE_REL.replace(os.sep, "/")
    if not os.path.exists(p):
        return [], [f"nightly task record absent: {p}"]
    rows = NT._rows(p)
    out: List[Candidate] = []
    run = 0
    for r in reversed(rows):
        if (int(r.get("last_result") or 0) & 0xFFFFFFFF) == NT.OK:
            break
        run += 1
    if run >= n:
        onset, newest = rows[len(rows) - run], rows[-1]
        out.append(Candidate(
            P1, f"nightly_task:{onset.get('last_run')}", NT.TASK, "HEALTH NIGHTLY NOT COMPLETING",
            (f"the health nightly ended non-zero on each of its newest {run} recorded run(s) "
             f"(since {onset.get('last_run')})",
             f"newest: {newest.get('last_run')} {newest.get('result')}",
             "every Stage-1 health reading comes from the nightly; none is being made",
             f"the watcher's record: {rel}"), rel, NT.COMPONENT[0]))
    if day:
        try:
            today = _dtm.date.fromisoformat(str(day)[:10])
        except ValueError:
            return out, [f"nightly task: data day unreadable: {day!r}"]
        newest = rows[-1] if rows else None
        seen = NT._day(newest.get("last_run")) if newest else None
        if seen is None or seen < today - _dtm.timedelta(days=1):
            out.append(Candidate(
                P1, f"nightly_task:missing-after:{newest.get('last_run') if newest else 'none'}", NT.TASK,
                "HEALTH NIGHTLY MISSING",
                (f"no run of the health nightly is recorded on {today} or the day before; "
                 f"the newest recorded is {newest.get('last_run') if newest else 'none'}",
                 "the task did not start, or the watcher did not see it end",
                 "every Stage-1 health reading comes from the nightly; none is being made",
                 f"the watcher's record: {rel}"), rel, NT.COMPONENT[0]))
    return out, []


def input_tasks(root: str) -> Tuple[List[Candidate], List[str]]:
    """Fix-class-I tasks via the SAME projection the run room uses."""
    try:
        from adaptive_apex.reporting.owner_tasks import input_tasks as _it
    except Exception as e:                                          # pragma: no cover
        return [], [f"owner_tasks unavailable: {e!r}"]
    chain = _read_jsonl(os.path.join(root, "data", "health", "closure_chain.jsonl"))
    orders = _read_jsonl(os.path.join(root, "data", "health", "work_orders.jsonl"))
    if chain is None or orders is None:
        return [], ["closure chain or work orders absent: fix-class-I tasks unreadable"]
    out = []
    for t in _it(chain, orders):
        # the projection's row is {"do", "wy", "t"}; the order id is the first
        # token after "Give your input on" in its own `do` text
        do = str(t.get("do") or "")
        m = re.search(r"Give your input on (\S+)", do)
        oid = m.group(1) if m else str(t.get("order_id") or "?")
        out.append(Candidate(P1, f"input:{oid}", oid, "INPUT NEEDED FROM HUSSAIN",
                             (do[:300] or oid, "fix class I: only his input closes it"),
                             "data/health/closure_chain.jsonl", 50))
    return out, []


def t2_verdicts(root: str) -> Tuple[List[Candidate], List[str]]:
    p = os.path.join(root, "data", "tester", "t2_status.json")
    d = _read_json(p)
    if d is None:
        return [], [f"T2 status absent: {p}"]
    rows = d.get("status") or {}
    out = []
    for sid, r in sorted(rows.items()):
        state = str(r.get("state") or "")
        if state and state != T2_HOLD_STATE:
            out.append(Candidate(P1, f"t2:{sid}:{state}", sid, f"T2 VERDICT: {state}",
                                 (f"{sid} · {state}", str(r.get("why") or "")[:300],
                                  f"status as of {d.get('as_of')}"),
                                 "data/tester/t2_status.json", 43))
    return out, []


def _newest_plan(p: str, tail_bytes: int = 4 * 1024 * 1024) -> Optional[dict]:
    """The newest `kind: plan` row of the hunt plan store, read from its tail only. The tail's first
    piece may be cut mid-row; `jsonl_rows.parse_lines` reports it, and NUL crash residue, as
    unreadable instead of raising (CL-544)."""
    with open(p, "rb") as fh:
        fh.seek(0, os.SEEK_END)
        size = fh.tell()
        fh.seek(max(0, size - tail_bytes))
        data = fh.read()
    for row in reversed(_jsonl_rows.parse_lines(data, p).rows):
        if isinstance(row, dict) and row.get("kind") == "plan":
            return row
    return None


def learning_control_reads(root: str) -> Tuple[List[Candidate], List[str]]:
    """F283 / CL-1691: R's HARMS and below-expectation reads, to Hussain at once (R-CL1652-2 RULED,
    ledger addendum 2048). The sweep writes R's tier state on its plan; this reads the NEWEST plan.
    Keyed on the read and its finds, so new evidence pages again and an unchanged read does not."""
    p = os.path.join(root, "data", "loop_state", "bg_hunt_allocation.jsonl")
    if not os.path.exists(p):
        return [], [f"hunt plan store absent: {p}"]
    try:
        plan = _newest_plan(p)
    except OSError as e:
        return [], [f"hunt plan store unreadable: {e!r}"]
    tier = (plan or {}).get("control_tier")
    if not isinstance(tier, dict):
        return [], ["newest hunt plan carries no control tier (before CL-1691, or the tier was "
                    "unreadable on that sweep)"]
    out = []
    for r in tier.get("to_hussain") or []:
        read = str(r.get("read") or "?")
        out.append(Candidate(P1, f"learning_control:{read}:{r.get('finds')}", read,
                             f"CREATION LEARNING {read}",
                             (f"{read} on {r.get('finds')} finds, weeks {tier.get('weeks_read')}",
                              str(r.get("why") or "")[:300],
                              f"control share stays {tier.get('c')}: no tier moves on this read; "
                              "whether the learner is switched off is Hussain's"),
                             "data/loop_state/bg_hunt_allocation.jsonl", 50))
    return out, []


def cost_drift(root: str, *, day: str) -> Tuple[List[Candidate], List[str]]:
    try:
        from adaptive_apex.execution import venue_fee_measure as vfm
        rows = vfm.latest_measurements(os.path.join(root, "data", "health"))
        verdicts = vfm.drift_vs_registry(rows, on=day)
    except Exception as e:
        return [], [f"cost drift unreadable: {e!r}"]
    out = []
    for v in verdicts:
        status = str(v.get("status") or "")
        # F85 / CL-741: the one tuple, which carries STATISTIC_DEPENDENT too
        if status in vfm.ACTED_STATUSES:
            inst = str(v.get("instrument") or "?"); venue = str(v.get("venue") or "?")
            out.append(Candidate(P1, f"cost:{status}:{inst}:{venue}", f"{inst}/{venue}",
                                 f"COST {status}",
                                 (f"{inst} at {venue}: {status}",
                                  str(v.get("act") or v.get("detail") or "")[:300],
                                  "the registry changes only by a dated commit"),
                                 "data/health/venue_fee_measurements.jsonl", 45))
    return out, []


def cost_registration_needs(root: str, *, day: str) -> Tuple[List[Candidate], List[str]]:
    """F10 / CL-06 (ledger addendum of 2026-10-12): a creation PASS on an
    instrument the order edge cannot price — one candidate per INSTRUMENT,
    naming the registration it needs and the strategies it unblocks.

    Only needs a creation pass raised: an instrument T2 has already refused is
    `t2_verdicts`' condition, and a second alarm on one condition is refused
    by design. The reader re-checks the registry as of `day`, so a need closes
    itself the day the schedule is registered.
    """
    try:
        from adaptive_apex.research.cell_cost import (
            REGISTRATION_NEEDS_BASENAME, open_registration_needs)
        needs = open_registration_needs(on=day, root=root)
    except Exception as e:                                  # noqa: BLE001
        return [], [f"cost registration needs unreadable: {e!r}"]
    out = []
    for n in needs:
        if "creation pass" not in n.get("origins", ()):
            continue
        inst = str(n.get("instrument") or "?")
        out.append(Candidate(P1, f"cost:REGISTER:{inst}", inst,
                             "COST REGISTRATION NEEDED",
                             (f"{inst}: a creation pass the order edge cannot price",
                              str(n.get("act") or "")[:300],
                              "strategies: " + ", ".join(n.get("strategies", ())[:8])),
                             f"data/loop_state/{REGISTRATION_NEEDS_BASENAME}", 45))
    return out, []


def cost_fidelity(root: str) -> Tuple[List[Candidate], List[str]]:
    """CL-258 (2026-10-15, R-CL258-1 provisional): a T2 fidelity reading that
    PROVES the registry wrong on VENUE fills — one candidate per strategy and
    level. A paper reading is never a candidate: its fills are charged by the
    twin's own model, so it cannot see the venue, and the act it would ask
    for (G10) is ruled and dated already. A paper refusal by (c) pages through
    `t2_verdicts`' state; a second page on the same fills is refused by design.
    The reading is `containment.fidelity_digest`'s, never re-derived here."""
    p = os.path.join(root, "data", "tester", "t2_status.json")
    d = _read_json(p)
    if d is None:
        return [], [f"T2 status absent: {p}"]
    try:
        from adaptive_apex.testing.containment import fidelity_digest
        dig = fidelity_digest(d.get("status") or {})
    except Exception as e:                                  # noqa: BLE001
        return [], [f"cost fidelity unreadable: {e!r}"]
    out = []
    for sid, level, state in dig["decisive"]["venue"]:
        out.append(Candidate(P1, f"fidelity:{sid}:{level}:{state}", sid,
                             f"COST FIDELITY {state}",
                             (f"{sid}: venue fills read the registry {state} at the {level} level",
                              "the registry changes only by a dated commit",
                              f"status as of {d.get('as_of')}"),
                             "data/tester/t2_status.json", 45))
    return out, []


def _traded_symbol_key(symbol: str) -> str:
    """The one vendor alias this join owns: a cache-only `.CC` suffix.

    Exchange/listing suffixes such as `.US` and dots inside a symbol are
    identities and are deliberately left untouched.
    """
    value = str(symbol).upper()
    return value[:-3] if value.endswith(".CC") else value


def stale_traded_series(root: str, *, day: str) -> Tuple[List[Candidate], List[str]]:
    try:
        from adaptive_apex.config import load_yaml, get_traded_universe
        from adaptive_apex.data_vendors import freshness as fr
        cfg = load_yaml(os.path.join(root, "config", "system.yaml"))
        traded = {_traded_symbol_key(s) for s in get_traded_universe(cfg)}
        readings = fr.scan(os.path.join(root, "data", "cache"), as_of=day)
    except Exception as e:
        return [], [f"freshness unreadable: {e!r}"]
    out = []
    for f in readings:
        if _traded_symbol_key(f.symbol) in traded and f.stale:
            out.append(Candidate(P1, f"stale:{f.symbol}:{f.interval}", f.symbol, "TRADED SERIES STALE",
                                 (f"{f.symbol} {f.interval} via {f.vendor}: last bar {f.last_bar}, "
                                  f"missing {f.missing_bars} bar(s)", f.reason[:200]),
                                 "data/cache (sidecars)", 15))
    return out, []


def reask_due(root: str) -> Tuple[List[Candidate], List[str]]:
    """F11 / CL-04 (2026-12-02, session A1): a ruled re-ask whose trigger has fired.

    R-CL04-1 (option A) set its own re-ask: *"re-asked after 2 dislocation episodes"*.
    `regime_sizing_shadow.measure` counts them from the ruling date on every tester cycle and
    writes `reask_due` on the tester row. Until this rule, nothing read that flag: it read True
    on 2026-12-02 and nobody had been told. This rule raises one candidate per due re-ask from
    the NEWEST tester row. Its key carries the ruling and the newest episode, so a new episode
    is a new alert and one condition is never two."""
    p = os.path.join(root, "data", "tester", "loop_progress.jsonl")
    if not os.path.exists(p):
        return [], [f"tester progress absent: {p}"]
    last = None
    with open(p, encoding="utf-8", errors="replace") as fh:
        for l in fh:
            if '"regime_sizing_shadow"' in l:
                last = l
    if last is None:
        return [], ["no tester row carries regime_sizing_shadow"]
    try:
        s = json.loads(last).get("regime_sizing_shadow") or {}
    except ValueError:
        return [], ["the newest regime_sizing_shadow row is torn"]
    if not (isinstance(s, dict) and s.get("reask_due") is True):
        return [], []
    ruling = str(s.get("reask_ruling") or "R-CL04-1")
    eps = s.get("reask_episodes") or s.get("episodes") or []
    newest = str(eps[-1][-1]) if eps and eps[-1] else "?"
    shown = ", ".join(f"{e[0]} to {e[-1]}" for e in eps if e)
    return [Candidate(P2, f"reask:{ruling}:{newest}", ruling, "RE-ASK DUE",
                      (f"{ruling}'s own trigger has fired: {len(eps)} DISLOCATION episode(s) "
                       f"since {s.get('reask_since') or 'the ruling'} ({shown})",
                       "the ruling said to re-ask; the shadow record "
                       "(data/tester/regime_sizing_shadow.jsonl) is the evidence",
                       "the tester row's regime_sizing_shadow block"),
                      "data/tester/loop_progress.jsonl", 50)], []


def _raise_candidates(add, *, sustain: bool) -> List[Candidate]:
    """One candidate per owing RULINGS paragraph of one addendum block (CL-196, CL-242)."""
    from .rulings import ledger_raises, rulings_paragraphs
    out: List[Candidate] = []
    for k, para in enumerate(rulings_paragraphs(add.text), start=1):
        owed = [r.text for r in ledger_raises(para) if r.kind == "OWED"]
        if not owed:
            continue
        line = " ".join(owed)
        key = f"addendum:{add.number}:rulings" + ("" if k == 1 else f":r{k}")
        where = f"addendum {add.number}" + ("" if k == 1 else f", note {k}")
        out.append(Candidate(P1, key, str(add.number), "RULING RAISED",
                             (f"{where}: {line[:300]}",
                              "a blank ruling bracket means HALT; the ledger entry is the record"),
                             "MILESTONE_LEDGER.md", 50, sustain_only=sustain))
    return out


def _still_owed_addenda(root: str, vault: Optional[str] = None) -> set:
    """F285 / CL-1356: the addendum numbers whose ruling raise the SITTING's own reader still
    carries as owed — `rulings._ledger_items` (a raise retired by a later dated note, taken in place
    or carried by the fault log is gone) less the items a ticket settled or deferred
    (`rulings.settled_items`). The one reader of "answered", so the alert and the sitting cannot
    disagree about whether a raise still waits on him."""
    from . import rulings as RL
    ticketed, deferred = RL.settled_items(root)
    out: set = set()
    for it in RL._ledger_items(root, vault):
        if it.id in ticketed or it.id in deferred:
            continue
        m = re.match(r"ADD-(\d+)", it.id)
        if m:
            out.add(int(m.group(1)))
    return out


def ruling_raised(root: str, vault: Optional[str] = None) -> Tuple[List[Candidate], List[str]]:
    """The ledger's ruling raises that still wait on Hussain.

    ~~The NEWEST addendum's RULINGS line, when it does not say none / resolved.~~
    *F285 / CL-1356 (2026-12-25):* reading the newest block alone made every earlier raise drop out
    of the candidates when a peer landed the next addendum, and the queue wrote it `resolved` ("no
    longer a candidate"): 160 of the 185 `addendum:N:rulings` keys on the live outbox read resolved
    that way, none by an answer; and a raise overtaken before a poll was never queued. Now:
      * the newest block, and a block NEWER than the notifier's high-water mark (the largest N
        among the outbox's `addendum:N:*` keys) whose raise the sitting's reader still carries,
        is SENDABLE: one candidate per owing paragraph, so a raise overtaken between two polls
        is still sent;
      * a block at or under the mark whose raise the sitting's reader still carries as owed
        (`_still_owed_addenda`) is SUSTAIN-ONLY: it keeps its sent key unresolved and never
        re-sends (the 24 h repeat and CL-1224's standing list carry it);
      * a raise the sitting's reader no longer carries (answered, retired, ticketed) is not a
        candidate, so its key is resolved — by an answer, which is what resolution must mean.
    An unreadable ledger or reader returns no candidate and a diagnostic, so the rule reads
    UNOBSERVED and no key is resolved (CL-1226)."""
    try:
        from adaptive_apex.governance.citation_check import split_addenda
        from pathlib import Path
        text = (Path(root) / "MILESTONE_LEDGER.md").read_text(encoding="utf-8", errors="replace")
        adds = split_addenda(text)
    except Exception as e:
        return [], [f"ledger unreadable: {e!r}"]
    if not adds:
        return [], []
    newest = max(adds, key=lambda a: a.number)
    try:
        from . import outbox as _ob
        marks = [int(str(r.get("key")).split(":")[1]) for r in _ob.read(root)
                 if str(r.get("key")).startswith("addendum:") and str(r.get("key")).split(":")[1].isdigit()]
        owed = _still_owed_addenda(root, vault)
    except Exception as e:                                  # noqa: BLE001 - named, never silent
        return [], [f"ruling raises: outbox or the sitting's reader unreadable: {e!r}"[:200]]
    mark = max(marks, default=newest.number - 1)
    out: List[Candidate] = []
    seen: set = set()
    for add in sorted(adds, key=lambda a: a.number):
        if add.number in seen:                              # a duplicated heading: the FIRST block's
            continue
        seen.add(add.number)
        if add.number == newest.number or (add.number > mark and add.number in owed):
            out.extend(_raise_candidates(add, sustain=False))
        elif add.number in owed:
            out.extend(_raise_candidates(add, sustain=True))
    return out, []


#: F52 / CL-153 — chosen a priori. A day matches the digest's cadence (an
#: older fault was already in a sent message); one poll_error is a single
#: 5 s poll re-run at once and its writes now retry, so only THREE in a day
#: says it is not a race. Every other executor fault kind is real on its
#: first row: a write refused for the whole ~311 ms budget, a run stranded,
#: a store found rewound, a journal that could not be written.
EXECUTOR_FAULT_WINDOW_S = 24 * 3600
EXECUTOR_POLL_ERROR_MIN = 3


def executor_faults(root: str, *, now: float) -> Tuple[List[Candidate], List[str]]:
    """The run-room executor's own fault log (F52). Before it, a refused
    write went to stdout only and the heartbeat read idle, so nothing
    escalated (CL-153). One candidate per fault KIND per day, keyed on the
    kind and the newest row's day so a standing fault is one alert a day."""
    import time as _t
    from adaptive_apex.runtime.executor_record import read_faults
    p = os.path.join("data", "runs", "executor_faults.jsonl")
    try:
        rows = read_faults(root)
    except Exception as e:
        return [], [f"executor fault log unreadable: {p} ({e!r})"]
    if not rows:
        return [], []
    recent: Dict[str, List[dict]] = {}
    for r in rows:
        try:
            age = now - _t.mktime(_t.strptime(str(r.get("t"))[:19], "%Y-%m-%dT%H:%M:%S"))
        except (ValueError, OverflowError):
            continue
        if 0 <= age <= EXECUTOR_FAULT_WINDOW_S:
            recent.setdefault(str(r.get("kind")), []).append(r)
    out = []
    for kind in sorted(recent):
        rs = recent[kind]
        if kind == "poll_error" and len(rs) < EXECUTOR_POLL_ERROR_MIN:
            continue
        newest = rs[-1]
        out.append(Candidate(
            P1, f"executor_fault:{kind}:{str(newest.get('t'))[:10]}", kind,
            "RUN-ROOM EXECUTOR FAULT",
            (f"{kind}: {len(rs)} in the last 24 h; newest {newest.get('t')}",
             f"{str(newest.get('detail') or '')[:240]}",
             f"path: {newest.get('path') or 'not named'}"
             + (f"; run {newest.get('run_id')}" if newest.get("run_id") else "")),
            p, 49))
    return out, []


def register_shape(root: str, *, vault=None,
                   daemon_alive: Optional[Dict[str, bool]] = None) -> Tuple[List[Candidate], List[str]]:
    """F46 (CL-146): a vault register an editor RE-RENDERED, or one whose
    declared sites no longer parse. The verdict is
    `governance/register_shape.diagnose`'s; this attaches a tier and a key.

    P1 because the writer is the operator's own editor — on 2026-10-08 an
    Obsidian tab — and the cheapest repair is his Ctrl+Z while the tab is
    still open; a nightly receipt would arrive hours after every session's
    register tooling had failed. Keyed on the register and the damaged
    content's hash, so one re-render is one alert, however long it stands
    (an alarm that repeats on a condition already seen is the desensitising
    kind — Cvach 2012). A register that is SOUND is never a candidate.

    F46 / CL-788 (PROVISIONAL under ledger 0766b79b, R-F46-1 refinement 1c; research/R-CL788-register-
    shape-confirm.md, gate PASS): a LOSS is not a re-render. An EMPTIED register keys every incident on
    the empty hash (two incidents under one key), and since F150 a loss is `shared_file_loss`'s page,
    keyed on the copy before it — so one loss paged twice. With the shared-file watcher ALIVE in
    `daemon_alive` (the liveness `daemons_down` reads), a register that is EMPTY or carries an open
    `shared_watch` loss event yields no shape page: the loss page stands alone (inhibition, keyed on the
    same register only). With the watcher dead, unknown, or its events unreadable, nothing is inhibited.

    F46 / CL-1496: a MISSHAPED register (a row whose cell count is not its header's, which every reader
    of that row refuses) is P2, not P1. Its remedy is a session's (it must escape the pipe by hand),
    not the operator's Ctrl+Z, and since CL-1496 the commit route refuses a NEW one in open-items.md.
    So what reaches this rule is a working-copy write not yet committed, or a row of another register.
    The rows `id_registry.MISSHAPED_ROWS` declares are not reported. Keyed like the others, on the
    register and its content hash."""
    try:
        from adaptive_apex.governance import register_shape as RS
        reps, diags = RS.watch(vault)
    except Exception as e:
        return [], [f"register shape unreadable: {e!r}"]
    lost: Optional[set] = None
    if (daemon_alive or {}).get("shared_watch") is True:
        try:
            from adaptive_apex.governance import shared_watch as SW
            lost = {str(e.get("file")) for e in SW.open_events(root)}
        except Exception as e:
            diags = list(diags) + [f"register shape: shared_watch events unreadable, nothing inhibited: {e!r}"]
    out = []
    for r in reps:
        if r.verdict == RS.SOUND:
            continue
        if lost is not None and (r.chars == 0 or f"register-{os.path.splitext(r.register)[0]}" in lost):
            continue
        out.append(Candidate(
            P2 if r.verdict == RS.MISSHAPED else P1,
            f"register_shape:{r.register}:{r.sha256[:12]}", r.register,
            f"REGISTER {r.verdict}",
            (r.cause[:400], r.route[:400],
             (f"{r.register}: the rows, by line: {'; '.join(r.misshaped)}"[:400]
              if r.verdict == RS.MISSHAPED else
              f"{r.register} is {r.chars:,} chars; `py -3.14 tools/register_shape.py "
              f"--repair` shows what it would restore before anything is written")),
            f"vault 05-build/{r.register}", 50))
    return out, diags


def governing_copies(root: str, *, vault=None) -> Tuple[List[Candidate], List[str]]:
    """F238 / CL-1222: the governing text (vault `01-architecture`, `03-decisions`) reads
    differently in the vault working copy and at the vault's HEAD. A session reads the one,
    a gate the other (`vault_path.committed_copy`); on 2026-12-10 an unratified section 3
    edit and four ratified, never-committed amendments stood three months unnamed.

    P2: nothing breaks today, and the remedy is a session's (settle each against the
    ledger, then commit or restore), not the operator's phone. Keyed on the vault HEAD and
    the disagreement's fingerprint, so one state is one alert however long it stands. An
    unreadable vault is a diagnostic, never agreement.

    It reads the RECORD under `root` that the alerts loop writes before the rules run
    (`governing_copies.observe`), as `disk_space` does, and compares nothing itself: a
    rule reads the estate it is given. `vault` is for a direct reading (a test, a CLI):
    given, the two copies are compared now and no record is read."""
    try:
        from adaptive_apex.governance import governing_copies as GC
        if vault is not None:
            gc = GC.compare(vault)
        else:
            rec = GC.read(root)
            if rec is None:
                return [], ["governing copies record: none yet (the alerts loop writes it)"]
            gc = GC.from_record(rec)
    except Exception as e:                # noqa: BLE001 - named, never read as agreement
        return [], [f"governing copies unreadable: {e!r}"[:200]]
    if gc.unread:
        return [], [f"governing copies unread: {gc.unread}"]
    if not gc.items:
        return [], []
    named = "; ".join(f"{d.kind} {d.path} (+{d.added} -{d.removed})" for d in gc.items[:8])
    more = f"; and {len(gc.items) - 8} more" if len(gc.items) > 8 else ""
    return [Candidate(
        P2, f"governing_copies:{gc.head}:{gc.fingerprint()}", f"{len(gc.items)} file(s)",
        "GOVERNING TEXT: WORKING COPY AND HEAD DISAGREE",
        ((named + more)[:600],
         "the ledger is the record of ratification (CLAUDE.md S13 (b)): a ratified file is "
         "committed as it stands; an edit with no ledger record is restored to HEAD",
         "`py -3.14 -c \"from adaptive_apex.governance import governing_copies as g; "
         "print(g.compare())\"` lists them"),
        "vault 01-architecture, 03-decisions", 50)], []


def shared_file_loss(root: str) -> Tuple[List[Candidate], List[str]]:
    """F150 / CL-621: the ledger or a vault register EMPTIED or LOST LINES,
    as the shared-file watcher recorded it (`governance/shared_watch.py`
    `open_events`, which closes an event once a later copy has the lines
    back). P1, self-resolved and provisional (R-CL621-1): the cheapest
    recovery is a person restoring from the copy before the loss while no
    other session has written over it, and the nightly arrives hours late.
    Keyed on the file and the copy before the loss, so one loss is one alert."""
    try:
        from adaptive_apex.governance import shared_watch as SW
        events = SW.open_events(root)
    except Exception as e:
        return [], [f"shared-file watch unreadable: {e!r}"]
    out = []
    for e in events:
        out.append(Candidate(
            P1, f"shared_file:{e.get('file')}:{e.get('copy_before')}", str(e.get("file")),
            f"SHARED FILE {e.get('kind')}",
            (f"{e.get('path')} went from {e.get('lines_before')} to {e.get('lines_after')} lines "
             f"at {e.get('at')}",
             f"the copy before the loss is {SW.STORE_REL}/{e.get('file')}/{e.get('copy_before')} "
             f"(gzip); compare it with the file before restoring anything",
             "do NOT `git checkout` the file: every uncommitted edit since its last commit is lost"),
            f"{SW.STORE_REL}/events.jsonl", 50))
    return out, []


def ibkr_session(root: str, *, now: float) -> Tuple[List[Candidate], List[str]]:
    """F72 / CL-530: the IBKR gateway cannot be read — logged out, not running,
    or answering errors — as the fill-capture loop RECORDED it
    (`connectors/ibkr_session.py`; this rule asks the gateway nothing).
    Hussain, 2026-11-04: *"i need the live loop to tell me when it needs a
    login explicitly and directly as we dont know now for how long we've been
    sitting idle"*. P1, keyed on the state and the instant it began, so one
    episode is one alert and a login resolves it. A logged-out or stopped
    gateway pages at once (it never recovers without him); an erroring one
    only after it has stood `UNREAD_PAGE_AFTER_S` (CL-540's lesson). A record
    older than `STALE_S` says nothing here: the daemon alarm owns a dead loop."""
    try:
        from adaptive_apex.connectors import ibkr_session as IBS
        cur = IBS.current(IBS.read_rows(os.path.join(root, IBS.SESSION_REL)), now=now)
    except Exception as e:
        return [], [f"ibkr session record unreadable: {e!r}"]
    if cur is None:
        return [], ["ibkr session record: none yet (the fill-capture loop writes it)"]
    if cur["age_s"] > IBS.STALE_S:
        return [], [f"ibkr session record stale: newest row {cur['observed_at']}"]
    if cur["state"] == IBS.AUTHENTICATED:
        # the gray case: the gateway says logged in, the reads say otherwise
        try:
            from adaptive_apex.connectors import fill_capture as FC
            bad = IBS.failing_reads(FC.read_rows(os.path.join(root, "data", "forward",
                                                              "fill_capture_runs.jsonl")), now=now)
        except Exception as e:
            return [], [f"fill capture runs unreadable: {e!r}"]
        if bad is None:
            return [], []
        hours = (now - IBS._epoch(bad["since"])) / 3600.0
        return [Candidate(
            P1, f"ibkr:{IBS.READS_FAILING}:{bad['since']}", IBS.READS_FAILING, "IBKR READS FAILING",
            (f"the IBKR gateway reads AUTHENTICATED but its last {bad['n']} reads failed since "
             f"{bad['since']} ({hours:.1f} h, {bad['error']})",
             f"newest session reading {cur['observed_at']}",
             "every IBKR read in that time records UNREACHABLE and covers nothing"),
            "data/forward/fill_capture_runs.jsonl", 50)], []
    if not IBS.page_due(cur):
        return [], []
    hours = cur["stood_s"] / 3600.0
    return [Candidate(
        P1, f"ibkr:{cur['state']}:{cur['since']}", cur["state"], f"IBKR {cur['state'].replace('_', ' ')}",
        (f"the IBKR gateway has read {cur['state']} since {cur['since']} ({hours:.1f} h)",
         f"newest reading {cur['observed_at']}, http {cur.get('http_status')}",
         "every IBKR read in that time records UNREACHABLE and covers nothing"),
        IBS.SESSION_REL, 50)], []


def _sampler_realtime_us_since(root: str, day: str) -> bool:
    """Whether the IBKR quote sampler's store holds a US row with a realtime
    sample dated on or after `day`: addendum 1045 (ii)'s comparison begun."""
    rows = _read_jsonl(os.path.join(root, "data", "health", "ibkr_quote_spreads.jsonl")) or []
    return any(str(r.get("symbol", "")).upper().endswith(".US")
               and int(r.get("realtime") or 0) > 0
               and str(r.get("run_on") or "") >= day for r in rows)


def ibkr_entitlement(root: str) -> Tuple[List[Candidate], List[str]]:
    """F85 / CL-286: the account serves a US quote REALTIME on the API, as the
    fill-capture loop's probe RECORDED it (`connectors/ibkr_entitlement.py`;
    this rule asks the gateway nothing). Addendum 1045 (R-CL286-1) waits on
    *"the account reports the entitlement"*. P2, two episodes, each keyed on
    its own instant: the ARRIVAL, raised until the sampler's store holds a
    realtime US row from that day on (clause (ii)'s comparison begun); and a
    LAPSE, a settled non-realtime read after the newest realtime one. A
    delayed or not-subscribed read with no realtime before it raises nothing:
    that waits on Hussain's account act, already on the record as a ruling."""
    try:
        from adaptive_apex.connectors import ibkr_entitlement as IBE
        st = IBE.state(IBE.read_rows(os.path.join(root, IBE.RECORD_REL)))
    except Exception as e:
        return [], [f"us entitlement probe record unreadable: {e!r}"]
    if not st["n"]:
        return [], ["us entitlement probe: no row yet (the fill-capture loop writes it "
                    "on an authenticated US session day)"]
    newest = st["newest"] or {}
    diag = [f"us entitlement probe: newest {newest.get('verdict')} "
            f"({newest.get('grade') or 'no grade'}) at {newest.get('observed_at')}"]
    if st["lapsed_at"]:
        return [Candidate(
            P2, f"us_entitlement:LAPSED:{st['lapsed_at']}", "US_ENTITLEMENT_LAPSED",
            "US REALTIME QUOTES LAPSED",
            (f"the IBKR API served SPY.US realtime, then read {st['lapsed_verdict']} at "
             f"{st['lapsed_at']}",
             "a US quote sampled now is not realtime; the 1045 (ii) comparison cannot run",
             "check the account's market-data subscriptions and API acknowledgement"),
            IBE.RECORD_REL, 50)], diag
    first = st["first_realtime"]
    if first and not _sampler_realtime_us_since(root, str(first)[:10]):
        return [Candidate(
            P2, f"us_entitlement:REALTIME:{first}", "US_ENTITLEMENT_LIVE",
            "US REALTIME QUOTES READ: ADDENDUM 1045 (ii) OWED",
            (f"the IBKR API served SPY.US realtime at {first}",
             "addendum 1045 (ii) is owed: the delayed-against-realtime comparison and the "
             "US spread re-measurement (scripts/ibkr_quote_spread.py on the stratified subset)",
             "the session handed F85 runs it; this clears when the sampler records a realtime US row"),
            IBE.RECORD_REL, 50)], diag
    return [], diag


#: F116 / CL-405 — what the operator does about each refusal cause. Read from
#: the module's own refusal texts and tools; no repair here is automatic, by
#: `receipts.py`'s rule that repair is an operator act.
RECEIPT_CHAIN_ACT = {
    "TAMPERED": "a row inside the chain fails its hash: compare it with the mirror and the "
                "newest evidence snapshot (tools/receipt_anchor.py status), restore the true "
                "bytes, then accept with a reason",
    "TORN": "a partial final line nobody received and the mirror cannot complete: cut it at "
            "the last newline, then tools/receipt_anchor.py status",
    "UNDECODABLE": "a byte that is not UTF-8: restore the chain from the mirror or the newest "
                   "evidence snapshot, then tools/receipt_anchor.py status",
    "DIVERGED": "the chain and its mirror each hold rows the other lacks: read both "
                "(tools/receipt_anchor.py status); keep the true history, then accept with a reason",
    "BEHIND": "the chain is short of its witness (the mirror does not verify, or no mirror and "
              "the evidence snapshot holds more rows): tools/evidence_snapshot.py restore, or accept",
    "LOCKED": "a process holds the chain's lock past the writers' 30 s: find it by the lock file "
              "data/receipts/chain.jsonl.rwlock and end it by PID, never by image name",
}


def receipt_chain(root: str, *, reader=None) -> Tuple[List[Candidate], List[str]]:
    """F116 / CL-405: one P1 while the receipt chain would REFUSE its next
    append. Before this rule, a chain that stopped taking receipts was read by
    nothing that tells anybody: the tester's backfill discarded the posture,
    the executor wrote 'receipt refused' on each run, and the learned page
    went empty (law 10). Crosby & Wallach 2009: "If the log is never examined,
    then tampering cannot be detected."

    The reading is `receipts.append_readiness`, never a posture word: a VALID
    chain can refuse (DIVERGED; no mirror below the evidence snapshot) and a
    TORN one can proceed (its mirror heals the tail on the next append), so a
    rule on `verify` alone pages on a state that repairs itself and misses one
    that does not. Keyed on the cause and the chain's own bytes: an unchanged
    refusal is one alert however long it stands, and a new breakage is a new
    one. A chain that cannot be READ is a diagnostic, never a quiet night."""
    from adaptive_apex.reporting import receipts as RC
    path = RC.chain_path(root)
    try:
        r = (reader or RC.append_readiness)(path)
    except Exception as e:                                  # noqa: BLE001
        return [], [f"receipt chain unreadable: {path} ({e!r})"]
    if r.get("ready"):
        return [], []
    cause = str(r.get("cause") or "UNKNOWN")
    fp = str(r.get("chain_sha256") or "nobytes")[:12]
    where = f"{r.get('rows')} rows" + (f", bad at row {r['bad_seq']}" if r.get("bad_seq") is not None else "")
    return [Candidate(
        P1, f"receipt_chain:{cause}:{fp}", cause, f"RECEIPT CHAIN REFUSING ({cause})",
        (f"{cause}: {str(r.get('reason') or '')[:240]} ({where}; anchor {r.get('anchor')})",
         "every fill, lesson, drill and run receipt is refused until it is repaired; "
         "the learned page reads empty meanwhile (law 10)",
         RECEIPT_CHAIN_ACT.get(cause, "read tools/receipt_anchor.py status")),
        "data/receipts/chain.jsonl", 50)], []


# ------------------------------------------------------------- evaluate -----

#: Consecutive alert polls that read the global kill switch MISSING or
#: UNREADABLE, per root (R-CL251-1). In-process by design: see `evaluate`.
_KS_BAD_POLLS: Dict[str, int] = {}


def assignment_conditions(root: str) -> Tuple[List[Candidate], List[str]]:
    """F91 / CL-305 (addendum 773): a handed build not being finished - one P1
    per condition the nightly's HC.governance.assignments read, by session.
    Silent while the question is in SHADOW (the record says so): the detector
    gate decides what may alarm, and a page from a shadowed question would
    bypass it."""
    rec = _read_json(os.path.join(root, "data", "health", "assignments_health.json"))
    if rec is None or rec.get("shadow"):
        return [], []
    out = []
    for f in rec.get("findings") or []:
        kind, cluster, session = str(f.get("kind")), str(f.get("cluster")), str(f.get("session"))
        out.append(Candidate(P1, f"assignment:{kind}:{cluster}", cluster,
                             f"ASSIGNMENT {kind}",
                             (f"{cluster}: {session}", str(f.get("detail") or "")[:300],
                              f"verify: tools/handoff_check.py {cluster}"),
                             "data/health/assignments_health.json", 50))
    return out, []


def convention_proposals(root: str) -> Tuple[List[Candidate], List[str]]:
    """F17 / CL-50 (R-CL50-1, addendum 1075 (iv)): a marked convention proposal is a
    line to Hussain until he rules on it. It has changed nothing; `applied` is false on
    every row. It leaves the list when `config/family_conventions.yaml` names his answer."""
    from adaptive_apex.research import family_convention as fc
    source = os.path.join("data", "loop_state", fc.RECORD_NAME)
    try:
        rows = fc.read_record(os.path.join(root, source))
        decided = fc.read_decided(root)
    except Exception as exc:                            # noqa: BLE001
        return [], [f"{source} or its config unreadable: {type(exc).__name__}"]
    out = []
    for r in fc.open_proposals(rows, decided):
        pid = r["proposal_id"]
        out.append(Candidate(
            P1, f"convention_proposal:{pid}", pid, "CONVENTION PROPOSAL: YOUR RULING",
            (f"{r.get('family')}: {r.get('best')} beat the current setting at t "
             f"{r.get('t'):.2f} over {r.get('years')}.",
             "Nothing has changed: the next spawn keeps the current setting until you "
             "rule on this one convention."),
            source, 50))
    return out, []


#: F140 / CL-599: how long a finished NOT CLOSED or DIED close may wait unrelayed before it pages. A priori: the
#: finish notice wakes an armed assistant within a minute, so an hour unrelayed means no waiter was armed; the
#: record of 2026-11-06..09 had results waiting 2 h to 67 h.
CLOSE_UNRELAYED_PAGE_S = 3600


def _iso_epoch(t: str) -> Optional[float]:
    import datetime as _dt
    try:
        return _dt.datetime.strptime(str(t), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=_dt.timezone.utc).timestamp()
    except (TypeError, ValueError):
        return None


def close_results(root: str, *, now: float) -> Tuple[List[Candidate], List[str]]:
    """F140 / CL-599: one P1 per finished close that did NOT close (NOT_CLOSED or DIED) and that nobody has relayed
    `CLOSE_UNRELAYED_PAGE_S` after it finished. It is the backstop to the finish notice, not the route: a close
    the assistant relayed (`report --ack`) leaves the list. A CLOSED one is a digest line, never a page."""
    from adaptive_apex.governance import close_queue as CQ
    source = CQ.RECORD_REL
    try:
        jobs = CQ.fold(CQ.read(os.path.join(root, source)))
    except Exception as exc:                            # noqa: BLE001
        return [], [f"{source} unreadable: {type(exc).__name__}"]
    out = []
    for j in jobs.values():
        if j.state != CQ.DONE or j.reported or j.outcome not in (CQ.NOT_CLOSED, CQ.DIED):
            continue
        t = _iso_epoch(j.finished)
        if t is None or now - t < CLOSE_UNRELAYED_PAGE_S:
            continue
        labels = Counter(str(c.get("label")) for c in j.causes)
        out.append(Candidate(P1, f"close_result:{j.id}", j.cluster, f"CLOSE {j.outcome}, UNRELAYED",
                             (f"{j.cluster} ({j.session}) finished {j.outcome} at {j.finished}",
                              "causes: " + (", ".join(f"{k} {v}" for k, v in sorted(labels.items()))
                                            if labels else "none recorded"),
                              f"relay: tools/close_queue.py report"),
                             source, 50))
    return out, []


def disk_space(root: str, *, now: float) -> Tuple[List[Candidate], List[str]]:
    """F182 / CL-717: a volume the estate writes to (the live root's, the temp
    folder's) is filling, as `health/disk_watch.py` ASSESSED it from its own
    record of `shutil.disk_usage` samples (the alerts loop writes them; this
    rule reads, and samples nothing). Keyed on the volume and the tier, so one
    episode is one alert, a P1 that worsens to P0 is a new page, and freeing
    space above the gate resolves it. The page names the temp folder's release
    estate census, names only, never sizes (a walk ran past 300 s)."""
    try:
        from adaptive_apex.health import disk_watch as DW
        res = DW.assess(DW.read(root), now=now)
    except Exception as e:                                  # noqa: BLE001
        return [], [f"disk free record unreadable: {e!r}"[:200]]
    if not res:
        return [], ["disk free record: none yet (the alerts loop writes it)"]
    out: List[Candidate] = []
    diags = [r["diag"] for r in res.values() if r.get("diag")]
    for v, r in sorted(res.items()):
        if r.get("tier") not in (P0, P1):
            continue
        lines = [DW.describe(r), f"{r['tier']} because {r['reason']}"]
        if "temp" in (r.get("roles") or []):
            try:
                # CL-731: the read-only census, not estate_copies (the close's maker of estate copies)
                from adaptive_apex.governance import estate_census as EC
                cen = EC.census()
                n = sum(c["folders"] for c in cen.values())
                if n:
                    lines.append(f"temp folder holds {n} release estate folder(s): "
                                 + ", ".join(f"{p.rstrip('-')} {c['folders']}" for p, c in sorted(cen.items()) if c["folders"])
                                 + " (CL-537's family; tools/scratch_sweep.py removes the unowned, on Hussain's word)")
            except Exception as e:                          # noqa: BLE001
                lines.append(f"temp census unread: {e!r}"[:200])
        lines.append("when it is full, every store append and every estate copy fails")
        out.append(Candidate(r["tier"], f"disk:{v}:{r['tier']}", v, "LIVE DISK FILLING",
                             tuple(lines), DW.STORE_REL, 50))
    return out, diags


def host_clock(root: str, *, now: float) -> Tuple[List[Candidate], List[str]]:
    """F298 / CL-1288: the host clock's offset against NTP, as `health/host_clock.py`
    ASSESSED it from its own record (the alerts loop takes the samples; this rule
    reads, and queries nothing). Keyed on the tier alone, so one episode is one
    alert and a reading back inside tolerance resolves it."""
    try:
        from adaptive_apex.health import host_clock as HCK
        res = HCK.assess(HCK.read(root), now=now)
    except Exception as e:                                  # noqa: BLE001
        return [], [f"host clock record unreadable: {e!r}"[:200]]
    diags = [res["diag"]] if res.get("diag") else []
    if res.get("tier") != P1:
        return [], diags
    lines = (HCK.describe(res), f"P1 because {res['reason']}",
             "every known-at, bar-availability and deadline decision assumes this clock; "
             "the live path switches its deadline proof off beyond it",
             "Windows Time on this host syncs and stops (StartType Manual): `w32tm /resync` is the operator's act")
    return [Candidate(P1, "host_clock:P1", "host", "HOST CLOCK BEYOND TOLERANCE", lines, HCK.STORE_REL, 50)], diags


def machine_resources(root: str, *, now: float) -> Tuple[List[Candidate], List[str]]:
    """F182 / CL-1467: the machine's commit charge against its commit limit, as
    `health/resource_watch.py` ASSESSED it from its own record (the alerts loop
    writes the samples; this rule reads, and samples nothing). Only what
    `resource_watch.page` releases pages: while `LEAK_SHADOW` holds, the two
    commit floors alone; the leak rule and the commit trend are the digest's
    (amos-assistant's word on R-CL1467-1, 2026-12-22, option (a)). Keyed on the
    tier, so one episode is one alert and a P1 that worsens to P0 is a new page."""
    try:
        from adaptive_apex.health import resource_watch as RW
        res = RW.assess(RW.read(root), now=now)
    except Exception as e:                                  # noqa: BLE001
        return [], [f"machine resource record unreadable: {e!r}"[:200]]
    diags = [res["diag"]] if res.get("diag") else []
    tier, reason = RW.page(res)
    if tier not in (P0, P1):
        return [], diags
    lines = (RW.describe(res), f"{tier} because {reason}",
             "when commit reaches the limit, new processes and allocations fail (the 2026-12-17 unclean reboot)")
    return [Candidate(tier, f"machine:commit:{tier}", "machine", "MACHINE COMMIT FILLING",
                      lines, RW.STORE_REL, 50)], diags


#: F172 / CL-692: how old a submit is before it is told to Hussain, so a burst of submits lands in one pass of the
#: notifier. Chosen a priori (R1): two notifier polls; it delays a phone message by two minutes and decides nothing.
SETTLE_S = 120


def clear_rule(root: str, *, now: float, registry=None) -> Tuple[List[Candidate], List[str]]:
    """F172 / CL-692 (RULED 2026-11-13, `research/R-CLEAR-PER-CLUSTER.md`):
      * P1 `clear_submit:<job>`: a session submitted its close and is waiting for Hussain's /clear. Told from here,
        not by waking the assistant (decision 3); held while the submitting session's live registry entry still
        carries the context the submit recorded, so it resolves once the session is cleared or gone.
      * P1 `clear_refused:<id>`: a second build refused in one context window, unacked by the assistant after
        `CLOSE_UNRELAYED_PAGE_S` (the backstop to the assistant's relay, decision 1).
      * P1 `clear_switch:<n>`: a row of the switch record that does not count (no authorising ruling, or torn).
      * P2 `clear_recorded:<id>`: with the switch OFF, a second build recorded and not refused (the digest).
    `registry` is `session_identity.read_registry`'s entries with liveness, for tests."""
    from adaptive_apex.governance import clear_rule as CR
    from adaptive_apex.governance import close_queue as CQ
    out: List[Candidate] = []
    diags: List[str] = []
    ref_path = os.path.join(root, CR.REFUSALS_REL)
    rows, torn = CR._read(ref_path)
    if torn:
        diags.append(f"{CR.REFUSALS_REL}: {len(torn)} line(s) not readable")
    for r in CR.refusals(rows).values():
        if r["acked"]:
            continue
        t = _iso_epoch(r.get("t"))
        if r["event"] == "refused" and t is not None and now - t >= CLOSE_UNRELAYED_PAGE_S:
            out.append(Candidate(P1, f"clear_refused:{r['id']}", r["session"], "CLEAR REFUSAL, UNRELAYED",
                                 (f"{r['session']} was refused {r['cluster']} at {r['t']}: it already built "
                                  f"{', '.join(r.get('built') or [])} in this context window",
                                  "relay: tools/clear_rule.py ack " + r["id"]), CR.REFUSALS_REL, 50))
        elif r["event"] == "recorded":
            out.append(Candidate(P2, f"clear_recorded:{r['id']}", r["session"], "SECOND BUILD IN ONE CONTEXT",
                                 (f"{r['session']} built {r['cluster']} after {', '.join(r.get('built') or [])} "
                                  "in one context window, recorded because the switch is OFF",), CR.REFUSALS_REL, 50))
    try:
        from adaptive_apex.governance import adopt_authority as AA
        sw = CR.switch_state(os.path.join(root, CR.SWITCH_REL), AA.committed_ledger(root))
        for n, why in sw.invalid:
            out.append(Candidate(P1, f"clear_switch:{n}", f"row {n}", "CLEAR SWITCH ROW NOT AUTHORISED",
                                 (why, f"the switch reads {sw.state}"), CR.SWITCH_REL, 50))
    except Exception as exc:                            # noqa: BLE001
        diags.append(f"{CR.SWITCH_REL} unreadable: {type(exc).__name__}")
    try:
        if registry is None:
            from adaptive_apex.governance import session_identity as SI
            entries, _errs = SI.read_registry()
            registry = [(e.name, e.session_id) for e in entries if SI.is_alive(e)]
        live = {(name, sid) for name, sid in registry}
        jobs = CQ.fold(CQ.read(os.path.join(root, CQ.RECORD_REL)))
        ctx_of = {r.get("id"): r.get("context") for r in CQ.read(os.path.join(root, CQ.RECORD_REL))
                  if r.get("event") in ("submitted", "context") and r.get("context")}
    except Exception as exc:                            # noqa: BLE001
        return out, diags + [f"submits unreadable: {type(exc).__name__}"]
    for j in jobs.values():
        ctx = ctx_of.get(j.id)
        t = _iso_epoch(j.submitted)
        if not ctx or j.rerun_of or t is None or now - t < SETTLE_S or (j.session, ctx) not in live:
            continue
        out.append(Candidate(P1, f"clear_submit:{j.id}", j.session, "SESSION WAITING FOR A CLEAR",
                             (f"{j.session} submitted {j.cluster} at {j.submitted} and is waiting to be cleared",
                              "act: /clear that session, then /build-method"), CQ.RECORD_REL, 50))
    return out, diags


#: F104 / CL-1073 (R-CL1073-1, PROVISIONAL): the backup states that are TOLD. Derived from `backup.reading`'s
#: own docstring states: each is a copy off the disk that was refused, failed, went stale or does not hold.
#: The three OVERDUE states (a drill not yet run) and NEVER_RUN are not told: they stay the watcher's grade.
BACKUP_TOLD = frozenset({"REFUSED", "REMOTE_MISMATCH", "REMOTE_DRILL_FAILED", "FAILED", "STALE",
                         "DRILL_FAILED", "STORE_DRILL_FAILED"})
_HOURS_AGO = re.compile(r"\d+ h ago")


def backup_copy(root: str, *, now: float) -> Tuple[List[Candidate], List[str]]:
    """F104 / CL-1073: the nightly backup did not copy the estate off its disk, as `governance/backup.py`'s
    own `reading` decided it over its own record (this rule decides nothing; the watcher grades the same
    verdict). Read only once INSTALLED, when the record's folder exists, exactly as the watcher. An
    unreadable record is a diagnostic, never "nothing wrong".

    Keyed on the EPISODE, not the night: `backup:<state>:<12 hex>` over the verdict's text with its leading
    stamp and its hour count removed, plus the run's `refusals` for a refusal. So one refusal over 14 nights
    is one page, and a refusal naming a new commit or path is a new page (R-CL1073-1: T4)."""
    import hashlib
    # the writer-free verdict module, never governance/backup.py: that module's copy, push and prune
    # writers must stay out of a standing loop's reach (CL-1073; tests/test_f98_store_writes.py)
    from adaptive_apex.governance import backup_verdict as BV
    rel = BV.RECORD_REL.replace(os.sep, "/")
    path = os.path.join(root, BV.RECORD_REL)
    if not os.path.isdir(os.path.dirname(path)):
        return [], []
    diags: List[str] = []
    try:
        got = _jsonl_rows.read_rows(path)
        rows = list(got.rows)
        if got.unreadable:                  # judged on what parsed, and the rest NAMED, never silent
            diags.append(f"backup record: {got.describe()}"[:200])
        r = BV.reading(rows, now)
    except Exception as e:                                  # noqa: BLE001
        return [], [f"backup record unreadable: {e!r}"[:200]]
    if r.get("state") not in BACKUP_TOLD:
        return [], diags
    runs = [x for x in rows if x.get("kind") == "run"]
    last = runs[-1] if runs else {}
    why = str(r.get("why") or "")
    stamp = str(last.get("stamp") or "")
    body = why[len(stamp) + 2:] if stamp and why.startswith(stamp + ": ") else why
    ident = _HOURS_AGO.sub("N h ago", body)
    refusals = last.get("refusals") or {}
    if r["state"] == "REFUSED":
        ident += "|" + json.dumps(refusals, sort_keys=True)
    key = f"backup:{r['state']}:{hashlib.sha256(ident.encode('utf-8')).hexdigest()[:12]}"
    first = stamp
    if r["state"] == "REFUSED" and refusals:
        for x in reversed(runs):                # the first night of this refusal, read back while it holds
            if x.get("refusals") != refusals:
                break
            first = str(x.get("stamp") or x.get("copy_path") or first)
    lines = [f"backup {r['state']} ({r.get('severity')}): {why}"[:400]]
    for tgt, texts in sorted(refusals.items()):
        for txt in texts or []:
            lines.append(f"{tgt}: {txt}"[:300])
    if r["state"] == "REFUSED":
        lines.append(f"refused since {first}: the off-site copy of that target is not being made")
        lines.append("cure: fix the commit, or a backup.ACKNOWLEDGED entry under its own ruling (CL-727)")
    return [Candidate(P1, key, r["state"], "BACKUP NOT COPYING OFF THE DISK", tuple(lines), rel, 50)], diags


#: F74 / CL-1162 (R-CL1162-1 (c), PROVISIONAL) — chosen a priori. Each change is
#: told once under its own key (P1: once, repeated once at 24 h), so the window
#: only bounds how long the alerts loop may be absent and still tell; it also
#: keeps the 11 historical changes (newest recorded 2026-10-19) from paging on
#: the day this rule deploys.
SCHEDULE_CHANGE_LOOKBACK_DAYS = 14


def _fee_change_rows(root: str):
    """(tester rows, creation pass rows, diagnostics) for `fee_schedule_change`.

    Tester rows come through the void list (`forward_registry.read`, CL-395):
    a voided strategy has no standing verdict to be told about, and each void
    id left out is named in a diagnostic, never dropped silently."""
    from adaptive_apex.testing import forward_registry as _FR
    diags: List[str] = []
    tester: list = []
    try:
        view = _FR.read(root)
        tester = list(view.live)
        void_seen = sorted({str(r.get("strategy_id") or "?") for r in view.void})
        if void_seen:
            diags.append(("fee schedule: voided strategies left out of the "
                          "standing verdicts: " + ", ".join(void_seen[:8]))[:300])
    except Exception as e:                                  # noqa: BLE001
        diags.append(f"data/tester/registry.jsonl via the void list unreadable: {e!r}"[:200])
    passes: list = []
    rel = os.path.join("data", "loop_state", "bg_passes.jsonl")
    path = os.path.join(root, rel)
    if os.path.exists(path):
        try:
            got = _jsonl_rows.read_rows(path)
            if got.unreadable:
                diags.append(f"{rel}: {got.describe()}"[:200])
            passes = list(got.rows)
        except Exception as e:                              # noqa: BLE001
            diags.append(f"{rel} unreadable: {e!r}"[:200])
    return tester, passes, diags


def fee_schedule_change(root: str, *, day: str, registry=None
                        ) -> Tuple[List[Candidate], List[str]]:
    """F74 / CL-1162 (R-CL1162-1, PROVISIONAL): a cost schedule CHANGED in the
    registry while an admitted tester strategy's verdict stands on the old one.

    Before this, nothing in the estate said so: of the registry's 11 changes,
    10 had an admitted tester strategy judged on the superseded figure, and no
    loop re-judged or told (research/R-CL1162-fee-change-rejudge.md 1.3). New
    decisions already price at the new schedule (`testing/cost_dial.py`, the
    cycle day); this rule names the STANDING verdicts. It re-judges nothing: a
    re-judgement is a counted trial and a §19 act for the strategy's owner.

    One P1 per change with a tester id, keyed on the change. A change touching
    only creation passes is a diagnostic, never a page."""
    from datetime import date as _date
    from adaptive_apex.runtime import fee_change as FC
    try:
        on = _date.fromisoformat(str(day)[:10])
        if registry is None:
            from adaptive_apex.execution.cost_registry import build_default_registry
            registry = build_default_registry()
        notices = FC.schedule_changes(registry, on=on,
                                      lookback_days=SCHEDULE_CHANGE_LOOKBACK_DAYS)
    except Exception as e:                                  # noqa: BLE001
        return [], [f"fee schedule changes unreadable: {e!r}"[:200]]
    if not notices:
        return [], []
    tester, passes, diags = _fee_change_rows(root)
    out: List[Candidate] = []
    for n in notices:
        t_ids, p_ids = FC.verdicts_on_superseded(n, tester, passes)
        if not t_ids:
            if p_ids:
                diags.append(f"fee schedule {n.summary()}: creation passes on "
                             f"the old schedule, not paged: {', '.join(p_ids[:8])}"[:300])
            continue
        key = f"fee_schedule:{n.instrument_id}:{n.venue}:{n.account_class}:{n.version}"
        lines = (n.summary()[:300],
                 "admitted tester strategies judged on the old schedule: "
                 + ", ".join(t_ids[:8]),
                 ("creation passes on the old schedule: " + ", ".join(p_ids[:8]))
                 if p_ids else "no creation pass on the old schedule",
                 "new decisions already price at the new schedule; re-judging a "
                 "standing verdict is its owner's act (§19), not this rule's")
        out.append(Candidate(P1, key, n.instrument_id, "COST SCHEDULE CHANGED",
                             lines, "adaptive_apex/execution/cost_registry.py", 45))
    return out, diags


def _inbound_rule(root: str, *, now: float) -> Tuple[List[Candidate], List[str]]:
    """F78 / CL-1689: phone messages dropped from another chat, and a configured
    chat that cannot deliver free text; `alerts/inbound.py` owns the record and the rule."""
    try:
        from . import inbound
        return inbound.rule(root, now=now)
    except Exception as e:                                   # noqa: BLE001
        return [], [f"inbound rule failed: {e!r}"[:200]]


#: F285 / CL-1226 — which keys each rule OWNS, by key prefix, so an unresolved key whose rule could
#: not read its source this poll is held `unobserved` rather than resolved. Read from each rule's own
#: `Candidate(...)` key expression; `tests/test_f285_alert_incident_lifecycle.py` fails if a rule
#: `evaluate` runs is missing here, or a prefix here is no rule's.
RULE_OWNS: Dict[str, Tuple[str, ...]] = {
    "kill_switch": ("kill_switch:", "kill_switch_unreadable:"),
    "stuck_entry": ("stuck_entry:",), "live_halted": ("live_halt:",),
    "daemons_down": ("daemon:",), "zero_tolerance": ("zero_tolerance:",), "frozen_loops": ("freeze:",),
    "money_path_orders": ("WO-",), "tester_station_failing": ("tester_station:",),
    "nightly_task_failing": ("nightly_task:",), "loop_recorded_error": ("loop_error:",),
    "input_tasks": ("input:",), "t2_verdicts": ("t2:",), "learning_control_reads": ("learning_control:",),
    "cost_drift": ("cost:",), "cost_registration_needs": ("cost:REGISTER:",),
    "fee_schedule_change": ("fee_schedule:",), "cost_fidelity": ("fidelity:",),
    "stale_traded_series": ("stale:",), "ruling_raised": ("addendum:",), "reask_due": ("reask:",),
    "executor_faults": ("executor_fault:",), "register_shape": ("register_shape:",),
    "shared_file_loss": ("shared_file:",), "governing_copies": ("governing_copies:",),
    "assignment_conditions": ("assignment:",), "receipt_chain": ("receipt_chain:",),
    "convention_proposals": ("convention_proposal:",), "close_results": ("close_result:",),
    "clear_rule": ("clear_recorded:", "clear_refused:", "clear_submit:", "clear_switch:"),
    "ibkr_session": ("ibkr:",), "ibkr_entitlement": ("us_entitlement:",), "disk_space": ("disk:",),
    "machine_resources": ("machine:",), "host_clock": ("host_clock:",), "backup_copy": ("backup:",),
    "_inbound_rule": ("inbound:",),
}


class Reach:
    """F285 / CL-1226: which rules could not read their source on one poll, and why.

    A rule is UNOBSERVED on a poll when it returned no candidate and at least one diagnostic: every
    rule here says "absent", "unreadable", "stale" or "none yet" that way, and returns `[], []` when it
    READ its source and found nothing. Called with a key, it returns the first diagnostic of the
    unobserved rule that owns the key (longest owning prefix wins), else None. The reading is
    conservative by construction: a rule whose zero-candidate diagnostic is benign holds its open keys
    `unobserved` instead of resolving them, which keeps an incident open on the record; it never
    resolves one that was not seen to end. A rule that returns candidates AND a diagnostic (a partial
    read) counts as observed: the limit, stated in research/R-F285-alert-incident-lifecycle.md."""

    def __init__(self, unobserved: Dict[str, str]):
        self.unobserved = dict(unobserved)
        self._owned = sorted(((pre, name) for name, pres in RULE_OWNS.items() for pre in pres),
                             key=lambda t: -len(t[0]))

    def owner(self, key: str) -> Optional[str]:
        for pre, name in self._owned:
            if key.startswith(pre):
                return name
        return None

    def __call__(self, key: str) -> Optional[str]:
        name = self.owner(key)
        return None if name is None else self.unobserved.get(name)


def evaluate_reach(root: str = ".", *, now: float, day: str,
                   daemon_alive: Optional[Dict[str, bool]] = None
                   ) -> Tuple[List[Candidate], List[str], Reach]:
    """`evaluate`, and the poll's `Reach` (F285 / CL-1226): which rules read nothing."""
    got: list = []
    cands, diags = evaluate(root, now=now, day=day, daemon_alive=daemon_alive, reach_out=got)
    return cands, diags, got[0]


def evaluate(root: str = ".", *, now: float, day: str,
             daemon_alive: Optional[Dict[str, bool]] = None,
             reach_out: Optional[list] = None) -> Tuple[List[Candidate], List[str]]:
    """Every P0/P1 candidate on the record right now, plus the diagnostics —
    the sources that could NOT be read (silence is not an explanation).
    F285 / CL-1226: `reach_out`, when given, receives the poll's `Reach` (`evaluate_reach`)."""
    cands: List[Candidate] = []
    diags: List[str] = ["Tier-3 circuit breaker: no persisted record exists "
                        "(risk_switches.evaluate_circuit_breaker writes nothing) — unobservable here"]
    # One evaluate is one alert poll: the kill switch's consecutive-bad count
    # (R-CL251-1) is kept here, per root, in this process. A notifier restart
    # resets it, which delays a P0 by one poll and never suppresses the P1.
    key = os.path.abspath(root)
    ks_cands, ks_diags = kill_switch(root, prior_bad_polls=_KS_BAD_POLLS.get(key, 0))
    bad = any(c.key.startswith("kill_switch_unreadable:") for c in ks_cands)
    _KS_BAD_POLLS[key] = (_KS_BAD_POLLS.get(key, 0) + 1) if bad else 0
    unobserved: Dict[str, str] = {}
    for name, (c, d) in (("kill_switch", (ks_cands, ks_diags)), ("stuck_entry", stuck_entry(root, now=now)),
                         ("live_halted", live_halted(root)),
                         ("daemons_down", daemons_down(daemon_alive, root=root)),
                         ("zero_tolerance", zero_tolerance(root, day=day)), ("frozen_loops", frozen_loops(root, day=day)),
                         ("money_path_orders", money_path_orders(root)),
                         ("tester_station_failing", tester_station_failing(root)),
                         ("nightly_task_failing", nightly_task_failing(root, day=day)),
                         ("loop_recorded_error", loop_recorded_error(root)),  # F211 / CL-1248, R-CL1248-1 provisional
                         ("input_tasks", input_tasks(root)), ("t2_verdicts", t2_verdicts(root)),
                         ("learning_control_reads", learning_control_reads(root)),  # F283 / CL-1691, addendum 2048
                         ("cost_drift", cost_drift(root, day=day)),
                         ("cost_registration_needs", cost_registration_needs(root, day=day)),
                         ("fee_schedule_change", fee_schedule_change(root, day=day)),  # F74 / CL-1162, R-CL1162-1 provisional
                         ("cost_fidelity", cost_fidelity(root)),
                         ("stale_traded_series", stale_traded_series(root, day=day)),
                         ("ruling_raised", ruling_raised(root)), ("reask_due", reask_due(root)),
                         ("executor_faults", executor_faults(root, now=now)),
                         ("register_shape", register_shape(root, daemon_alive=daemon_alive)),
                         ("shared_file_loss", shared_file_loss(root)),
                         ("governing_copies", governing_copies(root)),
                         ("assignment_conditions", assignment_conditions(root)), ("receipt_chain", receipt_chain(root)),
                         ("convention_proposals", convention_proposals(root)),
                         ("close_results", close_results(root, now=now)), ("clear_rule", clear_rule(root, now=now)),
                         ("ibkr_session", ibkr_session(root, now=now)), ("ibkr_entitlement", ibkr_entitlement(root)),
                         ("disk_space", disk_space(root, now=now)),
                         ("machine_resources", machine_resources(root, now=now)),  # F182 / CL-1467, R-CL1467-1 provisional
                         ("host_clock", host_clock(root, now=now)),  # F298 / CL-1288
                         ("backup_copy", backup_copy(root, now=now)),
                         ("_inbound_rule", _inbound_rule(root, now=now))):  # F78 / CL-1689
        cands.extend(c); diags.extend(d)
        if not c and d:
            unobserved[name] = str(d[0])[:200]
    seen = set(); out = []
    for c in cands:                      # one candidate per key, first wins
        if c.key not in seen:
            seen.add(c.key); out.append(c)
    if reach_out is not None:
        reach_out.append(Reach(unobserved))
    return out, diags


# ---------------------------------------------------------------- P2 -------

#: How many shelved keys and how many registration needs the digest names
#: before it summarises the rest as a count. CHOSEN A PRIORI so that one
#: digest stays well inside Telegram's 4,096-character message.
DIGEST_NAMED_MAX = 40


def _shelf_and_needs_lines(root: str, *, day: str,
                           candidates: Optional[Sequence[Candidate]]) -> List[str]:
    """CL-491 (2026-11-03, F10): two lists the estate held and printed
    nowhere.

    (1) THE SHELF: every condition the notifier's first run recorded as
    `baseline` and has not sent, by its own key. The queue releases one after
    24 h (`queue.BASELINE_SHELF_S`). Until then, and while the flood budget
    holds it, this line is the record that it exists: the accountability that
    Ewaschuk (B) asks of every sub-critical alert, and the "list of shelved
    alarms" alarm-management practice keeps (research note §3).

    (2) THE REGISTRATION NEEDS: `cell_cost.open_registration_needs`, one entry
    per instrument T2 cannot price, from creation's need rows AND T2's ABSENT
    refusals. Before this, only the alert rule read it, and that rule pages
    creation-pass needs only, by design. So a pass judged before the F10 fold,
    which wrote no need row, reached nobody. Registering a schedule puts a new
    number in T2's decision path, so the act is a ruling (the drill's step 6),
    and the line says so.

    Reads only; an unreadable source is a named line, never silence."""
    out: List[str] = []
    try:
        from . import outbox as _ob
        st = _ob.fold(_ob.read(root))
        live = None if candidates is None else {c.key for c in candidates}
        shelved = sorted(k for k, s in st.items()
                         if s.baseline and s.sends == 0 and s.resolved_at is None
                         and (live is None or k in live))
        if shelved:
            named = ", ".join(shelved[:DIGEST_NAMED_MAX])
            more = len(shelved) - DIGEST_NAMED_MAX
            out.append(f"shelved since the notifier's first run, never sent: {len(shelved)} — "
                       + named + (f" (+{more} more)" if more > 0 else "")
                       + " (each is released after 24 h, CL-491)")
    except Exception as e:                                  # noqa: BLE001
        out.append(f"alert shelf: UNREAD ({e!r})"[:200])
    try:
        from adaptive_apex.research.cell_cost import open_registration_needs
        needs = open_registration_needs(on=day, root=root)
        if needs:
            sids = sorted({s for n in needs for s in n.get("strategies", ())})
            named = "; ".join(f"{n['instrument']} ({', '.join(n.get('strategies', ())[:3])})"
                              for n in needs[:DIGEST_NAMED_MAX])
            more = len(needs) - DIGEST_NAMED_MAX
            out.append(f"cost registration needs: {len(needs)} instruments T2 cannot price, "
                       f"unblocking {len(sids)} strategies — " + named
                       + (f" (+{more} more)" if more > 0 else "")
                       + ". The act: one dated schedule each in execution/cost_registry, "
                         "a new number in T2's decision path, so Hussain's ruling")
    except Exception as e:                                  # noqa: BLE001
        out.append(f"cost registration needs: UNREAD ({e!r})"[:200])
    return out


#: F285 / CL-1224 (R-CL1224-1, PROVISIONAL): the characters the standing list's lines may take,
#: escaped as sent. CHOSEN A PRIORI under `content.MAX_LEN` (4,096) with room for the header and
#: the bullets; on the live outbox of 2026-12-25 it named all 9 families and 36 of 104 keys
#: (research/R-F285-alert-incident-lifecycle.md section 4).
STANDING_BUDGET = 3500


def standing_family(key: str) -> str:
    """A key's family: the text before its first colon (`clear_refused:CR-...` -> `clear_refused`);
    a work order id, which has no colon, by its first two dashed parts (`WO-2026-...` -> `WO-2026`)."""
    if ":" in key:
        return key.split(":", 1)[0]
    parts = key.split("-")
    return "-".join(parts[:2]) if len(parts) > 1 else key


def standing_lines(states, *, now: float, unobserved=None, budget: int = STANDING_BUDGET) -> List[str]:
    """F285 / CL-1224 (R-CL1224-1, PROVISIONAL): every UNRESOLVED P1 on the record, for the daily
    standing-incidents message. Before this a P1 was sent once and repeated once, and the digest
    printed only how many P0/P1 there were: 44 of 77 open keys had been silent more than 7 days,
    one 42.5 days (research/R-F285-alert-incident-lifecycle.md). The send policy is unchanged
    (addendum 550); this adds a LIST, silent, once a day.

    Lines: a header; then one line per key FAMILY, oldest family first (count, unacknowledged
    count, oldest and newest age in days, and how many keys' sources were not read), so no family
    is ever left out; then one line per key,
    unacknowledged first and oldest first, with days open, days since last sent, sends, and
    "source not read" where `unobserved(key)` gives a reason (CL-1226), inside `budget` escaped
    characters. A key that does not fit is in its family's line. Empty when nothing stands.
    Ages are from the folded `first_at` and `last_sent_at`; nothing here reads the clock."""
    import html as _html
    from .queue import unresolved
    op = sorted((s for s in states.values() if s.tier == P1 and unresolved(s)),
                key=lambda s: (s.first_at or now, s.key))
    if not op:
        return []
    day = 86400.0
    age = lambda t: (now - (t if t is not None else now)) / day
    fams: Dict[str, list] = {}
    for s in op:
        fams.setdefault(standing_family(s.key), []).append(s)
    unacked = sum(1 for s in op if s.acked_at is None)
    lines = [f"standing: {len(op)} P1 unresolved ({unacked} unacknowledged) in {len(fams)} families; "
             "sends unchanged (once, one repeat at 24 h)"]
    for f, v in sorted(fams.items(), key=lambda kv: (kv[1][0].first_at or now, kv[0])):
        dark = sum(1 for s in v if unobserved is not None and unobserved(s.key))
        lines.append(f"family {f}: {len(v)} open ({sum(1 for s in v if s.acked_at is None)} unacknowledged), "
                     f"oldest {age(v[0].first_at):.1f} d, newest {age(v[-1].first_at):.1f} d"
                     + (f", {dark} source not read" if dark else ""))
    used = sum(len(_html.escape(ln)) + 3 for ln in lines)
    for s in sorted(op, key=lambda s: (s.acked_at is not None, s.first_at or now, s.key)):
        why = unobserved(s.key) if unobserved is not None else None
        ln = (f"{s.key} - open {age(s.first_at):.1f} d, last sent {age(s.last_sent_at):.1f} d ago, "
              f"sent {s.sends}x" + (", acknowledged" if s.acked_at is not None else "")
              + (", source not read" if why else ""))
        cost = len(_html.escape(ln)) + 3
        if used + cost > budget:
            continue
        lines.append(ln); used += cost
    return lines


def digest(root: str = ".", *, day: str, daemon_alive: Optional[Dict[str, bool]] = None,
           candidates: Optional[Sequence[Candidate]] = None) -> Tuple[List[str], str]:
    """The day's digest lines and the DATA's day they describe. Reads the
    nightly report's own words, the work orders by their dated ids, the
    watcher heartbeat and the daemon table. Composes NO overall number.
    Forward fills belong here by ruling (d), read from the forward telemetry."""
    lines: List[str] = []
    rep = _read_json(os.path.join(root, "data", "health", "full_assurance_report.json"))
    data_day = day
    if rep is None:
        lines.append("nightly report: ABSENT — nothing graded (that is a condition, not a quiet night)")
    else:
        data_day = str(rep.get("run_on") or day)
        words = rep.get("checker_words") or {}
        bad = {k: v for k, v in words.items() if str(v).lower() not in ("ok", "green", "sound", "holding")}
        lines.append(f"nightly words ({data_day}): " + (", ".join(f"{k} {v}" for k, v in sorted(bad.items())) if bad else "every checker reads well"))
        if rep.get("no_overall_number") is not None:
            lines.append("no overall number, by ruling")
    orders = _read_jsonl(os.path.join(root, "data", "health", "work_orders.jsonl")) or []
    newest: Dict[str, dict] = {}
    for r in orders:
        newest[str(r.get("order_id"))] = r
    opened_today = [o for o in newest if o.startswith(f"WO-{data_day}")]
    open_all = [o for o, r in newest.items() if str(r.get("status", "")).upper() == "OPEN"]
    cap = [o for o, r in newest.items() if str(r.get("status", "")).upper() == "OPEN" and "CAPABILITY" in (r.get("lenses") or [])]
    lines.append(f"work orders: {len(opened_today)} opened on {data_day}; {len(open_all)} open, of which {len(cap)} capability churn")
    tel = _read_jsonl(os.path.join(root, "data", "forward", "telemetry.jsonl")) or []
    fills = [t for t in tel if str(t.get("day") or t.get("date") or "").startswith(data_day) and "fill" in json.dumps(t).lower()]
    lines.append(f"forward fills on {data_day}: {len(fills)} (ruling d: digest, not P1)")
    hb = _read_json(os.path.join(root, "data", "health", "watcher_heartbeat.json"))
    if hb:
        lines.append(f"watcher: day {hb.get('day')}, alarms this cycle {hb.get('alarms_this_cycle')}")
    else:
        lines.append("watcher heartbeat: ABSENT")
    if daemon_alive is not None:
        down = sorted(n for n, a in daemon_alive.items() if not a)
        lines.append("daemons: " + (f"{len(daemon_alive)} managed, all running" if not down else f"{len(down)} DOWN — {', '.join(down)}"))
    # F129 / CL-540: what the estate healed itself goes here, never to the phone
    try:
        from . import outbox as _ob
        back = Counter(str(r.get("loop")) for r in _ob.rows_of_kind(_ob.read(root), "self_healed", day))
        if back:
            lines.append(f"loops that stopped and came back by themselves on {day}: "
                         + ", ".join(f"{k} {v}" for k, v in sorted(back.items())))
    except Exception as e:                                  # noqa: BLE001
        lines.append(f"self-healed loops: UNREAD ({e!r})"[:200])
    # F116 / CL-405: the receipt chain's word every day, ready or not, so a
    # chain left unanchored (no mirror) is seen before it is the one that refuses
    try:
        from adaptive_apex.reporting import receipts as _RC
        _r = _RC.append_readiness(_RC.chain_path(root))
        lines.append("receipt chain: " + ("READY" if _r["ready"] else f"REFUSING ({_r['cause']})")
                     + f", {_r['rows']} rows, anchor {_r['anchor']}"
                     + (", a heal is pending" if _r["heal_pending"] else ""))
    except Exception as e:                                  # noqa: BLE001
        lines.append(f"receipt chain: UNREAD ({e!r})"[:200])
    # F91 / CL-305: handed builds by session (the nightly's record)
    asg = _read_json(os.path.join(root, "data", "health", "assignments_health.json"))
    if asg is not None:
        by: Dict[str, List[str]] = {}
        for f in asg.get("findings") or []:
            by.setdefault(str(f.get("session")), []).append(f"{f.get('kind')} {f.get('cluster')}")
        tag = " (shadow)" if asg.get("shadow") else ""
        lines.append(f"assignments{tag} ({asg.get('run_on')}): "
                     + ("; ".join(f"{s}: {', '.join(v)}" for s, v in sorted(by.items()))
                        if by else f"{len(asg.get('checked') or [])} assigned, no condition"))
    # F140 / CL-599: closes that finished CLOSED and are not yet relayed are a digest line, never a page
    try:
        from adaptive_apex.governance import close_queue as _CQ
        _jobs = _CQ.fold(_CQ.read(os.path.join(root, _CQ.RECORD_REL))).values()
        _closed = [j.cluster for j in _jobs if j.state == _CQ.DONE and not j.reported and j.outcome == _CQ.CLOSED]
        _open = [j.cluster for j in _jobs if j.state in _CQ.ACTIVE]
        if _closed or _open:
            lines.append("closes: " + (f"CLOSED, not yet relayed: {', '.join(_closed)}" if _closed else "none closed unrelayed")
                         + (f"; queued or running: {', '.join(_open)}" if _open else ""))
    except Exception as e:                                  # noqa: BLE001
        lines.append(f"closes: UNREAD ({e!r})"[:200])
    # F182 / CL-717: the disk's free space and its fall every day, paging or not
    try:
        from adaptive_apex.health import disk_watch as _DW
        _rows = _DW.read(root)
        if _rows:
            _at = max(float(r["at"]) for r in _rows if isinstance(r.get("at"), (int, float)))
            for _r in _DW.assess(_rows, now=_at).values():
                lines.append(_DW.describe(_r))
        else:
            lines.append("disk: no free-space record yet")
    except Exception as e:                                  # noqa: BLE001
        lines.append(f"disk: UNREAD ({e!r})"[:200])
    # F182 / CL-1467: the machine's processes and commit every day, paging or not; the leak rule's
    # verdict is shown here marked shadow while resource_watch.LEAK_SHADOW holds
    try:
        from adaptive_apex.health import resource_watch as _RW
        _rows = _RW.read(root)
        _ats = [float(r["at"]) for r in _rows if isinstance(r.get("at"), (int, float))]
        lines.append(_RW.describe(_RW.assess(_rows, now=max(_ats))) if _ats else "machine: no resource record yet")
    except Exception as e:                                  # noqa: BLE001
        lines.append(f"machine: UNREAD ({e!r})"[:200])
    # F298 / CL-1288: the host clock's offset, its drift and the hours to tolerance every day, paging or not
    try:
        from adaptive_apex.health import host_clock as _HCK
        _rows = _HCK.read(root)
        _ats = [float(r["at"]) for r in _rows if isinstance(r.get("at"), (int, float))]
        lines.append(_HCK.describe(_HCK.assess(_rows, now=max(_ats))) if _ats else "host clock: no offset record yet")
    except Exception as e:                                  # noqa: BLE001
        lines.append(f"host clock: UNREAD ({e!r})"[:200])
    # F246 / CL-1326 (RULED, addendum 1693): a shadow-exit line its reader has left unanswered for
    # AMBER_PERSISTENCE_DAYS is one digest line, aged; never a page, and no new channel
    try:
        from adaptive_apex.health import shadow_exit as _SX
        lines.extend(_SX.digest_lines(root, day))
    except Exception as e:                                  # noqa: BLE001
        lines.append(f"shadow exit: UNREAD ({e!r})"[:200])
    # F295 / CL-1285: how many FIXED rows cite builds the adopted release does not carry, and which
    # built release would carry them; a count every day, never a page (adoption is Hussain's act)
    try:
        from adaptive_apex.governance import fix_adoption as _FA
        lines.extend(_FA.digest_lines(root))
    except Exception as e:                                  # noqa: BLE001
        lines.append(f"fixes in the code the loops run: UNREAD ({e!r})"[:200])
    if candidates is not None:
        p0 = sum(1 for c in candidates if c.tier == P0); p1 = sum(1 for c in candidates if c.tier == P1)
        lines.append(f"open conditions: {p0} P0, {p1} P1")
    lines.extend(_shelf_and_needs_lines(root, day=day, candidates=candidates))
    # the ASK tier's drafts (2026-10-04): what the owner confirmed from his phone and no session has applied
    try:
        from .ask import confirmed_unapplied, asks as _asks, spent_today
        cu = confirmed_unapplied(root)
        if cu:
            lines.append(f"drafts CONFIRMED and awaiting a session: {', '.join(d['draft_id'] for d in cu)}"
                         " (a session applies them by the record's own route)")
        rows = _asks(root)
        n_asks = sum(1 for r in rows if r.get("kind") == "ask" and r.get("day") == data_day)
        if n_asks:
            lines.append(f"asks on {data_day}: {n_asks}, USD {spent_today(rows, data_day):.2f}")
    except Exception:
        pass
    return lines, data_day
