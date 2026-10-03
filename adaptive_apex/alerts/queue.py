"""The QUEUE — dedup, repeats, quiet hours, mutes and the rate (CL-89 component 3).

`plan` turns the rules' candidates plus the outbox's folded state into DECISIONS;
`dispatch` executes them through an adapter, one message a second, honouring the
adapter's `retry_after`, recording every step in the outbox FIRST.

The rules, each with its ruling or provenance:
  dedup       one open row per key (the source's own id); a candidate whose key
              is open and acknowledged sends nothing; a repeat is a COUNT on the
              open row, never a second thread
  P0          repeat every P0_REPEAT_S (30 min) until acknowledged; past
              P0_ESCALATE_S (60 min) the repeat is ESCALATED — sent with sound
              (`silent=False`) and marked; never muted, never deferred
              (ruling (e), proposed values, ratified 2026-10-03)
  P1          once, with ack / mute buttons; repeated ONCE at P1_REPEAT_S (24 h)
              if unacknowledged; deferred inside quiet hours; mutable
  quiet hours QUIET = (23, 8) local — P1 and P2 hold until 08:00; P0 never
              (ruling (b), ratified 2026-10-03)
  baseline    on the FIRST run (empty outbox) every P1 that already exists is
              recorded as `baseline` and NOT sent: the notifier reports what
              changes after it went live, not the backlog (the digest carries
              counts). Chosen a priori — a first-run flood of stale verdicts is
              the storm plant with a different cause.
  resolved    a key that was open and is no longer a candidate gets a `resolved`
              row; a P0's resolution is sent silently (one line); a P1's is not
  mute        MUTES = {"24h", "7d"} time-boxed; a P0 under mute still sends
  rate        one message a second (Telegram: 1 msg/s per chat); a 429 is waited
              out by its own `retry_after` and retried once; the sender never
              surfaces a 429 to the caller as success

Clock: `now`, `hour` and `day` are threaded in. Nothing here reads the wall clock.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence

from . import outbox as ob
from .rules import P0, P1, P2, Candidate

QUIET = (23, 8)
DIGEST_HOUR = 8
P0_REPEAT_S = 30 * 60
P0_ESCALATE_S = 60 * 60
P1_REPEAT_S = 24 * 3600
MUTES = {"24h": 24 * 3600, "7d": 7 * 24 * 3600}
RATE_GAP_S = 1.0


def in_quiet_hours(hour: int, quiet=QUIET) -> bool:
    start, end = quiet
    return hour >= start or hour < end


@dataclass(frozen=True)
class Decision:
    kind: str                 # send | repeat | escalate | defer | skip_acked | skip_muted | baseline | resolved | hold
    candidate: Optional[Candidate]
    key: str
    tier: str
    count: int = 1            # how many sends this key has had, including this one
    silent: bool = False
    reason: str = ""


def plan(candidates: Sequence[Candidate], states: Dict[str, ob.AlertState], *,
         now: float, hour: int, day: str, first_run: bool) -> List[Decision]:
    out: List[Decision] = []
    keys = {c.key for c in candidates}
    quiet = in_quiet_hours(hour)
    decided: set = set()
    for c in candidates:
        if c.key in decided:          # the storm: many candidates, one key, one decision
            continue
        decided.add(c.key)
        st = states.get(c.key)
        if c.tier == P0:
            if st is None or st.sends == 0 or st.resolved_at is not None:
                # never seen, or seen and RESOLVED since: a new occurrence is sent
                out.append(Decision("send", c, c.key, c.tier, 1, silent=False))
                continue
            if st.acked_at is not None:
                # acknowledged and still on the record: repeats stop at the ack
                out.append(Decision("skip_acked", c, c.key, c.tier, st.sends, reason="acknowledged; the condition persists"))
                continue
            age = now - (st.first_at or now)
            since_send = now - (st.last_sent_at or 0)
            if since_send >= P0_REPEAT_S:
                kind = "escalate" if age >= P0_ESCALATE_S else "repeat"
                out.append(Decision(kind, c, c.key, c.tier, st.sends + 1, silent=False,
                                    reason=f"unacknowledged {age/60:.0f} min"))
            else:
                out.append(Decision("hold", c, c.key, c.tier, st.sends, reason="inside the repeat interval"))
            continue
        # P1
        if st is None or (st.sends == 0 and not st.baseline):
            if first_run:
                out.append(Decision("baseline", c, c.key, c.tier, 0, reason="pre-dated the notifier"))
            elif quiet:
                out.append(Decision("defer", c, c.key, c.tier, 0, reason="quiet hours"))
            else:
                out.append(Decision("send", c, c.key, c.tier, 1, silent=False))
            continue
        if st.baseline and st.sends == 0:
            out.append(Decision("hold", c, c.key, c.tier, 0, reason="baseline"))
            continue
        if st.acked_at is not None:
            out.append(Decision("skip_acked", c, c.key, c.tier, st.sends, reason="acknowledged"))
            continue
        if st.muted(now):
            out.append(Decision("skip_muted", c, c.key, c.tier, st.sends, reason="muted"))
            continue
        if st.repeats == 0 and st.last_sent_at is not None and now - st.last_sent_at >= P1_REPEAT_S:
            if quiet:
                out.append(Decision("defer", c, c.key, c.tier, st.sends, reason="quiet hours (repeat)"))
            else:
                out.append(Decision("repeat", c, c.key, c.tier, st.sends + 1, silent=False, reason="24 h unacknowledged"))
        else:
            out.append(Decision("hold", c, c.key, c.tier, st.sends, reason="open, inside its window"))
    # resolutions: open keys no longer on the record
    for key, st in states.items():
        if key in keys or not st.open:
            continue
        if st.tier in (P0, P1):
            out.append(Decision("resolved", None, key, st.tier, st.sends, silent=True,
                                reason="no longer a candidate"))
    return out


def body_sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def dispatch(decisions: Sequence[Decision], *, root: str, sender, render: Callable[[Decision], str],
             now: float, day: str, sleep: Callable[[float], None],
             content_check: Optional[Callable[[str], List[str]]] = None,
             configured: bool = True,
             buttons: Optional[Callable[[Decision], Optional[list]]] = None) -> List[dict]:
    """Execute the decisions: outbox row first, send second, result third.
    `sender.send(text, silent=...) -> {"ok": bool, "retry_after": float|None,
    "error": str|None}`. One message a second; a retry_after is slept and the
    send retried once. Returns the result rows."""
    results: List[dict] = []
    sent_any = False
    for d in decisions:
        base = {"at": now, "day": day, "key": d.key, "tier": d.tier,
                "source_id": d.candidate.source_id if d.candidate else None}
        if d.kind in ("hold", "skip_acked", "skip_muted"):
            continue
        if d.kind == "baseline":
            ob.append(root, {**base, "kind": "baseline", "reason": d.reason}); continue
        if d.kind == "defer":
            st = ob.fold(ob.read(root)).get(d.key)
            if st is None or day not in st.deferred_days:
                ob.append(root, {**base, "kind": "deferred", "reason": d.reason})
            continue
        if d.kind == "resolved" and d.tier != P0:
            ob.append(root, {**base, "kind": "resolved", "reason": d.reason})
            continue
        text = render(d)
        bad = content_check(text) if content_check else []
        if bad:
            ob.append(root, {**base, "kind": "failed", "result": "content refused: " + "; ".join(bad)})
            results.append({"key": d.key, "ok": False, "error": "content refused"}); continue
        if not configured:
            st = ob.fold(ob.read(root)).get(d.key)
            already = st is not None and any(True for r in ob.read(root)
                                             if r.get("key") == d.key and r.get("kind") == "unconfigured" and r.get("day") == day)
            if not already:
                ob.append(root, {**base, "kind": "unconfigured", "body_sha": body_sha(text)})
            continue
        ob.append(root, {**base, "kind": "queued", "decision": d.kind, "count": d.count, "body_sha": body_sha(text)})
        if sent_any:
            sleep(RATE_GAP_S)
        btn = buttons(d) if (buttons and d.kind != "resolved") else None
        res = sender.send(text, silent=d.silent, buttons=btn)
        sent_any = True
        if not res.get("ok") and res.get("retry_after"):
            sleep(float(res["retry_after"]))
            res = sender.send(text, silent=d.silent, buttons=btn)
        if res.get("ok"):
            if d.kind == "resolved":
                # the P0 resolution note is a record, not a re-open: its own kind
                ob.append(root, {**base, "kind": "resolved", "reason": "resolution note sent", "message_id": res.get("message_id")})
            else:
                kind = {"send": "sent", "repeat": "repeat", "escalate": "escalated"}[d.kind]
                ob.append(root, {**base, "kind": kind, "count": d.count, "body_sha": body_sha(text),
                                 "message_id": res.get("message_id")})
        else:
            ob.append(root, {**base, "kind": "failed", "result": str(res.get("error") or "send failed")[:200]})
        results.append({"key": d.key, "ok": bool(res.get("ok")), "error": res.get("error")})
    return results


def mute_until(now: float, choice: str) -> float:
    if choice not in MUTES:
        raise ValueError(f"mute {choice!r} is not one of {sorted(MUTES)}")
    return now + MUTES[choice]
