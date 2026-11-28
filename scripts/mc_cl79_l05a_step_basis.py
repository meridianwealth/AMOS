"""CL-79 / ruling L05.a — the +-1-step basis for the KC1/KC2 difference-scale
arms, scored against an ORACLE that re-runs the shipped rule at a moved gate.

PRE-REGISTERED in `research/R-CL79-L05a-step-basis-four-step.md` "Step 4"
(commit 7dc858f4) before this file was written. Nothing here changes a gate,
a threshold, a step or a verdict; it is research.

THE ORACLE. For each world (strategy leg s, comparator leg b) the SHIPPED
`kill_criteria.kc1_comparison` / `kc2_comparison` are re-run with the ruled
gate (`KC1_GATE`, `KC2_FLOOR`) moved one `DOOR_STEP` (0.05) each way at the
module attribute, restored in a finally block. Its verdicts are the truth for
"looser" (the lower bar) and "tighter".

THE ARMS each predict looser/tighter from the shipped record (`as_record()`
plus the verdict), never from the legs:
  A    no prediction off the door's step scale
  B-s  a declared gate-free branch: looser = tighter = the stored verdict;
       ratio-arm records stepped as `l_emitter.door_replay` does
  C    difference arm: threshold -+ 0.05*|threshold|
  C'   difference arm: bar (gate -+ 0.05)*threshold, sign-blind
  D    difference arm: threshold -+ 0.05

Usage:
  py -3.14 scripts/mc_cl79_l05a_step_basis.py                 # green twin
  py -3.14 scripts/mc_cl79_l05a_step_basis.py --plant-margin  # one plant
  py -3.14 scripts/mc_cl79_l05a_step_basis.py --all [--seed N] [--write]
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.research.robustness_gate import apply_comparison  # noqa: E402
from adaptive_apex.strategy_testing import kill_criteria as kc       # noqa: E402

R24 = {
    "red": [
        "--plant-margin: KC1's sign-crossed arm made to read the gate (bar "
        "b + (KC1_GATE - 1)*|b|) at the module attribute; the declaration "
        "guard (the oracle moves a verdict on a declared gate-free branch) "
        "reads RED and B-s shows disagreements.",
        "--plant-fold-all: B-s's gate-free set widened to every non-ratio "
        "record, with 100 return_floor worlds forced through a patched "
        "kc2_comparison; B-s disagrees on them.",
        "--plant-sign-blind: B-s's stepping replaced by C-prime's arithmetic "
        "on every record; B-s disagrees.",
    ],
    "green": ["the same worlds, the same seed, no flag: B-s 0 disagreements and "
              "100% difference-arm coverage on both doors; the guard GREEN."],
    "same_path": ("the oracle and the records both come from the shipped "
                  "`kill_criteria.kc1_comparison` / `kc2_comparison`; a plant "
                  "swaps a function or a set at the module attribute or in the "
                  "scorer and restores it in a finally block, so plant and twin "
                  "consume one world stream from one seed."),
    "seeds": {"fixed": [20261119], "fresh": "--seed"},
}

SEED = 20261119
N = 20_000
STEP = 0.05                                   # l_emitter.DOOR_STEP, both KC doors
DOORS = {
    "kc1_risk_gate": ("KC1_GATE", "kc1_comparison"),
    "kc2_return_floor": ("KC2_FLOOR", "kc2_comparison"),
}
#: B-s's declared gate-free branches (the step-3 proposal).
GATE_FREE = {"kc1_risk_gate": {kc.BRANCH_SIGN_CROSSED},
             "kc2_return_floor": {kc.BRANCH_SIGN_CROSSED}}
NEAR_QUOTA, SIGN_SHARE = 1_000, 0.25


@contextlib.contextmanager
def attr(obj, name, value):
    old = getattr(obj, name)
    setattr(obj, name, value)
    try:
        yield
    finally:
        setattr(obj, name, old)


def worlds(door, rng, n):
    """(s, b) legs. ~40% sign-crossed (half of them within 5% of b, some with
    both legs negative), the rest on the ratio arm, a third within one step of
    the gate."""
    g = 1.0 if door == "kc1_risk_gate" else 0.5
    out = []
    for i in range(n):
        u = rng.random()
        if u < 0.40:
            b = -rng.uniform(0.01, 2.0)
            if rng.random() < 0.5:
                s = b + abs(b) * rng.uniform(-0.05, 0.05)
            elif rng.random() < 0.3 and door == "kc2_return_floor":
                s = rng.uniform(-0.06, 0.06)             # near KC2's 0 bar
            else:
                s = rng.uniform(-3.0, 3.0)
        else:
            b = rng.uniform(0.01, 2.0)
            if rng.random() < 0.33:
                s = b * (g + rng.uniform(-0.1, 0.1))
            else:
                s = rng.uniform(-3.0, 4.0)
        out.append((s, b))
    return out


def shipped(door):
    return getattr(kc, DOORS[door][1])


def oracle(door, s, b, delta):
    gname = DOORS[door][0]
    with attr(kc, gname, getattr(kc, gname) + delta):
        return shipped(door)(s, b).passed


def predict(arm, door, rec, passed, gate_free, sign_blind_all=False):
    """(looser, tighter) or None for no prediction."""
    br, v, t, cmp = rec["branch"], rec["value"], rec["threshold"], rec["comparison"]
    if cmp is None or v is None or t is None:
        return None
    g = 1.0 if door == "kc1_risk_gate" else 0.5
    if sign_blind_all:          # PLANT: C-prime's arithmetic on every record
        return (apply_comparison(cmp, v, (g - STEP) * t),
                apply_comparison(cmp, v, (g + STEP) * t))
    if rec["scale"] == "ratio":
        return (apply_comparison(cmp, v, t - STEP), apply_comparison(cmp, v, t + STEP))
    if arm == "A":
        return None
    if arm == "B-s":
        return (passed, passed) if br in gate_free else None
    if arm == "C":
        return (apply_comparison(cmp, v, t - STEP * abs(t)),
                apply_comparison(cmp, v, t + STEP * abs(t)))
    if arm == "Cp":
        return (apply_comparison(cmp, v, (g - STEP) * t),
                apply_comparison(cmp, v, (g + STEP) * t))
    if arm == "D":
        return (apply_comparison(cmp, v, t - STEP), apply_comparison(cmp, v, t + STEP))
    raise ValueError(arm)


def _margin_kc1(strategy_rmdd, bh_rmdd):
    """PLANT: the sign-crossed arm reads the gate."""
    if strategy_rmdd is not None and bh_rmdd is not None and bh_rmdd <= 0:
        bar = bh_rmdd + (kc.KC1_GATE - 1.0) * abs(bh_rmdd)
        return kc._decided(kc.BRANCH_SIGN_CROSSED, strategy_rmdd, bar, ">",
                           "return_over_maxdd", "planted margin")
    return _SHIPPED_KC1(strategy_rmdd, bh_rmdd)


_SHIPPED_KC1 = kc.kc1_comparison
_SHIPPED_KC2 = kc.kc2_comparison
_FORCED = set()


def _forced_kc2(strategy_total, bh_total):
    """PLANT: forced return_floor records for the marked worlds."""
    if (strategy_total, bh_total) in _FORCED:
        return kc._decided(kc.BRANCH_RETURN_FLOOR, strategy_total,
                           kc.KC2_FLOOR * bh_total, ">=", "return", "forced")
    return _SHIPPED_KC2(strategy_total, bh_total)


def run(seed, plant=None):
    rng = random.Random(seed)
    arms = ("A", "B-s", "C", "Cp", "D")
    res = {"seed": seed, "plant": plant, "doors": {}}
    stack = contextlib.ExitStack()
    with stack:
        if plant == "margin":
            stack.enter_context(attr(kc, "kc1_comparison", _margin_kc1))
        if plant == "fold-all":
            stack.enter_context(attr(kc, "kc2_comparison", _forced_kc2))
        for door in DOORS:
            ws = worlds(door, rng, N)
            gate_free = set(GATE_FREE[door])
            if plant == "fold-all":
                gate_free = {kc.BRANCH_SIGN_CROSSED, kc.BRANCH_RETURN_FLOOR}
                if door == "kc2_return_floor":
                    _FORCED.clear()
                    for s, b in ws:
                        if b > 0 and len(_FORCED) < 100:
                            _FORCED.add((s, b))
            d = {"worlds": len(ws), "sign_crossed": 0, "near_sign": 0,
                 "diff_records": 0, "guard_moves": 0,
                 "arms": {a: {"covered": 0, "disagree": 0, "diff_covered": 0}
                          for a in arms}}
            for s, b in ws:
                dc = shipped(door)(s, b)
                rec = dc.as_record()
                if dc.branch == kc.BRANCH_SIGN_CROSSED:
                    d["sign_crossed"] += 1
                    d["near_sign"] += abs(s - b) <= 0.05 * abs(b)
                truth = (oracle(door, s, b, -STEP), oracle(door, s, b, +STEP))
                is_diff = rec["scale"] != "ratio" and rec["comparison"] is not None
                d["diff_records"] += is_diff
                if dc.branch in GATE_FREE[door] and truth != (dc.passed, dc.passed):
                    d["guard_moves"] += 1
                for a in arms:
                    p = predict(a, door, rec, dc.passed, gate_free,
                                sign_blind_all=(plant == "sign-blind" and a == "B-s"))
                    if p is None:
                        continue
                    A = d["arms"][a]
                    A["covered"] += 1
                    A["diff_covered"] += is_diff
                    A["disagree"] += p != truth
            for a in arms:
                A = d["arms"][a]
                A["diff_coverage"] = (A["diff_covered"] / d["diff_records"]
                                      if d["diff_records"] else None)
            d["void"] = (d["sign_crossed"] < SIGN_SHARE * d["worlds"]
                         or d["near_sign"] < NEAR_QUOTA)
            res["doors"][door] = d
    D = res["doors"].values()
    void = any(d["void"] for d in D)
    bs_ok = all(d["arms"]["B-s"]["disagree"] == 0
                and d["arms"]["B-s"]["diff_coverage"] == 1.0 for d in D)
    guard_ok = all(d["guard_moves"] == 0 for d in D)
    res["void"] = void
    res["bs_pass"] = bs_ok
    res["guard_green"] = guard_ok
    res["others_fail"] = {a: any(d["arms"][a]["disagree"] > 0 or
                                 (d["arms"][a]["diff_coverage"] or 0) < 1.0
                                 for d in D) for a in ("A", "C", "Cp", "D")}
    res["green"] = (not void) and bs_ok and guard_ok
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    for p in ("margin", "fold-all", "sign-blind"):
        ap.add_argument(f"--plant-{p}", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    plants = [p for p in ("margin", "fold-all", "sign-blind")
              if getattr(a, "plant_" + p.replace("-", "_"))]
    runs = []
    if a.all:
        runs = [run(a.seed)] + [run(a.seed, p) for p in ("margin", "fold-all", "sign-blind")]
    elif plants:
        runs = [run(a.seed, p) for p in plants]
    else:
        runs = [run(a.seed)]
    ok = True
    for r in runs:
        tag = r["plant"] or "twin"
        print(f"{tag}: void={r['void']} B-s pass={r['bs_pass']} guard green="
              f"{r['guard_green']} GREEN={r['green']} others_fail={r['others_fail']}")
        for door, d in r["doors"].items():
            print(f"  {door}: worlds {d['worlds']} sign {d['sign_crossed']} near "
                  f"{d['near_sign']} diff {d['diff_records']} guard_moves "
                  f"{d['guard_moves']} " + " ".join(
                      f"{k}:cov{(v['diff_coverage'] or 0):.2f}/dis{v['disagree']}"
                      for k, v in d["arms"].items()))
        ok &= r["green"] if r["plant"] is None else not r["green"]
    verdict = "PASS" if ok else "FAIL"
    print("VERDICT", verdict)
    if a.write:
        from datetime import date  # artifact name only, never a decision input
        suffix = "" if a.seed == SEED else f"_seed{a.seed}"
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "artifacts", f"mc_cl79_l05a_step_basis_{date.today().isoformat()}{suffix}.json")
        from adaptive_apex.governance.gate_report import write_record
        held = write_record(json.dumps({"R24": R24, "runs": runs,
                                        "verdict": verdict}, indent=1), path)
        print("wrote", held)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
