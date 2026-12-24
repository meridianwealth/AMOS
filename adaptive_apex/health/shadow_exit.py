"""F246 / CL-920 R-CL920-1 E-B (RULED, ledger addendum 1591) and CL-1054 / CL-1055: the shadow EXIT, raised by
an event and judged by a reader, never a hand-typed flag.

THE GAP, NAMED BEFORE THE BUILD (R3). The detector gate (`detector_changes`) keeps a refused question in SHADOW
until its prospective check passes, and for 25 registered changes that check is a hand-typed
`prospective_by_hand=(False, ...)`. Nothing raised it: a shadowed question that caught an unseen instance stayed
in shadow until someone remembered to type True (CL-1054, measured 2026-12-03: 29 questions in shadow). And
each shadowed night's SKIPPED receipt filed a work order telling its reader to "supply the input or retire the
question", an input that exists (CL-1055, eight such orders OPEN). The real open act, a reader judging whether
the would-be alarm was a catch, was named nowhere.

WHAT THIS DOES.
  * `hand_shadowed`: the questions whose change claims no benchmark class, can run in shadow and carries a
    hand-typed False prospective check, each with its REGISTRATION DAY (`REGISTERED_ON`, derived from data:
    the day of the first commit of `adaptive_apex/health/detector_changes.py` carrying the change's
    `_c("<id>"`, read with `git log --reverse -S` on 2026-12-04 at 1eb1feb7). A receipt on or before that
    day could have shaped the lens, so it raises nothing (the gate's T3).
  * `exit_receipts`: the nightly receipts of one question as the rule's input. For `HC.arch.ruled_behaviour`
    an event is a proof alarm per (ruling, plant), read from the receipt's own bracketed states. For every
    other question (CL-1054) an event is a would-be-alarm EPISODE per question id (a sub-question such as
    `HC.governance.assignments.STALL.<cluster>` is its own): the first SHADOW "it would read AMBER|RED"
    receipt after a receipt that would not, keyed "<question id> since <day>". An episode that began on or
    before registration is a standing condition the lens was written against, not an unseen instance.
  * `state`: `ruled_behaviour.shadow_exit_lines` (the gate's rule, proved by `--module`) over those receipts
    and the reader's answers, with today's empty receipt appended so an answer given today is read.
    *(F246 / CL-1389, 2026-12-11: that sentence was not true of the open set. The rule records a receipt's
    lines before applying its answers, and the empty receipt was appended only when today had none, so an
    answer given today left its line raised for the rest of the day, measured by A14's gate,
    artifacts/cl1298_promotion_line/gate_run1.json arm X kind A. `state` now appends one read point after
    today's receipts, and an answer given today is read on today's open set.)*
  * `answer` (the door, `tools/shadow_exit.py answer`): refuses a key that is not raised now; appends one row
    under its lock to the live store `ANSWERS`.
  * `caught_by_question`: what `detector_changes.gate` reads as the prospective check: a "caught" answer on a
    raised line passes it, and the question leaves shadow at the next nightly with no flag typed.
  * `lines`: one line per raised, unanswered key, shown to the reader at each session start until answered.
  * `overdue_lines` / `digest_lines` (F246 / CL-1326, RULED by Hussain, ledger addendum 1693): the same line,
    once it has gone unanswered for AMBER_PERSISTENCE_DAYS (the estate's figure, reused), is also one line in
    the owner's daily alerts digest (`alerts.rules.digest`), with its age. No new channel, no page.

WHAT IT DOES NOT DO. It never adopts on its own: only a reader's "caught" does. It decides no catch: R-COV-13's
REGRESSED on 2026-12-04 may be a ruled rewrite or a lost enforcement, and no source decides that for us
(step 3 of the four steps). An episode sees a NEW condition only after a healthy night: a new instance inside a
standing would-be alarm is invisible to it (stated, LIMIT). It reads no clock: `today` is threaded in.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from . import ruled_behaviour as RB
from adaptive_apex.governance import jsonl_rows as JR
from .receipt_findings import AMBER_PERSISTENCE_DAYS

#: The reader's answers, a live store (E, `governance/live_stores.py`), appended under its lock by the door.
ANSWERS = os.path.join("data", "health", "shadow_exit_answers.jsonl")
#: The nightly receipts, a live store under the live root.
HARNESS_LEDGER = os.path.join("data", "health", "harness_ledger.jsonl")
#: The one session the lines are raised to (the CL-989 exit's reader, `tools/hooks/session_start.EXIT_READER`).
READER = "amos-assistant"
WORDS = ("caught", "false")

#: Derived from data: per question, the day of the first commit of detector_changes.py carrying its change's
#: `_c("<id>"` (git log --reverse -S, read 2026-12-04 at 1eb1feb7). A new hand-flagged shadow without a day
#: here fails tests/test_cl1054_shadow_exit.py, so none is added without its exit.
REGISTERED_ON: Dict[str, str] = {
    "HC.data.series_provenance": "2026-10-08",       # F24, 346b10c3
    "HC.governance.interval": "2026-10-05",          # I52, 8763d07a
    "HC.arch.cited_values": "2026-10-06",            # I51, 816020b7
    "HC.arch.ruled_figures": "2026-11-20",           # CL-92, 1de7adb9
    "HC.arch.ruled_behaviour": "2026-11-20",         # CL-920, 1f8a5816
    "HC.discrimination.questions": "2026-10-07",     # L14, bdd881a2
    "HC.milestone.stage_exit": "2026-10-09",         # F53, 16f196c2
    "HC.governance.commit_route": "2026-10-09",      # K4-ROUTE, 5ddcc9b9
    "HC.arch.artifact_records": "2026-10-12",        # F66, b57b2ced
    "HC.breadth.record": "2026-10-14",               # F77, 2c57d862
    "HC.governance.assignments": "2026-10-17",       # F91, 47a30072
    "HC.release.environment": "2026-10-23",          # F108, 7fc21f94
    "HC.release.authority": "2026-10-26",            # F109, 734b0932
    "HC.release.promotion": "2026-10-28",            # F119, 6ce4028c
    "HC.governance.bound_trees": "2026-10-28",       # F119b, 6ce09c41
    "HC.nightly.task_result": "2026-10-28",          # F120, d81aee7e
    "HC.governance.session_identity": "2026-11-11",  # F119c, 037c56ee
    "HC.governance.lens_record": "2026-11-19",       # F193, 006f0e88
    "HC.data.trusted_prefix_reach": "2026-11-19",    # F43, 9e19ffcd
    "HC.paper_book.faults": "2026-11-19",            # F195, f8da6017
    "HC.paper_book.drought": "2026-11-19",           # F195, f8da6017
    "HC.plants.ex_ante": "2026-11-30",               # F243, 892a17c1
    "HC.plants.ex_post": "2026-11-30",               # F243, 892a17c1
    "HC.gates.budget_breach": "2026-12-01",          # F118, ac1a667a
    "HC.governance.experiment_exit": "2026-12-02",   # CL-989, 11f8dc04
    # F20 (session A10, 2026-12-11): registered in the build commit of that day, not read with git log -S
    # because the commit is the one carrying these lines; the day is the build's own
    "HC.reach.runtime": "2026-12-11",                # CL-1339
    "HC.deadman.ping": "2026-12-11",                 # CL-1265
    "HC.learning.index_accuracy": "2026-12-11",      # CL-1141
    # F119 (session A10, 2026-12-18): registered in the build commit of that day, as F20 above
    "HC.release.rollback": "2026-12-18",             # CL-1303, CL-1302
    # F20 (session A12, 2026-12-21): registered in the build commit of that day, as F20 above
    "HC.benchmark.age": "2026-12-21",                # CL-1214
    # F193 (session A9, 2026-12-21): registered in the build commit of that day, as F20 above
    "HC.creation.f08_2_reopen": "2026-12-21",        # CL-1139
    "H71": "2026-12-21",                             # CL-1210
    # F120 (session A6, 2026-12-21): registered in detector_changes by 0176aae0 that day, as F20 above
    "HC.command.headroom": "2026-12-21",             # CL-1476, 0176aae0
    # F236 (session A6, 2026-12-22): registered in detector_changes by the CL-1551 build commit that day
    "HC.research.declared_exceptions": "2026-12-22",  # CL-1551
    # F01 (session A12, 2026-12-24): registered in detector_changes by the CL-1671 build commit that day
    "HC.replay.judged_rows": "2026-12-24",           # CL-1671
    # F20 (session A11, 2026-12-24): registered in detector_changes by the CL-1653 build commit that day
    "HC.drill.kill_quarterly": "2026-12-24",         # CL-1653
}

#: A shadowed would-be alarm, as the nightly caps it (`run_health_checker`, `ruled_behaviour.receipt_from`).
_WOULD = re.compile(r"^SHADOW\b.{0,80}?it would read (AMBER|RED)\b", re.S)
#: A proof alarm on a ruled-behaviour receipt (the gate's own reading).
_PROOF = re.compile(r"\[(REGRESSED|PLANT_UNAPPLICABLE)\] (R-[A-Z]+-\d+): [^\[]*?((?:gut|edit):\S+?)(?=;|\s\[|\s\|\||$)")
EPISODE_ALARMS = ("WOULD_AMBER", "WOULD_RED")


@dataclass
class QState:
    question: str
    registered_on: str
    open: List[Tuple[str, str]] = field(default_factory=list)   #: (key, the day it was first raised)
    adopted: Optional[str] = None                                #: the day a "caught" was read
    false: int = 0


def hand_shadowed(changes=None) -> Dict[str, str]:
    """Question -> registration day, for every change with no benchmark class, able to run in shadow, whose
    prospective check is hand-typed False. A question with no day in `REGISTERED_ON` is left out here and
    fails the test that pins the two together."""
    if changes is None:
        from .detector_changes import CHANGES as changes
    out = {}
    for r in changes:
        if r.classes or not r.can_shadow or not r.prospective_by_hand or r.prospective_by_hand[0] is not False:
            continue
        for q in r.questions:
            if q in REGISTERED_ON:
                out[q] = REGISTERED_ON[q]
    return out


def _ord(day: str) -> int:
    return date.fromisoformat(str(day)[:10]).toordinal()


def _mine(row: Mapping, question: str) -> bool:
    q = str(row.get("question_id") or "")
    return q == question or q.startswith(question + ".")


def exit_receipts(rows: Iterable[Mapping], question: str, registered_on: str, today: str
                  ) -> Tuple[List[dict], List[str]]:
    """The rule's receipts for one question, one per run day, then today's empty one; and their days."""
    by_day: Dict[str, List[Mapping]] = {}
    for r in rows:
        if _mine(r, question) and r.get("run_on"):
            by_day.setdefault(str(r["run_on"])[:10], []).append(r)
    reg = _ord(registered_on)
    since: Dict[str, str] = {}
    unseen: Dict[str, bool] = {}
    prev: Optional[str] = None
    receipts, days = [], []
    for day in sorted(by_day):
        alarms, alarming = [], set()
        for r in by_day[day]:
            detail = str(r.get("detail") or "")
            m = _WOULD.match(detail)
            if question == RB.QUESTION:
                if m:
                    alarms += [(p.group(2), p.group(3), p.group(1)) for p in _PROOF.finditer(detail)]
                continue
            if not m:
                continue
            qid = str(r.get("question_id"))
            alarming.add(qid)
            if qid not in since:
                since[qid] = day
                # UNSEEN only when the family ran on an earlier day on or after registration WITHOUT this id
                # alarming: an episode on the lens's first nights is the standing condition it was written
                # against, first measured, not an instance it could not have been shaped by (the gate's T3)
                unseen[qid] = prev is not None and _ord(prev) >= reg and _ord(day) > reg
            if unseen[qid]:
                alarms.append((qid, f"since {since[qid]}", "WOULD_" + m.group(1)))
        # an episode ends on a run day its question id does not would-alarm: a sub-question's receipt exists
        # only while it alarms, so its ABSENCE on a day the family ran is the condition clearing
        for qid in [q for q in since if q not in alarming]:
            del since[qid]
        prev = day
        receipts.append({"commit": _ord(day), "alarms": alarms})
        days.append(day)
    if not days or days[-1] < today:
        receipts.append({"commit": _ord(today), "alarms": []})
        days.append(today)
    return receipts, days


def _split(question: str, key: str) -> Tuple[str, str]:
    a, _, b = key.partition(" ")
    return a, b


def state(rows: Sequence[Mapping], answers: Sequence[Mapping], today: str,
          registered: Optional[Mapping[str, str]] = None) -> Dict[str, QState]:
    """Per hand-shadowed question: the keys raised and unanswered today, the adoption day, the false count."""
    registered = hand_shadowed() if registered is None else registered
    rows = list(rows)
    out = {}
    for q, reg in sorted(registered.items()):
        receipts, days = exit_receipts(rows, q, reg, today)
        ans = {}
        for a in answers:
            if a.get("question") != q or a.get("answer") not in WORDS:
                continue
            on = str(a.get("on") or "")[:10]
            idx = next((i for i, d in enumerate(days) if d >= on), len(days))
            ans.setdefault(_split(q, str(a.get("key") or "")), (idx, a["answer"]))
        alarms = RB.PROOF_ALARMS if q == RB.QUESTION else EPISODE_ALARMS
        # F246 / CL-1389 (2026-12-11): the rule records a receipt's lines BEFORE it applies the answers read
        # on that receipt, so the last receipt's lines are today's set before today's answers, and a "false"
        # (or a "caught") given today kept its line repeating until the next run day. One empty READ POINT
        # after today's receipts carries the set after them. It opens nothing (no alarms) and closes only
        # what an answer closed; the answer indices above are computed before it, so none lands on it.
        receipts = list(receipts) + [{"commit": _ord(today), "alarms": []}]
        days = list(days) + [today]
        lines, adopted, false_n = RB.shadow_exit_lines(receipts, _ord(reg), ans, alarms=alarms)
        first: Dict[Tuple[str, str], str] = {}
        for d, ks in zip(days, lines):
            for k in ks:
                first.setdefault(k, d)
        out[q] = QState(q, reg, open=[(f"{k[0]} {k[1]}", first[k]) for k in (lines[-1] if lines else [])],
                        adopted=days[adopted] if adopted is not None else None, false=false_n)
    return out


def lines(states: Mapping[str, QState]) -> List[str]:
    """One line per question with a raised, unanswered key, naming its OLDEST such key and how many more wait:
    one "caught" adopts the whole question and ends every line (the rule's C4), so one key is all a reader
    needs at a time, and a line per key is the alarm cost the research and step 1 measured breaking (574 on
    2026-12-04, 559 of them one question's sub-questions). Repeated at each session start until answered."""
    out = []
    for q, s in sorted(states.items()):
        if not s.open:
            continue
        key, raised = sorted(s.open, key=lambda kr: (kr[1], kr[0]))[0]
        more = len(s.open) - 1
        out.append(f"SHADOW EXIT {q}: {key} (raised {raised}, unanswered"
                   + (f"; {more} more raised" if more else "") + f"; {s.false} false so far): was it a catch? "
                   f"py -3.14 tools/shadow_exit.py answer {q} \"{key}\" caught|false --by {READER} --why TEXT")
    return out


#: F246 / CL-1326 (RULED by Hussain, ledger addendum 1693, "yes"): the age at which an unanswered exit line
#: also reaches the owner's daily digest. NOT a new number: the estate's persistence figure, reused (one day a
#: pause, two a coincidence, three a condition).
OVERDUE_DAYS = AMBER_PERSISTENCE_DAYS


def overdue_lines(states: Mapping[str, QState], today: str, days: int = OVERDUE_DAYS) -> List[str]:
    """F246 / CL-1326: one digest line per exit line (one per question, its OLDEST raised key, as `lines`)
    left unanswered for `days` or more. The session-start line is the reader's; this one tells the owner the
    reader has not answered it, with its age. It answers nothing and adopts nothing: only the door does."""
    out = []
    for q, s in sorted(states.items()):
        if not s.open:
            continue
        key, raised = sorted(s.open, key=lambda kr: (kr[1], kr[0]))[0]
        age = _ord(today) - _ord(raised)
        if age < days:
            continue
        more = len(s.open) - 1
        out.append(f"shadow exit unanswered {age} days: {q}: {key} (raised {raised}"
                   + (f"; {more} more raised" if more else "") + f"; {s.false} false so far); "
                   f"its reader {READER} answers it with tools/shadow_exit.py answer")
    return out


def digest_lines(root, today: str, registered: Optional[Mapping[str, str]] = None) -> List[str]:
    """The digest's read (`alerts.rules.digest`): the same state the reader's session start reads, under `root`."""
    registered = hand_shadowed() if registered is None else registered
    if not registered:
        return []
    return overdue_lines(state(read_rows(root, registered), read_answers(root), today, registered), today)


def read_answers(root) -> List[dict]:
    p = Path(root) / ANSWERS
    if not p.exists():
        return []
    out = []
    # F246 / CL-1326: reached from the digest's standing loop, so a NUL tail's glued row is kept (CL-544)
    for line in JR.lines(p.read_text(encoding="utf-8", errors="replace").splitlines(), str(p)):
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def read_rows(root, questions: Iterable[str]) -> List[dict]:
    """The nightly receipts of `questions` (and their sub-questions) under `root`, prefiltered on the raw line."""
    p = Path(root) / HARNESS_LEDGER
    if not p.exists():
        return []
    pat = re.compile('"question_id": "(?:' + "|".join(re.escape(q) for q in questions) + ')[".]')
    out = []
    with open(p, encoding="utf-8", errors="replace") as fh:
        for line in JR.lines(fh, str(p)):
            if pat.search(line):
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    return out


def caught_by_question(answers: Sequence[Mapping]) -> Dict[str, Mapping]:
    """The gate's read: the first "caught" answer per question. The door wrote it only on a raised key."""
    out: Dict[str, Mapping] = {}
    for a in answers:
        if a.get("answer") == "caught" and a.get("question"):
            out.setdefault(str(a["question"]), a)
    return out


def answer(root, question: str, key: str, word: str, *, by: str, why: str, today: str,
           rows: Optional[Sequence[Mapping]] = None, registered: Optional[Mapping[str, str]] = None) -> dict:
    """The door: append the reader's answer, refusing a key not raised and unanswered today."""
    if word not in WORDS:
        raise ValueError(f"answer must be one of {WORDS}, not {word!r}")
    if not why.strip():
        raise ValueError("an answer carries its reason (--why)")
    registered = hand_shadowed() if registered is None else registered
    if question not in registered:
        raise ValueError(f"{question} is not a hand-flagged shadowed question: {sorted(registered)}")
    rows = read_rows(root, [question]) if rows is None else rows
    st = state(rows, read_answers(root), today, {question: registered[question]})[question]
    raised = dict(st.open)
    if key not in raised:
        raise ValueError(f"{question}: {key!r} is not raised and unanswered on {today}; raised now: "
                         f"{sorted(raised) or 'none'}")
    row = {"question": question, "key": key, "answer": word, "by": by, "why": why, "on": today,
           "raised_on": raised[key], "ruling": "R-CL920-1 (addendum 1591); CL-1054"}
    from adaptive_apex.governance import locked_append
    p = Path(root) / ANSWERS
    p.parent.mkdir(parents=True, exist_ok=True)
    locked_append.append_line(str(p), json.dumps(row, sort_keys=True, ensure_ascii=False))
    return row
