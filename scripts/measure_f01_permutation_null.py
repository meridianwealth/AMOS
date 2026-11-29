"""F01 break test — is `signal_permutation`'s bootstrap null WORSE than the
permutation it says it is, and worse WHERE?

    py -3.14 scripts/measure_f01_permutation_null.py

M3 (`scripts/measure_f01_validators.py`) established the mechanical fact: the
shipped test resamples the position series with a stationary bootstrap, WITH
REPLACEMENT, so exposure is preserved only in expectation — sd 0.063 and a
range of [0.295, 0.702] around a realised 0.5 — while the module's own
docstring claims *"A strategy that is long 60% of the time in a rising market
will still be long 60% of the time after permutation"*. **A false docstring is
not yet a defect in the verdict**, and the handover's own I4 lesson is that
separation is not discrimination: discrimination is POWER AT A CONTROLLED
SIZE, two conditions, and a claim about a null distribution has to be measured
as both.

So this measures, over seeded worlds:

  SIZE   a NO-SKILL signal — persistence and exposure matched to the skilled
         one, timing independent of the returns. The share of worlds the test
         rejects at p < 0.05 is its false-positive rate and must sit near 0.05
         for either null to be read at all.

  POWER  a SKILLED signal — long exactly when the next block's drift is
         positive, at a controlled strength. The share of worlds rejected is
         the power, and it is only comparable between the two nulls at the
         same measured size.

  WHERE  the same pair at LOW realised exposure (long ~20% of the time), which
         is where the bootstrap's extra exposure variance should bite hardest:
         resamples that happen to draw a high-exposure signal capture the
         market's drift and fatten the null's upper tail.

**What would REFUTE the change**: sizes that differ, or power equal at equal
size. Then the bootstrap's variable exposure costs nothing, the docstring is
merely wrong, and the honest act is to fix the sentence and leave the code.

Determinism: one seed literal; every world's seed is derived from it by index.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics as st
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import monte_carlo as mc                 # noqa: E402

SEED = 20261008
LEVEL = 0.05


def _true_block_permutation(positions, block_length, rng):
    """A REORDERING in blocks — every element used exactly once, so the
    permuted signal's exposure equals the realised one EXACTLY. This is what
    Masters' test is: a permutation, not a resampling."""
    n = len(positions)
    blocks, i = [], 0
    while i < n:
        ln = max(1, min(int(rng.expovariate(1.0 / block_length)) + 1, n - i))
        blocks.append(positions[i:i + ln])
        i += ln
    rng.shuffle(blocks)
    return [v for b in blocks for v in b]


def _world(seed, n, exposure, skill, drift=0.0005, vol=0.01, run=25):
    """Returns, and a long/flat signal with the asked exposure and skill.

    `skill` 0.0 is no skill: the signal's blocks are placed independently of
    the returns. `skill` 1.0 places long blocks on the windows with the
    highest realised forward drift — perfect timing. Exposure is held at the
    asked level in BOTH arms so size and power are measured on signals that
    differ only in their timing.
    """
    rng = random.Random(seed)
    rets = [rng.gauss(drift, vol) for _ in range(n)]
    n_blocks = n // run
    block_drift = [sum(rets[b * run:(b + 1) * run]) for b in range(n_blocks)]
    want = max(1, int(round(exposure * n_blocks)))
    order = sorted(range(n_blocks), key=lambda b: -block_drift[b])
    if skill >= 1.0:
        chosen = set(order[:want])
    elif skill <= 0.0:
        idx = list(range(n_blocks))
        rng.shuffle(idx)
        chosen = set(idx[:want])
    else:
        k = int(round(skill * want))
        chosen = set(order[:k])
        rest = [b for b in range(n_blocks) if b not in chosen]
        rng.shuffle(rest)
        chosen |= set(rest[:want - k])
    pos = []
    for b in range(n_blocks):
        pos.extend([1.0 if b in chosen else 0.0] * run)
    pos.extend([0.0] * (n - len(pos)))
    return pos, rets


def _p_bootstrap(pos, rets, seed, permutations):
    r = mc.signal_permutation(positions=pos, asset_returns=rets,
                              permutations=permutations, seed=seed)
    return r.p_value


def _p_permutation(pos, rets, seed, permutations):
    realised = sum(p * x for p, x in zip(pos, rets))
    rng = random.Random(seed)
    sims = [sum(a * b for a, b in zip(
        _true_block_permutation(pos, mc.DEFAULT_BLOCK, rng), rets))
        for _ in range(permutations)]
    at_or_above = sum(1 for s in sims if s >= realised)
    return (at_or_above + 1) / (permutations + 1)


def arm(name, *, worlds, n, exposure, skill, permutations):
    boot, perm, exp_sd = [], [], []
    for w in range(worlds):
        pos, rets = _world(SEED + 1000 * w, n, exposure, skill)
        exp_sd.append(sum(pos) / len(pos))
        boot.append(_p_bootstrap(pos, rets, SEED + w, permutations))
        perm.append(_p_permutation(pos, rets, SEED + w, permutations))
    out = {
        "arm": name, "worlds": worlds, "n": n, "exposure_asked": exposure,
        "exposure_realised_mean": round(st.mean(exp_sd), 4),
        "skill": skill,
        "bootstrap_reject_rate": round(
            sum(1 for p in boot if p < LEVEL) / worlds, 4),
        "permutation_reject_rate": round(
            sum(1 for p in perm if p < LEVEL) / worlds, 4),
        "bootstrap_p_median": round(st.median(boot), 4),
        "permutation_p_median": round(st.median(perm), 4),
    }
    print(f"  {name:28s} exposure {out['exposure_realised_mean']:.2f} "
          f"skill {skill:.1f} -> reject: bootstrap "
          f"{out['bootstrap_reject_rate']:.3f}  permutation "
          f"{out['permutation_reject_rate']:.3f}  "
          f"(median p {out['bootstrap_p_median']:.3f} / "
          f"{out['permutation_p_median']:.3f})", flush=True)
    return out


def main():
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=120)
    ap.add_argument("--permutations", type=int, default=400)
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--skills", type=float, nargs="+",
                    default=[0.1, 0.2, 0.4])
    ap.add_argument("--artifact", default=str(
        REPO / "artifacts" / "measure_f01_permutation_null.json"))
    a = ap.parse_args()

    print(f"size and power at level {LEVEL}, {a.worlds} worlds, "
          f"{a.permutations} resamples, n={a.n}")
    # **POWER AT 1.000 CANNOT DISCRIMINATE** — the first run of this script
    # measured skill=1.0 and got 1.000 against 1.000, which is the handover's
    # own I4 lesson reappearing inside this gate: a saturated arm separates
    # nothing. The skill levels below put power in the middle of its range,
    # which is the only place a difference between two nulls can show.
    arms = []
    for lbl, exposure in (("mid", 0.5), ("low", 0.2)):
        arms.append(arm(f"SIZE {lbl} exposure", worlds=a.worlds, n=a.n,
                        exposure=exposure, skill=0.0,
                        permutations=a.permutations))
        for sk in a.skills:
            arms.append(arm(f"POWER {lbl} exposure skill {sk}",
                            worlds=a.worlds, n=a.n, exposure=exposure,
                            skill=sk, permutations=a.permutations))
    by = {x["arm"]: x for x in arms}
    verdict = []
    for lbl in ("mid", "low"):
      for sk in a.skills:
        s = by[f"SIZE {lbl} exposure"]
        p = by[f"POWER {lbl} exposure skill {sk}"]
        size_gap = abs(s["bootstrap_reject_rate"] - s["permutation_reject_rate"])
        power_gap = p["permutation_reject_rate"] - p["bootstrap_reject_rate"]
        verdict.append({
            "exposure": lbl, "skill": sk,
            "size_bootstrap": s["bootstrap_reject_rate"],
            "size_permutation": s["permutation_reject_rate"],
            "size_gap": round(size_gap, 4),
            "power_bootstrap": p["bootstrap_reject_rate"],
            "power_permutation": p["permutation_reject_rate"],
            "power_gain_from_permutation": round(power_gap, 4),
            # Only comparable where the two nulls hold the same size.
            "comparable_at_equal_size": size_gap <= 0.05,
        })
        print(f"{lbl:>4s} exposure skill {sk}: size {s['bootstrap_reject_rate']:.3f} vs "
              f"{s['permutation_reject_rate']:.3f} (gap {size_gap:.3f}) · "
              f"power gain from a true permutation "
              f"{power_gap:+.3f}")
    doc = {"seed": SEED, "level": LEVEL, "arms": arms, "verdict": verdict}
    Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
    Path(a.artifact).write_text(json.dumps(doc, indent=2), encoding="utf-8")
    print(f"wrote {a.artifact}")


if __name__ == "__main__":
    main()
