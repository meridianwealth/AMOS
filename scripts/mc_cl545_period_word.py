"""MC gate for CL-545 (F16 PAPER-AND-FORWARD-EVIDENCE, 2026-11-04): a period's
exposure word is its most informative cycle's, and its score stays the last's.

    py -3.14 scripts/mc_cl545_period_word.py                  # the gate, fixed seeds
    py -3.14 scripts/mc_cl545_period_word.py --seed N         # plus a fresh seed
    py -3.14 scripts/mc_cl545_period_word.py --plant-last-row # a plant; RED is success
    py -3.14 scripts/mc_cl545_period_word.py --record         # the dated record

THE GAP (R3). T1 writes a period row every cycle and most cycles see no new bar,
so `forward_exposure.one_per_period`, which kept each period's last row, read
WAITING for a period that had seen a bar. On 2026-11-04 no strategy's reduced
record showed one exposed period, though 364 raw rows read ACTIVE or QUIET.

PRE-REGISTERED, before the first run (research/R-CL545-period-word.md section 5).
A world is 1 to 6 strategies over 5 to 60 periods of 1 to 30 cycles. A period's
TRUTH is drawn first (saw a bar with a trade, saw a bar without one, a fault of
one kind, or nothing), and its cycles are then written from that truth, with the
bar's cycle at a uniform position and every other cycle WAITING or, in a fault
period, the fault or WAITING. Each row's score is a fresh draw. The shipped
`one_per_period` and `accrual` read the rows.

INVARIANTS, every world:
  I1 EXPOSED   a period reads exposed exactly when its truth saw a bar
  I2 FAULT     a period that saw no bar and held a fault reads that fault
  I3 SCORE     each reduced row's score is its period's LAST row's
  I4 COUNT     `accrual` counts the truth's exposed and fault periods exactly
  I5 VERBATIM  no input row changed, and a period of one cycle keeps its word
DECISION RULE: adopt as built iff I1-I5 hold on every world of the fixed seeds
(and the fresh seed when given), and the plant turns I1 RED.
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import forward_exposure as fe  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl545_period_word"
FIXED_SEEDS = (545, 546, 104)
N_WORLDS = 400                    # pre-registered, per seed
PLANTS = ("last-row",)

R24 = {
    "red": ["--plant-last-row: the pre-fold reduction, each period's last row (I1)"],
    "green": ["I1-I5 as built: 3 fixed seeds x 400 worlds"],
    "same_path": "the shipped one_per_period and accrual over the same drawn rows; "
                 "the plant swaps the reduction and nothing else",
    "seeds": {"fixed": [545, 546, 104], "fresh": "--seed, the run day"},
}


def _world(rng):
    rows, truth = [], {}
    for s in range(rng.randint(1, 6)):
        sid = f"S{s}"
        for p in range(rng.randint(5, 60)):
            end = f"2026-{1 + p // 28:02d}-{1 + p % 28:02d}"
            kind = rng.choice(("ACTIVE", "QUIET", "STALE", "BLOCKED", "STUCK", "WAITING"))
            n = rng.randint(1, 30)
            at = rng.randrange(n)
            words = []
            for c in range(n):
                if kind in fe.EXPOSED:
                    words.append(kind if c == at else "WAITING")
                elif kind in fe.FAULTS:
                    words.append(kind if c == at or rng.random() < 0.3 else "WAITING")
                else:
                    words.append("WAITING")
            for w in words:
                rows.append({"shape": "period", "strategy_id": sid, "period_end": end,
                             "running_score": rng.random(),
                             "exposure": {"status": w, "exposed": w in fe.EXPOSED,
                                          "fault": w in fe.FAULTS}})
            truth[(sid, end)] = (kind, words, rows[-1]["running_score"])
    return rows, truth


def _legacy(rows):
    last = {}
    for r in rows:
        if r.get("shape") == "period":
            last[(str(r.get("strategy_id")), str(r.get("period_end")))] = r
    return [last[k] for k in sorted(last, key=lambda k: (k[1], k[0]))]


def run(seeds, plant, n_worlds):
    reduce_ = _legacy if plant == "last-row" else fe.one_per_period
    inv = {k: True for k in ("I1", "I2", "I3", "I4", "I5")}
    worlds = rows_n = periods = 0
    for seed in seeds:
        rng = random.Random(seed)
        for _ in range(n_worlds):
            rows, truth = _world(rng)
            before = copy.deepcopy(rows)
            got = reduce_(rows)
            worlds, rows_n, periods = worlds + 1, rows_n + len(rows), periods + len(got)
            inv["I5"] &= rows == before and len(got) == len(truth)
            for r in got:
                kind, words, last_score = truth[(r["strategy_id"], r["period_end"])]
                w = fe.exposure_of(r)
                inv["I1"] &= (w in fe.EXPOSED) == (kind in fe.EXPOSED)
                if kind in fe.FAULTS:
                    inv["I2"] &= w == kind
                inv["I3"] &= r["running_score"] == last_score
                if len(words) == 1:
                    inv["I5"] &= w == words[0]
            for sid in {k[0] for k in truth}:
                a = fe.accrual([fe.exposure_of(r) for r in got if r["strategy_id"] == sid])
                kinds = [v[0] for k, v in truth.items() if k[0] == sid]
                inv["I4"] &= (a["exposed_periods"] == sum(k in fe.EXPOSED for k in kinds)
                              and a["fault_periods"] == sum(k in fe.FAULTS for k in kinds))
    return {"seeds": list(seeds), "plant": plant, "worlds": worlds, "rows": rows_n,
            "periods": periods, "invariants": inv}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=N_WORLDS)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    res = run(seeds, plant, args.worlds)
    print(json.dumps(res, indent=1, default=str))
    inv = res["invariants"]
    if plant is None:
        green = all(inv.values())
        print(f"VERDICT {'GREEN' if green else 'RED'} (as built; "
              + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items())
              + f"; {res['worlds']} worlds, {res['periods']} periods ran)")
        if args.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                               OUT / f"gate_seeds_{tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    fired = not inv["I1"]
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on I1 ({res['worlds']} worlds ran)")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())
