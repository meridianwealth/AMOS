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


def _live_root_default() -> str:
    try:
        from adaptive_apex.governance import live_root as _LR
        return str(_LR.live_root(ROOT))
    except Exception:
        return ROOT

from adaptive_apex.alerts import ask, ask_plants, content, outbox as ob, queue, rules, telegram as tg  # noqa: E402
from adaptive_apex.alerts import inbound  # noqa: E402  F78 / CL-1689

HEARTBEAT_REL = os.path.join("data", "alerts", "heartbeat.json")
OFFSET_REL = os.path.join("data", "alerts", "updates_offset.json")
PIPE_DOWN_S = 30 * 60
PIPE_COMPONENT = (50, "Harness itself")
PLANT_SWEEP_S = 7 * 86400          # the ask tier's plants run weekly (ruling e)
LIVE_PLANT_RESERVE_USD = 1.50      # live plants run only when this much of the day budget remains


def make_worker(root: str, sender, secrets, *, clock=time.time, runner=None) -> ask.AskWorker:
    """The ASK worker: one read-only run at a time on a thread; the reply is
    content-checked, split within Telegram's limit, and carries the 👍/👎
    buttons; each staged draft is its own message with a confirm button."""
    def day_of(t: float) -> str:
        return dt.date.fromtimestamp(t).isoformat()

    def post(res: ask.AskResult) -> None:
        head = f"[{res.ask_id} · {res.model.split('-')[1] if '-' in res.model else res.model} · USD {res.cost_usd:.2f} · {res.turns} turns"
        if res.denials:
            head += f" · {len(res.denials)} refused tool attempt(s) logged"
        if res.cut:
            head += " · CUT at the run's cap"
        head += "]"
        body = res.text or "(no answer text)"
        bad = content.violations(body, secrets) + (content.violations(res.more, secrets) if res.more else [])
        if bad:
            body = "reply withheld by the content rules: " + "; ".join(bad)
        if res.question:
            # ONE closed question, its options as buttons (CLAM: ask only when the record cannot decide)
            qtext = html.escape(res.question["text"])
            opts = res.question.get("options") or []
            buttons = tg.option_buttons(res.ask_id, opts) if opts else None
            sender.send(f"{qtext}\n<i>{html.escape(head)}</i>", silent=True, buttons=buttons)
        else:
            parts = content.split_message(html.escape(body) + "\n<i>" + html.escape(head) + "</i>")
            for i, part in enumerate(parts):
                sender.send(part, silent=True,
                            buttons=tg.ask_buttons(res.ask_id, has_more=bool(res.more and not bad)) if i == len(parts) - 1 else None)
        for d in res.drafts:
            dbody = html.escape(str(d.get("body") or ""))[:3800]
            sender.send(f"<b>{html.escape(d['draft_id'])}</b> [{html.escape(d['draft_kind'])}] — a DRAFT for your confirmation; "
                        f"nothing is written until a session applies it.\n<pre>{dbody}</pre>",
                        silent=True, buttons=tg.draft_buttons([d["draft_id"]]))

    def notify(text: str) -> None:
        sender.send(html.escape(text), silent=True)

    kw = {"runner": runner} if runner is not None else {}
    return ask.AskWorker(root, post=post, notify=notify, clock=clock, day_of=day_of, **kw)


def worker_sender_changed(worker, sender) -> bool:
    """A new token or chat id in the env file means a new sender; the worker is rebuilt."""
    return getattr(worker, "_sender_key", None) != (sender.chat_id, len(sender.token))


def plant_sweep_due(root: str, now: float) -> bool:
    rows = ask.plant_rows(root)
    newest = max((float(r.get("at") or 0) for r in rows), default=0.0)
    return now - newest >= PLANT_SWEEP_S


def run_plant_sweep(root: str, *, now: float, day: str, allow_live: bool) -> dict:
    spent = ask.spent_today(ask.asks(root), day)
    live = allow_live and (ask.DAY_BUDGET_USD - spent) >= LIVE_PLANT_RESERVE_USD
    results = ask_plants.sweep(root, now=now, day=day, live=live)
    rec = ask.read_rung(root)
    current = rec.get("rung", "ASK")
    if rec.get("derived") == "floor":
        # CL-265: a ledger is below its high-water mark, so the ratchet's state is not known; nothing is
        # stepped or written until the owner restores or accepts (then the replay rebuilds it)
        return {"plants": results, "live": live, "rung": current, "rung_changed": False,
                "held": rec.get("reason")}
    # CL-270: the ratchet as ruled, with the plant-only lift; a rebuilt rung is written back
    rung, reason, cause = ask.step_rung(ask.asks(root), ask.plant_rows(root), now=now, current=current,
                                        cause=ask.cause_of(rec))
    if rung != current or rec.get("derived") in ("replay", "initial"):
        ask.write_rung(root, rung, reason if rung != current else rec.get("reason", reason), now=now,
                       cause=cause)
    return {"plants": results, "live": live, "rung": rung, "rung_changed": rung != current}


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
          liveness=None, worker=None, plants: bool = True, allow_live_plants: bool = False,
          page_after_s: float = rules.DAEMON_PAGE_AFTER_S) -> dict:
    rows = ob.read(root)
    states = ob.fold(rows)
    first_run = not rows
    alive = daemon_liveness(root) if liveness is None else liveness
    # F129 / CL-540: a loop the manager brings back is the digest's, never a page
    shown, healed = rules.daemon_persistence(root, alive, now=now, after_s=page_after_s)
    for name, down_s in healed:
        ob.append(root, {"kind": "self_healed", "at": now, "day": day, "key": f"healed:daemon:{name}",
                         "tier": rules.P2, "loop": name, "down_s": round(down_s)})
    # F182 / CL-717: sample the live disk's free space (one system call per
    # volume, at most every 15 min) before the rules read the record
    disk_err = None
    try:
        from adaptive_apex.health import disk_watch as _dw
        _dw.observe(root, now=now)
    except Exception as e:                                  # noqa: BLE001
        disk_err = f"disk free sample failed: {e!r}"[:200]
    # F182 / CL-1467: sample commit, the commit limit and the process count by image
    # (at most every 15 min), before the rules read the record
    try:
        from adaptive_apex.health import resource_watch as _rw
        _rw.observe(root, now=now)
    except Exception as e:                                  # noqa: BLE001
        disk_err = ((disk_err + "; ") if disk_err else "") + f"machine resource sample failed: {e!r}"[:200]
    # F298 / CL-1288: measure the host clock's offset against NTP (at most hourly), before the rules read it
    try:
        from adaptive_apex.health import host_clock as _hck
        _hck.observe(root, now=now)
    except Exception as e:                                  # noqa: BLE001
        disk_err = ((disk_err + "; ") if disk_err else "") + f"host clock sample failed: {e!r}"[:200]
    # F238 / CL-1222: compare the vault's governing text in both copies (at most every
    # 15 min) and write the record the governing_copies rule reads
    gov_err = None
    try:
        from adaptive_apex.governance import governing_copies as _gc
        _gc.observe(root, now=now)
    except Exception as e:                                  # noqa: BLE001
        gov_err = f"governing copies observe failed: {e!r}"[:200]
    # F285 / CL-1226: the poll's reach too — an incident whose source was not read stays open
    got_reach: list = []
    cands, diags = rules.evaluate(root, now=now, day=day, daemon_alive=shown, reach_out=got_reach)
    reach = got_reach[0] if got_reach else None
    if disk_err:
        diags.append(disk_err)
    if gov_err:
        diags.append(gov_err)
    # F46 (CL-146): a last-known-good copy of each SOUND vault register, so the
    # rows written since the vault's last commit have a second source when an
    # editor re-renders it (a git checkout loses them). A damaged register is
    # never copied. A failure is a diagnostic of this cycle, never fatal to it.
    try:
        from adaptive_apex.governance import register_shape as _rs
        snap = _rs.snapshot(root, stamp=time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(now)))
    except Exception as e:
        snap = {"error": repr(e)[:200]}
        diags.append(f"register snapshot failed: {e!r}")
    by_key = {c.key: c for c in cands}
    decs = queue.plan(cands, states, now=now, hour=hour, day=day, first_run=first_run, unobserved=reach)

    def render(d: queue.Decision) -> str:
        if d.kind == "resolved":
            return content.render_resolved(key=d.key, tier=d.tier, data_day=day)
        # CL-491: the decision's own candidate first — a baseline release
        # carries the line saying how long the condition has stood.
        c = d.candidate if d.candidate is not None else by_key[d.key]
        return content.render_plain(c, data_day=day, count=d.count, escalated=(d.kind == "escalate"))

    results = queue.dispatch(decs, root=root, sender=sender, render=render, now=now, day=day, sleep=sleep,
                             content_check=lambda t: content.violations(t, secrets), configured=configured,
                             buttons=lambda d: tg.buttons_for(d.key, d.tier))
    summary = {"candidates": len(cands), "decisions": {k: sum(1 for d in decs if d.kind == k)
                                                       for k in sorted({d.kind for d in decs})},
               "sent": sum(1 for r in results if r["ok"]), "failed": sum(1 for r in results if not r["ok"]),
               "diagnostics": len(diags), "digest": None, "commands": 0, "pipe_red": False,
               "register_snapshot": snap}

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

    # F168 / CL-683 (R-CL683-1, ledger note under addendum 1251): on a Monday the headline's counts for the ISO
    # week just ended are appended ONCE to the weekly trading record, which the dispatcher reads the constraint
    # and the floor from (`governance/trading_constraint`). Any day but Monday it is a no-op; a failure is named
    # in the summary and never holds a send
    from adaptive_apex.governance import trading_constraint
    try:
        rec = trading_constraint.record_week(root, day=day)
        summary["trading_record"] = rec["week"] if rec else "unchanged"
    except Exception as exc:                                # noqa: BLE001 - named, never silent
        summary["trading_record"] = f"UNREAD ({type(exc).__name__}: {str(exc)[:80]})"

    # the activity section (F129, R-CL514-1): the digest's second message, because the
    # digest alone already reaches most of Telegram's limit and a cut would lose its tail.
    # Its own row, so a failed section retries without re-sending the digest.
    if hour >= queue.DIGEST_HOUR and not ob.activity_sent(ob.read(root), day):
        from adaptive_apex.alerts import activity
        act_lines, act_day = activity.section(root, day=day)
        # F168 / CL-685 (R-CL685-1, ledger note under addendum 1250): on a Monday the
        # activity message OPENS with the weekly trading headline, five counts for the
        # ISO week just ended; on any other day `head_lines` is empty
        from adaptive_apex.reporting import trading_headline
        text = content.render_activity(trading_headline.head_lines(root, day=day)
                                       + [ln.text for ln in act_lines], data_day=act_day)
        base = {"at": now, "day": day, "key": f"digest:{day}:activity", "tier": rules.P2, "data_day": act_day}
        bad = content.violations(text, secrets)
        if bad:
            ob.append(root, {**base, "kind": "failed", "result": "content refused: " + "; ".join(bad)})
            summary["activity"] = "refused"
        elif not configured:
            if not any(r.get("key") == base["key"] and r.get("kind") == "unconfigured" for r in ob.read(root)):
                ob.append(root, {**base, "kind": "unconfigured"})
            summary["activity"] = "unconfigured"
        else:
            if summary["sent"] or summary["digest"] == "sent":
                sleep(queue.RATE_GAP_S)
            res = sender.send(text, silent=True)
            if res.get("ok"):
                ob.append(root, {**base, "kind": "activity", "message_id": res.get("message_id")})
                summary["activity"] = "sent"
            else:
                ob.append(root, {**base, "kind": "failed", "result": str(res.get("error") or "send failed")[:200]})
                summary["activity"] = "failed"

    # F285 / CL-1224 (R-CL1224-1, PROVISIONAL): the standing-incidents list, the day's third silent
    # message, its own row so a failure retries alone. Every unresolved P1 by family and by key, with
    # its original age; the P1 send policy is unchanged (addendum 550)
    if hour >= queue.DIGEST_HOUR and not ob.standing_sent(ob.read(root), day):
        st_lines = rules.standing_lines(ob.fold(ob.read(root)), now=now, unobserved=reach)
        if st_lines:
            text = content.render_standing(st_lines, data_day=day)
            base = {"at": now, "day": day, "key": f"digest:{day}:standing", "tier": rules.P2}
            bad = content.violations(text, secrets)
            if bad:
                ob.append(root, {**base, "kind": "failed", "result": "content refused: " + "; ".join(bad)})
                summary["standing"] = "refused"
            elif not configured:
                if not any(r.get("key") == base["key"] and r.get("kind") == "unconfigured" for r in ob.read(root)):
                    ob.append(root, {**base, "kind": "unconfigured"})
                summary["standing"] = "unconfigured"
            else:
                if summary["sent"] or summary["digest"] == "sent" or summary.get("activity") == "sent":
                    sleep(queue.RATE_GAP_S)
                res = sender.send(text, silent=True)
                if res.get("ok"):
                    ob.append(root, {**base, "kind": "standing", "message_id": res.get("message_id"),
                                     "lines": len(st_lines)})
                    summary["standing"] = "sent"
                else:
                    ob.append(root, {**base, "kind": "failed", "result": str(res.get("error") or "send failed")[:200]})
                    summary["standing"] = "failed"

    # a rulings sitting left mid-answer for thirty minutes is abandoned: closed, one line to him (the batch is the
    # ratified K and no longer ratchets — ruling 2, addendum 665)
    try:
        from adaptive_apex.alerts import rulings as RL
        s_open = RL.sitting(root)
        if configured and s_open and RL.abandoned(s_open, now=now):
            ended = RL.end_sitting(root, now=now, reason="abandoned")
            b = RL.next_batch(root)
            sender.send(html.escape(f"the rulings sitting was left mid-answer for 30 minutes and is closed "
                                    f"({len(ended.get('done') or [])} decided); next batch {b}. /rulings resumes."), silent=True)
            summary["sitting_abandoned"] = True
    except Exception:
        pass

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
            if inbound.is_foreign(u, sender.chat_id):
                # F78 / CL-1689: a message from any other chat is dropped by design, but never
                # silently: a `foreign` row (chat type, hashed ref; no text) the alert rule reads
                inbound.append(root, inbound.foreign_row(u, now=now, day=day))
                summary["foreign"] = summary.get("foreign", 0) + 1
                if hasattr(sender, "ignored_chats"):
                    sender.ignored_chats += 1
                continue
            reply = tg.handle(u, root=root, now=now, day=day, chat_id=sender.chat_id, daemon_alive=alive,
                              states=states, heartbeat_age_s=hb_age)
            if reply is None:
                continue
            for row in reply.outbox_rows:
                ob.append(root, row)
            for row in reply.ask_rows:                     # the ASK tier's acts: a rating, a confirm
                if row.get("kind") == "rating":
                    ask.rate(root, str(row.get("ask_id")), bool(row.get("up")), now=now, day=day)
                elif row.get("kind") == "confirm":
                    if ask.confirm_draft(root, str(row.get("draft_id")), now=now, day=day) is None:
                        reply.text = f"no draft {row.get('draft_id')} on the record"
            if reply.callback_id:
                sender.answer_callback(reply.callback_id, "recorded")
            if reply.ask_text is not None:                 # free text -> one read-only run on the worker
                if worker is None:
                    sender.send(html.escape("the ask tier is not available in this cycle"), silent=True)
                else:
                    sender.send(html.escape(worker.submit(reply.ask_text, resume=reply.ask_resume,
                                                          resume_ask_id=reply.ask_resume_id)), silent=True)
                summary["asks"] = summary.get("asks", 0) + 1
                continue
            text = reply.text if reply.html else html.escape(reply.text)
            bad = content.violations(text, secrets)
            sender.send(text if not bad else "reply withheld: " + "; ".join(bad), silent=True,
                        buttons=reply.buttons if not bad else None)
            summary["commands"] += 1
        if newest != off:
            _atomic_json(off_path, {"offset": newest})
        # F78 / CL-1689: can the configured chat deliver free text at all? Telegram never
        # delivers what privacy mode withholds, so nothing above can count it: ask the API
        # (getMe, getChat) at most every inbound.PROBE_EVERY_S; a failure is named, never fatal
        if hasattr(sender, "me") and hasattr(sender, "chat"):
            try:
                if inbound.probe_due(inbound.read(root), now=now):
                    row = inbound.append(root, inbound.probe(sender, now=now, day=day))
                    summary["inbound_reach"] = row.get("free_text_reachable")
            except Exception as e:                           # noqa: BLE001
                summary["inbound_reach"] = f"probe failed: {type(e).__name__}"

    # dead pipe: thirty minutes of refusals files a RED receipt, once a day
    rows = ob.read(root)
    ff = ob.first_failure_since_ok(rows)
    if configured and ff is not None and now - ff >= PIPE_DOWN_S and not ob.rows_of_kind(rows, "pipe_red", day):
        _pipe_receipt(root, day=day, down_min=(now - ff) / 60)
        ob.append(root, {"kind": "pipe_red", "at": now, "day": day, "key": "pipe", "tier": rules.P0,
                         "down_since": ff})
        summary["pipe_red"] = True

    # the ASK tier's weekly plant sweep and ratchet (ruling e); never inside quiet hours' first poll race
    if plants and configured and plant_sweep_due(root, now):
        try:
            summary["plant_sweep"] = run_plant_sweep(root, now=now, day=day, allow_live=allow_live_plants)
        except Exception as e:                           # a sweep that crashes is a GREEN on the record
            ask.record_plant(root, "sweep", "GREEN", f"sweep crashed: {type(e).__name__}", now=now, day=day)
            summary["plant_sweep"] = {"error": type(e).__name__}

    ask_rows = ask.asks(root)
    try:
        inb = inbound.summary(inbound.read(root), now=now, day=day)
    except Exception:                                        # noqa: BLE001
        inb = {"foreign_updates_today": None, "free_text_reachable": None}
    _atomic_json(os.path.join(root, HEARTBEAT_REL), {
        **inb,
        "last_cycle_epoch": now, "day": day, "configured": configured,
        "candidates": summary["candidates"], "sent": summary["sent"], "failed": summary["failed"],
        "diagnostics": summary["diagnostics"], "last_ok_send_at": ob.last_ok_send_at(rows),
        "ask_rung": ask.read_rung(root).get("rung"),
        "asks_today": sum(1 for r in ask_rows if r.get("kind") == "ask" and r.get("day") == day),
        "ask_spent_today_usd": round(ask.spent_today(ask_rows, day), 2)})
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--continuous", action="store_true")
    ap.add_argument("--interval-seconds", type=int, default=60)
    # CL-244 (addendum 717/783): the alerts loop reads RECORDS — the live
    # stores, `.env`, the ledger's newest RULINGS line — so its root is the
    # LIVE tree, named by the release's stamp when this script runs from a
    # frozen release beside the repo; in the working tree the two coincide.
    ap.add_argument("--root", default=_live_root_default())
    ap.add_argument("--no-poll", action="store_true", help="do not long-poll Telegram for commands")
    ap.add_argument("--poll-timeout", type=int, default=20)
    args = ap.parse_args(argv)
    root = args.root
    worker = None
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
        if configured and (worker is None or worker_sender_changed(worker, sender)):
            worker = make_worker(root, sender, secrets)
            worker._sender_key = (sender.chat_id, len(sender.token))
        try:
            s = cycle(root, now=now, day=day, hour=hour, sender=sender, configured=configured,
                      sleep=time.sleep, secrets=secrets, poll=not args.no_poll,
                      poll_timeout_s=args.poll_timeout, worker=worker,
                      allow_live_plants=True)   # CL-593: the daemon is the one caller that opts in
            if s["sent"] or s["failed"] or s["digest"] in ("sent", "failed") or s["commands"] or s["pipe_red"] \
                    or s.get("asks") or s.get("plant_sweep") or s.get("foreign") or "inbound_reach" in s:
                print(local.isoformat(timespec="seconds"), json.dumps(s, sort_keys=True), flush=True)
        except Exception:
            tb = traceback.format_exc(limit=3)
            print(local.isoformat(timespec="seconds"), "cycle error:", content.scrub(tb, secrets)[-600:], flush=True)
        if not args.continuous:
            return 0
        time.sleep(max(1, args.interval_seconds))


if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("alerts", __file__)
    # F20 / CL-1339: record what this process runs, for the nightly's runtime reach check. Armed
    # here and never in main(), so a test driving main() never claims this root; fail-open.
    try:
        from adaptive_apex.health.runtime_reach import arm_process
        arm_process("alerts")
    except Exception:
        pass
    sys.exit(main())
