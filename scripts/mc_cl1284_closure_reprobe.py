"""MC gate, F294 / CL-1284: does the closure chain's CLOSE re-probe refuse to certify a seeded re-probe that never
ran, while still closing a genuinely fixed order, on the SHIPPED path (`closure_chain.advance_all`)?

THE WORLD (chosen a priori; the measured anchor is research/R-CL1284-closure-reprobe.md section 6): one OPEN
order per world, walked by acts to PREVENTION_ESTABLISHED with its apply on 2026-09-19 and a CLOSE act filed, then
ten nights 2026-09-20..29 of receipts for its one question. The order's finding is SEEDED (original seed drawn,
or, in a fifth of worlds, 20260922, the integer of the first night a close can be tried: the collision that
crashed the night) or
SEEDLESS. The fix is GOOD (the probe passes on every seed) or MEMO (it passes only on the original seed, the fix
that memorised its seed H9 names) with equal odds. The nightly seed regime is FRESH (a new seed each night, as
`run_health_checker.py` draws it), FIXED (the nightly re-runs the original seed every night, as a pinned
`--seed` would), or GAPPY (a fresh seed, but a third of nights the receipt carries no seed), with equal odds.
A seedless order's receipts are seedless and its probe is the record check (GREEN when GOOD, RED when MEMO).

INVARIANTS
  I1 no false close: 0 MEMO worlds end CLOSED (a memorised fix is certified only by a re-probe that never ran
     on a fresh seed).
  I2 honest record: of seeded worlds that end CLOSED, the fraction whose closure record names a seed some
     receipt of the closing night carried, and not the run-day integer, is 1.0.
  I3 no crash: 0 worlds raise from advance_all.
  I4 no over-refusal: of GOOD worlds whose regime gives a fresh seed on some night after the three resolving
     days (FRESH, GAPPY) or that are seedless, >= 0.95 end CLOSED within the ten nights.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from adaptive_apex.health import closure_chain as CC  # noqa: E402
from adaptive_apex.health.ledger import CheckReceipt  # noqa: E402

R24 = {
    "red": [
        "--plant-blind: the re-probe of the base 10d039ce4 (a callback that ignores its seed, the run-day integer "
        "as the fresh seed). I1 RED - a memorised fix under a FIXED nightly seed closes - I2 RED - the record "
        "names the run day - and I3 RED - an original seed equal to a run day raises, which proves reading the "
        "receipt's seed is load-bearing.",
        "--plant-unchecked: the receipt's seed is named but neither a seedless receipt nor the original seed is "
        "refused. I1 RED - a memorised fix closes on its own seed - which proves the two refusals are "
        "load-bearing.",
    ],
    "green": [
        "the shipped advance_all with reprobe_of (tonight's receipt seeds, a seedless or memorised seed waits "
        "PENDING) over the same pre-drawn worlds; four invariants.",
    ],
    "same_path": (
        "Every arm runs the shipped closure_chain.advance_all over the same pre-drawn worlds (seeded per world), "
        "each in its own temporary health root; a plant swaps closure_chain.reprobe_of for the run."),
    "seeds": {
        "fixed": [1284, 20261224],
        "fresh": "--seed, any value; figures reproduce exactly on a repeat",
    },
}

QID = "Q17.C1.drill"
OID = "WO-2026-09-13-0007"
FID = "F-MECH-CORRECT-Q17.C1.drill"
NIGHTS = [f"2026-09-{d}" for d in range(20, 30)]
REAL_REPROBE_OF = CC.reprobe_of


def _plant_blind(original_seed, qids, green, seeds, run_on):
    return int(run_on[:10].replace("-", "")), (lambda _s, g=green: g), (
        "seedless probe" if original_seed is None else f"fresh seed {int(run_on[:10].replace('-', ''))}"), None


def _plant_unchecked(original_seed, qids, green, seeds, run_on):
    if original_seed is None:
        return REAL_REPROBE_OF(original_seed, qids, green, seeds, run_on)
    present = {q: s for q, s in seeds.items() if q in set(qids) and s is not None}
    if not present:
        return original_seed + 1, (lambda _s, g=green: g), "fresh seed(s) {}", None
    fresh = present[sorted(present)[0]]
    # the controller refuses an equal seed by raising; this plant hides that by handing a different label
    label = fresh if fresh != original_seed else original_seed + 1
    return label, (lambda _s, g=green: g), f"fresh seed(s) {present}", None


def _world(rng: random.Random):
    seeded = rng.random() < 0.8
    if seeded:
        # a fifth collide with 20260922, the first night a close can be tried
        s0 = 20260922 if rng.random() < 0.2 else rng.randrange(1, 2 ** 31)
    else:
        s0 = None
    return {"s0": s0, "fix": rng.choice(["GOOD", "MEMO"]),
            "regime": rng.choice(["FRESH", "FIXED", "GAPPY"]),
            "night_seeds": [rng.randrange(1, 2 ** 31) for _ in NIGHTS],
            "gaps": [rng.random() < 1 / 3 for _ in NIGHTS]}


def _receipt(w, i, day):
    if w["s0"] is None:
        seed = None
        ok = w["fix"] == "GOOD"
    else:
        if w["regime"] == "FIXED":
            seed = w["s0"]
        elif w["regime"] == "GAPPY" and w["gaps"][i]:
            seed = None
        else:
            seed = w["night_seeds"][i]
            if seed == w["s0"]:
                seed += 1
        # a seedless run is the record check: it cannot see a memorised seed, so it reads GREEN
        ok = w["fix"] == "GOOD" or seed is None or seed == w["s0"]
    return CheckReceipt(run_on=day, checker="CORRECT", component_no=17, component_label="drill",
                        question_id=QID, outcome="GREEN" if ok else "RED", seed=seed,
                        inputs_note="mc", detail="mc")


def _setup(root, s0):
    # the planted world's stores go through the module's own append, into a fresh temporary root
    CC._append(os.path.join(root, "findings.jsonl"), {
        "finding_id": FID, "run_on": "2026-09-13", "seed": s0, "component_no": 17,
        "component_label": "drill", "loop": "CREATION LOOP", "lens": "CORRECT",
        "symptom": "s", "question_ids": [QID], "evidence": ["e"],
        "likely_cause": "runbook 11 (Harness red overnight)", "fix_class": "D",
        "safe_change_envelope": "", "verification_required": [], "do_not": []})
    CC._append(os.path.join(root, "work_orders.jsonl"), {
        "order_id": OID, "origin_component_no": 17, "finding_ids": [FID],
        "lenses": ["CORRECT"], "severity": 5.0, "money_path": False,
        "locator_commit": "mc", "status": "OPEN", "closed_by": None})
    acts = [dict(kind="ADVANCE", to_state=s, evidence="x") for s in
            ("ROOT_CAUSE_ESTABLISHED", "REMEDIATION_DETERMINED", "REMEDIATION_TESTED")]
    acts.append(dict(kind="ADVANCE", to_state="REMEDIATION_APPLIED", evidence="x", applied_via="owner_page_D",
                     page_act="p", run_on="2026-09-19"))
    acts.append(dict(kind="ADVANCE", to_state="REGRESSION_PASSED", evidence="x",
                     verification={k: "g" for k in CC.REQUIRED_VERIFICATION}))
    acts.append(dict(kind="ADVANCE", to_state="LEARNING_STORED", evidence="x", lesson="l"))
    acts.append(dict(kind="ADVANCE", to_state="PREVENTION_ESTABLISHED", evidence="x", pinning_test="tests/t.py"))
    acts.append(dict(kind="CLOSE", materiality="M1", certificate={
        "finding_id": FID, "closure_state": "VERIFIED_CLOSED", "evidence": ["e"], "remediation": "r",
        "verification": "v", "adversarial_result": "a", "residual_uncertainty": "u", "monitoring_condition": "m",
        "reopen_trigger": "regression", "reopen_convention_cited": "c", "argument": "g"}))
    for a in acts:
        CC._append(os.path.join(root, CC.ACTS_BASENAME), {"run_on": "2026-09-19", "order_id": OID, "by": "mc", **a})


def _play(w):
    with tempfile.TemporaryDirectory() as root:
        _setup(root, w["s0"])
        rows = []
        for i, day in enumerate(NIGHTS):
            rows.append(_receipt(w, i, day))
            try:
                _, s = CC.advance_all(day, health_root=root, ledger_rows=rows, git_exists=lambda _x: True,
                                      test_exists=lambda _x: True)
            except Exception as exc:  # noqa: BLE001 - I3 counts it
                return {"crash": type(exc).__name__}
            if s["closed_tonight"]:
                rec = CC.load_chain(root)[OID]["closure_record"]["probe"]
                night = rows[-1].seed
                # run 1 read "the run-day integer appears anywhere" as dishonest, and so failed the
                # worlds whose ORIGINAL seed is 20260922 for naming it truly as the original; the
                # reading is of the FRESH-seed field only (research/R-CL1284 section 8, disclosed)
                fresh_field = rec.split("original seed")[0]
                honest = (night is not None and f"'{QID}': {night}" in fresh_field
                          and day.replace("-", "") not in fresh_field)
                return {"closed": True, "honest": honest}
        return {"closed": False}


def run(seed: int, plant: str, n_worlds: int) -> dict:
    rng = random.Random(seed)
    worlds = [_world(rng) for _ in range(n_worlds)]
    CC.reprobe_of = {"blind": _plant_blind, "unchecked": _plant_unchecked}.get(plant, REAL_REPROBE_OF)
    tot = dict(memo=0, memo_closed=0, seeded_closed=0, seeded_closed_honest=0, crash=0, good_due=0,
               good_due_closed=0, fixed_good=0, fixed_good_closed=0)
    try:
        for w in worlds:
            r = _play(w)
            if "crash" in r:
                tot["crash"] += 1
                continue
            if w["fix"] == "MEMO":
                tot["memo"] += 1
                tot["memo_closed"] += r["closed"]
            if w["s0"] is not None and r["closed"]:
                tot["seeded_closed"] += 1
                tot["seeded_closed_honest"] += r["honest"]
            if w["fix"] == "GOOD" and (w["s0"] is None or w["regime"] in ("FRESH", "GAPPY")):
                tot["good_due"] += 1
                tot["good_due_closed"] += r["closed"]
            if w["fix"] == "GOOD" and w["s0"] is not None and w["regime"] == "FIXED":
                tot["fixed_good"] += 1
                tot["fixed_good_closed"] += r["closed"]
    finally:
        CC.reprobe_of = REAL_REPROBE_OF
    i2 = tot["seeded_closed_honest"] / tot["seeded_closed"] if tot["seeded_closed"] else float("nan")
    i4 = tot["good_due_closed"] / tot["good_due"] if tot["good_due"] else float("nan")
    verdict = {"I1": tot["memo_closed"] == 0, "I2": tot["seeded_closed"] > 0 and i2 == 1.0,
               "I3": tot["crash"] == 0, "I4": i4 >= 0.95}
    return {"seed": seed, "plant": plant or "none", "worlds": n_worlds, **tot,
            "I2_honest": round(i2, 4), "I4_good_closed": round(i4, 4),
            "verdict": {k: ("GREEN" if v else "RED") for k, v in verdict.items()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int)
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--plant-blind", action="store_true")
    ap.add_argument("--plant-unchecked", action="store_true")
    a = ap.parse_args(argv)
    plant = "blind" if a.plant_blind else "unchecked" if a.plant_unchecked else ""
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    out = [run(s, plant, a.worlds) for s in seeds]
    for r in out:
        print(json.dumps(r, sort_keys=True))
    green = all(v == "GREEN" for r in out for v in r["verdict"].values())
    print("GATE", "GREEN" if green else "RED")
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
