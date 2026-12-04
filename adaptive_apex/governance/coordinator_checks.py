"""THE COORDINATOR'S CHECKS AT THE ACT (F149 / CL-616, role 2; research/R-CL616-role-2-coordinator.md
section 9). Pure: no clock, no I/O, no model.

WHY. The coordinator's recorded errors are grounding errors: one "yes" read as the answer to two
questions (2026-11-12), a "yes" bound to the wrong answer (addendum 864). A rule read at start did not
stop them. These functions read the reply the coordinator is about to END ITS TURN on, and say whether
it carries more than one decision ask.

WHAT IT READS. Only the DECISION END of a reply: the text after the last "Recommendation:" marker, or
its last two paragraphs. The estate's presentation shape opens with a plain-terms title question, so a
count over the whole message is wrong 4 times in 10 (measured). Code, inline code, quotes and
blockquotes are stripped first: his quoted words are not asks.

A short echo of the ask before it ("Yes or no?", "Accept?", "Which option?") is the same ask.

LIMIT, measured on 2,676 turn ends of the coordinator's own transcripts (2026-10-15 to 2026-11-12):
it cannot see two decisions bundled in ONE sentence, and a rhetorical question in the last two
paragraphs reads as an ask (about 1 flag in 12 is false).
"""
from __future__ import annotations

import re
from typing import List, Optional

from adaptive_apex.governance.session_state import _LINE as _DECLARATION  # CL-1062: the declaration's one owner

_CODE = re.compile(r"```.*?```", re.S)
_INLINE = re.compile(r"`[^`\n]*`")
_QUOTE = re.compile(r"\*?[\"“][^\"”\n]{0,400}[\"”]\*?")
_BLOCKQUOTE = re.compile(r"^\s*>.*$", re.M)
_MARKER = re.compile(r"\bRecommendation\s*:", re.I)
_QUESTION = re.compile(r"[^.?!\n]*\?")
_ECHO = re.compile(r"^(which\b.*|.*\byes or no|.*\byes)$", re.I)
_AFFIRM = re.compile(r"^\s*(yes|ys|y|yep|yeah|ok|okay|sure|do it|go|go ahead|agreed|accept|accepted|"
                     r"approved|recommendation taken)\s*[.!]?\s*$", re.I)

#: Paragraphs read when a reply carries no Recommendation marker. Two, because the three recorded
#: incidents (2026-10-16, 2026-10-23, 2026-11-12) are all caught at two and only one of them at one.
TAIL_PARAGRAPHS = 2
#: An echo is at most this many words when it stands alone, or eight when it ends "yes or no".
ECHO_WORDS = 3


def strip(text: str) -> str:
    """The reply with what is not the coordinator's own ask removed: code, inline code, blockquotes, quotes,
    and (F149 / CL-1062) every turn-state declaration line. The declaration (F250 / CL-926) is a machine-read
    state that restates the waiting ask or lists every wait; counted, it made a one-ask turn read as two
    (26 of 67 flags true after 2026-11-20, against 83 of 101 in the ruled week). The line is the one its
    owner's parser reads, `session_state._LINE`, so the two can never disagree on what a declaration is."""
    t = _DECLARATION.sub("", text or "")
    t = _CODE.sub(" ", t)
    t = _INLINE.sub(" ", t)
    t = _BLOCKQUOTE.sub(" ", t)
    return _QUOTE.sub(" ", t)


def tail(text: str, paragraphs: int = TAIL_PARAGRAPHS) -> str:
    """The decision end of a reply."""
    t = strip(text).rstrip()
    marks = list(_MARKER.finditer(t))
    if marks:
        return t[marks[-1].start():]
    paras = [p for p in re.split(r"\n\s*\n", t) if p.strip()]
    return "\n\n".join(paras[-paragraphs:])


def asks(text: str, paragraphs: int = TAIL_PARAGRAPHS) -> List[str]:
    """The decision asks a reply ends on, an echo of the ask before it merged into it."""
    out: List[str] = []
    for m in _QUESTION.finditer(tail(text, paragraphs)):
        q = m.group(0).strip(" -*#>\t")
        if len(q) < 3:
            continue
        words = q.split()
        echo = len(words) <= ECHO_WORDS or (len(words) <= 8 and bool(_ECHO.match(q.strip(" ?*:"))))
        if echo and out:
            continue
        out.append(q)
    return out


def bare_affirmative(prompt: str) -> bool:
    return bool(_AFFIRM.match(prompt or ""))


def stop_reason(last_message: str, *, stop_hook_active: bool = False) -> Optional[str]:
    """Why the coordinator may not end its turn on this reply, or None. Never blocks twice in a row:
    a second block on the rewrite would loop on a rule the rewrite cannot satisfy."""
    if stop_hook_active:
        return None
    found = asks(last_message)
    if len(found) < 2:
        return None
    shown = "; ".join(f"({i + 1}) ...{q[-90:]}" for i, q in enumerate(found[:4]))
    return (f"ONE QUESTION PER MESSAGE (coordinator role, CL-616): this reply ends on {len(found)} "
            f"decision asks: {shown}. Hussain has already seen it. Send ONE short follow-up that asks "
            "only the first, and says the other waits; do not repeat the body.")


# ---------------------------------------------------------------------------------------------------------------
# THE DEFERRED-ASK TRACKER (F149 / CL-616, R-CL616-7's fix; Hussain, ledger 675ca109: "D with a fix so you can ask
# one at a time but the queue should update with the second one right after than jumping onto the third").
# PROVISIONAL, built on research/R-CL616-7-deferred-ask-tracker.md (READY; gate v3 91fdac67 GREEN on a blocked
# replay; gates 4af9dde8 and 5bfffd59 RED, both recorded). Pure: the hook passes the record's rows in and appends
# what these return.
#
# WHAT IT DOES. A blocked two-ask turn's later asks become KEYED items (D1, D2, ...) on an append-only record, read
# back oldest first and keyed by the ROLE, so a clear loses nothing. At his next message the oldest waiting item is
# named in ONE reminder line. Each later reply clears ANY waiting item that it asks (a shared record id or
# content-word Jaccard >= MATCH_BAR), names by key, or names by record id on its STATE line. If the reminded item is
# passed over once (his message had no question mark; the reply ends on a different ask) it is recorded PASSED and
# not reminded again (Ancker et al. 2017, full text: an alert overridden once is overridden again 87.9%). His own
# question is not a pass-over. An item deferred since his last message cannot clear yet: under the block the
# follow-up only says it waits.
#
# WHAT THE CHECK DOES NOT REQUIRE, and this does: it keeps the queue through a clear, records every deferral,
# reminder, clear and pass-over for the one-week review, and leaves his own questions first.
#
# LIMITS, stated. The matcher cannot see a rephrase (it saw 3 true of 12 on the stores), which is why it CLEARS and
# never blocks; the key and STATE routes carry the rest. K3 (no false clear) and K5 (an asked item behind the head
# clears) were blind on the stores and are pinned on synthetic turns (tests/test_cl616_deferred_ask_tracker.py).
# ---------------------------------------------------------------------------------------------------------------
#: Content-word Jaccard at which a reply's ask is read as a waiting item asked. Chosen a priori (R-CL616-7 tracker
#: note, section 4): it decides a CLEAR only, never a block.
MATCH_BAR = 0.5
_ID = re.compile(r"\b(?:R-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d+|CL-\d+|F\d{2,3}|B-[\w-]+)\b")
_WORD = re.compile(r"[a-z][a-z0-9-]{3,}")
_KEY = re.compile(r"\bD(\d+)\b")
_STOPWORDS = frozenset("that this with what which your from have will would should there their them they then than "
                       "into only also each were been being does done more most some such when where whether here "
                       "just about after before over".split())
DEFERRED, REMINDED, CLEARED, PASSED = "deferred", "reminded", "cleared", "passed"


def record_ids(text: str) -> set:
    return set(_ID.findall(text or ""))


def same_ask(a: str, b: str, bar: float = MATCH_BAR) -> bool:
    """A shared record id, or content-word Jaccard at least `bar`."""
    if record_ids(a) & record_ids(b):
        return True
    A = {w for w in _WORD.findall((a or "").lower()) if w not in _STOPWORDS}
    B = {w for w in _WORD.findall((b or "").lower()) if w not in _STOPWORDS}
    return bool(A | B) and len(A & B) / len(A | B) >= bar


def tracker_waiting(rows) -> List[dict]:
    """The waiting items, oldest first: deferred rows with no later cleared or passed row."""
    done = {r.get("key") for r in rows if r.get("act") in (CLEARED, PASSED)}
    return [r for r in rows if r.get("act") == DEFERRED and r.get("key") not in done]


def tracker_defer(rows, later_asks, *, at: str, session_id: str):
    """(new rows, the key each ask waits as) for a blocked turn's asks after the first. An ask matching an item
    already waiting is not deferred again; its key is returned."""
    new, keys = [], []
    n = sum(1 for r in rows if r.get("act") == DEFERRED)
    for q in later_asks:
        hit = next((w for w in tracker_waiting(list(rows) + new) if same_ask(q, w["ask"])), None)
        if hit is not None:
            keys.append(hit["key"])
            continue
        n += 1
        row = {"act": DEFERRED, "key": f"D{n}", "ask": q[-300:], "at": at, "session_id": session_id}
        new.append(row)
        keys.append(row["key"])
    return new, keys


def tracker_reminder(item: dict) -> str:
    return (f"DEFERRED ASK NEXT (coordinator role, CL-616): {item['key']}, deferred {item.get('at', '')[:16]}Z: "
            f"\"{item['ask'][-200:]}\". It is your next ask of your own, before any new one; his own questions "
            f"come first. If his message answered it or set it aside, say so in one line naming {item['key']}.")


def tracker_on_reply(rows, message: str, *, reminded_key: Optional[str], his_question: bool, fresh,
                     at: str) -> List[dict]:
    """The rows one reply adds: a clear for every waiting item it asks or names (not one deferred since his last
    message), then a pass-over of the reminded item if it was passed over."""
    from adaptive_apex.governance import session_state as _S
    found = asks(message)
    if not found and "?" in tail(message):
        found = [tail(message).strip()[-200:]]
    keys = {"D" + k for k in _KEY.findall(strip(message))}
    st = _S.parse(message or "")
    state_ids = record_ids(st[1]) if st and st[0] == _S.WAITING_HUSSAIN else set()
    fresh = set(fresh or ())
    out: List[dict] = []
    for item in tracker_waiting(rows):
        if item["key"] in fresh:
            continue
        how = ("key" if item["key"] in keys else
               "state_id" if state_ids & record_ids(item["ask"]) else
               "match" if any(same_ask(q, item["ask"]) for q in found) else None)
        if how:
            out.append({"act": CLEARED, "key": item["key"], "how": how, "at": at})
    cleared = {r["key"] for r in out}
    waiting = {w["key"] for w in tracker_waiting(rows)}
    if (reminded_key and reminded_key in waiting and reminded_key not in cleared and found and not his_question):
        out.append({"act": PASSED, "key": reminded_key, "over": found[0][-200:], "his_question": False, "at": at})
    return out


def prompt_note(prompt: str, shown_asks: List[str], shown_turns: int) -> Optional[str]:
    """The line added beside a bare affirmative, or None. `shown_asks` are the asks of every reply
    shown since his previous message; `shown_turns` how many replies that was."""
    if not bare_affirmative(prompt):
        return None
    distinct: List[str] = []
    for q in shown_asks:
        if q[-60:] not in [d[-60:] for d in distinct]:
            distinct.append(q)
    if len(distinct) >= 2:
        return (f"GROUNDING (coordinator role): this bare answer follows {len(distinct)} open asks "
                f"shown over {shown_turns} replies. It answers at most ONE. Ask in one line which, "
                "before recording anything.")
    return None
