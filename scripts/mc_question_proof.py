"""MC gate for CL-20's general form — `adaptive_apex/health/question_proof.py`
labels each checker question by its discrimination evidence. Synthetic
ledgers and benchmark histories, one question of each kind per world, the
research's five traps (research/R-F20-health-estate.md §4) planted as twins:

  dead          GREEN every night, never planted           -> UNPROVEN   (RED plant: must be named)
  planted       GREEN live, flipped by a CAUGHT plant      -> PLANTED
  shadow_plant  flipped as "would read AMBER" in a SHADOW row -> PLANTED
  false_alarm   one live AMBER among GREENs                -> FIRED_LIVE (not PLANTED)
  broad_only    flipped only by an INDISCRIMINATE plant    -> UNPROVEN   (trap 3)
  skip_only     SKIPPED / ERROR only                       -> NO_VERDICT (trap 1)
  error_plant   ERROR under a CAUGHT plant, GREEN live     -> UNPROVEN   (trap 1)
  streak        GREEN on 60 nights                         -> UNPROVEN   (SPC: a streak is not evidence)

Three mutants of the rule, each MUST turn the gate RED: one counting SKIPPED
and ERROR as a flip, one counting INDISCRIMINATE plants, one treating a long
GREEN streak as proof.

Usage: py -3.14 scripts/mc_question_proof.py [--seed N]. Exit 0 GREEN.
Writes artifacts/mc_question_proof.json.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import question_proof as qp      # noqa: E402

R24 = {
    "red": ["dead: a question GREEN every night and never planted is named UNPROVEN",
            "broad_only: a flip under an INDISCRIMINATE plant does not prove it",
            "error_plant: an ERROR under a plant does not prove it",
            "streak: 60 GREEN nights do not prove it"],
    "green": ["planted: a CAUGHT plant's flip proves it",
              "shadow_plant: a SHADOW row's would-read AMBER proves it",
              "false_alarm: a live AMBER reads FIRED_LIVE, never UNPROVEN",
              "skip_only: SKIPPED/ERROR only reads NO_VERDICT"],
    "same_path": "one ledger and one benchmark history per world, read once by read_questions",
    "seeds": {"fixed": [20261007, 11], "fresh": "--seed <run day> on demand"},
}

OWED = {"dead": qp.UNPROVEN, "planted": qp.PLANTED, "shadow_plant": qp.PLANTED,
        "false_alarm": qp.FIRED_LIVE, "broad_only": qp.UNPROVEN, "skip_only": qp.NO_VERDICT,
        "error_plant": qp.UNPROVEN, "streak": qp.UNPROVEN}


def _ev(q, outcome, detail="x"):
    return f"receipt CORRECT/50/{q} {outcome}: {detail}"


def world(rng):
    nights = [f"2026-09-{d:02d}" for d in range(1, rng.randint(5, 30))]
    led, rows = [], []
    for kind in OWED:
        q = f"Q{rng.randint(1, 99)}.{kind}"
        span = [f"2026-{8 + i // 28:02d}-{1 + i % 28:02d}" for i in range(60)] if kind == "streak" else nights
        for i, n in enumerate(span):
            o, d = "GREEN", "ok"
            if kind == "skip_only":
                o = rng.choice(["SKIPPED", "ERROR", "ABSENT"])
            elif kind == "false_alarm" and i == len(span) // 2:
                o = "AMBER"
            led.append({"question_id": q, "run_on": n, "outcome": o, "detail": d})
        if kind == "planted":
            rows.append({"grade": "CAUGHT", "evidence": [_ev(q, rng.choice(["RED", "AMBER"]))]})
        elif kind == "shadow_plant":
            rows.append({"grade": "SHADOW", "evidence": [_ev(q, "SKIPPED", "SHADOW — not adopted; it would read AMBER: x")]})
        elif kind == "broad_only":
            rows.append({"grade": "INDISCRIMINATE", "evidence": [_ev(q, "RED")]})
        elif kind == "error_plant":
            rows.append({"grade": "CAUGHT", "evidence": [_ev(q, "ERROR"), _ev(q, "SKIPPED", "UNMEASURED")]})
    rng.shuffle(led)
    return led, [{"rows": rows}]


def run(seed, worlds=300, rule=None):
    rng = random.Random(seed)
    wrong = {}
    for _ in range(worlds):
        led, hist = world(rng)
        got = {r.question.split(".", 1)[1]: r.state for r in (rule or qp.read_questions)(led, hist)}
        for kind, owed in OWED.items():
            if got.get(kind) != owed:
                wrong[kind] = wrong.get(kind, 0) + 1
    return {"seed": seed, "worlds": worlds, "verdict": "GREEN" if not wrong else "RED", "wrong": wrong}


# ---- mutants: each is a way the rule could be wrong; the gate must go RED
def _m_skip_counts(led, hist):
    saved = qp.flipped
    qp.flipped = lambda o, d="": o in ("RED", "AMBER", "SKIPPED", "ERROR")
    try:
        return qp.read_questions(led, hist)
    finally:
        qp.flipped = saved


def _m_broad_counts(led, hist):
    saved = qp.PLANT_GRADES
    qp.PLANT_GRADES = saved | {"INDISCRIMINATE"}
    try:
        return qp.read_questions(led, hist)
    finally:
        qp.PLANT_GRADES = saved


def _m_streak_proves(led, hist):
    out = []
    for r in qp.read_questions(led, hist):
        if r.state == qp.UNPROVEN and r.nights >= 14:
            r = qp.Reading(r.question, qp.PLANTED, r.nights, r.outcomes, r.live_flips, r.planted_flips)
        out.append(r)
    return out


MUTANTS = {"skipped_and_error_count_as_flips": _m_skip_counts,
           "indiscriminate_plants_count": _m_broad_counts,
           "a_long_green_streak_proves": _m_streak_proves}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, action="append")
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    runs = [run(s) for s in seeds]
    mutants = {n: run(seeds[0], 60, f)["verdict"] for n, f in MUTANTS.items()}
    blind = [n for n, v in mutants.items() if v != "RED"]
    verdict = "GREEN" if all(r["verdict"] == "GREEN" for r in runs) and not blind else "RED"
    planted = len(R24["red"])
    rec = {"gate": "mc_question_proof", "verdict": verdict, "runs": runs,
           "mutants_must_be_red": mutants,
           "verdict_line": f"{verdict}: {sum(r['worlds'] for r in runs)} worlds x {len(OWED)} kinds "
                           f"({planted} RED plants, {len(R24['green'])} GREEN twins); "
                           f"{len(MUTANTS) - len(blind)} of {len(MUTANTS)} mutants RED"}
    (REPO / "artifacts" / "mc_question_proof.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(rec["verdict_line"])
    for r in runs:
        if r["wrong"]:
            print("  wrong:", r)
    print("  mutants:", mutants)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
