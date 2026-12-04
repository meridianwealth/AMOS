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
