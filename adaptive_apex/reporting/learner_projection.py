"""C3 (charter build order, 2026-09-19; B-053): the learner report cards as
a FOLD of the H32 receipts the health estate already files — never a
number the page or the emitter invents.

THE GAP, NAMED (R3). ``learning_health.py`` files one receipt per learner
question (``H32.<loop>.<question>``) on the harness ledger at every heavy
run, with SKIPPED receipts that NAME what an unmeasured question waits on.
No projection carried them to the page, and the contract's binary shape
(CR-015: ``learners[i] = [name, [0|1 x5]]``) cannot say *unmeasured*, so the
emitter rightly emitted ``[]`` and every report card surface was empty. In
that absence a learner whose forgetting question went RED and a learner
nobody measures read the same.

WHAT THIS PROJECTION DOES. Per learner group (the ledger's own keys:
``fabric`` / ``creation`` / ``tester`` — the three analyzers, each naming
the spec learners it measures in its own docstring), only the NEWEST heavy
day folds; within that day the LAST receipt per question in ledger order
decides (a manual re-measure the same day supersedes the nightly's — by
ledger order, never by clock). Outcomes map to the estate's words — GREEN
*fine*, AMBER *watch*, RED/ERROR *failing*, SKIPPED *unmeasured* — and a
question with NO receipt on that day is *unmeasured* with a detail that
says the analyzer did not name it (distinct from asked-and-skipped). The
card's one word is ``lesson_word`` — the estate's ruled fold, imported,
not re-derived. The spec learners no analyzer covers are LISTED by name.

The contract's binary ``learners`` rows are DERIVED from the same fold
(``binary``): a row only when all five answers are measured, 1 iff fine —
CR-015's rule, unchanged, so the two keys cannot disagree.

Read side only (reporting/ is an observer prefix): nothing here writes and
nothing here reads a clock.
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

from adaptive_apex.health.learning_health import LEARNERS, lesson_word
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

#: The five questions in CR-015's order (contract: order is meaning).
QUESTIONS = ("improving", "disciplined", "not_overfitting", "not_frozen",
             "forgets_correctly")
#: The page words for the same five, in the same order (``L.lq``).
QUESTION_WORDS = ("improving", "disciplined", "not overfitting",
                  "not frozen", "forgets correctly")
#: The ledger's learner keys (the second token of ``H32.<key>.<question>``)
#: with the crew and the SPEC learners each analyzer's docstring names.
#: Basis: learning_health.analyze_fabric_learning ("attention index &
#: router credits; bucket parameters"), analyze_tester_learning ("channel
#: authority"), analyze_creation_learning (its disciplined / improving
#: receipts read the R-CL-14 tier budget's own plan ledger, 2026-09-19).
GROUPS = (
    ("fabric", "the fabric's learners", "LO",
     ("fabric attention index & router credits",
      "bucket parameters (P-R33 thresholds)")),
    ("creation", "the creation loop's learners", "MA",
     ("tier budget (R-CL-14)",)),
    ("tester", "the tester's learner", "PR",
     ("tester channel authority",)),
    # F4 (2026-09-20, charter build order addendum 21): the allocator's
    # learner, measured by health/allocator_learning from the scheduler's
    # own records (envelope versions, ALLOC batches, the paper book).
    ("allocator", "the allocator's learner", "PR",
     ("allocator slot-score weights",)),
)
STATE = {"GREEN": "fine", "AMBER": "watch", "RED": "failing",
         "ERROR": "failing", "SKIPPED": "unmeasured"}
LEDGER = "data/health/harness_ledger.jsonl"
CADENCE = ("heavy at the weekly boundary (Sunday, scripts/run_health_checker"
           ".py run_weekly_heavy); a manual run files receipts marked manual "
           "on the same ledger (scripts/run_learner_measurement.py)")
UNCOVERED_WHY = ("no analyzer measures this learner (H32 step 14 names nine; "
                 "the fabric, creation and tester analyzers cover four)")


class _Outcome:
    """The one attribute lesson_word reads — so the estate's fold runs on
    ledger rows without re-hydrating a CheckReceipt."""
    __slots__ = ("outcome",)

    def __init__(self, outcome: str) -> None:
        self.outcome = outcome


def read_ledger(path: str) -> Optional[List[dict]]:
    """Raw rows, ledger order; None when the store is absent or unreadable
    (a stated absence, never an empty fold)."""
    if not os.path.exists(path):
        return None
    rows: List[dict] = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh):
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(r, dict):
                    rows.append(r)
    except OSError:
        return None
    return rows


def _parse(row: dict):
    """(group, question) for a five-question H32 receipt, else None. The
    stage receipts (H32.<loop>.stage3_filling ...) are NOT answers and are
    never counted here — they have their own surface (L.loops)."""
    qid = str(row.get("question_id", ""))
    parts = qid.split(".")
    if len(parts) != 3 or parts[0] != "H32" or parts[2] not in QUESTIONS:
        return None
    return parts[1], parts[2]


def fold(rows: List[dict]) -> dict:
    """The cards from ledger rows (order = ledger order)."""
    by: Dict[str, List[tuple]] = {g[0]: [] for g in GROUPS}
    for r in rows:
        p = _parse(r)
        if p and p[0] in by and r.get("run_on"):
            by[p[0]].append((p[1], r))
    cards = []
    for key, label, crew, spec in GROUPS:
        rs = by[key]
        if not rs:
            cards.append({
                "key": key, "label": label, "crew": crew,
                "spec_learners": list(spec), "day": None,
                "answers": {q: {"st": "unmeasured",
                                "detail": "no H32 receipt for this learner "
                                          "on the harness ledger",
                                "on": None, "component": None,
                                "manual": False} for q in QUESTIONS},
                "word": "not graded", "measured": 0, "unmeasured": 5})
            continue
        day = max(str(r.get("run_on")) for _, r in rs)
        last: Dict[str, dict] = {}
        for q, r in rs:
            if str(r.get("run_on")) == day:
                last[q] = r             # ledger order: the last one wins
        answers = {}
        for q in QUESTIONS:
            r = last.get(q)
            if r is None:
                answers[q] = {"st": "unmeasured",
                              "detail": f"no receipt on {day}: the analyzer "
                                        "does not name this question",
                              "on": day, "component": None, "manual": False}
            else:
                answers[q] = {
                    "st": STATE.get(str(r.get("outcome")), "unmeasured"),
                    "detail": str(r.get("detail", "")),
                    "on": day,
                    "component": r.get("component_label"),
                    "manual": str(r.get("inputs_note", ""))
                    .startswith("manual")}
        word = lesson_word([_Outcome(str(last[q].get("outcome")))
                            for q in QUESTIONS if q in last])
        measured = sum(1 for q in QUESTIONS
                       if answers[q]["st"] != "unmeasured")
        cards.append({"key": key, "label": label, "crew": crew,
                      "spec_learners": list(spec), "day": day,
                      "answers": answers, "word": word,
                      "measured": measured, "unmeasured": 5 - measured})
    covered = {s for g in GROUPS for s in g[3]}
    uncovered = [{"name": n, "why": UNCOVERED_WHY}
                 for n in LEARNERS if n not in covered]
    days = [c["day"] for c in cards if c["day"]]
    return {"day": max(days) if days else None,
            "cadence": CADENCE,
            "questions": list(QUESTION_WORDS),
            "cards": cards,
            "unmeasured_learners": uncovered,
            "note": ("newest heavy day per learner; last receipt per "
                     "question in ledger order; SKIPPED and absent are "
                     "unmeasured, never fine; the word is the estate's "
                     "lesson_word fold")}


def binary(cards_obj: Optional[dict]) -> list:
    """The contract's ``learners`` rows (CR-015): a row only when ALL FIVE
    answers are measured; 1 iff the answer is fine. Derived from the same
    fold so the binary key can never disagree with the cards."""
    out = []
    for c in (cards_obj or {}).get("cards") or []:
        if c.get("measured") == 5:
            out.append([c["label"],
                        [1 if c["answers"][q]["st"] == "fine" else 0
                         for q in QUESTIONS]])
    return out


def project(root: str = ".") -> dict:
    """``L.learnerCards``; an absent or unreadable ledger is a STATED
    absence (SLICE names the key), never an omitted one."""
    rows = read_ledger(os.path.join(root, LEDGER))
    if rows is None:
        return {"day": None, "cadence": CADENCE,
                "questions": list(QUESTION_WORDS), "cards": [],
                "unmeasured_learners": [{"name": n, "why": UNCOVERED_WHY}
                                        for n in LEARNERS],
                "note": "absent - no harness ledger under data/health; no "
                        "report card is invented"}
    return fold(rows)
