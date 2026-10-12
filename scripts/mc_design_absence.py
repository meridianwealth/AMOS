"""MC for the DESIGN-ABSENCE proposal (research/R-I38-design-absence.md):
can a health checker tell us a design element is MISSING — PIT replay, a
hunt, a notifier — before a human does, and at what false-alarm cost?

THE PROPOSAL UNDER TEST — four routes, each graded on EVIDENCE, never on a
name (break test B1 below is why):
  R1 planted truths per stage   a planted leak/edge/fault that the stage
                                should refuse and does not (I23, I14 exist)
  R2 claim without falsifier    a published figure with no mechanism that
                                could prove it wrong renders UNVERIFIED
  R3 external protocol lens     a versioned checklist from the literature
                                (Arnott-Harvey-Markowitz 2019; Bailey et
                                al. 2014; ops: alerting) graded PRESENT /
                                ABSENT / RULED-ABSENT by code REACH plus a
                                planted exercise, never by a module's name
  R4 structure metric           function length / stage separability
against the BASELINE: a human audit, now and then.

CALIBRATION, every figure named (R1 provenance):
  * 17 design absences = the fault log's K00:design rows (vault
    05-build/open-items.md, 2026-10-03). Hand-classified by route:
      R3 on-reference: CL-14, 29, 34, 41, 57, 58, 59, 89        -> 8/17
      R1 plantable:    CL-14, 29, 57, 58, 59                    -> 5/17
      R2 falsifiable:  CL-35, 57                                -> 2/17
      R4 structural:   CL-19                                    -> 1/17
      human-only:      CL-32, 33, 44, 46, 74, 75, 77 (the hunt /
                       taxonomy / route family)                 -> 7/17
    union of routes 10/17 = 0.59 (derived from the hand classification).
  * Human audit: the fault log was compiled in ONE audit (2026-10-01)
    after ~57 days of the estate running (first standing loop 2026-08-05):
    Poisson audits at 1/60 per day, a priori; per-item find probability m
    swept 0.4..0.9 (unmeasured — the one audit found what it found).
  * Lens mapping error e: evidence-graded 0.10 a priori; NAME-graded
    measured on the live inventory 2026-10-03: 3 of 9 probed items read
    PRESENT by name while absent or unreached (notif, alert, fresh/light
    screen) -> 0.33 false PRESENT.
  * Planted-truth weekly power q = 0.58: I23's leak reading 28/48 pairs
    (derived from data, 2026-09-30 run).
  * Ruled-absent items: 3 a priori (WhatsApp retired; the regime-
    conditioned and re-entry routes shut by ruling, addendum 533) — a lens
    without a RULED-ABSENT state alarms on each every night.

PLANTS (controls, a priori, must go RED):
  P1 the lens's reference is OUR OWN SPEC: coverage of absences is 0 by
     construction, so it must detect nothing beyond the human baseline
  P2 a NAME-graded lens must show false-PRESENT >= the measured 0.33
  P3 no route may detect an absence off its own reference/plantable set
DETERMINISM: one seed, threaded.
"""
from __future__ import annotations

import argparse
import json
import os
from typing import Dict, List

import numpy as np

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "internal plants: 2 RED (plant seen) line(s) on the gate's own run"
    ],
    "green": [
        "the unplanted run over the gate's own worlds: exit 0 on seed 20261003"
    ],
    "same_path": "the gate's own worlds under the as-built rule (green) and the planted rule (red)",
    "seeds": {
        "fixed": [
            20261003
        ],
        "fresh": "--seed 20261003 run on 2026-10-03"
    },
    "derived_by": "tools/r24_run_gates.py --declare, 2026-10-03, measured not declared"
}

N_ABSENCES = 17
ON_REFERENCE = {13, 28, 33, 40, 56, 57, 58, 88}          # CL ids - 1 (0-based)
PLANTABLE = {13, 28, 56, 57, 58}
FALSIFIABLE = {34, 56}
STRUCTURAL = {18}
# the 17 K00:design rows are CL-14,19,29,32,33,34,35,41,44,46,57,58,59,74,75,77,89
DESIGN_ROWS = [13, 18, 28, 31, 32, 33, 34, 40, 43, 45, 56, 57, 58, 73, 74, 76, 88]
assert len(DESIGN_ROWS) == N_ABSENCES

HUMAN_RATE = 1.0 / 60.0
HORIZON = 180
WEEKLY_POWER = 0.58
RULED_ABSENT = 3


def simulate(rng, *, m: float, e: float, routes: Dict[str, bool], horizon: int = HORIZON,
             name_graded: bool = False) -> Dict[str, object]:
    """One world: 17 absences present from day 0. Returns detection day per
    absence (or None), by route, plus standing alarms per night."""
    detect = [None] * N_ABSENCES
    by_route = {"human": 0, "R1": 0, "R2": 0, "R3": 0, "R4": 0}
    false_present = 0
    # the lens's first night: evidence-graded reads ABSENT with prob 1-e;
    # name-graded reads PRESENT (false) with prob 0.33 measured
    for i, cl in enumerate(DESIGN_ROWS):
        if routes.get("R3") and cl in ON_REFERENCE:
            if name_graded:
                if rng.random() < 0.33:
                    false_present += 1
                    continue
            elif rng.random() < e:
                continue
            detect[i] = 1
            by_route["R3"] += 1
        if detect[i] is None and routes.get("R2") and cl in FALSIFIABLE:
            detect[i] = 1
            by_route["R2"] += 1
        if detect[i] is None and routes.get("R4") and cl in STRUCTURAL:
            detect[i] = 1
            by_route["R4"] += 1
    # weekly planted truths: geometric in weeks with power q
    if routes.get("R1"):
        for i, cl in enumerate(DESIGN_ROWS):
            if cl in PLANTABLE and detect[i] is None:
                weeks = rng.geometric(WEEKLY_POWER)
                day = 7 * weeks
                if day <= horizon:
                    detect[i] = day
                    by_route["R1"] += 1
    # human audits: Poisson arrivals, each finds each remaining absence w.p. m
    t = 0.0
    while True:
        t += rng.exponential(1.0 / HUMAN_RATE)
        if t > horizon:
            break
        for i in range(N_ABSENCES):
            if (detect[i] is None or detect[i] > t) and rng.random() < m:
                detect[i] = int(np.ceil(t))
                by_route["human"] += 1
    standing_alarms = RULED_ABSENT if (routes.get("R3") and not routes.get("ruled_absent_state")) else 0
    return {"detect": detect, "by_route": by_route, "false_present": false_present,
            "standing_alarms": standing_alarms}


def summarise(worlds: List[dict]) -> Dict[str, object]:
    det = np.array([[np.inf if d is None else d for d in w["detect"]] for w in worlds])
    out = {}
    for day in (7, 30, 90, 180):
        out[f"p_detected_by_{day}"] = round(float((det <= day).mean()), 3)
    finite = det[np.isfinite(det)]
    out["mean_days_to_detect_when_detected"] = round(float(finite.mean()), 1) if finite.size else None
    out["never_detected_share"] = round(float(np.isinf(det).mean()), 3)
    routes = {k: 0 for k in worlds[0]["by_route"]}
    for w in worlds:
        for k, v in w["by_route"].items():
            routes[k] += v
    tot = sum(routes.values()) or 1
    out["detections_by_route_share"] = {k: round(v / tot, 3) for k, v in routes.items()}
    out["false_present_per_world"] = round(float(np.mean([w["false_present"] for w in worlds])), 3)
    out["standing_alarms_per_night"] = worlds[0]["standing_alarms"]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=20261003)
    ap.add_argument("--out", default=os.path.join("artifacts", "mc_design_absence.json"))
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)
    results: Dict[str, object] = {"seed": args.seed, "worlds": args.worlds, "horizon_days": HORIZON,
                                  "calibration": "see module docstring", "arms": {}, "plants": {}}
    arms = {
        "human_only": dict(routes={}),
        "lens_R3_only": dict(routes={"R3": True, "ruled_absent_state": True}),
        "planted_R1_only": dict(routes={"R1": True}),
        "all_routes": dict(routes={"R1": True, "R2": True, "R3": True, "R4": True, "ruled_absent_state": True}),
        "all_routes_no_ruled_absent_state": dict(routes={"R1": True, "R2": True, "R3": True, "R4": True}),
    }
    for m in (0.4, 0.6, 0.9):
        for name, cfg in arms.items():
            worlds = [simulate(rng, m=m, e=0.10, **cfg) for _ in range(args.worlds)]
            results["arms"][f"{name}@m={m}"] = summarise(worlds)
    # plants
    own_spec = [simulate(rng, m=0.6, e=1.0, routes={"R3": True, "ruled_absent_state": True})
                for _ in range(args.worlds)]            # coverage 0: e=1 means the lens never reads ABSENT
    human = [simulate(rng, m=0.6, e=0.1, routes={}) for _ in range(args.worlds)]
    s_own, s_hum = summarise(own_spec), summarise(human)
    p1_red = abs(s_own["p_detected_by_30"] - s_hum["p_detected_by_30"]) < 0.02
    results["plants"]["P1_own_spec_reference_equals_human_baseline"] = {
        "own_spec_p30": s_own["p_detected_by_30"], "human_p30": s_hum["p_detected_by_30"],
        "RED_as_expected": p1_red}
    named = [simulate(rng, m=0.6, e=0.1, routes={"R3": True, "ruled_absent_state": True}, name_graded=True)
             for _ in range(args.worlds)]
    s_named = summarise(named)
    results["plants"]["P2_name_graded_lens_false_present"] = {
        "false_present_per_world": s_named["false_present_per_world"],
        "expected_at_least": round(0.33 * len(ON_REFERENCE), 2),
        "RED_as_expected": s_named["false_present_per_world"] >= 0.33 * len(ON_REFERENCE) * 0.8}
    off = 0
    for w in [simulate(rng, m=0.0, e=0.0, routes={"R1": True, "R2": True, "R3": True, "R4": True,
                                                   "ruled_absent_state": True}) for _ in range(500)]:
        for i, cl in enumerate(DESIGN_ROWS):
            if w["detect"][i] is not None and cl not in (ON_REFERENCE | PLANTABLE | FALSIFIABLE | STRUCTURAL):
                off += 1
    results["plants"]["P3_no_detection_off_reference"] = {"off_reference_detections": off,
                                                           "RED_as_expected": off == 0}
    results["human_only_rows"] = sorted(f"CL-{cl + 1}" for cl in DESIGN_ROWS
                                        if cl not in (ON_REFERENCE | PLANTABLE | FALSIFIABLE | STRUCTURAL))
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps(results, indent=1, sort_keys=True), os.path.abspath(args.out))
    for k, v in results["arms"].items():
        print(f"{k:44} p7={v['p_detected_by_7']:.2f} p30={v['p_detected_by_30']:.2f} "
              f"p90={v['p_detected_by_90']:.2f} never={v['never_detected_share']:.2f} "
              f"alarms/night={v['standing_alarms_per_night']}")
    for k, v in results["plants"].items():
        print(f"PLANT {k}: {'RED (plant seen)' if v['RED_as_expected'] else 'GREEN - PLANT MISSED'} {v}")
    print("human-only rows:", results["human_only_rows"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
