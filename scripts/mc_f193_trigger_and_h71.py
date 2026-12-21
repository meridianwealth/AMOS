r"""MC gate for F193 hand 4 (CL-1139, CL-1210): R-CL1139-1 (R-F08-2's re-open trigger read on the rows
the GATE decided, with the cumulative, bound and family-mix readings beside) and R-CL1210-1 (H71's
refusal classes, point-in-time correctness and outcome state), as pre-registered in
research/R-CL1139-1-R-CL1210-1-four-steps.md section 4.

    py -3.14 scripts/mc_f193_trigger_and_h71.py [--seed 7] [--worlds 300] [--out RECORD.json]
    py -3.14 scripts/mc_f193_trigger_and_h71.py --plant-all-rows          # T1 RED
    py -3.14 scripts/mc_f193_trigger_and_h71.py --plant-raw-as-standard   # T2 RED
    py -3.14 scripts/mc_f193_trigger_and_h71.py --plant-sign-outcome      # H1 RED
    py -3.14 scripts/mc_f193_trigger_and_h71.py --plant-any-pass          # H3 RED

ARM T drives the SHIPPED `cross_rule_door.reopen_reading` over synthetic judged rows: pre-GATE rows
(no `kc4_cross_rule`), GATE-era rows (`policy: GATE`) and RECORD-era rows (`policy: RECORD`), in three
world kinds (rise, composition, null). ARM H drives the SHIPPED `decision_quality.census` over
synthetic refusals, passes of record and forward period rows with planted truth.

Each plant replaces ONE shipped function on that path and nothing else. The verdict is GREEN iff
T1-T3 and H1-H3 hold; each plant must turn its own invariant RED.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": [
        "--plant-all-rows: the deciding reading counts every row carrying kc4_pass; T1 RED",
        "--plant-raw-as-standard: the family-mix reading returns the raw GATE-era rate; T2 RED",
        "--plant-sign-outcome: the outcome is the sign of the forward score; H1 RED (noise read as luck)",
        "--plant-any-pass: point-in-time correctness ignores the pass's date; H3 RED (hindsight)",
    ],
    "green": ["the shipped reopen_reading and census: T1-T3 and H1-H3 hold"],
    "same_path": "every arm drives the shipped functions over synthetic rows in memory; each plant "
                 "replaces one shipped function on that path and nothing else",
    "seeds": {"fixed": [7, 11], "fresh": "the run day as an integer"},
}

THRESHOLD = 0.22            # cited: cross_rule_door.REOPEN_OWN_GRID_PASS_RATE (addendum 708), read below
OLD = ("fam_a", "fam_b", "fam_c", "fam_d")
NEW = "fam_new"


def _row(rng, fam, cell, p, policy):
    r = {"family": fam, "instrument": f"X{cell}", "interval": "1d", "kc4_pass": rng.random() < p}
    if policy:
        r["kc4_cross_rule"] = {"policy": policy, "state": "FAILED"}
    return r


def world_t(rng, kind):
    cell_shift = [rng.uniform(-0.04, 0.04) for _ in range(600)]
    pre_rate = {f: rng.uniform(0.15, 0.20) for f in OLD}
    rows = []
    for _ in range(5000):
        f = rng.choice(OLD)
        rows.append(_row(rng, f, 600 + rng.randrange(400), pre_rate[f], None))
    if kind == "rise":
        gate_rate = {f: rng.uniform(0.26, 0.32) for f in OLD}
        fams = list(OLD)
    elif kind == "composition":
        gate_rate = dict(pre_rate)
        gate_rate[NEW] = rng.uniform(0.45, 0.55)
        fams = list(OLD)
    else:
        gate_rate = {f: rng.uniform(0.15, 0.20) for f in OLD}
        fams = list(OLD)
    for i in range(1500):
        if kind == "composition" and rng.random() < 0.40:
            f = NEW
        else:
            f = rng.choice(fams)
        cell = rng.randrange(600)
        p = min(1.0, max(0.0, gate_rate[f] + cell_shift[cell]))
        rows.append(_row(rng, f, cell, p, "GATE"))
    for _ in range(200):
        f = rng.choice(OLD)
        rows.append(_row(rng, f, rng.randrange(600), 0.9, "RECORD"))
    rng.shuffle(rows)
    return rows


def arm_t(CRD, seed, worlds):
    rng = random.Random(seed)
    t1 = t3_order = 0
    comp = comp_ok = rise = rise_ok = null = null_bad = 0
    record_counted = 0
    for w in range(worlds):
        kind = ("rise", "composition", "null")[w % 3]
        rows = world_t(rng, kind)
        out = CRD.reopen_reading(rows)
        gate = [r for r in rows if (r.get("kc4_cross_rule") or {}).get("policy") == "GATE"]
        n = len(gate)
        p = sum(r["kc4_pass"] for r in gate) / n
        d = out["deciding"]
        if d["rows"] != n:
            record_counted += 1
        if bool(d["met"]) != (p > THRESHOLD) or d["rows"] != n:
            t1 += 1
        b = out["bound"]
        if b is None or b > d["rate"] + 1e-12:
            t3_order += 1
        s = out["standardised"]
        if kind == "composition":
            comp += 1
            comp_ok += (s is not None and s < THRESHOLD)
        elif kind == "rise":
            rise += 1
            rise_ok += (s is not None and s > THRESHOLD)
        else:
            null += 1
            null_bad += (b is not None and b > THRESHOLD)
    T1 = t1 == 0
    T2 = comp_ok >= 0.95 * comp and rise_ok >= 0.95 * rise
    T3 = t3_order == 0 and null_bad <= 0.05 * null
    return {"T1": T1, "T2": T2, "T3": T3,
            "detail": {"t1_failures": t1, "record_rows_counted_worlds": record_counted,
                       "composition_worlds": comp, "composition_standardised_below": comp_ok,
                       "rise_worlds": rise, "rise_standardised_above": rise_ok,
                       "null_worlds": null, "null_bound_above": null_bad, "bound_order_failures": t3_order}}


#: The pre-registered door table (note section 1.4 / K3), the gate's own copy.
DOORS = {
    "kc1_risk_gate": "risk_limited",
    "parameter_plateau": "correctly_rejected",
    "regime_lag": "correctly_rejected",
    "cost_speed_limit": "edge_insufficient_after_costs",
    "kc2_return_floor": "edge_insufficient_after_costs",
    "kc3_fragility": "correctly_rejected",
}
G1_ORDER = ("sample_sufficiency", "parameter_plateau", "regime_lag", "cost_speed_limit",
            "kc1_risk_gate", "kc2_return_floor", "kc3_fragility")


def refusal(rng, kind):
    """(row, expected class or None, expected door name)."""
    doors = {d: "PASSED" for d in G1_ORDER}
    row = {"final_pass": False, "g1_state": "FAILED", "g1_doors": doors, "g1_door_values": {},
           "kc4_pass": True}
    if kind == "ss_inf":
        doors["sample_sufficiency"] = "FAILED"
        row["g1_door_values"]["sample_sufficiency"] = {"state": "FAILED", "value": 900.0, "threshold": None}
        return row, "edge_insufficient_after_costs", "sample_sufficiency"
    if kind == "ss_finite":
        doors["sample_sufficiency"] = "FAILED"
        row["g1_door_values"]["sample_sufficiency"] = {"state": "FAILED", "value": 300.0,
                                                       "threshold": 1700.0, "comparison": ">="}
        return row, "unobservable", "sample_sufficiency"
    if kind == "ss_norecord":
        doors["sample_sufficiency"] = "FAILED"
        return row, "unobservable", "sample_sufficiency"
    if kind in DOORS:
        doors[kind] = "FAILED"
        return row, DOORS[kind], kind
    if kind == "kc4":
        row["g1_state"] = "PASSED"
        row["kc4_pass"] = False
        return row, "correctly_rejected", "kc4_own_grid"
    if kind == "cross":
        row["g1_state"] = "PASSED"
        row["kc4_cross_rule"] = {"policy": "GATE", "state": "FAILED"}
        return row, "correctly_rejected", "kc4_cross_rule"
    if kind == "g4":
        row["g1_state"] = "PASSED"
        row["g4_reason"] = "no member yielded a measured tail correlation"
        return row, "risk_limited", "g4"
    if kind == "cannot":
        row["g1_state"] = "CANNOT_EVALUATE"
        return row, "unobservable", "g1_cannot_evaluate"
    doors["a_door_nobody_knows"] = "FAILED"
    return row, None, "a_door_nobody_knows"


KINDS = ("ss_inf", "ss_finite", "ss_norecord", "kc1_risk_gate", "parameter_plateau", "regime_lag",
         "cost_speed_limit", "kc2_return_floor", "kc3_fragility", "kc4", "cross", "g4", "cannot", "unknown")


def world_h(rng):
    judged, tel, truth = [], [], {}
    expect_class, expect_unclassed = {}, {}
    for _ in range(120):
        kind = rng.choice(KINDS)
        row, cls, door = refusal(rng, kind)
        row["strategy_id"] = f"R-{len(judged)}"
        judged.append(row)
        if cls is None:
            expect_unclassed[door] = expect_unclassed.get(door, 0) + 1
        else:
            expect_class[cls] = expect_class.get(cls, 0) + 1
    first = datetime.date(2026, 9, 1)
    for i in range(40):
        sid = f"S-{i}"
        pass_kind = rng.choice(("before", "after", "none"))
        out_kind = rng.choice(("good", "adverse", "spans"))
        se = rng.uniform(0.5, 1.2)
        score = {"good": 2.5 * se + rng.uniform(0.01, 1.0), "adverse": -2.5 * se - rng.uniform(0.01, 1.0),
                 "spans": rng.uniform(-1.5, 1.5) * se}[out_kind]
        start = first + datetime.timedelta(days=rng.randrange(30))
        if pass_kind == "before":
            judged.append({"strategy_id": sid, "final_pass": True, "judged_on": (start - datetime.timedelta(days=3)).isoformat()})
        elif pass_kind == "after":
            judged.append({"strategy_id": sid, "final_pass": True, "judged_on": (start + datetime.timedelta(days=5)).isoformat()})
        for k in range(rng.randrange(3, 8)):
            pe = (start + datetime.timedelta(days=k)).isoformat()
            tel.append({"shape": "period", "strategy_id": sid, "period_end": pe,
                        "running_score": score, "running_score_basis": {"se": se, "n_returns": 60}})
        pit = pass_kind == "before"
        if out_kind == "spans":
            quad = None
        elif pit and out_kind == "good":
            quad = "CORRECT_DECISION_GOOD_OUTCOME"
        elif not pit and out_kind == "good":
            quad = "WRONG_DECISION_GOOD_OUTCOME"
        elif pit:
            quad = "CORRECT_DECISION_ADVERSE_OUTCOME"
        else:
            quad = "WRONG_DECISION_ADVERSE_OUTCOME"
        truth[sid] = {"pit": pit, "quadrant": quad, "pass_kind": pass_kind}
    rng.shuffle(tel)
    return judged, tel, truth, expect_class, expect_unclassed


def arm_h(DQ, seed, worlds):
    rng = random.Random(seed * 7919 + 1)
    h1 = h2 = h3 = 0
    for _ in range(worlds):
        judged, tel, truth, ec, eu = world_h(rng)
        c = DQ.census(judged, tel)
        got = {d["strategy_id"]: d for d in c["decisions"]}
        luck = set(c["findings"])
        want_luck = {s for s, t in truth.items() if t["quadrant"] == "WRONG_DECISION_GOOD_OUTCOME"}
        if luck != want_luck or any(got.get(s, {}).get("quadrant") != t["quadrant"] for s, t in truth.items()):
            h1 += 1
        if dict(c["classes"]) != ec or dict(c["unclassed"]) != eu \
                or c["evidence"] != ec.get("correctly_rejected", 0):
            h2 += 1
        if any(got.get(s, {}).get("pit") is True for s, t in truth.items() if t["pass_kind"] == "after"):
            h3 += 1
    return {"H1": h1 == 0, "H2": h2 == 0, "H3": h3 == 0,
            "detail": {"h1_failing_worlds": h1, "h2_failing_worlds": h2, "h3_failing_worlds": h3}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--out")
    for p in ("all-rows", "raw-as-standard", "sign-outcome", "any-pass"):
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args(argv)
    try:
        from adaptive_apex.research import cross_rule_door as CRD
        from adaptive_apex.health import decision_quality as DQ
        missing = [n for m, n in ((CRD, "reopen_reading"), (DQ, "census"), (DQ, "outcome_state"),
                                  (DQ, "pit_correct"), (DQ, "refusal_class")) if not hasattr(m, n)]
    except Exception as exc:                                              # noqa: BLE001
        missing = [f"import failed: {exc}"]
    if missing:
        print(f"RED: the code under test is absent: {missing}")
        return 1
    global THRESHOLD
    THRESHOLD = CRD.REOPEN_OWN_GRID_PASS_RATE
    plant = None
    if a.plant_all_rows:
        plant = "all-rows"
        CRD._gate_era = lambda r: isinstance(r.get("kc4_pass"), bool)
    if a.plant_raw_as_standard:
        plant = "raw-as-standard"
        CRD._standardised = lambda gate_rows, pre_rows: (
            sum(r["kc4_pass"] for r in gate_rows) / len(gate_rows) if gate_rows else None)
    if a.plant_sign_outcome:
        plant = "sign-outcome"
        DQ.outcome_state = lambda score, se: "GOOD" if score > 0 else "ADVERSE"
    if a.plant_any_pass:
        plant = "any-pass"
        DQ.pit_correct = lambda first_period, pass_row: (pass_row is not None, "planted: any pass")
    t = arm_t(CRD, a.seed, a.worlds)
    h = arm_h(DQ, a.seed, a.worlds)
    inv = {k: t[k] for k in ("T1", "T2", "T3")}
    inv.update({k: h[k] for k in ("H1", "H2", "H3")})
    verdict = "GREEN" if all(inv.values()) else "RED"
    out = {"gate": "mc_f193_trigger_and_h71", "seed": a.seed, "worlds": a.worlds, "plant": plant,
           "invariants": inv, "verdict": verdict, "arm_t": t["detail"], "arm_h": h["detail"],
           "threshold": THRESHOLD}
    print(json.dumps(out, indent=1))
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=1), a.out)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
