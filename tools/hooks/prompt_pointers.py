"""UserPromptSubmit hook: the pointer row that may govern this prompt
(F164 / CL-679 step 3, RULED by Hussain, ledger note 680102f8: the per-prompt
pointer hook lands with the CLAUDE.md split, so the cut-over scores like the
experiment's V2 arm, 18/20, and not V1, 13/20; research/R-F164B-routing.md).

WHAT IT PRINTS: the TOP pointer row from `POINTERS.md` for the prompt's words,
VERBATIM, with every later dated note that corrects it (a row is never served
without its corrections: `adaptive_apex/governance/pointer_file.py`). A dated
note matched only on its own words is NOT attached here (measured live on
2026-11-13: none of three was relevant); `tools/where.py` still returns it. Plain stdout is added to the
session's context by Claude Code. Capped at `CAP` characters, under the
documented 10,000-character hook output cap.

WHAT IT SKIPS (F171 / CL-691, R-CL691-1 P1, PROVISIONAL): a prompt nobody typed, a peer
message, a task notification or a subagent's report, read by its first line (`untyped`).

WHAT IT NEVER DOES: block a prompt or fail one. A missing pointer file, a
short prompt, no match, or ANY error prints nothing and exits 0: a pointer is
help, and a broken helper must cost the session nothing. Writes nothing.
Reads no clock.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
#: Under the documented 10,000-character cap, with room for the heading line.
CAP = 8000
#: A prompt this short ("yes", "go on") carries no question to look up.
MIN_WORDS = 3
#: The least share of the prompt's words that must occur in the row's QUESTION.
#: Derived from data (research/R-F164B-routing.md section 13): the lowest share
#: among the correct top answers to the forty pre-registered questions was 0.2
#: (median 0.6), while two long peer messages that drew irrelevant rows read
#: 0.02 and 0.07. A raw-score floor cannot do this: a noisy hand-off scored 46
#: and a correct answer 3.
MIN_SHARE = 0.2
#: F171 / CL-691, R-CL691-1 option P1 (PROVISIONAL; research/R-CL691-1-session-routing-four-steps.md):
#: the first lines of a prompt nobody TYPED. Claude Code runs this hook on peer messages, task
#: notifications and subagent reports too (hooks reference, grade A), and documents no field naming
#: a prompt's origin, so the test reads the text. Measured on the estate's transcripts, not assumed:
#: every one of 4,192 peer and task prompts since 14353a35 begins with one of these, and none of
#: 1,055 typed ones does (gate scripts/mc_r_cl691_1_routing.py, C1 and C2r). The share floor already
#: served none of them a row; this saves the hook's run (about 3 s unloaded) on each.
UNTYPED_FORMS = ("Another Claude session sent a message", "<cross-session-message",
                 "<agent-message", "<task-notification>")


def untyped(prompt: str) -> bool:
    """True when the prompt's first non-blank line begins with an UNTYPED_FORMS entry."""
    for line in (prompt or "").splitlines():
        s = line.strip()
        if s:
            return s.startswith(UNTYPED_FORMS)
    return False


def text_for(prompt: str, pointers_text: str) -> str:
    """What the hook prints for `prompt`, or "" when nothing should be said."""
    if untyped(prompt):                     # R-CL691-1 P1: before any import or search
        return ""
    sys.path.insert(0, ROOT)
    from adaptive_apex.governance import pointer_file as pf
    if len(prompt.split()) < MIN_WORDS:
        return ""
    hits = pf.search(pointers_text, prompt, limit=1)
    if not hits:
        return ""
    # A long message (a hand-off, a peer's report) shares a few words with
    # many rows and is not a lookup: serve a row only when the prompt is
    # ABOUT the row's question.
    words = set(pf._words(prompt))
    share = len(words & set(pf._words(hits[0].row.question))) / max(1, len(words))
    if share < MIN_SHARE:
        return ""
    body = pf.render(hits, source="POINTERS.md")
    head = ("POINTER THAT MAY GOVERN THIS PROMPT (from POINTERS.md, by tools/hooks/prompt_pointers.py; "
            "more with tools/where.py):\n")
    out = head + body
    if len(out) > CAP:
        out = out[:CAP] + "\n[cut at the hook's cap; run tools/where.py for the whole row]"
    return out


def main() -> int:
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        prompt = json.load(sys.stdin).get("prompt", "") or ""
        path = os.path.join(os.environ.get("CLAUDE_PROJECT_DIR") or ROOT, "POINTERS.md")
        if not os.path.exists(path):
            return 0
        out = text_for(prompt, open(path, encoding="utf-8").read())
        if out:
            print(out)
    except Exception:                       # a pointer is help; never fail a prompt
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
