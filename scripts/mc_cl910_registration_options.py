"""F243 / CL-910 gate: the registration options of asks R-CL99-1, -2, -3 and -5,
simulated as pre-registered in research/R-CL910-section18-registration.md
("STEP 4 — PRE-REGISTRATION", section 16, commit 4e7372ee). Written after that
commit; committed alone before any scored run. Nothing here is built in the
estate: a policy is a thin wrapper in this script over the SHIPPED
`research.sesoi` (`power_at`, `label`, `ALPHA`, `POWER_BAR`) and
`research.registration_record.detectable_effect`.

Legs:  S  five promotion policies (5a, 5b-k1, 5b-kN, 5g, 5i+5h)      I1 to I5
       T  does the ratio read at registration order passes            I6
       U  the Bonferroni z at the count, applied as a hurdle          I7
       V  reading UNDATED as not ex ante, by arithmetic               I8

Things the pre-registration left to this file, fixed here BEFORE any run:
  * The pooled book's statistic is the sum of its members' forward statistics
    over sqrt(n + n(n-1) rho) at the world's TRUE rho. That is the book's own
    realised variance, which daily data estimates closely; no assumed
    correlation enters. `--plant-independence` divides by sqrt(n) instead.
  * I1's denominator is every true edge in the pool. I3's and I5's is the true
    edges that passed creation. A cell with no such edge contributes nothing.
  * I6 and R2 pool the creation passes of a cell across its worlds and cut them
    into thirds by the ratio (or, for 1d, by the bare detectable effect).
  * I7 uses FIX4 section 3.1's two-sided z; the one-sided z and the pool-row
    count are reported beside it.
  * INDEPENDENT worlds draw a true edge's size from the eleven SESOIs with no
    multiplier, as the pre-registration words it.
  * R5 uses the eleven measured strategies as the forward book, each of the
    named members a true edge of exactly its own SESOI and the rest null.
  * The inputs are literals below, copied from the two step-1 records; where
    those records are on disk the script checks the literals against them and
    refuses on a difference.

Run:  py -3.14 scripts/mc_cl910_registration_options.py                # fixed seeds
      py -3.14 scripts/mc_cl910_registration_options.py --seed N       # a fresh seed
      ... --plant-independence | --plant-hindsight | --plant-shuffle
      ... --record PATH    # also publish the run through gate_report.write_record
Prints one JSON line per seed and PASS or FAIL.
"""
from __future__ import annotations

import argparse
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
        "--plant-independence: the pooled test divides by independence's variance; I2 must fail",
        "--plant-hindsight: the label's power is computed at the observed holdout Sharpe; "
        "I1 must fail",
        "--plant-shuffle: the ratio is shuffled across candidates before it is read; I6 must fail",
    ],
    "green": ["no plant: I1 to I8 hold on every seed; R1 to R5 are reported and are not bars"],
    "same_path": "the shipped sesoi.power_at, sesoi.label and "
                 "registration_record.detectable_effect over the same drawn world, for every policy",
    "seeds": {"fixed": [243, 910], "fresh": "--seed (20261120 declared in the pre-registration)"},
}

# -- inputs, copied from the pinned step-1 records (pre-registration, "Inputs, pinned") --
SESOIS = (0.213, 0.2971, 0.3144, 0.4611, 0.4949, 0.6883, 0.8021, 0.9533, 1.0131, 1.5541, 2.1603)
RHOS = (0.177, 0.416, 0.704)
P0S = (0.0, 0.05, 0.10, 0.30)
MULTS = (1.0, 2.0)
HORIZONS = (3.0, 5.0, 10.0)
CANDIDATES, WORLDS = 500, 2000
FAMILIES = ("TIED", "INDEPENDENT")
COUNT_BATCHES, COUNT_POOL = 7188, 237064          # step 1: held-out batches; pool rows
DATED = {"before": 5, "after": 8, "undated": 16}  # step 1, section 2
STEP1 = os.path.join(REPO, "artifacts", "cl910_options", "step1_run1.json")
STEP1B = os.path.join(REPO, "artifacts", "cl910_options", "step1b_run1.json")

ND = NormalDist()
Z_ALPHA = ND.inv_cdf(1.0 - sesoi.ALPHA)


def load_windows():
    """The 34 dated passes' holdout windows, and a check of every literal above
    against the records. Refuses on a difference: the inputs are pinned."""
    with open(STEP1, encoding="utf-8") as fh:
        s1 = json.load(fh)
    with open(STEP1B, encoding="utf-8") as fh:
        s1b = json.load(fh)
    windows = tuple(sorted(r["holdout_years_today"]
                           for r in s1["C_power_of_recorded_passes"]["rows"]
                           if r.get("holdout_years_today")))
    got_sesoi = tuple(sorted(m["sesoi"] for m in s1["B_effect_size_inputs"]["t2_measured"]))
    rho = s1b["5h_pooled_book_confirms"]
    got_rho = (rho["rho_min_max"][0], rho["rho_median"], rho["rho_min_max"][1])
    tally = s1["A_dating"]["tally"]
    before = sum(v for k, v in tally.items() if k.startswith("ruled before"))
    after = sum(v for k, v in tally.items() if k.startswith("ruled AFTER"))
    undated = sum(v for k, v in tally.items() if k.startswith("UNDATED"))
    problems = []
    if got_sesoi != SESOIS:
        problems.append(f"SESOIS {got_sesoi}")
    if got_rho != RHOS:
        problems.append(f"RHOS {got_rho}")
    if len(windows) != 34 or (windows[0], windows[-1]) != (3.75, 9.07):
        problems.append(f"windows {len(windows)} {windows[0]}..{windows[-1]}")
    if (before, after, undated) != (DATED["before"], DATED["after"], DATED["undated"]):
        problems.append(f"dating {(before, after, undated)}")
    if s1["B_effect_size_inputs"]["held_out_batches_registered"] != COUNT_BATCHES:
        problems.append("held-out batch count")
    if s1["A_dating"]["pool_rows"] != COUNT_POOL:
        problems.append("pool row count")
    if problems:
        raise SystemExit("REFUSED: the literals differ from the pinned records: "
                         + "; ".join(problems))
    return windows


def tables(windows):
    """Shipped power, label and detectable effect for every (SESOI, window)."""
    S, W = len(SESOIS), len(windows)
    conf = {1: np.zeros((S, W), bool), CANDIDATES: np.zeros((S, W), bool)}
    for i, s in enumerate(SESOIS):
        for j, y in enumerate(windows):
            for k in conf:
                pw = sesoi.power_at(s, y, k)
                conf[k][i, j] = sesoi.label(True, pw) == sesoi.CONFIRMATORY
    det = np.array([rr.detectable_effect(y, 1) for y in windows])
    return conf, det


def thirds_gap(key, truth):
    """Share true in the lowest third of `key` minus the share in the highest."""
    n = len(key)
    if n < 30:
        return None
    order = np.argsort(key, kind="stable")
    lo, hi = order[: n // 3], order[-(n // 3):]
    return float(truth[lo].mean() - truth[hi].mean())


def run_cell(rng, family, p0, windows, conf, det, plant):
    sesoi_v = np.array(SESOIS)
    win_v = np.array(windows)
    out = {"worlds": WORLDS, "true": 0, "true_pass": 0, "null_pass": 0,
           "true_promoted_5a": 0, "true_promoted_5b_k1": 0, "true_promoted_5b_kN": 0,
           "u_true_clear_level": 0, "u_true_clear_z_two": 0, "u_true_clear_z_one": 0,
           "u_true_clear_z_two_pool": 0,
           "fwd": {f"{rho}|{h:g}": {"books": 0, "book_promoted": 0, "true_in_books": 0,
                                    "true_promoted_5h": 0, "members_promoted_5h": 0,
                                    "nulls_promoted_5h": 0, "true_promoted_5g": 0,
                                    "null_promoted_5g": 0, "true1_pass": 0,
                                    "true1_promoted_5g": 0}
                   for rho in RHOS for h in HORIZONS}}
    z_two = ND.inv_cdf(1.0 - 0.05 / 2.0 / COUNT_BATCHES)
    z_one = ND.inv_cdf(1.0 - sesoi.ALPHA / COUNT_BATCHES)
    z_two_pool = ND.inv_cdf(1.0 - 0.05 / 2.0 / COUNT_POOL)
    ratio_all, det_all, truth_all = [], [], []
    for _ in range(WORLDS):
        si = rng.integers(0, len(SESOIS), CANDIDATES)
        wi = rng.integers(0, len(windows), CANDIDATES)
        true = rng.random(CANDIDATES) < p0
        mult = np.where(rng.random(CANDIDATES) < 0.5, MULTS[0], MULTS[1])
        if family == "TIED":
            size = mult * sesoi_v[si]
        else:
            size = sesoi_v[rng.integers(0, len(SESOIS), CANDIDATES)]
        S_true = np.where(true, size, 0.0)
        years = win_v[wi]
        t = S_true * np.sqrt(years) + rng.standard_normal(CANDIDATES)
        passed = t > Z_ALPHA
        if plant == "hindsight":
            obs = t / np.sqrt(years)
            c1 = np.array([sesoi.label(True, sesoi.power_at(float(o), float(y), 1))
                           == sesoi.CONFIRMATORY if p else False
                           for o, y, p in zip(obs, years, passed)])
            cN = np.array([sesoi.label(True, sesoi.power_at(float(o), float(y), CANDIDATES))
                           == sesoi.CONFIRMATORY if p else False
                           for o, y, p in zip(obs, years, passed)])
        else:
            c1, cN = conf[1][si, wi], conf[CANDIDATES][si, wi]
        out["true"] += int(true.sum())
        out["true_pass"] += int((true & passed).sum())
        out["null_pass"] += int((~true & passed).sum())
        out["true_promoted_5a"] += int((true & passed).sum())
        out["true_promoted_5b_k1"] += int((true & passed & c1).sum())
        out["true_promoted_5b_kN"] += int((true & passed & cN).sum())
        # leg U: the hurdle arithmetic on the same holdout statistic
        out["u_true_clear_level"] += int((true & passed).sum())
        out["u_true_clear_z_two"] += int((true & (t > z_two)).sum())
        out["u_true_clear_z_one"] += int((true & (t > z_one)).sum())
        out["u_true_clear_z_two_pool"] += int((true & (t > z_two_pool)).sum())
        # leg T: what the registration row would have said of each pass
        ratio = det[wi] / sesoi_v[si]
        if plant == "shuffle":
            ratio = rng.permutation(ratio)
        ratio_all.append(ratio[passed])
        det_all.append(det[wi][passed])
        truth_all.append(true[passed])
        # the forward stage
        idx = np.flatnonzero(passed)
        n = len(idx)
        if n == 0:
            continue
        S_f, tr_f, one_f = S_true[idx], true[idx], (true[idx] & (mult[idx] == MULTS[0]))
        common = rng.standard_normal()
        own = rng.standard_normal(n)
        z_each = ND.inv_cdf(1.0 - sesoi.ALPHA / n)
        for rho in RHOS:
            noise = math.sqrt(rho) * common + math.sqrt(1.0 - rho) * own
            for h in HORIZONS:
                f = out["fwd"][f"{rho}|{h:g}"]
                ft = S_f * math.sqrt(h) + noise
                # 5g: each strategy's own forward test, Bonferroni over those sent forward
                g = ft > z_each
                f["true_promoted_5g"] += int((g & tr_f).sum())
                f["null_promoted_5g"] += int((g & ~tr_f).sum())
                f["true1_pass"] += int(one_f.sum())
                f["true1_promoted_5g"] += int((g & one_f).sum())
                # 5i+5h: the equal-weight book's own forward test
                var = n if plant == "independence" else n + n * (n - 1) * rho
                book = float(ft.sum()) / math.sqrt(var)
                f["books"] += 1
                f["true_in_books"] += int(tr_f.sum())
                if book > Z_ALPHA:
                    f["book_promoted"] += 1
                    f["true_promoted_5h"] += int(tr_f.sum())
                    f["members_promoted_5h"] += n
                    f["nulls_promoted_5h"] += int((~tr_f).sum())
    ratio_c, det_c, truth_c = (np.concatenate(ratio_all), np.concatenate(det_all),
                               np.concatenate(truth_all))
    out["t_passes"] = int(len(truth_c))
    out["t_gap_ratio"] = thirds_gap(ratio_c, truth_c)
    out["t_gap_detectable"] = thirds_gap(det_c, truth_c)
    return out


def r5(rng, plant):
    """The eleven measured strategies as the forward book: who carries it."""
    s = np.array(SESOIS)
    order = np.argsort(s)
    cases = {"two_strongest_true": order[-2:], "weakest_five_true": order[:5],
             "all_true": order, "none_true": order[:0]}
    n, res = len(s), {}
    for name, members in cases.items():
        S_true = np.zeros(n)
        S_true[members] = s[members]
        res[name] = {}
        for rho in RHOS:
            for h in HORIZONS:
                common = rng.standard_normal(WORLDS)[:, None]
                own = rng.standard_normal((WORLDS, n))
                ft = S_true * math.sqrt(h) + math.sqrt(rho) * common + math.sqrt(1 - rho) * own
                var = n if plant == "independence" else n + n * (n - 1) * rho
                res[name][f"{rho}|{h:g}"] = round(
                    float((ft.sum(axis=1) / math.sqrt(var) > Z_ALPHA).mean()), 4)
    return res


def share(a, b):
    return None if not b else round(a / b, 4)


def run(seed, plant):
    windows = load_windows()
    conf, det = tables(windows)
    rng = np.random.default_rng(seed)
    cells = {}
    for family in FAMILIES:
        for p0 in P0S:
            cells[f"{family}|{p0:g}"] = run_cell(rng, family, p0, windows, conf, det, plant)
    pooled = r5(rng, plant)
    BAR = "0.416|5"
    # I1: 5b-kN promotes at most 5% of true edges, in every TIED cell with a true edge
    i1 = {k: share(c["true_promoted_5b_kN"], c["true"])
          for k, c in cells.items() if k.startswith("TIED") and c["true"]}
    # I2: the pooled test's level with no true edge, each correlation and horizon
    null = cells["TIED|0"]["fwd"]
    i2 = {}
    for key, f in null.items():
        rate = f["book_promoted"] / f["books"]
        se = math.sqrt(0.05 * 0.95 / f["books"])
        i2[key] = {"rate": round(rate, 4), "bound": round(0.05 + 3 * se, 4)}
    # I3: 5i+5h minus 5b-kN, as shares of the true edges that passed creation
    i3 = {}
    for p0 in (0.10, 0.30):
        c = cells[f"TIED|{p0:g}"]
        f = c["fwd"][BAR]
        i3[f"{p0:g}"] = {"5h": share(f["true_promoted_5h"], f["true_in_books"]),
                         "5b_kN": share(c["true_promoted_5b_kN"], c["true_pass"])}
        i3[f"{p0:g}"]["gap"] = round(i3[f"{p0:g}"]["5h"] - i3[f"{p0:g}"]["5b_kN"], 4)
    # I5: 5g on true edges of exactly 1 x SESOI that passed creation
    f5 = cells["TIED|0.1"]["fwd"][BAR]
    i5 = share(f5["true1_promoted_5g"], f5["true1_pass"])
    # I6: the ratio orders passes
    i6 = cells["TIED|0.1"]["t_gap_ratio"]
    # I7: the Bonferroni z as a hurdle, on the true edges the level passes
    cu = cells["TIED|0.1"]
    i7 = share(cu["u_true_clear_z_two"], cu["u_true_clear_level"])
    # I8: arithmetic. q = the share ruled first among the dated families
    q = DATED["before"] / (DATED["before"] + DATED["after"])
    mis_not = DATED["undated"] * q            # read as NOT ex ante: the ex-ante ones are wrong
    mis_ante = DATED["undated"] * (1.0 - q)   # read as ex ante: the ex-post ones are wrong
    invariants = {
        "I1_5b_kN_closes_the_book": all(v is not None and v <= 0.05 for v in i1.values()),
        "I2_pooled_level_holds": all(v["rate"] <= v["bound"] for v in i2.values()),
        "I3_recommended_beats_refusing": all(v["gap"] >= 0.30 for v in i3.values()),
        "I4_no_edge_book_rarely_promoted": all(v["rate"] <= v["bound"] for v in i2.values()),
        "I5_5g_cannot_finish": i5 is not None and i5 < 0.50,
        "I6_ratio_orders_passes": i6 is not None and i6 >= 0.10,
        "I7_bonferroni_z_rejects_true_edges": i7 is not None and i7 < 0.20,
        "I8_undated_read_as_not_ex_ante": (mis_ante - mis_not) >= 2.0,
    }
    report = {
        "R1_null_share_inside_promoted_books": {
            k: {key: share(f["nulls_promoted_5h"], f["members_promoted_5h"])
                for key, f in c["fwd"].items()}
            for k, c in cells.items() if not k.endswith("|0")},
        "R2_independent_worlds": {
            k: {"gap_ratio_1f": None if c["t_gap_ratio"] is None else round(c["t_gap_ratio"], 4),
                "gap_detectable_1d": (None if c["t_gap_detectable"] is None
                                      else round(c["t_gap_detectable"], 4)),
                "passes": c["t_passes"]}
            for k, c in cells.items() if not k.endswith("|0")},
        "R3_5b_k1_true_promoted_of_all_true": {
            k: share(c["true_promoted_5b_k1"], c["true"]) for k, c in cells.items() if c["true"]},
        "R4_by_cell": {
            k: {key: {"5h_true_promoted": share(f["true_promoted_5h"], f["true_in_books"]),
                      "5g_true_promoted": share(f["true_promoted_5g"], f["true_in_books"]),
                      "5g_true_1x_promoted": share(f["true1_promoted_5g"], f["true1_pass"]),
                      "book_promoted": share(f["book_promoted"], f["books"])}
                for key, f in c["fwd"].items()}
            for k, c in cells.items()},
        "R5_who_carries_the_book": pooled,
        "creation": {k: {"true": c["true"], "true_pass": c["true_pass"],
                         "null_pass": c["null_pass"],
                         "5b_kN_of_true_pass": share(c["true_promoted_5b_kN"], c["true_pass"])}
                     for k, c in cells.items()},
        "I7_beside": {"one_sided_z_at_batches": share(cu["u_true_clear_z_one"],
                                                      cu["u_true_clear_level"]),
                      "two_sided_z_at_pool_rows": share(cu["u_true_clear_z_two_pool"],
                                                        cu["u_true_clear_level"]),
                      "z_two_sided_batches": round(ND.inv_cdf(1 - 0.05 / 2 / COUNT_BATCHES), 4)},
    }
    return {"gate": "mc_cl910_registration_options", "seed": seed, "plant": plant,
            "worlds": WORLDS, "candidates": CANDIDATES,
            "invariants": invariants,
            "figures": {"I1": i1, "I2": i2, "I3": i3, "I5": i5, "I6": i6, "I7": i7,
                        "I8": {"q": round(q, 4), "mislabelled_read_not_ex_ante": round(mis_not, 2),
                               "mislabelled_read_ex_ante": round(mis_ante, 2)}},
            "reported": report, "R24": R24}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--record", help="publish the run's JSON through gate_report.write_record")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-independence", action="store_true")
    g.add_argument("--plant-hindsight", action="store_true")
    g.add_argument("--plant-shuffle", action="store_true")
    a = ap.parse_args(argv)
    plant = ("independence" if a.plant_independence else "hindsight" if a.plant_hindsight
             else "shuffle" if a.plant_shuffle else None)
    bad, runs = False, []
    for s in ([a.seed] if a.seed is not None else R24["seeds"]["fixed"]):
        res = run(s, plant)
        runs.append(res)
        print(json.dumps({k: res[k] for k in ("seed", "plant", "invariants", "figures")}))
        bad |= not all(res["invariants"].values())
    if a.record:
        text = json.dumps({"runs": runs}, indent=1, sort_keys=True) + "\n"
        print(gate_report.write_record(text, a.record))
    print("FAIL" if bad else "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
