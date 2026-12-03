r"""MC gate v2 (section 5 amendment, T3 counts per window seed) for R-F193-1 and R-F193-2 (F193 / CL-748): does H45's plant measurement label TREND by the
ratified shape map and name what the map does not know, and does its window follow a judge change,
quote FN, and state its own age?

    py -3.14 scripts/mc_rf193_readings_v2.py [--seed 7] [--worlds 400] [--out RECORD.json]
    py -3.14 scripts/mc_rf193_readings_v2.py --plant-name-rule
    py -3.14 scripts/mc_rf193_readings_v2.py --plant-all-seeds
    py -3.14 scripts/mc_rf193_readings_v2.py --plant-no-age

Pre-registered in research/R-F193-readings-four-steps.md section 4 (973dc2ee), amended by section 5 before this script.

ARM T (R-F193-1). Each world: 4-6 families with neutral names, each given a map bias at random and
installed as `shape_family_map.bias_of` for the drive; in a mislabel world one family's NAME says the
opposite of its bias; in a third of worlds one more family is unknown to the map. Two sealed seeds of
6 TREND and 6 NULL symbols, written in the plant store's own shapes to a scratch folder and read
through the SHIPPED `plant_window`, `measure_gate`, `_owed` and `measurement_receipts`.
  T1  final's FN, where quoted, within 3 SE of 1 - p_c in >= 95% of worlds; mean signed error <= 0.02
  T2  in every mislabel world, the families `_owed` owes on TREND == the map's continuation set
  T3  in every world with an unknown family, none of its cells counted and the family named in the
      H45 receipts' basis

ARM W (R-F193-2). Each world: k seeds (1..6), seed days a week apart, the run day 0-40 days after
the newest; in a drift world (k >= 3, about half) the NULL false-pass rate steps up by U(0.15, 0.35)
at the newest one or two seeds. The real four families and the real map.
  W1  over drift worlds, mean |final FP - newest seed's true FP| of the shipped window < that of the
      all-seed pool (computed here over every seed)
  W2  FN quoted in every k >= 2 world and in no k = 1 world; the newest seed alone never quotes it
  W3  every H45 receipt states "window age N days" with N = run day - newest window seed's day

THE VERDICT: GREEN iff T1-T3 and W1-W3 hold. Each plant must turn its invariant RED.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
import random
import re
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import gate_measurement as GM          # noqa: E402
from adaptive_apex.health import plant_weekly as PW              # noqa: E402
from adaptive_apex.research import shape_family_map as SFM       # noqa: E402
from adaptive_apex.governance import prereg_feasibility as PF    # noqa: E402

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": [
        "--plant-name-rule: _owed owes TREND to a family iff 'reversion' is not in its name; T2 RED",
        "--plant-all-seeds: the window takes every sound seed; W1 RED (no better than the pool)",
        "--plant-no-age: the receipts omit the window's age; W3 RED",
    ],
    "green": ["the shipped _owed / plant_window / measure_gate / measurement_receipts: T1-T3, W1-W3 hold"],
    "same_path": "every arm drives the shipped functions over sealed seeds written to a scratch folder in "
                 "the plant store's own shapes; each plant changes one function on that path and nothing else",
    "seeds": {"fixed": [7], "fresh": "the run day as an integer"},
}

REAL_FAMILIES = ("ts_momentum", "breakout", "stretch_reversion", "rsi_reversion")
_AGE = re.compile(r"window age (-?\d+) days")


def _put(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def _write_seed(plants, seed, rng, fams, p_of):
    """One sealed seed: `p_of(cls, fam)` is the planted pass probability."""
    truth, rows, k = {}, [], 0
    for cls in ("TREND", "NULL"):
        for i in range(6):
            sym = f"P-{cls}{i}"
            truth[f"s{k}"] = {"symbol": sym, "class": cls, "params": {}}
            k += 1
            for fam in fams:
                ok = rng.random() < p_of(cls, fam)
                rows.append({"symbol": sym, "family": fam, "trap": "none", "final": ok,
                             "kc4_pass": ok, "g1_state": "PASSED" if ok else "FAILED",
                             "g1_doors": {d: ("PASSED" if ok else "FAILED") for d in GM.G1_DOORS},
                             "judgement": "x"})
    rows.append(dict(rows[0], trap="leak"))
    text = json.dumps(truth)
    _put(os.path.join(plants, f"truth_{seed}.json"), text)
    _put(os.path.join(plants, f"manifest_{seed}.json"),
         json.dumps({"truth_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}))
    _put(os.path.join(plants, f"verdicts_{seed}.jsonl"), "".join(json.dumps(r) + "\n" for r in rows))


def _day(seed):
    s = str(seed)
    return datetime.date(int(s[:4]), int(s[4:6]), int(s[6:8]))


def _seed_of(day):
    return int(day.strftime("%Y%m%d"))


def _receipts(root, run_on):
    return GM.measurement_receipts(run_on, repo_root=root)


def _gen_t(rng, worlds):
    """The arm-T worlds, drawn BEFORE any outcome is scored."""
    out = []
    for w in range(worlds):
        n = rng.randint(4, 6)
        bias = {f"fam_{i}": rng.choice(("continuation", "reversion")) for i in range(n)}
        if not any(b == "continuation" for b in bias.values()):
            bias["fam_0"] = "continuation"
        mislabel = rng.random() < 0.5
        if mislabel:
            # one family's NAME says the opposite of its bias
            f = rng.choice(sorted(bias))
            b = bias.pop(f)
            bias[f"{f}_reversion" if b == "continuation" else f"{f}_trend"] = b
        unknown = f"fam_unknown_{w}" if rng.random() < 1 / 3 else None
        out.append({"bias": bias, "mislabel": mislabel, "unknown": unknown,
                    "p_c": rng.uniform(0.02, 0.6), "p_r": rng.uniform(0.0, 0.1),
                    "p_n": rng.uniform(0.0, 0.1), "seed_rng": rng.randrange(1 << 30)})
    return out


def arm_t(worlds_spec):
    errs, within, quoted = [], 0, 0
    t2_n = t2_ok = t3_n = t3_ok = 0
    orig = SFM.bias_of
    for w in worlds_spec:
        bias, unknown = w["bias"], w["unknown"]

        def bias_of(family, _b=bias):
            return _b[family]                  # KeyError for a family the map does not know

        fams = sorted(bias) + ([unknown] if unknown else [])
        cont = {f for f, b in bias.items() if b == "continuation"}
        p_of = (lambda cls, fam, _w=w, _c=cont: _w["p_n"] if cls == "NULL"
                else (_w["p_c"] if fam in _c else _w["p_r"]))
        wr = random.Random(w["seed_rng"])
        SFM.bias_of = bias_of
        try:
            with tempfile.TemporaryDirectory() as d:
                plants = os.path.join(d, "data", "plants")
                os.makedirs(plants)
                newest = _day(20261108)
                for j in range(2):
                    _write_seed(plants, _seed_of(newest - datetime.timedelta(days=7 * j)), wr, fams, p_of)
                seeds, obs, _b = GM.plant_window(plants)
                owed = {f for f in fams if GM._owed("TREND", f) is True}
                recs = _receipts(d, newest.isoformat())
        finally:
            SFM.bias_of = orig
        m = GM.measure_gate("final", obs)
        if m.false_negative_rate is not None:
            quoted += 1
            n = sum(1 for o in obs if o.gate == "final" and o.truth_positive)
            true_fn = 1 - w["p_c"]
            se = math.sqrt(max(true_fn * (1 - true_fn), 1e-9) / n)
            within += abs(m.false_negative_rate - true_fn) <= 3 * se
            errs.append(m.false_negative_rate - true_fn)
        if w["mislabel"]:
            t2_n += 1
            t2_ok += owed == cont
        if unknown:
            t3_n += 1
            # the unknown family's cells are not counted: the owed count equals the known continuation cells
            n_pos = sum(1 for o in obs if o.gate == "final" and o.truth_positive)
            n_neg = sum(1 for o in obs if o.gate == "final" and not o.truth_positive)
            want_pos = len(seeds) * 6 * len(cont)
            want_neg = len(seeds) * 6 * len(sorted(bias))   # NULL cells of the KNOWN families, per window seed
            named = bool(recs) and all(unknown in (r.inputs_note or "") for r in recs)
            t3_ok += (n_pos == want_pos and n_neg == want_neg and named)
    bias_m = sum(errs) / len(errs) if errs else None
    t1 = quoted > 0 and within / quoted >= 0.95 and abs(bias_m) <= 0.02
    return {"worlds": len(worlds_spec), "quoted": quoted, "within_3se": within,
            "within_share": round(within / quoted, 4) if quoted else None,
            "mean_signed_error": round(bias_m, 4) if bias_m is not None else None,
            "mislabel_worlds": t2_n, "map_set_held": t2_ok,
            "unknown_worlds": t3_n, "unknown_left_out_and_named": t3_ok,
            "T1": t1, "T2": t2_n > 0 and t2_ok == t2_n, "T3": t3_n > 0 and t3_ok == t3_n}


def _gen_w(rng, worlds):
    out = []
    for _w in range(worlds):
        k = rng.randint(1, 6)
        drift = k >= 3 and rng.random() < 0.5
        p_old = rng.uniform(0.0, 0.05)
        out.append({"k": k, "drift": drift, "p_old": p_old,
                    "p_new": p_old + rng.uniform(0.15, 0.35) if drift else p_old,
                    "n_new": rng.randint(1, 2) if drift else 0,
                    "gap": rng.randint(0, 40), "p_c": rng.uniform(0.02, 0.6),
                    "seed_rng": rng.randrange(1 << 30)})
    return out


def arm_w(worlds_spec):
    win_err, pool_err = [], []
    w2_ok = w2_n = w3_ok = w3_n = 0
    run_day = datetime.date(2026, 12, 3)
    for w in worlds_spec:
        wr = random.Random(w["seed_rng"])
        newest = run_day - datetime.timedelta(days=w["gap"])
        with tempfile.TemporaryDirectory() as d:
            plants = os.path.join(d, "data", "plants")
            os.makedirs(plants)
            for j in range(w["k"]):
                p_n = w["p_new"] if j < w["n_new"] else w["p_old"]
                p_of = (lambda cls, fam, _pn=p_n, _pc=w["p_c"]: _pn if cls == "NULL"
                        else (_pc if fam in ("ts_momentum", "breakout") else 0.05))
                _write_seed(plants, _seed_of(newest - datetime.timedelta(days=7 * j)), wr, REAL_FAMILIES, p_of)
            seeds, obs, _b = GM.plant_window(plants)
            pool = []
            for s in PW.complete_seeds(plants, sound=True):
                pool += GM.plant_observations(PW.verdict_rows(s, plants), PW.sealed_truth(s, plants), s)
            one = []
            for s in PW.complete_seeds(plants, sound=True)[:1]:
                one += GM.plant_observations(PW.verdict_rows(s, plants), PW.sealed_truth(s, plants), s)
            recs = _receipts(d, run_day.isoformat())
        m, mp, m1 = GM.measure_gate("final", obs), GM.measure_gate("final", pool), GM.measure_gate("final", one)
        if w["drift"] and m.false_positive_rate is not None and mp.false_positive_rate is not None:
            win_err.append(abs(m.false_positive_rate - w["p_new"]))
            pool_err.append(abs(mp.false_positive_rate - w["p_new"]))
        w2_n += 1
        if w["k"] >= 2:
            w2_ok += m.false_negative_rate is not None and m1.false_negative_rate is None
        else:
            w2_ok += m.false_negative_rate is None
        w3_n += 1
        want = (run_day - _day(max(seeds))).days if seeds else None
        ages = [_AGE.search(r.inputs_note or "") for r in recs]
        w3_ok += (want is not None and bool(ages) and all(a is not None and int(a.group(1)) == want for a in ages))
    mwin = sum(win_err) / len(win_err) if win_err else None
    mpool = sum(pool_err) / len(pool_err) if pool_err else None
    return {"worlds": len(worlds_spec), "drift_scored": len(win_err),
            "window_mean_abs_err": round(mwin, 4) if mwin is not None else None,
            "pool_mean_abs_err": round(mpool, 4) if mpool is not None else None,
            "fn_quote_held": w2_ok, "age_held": w3_ok,
            "W1": mwin is not None and mpool is not None and mwin < mpool,
            "W2": w2_ok == w2_n, "W3": w3_ok == w3_n}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--plant-name-rule", action="store_true")
    ap.add_argument("--plant-all-seeds", action="store_true")
    ap.add_argument("--plant-no-age", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.plant_name_rule:
        GM._owed = lambda cls, fam: False if cls == "NULL" else (
            ("reversion" not in fam) if cls == "TREND" else None)
    if a.plant_all_seeds:
        def every(plants_dir):
            seeds = PW.complete_seeds(plants_dir, sound=True)
            obs = []
            for s in seeds:
                obs += GM.plant_observations(PW.verdict_rows(s, plants_dir), PW.sealed_truth(s, plants_dir), s)
            return seeds, obs, []
        GM.plant_window = every
    if a.plant_no_age:
        GM.window_age = lambda seeds, run_on: None
    rng = random.Random(a.seed)
    tw, ww = _gen_t(rng, a.worlds), _gen_w(rng, a.worlds)
    # the deciding inputs, counted from the generated worlds BEFORE any outcome is scored
    feas = PF.require_inputs({
        "mislabel_worlds": PF.times_entry(sum(1 for w in tw if w["mislabel"])),
        "drift_worlds": PF.times_entry(sum(1 for w in ww if w["drift"])),
        "multi_seed_worlds": PF.times_entry(sum(1 for w in ww if w["k"] >= 2)),
    })
    feas["read_before_scoring"] = True
    t = arm_t(tw)
    w = arm_w(ww)
    verdict = "GREEN" if all((t["T1"], t["T2"], t["T3"], w["W1"], w["W2"], w["W3"])) else "RED"
    plants = [p for p in ("name_rule", "all_seeds", "no_age") if getattr(a, f"plant_{p}")]
    out = {"gate": "mc_rf193_readings_v2", "seed": a.seed, "plants": plants, PF.BLOCK: feas,
           "arm_t": t, "arm_w": w, "verdict": verdict, "R24": R24}
    print(json.dumps(out, indent=1))
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=1), a.out)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
