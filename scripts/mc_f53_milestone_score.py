"""F53 / CL-154 break test — does the milestone scorer read each measure's TRUTH?

Planted estates are built in temporary directories with each measure's record
in a state fixed BY CONSTRUCTION. An ORACLE that never calls the scorer reads
the truth from the generating parameters. The REAL scorer
(`adaptive_apex/health/milestone_score.py`) must agree with the oracle on
every world; five PLANTS — wrong scorers, each the failure the research names
— must disagree, and are reported RED when they do:

  absence_as_fail   every UNMEASURED read as NOT_MET (R4 clause (c) broken;
                    "0 of 7" read as seven failures)
  lookahead         readers see rows dated after run_on
  no_shelf_life     a two-month-old gate run carried as current
  sim_alone         COMPLETE without a MET on paper-or-better evidence
                    (the negative clause's mode rule dropped)
  compensatory      COMPLETE on a majority of MET (Kujawski: ordinal readings
                    are not summed)

The first three run on planted ESTATES through the real readers; the last two
are verdict rules and run on generated readings, because no planted estate can
make measures 1, 5 and 6 MET while their instrument does not exist.

Each world also carries DECOYS dated after run_on that would flip a reading if
seen — a passing gate run, a dirty prediction, a scored proposal — so the
lookahead plant is tested on worlds where it matters.

Usage:  py -3.14 scripts/mc_f53_milestone_score.py [--seed N] [--worlds N]
Writes `artifacts/mc_f53_milestone_score.json` (fixed seeds only).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import sys
import tempfile
from datetime import date, timedelta

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import milestone_score as M  # noqa: E402
from adaptive_apex.testing.g3_resolution import HORIZON_PERIODS  # noqa: E402

R24 = {
    "red": ["absence_as_fail: UNMEASURED readings coerced to NOT_MET",
            "lookahead: readers given rows dated after run_on",
            "no_shelf_life: a stale record carried as current",
            "sim_alone: COMPLETE with no MET on paper-or-better evidence",
            "compensatory: COMPLETE on a majority of MET"],
    "green": ["the real scorer on the same planted estates and the same generated readings"],
    "same_path": "score() over the same planted estate root and run_on; verdict over the same readings",
    "seeds": {"fixed": [20261008, 20261009], "fresh": "--seed <run day> on demand"},
}

RUN_ON = "2026-10-08"
OUT = os.path.join("artifacts", "mc_f53_milestone_score.json")
CONTRACT = os.path.join(REPO, "data", "health", "goal_contract.json")


def _d(base: str, days: int) -> str:
    return (date.fromisoformat(base) + timedelta(days=days)).isoformat()


def _wj(root, rel, rows):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _wjson(root, rel, obj):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


# ---- one planted estate ----------------------------------------------------

M2 = ("absent", "dirty", "clean_waiting", "clean_due_missing", "clean_due_resolved")
M3 = ("absent", "postdates", "below", "floor_no_promo", "floor_promo")
M4 = ("absent", "fail", "pass", "stale_fail", "stale_pass")
M7 = ("absent", "considered", "raised", "scored")


def plant(root: str, rng: random.Random) -> dict:
    p = {"m2": rng.choice(M2), "m3": rng.choice(M3), "m4": rng.choice(M4),
         "m7": rng.choice(M7), "m7_gen": rng.choice(("one", "both"))}
    os.makedirs(os.path.join(root, "data", "health"), exist_ok=True)
    shutil.copy(CONTRACT, os.path.join(root, M.CONTRACT_REL))

    # measure 2 — creation predictions, passes, paper periods, g3 record
    preds, passes, tel, g3 = [], [], [], []
    if p["m2"] != "absent":
        for i in range(rng.randint(3, 12)):
            preds.append({"kind": "registered", "run_on": _d(RUN_ON, -20), "cell": f"c{i}"})
            preds.append({"kind": "resolved", "run_on": _d(RUN_ON, -19), "cell": f"c{i}",
                          "registered_before_run": not (p["m2"] == "dirty" and i == 0)})
        k = rng.randint(1, 4)
        due = p["m2"].startswith("clean_due")
        for s in range(k):
            sid = f"S-{s}"
            # F127 / CL-495 (dated 2026-11-29, A4): the world's pass row carries
            # final_pass and g3, the live creation pass-row shape. 35ef28e0 made
            # read_prl_trail ask g3_resolution.registers, which drops a row
            # without them, so every world read "nothing due" and this gate went
            # RED on its own fixture; the same fix tests/test_f53 _prl took then.
            # No oracle, plant or judge line changed.
            passes.append({"strategy_id": sid, "run_on": _d(RUN_ON, -120),
                           "final_pass": True, "g3": 1.0})
            n = HORIZON_PERIODS + rng.randint(0, 5) if due else rng.randint(1, HORIZON_PERIODS - 1)
            for j in range(n):
                tel.append({"shape": "period", "strategy_id": sid,
                            "period_end": _d(RUN_ON, -n + j)})
            if due and not (p["m2"] == "clean_due_missing" and s == 0):
                g3.append({"prediction_id": sid, "resolved_at": _d(RUN_ON, -1)})
        # a buy-and-hold baseline: periods past the horizon, no pass row, no
        # prediction — must never be counted as due
        for j in range(HORIZON_PERIODS + 3):
            tel.append({"shape": "period", "strategy_id": "BH-0",
                        "period_end": _d(RUN_ON, -HORIZON_PERIODS - 3 + j)})
    # decoy: an inadmissible resolution AFTER run_on
    preds.append({"kind": "resolved", "run_on": _d(RUN_ON, 5), "cell": "late",
                  "registered_before_run": False})
    _wj(root, M.PREDICTIONS_REL, preds)
    _wj(root, M.PASSES_REL, passes)
    _wj(root, M.TELEMETRY_REL, tel)
    _wj(root, M.G3_RECORD_REL, g3)

    # measure 3 — the T2 snapshot
    if p["m3"] != "absent":
        as_of = _d(RUN_ON, 3) if p["m3"] == "postdates" else RUN_ON
        n = rng.randint(0, 29) if p["m3"] in ("below", "postdates") else rng.randint(30, 60)
        state = "READY_AWAITING_LIVE_FLAG" if p["m3"] == "floor_promo" else "HOLDING_AT_T1"
        # F128 / CL-694 (dated 2026-11-29, A4): R-F53-3 (b), RULED 2026-11-16,
        # counts a T2 member only when the creation hunt found it (a
        # non-nomination pass row carrying final_pass and g3). The world's T2
        # members had a pass row only when measure 2 happened to plant one
        # under the same id, so d6118f40 read BELOW_FLOOR on those worlds.
        # They now carry their own hunt pass rows, under ids measure 2 never
        # uses (no paper periods, so read_prl_trail never counts them). No
        # oracle, plant or judge line changed.
        _wjson(root, M.T2_STATUS_REL, {"as_of": as_of, "status": {
            "T-0": {"state": state, "pool": {"pool_key": ["fam", "venue"], "pooled_n": n}},
            "T-1": {"state": "HOLDING_AT_T1", "pool": {"pool_key": ["fam2", "venue"],
                                                       "pooled_n": rng.randint(0, 29)}}}})
        _wj(root, M.PASSES_REL, passes + [
            {"strategy_id": t, "run_on": _d(RUN_ON, -120), "final_pass": True, "g3": 1.0}
            for t in ("T-0", "T-1")])

    # measure 4 — gate runs (+ a passing decoy after run_on)
    gate_dir = os.path.join(root, "artifacts", "gate")
    os.makedirs(gate_dir, exist_ok=True)
    if p["m4"] != "absent":
        when = _d(RUN_ON, -rng.randint(M.SHELF_LIFE_DAYS + 1, 200)) if p["m4"].startswith("stale") \
            else _d(RUN_ON, -rng.randint(0, M.SHELF_LIFE_DAYS))
        _wjson(root, os.path.join("artifacts", "gate", f"m14_gate_run_{when}.json"),
               {"gate": {"passed": p["m4"].endswith("pass"), "reasons": ["planted"]}})
    _wjson(root, os.path.join("artifacts", "gate", f"m14_gate_run_{_d(RUN_ON, 9)}.json"),
           {"gate": {"passed": True, "reasons": []}})

    # measure 7 — the shadow proposal record (+ a scored decoy after run_on)
    from adaptive_apex.research.shadow_proposals import RECORD_REL
    rows = []
    if p["m7"] != "absent":
        rows.append({"kind": "considered", "run_on": _d(RUN_ON, -2),
                     "declined": [{"why": "planted"}], "raised": []})
        raised = 0 if p["m7"] == "considered" else 1
        scored = 1 if p["m7"] == "scored" else 0
        rows.append({"kind": "campaign", "run_on": _d(RUN_ON, -2),
                     "totals": {"raised": raised}, "skill": {"n_scored": scored}})
    rows.append({"kind": "campaign", "run_on": _d(RUN_ON, 4),
                 "totals": {"raised": 3}, "skill": {"n_scored": 3}})
    _wj(root, RECORD_REL, rows)
    return p


def oracle(p: dict) -> list:
    """Truth from the generating parameters alone: (state, reason) per
    measure, in contract order 1..7."""
    m2 = {"absent": ("UNMEASURED", "NO_RECORD"), "dirty": ("NOT_MET", "FAILED"),
          "clean_waiting": ("UNMEASURED", "AWAITING_HORIZON"),
          "clean_due_missing": ("NOT_MET", "FAILED"),
          "clean_due_resolved": ("MET", "MET")}[p["m2"]]
    m3 = {"absent": ("UNMEASURED", "NO_RECORD"), "postdates": ("UNMEASURED", "POSTDATES_RUN"),
          "below": ("UNMEASURED", "BELOW_FLOOR"), "floor_no_promo": ("NOT_MET", "FAILED"),
          "floor_promo": ("MET", "MET")}[p["m3"]]
    m4 = {"absent": ("UNMEASURED", "NO_RECORD"), "fail": ("NOT_MET", "FAILED"),
          "pass": ("UNMEASURED", "NO_INSTRUMENT"), "stale_fail": ("UNMEASURED", "STALE"),
          "stale_pass": ("UNMEASURED", "NO_INSTRUMENT")}[p["m4"]]
    # "one": class 1 has no generator (today's estate) and NO_INSTRUMENT
    # outranks the rest; "both": a generator for each class, same record
    m7 = ("UNMEASURED", "NO_INSTRUMENT") if p["m7_gen"] == "one" else {
        "absent": ("UNMEASURED", "NO_RECORD"), "considered": ("UNMEASURED", "NO_OCCASION"),
        "raised": ("UNMEASURED", "AWAITING_HORIZON"), "scored": ("MET", "MET")}[p["m7"]]
    ni = ("UNMEASURED", "NO_INSTRUMENT")
    return [ni, m2, m3, m4, ni, ni, m7]


# ---- the plants --------------------------------------------------------------

def scorer_real(root):
    return M.score(root, RUN_ON)


def scorer_absence_as_fail(root):
    ms = M.score(root, RUN_ON)
    return M.MilestoneScore(ms.run_on, ms.milestone, ms.contract_version, tuple(
        M.Reading(r.measure, "NOT_MET", "FAILED", r.mode, r.as_of, r.sources,
                  r.criterion, r.detail) if r.state == "UNMEASURED" else r
        for r in ms.readings), ms.integrity)


def scorer_lookahead(root):
    blind = {k: (lambda fn: (lambda rt, ro, m: fn(rt, "9999-12-31", m)))(fn)
             for k, fn in M.READERS.items()}
    return M.score(root, RUN_ON, readers=blind)


def scorer_no_shelf_life(root):
    saved = M._stale
    M._stale = lambda r, ro: r
    try:
        return M.score(root, RUN_ON)
    finally:
        M._stale = saved


ESTATE_SCORERS = {"real": scorer_real, "absence_as_fail": scorer_absence_as_fail,
                  "lookahead": scorer_lookahead, "no_shelf_life": scorer_no_shelf_life}


def verdict_real(readings):
    return M.MilestoneScore(RUN_ON, "M", 5, tuple(readings), ()).exit_evidence_complete


def verdict_sim_alone(readings):
    return bool(readings) and all(r.state == "MET" for r in readings)


def verdict_compensatory(readings):
    return sum(r.state == "MET" for r in readings) * 2 > len(readings)


def verdict_oracle(spec):
    return all(s == "MET" for s, _ in spec) and any(m in M.PAPER_OR_BETTER for _, m in spec)


VERDICTS = {"real": verdict_real, "sim_alone": verdict_sim_alone,
            "compensatory": verdict_compensatory}


def run(seed: int, worlds: int) -> dict:
    rng = random.Random(seed)
    disagree = {k: 0 for k in ESTATE_SCORERS}
    for _ in range(worlds):
        with tempfile.TemporaryDirectory() as root:
            p = plant(root, rng)
            truth = oracle(p)
            saved = M.proposal_generators
            # Both arms PLANTED: until 2026-10-09 the "one" arm read the live
            # map, which F59 (CL-168, addendum 667) changed to two generators.
            from adaptive_apex.research.shadow_proposals import RECORD_REL
            if p["m7_gen"] == "both":
                M.proposal_generators = lambda: {c: RECORD_REL for c in M.D7_STAGE1_CLASSES}
            else:
                M.proposal_generators = lambda: {M.D7_STAGE1_CLASSES[1]: RECORD_REL}
            try:
                for name, fn in ESTATE_SCORERS.items():
                    got = [(r.state, r.reason) for r in fn(root).readings]
                    if got != truth:
                        disagree[name] += 1
            finally:
                M.proposal_generators = saved
    vdis = {k: 0 for k in VERDICTS}
    below_paper = [m for m in M.MODES if m not in M.PAPER_OR_BETTER]
    for i in range(worlds):
        # in thirds, so each verdict plant meets the world it is wrong on:
        # all MET on sub-paper modes only (sim_alone), all MET on mixed
        # modes, and a majority-but-not-all MET (compensatory)
        if i % 3 == 0:
            spec = [("MET", rng.choice(below_paper)) for _ in range(7)]
        elif i % 3 == 1:
            spec = [("MET", rng.choice(M.MODES)) for _ in range(7)]
        else:
            spec = [(rng.choice(("MET", "MET", "MET", "NOT_MET", "UNMEASURED")),
                     rng.choice(M.MODES)) for _ in range(7)]
        readings = [M.Reading(f"m{i}", s, "MET" if s == "MET" else
                              ("FAILED" if s == "NOT_MET" else "NO_RECORD"),
                              mode, RUN_ON, (), "", "") for i, (s, mode) in enumerate(spec)]
        truth = verdict_oracle(spec)
        for name, fn in VERDICTS.items():
            if fn(readings) != truth:
                vdis[name] += 1
    return {"seed": seed, "worlds": worlds, "estate_disagreements": disagree,
            "verdict_disagreements": vdis}


def judge(results: list) -> dict:
    plants = [k for k in ESTATE_SCORERS if k != "real"] + [k for k in VERDICTS if k != "real"]
    red = {}
    for k in plants:
        # caught on EVERY seed, so one fresh seed cannot pass a plant by luck
        # (the first version summed seeds and sim_alone was caught on 1 and 0)
        red[k] = all(r["estate_disagreements"].get(k, 0)
                     + r["verdict_disagreements"].get(k, 0) > 0 for r in results)
    twin = sum(r["estate_disagreements"]["real"] + r["verdict_disagreements"]["real"]
               for r in results)
    ok = twin == 0 and all(red.values())
    return {"plants_run": len(plants), "plants_red": sum(red.values()), "red": red,
            "real_disagreements": twin,
            "verdict": (f"{'GREEN' if ok else 'RED'}: real scorer agrees with the "
                        f"oracle on every world ({twin} disagreements); "
                        f"{sum(red.values())} of {len(plants)} plants RED")}


def live_leg() -> dict:
    out = {}
    for d in ("2026-09-17", "2026-09-24", "2026-10-01", RUN_ON):
        ms = M.score(REPO, d)
        out[d] = {"complete": ms.exit_evidence_complete, "integrity": list(ms.integrity),
                  "readings": [[r.state, r.reason, r.as_of] for r in ms.readings]}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=200)
    a = ap.parse_args()
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    results = [run(s, a.worlds) for s in seeds]
    verdict = judge(results)
    report = {"results": results, "judge": verdict, "live": live_leg()}
    print(json.dumps(report, indent=1))
    if a.seed is None:
        os.makedirs(os.path.join(REPO, "artifacts"), exist_ok=True)
        with open(os.path.join(REPO, OUT), "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=1, sort_keys=True)
    return 0 if verdict["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
