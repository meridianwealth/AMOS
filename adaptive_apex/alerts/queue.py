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
              ~~A baseline is held for as long as its condition stands.~~
              *CL-491 (2026-11-03, F10): the shelf is TIME-LIMITED.* A
              baseline still on the record BASELINE_SHELF_S after its row is
              RELEASED as a first send. The release is subject to quiet hours,
              to an ack or mute already given, and to RELEASE_MAX sends in any
              RELEASE_WINDOW_S, oldest first; held releases wait for the next
              poll. Before this, addendum 550's own honest limit (c) held: the
              nine conditions baselined on 2026-10-03 "will NEVER be sent".
              Seven still stood on 2026-11-03, among them an OPEN money-path
              work order, a fix-class-I task, and five creation passes T2
              cannot price. The digest names every condition still on the shelf
              (`rules.digest`).
  resolved    a key that was open and is no longer a candidate gets a `resolved`
              row; a P0's resolution is sent silently (one line); a P1's is not
              *F285 (2026-12-25):* an ACKNOWLEDGED key is resolved too, recorded and
              not sent (CL-1225), and its recurrence pages as a new occurrence, P1
              as well as P0; a key whose SOURCE was not read this poll is not
              resolved but recorded `unobserved` once a day (CL-1226)
  mute        MUTES = {"24h", "7d"} time-boxed; a P0 under mute still sends
  rate        one message a second (Telegram: 1 msg/s per chat); a 429 is waited
              out by its own `retry_after` and retried once; the sender never
              surfaces a 429 to the caller as success

Clock: `now`, `hour` and `day` are threaded in. Nothing here reads the wall clock.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace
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

#: CL-491. How long a first-run baseline is shelved before it is released.
#: PRIMARY SOURCE: the alarm-management threshold for a STALE alarm, one that
#: "remain[s] in the alarm state for an extended period", is 24 hours. Wang,
#: Yang, Chen & Shah, IEEE Trans. Automation Science and Engineering 13(2)
#: 2016, p.12: stale alarms are those whose durations are "exceptionally long
#: (e.g., more than 24 hours)", citing the ISA-18.2 practice. A condition that
#: has stood that long is not the transient backlog the first-run rule exists
#: to absorb. Research note research/R-CL456-CL491-drift-and-reach.md.
BASELINE_SHELF_S = 24 * 3600
#: The flood budget on releases: at most RELEASE_MAX sends of any kind in any
#: RELEASE_WINDOW_S, counting the releases themselves. PRIMARY SOURCE, as
#: tabulated by IChemE's alarm-management guide (2021, slide 15, grade B): the
#: IEC 62682 and EEMUA 191 peak-rate target is "<10 in first 10 minutes", so a
#: release never makes the tenth message in ten minutes.
RELEASE_WINDOW_S = 600
RELEASE_MAX = 9


def _day_of(at: Optional[float]) -> str:
    """The UTC day of an outbox `at`, for a message. Formatting a recorded
    epoch is not reading the clock."""
    if at is None:
        return "unknown day"
    import datetime as _dt
    return _dt.datetime.fromtimestamp(float(at), _dt.timezone.utc).strftime("%Y-%m-%d")


def in_quiet_hours(hour: int, quiet=QUIET) -> bool:
    start, end = quiet
    return hour >= start or hour < end


@dataclass(frozen=True)
class Decision:
    kind: str                 # send | repeat | escalate | defer | skip_acked | skip_muted | baseline | resolved | hold | unobserved
    candidate: Optional[Candidate]
    key: str
    tier: str
    count: int = 1            # how many sends this key has had, including this one
    silent: bool = False
    reason: str = ""
    record_only: bool = False  # F285 / CL-1225: a resolution of an ACKNOWLEDGED key is recorded, not sent


def unresolved(st: ob.AlertState) -> bool:
    """F285 / CL-1225: an incident the record has not yet seen END — sent at least once and not
    resolved, ACKNOWLEDGED OR NOT. An ack stops the repeats of an incident that persists
    (addendum 550); it never says the condition ended, so an acked key still gets its `resolved`
    row when the condition leaves the record, and its recurrence is a new occurrence that pages
    (`fold` re-opens a settled key on its next `sent`). Before this the resolution loop read
    `st.open`, which is False once acked, so one ack muted that key for good."""
    return st.sends > 0 and st.resolved_at is None


def plan(candidates: Sequence[Candidate], states: Dict[str, ob.AlertState], *,
         now: float, hour: int, day: str, first_run: bool,
         unobserved: Optional[Callable[[str], Optional[str]]] = None) -> List[Decision]:
    """Candidates plus folded states -> decisions.

    `unobserved(key)` (F285 / CL-1226) returns the reason a key's SOURCE could not be read this
    poll, or None when it was read. An unresolved key that is not a candidate is RESOLVED only
    when its source was read; when it was not, the decision is `unobserved` (recorded once per
    key per day, never sent), because losing the observation is not the condition ending
    (W08.04: absent telemetry is never green). None (the default) is the old reading: every
    source read.

    A candidate with `sustain_only` (F285 / CL-1356) keeps an existing unresolved key from being
    resolved and opens nothing: it is how a rule says "still owed" for an item it must not send
    again (an earlier addendum's ruling raise, already sent or never queued before the rule read
    it)."""
    out: List[Decision] = []
    keys = {c.key for c in candidates}
    quiet = in_quiet_hours(hour)
    decided: set = set()
    releases: list = []           # CL-491: (shelved since, key, slot, candidate)
    for c in candidates:
        if c.key in decided:          # the storm: many candidates, one key, one decision
            continue
        decided.add(c.key)
        st = states.get(c.key)
        if getattr(c, "sustain_only", False):
            # CL-1356: present on the record, owed, never (re)opened from here
            if st is not None and unresolved(st):
                out.append(Decision("hold", c, c.key, c.tier, st.sends, reason="still owed (sustained)"))
            continue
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
            if st.acked_at is not None:
                out.append(Decision("skip_acked", c, c.key, c.tier, 0, reason="acknowledged (baseline)"))
            elif st.muted(now):
                out.append(Decision("skip_muted", c, c.key, c.tier, 0, reason="muted (baseline)"))
            elif now - (st.first_at if st.first_at is not None else now) < BASELINE_SHELF_S:
                out.append(Decision("hold", c, c.key, c.tier, 0, reason="baseline"))
            elif quiet:
                out.append(Decision("defer", c, c.key, c.tier, 0, reason="quiet hours (baseline release)"))
            else:
                # CL-491: placed by the flood budget below, oldest first.
                releases.append((st.first_at, c.key, len(out), c))
                out.append(None)  # type: ignore[arg-type]
            continue
        if st.resolved_at is not None:
            # F285 / CL-1225: the record saw this P1 END and it is back — a new occurrence, sent
            # as a first send (P0 already did this; a P1 was held, or skipped as acknowledged,
            # forever). The fold re-opens the key on the `sent` row.
            if quiet:
                out.append(Decision("defer", c, c.key, c.tier, st.sends, reason="quiet hours (recurrence)"))
            else:
                out.append(Decision("send", c, c.key, c.tier, 1, silent=False,
                                    reason=f"recurred after its resolution on {_day_of(st.resolved_at)}"))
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
    # CL-491: release expired baselines, oldest first, inside the flood budget.
    # The budget counts every send in the window (recorded sends, and the
    # sends already decided in this plan), so a release is never the tenth
    # message in ten minutes; what does not fit waits for the next poll.
    if releases:
        recent = sum(1 for s in states.values()
                     if s.last_sent_at is not None and now - s.last_sent_at < RELEASE_WINDOW_S)
        recent += sum(1 for d in out if d is not None and d.kind in ("send", "repeat", "escalate"))
        budget = max(RELEASE_MAX - recent, 0)
        for since, key, slot, c in sorted(releases, key=lambda r: (r[0] or 0.0, r[1])):
            if budget > 0:
                budget -= 1
                note = ("standing since the notifier's first run "
                        f"({_day_of(since)}); released from the baseline shelf "
                        "after 24 h (CL-491)")
                out[slot] = Decision("send", replace(c, lines=tuple(c.lines) + (note,)),
                                     key, c.tier, 1, silent=False, reason=note)
            else:
                out[slot] = Decision("hold", c, key, c.tier, 0,
                                     reason=f"baseline release waits on the flood budget "
                                            f"({RELEASE_MAX} in {RELEASE_WINDOW_S // 60} min)")
    # resolutions: unresolved keys no longer on the record (CL-1225: acknowledged ones too),
    # and only where the key's source was READ this poll (CL-1226)
    for key, st in states.items():
        if key in keys or not unresolved(st) or st.tier not in (P0, P1):
            continue
        why = unobserved(key) if unobserved is not None else None
        if why:
            out.append(Decision("unobserved", None, key, st.tier, st.sends, silent=True,
                                reason=f"source not read: {why}"[:300]))
            continue
        acked = st.acked_at is not None
        out.append(Decision("resolved", None, key, st.tier, st.sends, silent=True,
                            reason="no longer a candidate" + (" (acknowledged)" if acked else ""),
                            record_only=acked))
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
        if d.kind == "unobserved":
            # F285 / CL-1226: the incident stays open; the record says, once a day, that its
            # source was not read
            st = ob.fold(ob.read(root)).get(d.key)
            if st is None or day not in st.unobserved_days:
                ob.append(root, {**base, "kind": "unobserved", "reason": d.reason})
            continue
        if d.kind == "resolved" and (d.tier != P0 or d.record_only):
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
