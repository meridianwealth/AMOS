"""CL-1402 / F321 gate: does the long-leg share recover the leg an effect rests on?

R24 = {
    "red": [
        "plant C: the carried 1.0 prior (today's index) on the patch worlds; I1b must fail",
        "plant B: the unconditional-mean benchmark (share = 1 - f) on the patch worlds; I3 must fail",
    ],
    "green": ["no plant: arm P (the shipped pooled share) holds I1b, I2, I3 and I4 on every seed; "
              "I1 is reported and is not a bar"],
    "same_path": "the shipped long_leg.leg_share, pooled_share and patch_long_leg over the same drawn "
                 "worlds for every arm (common random numbers)",
    "seeds": {"fixed": [1402, 20261211], "fresh": "--seed"},
}

Pre-registered in research/R-CL1402-1-long-leg-four-steps.md, section "Step 4a".
Worlds: one asset, long/flat timing rule, `f` = fraction of bars on, daily log
returns ~ N(mu_on, s) on held bars and N(mu_off, s) on flat bars, the leg each
world rests on PLANTED. A world's TRUE long-leg share is clip(mu_on/(mu_on-mu_off), 0, 1)
(the cash-benchmark decomposition: a long/flat holder earns mu_on over flat, and
-mu_off is only earned by a short it may not take).

Arms, each fed the SAMPLE means a screen would report:
  A  cash benchmark       share = clip(m_on/(m_on-m_off), 0, 1); 0 when m_on <= 0
  B  unconditional mean   share = clip((m_on-m)/(m_on-m_off), 0, 1), m = sample mean
  C  carried prior        share = 1.0 (today's index)

Criteria (fixed before the run):
  I1  short-only worlds (mu_on <= 0 < -mu_off): the arm scores EXACTLY 0 in >= 95%
      of worlds (C-O8, ruled: exact zero). Sampling can push m_on above 0, so not 100%.
  I2  mixed and long-only worlds: mean |share - true share| <= 0.10.
  I3  the arm's share must MOVE with the planted leg: Spearman rank correlation
      between true and estimated share over all worlds >= 0.5.
  I4  identity: arm A on five fixed (m_on, m_off) probes reproduces
      adaptive_apex.prospecting.long_leg.leg_share (the shipped function, fed
      bps) within 1e-12, and is exactly 0 on exactly the same probes.
Plants: C must fail I1; B must fail I3 (share = 1-f whatever the returns).
AMENDED (pre-registration f2f025bf, research note section 8): PATCH worlds of
k in {3, 5, 10} screens sharing one planted leg, 300 per seed; arm P = the pooled
share (shared `long_leg.pooled_share`); I1 kept and REPORTED, not deciding; I1b
(deciding) mean share credited to short-only worlds <= 0.05; I2, I3 on P's patch
worlds; I4 extended to `long_leg.patch_long_leg` on a fixed three-screen probe.
Plants: C must fail I1b, B must fail I3. Round-1 records keep their own names.
ROUND 6 (pre-registration 755acaa7, note section 23): unchanged scoring; run with
--prereg 755acaa7, records artifacts/mc_cl1402_long_leg_r6_seed<seed>.json.
Usage: py -3.14 scripts/mc_cl1402_long_leg.py --seed 1402 [--worlds 600] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

R24 = {
    "red": [
        "plant C: the carried 1.0 prior (today's index) on the patch worlds; I1b must fail",
        "plant B: the unconditional-mean benchmark (share = 1 - f) on the patch worlds; I3 must fail",
    ],
    "green": ["no plant: arm P (the shipped pooled share) holds I1b, I2, I3 and I4 on every seed; "
              "I1 is reported and is not a bar"],
    "same_path": "the shipped long_leg.leg_share, pooled_share and patch_long_leg over the same drawn "
                 "worlds for every arm (common random numbers)",
    "seeds": {"fixed": [1402, 20261211], "fresh": "--seed"},
}


def _clip(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


def arm_a(m_on, m_off, m):
    if m_on <= 0:
        return 0.0
    d = m_on - m_off
    return 1.0 if d <= 0 else _clip(m_on / d)


def arm_b(m_on, m_off, m):
    d = m_on - m_off
    return 1.0 if d <= 0 else _clip((m_on - m) / d)


def arm_c(m_on, m_off, m):
    return 1.0


ARMS = {"A_cash": arm_a, "B_uncond": arm_b, "C_prior": arm_c}


def planted(rng, kind):
    edge = rng.uniform(0.0015, 0.004)   # planted contrast D per bar
    if kind == "short_only":
        mu_on = -rng.uniform(0.0, 0.3) * edge
        mu_off = mu_on - edge
    elif kind == "long_only":
        mu_off = rng.uniform(0.0, 0.3) * edge
        mu_on = mu_off + edge
    else:
        lam = rng.uniform(0.15, 0.85)
        mu_on, mu_off = lam * edge, -(1 - lam) * edge
    return mu_on, mu_off


def sample(rng, mu_on, mu_off):
    s = 0.02                       # daily vol, chosen a priori (a crypto-like 2%)
    f = rng.uniform(0.2, 0.8)       # fraction on, a priori range
    n = rng.choice([500, 1000, 2000])
    on = [rng.gauss(mu_on, s) for _ in range(int(n * f))]
    off = [rng.gauss(mu_off, s) for _ in range(n - int(n * f))]
    m_on, m_off = sum(on) / len(on), sum(off) / len(off)
    m = (sum(on) + sum(off)) / n
    return m_on, m_off, m


def truth(mu_on, mu_off):
    return 0.0 if mu_on <= 0 else _clip(mu_on / (mu_on - mu_off))


def world(rng, kind):
    mu_on, mu_off = planted(rng, kind)
    m_on, m_off, m = sample(rng, mu_on, mu_off)
    return kind, truth(mu_on, mu_off), m_on, m_off, m


def patch_world(rng, kind):
    mu_on, mu_off = planted(rng, kind)
    k = rng.choice([3, 5, 10])
    return kind, truth(mu_on, mu_off), [sample(rng, mu_on, mu_off)[:2] for _ in range(k)]


def score(ws_kind_true, est):
    so = [e for (k, _), e in zip(ws_kind_true, est) if k == "short_only"]
    err = [abs(e - t) for (k, t), e in zip(ws_kind_true, est) if k != "short_only"]
    i1 = sum(1 for e in so if e == 0.0) / len(so)
    i1b = sum(so) / len(so)
    i2 = sum(err) / len(err)
    i3 = spearman([t for _, t in ws_kind_true], est)
    return {"I1_exact_zero_rate": round(i1, 4), "I1_reported": i1 >= 0.95,
            "I1b_short_only_credit": round(i1b, 4), "I1b": i1b <= 0.05,
            "I2_mean_abs_err": round(i2, 4), "I2": i2 <= 0.10,
            "I3_spearman": round(i3, 4), "I3": i3 >= 0.5}


def spearman(a, b):
    def ranks(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2.0
            i = j + 1
        return r
    ra, rb = ranks(a), ranks(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = math.sqrt(sum((x - ma) ** 2 for x in ra))
    vb = math.sqrt(sum((y - mb) ** 2 for y in rb))
    return 0.0 if va == 0 or vb == 0 else cov / (va * vb)


PATCH_WORLDS = 300


def feasibility():
    """Round 3 (pre-registration 8fbd55ab, o4e): the deciding inputs' counts,
    read from the design alone BEFORE any world is drawn or scored."""
    from adaptive_apex.governance import prereg_feasibility as PF
    kinds = [("short_only", "mixed", "long_only")[i % 3] for i in range(PATCH_WORLDS)]
    n_short = sum(1 for k in kinds if k == "short_only")
    return PF.require_inputs({"I1b": PF.times_entry(n_short, 30),
                              "I2": PF.times_entry(PATCH_WORLDS - n_short, 30),
                              "I3": PF.times_entry(PATCH_WORLDS, 30),
                              "I4": PF.times_entry(6, 6)})


def run(seed, worlds):
    from adaptive_apex.prospecting.long_leg import leg_share, pooled_share, patch_long_leg
    rng = random.Random(seed)
    kinds = ("short_only", "mixed", "long_only")
    ws = [world(rng, kinds[i % 3]) for i in range(worlds)]
    out = {}
    for name, fn in ARMS.items():
        est = [fn(m_on, m_off, m) for _, _, m_on, m_off, m in ws]
        out[name] = score([(w[0], w[1]) for w in ws], est)
    pws = [patch_world(rng, kinds[i % 3]) for i in range(PATCH_WORLDS)]
    out["P_pooled_patch"] = score([(w[0], w[1]) for w in pws],
                                  [pooled_share(w[2]) for w in pws])
    for name in ("B_uncond", "C_prior"):   # plants, on the patch worlds too
        fn = ARMS[name]
        est = []
        for _, _, legs in pws:
            on = sum(a for a, _ in legs) / len(legs)
            off = sum(b for _, b in legs) / len(legs)
            est.append(fn(on, off, (on + off) / 2))
        out[name + "_patch"] = score([(w[0], w[1]) for w in pws], est)
    for v in out.values():
        v["pass"] = v["I1b"] and v["I2"] and v["I3"]
    probe = [(0.003, -0.001), (-0.0005, -0.003), (0.002, 0.001), (0.0, -0.002),
             (0.001, 0.001)]
    i4 = all(abs(leg_share(a * 1e4, b * 1e4) - arm_a(a, b, None)) <= 1e-12
             and ((leg_share(a * 1e4, b * 1e4) == 0.0) == (arm_a(a, b, None) == 0.0))
             for a, b in probe)
    trio = [(30.0, -10.0), (-5.0, -20.0), (12.0, 4.0)]
    rows = [{"event": "RESOLVED", "trial_id": f"SCREEN-X-{i}",
             "instrument_bar_size": "X 1d",
             "result_summary": f"edge present: on {a} vs off {b} bps/day, dev only"}
            for i, (a, b) in enumerate(trio)]
    shipped = patch_long_leg(rows, lambda inst: "p")["p"].share
    on = sum(a for a, _ in trio) / 3
    off = sum(b for _, b in trio) / 3
    i4 = i4 and abs(shipped - arm_a(on, off, None)) <= 1e-12
    return out, i4


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--worlds", type=int, default=600)
    ap.add_argument("--out")
    # Round 5 (pre-registration e9e3cd34): the record names the
    # pre-registration it runs under, instead of a hard-coded sha.
    ap.add_argument("--prereg", required=True)
    a = ap.parse_args(argv)
    feas = feasibility()
    arms, i4 = run(a.seed, a.worlds)
    verdict = (arms["P_pooled_patch"]["pass"] and i4
               and not arms["C_prior_patch"]["I1b"]
               and not arms["B_uncond_patch"]["I3"])
    rec = {"R24": R24, "seed": a.seed, "worlds": a.worlds, "arms": arms,
           "I4_identity": i4,
           "prereg": a.prereg,
           "feasibility": feas,
           "plants": {"C_prior_fails_I1b": not arms["C_prior_patch"]["I1b"],
                      "B_uncond_fails_I3": not arms["B_uncond_patch"]["I3"]},
           "verdict": "GREEN" if verdict else "RED"}
    text = json.dumps(rec, indent=2, sort_keys=True)
    print(text)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        print("record:", write_record(text + "\n", a.out))
    return 0 if verdict else 1


if __name__ == "__main__":
    raise SystemExit(main())
