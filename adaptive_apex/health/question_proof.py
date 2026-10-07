"""CL-20, the general form — has each of the checker's OWN questions ever
been shown able to come out the other way?

THE GAP, NAMED BEFORE THE BUILD (R3). CL-20 found the estate *"never asks
whether a check has ever come out the other way"*. The door half is built:
`HC.door.tally` names a gate with no rejection on record, and the benchmark
plants K01. The CHECKER'S questions were never asked it. Measured 2026-10-07
on the harness ledger (21,066 receipts over 32 run days): 46 questions read
GREEN on every one of at least 14 nights, and across the benchmark's 357
planted rows only 18 questions ever went non-GREEN under a plant. A question
that cannot fail is indistinguishable from a healthy one in every surface the
checker produces, which is CL-20's sentence aimed one level up.

WHAT THIS DOES. Per question on the harness ledger, from two records:

  PLANTED     flipped to RED or AMBER (or "would read" either, in shadow)
              under a benchmark plant the benchmark graded CAUGHT, NOTICED
              or SHADOW. That is a fault planted and a verdict changed, which
              is discrimination evidence (mutation-testing literature: Jia &
              Harman 2011, Just et al. 2014). INDISCRIMINATE rows are not
              counted: a plant that moves everything proves nothing about one
              question (Papadakis et al. 2019).
  FIRED_LIVE  RED or AMBER on the live ledger, never under a plant. It came
              out the other way, but a live flip may be a false alarm, so this
              is weaker than PLANTED and named apart.
  UNPROVEN    a verdict on record (GREEN at least once), never RED or AMBER
              live, never flipped by a plant. "Unproven", never "broken": a
              healthy monitor is also always GREEN. Statistical process
              control puts a 3-sigma chart's 14 clean nights at ~96%, a
              likelihood ratio of ~1.04 against a dead one. So a streak is
              not evidence, and only a plant can move a question out of this
              state. Whether any plant was AIMED at it is not recorded; the
              benchmark plants by class, not by question.
  NO_VERDICT  never GREEN, RED or AMBER: only SKIPPED, ERROR or ABSENT. It
              has never answered at all, which is a different finding.

SKIPPED and ERROR are never counted as coming out the other way. A shadow
receipt's capped SKIPPED counts only where its own detail says what it
"would read".

THE RECEIPT. `HC.discrimination.questions`, CORRECT lens, component 50
(Harness itself). It is AMBER when any question is UNPROVEN, which is a
standing coverage statement about the checker's own evidence, never a claim
about one question. It is born in SHADOW (research/R-F20-health-estate.md:
alarm-fatigue literature and SPC both say a per-question alarm on a GREEN
streak is noise), so it reads SKIPPED with what it would say, and it files
nothing.

NOT DONE HERE, NAMED. The honest per-question proof is a plant aimed at each
UNPROVEN question's own condition, with that question's false-alarm rate on a
healthy copy beside it: power at a controlled size. That is pre-registered
(grade E) and is the next work, not this act.

DETERMINISM: pure reads of two append-only records; no clock, no randomness.
"""

from __future__ import annotations

import json
import os
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Optional, Tuple

from .ledger import CheckReceipt

QUESTION = "HC.discrimination.questions"
COMPONENT = (50, "Harness itself")
LEDGER = os.path.join("data", "health", "harness_ledger.jsonl")
HISTORY = os.path.join("artifacts", "health_benchmark", "history.jsonl")

#: benchmark grades whose evidence counts as a planted flip (benchmark.py's own
#: vocabulary). INDISCRIMINATE is excluded by the research (a plant that moves
#: everything), MISSED by definition.
PLANT_GRADES = frozenset({"CAUGHT", "NOTICED", "SHADOW"})
_EVIDENCE = re.compile(r"receipt [A-Z_]+/\d+/([A-Za-z0-9_.\-]+) (GREEN|AMBER|RED|ERROR|SKIPPED|ABSENT)"
                       r"(?::\s*(.*))?", re.S)
_WOULD = re.compile(r"would read (amber|red)", re.I)

PLANTED, FIRED_LIVE, UNPROVEN, NO_VERDICT = "PLANTED", "FIRED_LIVE", "UNPROVEN", "NO_VERDICT"


@dataclass(frozen=True)
class Reading:
    question: str
    state: str
    nights: int              # distinct run days the question was asked
    outcomes: Tuple[Tuple[str, int], ...]
    live_flips: int          # nights RED or AMBER (or would-read) live
    planted_flips: int       # benchmark rows that flipped it


def flipped(outcome: str, detail: str = "") -> bool:
    """Did this receipt come out the other way? RED/AMBER, or a shadow's
    capped SKIPPED whose detail says it would read one."""
    if outcome in ("RED", "AMBER"):
        return True
    return outcome == "SKIPPED" and bool(_WOULD.search(detail or ""))


def planted_flips(history_rows: Iterable[Mapping]) -> Counter:
    out: Counter = Counter()
    for h in history_rows:
        for row in h.get("rows") or []:
            if row.get("grade") not in PLANT_GRADES:
                continue
            hit = set()
            for e in row.get("evidence") or []:
                for q, o, rest in _EVIDENCE.findall(e):
                    if flipped(o, rest):
                        hit.add(q)
            for q in hit:
                out[q] += 1
    return out


def read_questions(ledger_rows: Iterable[Mapping], history_rows: Iterable[Mapping],
                   exclude: Iterable[str] = (QUESTION,)) -> List[Reading]:
    skip = set(exclude)
    nights: Dict[str, set] = defaultdict(set)
    outs: Dict[str, Counter] = defaultdict(Counter)
    live: Dict[str, set] = defaultdict(set)
    for r in ledger_rows:
        q = r.get("question_id")
        if not q or q in skip:
            continue
        nights[q].add(r.get("run_on"))
        o = str(r.get("outcome"))
        outs[q][o] += 1
        if flipped(o, str(r.get("detail") or "")):
            live[q].add(r.get("run_on"))
    planted = planted_flips(history_rows)
    out = []
    for q in sorted(nights):
        c = outs[q]
        if planted.get(q):
            state = PLANTED
        elif live[q]:
            state = FIRED_LIVE
        elif c.get("GREEN"):
            state = UNPROVEN
        else:
            state = NO_VERDICT
        out.append(Reading(q, state, len(nights[q]), tuple(sorted(c.items())),
                           len(live[q]), planted.get(q, 0)))
    return out


def _jsonl(path: str) -> List[dict]:
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def receipt_from(run_on: str, readings: List[Reading], shadow: bool = False,
                 note: str = "") -> CheckReceipt:
    note = note or f"{LEDGER}; {HISTORY}"
    by = Counter(r.state for r in readings)
    counts = ", ".join(f"{k} {by.get(k, 0)}" for k in (PLANTED, FIRED_LIVE, UNPROVEN, NO_VERDICT))
    unproven = sorted((r for r in readings if r.state == UNPROVEN), key=lambda r: (-r.nights, r.question))
    if not readings:
        return CheckReceipt(run_on=run_on, checker="CORRECT", component_no=COMPONENT[0],
                            component_label=COMPONENT[1], question_id=QUESTION, outcome="SKIPPED",
                            seed=None, inputs_note=note,
                            detail="UNMEASURED — no receipts on the harness ledger to read")
    if unproven:
        outcome = "AMBER"
        head = (f"{len(unproven)} of {len(readings)} questions have NO discrimination evidence on "
                f"record — never RED or AMBER live, never flipped by a plant: UNPROVEN, not broken "
                f"(a GREEN streak is not evidence either way). Longest-asked: "
                + "; ".join(f"{r.question} ({r.nights} nights)" for r in unproven[:15]))
    else:
        outcome = "GREEN"
        head = "every question on the ledger has come out the other way, live or under a plant"
    detail = f"{head} || {counts}; a plant aimed at each UNPROVEN question is the proof owed (not built)"
    if shadow and outcome == "AMBER":
        outcome, detail = ("SKIPPED", "SHADOW — not adopted by the detector gate, so not raised; "
                           "it would read AMBER: " + detail)
    return CheckReceipt(run_on=run_on, checker="CORRECT", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def question_proof_receipt(run_on: str, repo: str = ".",
                           shadow: bool = False) -> Tuple[CheckReceipt, List[Reading]]:
    led = os.path.join(repo, LEDGER)
    hist = os.path.join(repo, HISTORY)
    readings = read_questions(_jsonl(led), _jsonl(hist))
    note = f"{LEDGER} (receipts before tonight's); {HISTORY} (planted rows graded {sorted(PLANT_GRADES)})"
    return receipt_from(run_on, readings, shadow, note), readings
