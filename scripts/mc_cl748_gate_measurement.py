r"""MC gate for F193 (CL-748 and CL-781): are H45's plant measurement and the
lens record's rates MEASUREMENTS of what was planted, on the shipped path?

    py -3.14 scripts/mc_cl748_gate_measurement.py [--seed 7] [--worlds 400]
    py -3.14 scripts/mc_cl748_gate_measurement.py --plant-all-families
    py -3.14 scripts/mc_cl748_gate_measurement.py --plant-one-seed-window
    py -3.14 scripts/mc_cl748_gate_measurement.py --plant-count-all
    ... [--out RECORD.json]   (through gate_report.write_record: never over a different record)

ARM M — H45 ON THE PLANTS (adaptive_apex/health/gate_measurement.py). Each
world plants a TRUE pass probability per cell kind (trend family on a TREND
plant p_t, reversion family on a TREND plant p_r, any family on NULL p_n),
writes k sealed seeds (manifest, truth, verdicts) in a scratch folder, and
reads them through the SHIPPED `plant_window` and `measure_gate`.
  I1  ACCURATE: where FN on `final` is quoted, it lies within 3 standard
      errors of the planted 1 - p_t in at least 95% of worlds, AND the mean
      signed error over those worlds is within 0.02 (unbiased; 0.02 chosen a
      priori, about four standard errors of that mean at ~230 worlds).
  I2  FLOOR AND WINDOW: FN is quoted iff the window holds >= 20 owed cells; a
      world with two or more seeds always quotes it, using exactly two seeds
      (the fewest that reach the floor); a one-seed world never does.
  plant --plant-all-families: TREND owed a pass by EVERY family (what the
      power line does, CL logged from this build). I1 goes RED: the estimate
      moves toward 1 - (p_t + p_r)/2.
  plant --plant-one-seed-window: the window stops after one seed. I2 goes
      RED: no world ever quotes FN.

ARM L — THE LENS RECORD (adaptive_apex/research/breaktest_record.py). Each
world writes n tests (prescribed, performed with some items skipped, caught
rows) with unique seqs, then shuffles the file order; half the worlds also
carry one PERFORMED sequenced BEFORE its own prescription.
  I3  ORDER: the rates are identical over the shuffled and the seq-sorted
      store (the pinned invariant: order-independent given seq).
  I4  ADMISSION: the injected row is never counted (the rates equal the store
      without it) and is named in `inadmissible`.
  plant --plant-count-all: `admissible` returns every row. I4 goes RED.

THE VERDICT: GREEN iff I1-I4 all hold. Each plant must turn its invariant RED.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
import random
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import gate_measurement as GM          # noqa: E402
from adaptive_apex.research import breaktest_record as BR        # noqa: E402

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": [
        "--plant-all-families: TREND owed a pass by every family; I1 RED (the FN estimate is biased "
        "toward 1 - (p_t + p_r)/2)",
        "--plant-one-seed-window: the window stops after one seed; I2 RED (FN never quoted)",
        "--plant-count-all: admissible returns every row; I4 RED (an out-of-order PERFORMED counted)",
    ],
    "green": ["the shipped plant_window / measure_gate and admissible / rates: I1-I4 hold"],
    "same_path": "every arm drives the shipped functions over files written to a scratch folder; "
                 "each plant changes one function on that path and nothing else",
    "seeds": {"fixed": [7, 11], "fresh": "the run day as an integer"},
}

FAMILIES = ("ts_momentum", "breakout", "stretch_reversion", "rsi_reversion")


def _write_seed(plants, seed, rng, p_t, p_r, p_n):
    truth, rows = {}, []
    k = 0
    for cls, n in (("TREND", 6), ("NULL", 6)):
        for i in range(n):
            sym = f"P-{cls}{i}"
            truth[f"s{k}"] = {"symbol": sym, "class": cls, "params": {}}
            k += 1
            for fam in FAMILIES:
                p = p_n if cls == "NULL" else (p_t if fam in GM.TREND_FAMILIES else p_r)
                ok = rng.random() < p
                rows.append({"symbol": sym, "family": fam, "trap": "none", "final": ok,
                             "kc4_pass": ok, "g1_state": "PASSED" if ok else "FAILED",
                             "g1_doors": {d: ("PASSED" if ok else "FAILED") for d in GM.G1_DOORS},
                             "judgement": "x"})
    rows.append(dict(rows[0], trap="leak"))
    text = json.dumps(truth)
    with open(os.path.join(plants, f"truth_{seed}.json"), "w", encoding="utf-8") as fh:
        fh.write(text)
    with open(os.path.join(plants, f"manifest_{seed}.json"), "w", encoding="utf-8") as fh:
        json.dump({"truth_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}, fh)
    with open(os.path.join(plants, f"verdicts_{seed}.jsonl"), "w", encoding="utf-8") as fh:
        fh.write("".join(json.dumps(r) + "\n" for r in rows))


def arm_m(rng, worlds):
    errs = []
    within = quoted = multi = multi_quoted = multi_two = one = one_quoted = 0
    for _w in range(worlds):
        p_t = rng.uniform(0.02, 0.6)
        p_r = rng.uniform(0.0, 0.1)
        p_n = rng.uniform(0.0, 0.1)
        k = rng.randint(1, 4)
        with tempfile.TemporaryDirectory() as d:
            for j in range(k):
                _write_seed(d, 20260000 + j, rng, p_t, p_r, p_n)
            seeds, obs, _broken = GM.plant_window(d)
        m = GM.measure_gate("final", obs)
        if m.false_negative_rate is not None:
            quoted += 1
            n = sum(1 for o in obs if o.gate == "final" and o.truth_positive)
            true_fn = 1 - p_t
            se = math.sqrt(max(true_fn * (1 - true_fn), 1e-9) / n)
            within += abs(m.false_negative_rate - true_fn) <= 3 * se
            errs.append(m.false_negative_rate - true_fn)
        if k >= 2:
            multi += 1
            multi_quoted += m.false_negative_rate is not None
            multi_two += len(seeds) == 2
        else:
            one += 1
            one_quoted += m.false_negative_rate is not None
    bias = sum(errs) / len(errs) if errs else None
    i1 = quoted > 0 and within / quoted >= 0.95 and abs(bias) <= 0.02
    i2 = multi > 0 and multi_quoted == multi and multi_two == multi and one_quoted == 0
    return {"worlds": worlds, "quoted": quoted, "within_3se": within,
            "within_share": round(within / quoted, 4) if quoted else None,
            "mean_signed_error": round(bias, 4) if bias is not None else None,
            "multi_seed_worlds": multi, "multi_quoted": multi_quoted, "multi_two_seeds": multi_two,
            "one_seed_worlds": one, "one_seed_quoted": one_quoted, "I1": i1, "I2": i2}


def _lens_store(rng, n):
    rows, seq = [], 0
    for t in range(n):
        ct = rng.choice(BR.CLAIM_TYPES)
        items = list(BR.prescribed_items(ct))
        seq += 1
        rows.append({"kind": BR.PRESCRIBED, "test_id": f"T{t}", "claim": "c" * 30,
                     "claim_type": ct, "items": items, "seq": seq})
        did = [i for i in items if rng.random() > 0.1]
        seq += 1
        rows.append({"kind": BR.PERFORMED, "test_id": f"T{t}", "items": did, "seq": seq})
        for _c in range(rng.randint(0, 3)):
            seq += 1
            catcher = rng.choice(items) if rng.random() > 0.2 else "an unprescribed item"
            rows.append({"kind": BR.CAUGHT, "test_id": f"T{t}", "caught_by": catcher, "seq": seq})
    return rows, seq


def _count(r):
    return (r.prescribed_items, r.skipped_items, r.tests, r.faults_found, r.misclassified)


def arm_l(rng, worlds):
    order_ok = admit_ok = injected = 0
    for _w in range(worlds):
        rows, seq = _lens_store(rng, rng.randint(3, 15))
        clean = BR.rates(rows)
        store = list(rows)
        inject = rng.random() < 0.5
        if inject:
            injected += 1
            store.append({"kind": BR.PRESCRIBED, "test_id": "LATE", "claim": "c" * 30,
                          "claim_type": "BUILD", "items": list(BR.prescribed_items("BUILD")),
                          "seq": seq + 2})
            store.append({"kind": BR.PERFORMED, "test_id": "LATE", "items": [], "seq": seq + 1})
        shuffled = list(store)
        rng.shuffle(shuffled)
        a, b = BR.rates(shuffled), BR.rates(sorted(store, key=lambda r: r["seq"]))
        order_ok += a == b
        if inject:
            # the late prescription is admissible and adds one prescription and
            # no performance: the counted figures must equal the clean store's
            admit_ok += (_count(a) == _count(clean)
                         and any("LATE" in x and "performed" in x for x in a.inadmissible))
        else:
            admit_ok += _count(a) == _count(clean) and not a.inadmissible
    return {"worlds": worlds, "injected": injected, "order_identical": order_ok,
            "admission_held": admit_ok, "I3": order_ok == worlds, "I4": admit_ok == worlds}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--plant-all-families", action="store_true")
    ap.add_argument("--plant-one-seed-window", action="store_true")
    ap.add_argument("--plant-count-all", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.plant_all_families:
        GM._owed = lambda cls, fam: False if cls == "NULL" else (True if cls == "TREND" else None)
    if a.plant_one_seed_window:
        orig = GM.plant_window

        def one(plants_dir):
            from adaptive_apex.health import plant_weekly as PW
            seeds = PW.complete_seeds(plants_dir, sound=True)[:1]
            obs = []
            for s in seeds:
                obs += GM.plant_observations(PW.verdict_rows(s, plants_dir),
                                             PW.sealed_truth(s, plants_dir), s)
            return seeds, obs, []
        GM.plant_window = one
    if a.plant_count_all:
        BR.admissible = lambda rows: (list(rows), ())
    rng = random.Random(a.seed)
    m = arm_m(rng, a.worlds)
    lens = arm_l(rng, a.worlds)
    verdict = "GREEN" if all((m["I1"], m["I2"], lens["I3"], lens["I4"])) else "RED"
    plants = [p for p in ("all_families", "one_seed_window", "count_all")
              if getattr(a, f"plant_{p}")]
    out = {"gate": "mc_cl748_gate_measurement", "seed": a.seed, "plants": plants,
           "arm_m": m, "arm_l": lens, "verdict": verdict, "R24": R24}
    print(json.dumps(out, indent=1))
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=1), a.out)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
