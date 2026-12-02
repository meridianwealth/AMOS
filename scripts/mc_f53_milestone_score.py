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
M7 = ("absent", "considered", "raised", "below", "scored", "failed")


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

    # measure 7 — each D7 Stage-1 class's proposal record, in Rule A's shape.
    # ~~one `campaign` row carrying `skill.n_scored`~~ *(struck 2026-12-02, F53 /
    # CL-828, session A8: that was the STRUCK reader's input; Rule A (84c4265d,
    # ledger 03c8f3b0) reads `raised`/`resolved` rows and scores each proposal's
    # own claim, so every "scored" world read NO_OCCASION and every "raised"
    # world the same. research/R-F53-CL825-CL828-rule-a-reader-and-gate.md.)*
    # The same state is planted in BOTH classes, each in its own store, with a
    # decoy after run_on that flips the reading if seen.
    for cls in (0, 1):
        _wj(root, M7_REL[cls], m7_rows(p["m7"], cls, rng))
    return p


#: the planted store of each D7 Stage-1 class, in D7_STAGE1_CLASSES order
M7_REL = ("data/loop_state/bg_regime_proposals.jsonl", "data/loop_state/bg_proposals.jsonl")


def _m7_pair(cls: int, pid: str, raised_on: str, resolved_on, outcome):
    """One proposal: its raised row, and its resolved row when `resolved_on`
    is given. `outcome` is "win" or "loss" on the class's OWN claim
    (milestone_score.regime_claim / universe_claim). Horizon = the resolution
    day (or 3 days before run_on for an open one); the window, 63 bars, is long
    enough that no open proposal is ever past its S4 bound here."""
    ht = date.fromisoformat((resolved_on or _d(RUN_ON, -3))[:10]).toordinal()
    raised = {"kind": "raised", "proposal_id": pid, "run_on": raised_on,
              "horizon_tick": ht, "horizon_bars": 63}
    if cls == 0:
        raised["declared_share"] = 0.10
        scores = {"no_change": {"actual_share": 0.20},
                  "if_applied": {"actual_share": 0.12 if outcome == "win" else 0.30}}
    else:
        raised["forecasts"] = {"if_applied": {"passes_floor": 3}}
        scores = {"if_applied": {"class": "AS_EXPECTED" if outcome == "win" else "WORSE",
                                 "passes_floor": 3}}
    out = [raised]
    if resolved_on:
        out.append({"kind": "resolved", "proposal_id": pid, "run_on": resolved_on,
                    "scores": scores})
    return out


def m7_rows(state: str, cls: int, rng: random.Random) -> list:
    """A class record in `state`, every row dated within 60 days of RUN_ON
    (inside the shelf life), one sweep date per occasion. Truth by
    construction (oracle): absent NO_RECORD; considered NO_OCCASION; raised
    (one due, unresolved, inside its bound) AWAITING_HORIZON; below (1-4
    occasions) BELOW_FLOOR; scored (5-8 occasions, at most one lost: sign test
    p >= 0.11) MET; failed (5-8 occasions, all lost: p <= 0.031) NOT_MET.

    *Dated note, 2026-12-02 (F53 / CL-825, R-CL825-2 RULED by Hussain, "yes",
    ledger addendum 1540, built PROVISIONAL; session A12):* ~~raised = one due
    proposal, unresolved, with no observed occasion~~. Rule A's reader now
    waits on an open proposal only where, counted a LOSS, it could tip Rule A,
    and reads the floor first, so that world would read BELOW_FLOOR and the
    AWAITING_HORIZON path would go unplanted. "raised" is now six observed
    occasions, one won and five lost (p 0.109, not significantly worse), and
    two due proposals still inside their wait, each applied by hand on its
    sweep date (so a universe claim can count), which counted LOSSES make it
    p 0.035: truth by construction AWAITING_HORIZON, under the old reader and
    the new alike."""
    rows = []
    if state != "absent":
        rows.append({"kind": "considered", "run_on": _d(RUN_ON, -40), "raised": []})
    if state == "raised":
        for i in range(6):
            rows += _m7_pair(cls, f"P{cls}-{i}", _d(RUN_ON, -50 + 5 * i), _d(RUN_ON, -45 + 5 * i),
                             "win" if i == 0 else "loss")
        for j, pid in enumerate((f"P{cls}-open", f"P{cls}-open2")):
            rows += _m7_pair(cls, pid, _d(RUN_ON, -10 + j), None, None)
            if cls == 1:
                rows.append({"kind": "decided", "proposal_id": pid, "run_on": _d(RUN_ON, -10 + j),
                             "on": _d(RUN_ON, -10 + j), "disposition": "applied_by_hand"})
    elif state in ("below", "scored", "failed"):
        n = rng.randint(1, 4) if state == "below" else rng.randint(5, 8)
        lost = n if state == "failed" else (rng.randint(0, 1) if state == "scored" else rng.randint(0, n))
        for i in range(n):
            rows += _m7_pair(cls, f"P{cls}-{i}", _d(RUN_ON, -50 + 5 * i), _d(RUN_ON, -45 + 5 * i),
                             "loss" if i < lost else "win")
    # decoys after RUN_ON: six lost occasions (NOT_MET if seen), and the open
    # proposal's resolution (it would stop AWAITING_HORIZON if seen)
    for i in range(6):
        rows += _m7_pair(cls, f"D{cls}-{i}", _d(RUN_ON, 1 + i), _d(RUN_ON, 1 + i), "loss")
    if state == "raised":
        for pid in (f"P{cls}-open", f"P{cls}-open2"):
            rows.append({"kind": "resolved", "proposal_id": pid, "run_on": _d(RUN_ON, 2),
                         "scores": _m7_pair(cls, "x", RUN_ON, RUN_ON, "win")[1]["scores"]})
    return rows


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
    # a class that FAILS Rule A is a failure observed: NOT_MET whatever the
    # other class reads, NO_INSTRUMENT included (read_adaptation_record's order)
    m7 = ("NOT_MET", "FAILED") if p["m7"] == "failed" else \
        ("UNMEASURED", "NO_INSTRUMENT") if p["m7_gen"] == "one" else {
        "absent": ("UNMEASURED", "NO_RECORD"), "considered": ("UNMEASURED", "NO_OCCASION"),
        "raised": ("UNMEASURED", "AWAITING_HORIZON"), "below": ("UNMEASURED", "BELOW_FLOOR"),
        "scored": ("MET", "MET"), "failed": ("NOT_MET", "FAILED")}[p["m7"]]
    # ~~ni for measures 1, 5 and 6: "no planted estate can make measures 1, 5
    # and 6 MET while their instrument does not exist"~~ *(struck 2026-12-02,
    # F53 / CL-828, session A8: CL-746 (7c20d02f) built the three §42
    # instruments. Each reads its RULED window, the first book date after
    # s42_instruments.WINDOW_START_AFTER (2026-11-16); RUN_ON precedes it, so
    # no window can exist and the truth BY CONSTRUCTION is "awaiting the
    # horizon" for all three (5 and 6 activate only on measure 1's window).
    # Their MET and NOT_MET paths are mc_cl746.py's to prove; measure 5's
    # decisions come from the live vault, which no planted root can fix.)*
    from adaptive_apex.health import s42_instruments as S
    assert RUN_ON <= S.WINDOW_START_AFTER, "RUN_ON must precede the ruled S1-1 window"
    aw = ("UNMEASURED", "AWAITING_HORIZON")
    return [aw, m2, m3, m4, aw, aw, m7]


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
            # each class on its own planted store (CL-828, 2026-12-02)
            if p["m7_gen"] == "both":
                M.proposal_generators = lambda: dict(zip(M.D7_STAGE1_CLASSES, M7_REL))
            else:
                M.proposal_generators = lambda: {M.D7_STAGE1_CLASSES[1]: M7_REL[1]}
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
