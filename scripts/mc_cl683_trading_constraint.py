"""MONTE CARLO gate for the trading constraint and the floor (F168 / CL-683, R-CL683-1).

    py -3.14 scripts/mc_cl683_trading_constraint.py              # seeds 7, 11 and 683
    py -3.14 scripts/mc_cl683_trading_constraint.py --seed N     # plus a fresh seed

Two policies move, and each is simulated on the SHIPPED path
(`governance/trading_constraint` and `governance/dispatcher.pick_next`):

  A. THE FALLING RULE. A stage count is Poisson around a FLAT rate (lambda 2, 4, 6,
     10: the measured weekly timing-trade counts sit at 2-6) for 26 weeks. Every
     week a rule that names a constraint on that flat series is a FALSE alarm.
     Compared: week-on-week (A5's draft), non-strict four-week, and the SHIPPED strict
     four-week rule. Also reported, not gated: how often each catches a TRUE decline
     (the rate halving over four weeks). A stage that stops is caught by "zero"
     whatever the falling rule does.
  B. THE ORDER. 120 hands from a board whose clusters are pipeline with the measured
     probability (97 of 182 owner-derived, 2026-11-16), a random ready set of 4 each
     hand, and a constraint stage held fixed. SHIPPED: `pick_next` with
     `order_for`'s reading recomputed after every hand. Plants: no trading order
     (the present order), and a TAG-chosen class (the builder labels the cluster;
     modelled as a label that says "pipeline" with probability 0.9 whatever the
     paths say, the Goodhart route the derived class is built against).

DECISION RULE (pre-registered, every seed):
  A. the shipped rule's false-alarm rate on flat noise is <= FALSE_MAX at every
     lambda, AND below week-on-week's at every lambda;
  B. the shipped order hands a constraint cluster whenever one is ready (100%), and
     its pipeline share over the run is >= FLOOR wherever the ready sets allowed it;
     the no-order plant's share is below FLOOR; the tag plant counts the share by
     label, and its TRUE (path-derived) share is below FLOOR (RED).
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import dispatcher as D  # noqa: E402
from adaptive_apex.governance import trading_constraint as TC  # noqa: E402

ARTIFACT = REPO / "artifacts" / "mc_cl683_trading_constraint.json"
SEEDS = (7, 11, 683)
LAMBDAS = (2, 4, 6, 10)
WEEKS = 26
SERIES = 400
#: Chosen a priori: at most one false constraint in ten weekly reads on flat noise.
#: Week-on-week sits near 40% by construction (any fall), which is the failure
#: amos-assistant's change was made against.
FALSE_MAX = 0.10
HANDS = 120
READY = 4
BOARD = 40
#: Measured 2026-11-16 on tools/fold_clusters.py: 97 of 182 clusters pipeline by owner path.
P_PIPELINE = 97 / 182
#: The tag plant's label: "pipeline" with this probability whatever the paths say. Chosen a priori.
TAG_SAYS_PIPELINE = 0.9

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": [
        "week-on-week: any fall names a constraint; on flat Poisson noise it fires on about 40% of weeks",
        "no-order: pick_next without the trading order; the pipeline share stays at the board's own mix",
        "tag-chosen: the class is a builder's label; the labelled share meets the floor while the true "
        "(path-derived) share does not (Goodhart; Kerr 1975)",
    ],
    "green": "strict four-week falling; constraint clusters first; floor 60% on the derived class",
    "decision": "adopt iff A: shipped false alarms <= FALSE_MAX and below week-on-week at every lambda; "
                "B: constraint handed whenever ready, shipped true share >= FLOOR, both plants below FLOOR",
}


def _poisson(rng, lam):
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


def week_on_week(series):
    return len(series) >= 2 and series[-1] < series[-2]


def nonstrict4(series):
    t = series[-4:]
    return len(t) == 4 and all(b <= a for a, b in zip(t, t[1:])) and t[-1] < t[0]


RULES = {"week-on-week": week_on_week, "non-strict-4": nonstrict4, "shipped": TC.falling}


def part_a(rng):
    out = {}
    for lam in LAMBDAS:
        false = {k: 0 for k in RULES}
        caught = {k: 0 for k in RULES}
        reads = 0
        for _ in range(SERIES):
            s = [_poisson(rng, lam) for _ in range(WEEKS)]
            for w in range(4, WEEKS + 1):
                reads += 1
                for k, f in RULES.items():
                    false[k] += bool(s[w - 1] and f(s[:w]))     # a zero is the zero rule's, not falling's
            d = [_poisson(rng, lam * 0.5 ** (i / 3)) for i in range(4)]
            for k, f in RULES.items():
                caught[k] += bool(f(d))
        out[lam] = {"false": {k: v / reads for k, v in false.items()},
                    "caught_true_decline": {k: v / SERIES for k, v in caught.items()}}
    return out


def _board(rng):
    files = {}
    for i in range(BOARD):
        if rng.random() < P_PIPELINE:
            files[f"P{i}"] = [rng.choice(["adaptive_apex/research/a.py", "adaptive_apex/testing/b.py",
                                          "adaptive_apex/execution/c.py"])]
        else:
            files[f"E{i}"] = ["adaptive_apex/governance/g.py"]
    return files


def part_b(rng, mode):
    files = _board(rng)
    keys = list(files)
    record = [{"week": "2026-W47", "recorded_on": "2026-11-23", "created_timing": 1, "timing_legs": 9,
               "trades_timing": 0, "early_lower95_positive": 1, "early_lower95_positive_hold": 0, "g62_met": 0}]
    label = {k: (rng.random() < TAG_SAYS_PIPELINE) for k in keys}
    events, true_pipe, con_ready, con_hit, avail = [], 0, 0, 0, 0
    classes = {k: TC.pipeline_class(f) for k, f in files.items()}
    for _ in range(HANDS):
        ready = rng.sample(keys, READY)
        if mode == "shipped":
            order = TC.order_for(record, files, events)
        elif mode == "tag-chosen":
            tag_files = {k: (["adaptive_apex/execution/c.py"] if label[k] else ["adaptive_apex/governance/g.py"])
                         for k in keys}
            order = TC.order_for(record, tag_files, [dict(e) for e in events])
        else:
            order = None
        p = D.pick_next(D.Batch("B", "2026-11-23", tuple(ready), "yes", "amos-assistant"), [ready],
                        blocked={}, finished=set(), held={}, known=set(keys),
                        tiers={k: 1 if k.startswith("E") else 3 for k in keys}, trading=order)
        k = p.cluster
        con = [r for r in ready if 3 in classes[r].stages]
        if con:
            con_ready += 1
            con_hit += k in con
        avail += any(classes[r].pipeline for r in ready)
        true_pipe += classes[k].pipeline
        events.append({"event": "handed", "cluster": k, "on": "2026-11-23"})
    return {"true_share": true_pipe / HANDS, "constraint_hit": con_hit / con_ready if con_ready else 1.0,
            "ready_had_pipeline": avail / HANDS}


def run(seeds):
    res = {}
    for seed in seeds:
        rng = random.Random(seed)
        res[seed] = {"A": part_a(rng),
                     "B": {m: part_b(random.Random(seed * 1000 + i), m)
                           for i, m in enumerate(("shipped", "no-order", "tag-chosen"))}}
    return res


def verdict(res):
    fails = []
    for seed, r in res.items():
        for lam, a in r["A"].items():
            f = a["false"]
            if not (f["shipped"] <= FALSE_MAX and f["shipped"] < f["week-on-week"]):
                fails.append(f"seed {seed} lambda {lam}: shipped false {f['shipped']:.3f}")
        b = r["B"]
        if b["shipped"]["constraint_hit"] < 1.0:
            fails.append(f"seed {seed}: constraint handed on {b['shipped']['constraint_hit']:.3f} of ready")
        if b["shipped"]["true_share"] < TC.FLOOR:
            fails.append(f"seed {seed}: shipped share {b['shipped']['true_share']:.3f}")
        for plant in ("no-order", "tag-chosen"):
            if b[plant]["true_share"] >= TC.FLOOR:
                fails.append(f"seed {seed}: plant {plant} NOT RED ({b[plant]['true_share']:.3f})")
    return ("GREEN" if not fails else "RED"), fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append", default=[])
    a = ap.parse_args(argv)
    seeds = list(SEEDS) + a.seed
    res = run(seeds)
    v, fails = verdict(res)
    rec = {"gate": "mc_cl683_trading_constraint", "seeds": seeds, "lambdas": list(LAMBDAS), "weeks": WEEKS,
           "series": SERIES, "hands": HANDS, "false_max": FALSE_MAX, "floor": TC.FLOOR,
           "p_pipeline": P_PIPELINE, "results": {str(k): v_ for k, v_ in res.items()},
           "fails": fails, "verdict": v, "R24": R24}
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(rec, indent=1, default=str) + "\n", ARTIFACT)
    for seed, r in res.items():
        for lam, x in r["A"].items():
            print(seed, "A", lam, {k: round(q, 3) for k, q in x["false"].items()},
                  "caught", {k: round(q, 3) for k, q in x["caught_true_decline"].items()})
        print(seed, "B", {m: {k: round(q, 3) for k, q in x.items()} for m, x in r["B"].items()})
    for f in fails:
        print("FAIL", f)
    print(f"VERDICT {v}")
    return 0 if v == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
