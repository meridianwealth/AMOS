"""MC GATE for R-CL1065-1 (F217 / CL-1065; session A10, 2026-12-04): does R-b's per-period wear reading tell
ADAPTIVE reuse of one held-out period (each candidate steered by earlier held-out answers) from NON-adaptive
reuse (candidates chosen independently of it)?

Governed by the pre-registration in `research/R-CL1065-holdout-wear-four-steps.md` section 4 (commit
e098dabb), which fixes the world, arms, seeds and decision rule. Nothing here is chosen after that commit.

    py -3.14 scripts/mc_cl1065_holdout_wear.py --seed N [--live ROOT] > research/R-CL1065-gate/run_<sha>.json

Reads the live judged rows and plant verdicts read-only (the replay leg, reported, not a criterion); writes
stdout only. Deterministic for a given seed; no clock (S8).
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import sys
from pathlib import Path

import numpy as np

#: R1 - BASIS: pre-registered at e098dabb (note section 4.2); 64 = the most-used period on our stores
#: (step 1's log); H, K, D and the 0.3 step chosen a priori.
H_BARS = 500
K_FEATURES = 10
USES = (20, 64, 200)
DRAWS = 200
STEP_SD = 0.3
T_PASS = 1.645
ALPHA = 0.01
FIXED_SEEDS = (1065, 20261204)
FRESH_MAX_FLAG = 0.05
WORN_MIN_FLAG = 0.90

R24 = {"plants": ["P-WORN"], "twin": "T-FRESH",
       "red": ["P-WORN: candidates steered by earlier held-out answers (best-so-far plus noise) must be flagged WORN in at least 90% of draws at U = 64 and U = 200"],
       "green": ["T-FRESH: the same number of non-adaptive uses must be flagged WORN in at most 5% of draws at every U"],
       "same_path": "both arms go through the same reading() call against the same p0",
       "seeds": {"fixed": [1065, 20261204], "fresh": "passed as --seed, distinct from both (pre-registered at e098dabb)"}}


def binom_bound(u: int, p0: float, alpha: float = ALPHA) -> int:
    """Smallest k with P(X >= k) <= alpha under Binomial(u, p0): a count at or above k reads WORN."""
    tail = 1.0
    for k in range(u + 1):
        if tail <= alpha:
            return k
        tail -= math.comb(u, k) * p0 ** k * (1 - p0) ** (u - k)
    return u + 1


def reading(passes: int, uses: int, p0: float) -> bool:
    """R-b's wear reading for one period: WORN when the passes reach the one-sided 99% binomial bound."""
    return passes >= binom_bound(uses, p0)


def t_stat(x: np.ndarray) -> float:
    sd = x.std(ddof=1)
    return float(x.mean() / (sd / math.sqrt(len(x)))) if sd > 0 else 0.0


def run_arm(rng, uses: int, adaptive: bool) -> int:
    r = rng.standard_normal(H_BARS)
    X = rng.standard_normal((H_BARS, K_FEATURES))
    passes = 0
    best_w, best_t = None, -math.inf
    for i in range(uses):
        if adaptive and best_w is not None:
            w = best_w + rng.normal(0.0, STEP_SD, K_FEATURES)
        else:
            w = rng.standard_normal(K_FEATURES)
        t = t_stat(np.sign(X @ w) * r)
        passes += t > T_PASS
        if t > best_t:
            best_w, best_t = w, t
    return passes


def fresh_rate(seed: int) -> float:
    rng = np.random.default_rng(seed)
    n = ok = 0
    for _ in range(DRAWS):
        r = rng.standard_normal(H_BARS)
        X = rng.standard_normal((H_BARS, K_FEATURES))
        w = rng.standard_normal(K_FEATURES)
        ok += t_stat(np.sign(X @ w) * r) > T_PASS
        n += 1
    return ok / n


def run_seed(seed: int, p0: float) -> dict:
    rng = np.random.default_rng(seed)
    out = {}
    for u in USES:
        flags = {"T-FRESH": 0, "P-WORN": 0}
        mean_pass = {"T-FRESH": 0.0, "P-WORN": 0.0}
        for _ in range(DRAWS):
            for arm, adaptive in (("T-FRESH", False), ("P-WORN", True)):
                k = run_arm(rng, u, adaptive)
                flags[arm] += reading(k, u, p0)
                mean_pass[arm] += k / DRAWS
        out[str(u)] = {"bound": binom_bound(u, p0),
                       "flag_share": {a: flags[a] / DRAWS for a in flags},
                       "mean_passes": {a: round(v, 2) for a, v in mean_pass.items()}}
    rule1 = all(v["flag_share"]["T-FRESH"] <= FRESH_MAX_FLAG for v in out.values())
    rule2 = all(out[str(u)]["flag_share"]["P-WORN"] >= WORN_MIN_FLAG for u in (64, 200))
    return {"seed": seed, "uses": out, "twin_T-FRESH_green": rule1, "plant_P-WORN_red": rule2,
            "rule1": rule1, "rule2": rule2}


def _rows(p: Path):
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def replay(live: Path) -> dict:
    judged = len(_rows(live / "data/loop_state/bg_failures.jsonl"))
    finals = len(_rows(live / "data/loop_state/bg_passes.jsonl"))
    judged += finals
    n = ok = 0
    for vf in sorted(glob.glob(str(live / "data/plants/verdicts_*.jsonl"))):
        seed = Path(vf).stem.split("_")[1]
        tf = live / "data/plants" / f"truth_{seed}.json"
        if not tf.exists():
            continue
        truth = json.loads(tf.read_text(encoding="utf-8"))
        cls = {v.get("symbol"): v.get("class") for v in truth.values() if isinstance(v, dict)}
        for r in _rows(Path(vf)):
            if str(cls.get(r.get("symbol"))).upper() == "NULL" and r.get("trap", "none") == "none":
                n += 1
                ok += bool(r.get("final"))
    p_null = ok / n if n else None
    return {"judged": judged, "final_passes": finals, "null_plants": n, "null_final_passes": ok,
            "p_null": p_null, "expected_false_finals": round(judged * p_null, 1) if p_null else None,
            "worn_bound": binom_bound(judged, p_null) if p_null else None,
            "reads_worn": reading(finals, judged, p_null) if p_null else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--live", default=r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    a = ap.parse_args()
    if a.seed in FIXED_SEEDS:
        print(json.dumps({"refused": f"fresh seed {a.seed} equals a fixed seed {FIXED_SEEDS}"}))
        sys.exit(2)
    p0 = fresh_rate(FIXED_SEEDS[0])
    runs = [run_seed(s, p0) for s in (*FIXED_SEEDS, a.seed)]
    adopt = all(r["rule1"] and r["rule2"] for r in runs)
    print(json.dumps({"gate": "mc_cl1065_holdout_wear", "prereg": "e098dabb", "R24": R24, "p0": p0,
                      "runs": runs, "verdict": "ADOPT R-b" if adopt else "NOT ADOPTED",
                      "replay": replay(Path(a.live))}, indent=1))


if __name__ == "__main__":
    main()
