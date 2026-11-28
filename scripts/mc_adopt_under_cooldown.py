"""MC gate for ledger addendum 763 — ADOPT UNDER A COOLDOWN, a §51 amendment
candidate raised by Hussain on 2026-10-16. Research note:
`research/R-ADOPT-UNDER-COOLDOWN.md`; its §0 is the pre-registration, and
every constant marked PRE-REGISTERED below is copied from it.

**WHAT IS UNDER TEST.** A policy for D7's first Stage-1 class (the regime
threshold `vol_quantile`, F59): when F59's own occasion fires and its bound
holds, the TEST arm adopts the proposed value; a comparison window and a
keep/revert criterion are fixed before adoption; at the window's end the
change is kept or reverted; a cooldown then holds the parameter. The
released value never moves in this gate. Promotion is a separate act and
is not simulated.

**THE QUESTIONS.**
  1. RATCHET. On worlds where the right value going forward is the old one,
     how often does the policy KEEP a change that does not move toward it?
     That is the overfitting ratchet addendum 763's premise (2) names.
  2. POWER. On worlds whose right value HAS moved by the material amount,
     how often is a move toward it kept at the FIRST decision (N = 1)?
  3. CHURN. How many adoptions happen, and what share of the operating span
     the test arm runs a value other than the one it started from.

**THIS IS VERSION 2, AND VERSION 1 IS ON THE RECORD (note §5).** Version 1
(first run 2026-10-16, `--quick`, 40 worlds a cell) was RED, and the RED
was two defects of the GATE'S OWN DESIGN, found by running it:
  (a) its window was derived for a move of 0.10 in the tail share, but the
      keep test reads the MIDPOINT of the two arms, which moves by HALF the
      move, so power at the material move read 0.225 and 0.325 against a
      predicted 0.80. The derivation was wrong, not the world;
  (b) its "unchanged" world never gave any policy an occasion (F59's
      whole-history occasion fired on 2.5-7.5% of those worlds), so even the
      naive twin could not ratchet and every RED plant read GREEN. A plant
      that cannot fire is not a plant.
Version 2 was registered BEFORE it was run, with a confirmation seed
version 1 never used (13): both candidate criteria are carried, each at
its own derived window; a STALE-EVIDENCE world is added, in which a past
volatility decline the bounded labeller has already absorbed still fires
F59's whole-history occasion. That is the realistic false adoption.

**THE WORLDS** are F59's generator (`scripts/mc_f59_regime_proposals.world`),
reproduced here only to let the drift STOP at a chosen bar, and checked to
be bar-identical to F59's when it does not stop. Labels come from the LIVE
causal labeller via F59's `hit_sequence`, at the shipped depth (FILTERED-2),
cached per quantile. The cache is exact because the labeller is causal,
and `prefix_check` checks that on every world. The occasion statistic is
read from prefix counts for speed and is checked against
`regime_proposals.coverage_test` itself at sampled looks on every world.

Run:  py -3.14 scripts/mc_adopt_under_cooldown.py --run-on YYYY-MM-DD
      py -3.14 scripts/mc_adopt_under_cooldown.py --quick --run-on ...
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import multiprocessing as mp
import pathlib
import random
import statistics
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from adaptive_apex.research import regime_proposals as RP  # noqa: E402
from adaptive_apex.research.hansen_spa import KC4_SIGNIFICANCE_LEVEL  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402

ARTIFACT = REPO / "artifacts" / "mc_adopt_under_cooldown.json"

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": [
        "naive: the formulation taken literally with nothing pre-registered: "
        "adopt on F59's raise, compare on the next quarter (63 bars), keep "
        "whichever arm sat closer to the declared share, no test, no "
        "cooldown. On STALE-EVIDENCE worlds it must keep a wrong change on "
        "at least NAIVE_RED_AT of worlds",
        "look-often: a 63-bar window and cooldown, the replication test at "
        "the FULL alpha on every decision (no spending), which is Armitage's "
        "repeated looks. Must ratchet at or above LOOK_OFTEN_RED_AT on "
        "stale-evidence worlds",
        "short-window: 63 bars WITH spending. Honest on the ratchet; must be "
        "RED on POWER, keeping a material move at the first decision on no "
        "more than SHORT_POWER_RED_AT of worlds",
        "no-cooldown: the replication candidate with the cooldown at zero. "
        "PREDICTED before the run: inside the ratchet band (spending bounds "
        "it) and RED on CHURN, with adoptions per stale-evidence world at "
        "least NOCOOL_CHURN_RED_RATIO times the candidate's. Recorded "
        "whichever way it goes",
    ],
    "green": [
        "replication: window W_REP, cooldown W_REP, keep iff the INCUMBENT's "
        "hit share on the fresh window lies on the side the proposal "
        "predicted, one-sided at the spent alpha with its own Markov "
        "inflation. Ratchet inside RATCHET_BAND on unchanged and "
        "stale-evidence worlds; power at least POWER_FLOOR at the material "
        "move, N = 1; kept changes move toward the right value",
        "midpoint: window W_MID, cooldown W_MID, keep iff the adopted arm is "
        "closer to the declared share than the incumbent, one-sided on the "
        "midpoint indicator. The same three properties",
    ],
    "same_path": (
        "every policy runs on the SAME cached labels of the SAME worlds; "
        "they differ only in the window, the cooldown and the keep rule"
    ),
    "seeds": {"fixed": [7, 11], "confirmation_v2": 13,
              "fresh": "the run day's ordinal"},
}

# ------------------------------------------------------- PRE-REGISTERED (§0)

#: The family alpha over EVERY keep decision one parameter will ever make.
#: IMPORTED: R-KILL-4's level, the one F59's occasion already uses.
ALPHA = KC4_SIGNIFICANCE_LEVEL


def spent_alpha(k: int) -> float:
    """The k-th decision on one parameter is tested at ALPHA*6/(pi^2 k^2);
    the series sums to exactly ALPHA. CHOSEN A PRIORI: no decision count is
    known in advance, so a spending rule needing one does not apply; this
    is the simplest series with a known sum (the family of Lan & DeMets
    1983, Foster & Stine 2008)."""
    return ALPHA * 6.0 / (math.pi ** 2 * k * k)


#: The parameter's PURPOSE, which an adoption does not change: the volatile
#: states name the 30% tail. F59's declared share.
DECLARED = 0.30
#: The material move, 0.30 -> 0.20 in the realised share. IMPORTED from F59
#: (research note §7), chosen there a priori, so the materiality is not
#: picked after seeing this gate.
MATERIAL_DELTA = 0.10
POWER_TARGET = 0.80
#: DERIVED FROM DATA: the median of the ten traded-loop instruments' hit
#: chain inflation, R-F59 §3.2 (live labeller, 2026-10-09).
INFLATION_MEASURED = (28.7, 21.6, 22.4, 25.7, 18.3, 22.9, 22.2, 27.6, 28.4, 29.8)
INFLATION = statistics.median(INFLATION_MEASURED)


def derived_window(effect: float, *, power: float = POWER_TARGET) -> int:
    """n = infl * d(1-d) * (z_(1-alpha_1) + z_power)^2 / effect^2: the bars
    that detect `effect` in a hit share at the FIRST decision's spent alpha.
    d(1-d) bounds the variance of either indicator the criteria read."""
    z = statistics.NormalDist().inv_cdf
    return math.ceil(INFLATION * DECLARED * (1 - DECLARED)
                     * (z(1 - spent_alpha(1)) + z(power)) ** 2 / effect ** 2)


#: REPLICATION reads the incumbent's own share, which moves by the whole
#: material move.
W_REP = derived_window(MATERIAL_DELTA)
#: MIDPOINT reads the mean of two arms of which one is already right, so it
#: moves by HALF the material move: four times the window. Version 1 used
#: W_REP here, and that was its defect (a).
W_MID = derived_window(MATERIAL_DELTA / 2.0)
#: The cooldown equals the window. CHOSEN A PRIORI, the symmetric dwell
#: rule: a decided value stands at least as long as the evidence that
#: decided it took to gather, so switching is bounded at one decision per
#: 2W (Hespanha & Morse 1999's average dwell time).
SWEEP_BARS = 21     # a month of daily bars; F59 has no live cadence (CL-195)
SHORT_BARS = 63     # a quarter: F59's own horizon for XLM-USD and XRP-USD

HISTORY_LABELLED = 1750
OPERATING_LABELLED = 2 * W_MID + 252
WORLD_BARS = 2300 + OPERATING_LABELLED + 600
#: The bar at which a STALE-EVIDENCE world's drift stops: the first look.
STALE_STOP_BAR = 2300

GRID = tuple(round(0.40 + 0.01 * i, 2) for i in range(51))
INCUMBENT = 0.70

#: drift_per_bar, CALIBRATED on seeds 101-108 on 2026-10-16 (note §0):
#: -2e-4 gives a realised share of 0.200 at q = 0.70 (the material move);
#: -4e-4 gives 0.111, the size BTC-USD shows (0.124 measured).
WORLD_KINDS = {
    "unchanged": (0.0, None),
    "stale": (-4e-4, STALE_STOP_BAR),
    "material": (-2e-4, None),
    "btc_sized": (-4e-4, None),
}

WORLDS_PER_CELL = 200
RATCHET_BAND = ALPHA + 2 * math.sqrt(ALPHA * (1 - ALPHA) / WORLDS_PER_CELL)
POWER_FLOOR = POWER_TARGET - 2 * math.sqrt(POWER_TARGET * (1 - POWER_TARGET) / WORLDS_PER_CELL)
NAIVE_RED_AT = 5 * ALPHA
LOOK_OFTEN_RED_AT = 3 * ALPHA
SHORT_POWER_RED_AT = 0.30
NOCOOL_CHURN_RED_RATIO = 1.5

POLICIES = {
    "replication": dict(window=W_REP, cooldown=W_REP, test="replication", alpha="spent"),
    "midpoint": dict(window=W_MID, cooldown=W_MID, test="midpoint", alpha="spent"),
    "no_cooldown": dict(window=W_REP, cooldown=0, test="replication", alpha="spent"),
    "short_window": dict(window=SHORT_BARS, cooldown=SHORT_BARS, test="replication", alpha="spent"),
    "look_often": dict(window=SHORT_BARS, cooldown=SHORT_BARS, test="replication", alpha="fixed"),
    "naive": dict(window=SHORT_BARS, cooldown=0, test="closer", alpha=None),
}


# ------------------------------------------------------------ the worlds

def world(seed: int, *, bars: int, drift_per_bar: float, stop_bar=None) -> list:
    """F59's generator, line for line, except that the volatility drift may
    STOP at `stop_bar`. With `stop_bar` None it is F59's world exactly:
    `same_generator_check` compares the two bar by bar."""
    import mc_f59_regime_proposals as F59
    rng = random.Random(int(seed))
    px, out, hi = 100.0, [], False
    for i in range(bars):
        if rng.random() > F59.P_STAY:
            hi = not hi
        lvl = F59.VOL_LOW * ((1.0 + drift_per_bar) ** (i if stop_bar is None else min(i, stop_bar)))
        sd = lvl * (F59.VOL_RATIO if hi else 1.0)
        px *= math.exp(rng.gauss(0.0, sd))
        out.append({"ts": (F59.START + dt.timedelta(days=i)).isoformat(), "close": px})
    return out


def same_generator_check() -> bool:
    import mc_f59_regime_proposals as F59
    return world(5, bars=1500, drift_per_bar=-2e-4) == F59.world(5, bars=1500, drift_per_bar=-2e-4)


def label_cache(series) -> dict:
    out, keys = {}, None
    for q in GRID:
        ks, h = RP.hit_sequence(series, q)
        if keys is None:
            keys = ks
        elif ks != keys:
            raise RuntimeError("labelled bars differ across quantiles")
        out[q] = h
    return out


def prefix_check(series, cache, cut: int) -> bool:
    _, h = RP.hit_sequence(series[:cut], INCUMBENT)
    return h == cache[INCUMBENT][:len(h)]


class Prefix:
    """Prefix counts of one hit sequence: hits and the four transitions, so
    F59's corrected coverage statistic is O(1) at any look. Checked against
    `coverage_test` itself on every world (`occasion_check`)."""

    def __init__(self, h):
        self.h = h
        n = len(h)
        self.s = [0] * (n + 1)
        self.t = [[0, 0, 0, 0] for _ in range(n)]
        acc = [0, 0, 0, 0]
        for i in range(n):
            self.s[i + 1] = self.s[i] + h[i]
            if i:
                acc[2 * h[i - 1] + h[i]] += 1
            self.t[i] = acc[:]

    def share(self, a, b):
        return (self.s[b] - self.s[a]) / (b - a)

    def occasion(self, t):
        """F59's corrected unconditional-coverage occasion on h[:t]."""
        if t < RP.MIN_LABELLED_BARS:
            return False, None
        n00, n01, n10, n11 = self.t[t - 1]
        if not (n00 + n01) or not (n10 + n11):
            return False, None
        rho = n11 / (n10 + n11) - n01 / (n00 + n01)
        if rho >= 1.0:
            return False, None
        infl = (1 + rho) / (1 - rho)
        x = self.s[t]
        p = x / t

        def ll(pp):
            return x * math.log(pp) + (t - x) * math.log(1 - pp)
        best = ll(p) if 0 < p < 1 else 0.0
        adj = -2.0 * (ll(DECLARED) - best) / infl
        return adj > RP.chi2_1_critical(), adj


def occasion_check(cache, prefixes) -> bool:
    h = cache[INCUMBENT]
    for t in (400, len(h) // 3, len(h) // 2, len(h) - 1):
        ref = RP.coverage_test(h[:t], DECLARED)
        sig, adj = prefixes[INCUMBENT].occasion(t)
        if bool(ref.get("significant")) != bool(sig):
            return False
        # coverage_test rounds rho to 6 places and the inflation to 4 before
        # dividing, so the two agree to about 1e-6 relative; the verdict
        # (above) must agree exactly.
        if ref.get("adjusted_lr") is not None and abs(ref["adjusted_lr"] - adj) > 1e-4 * max(1.0, abs(adj)):
            return False
    return True


def lag1(xs) -> float:
    n = len(xs)
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs)
    if v <= 0:
        return 0.0
    return sum((xs[i] - m) * (xs[i + 1] - m) for i in range(n - 1)) / v


def one_sided(xs, side_below: bool, alpha_k: float) -> bool:
    """Is the mean of `xs` below (or above) the declared share, one-sided,
    variance inflated by its own lag-1 autocorrelation? The simple
    (1+r)/(1-r) correction: the one that held size best at high persistence
    in this estate's measurements."""
    n = len(xs)
    mean = sum(xs) / n
    var = sum((x - mean) ** 2 for x in xs) / n
    if var <= 0:
        return False
    r = min(max(lag1(xs), 0.0), 0.999)
    se = math.sqrt(var * (1 + r) / (1 - r) / n)
    z = ((DECLARED - mean) if side_below else (mean - DECLARED)) / se
    return z > statistics.NormalDist().inv_cdf(1 - alpha_k)


def kept_by(policy, h_old, h_new, q_old, q_new, k):
    if policy["test"] == "closer":
        so, sn = sum(h_old) / len(h_old), sum(h_new) / len(h_new)
        return abs(sn - DECLARED) < abs(so - DECLARED)
    a = spent_alpha(k) if policy["alpha"] == "spent" else ALPHA
    # q_new < q_old means the proposal says the incumbent UNDER-covers.
    below = q_new < q_old
    if policy["test"] == "replication":
        return one_sided(h_old, below, a)
    m = [(x + y) / 2.0 for x, y in zip(h_old, h_new)]
    return one_sided(m, below, a)


# ------------------------------------------------------------ the policy

def run_policy(cache, prefixes, policy) -> dict:
    W, C = policy["window"], policy["cooldown"]
    n = len(cache[INCUMBENT])
    start, end = HISTORY_LABELLED, min(n, HISTORY_LABELLED + OPERATING_LABELLED)
    q, t = INCUMBENT, start
    adoptions = decisions = off = 0
    keeps, first, undecided = [], None, False
    while t < end:
        sig, _ = prefixes[q].occasion(t)
        rest = None
        if sig:
            rest = min(GRID, key=lambda g: (abs(prefixes[g].share(0, t) - DECLARED), g))
        if rest is None or rest < RP.MEDIAN_FLOOR or rest == q:
            t += SWEEP_BARS
            continue
        adoptions += 1
        a, b = t, t + W
        if b > end:
            off += end - a
            undecided = True
            break
        decisions += 1
        kept = kept_by(policy, cache[q][a:b], cache[rest][a:b], q, rest, decisions)
        if first is None:
            first = {"kept": kept, "q_from": q, "q_to": rest}
        if kept:
            keeps.append({"from": q, "to": rest})
            q = rest
        off += W
        t = b + C
        if q != INCUMBENT:
            off += max(0, min(end, t) - b)
    return {"adoptions": adoptions, "decisions": decisions, "keeps": keeps,
            "final_q": q, "first": first, "undecided": undecided,
            "off_share": off / max(1, end - start)}


def one_world(args):
    kind, seed = args
    drift, stop = WORLD_KINDS[kind]
    series = world(seed, bars=WORLD_BARS, drift_per_bar=drift, stop_bar=stop)
    cache = label_cache(series)
    prefixes = {g: Prefix(cache[g]) for g in GRID}
    n = len(cache[INCUMBENT])
    truth = min(GRID, key=lambda g: (abs(prefixes[g].share(n - W_REP, n) - DECLARED), g))
    return {"kind": kind, "seed": seed, "truth_q": truth,
            "prefix_ok": prefix_check(series, cache, cut=WORLD_BARS // 3),
            "occasion_ok": occasion_check(cache, prefixes),
            "share_at_incumbent": round(prefixes[INCUMBENT].share(HISTORY_LABELLED, n), 4),
            "history_share": round(prefixes[INCUMBENT].share(0, HISTORY_LABELLED), 4),
            "policies": {p: run_policy(cache, prefixes, POLICIES[p]) for p in POLICIES}}


# ------------------------------------------------------------ the summary

def toward(k, truth) -> bool:
    return abs(k["to"] - truth) < abs(k["from"] - truth)


def summarise(rows, kind):
    rs = [r for r in rows if r["kind"] == kind]
    out = {}
    for p in POLICIES:
        ps = [(r, r["policies"][p]) for r in rs]
        firsts = [x["first"] for _, x in ps if x["first"] is not None]
        all_keeps = [(r["truth_q"], k) for r, x in ps for k in x["keeps"]]
        out[p] = {
            "worlds": len(ps),
            "ratchet": round(sum(1 for r, x in ps if any(not toward(k, r["truth_q"]) for k in x["keeps"])) / len(ps), 4),
            "any_keep": round(sum(1 for _, x in ps if x["keeps"]) / len(ps), 4),
            "kept_first_toward": round(sum(1 for r, x in ps if x["first"] and x["first"]["kept"]
                                           and toward({"from": x["first"]["q_from"], "to": x["first"]["q_to"]}, r["truth_q"]))
                                       / len(ps), 4),
            "decided_any": round(len(firsts) / len(ps), 4),
            "adopted_any": round(sum(1 for _, x in ps if x["adoptions"]) / len(ps), 4),
            "adoptions_mean": round(sum(x["adoptions"] for _, x in ps) / len(ps), 3),
            "keeps_mean": round(len(all_keeps) / len(ps), 3),
            "kept_toward_truth": (round(sum(1 for tq, k in all_keeps if toward(k, tq)) / len(all_keeps), 4)
                                  if all_keeps else None),
            "off_share_mean": round(sum(x["off_share"] for _, x in ps) / len(ps), 4),
        }
    out["_world"] = {"truth_q_median": statistics.median(r["truth_q"] for r in rs),
                     "share_at_incumbent_median": statistics.median(r["share_at_incumbent"] for r in rs),
                     "history_share_median": statistics.median(r["history_share"] for r in rs),
                     "prefix_ok": all(r["prefix_ok"] for r in rs),
                     "occasion_ok": all(r["occasion_ok"] for r in rs)}
    return out


def verdicts(s):
    u, st, m = s["unchanged"], s["stale"], s["material"]
    v = {}
    for c in ("replication", "midpoint"):
        v[f"{c}_ratchet_unchanged"] = (u[c]["ratchet"] <= RATCHET_BAND, u[c]["ratchet"], f"<= {RATCHET_BAND:.4f}")
        v[f"{c}_ratchet_stale"] = (st[c]["ratchet"] <= RATCHET_BAND, st[c]["ratchet"], f"<= {RATCHET_BAND:.4f}")
        v[f"{c}_power_N1"] = (m[c]["kept_first_toward"] >= POWER_FLOOR, m[c]["kept_first_toward"], f">= {POWER_FLOOR:.4f}")
    v["naive_ratchets_stale"] = (st["naive"]["ratchet"] >= NAIVE_RED_AT, st["naive"]["ratchet"], f">= {NAIVE_RED_AT:.4f} (RED expected)")
    v["look_often_ratchets_stale"] = (st["look_often"]["ratchet"] >= LOOK_OFTEN_RED_AT, st["look_often"]["ratchet"],
                                      f">= {LOOK_OFTEN_RED_AT:.4f} (RED expected)")
    v["short_window_powerless"] = (m["short_window"]["kept_first_toward"] <= SHORT_POWER_RED_AT,
                                   m["short_window"]["kept_first_toward"], f"<= {SHORT_POWER_RED_AT} (RED expected)")
    v["no_cooldown_churns_stale"] = (st["no_cooldown"]["adoptions_mean"]
                                     >= NOCOOL_CHURN_RED_RATIO * max(st["replication"]["adoptions_mean"], 1e-9),
                                     st["no_cooldown"]["adoptions_mean"],
                                     f">= {NOCOOL_CHURN_RED_RATIO} x replication {st['replication']['adoptions_mean']} (RED predicted)")
    v["no_cooldown_ratchet_in_band_stale"] = (st["no_cooldown"]["ratchet"] <= RATCHET_BAND, st["no_cooldown"]["ratchet"],
                                              f"<= {RATCHET_BAND:.4f} (predicted)")
    v["stale_world_fires_occasion"] = (st["naive"]["adopted_any"] >= 0.5, st["naive"]["adopted_any"],
                                       ">= 0.5 (the plant must give the policies an occasion)")
    v["labeller_cache_exact"] = (all(s[k]["_world"]["prefix_ok"] and s[k]["_world"]["occasion_ok"] for k in s),
                                 None, "every world: prefix causal and occasion equal to coverage_test")
    return {k: {"holds": bool(a), "value": b, "rule": r} for k, (a, b, r) in v.items()}


def run(seed_base: int, worlds: int, procs: int):
    jobs = [(k, seed_base * 100000 + i) for k in WORLD_KINDS for i in range(worlds)]
    with mp.Pool(procs) as pool:
        rows = pool.map(one_world, jobs, chunksize=1)
    s = {k: summarise(rows, k) for k in WORLD_KINDS}
    return s, verdicts(s)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--procs", type=int, default=14)
    ap.add_argument("--run-on", required=True, help="YYYY-MM-DD; the fresh seed is its ordinal")
    args = ap.parse_args(argv)
    print(f"run-on {args.run_on}; W_REP {W_REP}, W_MID {W_MID}, alpha {ALPHA}, "
          f"first spent alpha {spent_alpha(1):.5f}, inflation {INFLATION}, world bars {WORLD_BARS}")
    if not same_generator_check():
        print("GATE RED: the local world generator is not F59's")
        return 1
    worlds = 40 if args.quick else WORLDS_PER_CELL
    seeds = {"7": 7, "11": 11, "13": 13,
             "fresh": dt.date.fromisoformat(args.run_on).toordinal()}
    out = {"gate": "mc_adopt_under_cooldown", "version": 2, "addendum": 763,
           "run_on": args.run_on, "R24": R24,
           "preregistered": {"alpha_family": ALPHA, "spending": "alpha*6/(pi^2 k^2)",
                             "declared_share": DECLARED, "material_delta": MATERIAL_DELTA,
                             "power_target": POWER_TARGET, "inflation": INFLATION,
                             "w_rep": W_REP, "w_mid": W_MID, "cooldown": "equal to the window",
                             "sweep_bars": SWEEP_BARS, "short_bars": SHORT_BARS,
                             "ratchet_band": RATCHET_BAND, "power_floor": POWER_FLOOR,
                             "world_kinds": {k: list(v) for k, v in WORLD_KINDS.items()},
                             "worlds_per_cell": worlds},
           "seeds": {}}
    green = True
    for name, sb in seeds.items():
        s, v = run(sb, worlds, args.procs)
        out["seeds"][name] = {"seed": sb, "summary": s, "verdicts": v}
        print(f"\n== seed {name} ({sb}) ==")
        for k in WORLD_KINDS:
            for p in POLICIES:
                x = s[k][p]
                print(f"  {k:9s} {p:12s} ratchet {x['ratchet']:.3f} keep1st->truth {x['kept_first_toward']:.3f} "
                      f"adopted {x['adopted_any']:.2f} adopt/w {x['adoptions_mean']:.2f} "
                      f"keeps/w {x['keeps_mean']:.2f} off {x['off_share_mean']:.3f} toward {x['kept_toward_truth']}")
            print(f"  {k:9s} world {s[k]['_world']}")
        for k, x in v.items():
            print(f"  {'HOLDS' if x['holds'] else 'FAILS':5s} {k}: {x['value']} {x['rule']}")
            green = green and x["holds"]
    a, b = run(3, 4, args.procs), run(3, 4, args.procs)
    out["deterministic"] = json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    green = green and out["deterministic"]
    out["verdict"] = "GREEN" if green else "RED"
    print(f"\ndeterministic {out['deterministic']}\nGATE {out['verdict']}")
    if not args.quick:
        # through the record guard (F66): an existing record that says
        # something else is LEFT, and this run goes to scratch
        held = gate_report.write_record(json.dumps(out, indent=1, sort_keys=True), ARTIFACT)
        print(f"record {held}")
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
