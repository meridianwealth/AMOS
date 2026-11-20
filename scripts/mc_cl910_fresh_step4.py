"""F243 / CL-910 FRESH step-4 gate: the revised recommendations for asks R-CL99-1, -3 and -5, and the
count the exploratory label's power uses, simulated as pre-registered in
research/R-CL910-fresh-step4.md ("5. Step 4 — Pre-registration", commit 57b7fb02). Written after that
commit and committed ALONE before any scored run. Nothing here is built in the estate: every power
and label is the SHIPPED `research.sesoi` (`power_at`, `label`, `ALPHA`, `POWER_BAR`,
`CONFIRMATORY`) and the detectable effect is the SHIPPED
`research.registration_record.detectable_effect`.

Invariants (the pre-registration's 5.3):
  J1  5i+5h minus 5b-c6, share of true edges past creation >= 0.30 (rho 0.416, horizon 5,
      p0 0.10 and 0.30, TIED and INDEPENDENT)
  J2  the pooled test's level with no true edge <= 0.05 + 3 SE, every rho and horizon (TIED)
  J3  share true among c6-CONFIRMATORY passes minus among c6-EXPLORATORY passes >= 0.10 (TIED, 0.10)
  J4  among nulls, |share c6-CONFIRMATORY among passes - among non-passes| <= 0.02 (TIED, 0.10)
  J5  5g promotes < 0.50 of true 1 x SESOI edges past creation (horizon 5, rho 0.416, TIED, 0.10)
  J6  1f's lowest-third minus highest-third share true >= 0.10 (TIED, 0.10)
  J7  of true edges clearing the 0.05 level, the share also clearing FIX4's two-sided z at the
      nominal count 237,064 lies in [0.10, 0.90] (p0 0.10, TIED and INDEPENDENT)

Things the pre-registration left to this file, fixed here BEFORE any run:
  * J3, J4, J6 and R2, R3, R5 pool a cell's candidates across its 2,000 worlds before taking shares.
    A share with an empty denominator is None, and an invariant reading None FAILS.
  * J1's and J5's denominators are the true edges that passed creation; the first note's I1
    denominator (every true edge) is not used.
  * Under `--plant-hindsight` the c6 label of EVERY candidate (pass or not) is read at its observed
    holdout Sharpe t / sqrt(years), through `sesoi.power_at`, memoised on (round(Sharpe, 2), window).
    A negative observed Sharpe reads power at that value as the shipped function returns it.
  * Under `--plant-shuffle` the c6 label and the ratio are each permuted, independently, across the
    world's 500 candidates before they are read; the c1 label is left alone.
  * Under `--plant-level-as-z` the J7 z (and R6's) is the one-sided 0.05 cut.
  * The detectable effect for 1f is at one hypothesis, as `registration_record` writes it beside the
    count.
  * The fresh seed is int("57b7fb02", 16) = 1471675138, as the pre-registration defines it.

Run:  py -3.14 scripts/mc_cl910_fresh_step4.py                    # fixed seeds 1243 and 1910
      py -3.14 scripts/mc_cl910_fresh_step4.py --seed 1471675138  # the fresh seed
      ... --plant-independence | --plant-hindsight | --plant-shuffle | --plant-level-as-z
      ... --record PATH    # also publish the run through gate_report.write_record
Prints one JSON line per seed, then PASS or FAIL.
"""
from __future__ import annotations

import argparse
import functools
import json
import math
import os
import sys
from statistics import NormalDist

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)

from adaptive_apex.governance import gate_report                      # noqa: E402
from adaptive_apex.research import registration_record as rr          # noqa: E402
from adaptive_apex.research import sesoi                              # noqa: E402

R24 = {
    "red": [
        "--plant-independence: the book's statistic is divided by sqrt(n); J2 must fail",
        "--plant-hindsight: the c6 label is read at the observed holdout Sharpe; J4 must fail",
        "--plant-shuffle: the c6 label and the ratio are permuted across candidates; J3 and J6 "
        "must fail",
        "--plant-level-as-z: the z is the level's own one-sided cut; J7 must fail above 0.90",
    ],
    "green": ["no plant: J1 to J7 hold on every seed; R1 to R7 are reported and are not bars"],
    "same_path": "the shipped sesoi.power_at, sesoi.label and "
                 "registration_record.detectable_effect over the same drawn world, for every policy",
    "seeds": {"fixed": [1243, 1910],
              "fresh": "--seed 1471675138, int('57b7fb02', 16), the pre-registration's own sha"},
}

# -- inputs, as pinned by the pre-registration's 5.1 -------------------------------------------
SESOIS = (0.213, 0.2971, 0.3144, 0.4611, 0.4949, 0.6883, 0.8021, 0.9533, 1.0131, 1.5541, 2.1603)
# The pre-registration's text says "203"; the record it pins by blob (18f35e66) holds 210 (2,310
# grid cells = 11 x 210). 203 was the first note's count, before the store grew. The blob governs.
N_WINDOWS, WINDOW_MIN, WINDOW_MAX = 210, 1.0192, 10.5079
K6, K6_EARLY, K6_DOUBLE = 16972, 8239, 33944
K_NOMINAL, K_BATCHES = 237064, 7188
RHOS = (0.177, 0.416, 0.704)
DATED = {"before": 5, "after": 8, "undated": 16}
P0S = (0.0, 0.05, 0.10, 0.30)
MULTS = (1.0, 2.0)
HORIZONS = (3.0, 5.0, 10.0)
CANDIDATES, WORLDS = 500, 2000
FAMILIES = ("TIED", "INDEPENDENT")
FRESH = os.path.join(REPO, "artifacts", "cl910_fresh")
OLD = os.path.join(REPO, "artifacts", "cl910_options")

ND = NormalDist()
Z_ALPHA = ND.inv_cdf(1.0 - sesoi.ALPHA)


def _load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_windows():
    """The 203 reserved holdouts, and a check of every literal above against the pinned records.
    Refuses on a difference."""
    c1 = _load(os.path.join(FRESH, "step1_count_run1.json"))
    c2 = _load(os.path.join(FRESH, "step1_count_run2.json"))
    s1 = _load(os.path.join(OLD, "step1_run1.json"))
    s1b = _load(os.path.join(OLD, "step1b_run1.json"))
    windows = tuple(sorted(c1["daily_reservation_holdout_years"]))
    rho = s1b["5h_pooled_book_confirms"]
    tally = s1["A_dating"]["tally"]
    got = {
        "sesois": tuple(sorted(c1["t2_sesois"])),
        "windows": (len(windows), windows[0], windows[-1]),
        "k6": c2["c6"]["k_at_last_day"],
        "k6_early": c2["c6"]["readings"]["2026-10-13"]["effective_trials"],
        "k_nominal": s1["A_dating"]["pool_rows"],
        "k_batches": s1["B_effect_size_inputs"]["held_out_batches_registered"],
        "rhos": (rho["rho_min_max"][0], rho["rho_median"], rho["rho_min_max"][1]),
        "dated": (sum(v for k, v in tally.items() if k.startswith("ruled before")),
                  sum(v for k, v in tally.items() if k.startswith("ruled AFTER")),
                  sum(v for k, v in tally.items() if k.startswith("UNDATED"))),
    }
    want = {"sesois": SESOIS, "windows": (N_WINDOWS, WINDOW_MIN, WINDOW_MAX), "k6": K6,
            "k6_early": K6_EARLY, "k_nominal": K_NOMINAL, "k_batches": K_BATCHES, "rhos": RHOS,
            "dated": (DATED["before"], DATED["after"], DATED["undated"])}
    bad = [f"{k} {got[k]} != {want[k]}" for k in want if got[k] != want[k]]
    if bad:
        raise SystemExit("REFUSED: the literals differ from the pinned records: " + "; ".join(bad))
    return windows


def conf_table(windows, k):
    """Shipped label, CONFIRMATORY or not, for every (SESOI, window) at count k."""
    t = np.zeros((len(SESOIS), len(windows)), bool)
    for i, s in enumerate(SESOIS):
        for j, y in enumerate(windows):
            t[i, j] = sesoi.label(True, sesoi.power_at(s, y, k)) == sesoi.CONFIRMATORY
    return t


@functools.lru_cache(maxsize=None)
def _hindsight_conf(sharpe_2dp: float, years: float) -> bool:
    return sesoi.label(True, sesoi.power_at(sharpe_2dp, years, K6)) == sesoi.CONFIRMATORY


def share(a, b):
    return None if not b else round(a / b, 4)


def thirds_gap(key, truth):
    n = len(key)
    if n < 30:
        return None
    order = np.argsort(key, kind="stable")
    lo, hi = order[: n // 3], order[-(n // 3):]
    return round(float(truth[lo].mean() - truth[hi].mean()), 4)


def run_cell(rng, family, p0, windows, tabs, det, plant):
    sv, wv = np.array(SESOIS), np.array(windows)
    z_nom = Z_ALPHA if plant == "level_as_z" else ND.inv_cdf(1.0 - 0.05 / 2.0 / K_NOMINAL)
    z_k6 = Z_ALPHA if plant == "level_as_z" else ND.inv_cdf(1.0 - 0.05 / 2.0 / K6)
    z_bat = Z_ALPHA if plant == "level_as_z" else ND.inv_cdf(1.0 - 0.05 / 2.0 / K_BATCHES)
    o = {"true": 0, "true_pass": 0, "null_pass": 0, "promoted_5b_c6": 0, "promoted_5b_c1": 0,
         "u_level": 0, "u_nom": 0, "u_k6": 0, "u_bat": 0,
         "null_pass_conf": 0, "null_fail_conf": 0, "null_fail": 0,
         "fwd": {f"{r}|{h:g}": {"books": 0, "book_promoted": 0, "true_in_books": 0,
                                "true_promoted_5h": 0, "members_promoted_5h": 0,
                                "nulls_promoted_5h": 0, "true_promoted_5g": 0,
                                "true1_pass": 0, "true1_promoted_5g": 0}
                 for r in RHOS for h in HORIZONS}}
    lab = {name: {"conf_pass": 0, "conf_true": 0, "expl_pass": 0, "expl_true": 0}
           for name in ("c6", "c1", "c6_early", "c6_double")}
    ratio_all, truth_all = [], []
    for _ in range(WORLDS):
        si = rng.integers(0, len(SESOIS), CANDIDATES)
        wi = rng.integers(0, len(windows), CANDIDATES)
        true = rng.random(CANDIDATES) < p0
        mult = np.where(rng.random(CANDIDATES) < 0.5, MULTS[0], MULTS[1])
        size = mult * sv[si] if family == "TIED" else sv[rng.integers(0, len(SESOIS), CANDIDATES)]
        s_true = np.where(true, size, 0.0)
        years = wv[wi]
        t = s_true * np.sqrt(years) + rng.standard_normal(CANDIDATES)
        passed = t > Z_ALPHA
        if plant == "hindsight":
            obs = np.round(t / np.sqrt(years), 2)
            c6 = np.array([_hindsight_conf(float(x), float(y)) for x, y in zip(obs, years)])
        else:
            c6 = tabs["c6"][si, wi]
        ratio = det[wi] / sv[si]
        if plant == "shuffle":
            c6 = rng.permutation(c6)
            ratio = rng.permutation(ratio)
        labels = {"c6": c6, "c1": tabs["c1"][si, wi], "c6_early": tabs["c6_early"][si, wi],
                  "c6_double": tabs["c6_double"][si, wi]}
        o["true"] += int(true.sum())
        o["true_pass"] += int((true & passed).sum())
        o["null_pass"] += int((~true & passed).sum())
        o["promoted_5b_c6"] += int((true & passed & c6).sum())
        o["promoted_5b_c1"] += int((true & passed & labels["c1"]).sum())
        o["null_pass_conf"] += int((~true & passed & c6).sum())
        o["null_fail"] += int((~true & ~passed).sum())
        o["null_fail_conf"] += int((~true & ~passed & c6).sum())
        for name, c in labels.items():
            L = lab[name]
            L["conf_pass"] += int((passed & c).sum())
            L["conf_true"] += int((passed & c & true).sum())
            L["expl_pass"] += int((passed & ~c).sum())
            L["expl_true"] += int((passed & ~c & true).sum())
        o["u_level"] += int((true & passed).sum())
        o["u_nom"] += int((true & (t > z_nom)).sum())
        o["u_k6"] += int((true & (t > z_k6)).sum())
        o["u_bat"] += int((true & (t > z_bat)).sum())
        ratio_all.append(ratio[passed])
        truth_all.append(true[passed])
        idx = np.flatnonzero(passed)
        n = len(idx)
        if n == 0:
            continue
        s_f, tr_f = s_true[idx], true[idx]
        one_f = tr_f & (mult[idx] == MULTS[0])
        common, own = rng.standard_normal(), rng.standard_normal(n)
        z_each = ND.inv_cdf(1.0 - sesoi.ALPHA / n)
        for r in RHOS:
            noise = math.sqrt(r) * common + math.sqrt(1.0 - r) * own
            for h in HORIZONS:
                f = o["fwd"][f"{r}|{h:g}"]
                ft = s_f * math.sqrt(h) + noise
                g = ft > z_each
                f["true_promoted_5g"] += int((g & tr_f).sum())
                f["true1_pass"] += int(one_f.sum())
                f["true1_promoted_5g"] += int((g & one_f).sum())
                var = n if plant == "independence" else n + n * (n - 1) * r
                f["books"] += 1
                f["true_in_books"] += int(tr_f.sum())
                if float(ft.sum()) / math.sqrt(var) > Z_ALPHA:
                    f["book_promoted"] += 1
                    f["true_promoted_5h"] += int(tr_f.sum())
                    f["members_promoted_5h"] += n
                    f["nulls_promoted_5h"] += int((~tr_f).sum())
    o["labels"] = {name: {**L, "gap": (None if not L["conf_pass"] or not L["expl_pass"] else
                                       round(L["conf_true"] / L["conf_pass"]
                                             - L["expl_true"] / L["expl_pass"], 4)),
                          "conf_share_of_passes": share(L["conf_pass"],
                                                        L["conf_pass"] + L["expl_pass"])}
                   for name, L in lab.items()}
    o["ratio_gap"] = thirds_gap(np.concatenate(ratio_all), np.concatenate(truth_all))
    return o


def jeffreys_below_half(a, b, steps=200000):
    """P(q < 0.5) under Beta(a, b), by the midpoint rule on the density."""
    logc = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    h, tot = 0.5 / steps, 0.0
    for i in range(steps):
        x = (i + 0.5) * h
        tot += math.exp(logc + (a - 1) * math.log(x) + (b - 1) * math.log(1 - x))
    return tot * h


def run(seed, plant):
    windows = load_windows()
    tabs = {"c6": conf_table(windows, K6), "c1": conf_table(windows, 1),
            "c6_early": conf_table(windows, K6_EARLY), "c6_double": conf_table(windows, K6_DOUBLE)}
    det = np.array([rr.detectable_effect(y, 1) for y in windows])
    rng = np.random.default_rng(seed)
    cells = {f"{fam}|{p0:g}": run_cell(rng, fam, p0, windows, tabs, det, plant)
             for fam in FAMILIES for p0 in P0S}
    bar = "0.416|5"
    j1 = {}
    for fam in FAMILIES:
        for p0 in (0.10, 0.30):
            c = cells[f"{fam}|{p0:g}"]
            f = c["fwd"][bar]
            a, b = share(f["true_promoted_5h"], f["true_in_books"]), share(c["promoted_5b_c6"],
                                                                         c["true_pass"])
            j1[f"{fam}|{p0:g}"] = {"5h": a, "5b_c6": b,
                                   "gap": None if a is None or b is None else round(a - b, 4)}
    j2 = {}
    for key, f in cells["TIED|0"]["fwd"].items():
        se = math.sqrt(0.05 * 0.95 / f["books"])
        j2[key] = {"rate": round(f["book_promoted"] / f["books"], 4), "bound": round(0.05 + 3 * se, 4)}
    ct = cells["TIED|0.1"]
    j3 = ct["labels"]["c6"]["gap"]
    a, b = share(ct["null_pass_conf"], ct["null_pass"]), share(ct["null_fail_conf"], ct["null_fail"])
    j4 = None if a is None or b is None else round(abs(a - b), 4)
    j5 = share(ct["fwd"][bar]["true1_promoted_5g"], ct["fwd"][bar]["true1_pass"])
    j6 = ct["ratio_gap"]
    j7 = {fam: share(cells[f"{fam}|0.1"]["u_nom"], cells[f"{fam}|0.1"]["u_level"]) for fam in FAMILIES}
    inv = {
        "J1_recommended_beats_refusing_at_c6": all(v["gap"] is not None and v["gap"] >= 0.30
                                                   for v in j1.values()),
        "J2_pooled_level_holds": all(v["rate"] <= v["bound"] for v in j2.values()),
        "J3_c6_label_carries_information": j3 is not None and j3 >= 0.10,
        "J4_label_fixed_before_the_data": j4 is not None and j4 <= 0.02,
        "J5_5g_cannot_finish": j5 is not None and j5 < 0.50,
        "J6_ratio_orders_passes": j6 is not None and j6 >= 0.10,
        "J7_two_scalars_differ": all(v is not None and 0.10 <= v <= 0.90 for v in j7.values()),
    }
    q = DATED["before"] / (DATED["before"] + DATED["after"])
    report = {
        "R1_null_share_in_promoted_books": {
            k: {key: share(f["nulls_promoted_5h"], f["members_promoted_5h"]) for key, f in c["fwd"].items()}
            for k, c in cells.items() if not k.endswith("|0")},
        "R2_independent": {k: {"j3_gap_c6": c["labels"]["c6"]["gap"], "j6_ratio_gap": c["ratio_gap"]}
                           for k, c in cells.items() if k.startswith("INDEPENDENT") and not k.endswith("|0")},
        "R3_c1": {k: {"gap_c1": c["labels"]["c1"]["gap"],
                      "5b_c1_of_true_pass": share(c["promoted_5b_c1"], c["true_pass"]),
                      "5b_c6_of_true_pass": share(c["promoted_5b_c6"], c["true_pass"])}
                  for k, c in cells.items() if not k.endswith("|0")},
        "R4_by_cell": {k: {key: {"5h": share(f["true_promoted_5h"], f["true_in_books"]),
                                 "5g": share(f["true_promoted_5g"], f["true_in_books"]),
                                 "5g_1x": share(f["true1_promoted_5g"], f["true1_pass"]),
                                 "book_promoted": share(f["book_promoted"], f["books"])}
                           for key, f in c["fwd"].items()} for k, c in cells.items()},
        "R5_label_as_the_programme_grows": {
            name: {"k": k, "gap": ct["labels"][name]["gap"],
                   "conf_share_of_passes": ct["labels"][name]["conf_share_of_passes"]}
            for name, k in (("c6_early", K6_EARLY), ("c6", K6), ("c6_double", K6_DOUBLE))},
        "R6_z_share": {k: {"nominal_237064": share(c["u_nom"], c["u_level"]),
                           "c6_16972": share(c["u_k6"], c["u_level"]),
                           "batches_7188": share(c["u_bat"], c["u_level"])}
                       for k, c in cells.items() if not k.endswith("|0")},
        "R7_dating": {"q": round(q, 4), "misclassified_read_not_ex_ante": round(DATED["undated"] * q, 2),
                      "misclassified_read_ex_ante": round(DATED["undated"] * (1 - q), 2),
                      "p_q_below_half_jeffreys": round(jeffreys_below_half(DATED["before"] + 0.5,
                                                                           DATED["after"] + 0.5), 4)},
        "creation": {k: {"true": c["true"], "true_pass": c["true_pass"], "null_pass": c["null_pass"]}
                     for k, c in cells.items()},
    }
    return {"gate": "mc_cl910_fresh_step4", "seed": seed, "plant": plant, "worlds": WORLDS,
            "candidates": CANDIDATES, "invariants": inv,
            "figures": {"J1": j1, "J2": j2, "J3": j3, "J4": j4, "J5": j5, "J6": j6, "J7": j7},
            "reported": report, "R24": R24}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--record", help="publish the run's JSON through gate_report.write_record")
    g = ap.add_mutually_exclusive_group()
    for p in ("independence", "hindsight", "shuffle", "level-as-z"):
        g.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args(argv)
    plant = next((p for p in ("independence", "hindsight", "shuffle", "level_as_z")
                  if getattr(a, f"plant_{p}")), None)
    bad, runs = False, []
    for s in ([a.seed] if a.seed is not None else R24["seeds"]["fixed"]):
        res = run(s, plant)
        runs.append(res)
        print(json.dumps({k: res[k] for k in ("seed", "plant", "invariants", "figures")}))
        bad |= not all(res["invariants"].values())
    if a.record:
        print(gate_report.write_record(json.dumps({"runs": runs}, indent=1, sort_keys=True) + "\n",
                                       a.record))
    print("FAIL" if bad else "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
