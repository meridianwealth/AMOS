"""The Telegram Bot API adapter and the READ-ONLY two-way commands (CL-89 component 4).

Send: `sendMessage` with HTML parse mode; `disable_notification` for a silent send
(the digest, a resolution note); inline buttons `ack:<key>` and `mute:<key>:24h`
(callback_data is at most 64 bytes — a key longer than that carries the button by
its sha prefix, mapped back by the caller). Telegram's documented limits that this
adapter honours: 4,096 characters a message (content.py cuts), one message a
second per chat (queue.py paces), a 429 carries `retry_after` (returned, never
swallowed as success).

Receive: `getUpdates` long polling — no public endpoint, no webhook. A bot cannot
start a conversation: Hussain creates the bot in BotFather and presses Start; the
chat id is the operator's and lives in `.env` as TELEGRAM_CHAT_ID beside
TELEGRAM_BOT_TOKEN, read through `secret_env`, never logged. An update from ANY
OTHER chat is ignored and counted — the bot answers one chat.

Commands — every one READ-ONLY by construction (`handle` has no code path that
writes anything but an outbox row):
  /status           the daemon table (alive / down) and the alerts heartbeat age
  /tasks            the fix-class-I list — what waits on Hussain
  /digest           today's digest lines, on demand
  /why <id>         a finding's own symptom / likely_cause / fix_class, by id
  /ack <key>        acknowledge an open alert (an outbox row)
  /mute <key> <24h|7d>   mute a P1 key (an outbox row; a P0 ignores it)
  /help             this list
Anything else is answered with a refusal naming the rule: state changes are
SIGNED on the run-room path (`runtime/command_executor.py`), never typed here.

Credentials: the token is part of every request URL. `scrub` replaces it in any
error text before it is returned or logged; the adapter never prints a URL.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

API = "https://api.telegram.org/bot{token}/{method}"
CALLBACK_MAX = 64
TOKEN_KEY, CHAT_KEY = "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"
READ_ONLY_COMMANDS = ("/status", "/tasks", "/digest", "/why", "/ack", "/mute", "/help")
REFUSAL = ("read-only: this bot answers questions and takes acknowledgements and mutes. "
           "A state change is signed on the run-room path, never typed here.")


class NotConfigured(Exception):
    """No token or no chat id in the environment or `.env`."""


def scrub(text: str, token: Optional[str]) -> str:
    return text.replace(token, "<token>") if token else text


def _default_http(url: str, payload: dict, timeout: float) -> Tuple[int, dict]:
    import requests
    r = requests.post(url, json=payload, timeout=timeout)
    try:
        body = r.json()
    except ValueError:
        body = {"ok": False, "description": r.text[:200]}
    return r.status_code, body


def callback_key(key: str) -> str:
    """A key that fits callback_data, or its sha-16 when it would not."""
    return key if len(key.encode("utf-8")) <= 40 else "sha:" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


@dataclass
class Telegram:
    token: str
    chat_id: str
    http: Callable[[str, dict, float], Tuple[int, dict]] = _default_http
    timeout: float = 20.0
    ignored_chats: int = field(default=0)

    @classmethod
    def from_env(cls, *, root: str = ".") -> "Telegram":
        from adaptive_apex import secret_env
        env_path = os.path.join(root, ".env")
        tok = secret_env.get(TOKEN_KEY, path=env_path) if os.path.exists(env_path) else os.environ.get(TOKEN_KEY)
        chat = secret_env.get(CHAT_KEY, path=env_path) if os.path.exists(env_path) else os.environ.get(CHAT_KEY)
        if not tok or not chat:
            raise NotConfigured(f"{TOKEN_KEY} or {CHAT_KEY} absent (names only; values are never printed)")
        return cls(token=str(tok), chat_id=str(chat))

    def _call(self, method: str, payload: dict) -> dict:
        url = API.format(token=self.token, method=method)
        try:
            status, body = self.http(url, payload, self.timeout)
        except Exception as e:                       # network, timeout
            return {"ok": False, "error": scrub(f"{type(e).__name__}: {e}", self.token)[:200], "retry_after": None}
        if status == 429 or (isinstance(body, dict) and body.get("error_code") == 429):
            ra = ((body.get("parameters") or {}).get("retry_after")) if isinstance(body, dict) else None
            return {"ok": False, "error": "429 too many requests", "retry_after": float(ra or 1.0)}
        if not isinstance(body, dict) or not body.get("ok"):
            desc = body.get("description") if isinstance(body, dict) else str(body)
            return {"ok": False, "error": scrub(f"http {status}: {desc}", self.token)[:200], "retry_after": None}
        return {"ok": True, "result": body.get("result"), "retry_after": None}

    def send(self, text: str, *, silent: bool = False, buttons: Optional[Sequence[Tuple[str, str]]] = None) -> dict:
        payload: Dict[str, Any] = {"chat_id": self.chat_id, "text": text, "parse_mode": "HTML",
                                   "disable_notification": bool(silent), "disable_web_page_preview": True}
        if buttons:
            row = []
            for label, data in buttons:
                if len(data.encode("utf-8")) > CALLBACK_MAX:
                    raise ValueError("callback_data exceeds 64 bytes")
                row.append({"text": label, "callback_data": data})
            payload["reply_markup"] = {"inline_keyboard": [row]}
        res = self._call("sendMessage", payload)
        if res.get("ok"):
            res["message_id"] = (res.get("result") or {}).get("message_id")
        return res

    def updates(self, *, offset: Optional[int], timeout_s: int = 20) -> dict:
        payload: Dict[str, Any] = {"timeout": int(timeout_s), "allowed_updates": ["message", "callback_query"]}
        if offset is not None:
            payload["offset"] = int(offset)
        return self._call("getUpdates", payload)

    def answer_callback(self, callback_id: str, text: str) -> dict:
        return self._call("answerCallbackQuery", {"callback_query_id": callback_id, "text": text[:200]})


# ------------------------------------------------------------ commands ------

@dataclass
class Reply:
    text: str
    outbox_rows: List[dict] = field(default_factory=list)
    callback_id: Optional[str] = None
    html: bool = False        # True only for a body already rendered by content.py
    ask_text: Optional[str] = None     # set when the message is an ASK for the worker (rung >= ASK)
    ask_rows: List[dict] = field(default_factory=list)   # rating / confirm acts for the asks ledgers
    ask_resume: Optional[str] = None   # a session id: the text answers the pending question and continues it
    ask_resume_id: Optional[str] = None


def _chat_of(update: dict) -> Optional[str]:
    msg = update.get("message") or (update.get("callback_query") or {}).get("message") or {}
    chat = msg.get("chat") or {}
    cid = chat.get("id")
    return None if cid is None else str(cid)


def handle(update: dict, *, root: str, now: float, day: str, chat_id: str,
           daemon_alive: Optional[Dict[str, bool]], states: Dict[str, Any],
           heartbeat_age_s: Optional[float]) -> Optional[Reply]:
    """One update -> one reply (or None for a foreign chat / nothing to say).
    Read-only: the only side effects are outbox rows the caller appends."""
    if _chat_of(update) != str(chat_id):
        return None
    global _ROOT_FOR_CALLBACKS
    _ROOT_FOR_CALLBACKS = root
    cq = update.get("callback_query")
    if cq:
        data = str(cq.get("data") or "")
        return _callback(data, now=now, day=day, states=states, callback_id=str(cq.get("id") or ""))
    text = str((update.get("message") or {}).get("text") or "").strip()
    if not text.startswith("/"):
        # the ASK tier (rulings a–e, 2026-10-04): free text is an investigation when the
        # tier stands at ASK or above; at COMMANDS it is refused with the reason
        from .ask import read_rung, pending
        rung = read_rung(root).get("rung", "ASK")
        if rung == "COMMANDS" or not text:
            return Reply(REFUSAL + (f" (the ask tier stands at COMMANDS: {read_rung(root).get('reason')})" if text else ""))
        p = pending(root, now=now)
        if p and p.get("session_id") and not text.lower().startswith("new:"):
            # the owner is answering the bot's one open question: continue that thread
            return Reply("", ask_text=text, ask_resume=p["session_id"], ask_resume_id=p.get("ask_id"))
        return Reply("", ask_text=text[4:].strip() if text.lower().startswith("new:") else text)
    parts = text.split()
    cmd = parts[0].split("@")[0].lower()
    args = parts[1:]
    if cmd == "/help":
        return Reply("commands (read-only): " + ", ".join(READ_ONLY_COMMANDS) + ", /drafts, /rung. "
                     "Anything else you type is an ASK: one read-only Claude Code run over the estate; "
                     "say 'think hard' for Fable, 'quick' for Sonnet.")
    if cmd == "/drafts":
        return Reply(drafts_text(root))
    if cmd == "/rung":
        from .ask import read_rung
        r = read_rung(root)
        return Reply(f"ask tier: {r.get('rung')} — {r.get('reason')}")
    if cmd == "/status":
        return Reply(status_text(daemon_alive, heartbeat_age_s))
    if cmd == "/tasks":
        return Reply(tasks_text(root))
    if cmd == "/digest":
        from .rules import digest
        from .content import render_digest
        lines, data_day = digest(root, day=day, daemon_alive=daemon_alive)
        return Reply(render_digest(lines, data_day=data_day), html=True)
    if cmd == "/why":
        return Reply(why_text(root, args[0] if args else ""))
    if cmd == "/ack":
        if not args:
            return Reply("usage: /ack <key>")
        return _ack(" ".join(args), now=now, day=day, states=states)
    if cmd == "/mute":
        if len(args) < 2:
            return Reply("usage: /mute <key> <24h|7d>")
        return _mute(" ".join(args[:-1]), args[-1], now=now, day=day, states=states)
    return Reply(REFUSAL)


def _resolve_key(token: str, states: Dict[str, Any]) -> Optional[str]:
    if token in states:
        return token
    if token.startswith("sha:"):
        for k in states:
            if callback_key(k) == token:
                return k
    return None


def _ack(key_token: str, *, now: float, day: str, states: Dict[str, Any]) -> Reply:
    key = _resolve_key(key_token, states)
    if key is None:
        return Reply(f"no alert on the record with key {key_token!r}")
    st = states[key]
    if not getattr(st, "open", False):
        return Reply(f"{key} is not open (nothing to acknowledge)")
    row = {"kind": "ack", "at": now, "day": day, "key": key, "tier": st.tier, "via": "telegram"}
    return Reply(f"acknowledged {key}", outbox_rows=[row])


def _mute(key_token: str, choice: str, *, now: float, day: str, states: Dict[str, Any]) -> Reply:
    from .queue import MUTES, mute_until
    key = _resolve_key(key_token, states)
    if key is None:
        return Reply(f"no alert on the record with key {key_token!r}")
    if choice not in MUTES:
        return Reply(f"mute takes one of {sorted(MUTES)}")
    st = states[key]
    until = mute_until(now, choice)
    note = " (a P0 ignores a mute; recorded, not honoured)" if st.tier == "P0" else ""
    row = {"kind": "mute", "at": now, "day": day, "key": key, "tier": st.tier, "muted_until": until, "via": "telegram"}
    return Reply(f"muted {key} for {choice}{note}", outbox_rows=[row])


def _callback(data: str, *, now: float, day: str, states: Dict[str, Any], callback_id: str) -> Reply:
    parts = data.split(":")
    if parts[0] == "ack" and len(parts) >= 2:
        r = _ack(":".join(parts[1:]), now=now, day=day, states=states)
    elif parts[0] == "mute" and len(parts) >= 3:
        r = _mute(":".join(parts[1:-1]), parts[-1], now=now, day=day, states=states)
    elif parts[0] == "rate" and len(parts) == 3 and parts[2] in ("up", "down"):
        # the accuracy record the ask tier's ratchet reads
        r = Reply(f"noted: {parts[1]} rated {'👍' if parts[2] == 'up' else '👎'}",
                  ask_rows=[{"kind": "rating", "ask_id": parts[1], "up": parts[2] == "up", "at": now, "day": day}])
    elif parts[0] == "more" and len(parts) == 2:
        from .ask import more_for
        m = more_for(_ROOT_FOR_CALLBACKS or ".", parts[1])
        r = Reply(m if m else f"nothing more on the record for {parts[1]}")
    elif parts[0] == "opt" and len(parts) == 3 and parts[2].isdigit():
        from .ask import pending as _pending
        p = _pending(_ROOT_FOR_CALLBACKS or ".", now=now)
        if p and p.get("ask_id") == parts[1] and int(parts[2]) < len(p.get("options") or []):
            choice = p["options"][int(parts[2])]
            r = Reply("", ask_text=choice, ask_resume=p.get("session_id"), ask_resume_id=p.get("ask_id"))
        else:
            r = Reply("that question is no longer open; ask again in words")
    elif parts[0] == "confirm" and len(parts) == 2:
        # the owner's word on a DRAFT: a row, never a write — a session applies it
        r = Reply(f"confirmed {parts[1]} — recorded as your word; the next session applies it by the record's own route "
                  "and quotes this confirmation. Nothing has been written yet.",
                  ask_rows=[{"kind": "confirm", "draft_id": parts[1], "at": now, "day": day}])
    else:
        r = Reply(REFUSAL)
    r.callback_id = callback_id
    return r


_ROOT_FOR_CALLBACKS: Optional[str] = None     # set by handle() so callbacks read the same root


def ask_buttons(ask_id: str, *, has_more: bool = False) -> List[Tuple[str, str]]:
    out = [("👍", f"rate:{ask_id}:up"), ("👎", f"rate:{ask_id}:down")]
    if has_more:
        out.append(("more", f"more:{ask_id}"))
    return out


def option_buttons(ask_id: str, options: Sequence[str]) -> List[Tuple[str, str]]:
    """One tappable button per option (2–4); the label is the option, cut to fit."""
    return [(str(o)[:32], f"opt:{ask_id}:{i}") for i, o in enumerate(options[:4])]


def draft_buttons(draft_ids: Sequence[str]) -> List[Tuple[str, str]]:
    return [(f"confirm {d}", f"confirm:{d}") for d in draft_ids][:4]


def drafts_text(root: str) -> str:
    from .ask import drafts as _drafts
    rows = _drafts(root)
    if not rows:
        return "no drafts on the record"
    by = {r["draft_id"]: r for r in rows if r.get("kind") == "draft"}
    confirmed = {r["draft_id"] for r in rows if r.get("kind") == "confirm"}
    applied = {r["draft_id"] for r in rows if r.get("kind") == "applied"}
    lines = []
    for did, r in by.items():
        state = "APPLIED" if did in applied else ("CONFIRMED, awaiting a session" if did in confirmed else "staged, awaiting your confirm")
        lines.append(f"{did} [{r.get('draft_kind')}] {state}: {str(r.get('body') or '')[:120]}")
    return "\n".join(lines[-12:])


def status_text(daemon_alive: Optional[Dict[str, bool]], heartbeat_age_s: Optional[float]) -> str:
    lines = []
    if daemon_alive is None:
        lines.append("daemons: liveness not measured this cycle")
    else:
        for n in sorted(daemon_alive):
            lines.append(f"{n}: {'running' if daemon_alive[n] else 'DOWN'}")
    if heartbeat_age_s is None:
        lines.append("alerts heartbeat: none yet")
    else:
        lines.append(f"alerts heartbeat: {heartbeat_age_s/60:.0f} min ago")
    return "\n".join(lines)


def tasks_text(root: str) -> str:
    from .rules import input_tasks
    cands, diags = input_tasks(root)
    if not cands:
        return "nothing waits on Hussain (fix-class-I list empty)" + (f"; {diags[0]}" if diags else "")
    return "\n".join(f"{c.source_id}: {c.lines[0]}" for c in cands)


def why_text(root: str, finding_id: str) -> str:
    if not finding_id:
        return "usage: /why <finding id>"
    p = os.path.join(root, "data", "health", "findings.jsonl")
    if not os.path.exists(p):
        return "findings ledger absent"
    hit = None
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if str(r.get("finding_id")) == finding_id:
                hit = r
    if hit is None:
        return f"no finding {finding_id!r} on the record"
    return (f"{finding_id}\nsymptom: {str(hit.get('symptom') or '')[:400]}\n"
            f"likely cause: {str(hit.get('likely_cause') or '')[:400]}\n"
            f"fix class: {hit.get('fix_class')} · lens {hit.get('lens')} · run {hit.get('run_on')}")


def buttons_for(key: str, tier: str) -> List[Tuple[str, str]]:
    ck = callback_key(key)
    out = [("ack", f"ack:{ck}")]
    if tier != "P0":
        out.append(("mute 24h", f"mute:{ck}:24h"))
    return out
