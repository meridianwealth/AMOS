"""F07-HUNT-ALLOCATOR-LEARNER — the gate for CL-82, CL-53, R-CL48-1 and CL-24.

Research note: research/R-F07-hunt-allocator-learner.md. Every invariant was
written before the first run; a plant is the fault as it stood at HEAD (or a
known failure mode the literature names), and must turn its invariant RED.

  I1  CL-82: no fold of a vendor-keyed ledger yields an arm outside BARS_PER_DAY.
  I2  CL-82 / R-A "cost is cells scored": an arm whose data is refused 70% of
      the time, with the SAME true pass rate as a fully available arm, leaves
      focus no more often than the available arm (sleeping bandits, A).
  I3  CL-53 + R-F07-1: under a budget that measures the loop's own spend, the
      applied split moves the 60-sweep spend by under 1%, KK reaches its 50%
      whenever its supply allows and KU never exceeds 50%.
  I4  R-CL48-1: the port's decision (APPLY / not) equals the ruled gate's
      option C phase by phase on 400 simulated 8-phase histories.
  I5  R-CL48-1's switchback: on equal-rate worlds WORKS is read in at most
      0.0555 of windows (the gate's own bound) and assignment is exactly half.
  I6  CL-24: on worlds where every family has the same rate, the prequential
      reading ADOPTS the pooled family prior in at most 5% of worlds; on a
      world where one family is 4x, its adoption rate is REPORTED (power).

Run:  py -3.14 scripts/mc_f07_hunt_allocator.py [--plant NAME] [--seed N]
Exit 0 GREEN, 1 RED.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import hunt_allocation as ha          # noqa: E402
from adaptive_apex.research import spawn_priors as sp             # noqa: E402
from adaptive_apex.research import tier_budget as tb              # noqa: E402

R24 = {
    "red": ["--plant split_once: HEAD's arm parse (vendor suffix kept) -> I1 RED",
            "--plant count_refusals: HEAD's fold (every row a look) -> I2 RED",
            "--plant hold_reserve: the UU share held unspent -> I3 RED",
            "--plant no_test: the exact test removed (apply at materiality) -> I4 RED",
            "--plant no_bound: switchback read on its point estimate -> I5 RED",
            "--plant hindsight: the family prior fitted on every row, future included -> I6 RED"],
    "green": ["I1-I6 on the shipped modules, healthy"],
    "same_path": ("each plant swaps ONE function on the path the healthy run "
                  "uses (the fold, the admission rule, the decision, the reading)"),
    "seeds": {"fixed": [20261016, 7], "fresh": "the run day"},
}

TIERS = tb.TIERS
OUT = REPO / "artifacts" / "mc_f07_hunt_allocator"


def _mc_cl48():
    spec = importlib.util.spec_from_file_location(
        "mc_cl48_tier_rerule", REPO / "scripts" / "mc_cl48_tier_rerule.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _head_arm(cell):
    """HEAD's arm parse, verbatim (the CL-82 defect)."""
    if not cell:
        return None
    parts = cell.split("|")
    head, iv = parts[0], "1d"
    if "@" in head:
        head, iv = head.split("@", 1)
    for p in parts[1:]:
        if p.startswith("@"):
            iv = p[1:]
    return ha.arm_of(head, iv)


def _head_fold(rows):
    out = {}
    for r in rows:
        arm = _head_arm(str(r.get("cell", "")))
        if arm is None:
            continue
        d = out.setdefault(arm, {"looks": 0, "finds": 0})
        d["looks"] += 1
        d["finds"] += int("FINAL PASS" in str(r.get("outcome", "")))
    return out


# ---------------------------------------------------------------- I1

def i1(rng, plant):
    syms = ["XAUUSD.FOREX", "BTC-USD.CC", "AMD.US"]
    rows = []
    for _ in range(2000):
        s = syms[rng.integers(3)]
        iv = ["1d", "8h", "4h", "1h", "15m"][rng.integers(5)]
        vendor = ["eodhd", "binance"][rng.integers(2)]
        if rng.random() < 0.5:
            rows.append({"cell": f"{s}@{iv}@{vendor}", "outcome": "gate: stale"})
        else:
            suffix = "" if iv == "1d" else f"|@{iv}"
            rows.append({"cell": f"{s}|trend{suffix}|2026-10-01", "outcome": "toll gate: x"})
    fold = _head_fold(rows) if plant == "split_once" else ha.fold_arms(rows)
    bad = [a for a in fold if a.split("@", 1)[1] not in ha.BARS_PER_DAY]
    return {"phantom_arms": len(bad), "ok": not bad}


# ---------------------------------------------------------------- I2

def i2(rng, plant, worlds=300):
    """Two equity arms at the same true rate; arm B's data refused 70%."""
    p, n_try = 2e-3, 6000
    leave = {"A": 0, "B": 0}
    for _ in range(worlds):
        rows = []
        for arm_iv, avail in (("1d", 1.0), ("8h", 0.3)):
            for _k in range(n_try):
                if rng.random() > avail:
                    rows.append({"cell": f"X.US@{arm_iv}@eodhd", "outcome": "no data"})
                    continue
                suffix = "" if arm_iv == "1d" else f"|@{arm_iv}"
                out = "judged: FINAL PASS" if rng.random() < p else "toll gate: x"
                rows.append({"cell": f"X.US|trend{suffix}|2026-10-01", "outcome": out})
        if plant == "count_refusals":
            fold = {}
            for r in rows:
                a = _head_arm(str(r["cell"]))
                a = a.split("@")[0] + "@" + a.split("@")[1]       # merge, keep every row a look
                d = fold.setdefault(a, {"looks": 0, "finds": 0})
                d["looks"] += 1
                d["finds"] += int("FINAL PASS" in r["outcome"])
        else:
            fold = ha.fold_arms(rows)
        tl = sum(v["looks"] for v in fold.values())
        pool = sum(v["finds"] for v in fold.values()) / tl if tl else 0.0
        foc, _sh, _n = ha.focus_and_shadow(fold, pool, tick_ordinal=0)
        leave["A"] += "equity@1d" not in foc
        leave["B"] += "equity@8h" not in foc
    ra, rb = leave["A"] / worlds, leave["B"] / worlds
    return {"leave_rate_available": ra, "leave_rate_refused_arm": rb,
            "ok": rb <= ra + 0.08}


# ---------------------------------------------------------------- I3

def _spend_sweep(cap, supply, policy):
    st = ha.new_tier_state()
    caps = ha.tier_caps(cap, tb.opening_split())
    ran = {t: 0 for t in TIERS}
    for t in supply:
        if sum(ran.values()) >= cap:
            break
        if policy == "none":
            ok = True
        elif policy == "hold":
            ok, _ = ha.tier_admit(st, "a", t, caps, uu_lane=True)
        else:
            ok, _ = ha.tier_admit(st, "a", t, caps, uu_lane=ha.UU_LANE_IN_LOOP)
        if ok:
            ran[t] += 1
    return ran


def i3(rng, plant, sweeps=60, window=14):
    supply = (["known_known"] * 5 + ["known_unknown"] * 12) * 200
    out = {}
    for policy in ("none", "shipped"):
        pol = "hold" if (policy == "shipped" and plant == "hold_reserve") else policy
        budget, hist, kk_ok, ku_ok = 200.0, [], True, True
        for _ in range(sweeps):
            ran = _spend_sweep(int(round(budget)), supply, pol)
            spent = sum(ran.values())
            hist.append(spent)
            budget = float(np.mean(hist[-window:]))      # the circular estimator, in miniature
            if pol != "none" and spent:
                kk_ok &= ran["known_known"] >= min(
                    ha.tier_caps(spent, tb.opening_split())["known_known"], 5 * 200) - 1
                ku_ok &= ran["known_unknown"] <= 0.5 * spent + 1
        out[policy] = {"final_budget": budget, "spend": sum(hist),
                       "kk_ok": kk_ok, "ku_ok": ku_ok}
    ratio = out["shipped"]["spend"] / out["none"]["spend"]
    return {"spend_ratio": ratio, **{f"{k}_final_budget": v["final_budget"]
                                     for k, v in out.items()},
            "ok": abs(ratio - 1.0) < 0.01 and out["shipped"]["kk_ok"]
            and out["shipped"]["ku_ok"]}


# ---------------------------------------------------------------- I4

def i4(rng, plant, worlds=400):
    mc = _mc_cl48()
    base = mc.BASE
    disagree = 0
    floor = mc.FLOOR
    for w in range(worlds):
        mult = np.array([[1, 1, 1], [3, 1, 1], [1, 1, 4], [1, 1, 0.2]][w % 4], float)
        rates = mult * base * 20
        split, n, k = mc.PRIOR.copy(), np.zeros(3, int), np.zeros(3, int)
        last_change, hist = -10, []
        for ph in range(1, mc.HORIZON + 1):
            tries = np.rint(split * 5000).astype(int)
            k += rng.binomial(tries, rates)
            n += tries
            # the ruled gate's option C
            fire = False
            if ph - last_change > mc.COOLDOWN:
                prop = mc.proposal(n, k, floor)
                if prop is not None and mc.material(k, n, mc.MATERIALITY):
                    fire = mc.homogeneity_p(tuple(int(x) for x in k),
                                            tuple(int(x) for x in n)) < mc.LOOK_ALPHA
            # the port
            d = tb.decide(spawned=dict(zip(TIERS, n.tolist())),
                          survived=dict(zip(TIERS, k.tolist())),
                          phase=f"P{ph:02d}", history=hist)
            port_fire = d["action"] == "APPLY"
            if plant == "no_test" and d["action"] == "HOLD" and d.get("ratio") \
                    and d["ratio"] >= tb.MATERIALITY and "cooldown" not in d["reason"]:
                port_fire = True
            disagree += int(fire != port_fire)
            if fire:
                split = mc.proposal(n, k, floor)
                last_change = ph
            if port_fire:
                d = dict(d, action="APPLY", split=dict(zip(TIERS, split.tolist())))
            hist.append(d)
    return {"phase_disagreements": disagree, "ok": disagree == 0}


# ---------------------------------------------------------------- I5

def i5(rng, plant, windows=2000, pace=860):
    works = 0
    for _ in range(windows):
        n = pace // 2
        ka, kb = rng.binomial(n, 23 / 11062), rng.binomial(n, 23 / 11062)
        r = tb.assess(applied={"tries": n, "survived": int(ka)},
                      baseline={"tries": n, "survived": int(kb)},
                      z=0.0 if plant == "no_bound" else tb.SWITCHBACK_Z)
        works += r["reading"] == "WORKS"
    seed = int(rng.integers(1 << 30))
    arms = [tb.switchback_baseline(seed=seed, phase="2026-Q4", sweep=i)
            for i in range(400)]
    rate = works / windows
    return {"false_works": rate, "baseline_share": sum(arms) / len(arms),
            "ok": rate <= 0.0555 and sum(arms) == 200}


# ---------------------------------------------------------------- I6

def _family_world(rng, mult, n_rows=60000):
    fams = ["trend", "value", "breakout", "faber_sma", "macd", "vcp"]
    base = 4e-3
    rows = []
    for i in range(n_rows):
        f = fams[i % len(fams)]
        p = base * (mult if f == "faber_sma" else 1.0)
        out = "judged: FINAL PASS" if rng.random() < p else "toll gate: x"
        rows.append({"cell": f"S{i}.US|{f}|2026-10-01", "outcome": out})
    return rows


def _hindsight_reading(rows, reg):
    """The leak: every later cell scored by a prior fitted on ALL rows."""
    full = sp.pooled_family_prior(rows)["priors"]
    scored = {}
    for i, r in enumerate(rows):
        if i < reg:
            continue
        arm, f = "equity@1d", r["cell"].split("|")[1]
        scored.setdefault(arm, []).append((full[arm][f], "FINAL PASS" in r["outcome"]))
    auc, npos, nneg = sp._within_arm_auc(scored)
    if npos < sp.FAMILY_PRIOR_WINDOW:
        return {"acts": False}
    q1, q2 = auc / (2 - auc), 2 * auc * auc / (1 + auc)
    se = ((auc * (1 - auc) + (npos - 1) * (q1 - auc * auc)
           + (nneg - 1) * (q2 - auc * auc)) / (npos * nneg)) ** 0.5
    return {"acts": auc - sp.FAMILY_PRIOR_Z * se > 0.5}


def i6(rng, plant, worlds=120):
    adopt_null = adopt_4x = 0
    for _ in range(worlds):
        for mult, key in ((1.0, "null"), (4.0, "4x")):
            rows = _family_world(rng, mult)
            reg = len(rows) // 3
            r = (_hindsight_reading(rows, reg) if plant == "hindsight"
                 else sp.family_prior_reading(rows, registered_after_row=reg))
            if key == "null":
                adopt_null += r["acts"]
            else:
                adopt_4x += r["acts"]
    fa = adopt_null / worlds
    return {"false_adopt_null": fa, "adopt_power_4x": adopt_4x / worlds,
            "ok": fa <= 0.05}


INVARIANTS = {"I1": i1, "I2": i2, "I3": i3, "I4": i4, "I5": i5, "I6": i6}
PLANT_TARGET = {"split_once": "I1", "count_refusals": "I2", "hold_reserve": "I3",
                "no_test": "I4", "no_bound": "I5", "hindsight": "I6"}


def run(seed, plant=None):
    res = {}
    for name, fn in INVARIANTS.items():
        rng = np.random.default_rng([seed, int(name[1:])])
        res[name] = fn(rng, plant)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--plant", choices=sorted(PLANT_TARGET))
    ap.add_argument("--seed", type=int)
    ap.add_argument("--all", action="store_true",
                    help="fixed seeds, the fresh seed, and every plant")
    a = ap.parse_args(argv)
    if not a.all:
        seed = a.seed if a.seed is not None else R24["seeds"]["fixed"][0]
        res = run(seed, a.plant)
        print(json.dumps(res, indent=1, default=float))
        return 0 if all(v["ok"] for v in res.values()) else 1
    fresh = int(_dt.date.today().strftime("%Y%m%d"))
    report = {"seeds": {}, "plants": {}}
    green = True
    for s in R24["seeds"]["fixed"] + [fresh]:
        res = run(s)
        report["seeds"][str(s)] = res
        green &= all(v["ok"] for v in res.values())
    for pl, inv in PLANT_TARGET.items():
        res = run(R24["seeds"]["fixed"][0], pl)
        report["plants"][pl] = {"target": inv, "target_red": not res[inv]["ok"],
                                "result": res[inv]}
        green &= not res[inv]["ok"]
    report["verdict"] = "GREEN" if green else "RED"
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(report, indent=1, default=float, sort_keys=True),
                             OUT / f"run_{fresh}.json")
    print(json.dumps({"verdict": report["verdict"],
                      "plants": {k: v["target_red"] for k, v in report["plants"].items()}},
                     indent=1))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
