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

*Dated note, 2026-11-19 (CL-812, F20, session A8; research/R-CL812-aimed-plants.md, pre-registered
ba1ecb9f):* the "NOT DONE HERE" paragraph above is now BUILT in `adaptive_apex/health/aimed_plants.py`
and `scripts/run_aimed_plants.py`, with one correction of its unit: 721 of the 897 UNPROVEN ids measured
2026-11-19 are INSTANCES of two code paths (`H38a.chain.{oid}`, `ARCH.append_only.{store}`), so the proof
is per FAMILY (`aimed_plants.family_of`). This receipt now reads the aimed record
(`artifacts/aimed_plants/history.jsonl`): an UNPROVEN id whose family's NEWEST aimed run is PROVEN is
reported as covered by its family and is not listed, so a new instance of a proven condition is proven on
arrival (provisional R-CL812-1). Each family's control-copy false-alarm count is printed beside it,
never graded. And the benchmark's MISSED classes are printed as a standing HUNT LIST
(`aimed_plants.hunt_list`): open until a later run grades the class CAUGHT or NOTICED.

*Dated note, 2026-12-21 (F20 / CL-1273, CL-1214, session A12; PROVISIONAL R-CL1214-1, research/
R-CL1214-1-benchmark-cadence-four-steps.md):* PLANTED above read "flipped under a benchmark plant" of ANY age, so
17 of 19 PLANTED questions rested on plants 78-80 days old, and a class MISSED later (K03, 2026-11-30) kept its
earlier flips. `question_proof_receipt` now reads the history through `benchmark_cadence.current_rows`: per
class, only its NEWEST judged run on the live stores (`benchmark.on_live_stores`), and only within
`benchmark_cadence.EVIDENCE_BOUND_DAYS` of `run_on`; the aimed-family cover takes the same bound
(`aimed_current`). A question whose proof lapses reads UNPROVEN again, so the aimed-plant hunt aims at it.
`read_questions` and `planted_flips` are unchanged and still count whatever rows they are given.

DETERMINISM: pure reads of three append-only records; no clock, no randomness.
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
#: CL-812: one row per (run, family, seed) written by scripts/run_aimed_plants.py
AIMED_HISTORY = os.path.join("artifacts", "aimed_plants", "history.jsonl")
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


def aimed_families(aimed_rows: Iterable[Mapping]) -> Dict[str, dict]:
    """CL-812: each family's NEWEST aimed row (file order), keyed by family."""
    out: Dict[str, dict] = {}
    for r in aimed_rows:
        if r.get("family"):
            out[str(r["family"])] = dict(r)
    return out


def _family_text(readings: List[Reading], aimed: Mapping[str, dict], hunt: Optional[List[dict]]) -> str:
    from .aimed_plants import family_of
    fam_unproven: Counter = Counter(family_of(r.question) for r in readings if r.state == UNPROVEN)
    parts = [f"by FAMILY (CL-812): {len(fam_unproven)} families hold an UNPROVEN id"]
    if aimed:
        parts.append("aimed: " + "; ".join(
            f"{f} {a.get('verdict')} (target {a.get('target_flipped')}, others {a.get('others_flipped')}, "
            f"control false alarms {a.get('control_alarms')}, seed {a.get('seed')}, {a.get('run_on')})"
            for f, a in sorted(aimed.items())))
    else:
        parts.append(f"aimed: none on record ({AIMED_HISTORY})")
    if hunt is not None:
        parts.append("hunt list, MISSED and never found since: " + ("; ".join(
            f"{e['klass']} ({e['plants_missed']} plants missed, {e['first_missed']}..{e['last_missed']})"
            for e in hunt) if hunt else "empty"))
    return " || ".join(parts)


def receipt_from(run_on: str, readings: List[Reading], shadow: bool = False,
                 note: str = "", aimed: Optional[Mapping[str, dict]] = None,
                 hunt: Optional[List[dict]] = None) -> CheckReceipt:
    from .aimed_plants import family_of
    note = note or f"{LEDGER}; {HISTORY}"
    aimed = aimed or {}
    by = Counter(r.state for r in readings)
    counts = ", ".join(f"{k} {by.get(k, 0)}" for k in (PLANTED, FIRED_LIVE, UNPROVEN, NO_VERDICT))
    covered = {f for f, a in aimed.items() if a.get("verdict") == "PROVEN"}
    unproven = sorted((r for r in readings if r.state == UNPROVEN and family_of(r.question) not in covered),
                      key=lambda r: (-r.nights, r.question))
    n_cov = sum(1 for r in readings if r.state == UNPROVEN and family_of(r.question) in covered)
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
    detail = (f"{head} || {counts}; {n_cov} UNPROVEN id(s) covered by an aimed-PROVEN family || "
              + _family_text(readings, aimed, hunt))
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
    hist_rows = _jsonl(hist)
    # F20 / CL-1273, CL-1214 (PROVISIONAL R-CL1214-1): a flip is proof only from its class's NEWEST judged run
    # on the live stores, and only within the evidence bound of tonight (`benchmark_cadence.current_rows`)
    from .benchmark_cadence import EVIDENCE_BOUND_DAYS, aimed_current, current_rows
    readings = read_questions(_jsonl(led), current_rows(hist_rows, run_on))
    note = (f"{LEDGER} (receipts before tonight's); {HISTORY} (planted rows graded {sorted(PLANT_GRADES)}, "
            f"each class's newest live-store run within {EVIDENCE_BOUND_DAYS} days, PROVISIONAL R-CL1214-1)")
    from .aimed_plants import hunt_list
    note += f"; {AIMED_HISTORY} (CL-812 aimed plants, within the same bound)"
    return receipt_from(run_on, readings, shadow, note,
                        aimed=aimed_current(aimed_families(_jsonl(os.path.join(repo, AIMED_HISTORY))), run_on),
                        hunt=hunt_list(hist_rows)), readings
