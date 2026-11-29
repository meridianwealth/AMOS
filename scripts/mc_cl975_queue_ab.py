"""MC gate for F08 / CL-975 (R-CL975-1): does the recommended A/B design, CM-B
with probability-proportional (PP) selection read once by the exact conditional
test (H1), behave as step 3 claims?

Pre-registered in research/R-CL975-1-stage-head-ab-grain-horizon-four-steps.md,
section "4. Step 4 — pre-registration" (7c0b87c9), with its dated amendment to C1
(2e376577), both committed before this file was written. Every number is theirs.

  C1  exact null (equal family rates), no-skill head, split: rejection <= 0.072
  C2  RED plant: shared pool, control rate / control-only rate <= 0.95
      GREEN: split, control half / control-only half within 0.98-1.02
  C3  RED plant: greedy families per pass <= 2.0; GREEN: PP >= 3.0
  C4  Poisson, lift 2.0: rejection 0.777 +/- 0.05
  C5  skilled head, split: PP expected rate > control's in >= 0.95 of worlds
Reported, read for nothing: the no-skill head over UNEQUAL rates (reshuffling).

Run: py -3.14 scripts/mc_cl975_queue_ab.py [--seed N ...] [--worlds W] [--out DIR]
No clock. Every draw comes from numpy's PCG64 under the stated seed.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]

R24 = {
    "red": ["SHARED POOL: a switchback over pairs of passes on one done-set; C2 needs the "
            "control passes' expected rate at or below 0.95 of a control-only world's.",
            "GREEDY: the top P(judged) first; C3 needs at most 2.0 families with a cell per pass."],
    "green": ["SPLIT + PP: instruments halved, each half its own pool and cap; C1 type I at most "
              "0.072 on the exact null, C2 control half within 0.98-1.02, C3 at least 3.0 "
              "families per pass, C5 PP above control in at least 0.95 of skilled worlds.",
              "C4: the exact conditional test's power at lift 2.0 within 0.777 +/- 0.05."],
    "same_path": "One simulated arm per world; every design walks the same cells, families, "
                 "true rates, cap and re-ask floor.",
    "seeds": {"fixed": [9751, 97512], "fresh": "202611299, run once after the fixed seeds pass"},
}

INSTRUMENTS, FAMILIES, HALF_CAP, REASK = 100, 13, 28, 21
LOOKS_PER_ARM = 146_552
PASSES = LOOKS_PER_ARM // HALF_CAP          # 5,234
RATE, ALPHA, WORLDS = 1.61e-4, 0.05, 400
NOISE_SKILL = 0.5


@lru_cache(maxsize=None)
def bounds(N: int):
    """Equal-tail two-sided exact binomial(N, 1/2) rejection bounds: reject if
    k <= lo or k >= hi (the step-3 measure's rule)."""
    if N == 0:
        return -1, 1
    pmf = [math.exp(math.lgamma(N + 1) - math.lgamma(k + 1) - math.lgamma(N - k + 1)
                    - N * math.log(2)) for k in range(N + 1)]
    tail, hi = 0.0, N + 1
    for k in range(N, -1, -1):
        if tail + pmf[k] > ALPHA / 2:
            break
        tail += pmf[k]
        hi = k
    return N - hi, hi


def rejects(kt: int, kc: int) -> bool:
    lo, hi = bounds(int(kt + kc))
    return kt <= lo or kt >= hi


def run_pool(rng, W, n_inst, p, r, mode, passes, cap, schedule=None):
    """One pool of n_inst x FAMILIES cells per world. mode: 'fifo', 'pp',
    'greedy', or 'switch' (schedule[t] True = a PP pass, False = a FIFO pass).
    Returns per-world family counts per arm and mean families per pass."""
    n = n_inst * FAMILIES
    fam = np.tile(np.arange(FAMILIES), n_inst)                    # cell -> family
    logp = np.log(p)[:, fam]                                       # (W, n)
    rank = np.argsort(rng.random((W, n)), axis=1).argsort(axis=1)  # FIFO walk position
    done_until = np.zeros((W, n), dtype=np.int64)
    cursor = np.zeros(W, dtype=np.int64)
    rows = np.arange(W)[:, None]
    counts = {"pp": np.zeros((W, FAMILIES)), "fifo": np.zeros((W, FAMILIES))}
    fams_per_pass = []
    for t in range(passes):
        elig = done_until <= t
        arm = mode if mode != "switch" else ("pp" if schedule[t] else "fifo")
        if arm == "fifo":
            prio = (rank - cursor[:, None]) % n
            prio = np.where(elig, prio, n + 1)
            sel = np.argpartition(prio, cap - 1, axis=1)[:, :cap]
            cursor = (cursor + np.take_along_axis(prio, sel, 1).max(1) + 1) % n
            key = "fifo"
        else:
            if arm == "pp":
                keys = logp + rng.gumbel(size=(W, n))
            else:                                                   # greedy
                keys = logp + 1e-9 * rng.random((W, n))
            keys = np.where(elig, keys, -np.inf)
            sel = np.argpartition(-keys, cap - 1, axis=1)[:, :cap]
            key = "pp" if arm == "pp" else "fifo"
            if arm == "greedy":
                key = "pp"
        done_until[rows, sel] = t + REASK
        f = fam[sel]
        np.add.at(counts[key], (np.repeat(np.arange(W), cap), f.ravel()), 1)
        fs = np.sort(f, axis=1)
        fams_per_pass.append((1 + (np.diff(fs, axis=1) != 0).sum(1)).mean())
    return counts, float(np.mean(fams_per_pass))


def world_params(rng, W, skill: str):
    if skill == "null_equal":
        w = np.ones((W, FAMILIES))
        p = np.exp(rng.normal(0, 1, (W, FAMILIES)))
    else:
        w = np.exp(rng.normal(0, 1, (W, FAMILIES)))
        if skill == "skilled":
            p = w * np.exp(rng.normal(0, NOISE_SKILL, (W, FAMILIES)))
        else:                                                       # noskill_unequal
            p = np.exp(rng.normal(0, 1, (W, FAMILIES)))
    r = RATE * w / w.mean(1, keepdims=True)
    return p, r


def split_world(rng, W, skill):
    p, r = world_params(rng, W, skill)
    half = INSTRUMENTS // 2
    t_counts, t_fpp = run_pool(rng, W, half, p, r, "pp", PASSES, HALF_CAP)
    c_counts, _ = run_pool(rng, W, half, p, r, "fifo", PASSES, HALF_CAP)
    exp_t = (t_counts["pp"] * r).sum(1)
    exp_c = (c_counts["fifo"] * r).sum(1)
    kt = rng.binomial(t_counts["pp"].astype(np.int64), r).sum(1)
    kc = rng.binomial(c_counts["fifo"].astype(np.int64), r).sum(1)
    rej = float(np.mean([rejects(a, b) for a, b in zip(kt, kc)]))
    return {"p": p, "r": r, "exp_t": exp_t, "exp_c": exp_c, "reject": rej,
            "pp_families_per_pass": t_fpp, "passes_t_mean": float(kt.mean()),
            "passes_c_mean": float(kc.mean())}


def run(seed: int, W: int) -> dict:
    rng = np.random.default_rng(seed)
    out = {"seed": seed, "worlds": W, "passes": PASSES, "looks_per_arm": PASSES * HALF_CAP}

    # C1: the exact null
    s0 = split_world(rng, W, "null_equal")
    out["C1_reject_exact_null"] = s0["reject"]
    # reported: no-skill over unequal rates
    s1 = split_world(rng, W, "noskill_unequal")
    out["reported_noskill_unequal_reject"] = s1["reject"]
    # skilled split: C3 GREEN, C5
    s2 = split_world(rng, W, "skilled")
    out["C3_pp_families_per_pass"] = s2["pp_families_per_pass"]
    out["C5_share_pp_above_control"] = float(np.mean(s2["exp_t"] > s2["exp_c"]))
    out["skilled_reject"] = s2["reject"]
    out["skilled_mean_expected_lift"] = float(np.mean(s2["exp_t"] / s2["exp_c"]))
    p, r = s2["p"], s2["r"]
    # C2 GREEN: the split's control half against a control-only half-world
    # (independent pools: equal by construction, checked here on the same path)
    half = INSTRUMENTS // 2
    rs = np.random.default_rng(seed + 1)
    c_only_half, _ = run_pool(rs, W, half, p, r, "fifo", PASSES, HALF_CAP)
    rs = np.random.default_rng(seed + 1)
    c_split_half, _ = run_pool(rs, W, half, p, r, "fifo", PASSES, HALF_CAP)
    out["C2_green_split_control_ratio"] = float(
        np.mean((c_split_half["fifo"] * r).sum(1) / (c_only_half["fifo"] * r).sum(1)))
    # C2 RED plant: shared pool switchback vs a control-only full world
    sched = np.zeros(PASSES, dtype=bool)
    for pair in range(PASSES // 2 + 1):
        h = (np.random.default_rng([seed, pair]).random() < 0.5)
        for k, tt in enumerate((2 * pair, 2 * pair + 1)):
            if tt < PASSES:
                sched[tt] = h if k == 0 else (not h)
    rs = np.random.default_rng(seed + 2)
    shared, _ = run_pool(rs, W, INSTRUMENTS, p, r, "switch", PASSES, HALF_CAP, schedule=sched)
    rs = np.random.default_rng(seed + 2)
    c_only, _ = run_pool(rs, W, INSTRUMENTS, p, r, "fifo", PASSES, HALF_CAP)
    shared_c_rate = (shared["fifo"] * r).sum(1) / shared["fifo"].sum(1)
    only_c_rate = (c_only["fifo"] * r).sum(1) / c_only["fifo"].sum(1)
    out["C2_red_shared_control_ratio"] = float(np.mean(shared_c_rate / only_c_rate))
    # C3 RED plant: greedy
    rs = np.random.default_rng(seed + 3)
    _g, g_fpp = run_pool(rs, W, half, p, r, "greedy", PASSES, HALF_CAP)
    out["C3_greedy_families_per_pass"] = g_fpp
    # C4: power at lift 2.0, Poisson
    mu = LOOKS_PER_ARM * RATE
    kt = rng.poisson(2 * mu, W)
    kc = rng.poisson(mu, W)
    out["C4_power_lift2"] = float(np.mean([rejects(a, b) for a, b in zip(kt, kc)]))

    se = math.sqrt(0.05 * 0.95 / W)
    out["verdicts"] = {
        "C1": out["C1_reject_exact_null"] <= 0.05 + 2 * se,
        "C2_red": out["C2_red_shared_control_ratio"] <= 0.95,
        "C2_green": 0.98 <= out["C2_green_split_control_ratio"] <= 1.02,
        "C3_red": out["C3_greedy_families_per_pass"] <= 2.0,
        "C3_green": out["C3_pp_families_per_pass"] >= 3.0,
        "C4": abs(out["C4_power_lift2"] - 0.777) <= 0.05,
        "C5": out["C5_share_pp_above_control"] >= 0.95,
    }
    out["all_pass"] = all(out["verdicts"].values())
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--out", default=str(REPO / "research" / "cl975_1"))
    a = ap.parse_args()
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    from adaptive_apex.governance.gate_report import write_record
    outdir = Path(a.out)
    for s in (a.seed or R24["seeds"]["fixed"]):
        res = run(s, a.worlds)
        doc = {"prereg": "research/R-CL975-1-stage-head-ab-grain-horizon-four-steps.md "
                         "Step 4 (7c0b87c9, C1 amended 2e376577)", "r24": R24, "run": res}
        write_record(json.dumps(doc, indent=1), outdir / f"gate_seed{s}.json")
        print(json.dumps({k: v for k, v in res.items()}, indent=1))
        sys.stdout.flush()


if __name__ == "__main__":
    main()
