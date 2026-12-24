"""F78 / CL-1689: what the phone bot RECEIVES and DROPS, and whether the configured
chat can deliver free text to it at all.

THE GAP (research/R-CL1689-inbound-drops.md). The ask tier is built on FREE TEXT from
the configured chat (`telegram.handle`: "free text is an investigation"). Two ways
that text never reaches it, both silent before this module:

  1. AN UPDATE FROM ANOTHER CHAT. `handle` returns None for it (the bot answers one
     chat, by design), and the poll loop `continue`d with no count, so a message the
     owner sent from his private chat to the bot was consumed and left no trace.
     `telegram.py`'s own docstring said such an update is "ignored and counted"; it
     was ignored and NOT counted (`Telegram.ignored_chats` was never incremented).
  2. A CONFIGURED CHAT THAT CANNOT DELIVER FREE TEXT. Telegram's own documentation
     (core.telegram.org/bots/features, "Privacy mode"): a bot in privacy mode receives
     from a group only commands meant for it, replies to it, and inline messages;
     "Privacy mode is enabled by default for all bots, except bots that were added to
     a group as admins"; disabling it needs the bot "re-added to the group for this
     change to take effect". Text that Telegram never delivers leaves nothing to
     count, so the only way to see it is to ASK the API what the chat is
     (`getChat` type) and what the bot may read (`getMe`
     `can_read_all_group_messages`, "True, if privacy mode is disabled").

THE MECHANISM. `data/alerts/inbound.jsonl`, append-only:
  * a `foreign` row per update from any chat but the configured one: when, the
    update id, the chat's TYPE and a 12-hex sha of its id (the id itself is not
    written; nothing of the message text is);
  * a `reach` row at most every `PROBE_EVERY_S`: the configured chat's type, the
    bot's `can_read_all_group_messages`, and the derived `free_text_reachable`
    (True / False / None when either read failed, with the error named).
`rule(root, now=)` turns the record into P1 candidates for `rules.evaluate`: free
text UNREACHABLE while the ask tier stands above COMMANDS, and any foreign update in
the last `FOREIGN_WINDOW_S`. Each is keyed on its own episode, so one condition is
one alert (the alarm-burden reason every rule here follows, Cvach 2012).

What this does NOT do: it never replies to a foreign chat (the bot answers one chat
and a reply there is an external send to someone unverified), and it changes no
configuration: privacy mode is set in BotFather and the chat id in `.env`, both the
owner's acts. It makes the drop VISIBLE, and says which act cures it.

Constants (R1):
  PROBE_EVERY_S = 6 h — chosen a priori: two API reads, no cost; often enough that a
  chat changed in `.env` or BotFather is re-read the same day, rare enough to stay
  far under any rate limit (Telegram documents ~30 messages/s per bot for sends).
  FOREIGN_WINDOW_S = 24 h — chosen a priori: a dropped message is alerted on the day
  it was sent; older drops stay on the record and leave the alert.
"""
from __future__ import annotations

import hashlib
import json
import os
from typing import Any, Dict, List, Optional, Tuple

INBOUND_REL = os.path.join("data", "alerts", "inbound.jsonl")
PROBE_EVERY_S = 6 * 3600
FOREIGN_WINDOW_S = 24 * 3600
GROUP_TYPES = ("group", "supergroup")


def chat_ref(chat_id: Any) -> str:
    """A stable 12-hex reference to a chat id, so the record never carries the id."""
    return hashlib.sha256(str(chat_id).encode("utf-8")).hexdigest()[:12]


def _chat(update: dict) -> dict:
    msg = update.get("message") or (update.get("callback_query") or {}).get("message") or {}
    return msg.get("chat") or {}


def is_foreign(update: dict, chat_id: str) -> bool:
    cid = _chat(update).get("id")
    return cid is not None and str(cid) != str(chat_id)


def foreign_row(update: dict, *, now: float, day: str) -> dict:
    ch = _chat(update)
    return {"kind": "foreign", "at": now, "day": day, "update_id": update.get("update_id"),
            "chat_type": ch.get("type"), "chat_ref": chat_ref(ch.get("id")),
            "callback": bool(update.get("callback_query"))}


def free_text_reachable(chat_type: Optional[str], can_read_all: Optional[bool]) -> Optional[bool]:
    """Can plain text typed in the configured chat reach the bot? None = unknown."""
    if chat_type == "private":
        return True
    if chat_type in GROUP_TYPES:
        return None if can_read_all is None else bool(can_read_all)
    if chat_type == "channel":
        return False
    return None


def probe(sender, *, now: float, day: str) -> dict:
    """Two read-only API calls (getMe, getChat); the row records what they said."""
    row: Dict[str, Any] = {"kind": "reach", "at": now, "day": day, "chat_ref": chat_ref(sender.chat_id),
                           "chat_type": None, "can_read_all": None, "errors": []}
    me = sender.me()
    if me.get("ok"):
        v = (me.get("result") or {}).get("can_read_all_group_messages")
        row["can_read_all"] = None if v is None else bool(v)
    else:
        row["errors"].append(f"getMe: {me.get('error')}"[:200])
    ch = sender.chat()
    if ch.get("ok"):
        row["chat_type"] = (ch.get("result") or {}).get("type")
    else:
        row["errors"].append(f"getChat: {ch.get('error')}"[:200])
    row["free_text_reachable"] = free_text_reachable(row["chat_type"], row["can_read_all"])
    return row


def read(root: str) -> List[dict]:
    from adaptive_apex.governance import jsonl_rows
    return jsonl_rows.rows(os.path.join(root, INBOUND_REL), strict=False)


def append(root: str, row: dict) -> dict:
    from adaptive_apex.governance.live_root import stamp_row
    from adaptive_apex.governance.locked_append import open_append
    row = stamp_row(row)  # CL-244: every record row carries the release id
    p = os.path.join(root, INBOUND_REL)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    return row


def probe_due(rows: List[dict], *, now: float) -> bool:
    last = max((float(r.get("at") or 0) for r in rows if r.get("kind") == "reach"), default=None)
    return last is None or now - last >= PROBE_EVERY_S


def summary(rows: List[dict], *, now: float, day: str) -> dict:
    reach = [r for r in rows if r.get("kind") == "reach"]
    return {"foreign_updates_today": sum(1 for r in rows if r.get("kind") == "foreign" and r.get("day") == day),
            "free_text_reachable": reach[-1].get("free_text_reachable") if reach else None}


def rule(root: str, *, now: float) -> Tuple[list, List[str]]:
    """P1 candidates from the inbound record (read by `rules.evaluate`)."""
    from .rules import Candidate, P1
    try:
        rows = read(root)
    except Exception as e:                                   # noqa: BLE001
        return [], [f"inbound record unreadable: {e!r}"]
    cands, diags = [], []
    reach = [r for r in rows if r.get("kind") == "reach"]
    if not reach:
        diags.append("inbound reach: never probed (the alerts loop probes getMe/getChat when it polls)")
    else:
        cur = reach[-1]
        if cur.get("free_text_reachable") is None:
            diags.append(f"inbound reach unknown: chat type {cur.get('chat_type')}, "
                         f"can_read_all {cur.get('can_read_all')}, errors {cur.get('errors')}")
        elif cur.get("free_text_reachable") is False:
            try:
                from .ask import read_rung
                rung = read_rung(root).get("rung", "ASK")
            except Exception:                                # noqa: BLE001
                rung = "ASK"
            if rung != "COMMANDS":
                since = cur
                for r in reversed(reach):                    # the start of this unreachable run
                    if r.get("free_text_reachable") is False and r.get("chat_ref") == cur.get("chat_ref"):
                        since = r
                    else:
                        break
                cands.append(Candidate(
                    P1, f"inbound:free_text_unreachable:{cur.get('chat_ref')}:{since.get('day')}",
                    "inbound.free_text_unreachable", "PHONE ASKS CANNOT ARRIVE",
                    (f"the configured chat is a {cur.get('chat_type')} and the bot runs in privacy mode "
                     f"(can_read_all_group_messages False): Telegram does not deliver plain text typed there, "
                     f"so no ask reaches the ask tier (rung {rung}); read {since.get('day')} onward",
                     "commands (/status, /rulings ...) and replies to the bot's own messages still arrive",
                     "cure (your act): BotFather /setprivacy Disable, then remove and re-add the bot to the group; "
                     "or set TELEGRAM_CHAT_ID in .env to your private chat with the bot"),
                    INBOUND_REL, 50))
    recent = [r for r in rows if r.get("kind") == "foreign" and now - float(r.get("at") or 0) <= FOREIGN_WINDOW_S]
    by_ref: Dict[str, List[dict]] = {}
    for r in recent:
        by_ref.setdefault(str(r.get("chat_ref")), []).append(r)
    for ref, rs in sorted(by_ref.items()):
        first = min(rs, key=lambda r: float(r.get("at") or 0))
        ctype = rs[-1].get("chat_type")
        cands.append(Candidate(
            P1, f"inbound:foreign:{ref}:{first.get('day')}", "inbound.foreign_chat", "PHONE MESSAGES DROPPED",
            (f"{len(rs)} update(s) from another chat ({ctype}, ref {ref}) in the last 24 h were dropped unanswered: "
             "the bot answers only the configured chat (TELEGRAM_CHAT_ID)",
             ("a private chat is most likely your own direct message to the bot" if ctype == "private"
              else "a chat the bot was added to that is not the configured one"),
             "cure (your act): send asks in the configured chat, or point TELEGRAM_CHAT_ID at this chat"),
            INBOUND_REL, 50))
    return cands, diags
