r"""MC gate for CL-136 (cluster F39-SHUFFLE-PLANT-BAR): the decay gate's `shuffle-truth` plant.

    py -3.14 scripts/mc_cl136_shuffle_plant.py --run-on 2026-10-08

THE DEFECT. `scripts/mc_decay_predictors.py` judged ONE label shuffle against a fixed 0.12 bar on the largest
of seven AUCs; a correct harness clears it ~30% of the time, so neither verdict was evidence. THE REPAIR is
`adaptive_apex/research/shuffle_control.py` wired as `shuffle_truth_control`: K permutations drawn by the
plant, each scored by the REAL `score_plants`, judged against the closed-form Mann-Whitney null (mean,
variance, and the pairwise correlation of the midranks), Bonferroni at ALPHA_FW.

THE INVARIANTS (each GREEN when the claim holds; the verdict names how many PLANTS actually ran):
  I0  the fast rank path used by I1, I2, I4 gives the REAL harness's AUCs on the real store, to 1e-12.
  I1  the defect reproduces: the legacy rule fails a correct harness on >= 20% of fresh shuffles.
  I2  calibration: the control on a correct harness reads GREEN-fix-the-harness on no more seeds than the
      99.9% quantile of Binomial(seeds, ALPHA_FW) — the count a correctly calibrated control exceeds once
      in a thousand gate runs. (The first run's ad hoc bound, 0.3% at 1,000 seeds, was met EXACTLY at 3 of
      1,000; 3,000 further seeds read 2, both on the mean test, the joint test never: calibrated, and the
      bound was replaced by one with a basis.)
  I3  every planted HARNESS FAULT, run through the real `score_plants`, is caught on every seed, and the
      healthy twin on the same path, same seeds, is not.
  I4  the row's own first remedy (a calibrated bar on one shuffle) is BLIND to a skipped shuffle: its 99%
      bar exceeds the skipped shuffle's largest deviation — the reason it was not adopted.
  I5  determinism: the plant run twice on one seed writes identical readings.
  I6  the inferential null: on planted worlds with NO association and labels attached to symbols carrying
      several correlated cells, a CELL-level permutation rejects at 5% far more than 5% and the
      SYMBOL-level one does not — why `shuffle_truth_control` permutes symbols.
  I7  a reading, not a pass condition: the real store's true AUCs under the symbol-level null.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import date
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.mc_decay_predictors as dp  # noqa: E402
from adaptive_apex.research import shuffle_control as sc  # noqa: E402

R24 = {
    "red": ["skipped shuffle: the harness scores the true labels whatever it is handed (I3)",
            "stale permutation: the harness reuses the first labelling it saw (I3)",
            "own shuffle: the harness ignores the plant's labelling and draws its own valid one (I3)",
            "10% label leak: a tenth of the good cells keep their true label (I3)",
            "tie bug: the AUC counts a tie as a win (I3)",
            "half sample: the AUC is computed on a random half of the cells (I3)",
            "misaligned: each predictor is scored against a different labelling (I3)",
            "the legacy single-shuffle rule on a correct harness (I1)",
            "a cell-level permutation on symbol-clustered worlds with no association (I6)"],
    "green": ["the real score_plants, unwrapped, through shuffle_truth_control (I3)",
              "the control over a correct harness on many seeds (I2)",
              "the symbol-level permutation on the same worlds (I6)"],
    "same_path": ("every I3 plant and its twin run shuffle_truth_control over the same store and seeds, a "
                  "plant differing only by a wrapper around the real score_plants or its auc; I1 and I2 "
                  "share one store and one rank path checked equal to the harness by I0; I6's two nulls "
                  "share every world"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}

STORE = REPO / "data" / "plants" / "decay_predictors_cl134_20261008.jsonl"
OUT = REPO / "artifacts" / "mc_cl136_shuffle_plant.json"
K_REAL = 1000            # shuffles per real-path run: the measured K at which a 10% leak is caught on 100 of 100 seeds
CAL_SEEDS = 2000         # I2: seeds of the correct harness through the fast path, K = DEFAULT_SHUFFLES each
LEGACY_SHUFFLES = 10000  # I1 and I4
I6_WORLDS = 400; I6_DRAWS = 500


def load():
    rows = [json.loads(l) for l in STORE.read_text(encoding="utf-8").splitlines() if l.strip()]
    lab = dp.truth_labels()
    bad0 = np.array([lab.get(x["symbol"], "?") != "genuine" for x in rows])
    good = np.array([x["sr_is"] > 0.3 for x in rows]); gidx = np.where(good)[0]
    V = np.array([[rows[i][p] for p in dp.PREDICTORS] for i in gidx], float)
    return rows, bad0, gidx, V


class Fast:
    """The harness's AUC computation by midrank sums, vectorised over a batch of permutations."""
    def __init__(self, bad0, gidx, V):
        self.bad0, self.gidx, self.V = bad0, gidx, V
        self.rk = np.column_stack([rankdata(V[:, j]) for j in range(V.shape[1])])

    def aucs(self, perms):
        B = np.array([self.bad0[p][self.gidx] for p in perms]); n1 = B.sum(1); n0 = len(self.gidx) - n1
        return (B.astype(float) @ self.rk - (n1 * (n1 + 1) / 2)[:, None]) / (n1 * n0)[:, None], n1


# ------------------------------------------------------------------ the invariants

def i0_fast_equals_harness(rows, fast, seed):
    rng = np.random.default_rng([seed, 0]); perms = [rng.permutation(len(rows)) for _ in range(20)]
    A, _ = fast.aucs(perms); worst = 0.0
    for k, p in enumerate(perms):
        h = dp.score_plants(rows, "shuffle-truth", perm=p)["auc_spurious_or_decay_vs_genuine"]
        worst = max(worst, max(abs(h[pr] - A[k, j]) for j, pr in enumerate(dp.PREDICTORS)))
    return {"perms": 20, "max_abs_diff": worst, "verdict": "GREEN" if worst < 1e-12 else "RED"}


def legacy_worst(A):
    return np.abs(A - 0.5).max(1)


def i1_defect(rows, fast, seed):
    rng = np.random.default_rng([seed, 1])
    A, _ = fast.aucs([rng.permutation(len(rows)) for _ in range(LEGACY_SHUFFLES)])
    w = legacy_worst(A); rate = float((w >= 0.12).mean())
    return {"shuffles": LEGACY_SHUFFLES, "legacy_false_green": rate, "median_largest_dev": float(np.median(w)),
            "verdict": "GREEN" if rate >= 0.20 else "RED"}


def i2_calibration(rows, fast, values, seed):
    flags = 0
    for s in range(CAL_SEEDS):
        rng = np.random.default_rng([seed, 2, s])
        A, n1 = fast.aucs([rng.permutation(len(rows)) for _ in range(sc.DEFAULT_SHUFFLES)])
        c = sc.null_conformance({pr: A[:, j] for j, pr in enumerate(dp.PREDICTORS)}, n1, values)
        flags += c["verdict"] == "GREEN"
    from scipy.stats import binom
    bound = int(binom.ppf(0.999, CAL_SEEDS, sc.ALPHA_FW))
    return {"seeds": CAL_SEEDS, "shuffles": sc.DEFAULT_SHUFFLES, "false_green_seeds": int(flags),
            "false_green": flags / CAL_SEEDS, "design_alpha": sc.ALPHA_FW, "bound_seeds_binomial_q999": bound,
            "verdict": "GREEN" if flags <= bound else "RED"}


def _faults(rows, gidx):
    orig = dp.score_plants
    state = {}

    def skipped(r, plant, perm=None):
        return orig(r, None)

    def stale(r, plant, perm=None):
        state.setdefault("first", np.array(perm)); return orig(r, plant, perm=state["first"])

    def own(r, plant, perm=None):
        g = state.setdefault("own_rng", np.random.default_rng(99)); return orig(r, plant, perm=g.permutation(len(r)))

    def leak10(r, plant, perm=None):
        g = state.setdefault("leak_rng", np.random.default_rng(98)); p = np.array(perm)
        m = gidx[g.random(len(gidx)) < 0.10]; p[m] = m; return orig(r, plant, perm=p)

    def misaligned(r, plant, perm=None):
        g = state.setdefault("mis_rng", np.random.default_rng(97))
        base = orig(r, plant, perm=perm); out = base["auc_spurious_or_decay_vs_genuine"]
        for pr in dp.PREDICTORS[2:]:
            other = orig(r, plant, perm=g.permutation(len(r)))
            out[pr] = other["auc_spurious_or_decay_vs_genuine"][pr]
        return base

    orig_auc = dp.auc

    def tie_auc(score, label):
        s = np.asarray(score, float); y = np.asarray(label, bool); pos, neg = s[y], s[~y]
        return None if len(pos) == 0 or len(neg) == 0 else float((pos[:, None] >= neg[None, :]).mean())

    def half_auc(score, label):
        g = state.setdefault("half_rng", np.random.default_rng(96))
        keep = g.random(len(score)) < 0.5
        return orig_auc(np.asarray(score)[keep], np.asarray(label)[keep])

    return orig, orig_auc, {"skipped_shuffle": ("score", skipped), "stale_permutation": ("score", stale),
                            "own_shuffle": ("score", own), "leak_10pct": ("score", leak10),
                            "misaligned": ("score", misaligned), "tie_bug": ("auc", tie_auc),
                            "half_sample": ("auc", half_auc)}, state


def i3_faults(rows, gidx, seeds):
    out = {"shuffles": K_REAL, "seeds": seeds, "plants": {}, "twin": {}}
    for s in seeds:
        c = dp.shuffle_truth_control(rows, s, K_REAL)
        out["twin"][str(s)] = c["control"]["verdict"]
    caught_all = True
    names = list(_faults(rows, gidx)[2])
    for name in names:
        out["plants"][name] = {}
        for s in seeds:
            orig, orig_auc, faults, state = _faults(rows, gidx)
            kind, fn = faults[name]
            try:
                if kind == "score":
                    dp.score_plants = fn
                else:
                    dp.auc = fn
                c = dp.shuffle_truth_control(rows, s, K_REAL)["control"]
            finally:
                dp.score_plants = orig; dp.auc = orig_auc
            why = [g for g, v in c["groups"].items() if v["flag"]] + [p for p, v in c["pairs"].items() if v["flag"]]
            if c["count_mismatch"]:
                why.append(f"count mismatch on {c['count_mismatch']} shuffles")
            out["plants"][name][str(s)] = {"control": c["verdict"], "caught_by": why[:4]}
            caught_all = caught_all and c["verdict"] == "GREEN"
    twin_ok = all(v == "RED" for v in out["twin"].values())
    out["plants_ran"] = len(names) * len(seeds)
    out["verdict"] = "GREEN" if caught_all and twin_ok else "RED"
    return out


def i4_row_remedy(rows, fast, seed, true_aucs):
    rng = np.random.default_rng([seed, 4])
    A, _ = fast.aucs([rng.permutation(len(rows)) for _ in range(LEGACY_SHUFFLES)])
    bar = float(np.quantile(legacy_worst(A), 0.99))
    skipped = max(abs(v - 0.5) for v in true_aucs.values())
    return {"calibrated_bar_q99": bar, "skipped_shuffle_largest_dev": skipped,
            "verdict": "GREEN" if bar > skipped else "RED"}


def i5_determinism(rows, seed):
    a = dp.shuffle_truth_control(rows, seed, sc.MIN_SHUFFLES)
    b = dp.shuffle_truth_control(rows, seed, sc.MIN_SHUFFLES)
    same = json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    return {"shuffles": sc.MIN_SHUFFLES, "identical": same, "verdict": "GREEN" if same else "RED"}


def i6_cluster_null(rows, gidx, seed):
    sizes = {}
    for i in gidx:
        sizes[rows[i]["symbol"]] = sizes.get(rows[i]["symbol"], 0) + 1
    sz = np.array(sorted(sizes.values())); sym_of = np.repeat(np.arange(len(sz)), sz); n = len(sym_of)
    rng = np.random.default_rng([seed, 6]); rej = {"cell": 0, "symbol": 0}; worlds = 0
    while worlds < I6_WORLDS:
        u = rng.standard_normal(len(sz)); x = u[sym_of] + 0.5 * rng.standard_normal(n)
        ys = rng.random(len(sz)) < 0.3
        if ys.all() or not ys.any():
            continue
        y = ys[sym_of]; worlds += 1
        true = {"x": sc.midrank_auc(x, y)}
        cell = [sc.midrank_auc(x, y[rng.permutation(n)]) for _ in range(I6_DRAWS)]
        symb = []
        for _ in range(I6_DRAWS):
            yp = ys[rng.permutation(len(sz))][sym_of]
            symb.append(sc.midrank_auc(x, yp) if 0 < yp.sum() < n else 0.5)
        rej["cell"] += sc.max_t_pvalues(true, {"x": cell})["predictors"]["x"]["p_raw"] <= 0.05
        rej["symbol"] += sc.max_t_pvalues(true, {"x": symb})["predictors"]["x"]["p_raw"] <= 0.05
    rc, rs_ = rej["cell"] / worlds, rej["symbol"] / worlds
    se = math.sqrt(0.05 * 0.95 / worlds)
    return {"worlds": worlds, "draws": I6_DRAWS, "symbols": len(sz), "cells": n, "reject_at_5pct_cell": rc,
            "reject_at_5pct_symbol": rs_, "verdict": "GREEN" if rc > 0.05 + 4 * se and rs_ <= 0.05 + 3 * se else "RED"}


def run(run_on: str) -> dict:
    fresh = date.fromisoformat(run_on).toordinal()
    seeds = R24["seeds"]["fixed"] + [fresh]
    rows, bad0, gidx, V = load()
    fast = Fast(bad0, gidx, V)
    values = {pr: V[:, j] for j, pr in enumerate(dp.PREDICTORS)}
    true = dp.score_plants(rows, None)["auc_spurious_or_decay_vs_genuine"]
    res = {"run_on": run_on, "seeds": seeds, "store": STORE.relative_to(REPO).as_posix(), "invariants": {}}
    inv = res["invariants"]
    inv["I0_fast_equals_harness"] = i0_fast_equals_harness(rows, fast, seeds[0]); print("I0", inv["I0_fast_equals_harness"], flush=True)
    inv["I1_defect_reproduces"] = i1_defect(rows, fast, fresh); print("I1", inv["I1_defect_reproduces"], flush=True)
    inv["I2_calibration"] = i2_calibration(rows, fast, values, fresh); print("I2", inv["I2_calibration"], flush=True)
    inv["I3_faults_caught"] = i3_faults(rows, gidx, seeds); print("I3", inv["I3_faults_caught"]["verdict"], flush=True)
    inv["I4_row_remedy_blind"] = i4_row_remedy(rows, fast, fresh, true); print("I4", inv["I4_row_remedy_blind"], flush=True)
    inv["I5_determinism"] = i5_determinism(rows, seeds[0]); print("I5", inv["I5_determinism"], flush=True)
    inv["I6_cluster_null"] = i6_cluster_null(rows, gidx, fresh); print("I6", inv["I6_cluster_null"], flush=True)
    ctl = dp.shuffle_truth_control(rows, 20261002)      # mc_decay_predictors' default root seed, the one addendum 510 ran
    res["I7_reading"] = {"control": ctl["control"]["verdict"], "true_auc_pvalues": ctl["true_auc_pvalues"]}
    plants = inv["I3_faults_caught"]["plants_ran"] + 2      # I3's faults, I1's legacy rule, I6's cell-level null
    ok = sum(v["verdict"] == "GREEN" for v in inv.values())
    res["plants_ran"] = plants
    res["verdict"] = ("GREEN" if ok == len(inv) else "RED") + f": {ok} of {len(inv)} invariants GREEN, {plants} plants ran"
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", help="the run day (YYYY-MM-DD); the fresh seed is its ordinal")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    if not a.run_on:
        ap.error("--run-on is required: the gate reads no clock")
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    res = run(a.run_on)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(res["verdict"])
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
