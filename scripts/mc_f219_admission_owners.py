"""F219 / CL-882 — which owner of the ordering ADMISSION rule catches which fault.

The rule: which `ordering_verdict` statuses the suite admits for an entry of
each kind. Ruled 2026-08-12 (ledger, "Ruling 1 — the escape hatch": an entry
outside repair carries "no verdict, no ruling") and 2026-08-18 (option (b),
commit 4c15a546: the prediction is "optional for HARNESS_CHANGE_OUTSIDE_REPAIR
which needs no verdict prediction and returns NOT_APPLICABLE").

Three designs of who states the rule:

  D1  CODE ONLY    the module owns the table; the record test calls it; no pin.
  D2  INLINE       the record test restates the table by hand (today's shape).
  H   HYBRID       the module owns the table; the record test calls it; ONE
                   test pins the whole table literally against the ruling.

Faults planted at day 0, one owner each, plus a SHARED misreading in every
owner at once (the honest limit: no design here catches that; only the ruling
text does):

  TEST_STALE   the test-side statement lacks NOT_APPLICABLE (CL-882 itself).
  CODE_ADMITS  the code's table admits NO_PREDICTION for a REPAIR (weakens §46.3).
  CODE_DROPS   the code's table drops NOT_APPLICABLE (tightens against the ruling).
  SHARED       every owner admits NO_PREDICTION for a REPAIR.

Entries arrive as a Poisson stream over a one-year horizon. Each world records,
per design: the day the suite first goes red ON THE FAULTED OWNER (detection),
the first day a ruled-valid entry is refused (a false refusal: CL-882's cost),
and whether a ruled-invalid entry is ever admitted (a silent miss).

Rates, with their basis (R1):
  * 4 entries in 93 days (2026-08-18 to 2026-11-19), derived from data:
    `SCENARIO_CHANGES` at d42d89b7, each entry's introducing commit.
  * 2 of 4 outside repair, derived from data (same tuple).
  * Q, the share of entries outside repair written with no prediction: 1 of 2
    on the record's evidence (CL-798's entry was written without one until the
    suite refused it, ledger addendum 1331), so 0.5 is derived from data on
    N=2; swept over 0.1, 0.5 and 1.0 because N=2 bounds nothing.
  * R, the share of REPAIRs written with no prediction: chosen a priori 0.1
    (construction refuses one, so a real one reaches the verdict only by a
    duck-typed caller; the rate is unmeasured and only CODE_ADMITS reads it).

Prints JSON on stdout and writes nothing.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

R24 = {
    "red": ["--plant pin_reads_code: H's pin compares the code's table to itself breaks K1",
            "--plant record_inline: H's record test restates its own table breaks K2"],
    "green": ["K1-K5 on the same seeded worlds, all three designs"],
    "same_path": "each plant swaps exactly one wiring of design H; worlds, seeds, faults and scoring are shared",
    "seeds": {"fixed": [20261120, 882], "fresh": "drawn from the operating system at the run, printed and recorded"},
}

STATUSES = ("ORDERED", "PENDING", "NOT_APPLICABLE", "NO_PREDICTION", "SAME_COMMIT", "OUT_OF_ORDER")
#: The ruled table (the two rulings above).
RULING = {"REPAIR": frozenset({"ORDERED", "PENDING"}),
          "OUTSIDE": frozenset({"ORDERED", "PENDING", "NOT_APPLICABLE"})}
FAULTS = ("HEALTHY", "TEST_STALE", "CODE_ADMITS", "CODE_DROPS", "SHARED")
DESIGNS = ("D1", "D2", "H")
PLANTS = ("pin_reads_code", "record_inline")

RATE_PER_DAY = 4 / 93
P_OUTSIDE = 2 / 4
Q_SWEEP = (0.1, 0.5, 1.0)
R_REPAIR_NO_PRED = 0.1
HORIZON_DAYS = 365
N_WORLDS = 2000


def _faulted(table, fault, owner):
    """The table an OWNER ('code' or 'test') states under a fault."""
    t = {k: set(v) for k, v in table.items()}
    if fault == "TEST_STALE" and owner == "test":
        t["OUTSIDE"].discard("NOT_APPLICABLE")
    if fault == "CODE_ADMITS" and owner == "code":
        t["REPAIR"].add("NO_PREDICTION")
    if fault == "CODE_DROPS" and owner == "code":
        t["OUTSIDE"].discard("NOT_APPLICABLE")
    if fault == "SHARED":
        t["REPAIR"].add("NO_PREDICTION")
    return t


def _status(kind, has_prediction, code):
    """`ordering_verdict`'s status as the CODE computes it. A prediction-less
    entry outside repair reads NOT_APPLICABLE while the code holds the ruled
    branch, NO_PREDICTION once that branch is dropped."""
    if has_prediction:
        return "ORDERED"
    if kind == "OUTSIDE":
        return "NOT_APPLICABLE" if "NOT_APPLICABLE" in code["OUTSIDE"] else "NO_PREDICTION"
    return "NO_PREDICTION"


def _entries(rng, q):
    day, out = 0.0, []
    while True:
        day += rng.expovariate(RATE_PER_DAY)
        if day > HORIZON_DAYS:
            return out
        kind = "OUTSIDE" if rng.random() < P_OUTSIDE else "REPAIR"
        no_pred = rng.random() < (q if kind == "OUTSIDE" else R_REPAIR_NO_PRED)
        out.append((day, kind, not no_pred))


def run_world(rng, fault, design, q, plant=None):
    code = _faulted(RULING, fault, "code")
    test = _faulted(RULING, fault, "test")
    pin_literal = test           # the pin is test-side text, written from the ruling
    record_table = code if design in ("D1", "H") else test
    if design == "H" and plant == "record_inline":
        record_table = test
    res = {"detect_day": None, "false_refusal_day": None, "silent_miss": False}
    if design == "H":
        compared = code if plant == "pin_reads_code" else pin_literal
        if {k: set(v) for k, v in code.items()} != {k: set(v) for k, v in compared.items()}:
            res["detect_day"] = 0.0
    for day, kind, has_pred in _entries(rng, q):
        st = _status(kind, has_pred, code)
        admitted = st in record_table[kind]
        valid = st in RULING[kind] or (kind == "OUTSIDE" and not has_pred)
        if not admitted and valid and res["false_refusal_day"] is None:
            res["false_refusal_day"] = round(day, 1)
            if res["detect_day"] is None:
                res["detect_day"] = round(day, 1)   # red, but on a valid entry
        if admitted and not valid:
            res["silent_miss"] = True
        if not admitted and not valid and res["detect_day"] is None:
            res["detect_day"] = round(day, 1)
    return res


def run(seed, plant=None):
    out = {}
    for q in Q_SWEEP:
        for fault in FAULTS:
            for design in DESIGNS:
                rng = random.Random(f"{seed}|{q}|{fault}")   # same worlds for every design
                rows = [run_world(rng, fault, design, q, plant) for _ in range(N_WORLDS)]
                det = [r["detect_day"] for r in rows if r["detect_day"] is not None]
                out[f"q={q}|{fault}|{design}"] = {
                    "detected_share": round(len(det) / N_WORLDS, 4),
                    "detected_at_day0_share": round(sum(1 for d in det if d == 0.0) / N_WORLDS, 4),
                    "median_detect_day": (sorted(det)[len(det) // 2] if det else None),
                    "false_refusal_share": round(sum(1 for r in rows if r["false_refusal_day"] is not None) / N_WORLDS, 4),
                    "silent_miss_share": round(sum(1 for r in rows if r["silent_miss"]) / N_WORLDS, 4),
                }
    return out


def criteria(res):
    single = ("TEST_STALE", "CODE_ADMITS", "CODE_DROPS")
    k = {}
    k["K1 H catches every single-owner fault at day 0"] = all(
        res[f"q={q}|{f}|H"]["detected_at_day0_share"] == 1.0 for q in Q_SWEEP for f in single)
    k["K2 H never refuses a ruled-valid entry under a test-side fault"] = all(
        res[f"q={q}|TEST_STALE|H"]["false_refusal_share"] == 0.0 for q in Q_SWEEP)
    # Corrected 2026-11-20 before any run was recorded: first written as
    # `detected_share == 0.0`, which counted the healthy suite REFUSING an
    # invalid prediction-less REPAIR as a false alarm. The meaning is that no
    # ruled-VALID entry is refused, and no invalid one admitted.
    k["K3 in a healthy world no design refuses a valid entry or admits an invalid one"] = all(
        res[f"q={q}|HEALTHY|{d}"]["false_refusal_share"] == 0.0
        and res[f"q={q}|HEALTHY|{d}"]["silent_miss_share"] == 0.0
        for q in Q_SWEEP for d in DESIGNS)
    k["K4 D2 reproduces CL-882: TEST_STALE refuses a valid entry"] = all(
        res[f"q={q}|TEST_STALE|D2"]["false_refusal_share"] > 0.0 for q in Q_SWEEP)
    k["K5 D1 admits an invalid REPAIR silently under CODE_ADMITS"] = all(
        res[f"q={q}|CODE_ADMITS|D1"]["silent_miss_share"] > 0.0 for q in Q_SWEEP)
    limit = {f"SHARED|{d}": res[f"q=0.5|SHARED|{d}"]["detected_share"] for d in DESIGNS}
    return k, limit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--plant", choices=PLANTS)
    a = ap.parse_args()
    seed = int.from_bytes(os.urandom(4), "big") if a.fresh else a.seed
    res = run(seed, a.plant)
    k, limit = criteria(res)
    print(json.dumps({"seed": seed, "plant": a.plant, "criteria": k,
                      "green": all(k.values()),
                      "honest_limit_shared_fault_detected_share": limit,
                      "result": res, "r24": R24}, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
