"""MC gate for C3 (charter build order, 2026-09-19): the learner report-card
fold. Random harness ledgers - three learner groups, the five H32 questions
plus stage-receipt noise, several days, duplicates within a day, every
outcome, manual marks - and five invariants:

  I1  per learner group the card's day is the NEWEST day carrying a
      five-question receipt, and every answer is dated that day (an older
      RED never colours the card);
  I2  a SKIPPED receipt, and a question with no receipt on that day, read
      UNMEASURED - never fine, watch or failing;
  I3  within the day the LAST receipt per question in ledger order decides;
  I4  the card's word is the estate's lesson_word over that day's measured
      outcomes, and the binary `learners` row exists iff all five are
      measured, with 1 iff fine;
  I5  a stage receipt (H32.<loop>.stage3_filling ...) never answers a
      question and never dates a card.

Plant: --plant-skip-is-fine maps SKIPPED to fine; the gate must go RED on
I2 (and usually I4).

Usage: python scripts/mc_learner_cards.py [--worlds 300] [--seed 20260919]
       [--plant-skip-is-fine]
"""
from __future__ import annotations

import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health.learning_health import lesson_word           # noqa: E402
from adaptive_apex.reporting import learner_projection as lp          # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant-skip-is-fine: exit 1 on seed 20261003"
    ],
    "green": [
        "the unplanted run over the gate's own worlds: exit 0 on seed 20261003"
    ],
    "same_path": "the gate's own worlds under the as-built rule (green) and the planted rule (red)",
    "seeds": {
        "fixed": [
            20260919
        ],
        "fresh": "--seed 20261003 run on 2026-10-03"
    },
    "derived_by": "tools/r24_run_gates.py --declare, 2026-10-03, measured not declared"
}

GROUPS = [g[0] for g in lp.GROUPS]
DAYS = ["2026-09-06", "2026-09-07", "2026-09-13", "2026-09-19", "2026-09-20"]
OUTCOMES = ["GREEN", "GREEN", "AMBER", "RED", "SKIPPED", "SKIPPED", "ERROR"]
STAGES = ["stage3_filling", "stage4_self", "stage5_cross"]


class _O:
    __slots__ = ("outcome",)

    def __init__(self, o):
        self.outcome = o


def world(rng: random.Random):
    rows = []
    for i in range(rng.randint(0, 60)):
        g = rng.choice(GROUPS + ["other"])
        q = rng.choice(list(lp.QUESTIONS) + STAGES)
        rows.append({"run_on": rng.choice(DAYS), "checker": "DOUBLE_LOOP",
                     "component_no": 8, "component_label": "X",
                     "question_id": f"H32.{g}.{q}",
                     "outcome": rng.choice(OUTCOMES), "seed": None,
                     "inputs_note": rng.choice(["nightly", "manual H32 measurement"]),
                     "detail": f"d{i}", "finding_id": None})
    if rng.random() < 0.2:                       # a foreign row
        rows.append({"run_on": "2026-09-19", "question_id": "Q17.C2",
                     "outcome": "RED", "inputs_note": "n", "detail": "x"})
    return rows


def expected(rows):
    """An independent re-derivation of the fold's answers."""
    out = {}
    for g in GROUPS:
        mine = [(r["question_id"].split(".")[2], r) for r in rows
                if r.get("question_id", "").startswith(f"H32.{g}.")
                and r["question_id"].split(".")[2] in lp.QUESTIONS]
        if not mine:
            out[g] = (None, {q: "unmeasured" for q in lp.QUESTIONS}, "not graded", False)
            continue
        day = max(r["run_on"] for _, r in mine)
        last = {}
        for q, r in mine:
            if r["run_on"] == day:
                last[q] = r["outcome"]
        st = {q: lp.STATE.get(last[q], "unmeasured") if q in last else "unmeasured"
              for q in lp.QUESTIONS}
        word = lesson_word([_O(last[q]) for q in lp.QUESTIONS if q in last])
        allfive = all(st[q] != "unmeasured" for q in lp.QUESTIONS)
        out[g] = (day, st, word, allfive)
    return out


def check(rows, fold):
    obj = fold(rows)
    exp = expected(rows)
    cards = {c["key"]: c for c in obj["cards"]}
    assert set(cards) == set(GROUPS), "a card per ledger group, always"
    rows_bin = {r[0]: r[1] for r in lp.binary(obj)}
    for g in GROUPS:
        day, st, word, allfive = exp[g]
        c = cards[g]
        assert c["day"] == day, f"I1/I5 {g} day {c['day']} != {day}"
        for q in lp.QUESTIONS:
            a = c["answers"][q]
            assert a["on"] == day or day is None, f"I1 {g}.{q} dated {a['on']} not {day}"
            assert a["st"] == st[q], f"I2/I3 {g}.{q} {a['st']} != {st[q]}"
            assert a["st"] in ("fine", "watch", "failing", "unmeasured")
        assert c["word"] == word, f"I4 {g} word {c['word']} != {word}"
        assert (c["label"] in rows_bin) == allfive, f"I4 {g} binary row presence"
        if allfive:
            assert rows_bin[c["label"]] == [1 if st[q] == "fine" else 0 for q in lp.QUESTIONS]
        assert set(c["answers"]) == set(lp.QUESTIONS), "I5 no stage question answers"


def planted_fold(rows):
    saved = dict(lp.STATE)
    lp.STATE["SKIPPED"] = "fine"
    try:
        return lp.fold(rows)
    finally:
        lp.STATE.clear()
        lp.STATE.update(saved)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20260919)
    ap.add_argument("--plant-skip-is-fine", action="store_true")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    fold = planted_fold if a.plant_skip_is_fine else lp.fold
    fails = []
    for w in range(a.worlds):
        rows = world(rng)
        try:
            check(rows, fold)
        except AssertionError as ex:
            fails.append((w, str(ex)))
    if fails:
        for w, m in fails[:8]:
            print(f"world {w}: {m}")
        print(f"MC RED - {len(fails)} of {a.worlds} worlds violate an invariant "
              f"(seed {a.seed}{', planted' if a.plant_skip_is_fine else ''})")
        return 1
    print(f"MC GREEN - seed {a.seed}, {a.worlds} worlds: I1 newest-day, I2 "
          "skipped/absent-unmeasured, I3 last-wins, I4 word+binary, I5 stage-noise hold")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
