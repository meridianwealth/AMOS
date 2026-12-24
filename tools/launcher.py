r"""The hands-off launcher's edge (F252 / CL-935, R-CL935-1 ruled ee2fc766): read the world, plan, and with --run act.

    py -3.14 tools/launcher.py                 # read-only: every bound session's LAUNCH or SKIP, with its reason
    py -3.14 tools/launcher.py --run           # act: hand if owed, claude stop <id>, claude --bg -n <name> "/build-method"

The planner is `adaptive_apex/governance/launcher.py`; read its docstring for what launches and why. This edge
reads the clock ONCE (S8) and the live stores; `--run` writes `data/governance/launches.jsonl` (one row per
launch, failed start, or new skip reason) and nothing else of its own.

NOT WIRED: no scheduled task runs this. Wiring the tick, and moving the sessions to background sessions, are
Hussain's typed acts (R-CL935-1). Until the move, every live agent is interactive and nothing is launched.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import launcher as L             # noqa: E402
from adaptive_apex.governance import session_state as SS       # noqa: E402

NEXT = "YOUR NEXT CLUSTER: "


def _run(argv, cwd=None, timeout=120):
    p = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=timeout, shell=False)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def _trees(live):
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import session_binding as SB
    out = {}
    for s, b in SB.bindings(AS._rows(AS.ledger_path()), live).items():
        if b is not None and b.tree and b.source in ("handed", "bound") and os.path.isdir(b.tree) \
                and not SB.is_shared_tree(b.tree):
            out[s] = b.tree
    return out


def _hand(session, live):
    """The dispatcher's word on `session`: handed (start text), pick (free, with a pick), or none."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import close_queue as CQ
    from adaptive_apex.governance import dispatcher as D
    jobs = CQ.fold(CQ.read(CQ.record_path(live)))
    for line in D.start_lines(AS._rows(AS.ledger_path()), session, D.read_rows(D.batch_path(live)), jobs=jobs,
                              open_rows=D.open_rows_now()):
        if line.startswith(NEXT):
            return L.Hand("handed", line[len(NEXT):].split(",", 1)[0].strip(), line)
    sys.path.insert(0, str(REPO / "tools"))
    import dispatch as DT                                       # the tool's own readers, one route
    r = D.read_world(session, live=live, notes=DT._notes(live), provisional=DT._provisional(live),
                     noted=DT._noted())
    if r.free and r.batch is not None and r.pick.cluster:
        return L.Hand("pick", r.pick.cluster, r.pick.why)
    if not r.free:                                              # F252 (A11, 2026-12-23): a hand not dispatched
        held = L.held_hand(_busy(session, live))
        if held.kind == "handed":
            return held
    return L.Hand("none", "", r.free_why if not r.free else r.pick.why)


def _busy(session, live):
    """`assignments.busy_hands` for `session`: its OPEN hands still its work (a queued close's hand left out)."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import close_queue as CQ
    from adaptive_apex.governance import dispatcher as D
    jobs = CQ.fold(CQ.read(CQ.record_path(live)))
    try:
        open_of = D.live_open_of()
    except Exception:                                           # noqa: BLE001 - the runner's snapshot, as before
        open_of = None
    return AS.busy_hands(session, jobs=jobs, open_of=open_of)


def act_start(d, *, live, now, run=None, record=None, out=None) -> str:
    """Addendum 1975 (RULED, "yes"): START a vanished builder holding a hand (`launcher.revive`): `claude --bg -n
    <name> /build-method` in its bound tree, no stop (there is no agent), one row of the launch record counted
    against the same caps. Its hand was already its own, so nothing is handed and nothing is given back."""
    run = run or _run
    record = record or L.record
    rc, words = run(d.start_argv(), cwd=d.tree)
    verb = L.STARTED if rc == 0 else L.FAILED
    new_id = L.new_job_id(words) if rc == 0 else ""
    record(live, L.row_for(d, verb=verb, now=now, new_id=new_id, words=words))
    if out is not None:                     # F252 / CL-1679: what the one agent_missing notice says
        out.update(verb=verb, new_id=new_id, at=L.iso(now), reason="" if rc == 0 else words[-200:])
    print(f"  {verb.upper()} (revive): {d.session} in {d.tree}" + ("" if rc == 0 else f"; {words[-200:]}"))
    return verb


def flag_missing(session, *, live, now, agents, states, notices, tree, post: bool, busy=None, poster=None,
                 revived=None):
    """F252 (A11, 2026-12-23): a builder holding a hand with NO live agent is flagged once to amos-assistant
    (`launcher.missing_agent_due`). F252 / CL-1679: sent AFTER the pass's revive, whose outcome (`revived`) the
    notice states. Read-only (`post` False) prints what it would send."""
    if any(a.get("name") == session for a in agents):
        return None
    due = L.missing_agent_due(session, now=now, agents=agents, states=states,
                              busy=busy if busy is not None else _busy(session, live), notices=notices, tree=tree,
                              revived=revived)
    if due is None:
        return None
    text, ref = due
    if not post:
        print(f"  would FLAG to {SS.ASSISTANT}: {text[:160]}")
        return None
    row = (poster or SS.post_notice)(live, to=SS.ASSISTANT, frm=L.LAUNCHER, kind=L.MISSING_KIND, text=text,
                                     on=L.iso(now)[:10], at=L.iso(now), ref=ref)
    print(f"  FLAGGED to {SS.ASSISTANT} ({row.get('id')}): {text[:160]}")
    return row


def _dispatch(session, live, on):
    sys.path.insert(0, str(REPO / "tools"))
    import dispatch as DT
    from adaptive_apex.governance import dispatcher as D
    with D.hand_lock(live):
        r = D.read_world(session, live=live, notes=DT._notes(live), provisional=DT._provisional(live),
                         noted=DT._noted())
        return D.dispatch(session, by=L.LAUNCHER, on=on, main=live, live=live, line=DT._line(live), reading=r)


def _release(cluster, *, by, on, why, root=None):
    from adaptive_apex.governance import assignments as AS
    return AS.release(cluster, by=by, on=on, why=why, root=root)


def _live_agents():
    rc, out = _run(["claude", "agents", "--json"])
    if rc != 0:
        raise RuntimeError(f"claude agents --json exit {rc}: {out[-200:]}")
    return L.json_agents(out)


def _wait_gone(d, agents, sleep):
    """F252, 2026-12-23: the stopped job's exit CONFIRMED before the start. [] when nothing that keeps the launch
    from starting is listed; else what is still listed after `STOP_POLLS` reads (an unreadable list counts as still
    listed: nothing is started on a reading we do not have)."""
    left = ["(not yet read)"]
    for i in range(L.STOP_POLLS):
        try:
            left = L.still_listed(agents(), d)
        except Exception as exc:                                # noqa: BLE001 - unread is not gone
            left = [f"the agents list unread: {exc}"[:200]]
        if not left:
            return []
        if i + 1 < L.STOP_POLLS:
            sleep(L.STOP_POLL_S)
    return left


def act(d, *, live, now, run=None, dispatch=None, release=None, record=None, agents=None, sleep=None) -> str:
    """One LAUNCH decision acted on: the hand if owed, `claude stop <job id>`, `claude --bg -n <name>
    "/build-method"`, one row of the launch record. Returns the verb recorded.

    F252, 2026-12-23 (session A15): a launch that FAILS gives back a hand it made itself (a `pick`), through
    `assignments.release` (CL-756: ends the hand without claiming a finish), so the session is not left holding a
    cluster it never started and the one-hand rule does not refuse its next hand (F330 stayed with A11 after the
    14:25Z failure). A `handed` hand was the dispatcher's before this launch and is kept. The release is recorded
    on the row (`hand_released`); a refused release is named there too, never swallowed.

    F252, 2026-12-23 ~18:50Z (session A15; amos-assistant: "stopped cb940102" at 17:55Z, alive and idle at 18:40Z,
    two A12s in wt-A12): the stop is CONFIRMED before the start (`_wait_gone`): the live agents are read up to
    `launcher.STOP_POLLS` times, and while the stopped job or any live agent bearing the session's name is listed,
    or the list cannot be read, nothing is started and the launch is FAILED (its pick given back, as above)."""
    run = run or _run
    agents = agents or _live_agents
    sleep = sleep or time.sleep
    dispatch = dispatch or _dispatch
    release = release or _release
    record = record or L.record
    on = L.iso(now)[:10]
    made = False
    try:
        if d.hand.kind == "pick":
            for line in dispatch(d.session, live, on)["done"]:
                print(f"  {line}")
            made = True
    except Exception as exc:                                    # noqa: BLE001 - a refused hand launches nothing
        record(live, L.row_for(d, verb=L.SKIPPED, now=now, words=f"hand refused: {exc}"))
        print(f"  hand refused, nothing launched: {exc}")
        return L.SKIPPED
    rc, words = run(d.stop_argv())
    if rc == 0:
        left = _wait_gone(d, agents, sleep)
        if left:
            rc, words = 1, words + (f"\nNOT STARTED: {d.session} still listed by claude agents after the stop "
                                    f"({', '.join(left)}; {L.STOP_POLLS} reads {L.STOP_POLL_S:g} s apart): a second "
                                    f"session in one tree is refused (CL-1553), so nothing was started")
    if rc == 0:
        rc, w2 = run(d.start_argv(), cwd=d.tree)
        words += "\n" + w2
    verb = L.STARTED if rc == 0 else L.FAILED
    row = L.row_for(d, verb=verb, now=now, new_id=L.new_job_id(words) if rc == 0 else "", words=words)
    if verb == L.FAILED and made:
        try:
            release(d.hand.cluster, by=L.LAUNCHER, on=on,
                    why=f"launch failed, the launcher gives back the hand it made at {L.iso(now)} (F252): "
                        f"{words.strip()[-160:]}")
            row["hand_released"] = True
        except Exception as exc:                                # noqa: BLE001 - named on the row, never swallowed
            row["hand_released"] = False
            row["release_refused"] = str(exc)[-300:]
    record(live, row)
    print(f"  {verb.upper()}: old id {d.agent_id} (claude attach {d.agent_id} resumes it)"
          + ("" if rc == 0 else f"; HELD for the morning: {words[-200:]}")
          + (f"; hand {d.hand.cluster} given back" if row.get("hand_released") else "")
          + (f"; hand NOT given back: {row['release_refused']}" if "release_refused" in row else ""))
    return verb


def nudge(session, *, live, now, agents, states, notices, tree, post: bool, poster=None):
    """F252, 2026-12-23 (Hussain: *"the dispatcher should be doing it when it checks for sessions ready to clear. 10
    mins per nudge is okay"*): in the same pass, a session `launcher.nudge_due` names is sent one `nudge` notice
    through `session_state.post_notice`, which its `notice_wait` hook delivers and which wakes it. Read-only
    (`post` False) prints what it would send. Returns the posted row, or None."""
    due = L.nudge_due(session, now=now, agents=agents, states=states, notices=notices, tree=tree)
    if due is None:
        return None
    text, ref = due
    if not post:
        print(f"  would NUDGE {session}: {text[:140]}")
        return None
    row = (poster or SS.post_notice)(live, to=session, frm=L.LAUNCHER, kind=L.NUDGE_KIND, text=text,
                                     on=L.iso(now)[:10], at=L.iso(now), ref=ref)
    print(f"  NUDGED {session} ({row.get('id')}): {text[:140]}")
    return row


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true", help="act on the plan (default: print it only)")
    a = ap.parse_args(argv)
    from adaptive_apex.governance import live_root as LR
    live = Path(LR.live_root(REPO))
    now = time.time()                                           # the one clock reading (S8)
    rc, out = _run(["claude", "agents", "--json"])
    if rc != 0:
        print(f"COULD NOT READ the live agents (claude agents --json exit {rc}): {out[-300:]}")
        return 1
    agents = L.json_agents(out)
    trees = _trees(live)
    states = SS._rows(SS.states_path(live))
    launches = L.read_launches(live)
    pending = {s: len(SS.pending(live, s)) for s in trees}
    notices = SS._rows(SS.notices_path(live))
    probe = {s: L.Hand("handed", "(probe)") for s in trees}    # the hand is read only where all else holds
    first = L.plan(sorted(trees), now=now, agents=agents, states=states, launches=launches, pending=pending,
                   trees=trees, hands=probe)
    acted = 0
    for d in first:
        if d.launch:
            d = L.decide(d.session, now=now, agents=agents, states=states, launches=launches,
                         pending=pending.get(d.session, 0), tree=trees[d.session], hand=_hand(d.session, live))
        print(f"{d.session}: {'LAUNCH' if d.launch else 'skip'} - {d.reason}")
        if not d.launch:
            nudge(d.session, live=live, now=now, agents=agents, states=states, notices=notices,
                  tree=trees.get(d.session, ""), post=a.run)
            if d.reason == L.NO_AGENT:
                busy = _busy(d.session, live)
                r = L.revive(d.session, now=now, agents=agents, states=states, launches=launches, busy=busy,
                             tree=trees.get(d.session, ""))
                print(f"  revive: {'START' if r.launch else 'no'} - {r.reason}")
                # F252 / CL-1679: the revive is decided (and acted) FIRST, so the one notice says what happened
                got = {"verb": None, "reason": r.reason}
                if r.launch and not a.run:
                    got["reason"] = "a read-only pass would revive it"
                if r.launch and a.run:
                    act_start(r, live=live, now=now, out=got)
                    acted += 1
                flag_missing(d.session, live=live, now=now, agents=agents, states=states, notices=notices,
                             tree=trees.get(d.session, ""), post=a.run, busy=busy, revived=got)
                if r.launch and a.run:
                    continue
        if not a.run:
            continue
        if not d.launch:
            if L.skip_worth_recording(d, launches):
                L.record(live, L.row_for(d, verb=L.SKIPPED, now=now))
            continue
        if act(d, live=live, now=now) != L.SKIPPED:
            acted += 1
    if not a.run:
        print("read-only: nothing stopped, started or recorded (--run acts)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
