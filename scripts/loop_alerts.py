r"""The ALERTS loop — the estate's notifier daemon (CL-89 component 7; addendum 536).

    py -3.14 scripts/loop_alerts.py --once [--no-poll]
    py -3.14 scripts/loop_alerts.py --continuous --interval-seconds 60   # under daemon_manager

Each poll, at the edge, reads the clock ONCE and then: folds the outbox; measures
daemon liveness from the manager's own pid files; evaluates the rules; plans;
dispatches through Telegram (one message a second, retry_after honoured); sends
the day's digest once the digest hour has passed; long-polls Telegram for the
read-only commands and answers them; files a RED receipt on the harness ledger if
the pipe has been down thirty minutes; writes its heartbeat.

Unconfigured (no TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID in `.env`): every decision
is still RECORDED in the outbox (one `unconfigured` row per key per day) and
nothing is sent — the record exists before the channel does. The names of the
two keys are the only thing ever printed about them.

Under `scripts/daemon_manager.py` the elevated ensure restarts this loop when its
import closure changes; the watcher reads `data/alerts/heartbeat.json` and raises
WATCH.alerts_notifier when it is thirty minutes old, and WATCH.alerts_digest when
no digest has gone out by 09:00 — the dead-man's switch (a night on which nothing
ran must not look like a quiet night, CL-64).

The heartbeat carries no pid and no stamp of its own beyond the cycle epoch
(a heartbeat that names a pid invites a page to assert it).
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import sys
import time
import traceback
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.alerts import content, outbox as ob, queue, rules, telegram as tg  # noqa: E402

HEARTBEAT_REL = os.path.join("data", "alerts", "heartbeat.json")
OFFSET_REL = os.path.join("data", "alerts", "updates_offset.json")
PIPE_DOWN_S = 30 * 60
PIPE_COMPONENT = (50, "Harness itself")


def daemon_liveness(root: str):
    """Alive / down per managed loop, from the manager's own pid records.
    This loop's own name is excluded: its liveness is its heartbeat."""
    try:
        import scripts.daemon_manager as dm
    except Exception:
        return None
    out = {}
    for name in dm.LOOPS:
        if name == "alerts":
            continue
        rec = dm._read_pid(name)
        out[name] = bool(rec) and dm._alive(rec)
    return out


def _atomic_json(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, sort_keys=True)
    os.replace(tmp, path)


def _read_json(path: str):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _pipe_receipt(root: str, *, day: str, down_min: float) -> None:
    from adaptive_apex.health.ledger import CheckReceipt, HarnessLedger
    no, label = PIPE_COMPONENT
    HarnessLedger(os.path.join(root, "data", "health")).append(CheckReceipt(
        run_on=day, checker="ALIVE", component_no=no, component_label=label,
        question_id="WATCH.alerts_pipe", outcome="RED", seed=None,
        inputs_note="data/alerts/outbox.jsonl",
        detail=f"the Telegram pipe has refused every send for {down_min:.0f} min — alerts are being "
               "RECORDED and not DELIVERED (the outbox's failed rows say why)"))


def cycle(root: str, *, now: float, day: str, hour: int, sender, configured: bool,
          sleep, secrets, poll: bool = True, poll_timeout_s: int = 20,
          liveness=None) -> dict:
    rows = ob.read(root)
    states = ob.fold(rows)
    first_run = not rows
    alive = daemon_liveness(root) if liveness is None else liveness
    cands, diags = rules.evaluate(root, now=now, day=day, daemon_alive=alive)
    by_key = {c.key: c for c in cands}
    decs = queue.plan(cands, states, now=now, hour=hour, day=day, first_run=first_run)

    def render(d: queue.Decision) -> str:
        if d.kind == "resolved":
            return content.render_resolved(key=d.key, tier=d.tier, data_day=day)
        c = by_key[d.key]
        return content.render_alert(tier=c.tier, title=c.title, lines=c.lines, source=c.source,
                                    key=c.key, data_day=day, count=d.count, escalated=(d.kind == "escalate"))

    results = queue.dispatch(decs, root=root, sender=sender, render=render, now=now, day=day, sleep=sleep,
                             content_check=lambda t: content.violations(t, secrets), configured=configured,
                             buttons=lambda d: tg.buttons_for(d.key, d.tier))
    summary = {"candidates": len(cands), "decisions": {k: sum(1 for d in decs if d.kind == k)
                                                       for k in sorted({d.kind for d in decs})},
               "sent": sum(1 for r in results if r["ok"]), "failed": sum(1 for r in results if not r["ok"]),
               "diagnostics": len(diags), "digest": None, "commands": 0, "pipe_red": False}

    # the digest, once a day after the digest hour
    rows = ob.read(root)
    if hour >= queue.DIGEST_HOUR and not ob.digest_sent(rows, day):
        lines, data_day = rules.digest(root, day=day, daemon_alive=alive, candidates=cands)
        text = content.render_digest(lines, data_day=data_day)
        base = {"at": now, "day": day, "key": f"digest:{day}", "tier": rules.P2, "data_day": data_day}
        bad = content.violations(text, secrets)
        if bad:
            ob.append(root, {**base, "kind": "failed", "result": "content refused: " + "; ".join(bad)})
            summary["digest"] = "refused"
        elif not configured:
            if not any(r.get("key") == base["key"] and r.get("kind") == "unconfigured" for r in rows):
                ob.append(root, {**base, "kind": "unconfigured"})
            summary["digest"] = "unconfigured"
        else:
            if summary["sent"]:
                sleep(queue.RATE_GAP_S)
            res = sender.send(text, silent=True)
            if res.get("ok"):
                ob.append(root, {**base, "kind": "digest", "message_id": res.get("message_id")})
                summary["digest"] = "sent"
            else:
                ob.append(root, {**base, "kind": "failed", "result": str(res.get("error") or "send failed")[:200]})
                summary["digest"] = "failed"

    # read-only commands
    if configured and poll:
        off_path = os.path.join(root, OFFSET_REL)
        off = (_read_json(off_path) or {}).get("offset")
        res = sender.updates(offset=off, timeout_s=poll_timeout_s)
        hb = _read_json(os.path.join(root, HEARTBEAT_REL)) or {}
        hb_age = (now - float(hb["last_cycle_epoch"])) if hb.get("last_cycle_epoch") else None
        states = ob.fold(ob.read(root))
        newest = off
        for u in (res.get("result") or []) if res.get("ok") else []:
            uid = u.get("update_id")
            if uid is not None:
                newest = max(newest or 0, int(uid) + 1)
            reply = tg.handle(u, root=root, now=now, day=day, chat_id=sender.chat_id, daemon_alive=alive,
                              states=states, heartbeat_age_s=hb_age)
            if reply is None:
                continue
            for row in reply.outbox_rows:
                ob.append(root, row)
            if reply.callback_id:
                sender.answer_callback(reply.callback_id, "recorded")
            text = reply.text if reply.html else html.escape(reply.text)
            bad = content.violations(text, secrets)
            sender.send(text if not bad else "reply withheld: " + "; ".join(bad), silent=True)
            summary["commands"] += 1
        if newest != off:
            _atomic_json(off_path, {"offset": newest})

    # dead pipe: thirty minutes of refusals files a RED receipt, once a day
    rows = ob.read(root)
    ff = ob.first_failure_since_ok(rows)
    if configured and ff is not None and now - ff >= PIPE_DOWN_S and not ob.rows_of_kind(rows, "pipe_red", day):
        _pipe_receipt(root, day=day, down_min=(now - ff) / 60)
        ob.append(root, {"kind": "pipe_red", "at": now, "day": day, "key": "pipe", "tier": rules.P0,
                         "down_since": ff})
        summary["pipe_red"] = True

    _atomic_json(os.path.join(root, HEARTBEAT_REL), {
        "last_cycle_epoch": now, "day": day, "configured": configured,
        "candidates": summary["candidates"], "sent": summary["sent"], "failed": summary["failed"],
        "diagnostics": summary["diagnostics"], "last_ok_send_at": ob.last_ok_send_at(rows)})
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--continuous", action="store_true")
    ap.add_argument("--interval-seconds", type=int, default=60)
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--no-poll", action="store_true", help="do not long-poll Telegram for commands")
    ap.add_argument("--poll-timeout", type=int, default=20)
    args = ap.parse_args(argv)
    root = args.root
    while True:
        now = time.time()                               # the one clock read per poll
        local = dt.datetime.fromtimestamp(now)
        day, hour = local.date().isoformat(), local.hour
        try:
            sender = tg.Telegram.from_env(root=root)
            configured = True
        except tg.NotConfigured as e:
            sender, configured = None, False
            if not ob.rows_of_kind(ob.read(root), "unconfigured", day):
                print(f"{local.isoformat(timespec='seconds')} unconfigured: {e}", flush=True)
        secrets = content.secret_values(root)
        try:
            s = cycle(root, now=now, day=day, hour=hour, sender=sender, configured=configured,
                      sleep=time.sleep, secrets=secrets, poll=not args.no_poll,
                      poll_timeout_s=args.poll_timeout)
            if s["sent"] or s["failed"] or s["digest"] in ("sent", "failed") or s["commands"] or s["pipe_red"]:
                print(local.isoformat(timespec="seconds"), json.dumps(s, sort_keys=True), flush=True)
        except Exception:
            tb = traceback.format_exc(limit=3)
            print(local.isoformat(timespec="seconds"), "cycle error:", content.scrub(tb, secrets)[-600:], flush=True)
        if not args.continuous:
            return 0
        time.sleep(max(1, args.interval_seconds))


if __name__ == "__main__":
    sys.exit(main())
