"""F176 / CL-697 part 2b, STEP 4: the three basket R legs that step 1
(7c07a50f) left to simulation, each judged through the SHIPPED function it
will run on.

~~Pre-registered 2026-11-17 (session A3) BEFORE the first run.~~ (struck
2026-11-18: be87b8c6 joined steps 3 and 4 and was changed after it by the
crash fix 4e536597; SENT BACK.) RE-PRE-REGISTERED 2026-11-18 (session A3)
after the step 3 redo c1fe8d08, in its own commit, BEFORE any run of these
bytes, on seeds 20261119 (fixed) and 20261120 (fresh), neither used before.
The crash fix is part of these bytes. The gates and decision rules below are
not changed after a result is seen (R3). A full unplanted run REFUSES without
--prereg.

THE WORLD (one generator, every study). B members (B = 2, the fx basket; B = 3,
the US basket), daily, WARM = 200 warm-up bars then N = 1500 development
bars. Member log return
    r_m,t = mu_m + d * s_m,t + SIG * (sqrt(rho) f_t + sqrt(1 - rho) e_m,t),
f and e Student-t(5) scaled to unit variance. s_m,t in {+1, -1} is each
member's own two-state Markov regime with persistence PERSIST; d = 0 is the
NULL world (no timing edge), d = D_EDGE is the EDGE world. The drifts mu_m
differ across members (MU_B), so a comparator taken from ONE member is not
the basket's.

THE RULE. A station (F12), as `station_doors` averages a grid: the exposure
decided at bar t's close is the mean over GRID of 1[close > SMA_L], held into
bar t + 1. Long/flat, in [0, 1], as `build_exposure_curve` requires.

STUDY R-2, KILL CRITERIA (shipped `kill_criteria`):
  SINGLE  each member alone through `evaluate_kill_criteria_exposure` at the
          single-instrument cost C_SINGLE: the REFERENCE, the ratified
          criteria on the object they were ratified for;
  K-a     the basket's own curve through `_result_from_curves`: the strategy
          curve is the mean of members' `build_exposure_curve` bar returns at
          C_MEMBER (N/B); the comparator is equal-weight buy-and-hold
          rebalanced each bar; KC3's episode is `_largest_flat_episode` over
          the bars where NO member is in the market, forced long for every
          member;
  K-b     every member passes alone at C_MEMBER.
  GATE (NULL world): a reading is ADMISSIBLE when its pass rate <= the
       SINGLE reference's mean pass rate + 2 se (it does not loosen the
       ratified criteria).
  ~~DECISION over every grid (rho, B)~~ (struck 2026-11-18, step 3 redo):
       the grid {0, 0.285, 0.6} x {2, 3} is now REPORTED ONLY at REPS_KC.
  DECISION, PER RULED BASKET, over its two CELLS at REPS_CELL reps (CELLS:
       US B 3 at rho 0.316 and 0.285; fx B 2 at rho -0.011 and -0.048):
       K-a if K-a is admissible at both cells; else K-b if K-b is
       admissible at both AND its EDGE pass rate >= KB_POWER_FLOOR x the
       SINGLE's EDGE rate at both; else REFUSE that basket at KC (recorded,
       never judged). REFUSE is a decision, not a red.
  PLANT --plant-kc-comparator: K-a with the comparator taken from member 0
       alone (the lowest drift): a single-instrument reading standing in.
       RED if its NULL pass rate exceeds the reference + 2 se anywhere.

STUDY R-3, PERMUTATION TIMING (stationary block bootstrap of the signal,
mean block 17 as `monte_carlo.DEFAULT_BLOCK`; p = (k + 1) / (P + 1) as
`signal_permutation`; statistic = sum over t and m of p_m,t-1 r_m,t):
  T-joint   one index draw per permutation, applied to every member;
  T-within  an independent index draw per member.
  GATE (NULL world): a reading's size at alpha 0.05 must be <= 0.05 + 2 se at
       every (rho, B). DECISION: T-joint unless T-joint fails its size gate,
       or T-within passes its size gate everywhere AND its EDGE power beats
       T-joint's by more than 2 se at every (rho, B); NEITHER if both fail.
  ~~PLANT --plant-timing-iid~~ (struck 2026-11-18, step 3 redo c1fe8d08:
       T-within was never shown bad, so it was not a fault plant).
  PLANT --plant-timing-iid: the decision forced to T-joint with block length
       1, an i.i.d. permutation, which destroys the signal's own
       autocorrelation under PERSIST 0.995. RED if its size breaches the gate
       anywhere.
  CONSTRUCTION CHECK (not evidence): at B = 1 the two readings are the same
       draw and must give identical p-values.

STUDY R-5, THE CROSS-RULE POOL (shipped `cross_rule_door.evaluate`, GATE,
alpha `KC4_SIGNIFICANCE_LEVEL`, block `KC4_BLOCK_LENGTH`):
  the candidate is the station's development returns; the own grid is each
  GRID member rule's returns; the other rules are OTHER_RULES (each at one
  screened configuration). P-basket runs every one of them as the basket.
  SINGLE is the same on member 0 alone (the reference door).
  GATE (NULL world, rho RHO_R5, B = 3 and B = 2): P-basket's PASSED rate <=
       alpha + 2 se. DECISION: P-basket if the gate holds; else NEITHER.
  PLANT --plant-pool-partial: the OTHER rules dropped from the pool while the
       look is still counted (prior_looks = len(OTHER_RULES)), so the door is
       consulted on a pool narrower than the act: White's "naive" p. RED if
       the PASSED rate breaches alpha + 2 se.
  Resamples are R5_RESAMPLES, not the shipped 10,000, for run time: stated
  as a deviation; it adds Monte Carlo noise to each p, symmetric about the
  shipped p, and the gate's 2 se carries it.

R-4 (C-pool) is carried as a CONSTRUCTION CHECK only: on every NULL rep the
pooled-capture gate's sign at k = 1 must equal the sign of the basket's net
over the span (identity; exit 2 if not).

BASIS of each figure (R1):
  B 2 and 3: ruled (c4fe9d04). rho {0, 0.285, 0.6}: 0.285 derived from data
  (R-a's measured return correlation, condition (a) results 4d7fceeb); 0 and
  0.6 chosen a priori to bracket it. N 1500: chosen a priori, inside the
  ~2,250 holdout bars of a daily cell (basket_lane docstring), for run time.
  SIG 0.015/day and MU_B: chosen a priori, equity-like. D_EDGE 0.0008 and
  PERSIST 0.995: chosen a priori so the EDGE power is mid-range. C_SINGLE
  0.0012 and C_MEMBER 0.0018 round trip: chosen a priori near R-a's measured
  all-in 18.17 bps at N/B (results 4d7fceeb), with the member dearer than the
  single (CL-765's direction). GRID {20, 50, 100, 150, 200}: chosen a priori.
  Reps: chosen a priori for se about 0.01 at a 5% rate (R-2, R-3) and 0.02
  (R-5, run time).
  ADDED 2026-11-18 (step 3 redo c1fe8d08):
    CELLS rho: US 0.316 and 0.285, derived from data (AMD LIN COST daily log
      returns, family_scope.read_closes on the live data/cache, 2016-11-17 to
      2026-11-17: full 0.316, halves 0.349 and 0.285); fx -0.011 and -0.048,
      derived from data (EURUSD and CHFZAR, data/cache/fx_candles, 2010-01-04
      to 2026-10-16: full -0.011, halves +0.013 and -0.048). A negative rho
      loads the factor +1 / -1 on the two members (B = 2 only).
    REPS_CELL 2,000: chosen a priori for se about 0.005 at a 5% rate.
    KB_POWER_FLOOR 0.5: chosen a priori; a reading passing under half the
      real edges the single reading passes is a refusal in effect.
    OTHER_RULES gains rev_5 (long when the close is below its close 5 bars
      earlier) and roc_10: chosen a priori to be UNLIKE the trend station, so
      the partial-pool plant removes rules that differ from the candidate.
    REPS_R5 300 (was 150): chosen a priori for se about 0.013 at 5%.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.strategy_testing import kill_criteria as KC  # noqa: E402
from adaptive_apex.research import cross_rule_door as XRD  # noqa: E402
from adaptive_apex.research import hansen_spa as HS  # noqa: E402
from adaptive_apex.research.monte_carlo import DEFAULT_BLOCK  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["--plant-kc-comparator: K-a against member 0's buy-and-hold; NULL pass rate > SINGLE + 2se at any grid or cell -> RED",
            "--plant-timing-iid: timing decided by T-joint at block 1 (i.i.d.); NULL size > 0.05 + 2se anywhere -> RED",
            "--plant-pool-partial: other rules dropped, look still counted; NULL PASSED rate > alpha + 2se -> RED"],
    "green": ["unplanted: a reading DECIDED for each of R-2 (per basket, K-a, K-b or REFUSE), R-3, R-5 under its pre-registered rule; exit 0"],
    "same_path": "the same worlds and seeds under every reading; the plants only re-route one reading",
    "seeds": {"fixed": [20261119], "fresh": [20261120]},
}

WARM, N = 200, 1500
SIG = 0.015
MU_B = {2: (0.0001, 0.0005), 3: (0.0001, 0.0003, 0.0005)}
D_EDGE, PERSIST = 0.0008, 0.995
RHOS = (0.0, 0.285, 0.6)
BS = (2, 3)
GRID = (20, 50, 100, 150, 200)
OTHER_RULES = ("roc_60", "breakout_100", "rev_5", "roc_10")
C_SINGLE, C_MEMBER = 0.0012, 0.0018
ALPHA = 0.05
PERMS = 500
REPS_KC, REPS_TIM, REPS_R5 = 400, 400, 300
#: R-2 DECIDES per ruled basket at its own measured (B, rho), step 3 redo
#: c1fe8d08: US AMD LIN COST 0.316 (10 y) and 0.285 (low half); fx EURUSD
#: CHFZAR -0.011 and -0.048 (adverse half). Derived from data (the note).
CELLS = {"US": (3, (0.316, 0.285)), "fx": (2, (-0.011, -0.048))}
REPS_CELL = 2000
KB_POWER_FLOOR = 0.5     # chosen a priori: K-b's EDGE pass >= half the SINGLE's
RHO_R5 = 0.285
R5_RESAMPLES = 1000
OUT = os.path.join(REPO, "artifacts", "mc_cl697_basket_r_legs.json")


# ------------------------------------------------------------------ world
def _t5(rng, shape):
    return rng.standard_t(5, size=shape) / math.sqrt(5.0 / 3.0)


def world(rng, B, rho, edge):
    T = WARM + N
    mu = np.asarray(MU_B[B])[:, None]
    f = _t5(rng, (1, T))
    e = _t5(rng, (B, T))
    # rho < 0 (the fx basket's measured -0.011): the factor loads +1 on
    # member 0 and -1 on member 1, so corr = -|rho|; defined for B = 2 only.
    # For rho >= 0 the draws and the formula are the earlier ones exactly.
    if rho < 0:
        assert B == 2, "a negative rho is defined for B = 2 only"
        load = np.array([[1.0], [-1.0]])
    else:
        load = np.ones((B, 1))
    a = abs(rho)
    r = mu + SIG * (math.sqrt(a) * load * f + math.sqrt(1.0 - a) * e)
    if edge:
        s = np.empty((B, T))
        s[:, 0] = rng.choice((-1.0, 1.0), size=B)
        flip = rng.random((B, T)) > PERSIST
        for t in range(1, T):
            s[:, t] = np.where(flip[:, t], -s[:, t - 1], s[:, t - 1])
        r = r + D_EDGE * s
    closes = 100.0 * np.exp(np.cumsum(r, axis=1))
    return r, closes


def _sma_on(closes, L):
    c = np.cumsum(np.concatenate([np.zeros((closes.shape[0], 1)), closes], axis=1), axis=1)
    sma = np.full(closes.shape, np.nan)
    sma[:, L - 1:] = (c[:, L:] - c[:, :-L]) / L
    return np.where(np.isnan(sma), 0.0, (closes > sma).astype(float))


def rule_exposure(closes, rule):
    """Exposure DECIDED at each bar's close, in [0, 1]."""
    if rule == "station":
        return np.mean([_sma_on(closes, L) for L in GRID], axis=0)
    if rule.startswith("sma_"):
        return _sma_on(closes, int(rule[4:]))
    if rule.startswith("roc_"):
        L = int(rule[4:])
        out = np.zeros(closes.shape)
        out[:, L:] = (closes[:, L:] > closes[:, :-L]).astype(float)
        return out
    if rule.startswith("rev_"):
        L = int(rule[4:])
        out = np.zeros(closes.shape)
        out[:, L:] = (closes[:, L:] < closes[:, :-L]).astype(float)
        return out
    if rule.startswith("breakout_"):
        L = int(rule[9:])
        out = np.zeros(closes.shape)
        for t in range(L, closes.shape[1]):
            out[:, t] = (closes[:, t] >= closes[:, t - L:t].max(axis=1)).astype(float)
        return out
    raise ValueError(rule)


def dev_slice(x):
    return x[..., WARM:]


# ------------------------------------------------------------------ R-2
def _member_curve(exp_m, closes_m, cost, forced=None):
    curve, n_in = KC.build_exposure_curve(list(exp_m), list(closes_m), cost,
                                          force_long_bars=forced)
    return np.asarray(curve, float), n_in


def _occupied(exp_m):
    n = len(exp_m)
    return {b for b in range(1, n) if exp_m[b - 1] > 0.0 or exp_m[b] > 0.0}


def kc_single(exp_m, closes_m, cost):
    res = KC.evaluate_kill_criteria_exposure(candidate="sim", validator_asset="sim",
                                             exposure=list(exp_m), closes=list(closes_m),
                                             cost=cost)
    return res.phase1_verdict == "PASS"


def kc_basket(exp, closes, cost, comparator_member=None):
    B = exp.shape[0]

    def basket_curve(forced=None):
        rets = []
        for m in range(B):
            c, _ = _member_curve(exp[m], closes[m], cost, forced)
            rets.append(c[1:] / c[:-1] - 1.0)
        br = np.mean(rets, axis=0)
        return [1.0] + list(np.cumprod(1.0 + br))

    occ = set().union(*[_occupied(exp[m]) for m in range(B)])
    if comparator_member is None:
        sr = closes[:, 1:] / closes[:, :-1] - 1.0
        bclose = [100.0] + list(100.0 * np.cumprod(1.0 + sr.mean(axis=0)))
    else:
        bclose = list(closes[comparator_member])
    episode = KC._largest_flat_episode(occ, bclose)
    res = KC._result_from_curves(
        candidate="sim", validator_asset="sim", strategy_curve=basket_curve(),
        n_in_market=len(occ), closes=bclose, episode=episode,
        # CRASH FIX after the pre-registration (be87b8c6), changing no gate:
        # `_result_from_curves` unpacks (curve, n_in_market) from kc3_curve, as
        # `build_exposure_curve` returns; the forced bars count as in market.
        kc3_curve=lambda forced: (basket_curve(forced), len(occ | set(forced or ()))),
        kc4_note="", kc5_note="")
    return res.phase1_verdict == "PASS"


def _r2_cell(rng, B, rho, edge, reps, plant):
    """One (B, rho, edge) cell: the pass rates of each reading and the SINGLE
    reference, with their se. Unchanged in substance from be87b8c6's loop."""
    n = {"SINGLE": 0, "K-a": 0, "K-b": 0, "K-a-planted": 0}
    single_trials = 0
    for _ in range(reps):
        _, closes = world(rng, B, rho, edge)
        exp = dev_slice(rule_exposure(closes, "station"))
        cl = dev_slice(closes)
        passes = [kc_single(exp[m], cl[m], C_MEMBER) for m in range(B)]
        n["K-b"] += all(passes)
        for m in range(B):
            n["SINGLE"] += kc_single(exp[m], cl[m], C_SINGLE)
            single_trials += 1
        n["K-a"] += kc_basket(exp, cl, C_MEMBER)
        if plant:
            n["K-a-planted"] += kc_basket(exp, cl, C_MEMBER, comparator_member=0)
    ref = n["SINGLE"] / single_trials
    ref_se = math.sqrt(max(ref * (1 - ref), 1e-12) / single_trials)
    out = {}
    for k in ("K-a", "K-b") + (("K-a-planted",) if plant else ()):
        rate = n[k] / reps
        se = math.sqrt(max(rate * (1 - rate), 1e-12) / reps)
        out[k] = {"pass_rate": rate, "se": se, "single_ref": ref, "single_ref_se": ref_se,
                  "admissible": rate <= ref + 2 * math.hypot(se, ref_se)}
    return out


def study_r2(seed, plant):
    """The bracket GRID (REPORTED ONLY, 400 reps) and the per-basket CELLS
    (DECIDE, REPS_CELL reps). Per basket, over both of its cells: K-a if K-a
    is admissible at both; else K-b if K-b is admissible at both AND its EDGE
    pass rate >= KB_POWER_FLOOR x the SINGLE reference's EDGE rate at both;
    else REFUSE (that basket is refused at KC, recorded, never judged).
    The plant is RED if K-a-planted is inadmissible at any grid or cell."""
    rows, planted_adm = [], []
    for B in BS:
        for ri, rho in enumerate(RHOS):
            for edge in (False, True):
                rng = np.random.default_rng([seed, 2, B, ri, int(edge)])
                c = _r2_cell(rng, B, rho, edge, REPS_KC, plant)
                for k, v in c.items():
                    rows.append({"set": "grid", "B": B, "rho": rho, "edge": edge, "reading": k,
                                 **v, "admissible": v["admissible"] if not edge else None})
                    if k == "K-a-planted" and not edge:
                        planted_adm.append(v["admissible"])
    decided = {}
    for bi, (basket, (B, rhos)) in enumerate(sorted(CELLS.items())):
        cell = {}
        for ri, rho in enumerate(rhos):
            for edge in (False, True):
                rng = np.random.default_rng([seed, 22, bi, ri, int(edge)])
                c = _r2_cell(rng, B, rho, edge, REPS_CELL, plant)
                cell[(rho, edge)] = c
                for k, v in c.items():
                    rows.append({"set": "cell", "basket": basket, "B": B, "rho": rho, "edge": edge,
                                 "reading": k, **v, "admissible": v["admissible"] if not edge else None})
                    if k == "K-a-planted" and not edge:
                        planted_adm.append(v["admissible"])
        ka = all(cell[(rho, False)]["K-a"]["admissible"] for rho in rhos)
        kb = all(cell[(rho, False)]["K-b"]["admissible"] for rho in rhos)
        kb_power = all(cell[(rho, True)]["K-b"]["pass_rate"]
                       >= KB_POWER_FLOOR * cell[(rho, True)]["K-b"]["single_ref"] for rho in rhos)
        decided[basket] = "K-a" if ka else ("K-b" if kb and kb_power else "REFUSE")
    red = []
    if plant and not all(planted_adm):
        red.append("R-2 plant seen: K-a against member 0's comparator loosens the criteria")
    return rows, decided, red


# ------------------------------------------------------------------ R-3
def _sb_indices(rng, shape, n, block):
    """Stationary bootstrap indices, vectorised over leading `shape`."""
    jump = rng.random(shape + (n,)) < 1.0 / block
    jump[..., 0] = True
    starts = rng.integers(0, n, size=shape + (n,))
    pos = np.arange(n)
    first = np.maximum.accumulate(np.where(jump, pos, 0), axis=-1)
    start_of = np.take_along_axis(starts, first, axis=-1)
    return (start_of + (pos - first)) % n


def timing_p(pos, ret, rng, joint, block=DEFAULT_BLOCK):
    """pos[m, t] held into bar t; ret[m, t]. Returns the one-sided p.
    `block` 1 is the --plant-timing-iid fault: an i.i.d. permutation."""
    B, n = pos.shape
    real = float((pos * ret).sum())
    if joint:
        idx = _sb_indices(rng, (PERMS,), n, block)                  # P x n
        sims = np.einsum("bpn,bn->p", pos[:, idx], ret)
    else:
        idx = _sb_indices(rng, (B, PERMS), n, block)                # B x P x n
        perm = np.take_along_axis(pos[:, None, :].repeat(PERMS, 1), idx, axis=-1)
        sims = np.einsum("bpn,bn->p", perm, ret)
    return (int((sims >= real).sum()) + 1) / (PERMS + 1)


def study_r3(seed, plant):
    rows, size_ok, power = [], {"T-joint": [], "T-within": [], "T-joint-iid": []}, {}
    construction = []
    for B in BS:
        for ri, rho in enumerate(RHOS):
            for edge in (False, True):
                rng = np.random.default_rng([seed, 3, B, ri, int(edge)])
                rej = {"T-joint": 0, "T-within": 0}
                if plant:
                    rej["T-joint-iid"] = 0
                for _ in range(REPS_TIM):
                    r, closes = world(rng, B, rho, edge)
                    exp = rule_exposure(closes, "station")
                    pos = dev_slice(exp[:, :-1])[:, :N - 1]
                    ret = dev_slice(r[:, 1:])[:, :N - 1]
                    for k in rej:
                        sub = np.random.default_rng(rng.integers(2**63))
                        rej[k] += timing_p(pos, ret, sub, k != "T-within",
                                           block=1 if k == "T-joint-iid" else DEFAULT_BLOCK) <= ALPHA
                for k, v in rej.items():
                    rate = v / REPS_TIM
                    se = math.sqrt(max(rate * (1 - rate), 1e-12) / REPS_TIM)
                    rows.append({"B": B, "rho": rho, "edge": edge, "reading": k,
                                 "reject_rate": rate, "se": se})
                    if not edge:
                        size_ok[k].append(rate <= ALPHA + 2 * se)
                    else:
                        power[(k, B, rho)] = (rate, se)
    # construction check: B = 1 joint and within are one draw
    rng = np.random.default_rng([seed, 31])
    r, closes = world(rng, 2, 0.0, False)
    pos = dev_slice(rule_exposure(closes, "station")[:1, :-1])[:, :N - 1]
    ret = dev_slice(r[:1, 1:])[:, :N - 1]
    pj = timing_p(pos, ret, np.random.default_rng(7), True)
    pw = timing_p(pos, ret, np.random.default_rng(7), False)
    construction.append({"B1_joint_p": pj, "B1_within_p": pw})
    within_better = all(
        power[("T-within", B, rho)][0] > power[("T-joint", B, rho)][0]
        + 2 * math.hypot(power[("T-within", B, rho)][1], power[("T-joint", B, rho)][1])
        for B in BS for rho in RHOS)
    if plant:
        decided = "T-joint-iid"
    elif not all(size_ok["T-joint"]):
        decided = "T-within" if all(size_ok["T-within"]) else "NEITHER"
    elif all(size_ok["T-within"]) and within_better:
        decided = "T-within"
    else:
        decided = "T-joint"
    red = []
    if decided != "NEITHER" and not all(size_ok[decided]):
        red.append(f"R-3: decided reading {decided} breaches its size gate")
    return rows, decided, red, construction, pj == pw


# ------------------------------------------------------------------ R-5
def _rets(exp, r, cost):
    """Net bar log returns of a long/flat exposure held into each bar."""
    held = exp[:, :-1]
    gross = held * r[:, 1:]
    turn = np.abs(np.diff(exp, axis=1))
    return gross - turn * cost / 2.0


def study_r5(seed, plant):
    rows, ok_all = [], []
    for B in (3, 2, 1):
        rng = np.random.default_rng([seed, 5, B])
        passed = 0
        for rep in range(REPS_R5):
            r, closes = world(rng, max(B, 2), RHO_R5, False)
            if B == 1:
                r, closes = r[:1], closes[:1]
            cost = C_SINGLE if B == 1 else C_MEMBER

            def series(rule):
                x = _rets(rule_exposure(closes, rule), r, cost)
                return list(dev_slice(x).mean(axis=0))

            cand = series("station")
            grid = {f"sma_{L}": series(f"sma_{L}") for L in GRID}
            others = {} if plant else {k: series(k) for k in OTHER_RULES}
            pool = XRD.RulePool(series=others,
                                prior_looks=len(OTHER_RULES) if plant else 0,
                                admitted=tuple(OTHER_RULES))
            v = XRD.evaluate(candidate="station", candidate_dev=cand, own_grid_dev=grid,
                             rules=pool, alpha=HS.KC4_SIGNIFICANCE_LEVEL,
                             block_length=HS.KC4_BLOCK_LENGTH, resamples=R5_RESAMPLES,
                             seed=HS.KC4_SEED + rep)
            passed += v.state == XRD.PASSED
        rate = passed / REPS_R5
        se = math.sqrt(max(rate * (1 - rate), 1e-12) / REPS_R5)
        ok = rate <= HS.KC4_SIGNIFICANCE_LEVEL + 2 * max(se, 1e-9)
        rows.append({"B": B, "rho": RHO_R5, "reading": "SINGLE" if B == 1 else "P-basket",
                     "passed_rate": rate, "se": se, "gate_ok": ok, "planted": plant})
        if B > 1:
            ok_all.append(ok)
    decided = "P-basket" if all(ok_all) else "NEITHER"
    red = [] if all(ok_all) else ["R-5: PASSED rate breaches alpha + 2se"]
    return rows, decided, red


# ------------------------------------------------------------------ R-4 check
def r4_construction(seed, reps=200):
    rng = np.random.default_rng([seed, 4])
    bad = 0
    for _ in range(reps):
        r, closes = world(rng, 3, 0.285, False)
        exp = rule_exposure(closes, "station")
        held, rr = dev_slice(exp[:, :-1]), dev_slice(r[:, 1:])
        G = (held * rr).sum(axis=1)
        Tm = np.abs(np.diff(dev_slice(exp), axis=1)).sum(axis=1) / 2.0
        net = float((G - Tm * C_MEMBER).mean())
        pooled = G.sum() / max(Tm.sum(), 1e-12)
        bad += (pooled >= C_MEMBER) != (net >= 0)
    return bad


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261119)
    ap.add_argument("--prereg", default="")
    ap.add_argument("--plant-kc-comparator", action="store_true")
    ap.add_argument("--plant-timing-iid", action="store_true")
    ap.add_argument("--plant-pool-partial", action="store_true")
    ap.add_argument("--only", choices=("r2", "r3", "r5"), default=None)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    planted = a.plant_kc_comparator or a.plant_timing_iid or a.plant_pool_partial
    if not planted and a.only is None and not a.prereg:
        print("REFUSED: a full unplanted run names its pre-registration commit with --prereg")
        return 2
    out, red, decided = {}, [], {}
    r4_bad = r4_construction(a.seed)
    if r4_bad:
        print(f"CONSTRUCTION CHECK FAILED: C-pool sign differs from net on {r4_bad} reps")
        return 2
    if a.only in (None, "r2"):
        rows, d, rr = study_r2(a.seed, a.plant_kc_comparator)
        out["R-2"], decided["R-2"] = rows, d
        red += rr
    if a.only in (None, "r3"):
        rows, d, rr, cons, same = study_r3(a.seed, a.plant_timing_iid)
        out["R-3"], decided["R-3"], out["R-3-construction"] = rows, d, cons
        red += rr
        if not same:
            print("CONSTRUCTION CHECK FAILED: B = 1 joint and within differ")
            return 2
    if a.only in (None, "r5"):
        rows, d, rr = study_r5(a.seed, a.plant_pool_partial)
        out["R-5"], decided["R-5"] = rows, d
        red += rr
    with open(os.path.abspath(__file__), "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    art = {"script_sha256": sha, "prereg": a.prereg, "seed": a.seed, "only": a.only,
           "plants": {"kc_comparator": a.plant_kc_comparator,
                      "timing_iid": a.plant_timing_iid,
                      "pool_partial": a.plant_pool_partial},
           "decided": decided, "studies": out, "red": red, "R24": R24}
    if a.artifact or not planted:
        write_record(json.dumps(art, indent=1), a.artifact or OUT)
    for k, rows in out.items():
        print(k)
        for r in rows:
            print("  " + json.dumps(r))
    print("DECIDED:", json.dumps(decided))
    undecided = [k for k, v in decided.items() if v == "NEITHER"]
    if red or undecided:
        print(("RED (plant seen): " if planted else "RED: ") + "; ".join(red + undecided))
        return 1
    print("GREEN" + (" — PLANT NOT SEEN" if planted else ""))
    return 1 if planted else 0


if __name__ == "__main__":
    sys.exit(main())
