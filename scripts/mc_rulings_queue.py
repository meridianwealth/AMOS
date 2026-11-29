r"""The rulings QUEUE — which order clears what waits on the owner fastest, and the plants the sitting
must catch (research/R-ASK-telegram-delegate.md section 11).

    py -3.14 scripts/mc_rulings_queue.py [--reps 300] [--artifact artifacts/mc_rulings_queue.json]

THE WORLD (from the real queue's shape, measured 2026-10-05: 108 items — 57 ledger, 34 fault-log, 16
register, 1 input; 8 one-way; the register's declared blockers give 16 rows a `frees` count): N decisions
wait; a random subset of register rows is blocked on each (a heavy tail: most free 0–1, a few free 3–6);
one-way doors cost 3x the decision time (Bezos: the slow process is right for them); the owner decides K
per sitting. ORDERINGS compared: FIFO (ledger order), tier-first, frees-first (ours: frees, two-way before
one-way, tier, age), random. SCORE: register rows unblocked after the first sitting and after three; the
sittings until every row that CAN be unblocked is.

FATIGUE (grade B — Danziger et al. 2011 is contested): the chance a decision is later REVERSED rises with
its position in the sitting, p = 0.02 + 0.015 * position (a priori). The batch ratchet (5, +1 on a clean
completed sitting, -1 on a reversal or abandonment, 3..10) against a fixed batch of 10 and a fixed 3:
reversals per 100 decisions and decisions per week.

PLANTS THAT MUST GO RED:
  cycle          two register rows blocked on each other with no ruling: the queue must list the cycle as a
                 finding and never present it as a decidable item
  already_ruled  an item with a dated disposition in its own cell is skipped (R2), not re-asked
  agreement      "okay" typed where a formulation is expected is not recorded
  fifo_vs_frees  frees-first unblocks strictly more after the first sitting than FIFO (or the ordering adds nothing)
  never_down     a batch of 10 under the fatigue model reverses more than the ratchet
  never_up       a batch fixed at 3 clears the queue in more sittings than the ratchet
DETERMINISM: one seed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.alerts import rulings as RL  # noqa: E402

N_ITEMS, N_ROWS = 108, 60
SHARE_ONE_WAY = 8 / 108
#: The batch ratchet this gate measured in addendum 569 (start 5, floor 3, cap 10). RETIRED 2026-10-09 by
#: Hussain's ruling 2 under addendum 665: the live sitting's batch is X24's ratified K
#: (`config/delegation_interval.yaml`, read by `rulings.capacity_k`). The three numbers are kept HERE, as the
#: measured alternative's own definition, so this measurement still reproduces; nothing live reads them.
RETIRED_RATCHET_START, RETIRED_RATCHET_MIN, RETIRED_RATCHET_MAX = 5, 3, 10
SITTINGS = 40          # enough for every batch rule to clear 108 items (12 capped every rule at the horizon on the first run)


def world(rng):
    frees = rng.choice([0, 0, 0, 0, 1, 1, 2, 3, 6], size=N_ITEMS)
    one_way = rng.random(N_ITEMS) < SHARE_ONE_WAY
    tier = rng.choice([2, 3, 4, 5, 9], size=N_ITEMS)
    age = rng.permutation(N_ITEMS)
    return [{"i": i, "frees": int(frees[i]), "one_way": bool(one_way[i]), "tier": int(tier[i]), "age": int(age[i])} for i in range(N_ITEMS)]


def ordering(items, rule, rng):
    if rule == "fifo":
        return sorted(items, key=lambda x: -x["age"])
    if rule == "tier":
        return sorted(items, key=lambda x: (x["tier"], -x["age"]))
    if rule == "frees":
        return sorted(items, key=lambda x: (-x["frees"], x["one_way"], x["tier"], -x["age"]))
    perm = rng.permutation(len(items))
    return [items[i] for i in perm]


def run(items, rule, rng, *, batch_rule, sittings=SITTINGS):
    order = ordering(items, rule, rng)
    batch = (RETIRED_RATCHET_START if batch_rule == "ratchet"
             else RL.capacity_k() if batch_rule == "K" else int(batch_rule))
    pos = 0; unblocked = []; decisions = 0; reversals = 0; per_sitting = []
    for s in range(sittings):
        decided = 0; rev_this = 0; budget = 0.0
        while pos < len(order) and decided < batch:
            it = order[pos]; pos += 1
            budget += 3.0 if it["one_way"] else 1.0
            if budget > batch * 1.6:          # the one-way doors eat the sitting's time
                pos -= 1; break
            decided += 1; decisions += 1
            p_rev = 0.02 + 0.015 * decided
            if rng.random() < p_rev:
                rev_this += 1; reversals += 1
            else:
                unblocked.append(it["frees"])
        per_sitting.append(sum(unblocked))
        if batch_rule == "ratchet":
            if rev_this:
                batch = max(RETIRED_RATCHET_MIN, batch - 1)
            elif decided >= batch:
                batch = min(RETIRED_RATCHET_MAX, batch + 1)
        if pos >= len(order):
            break
    return {"unblocked_after_1": per_sitting[0] if per_sitting else 0, "unblocked_after_3": per_sitting[min(2, len(per_sitting) - 1)] if per_sitting else 0,
            "sittings_to_clear": len(per_sitting) if pos >= len(order) else None, "decisions": decisions, "reversals": reversals}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261005)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    rng = np.random.default_rng(a.seed)
    out = {"orderings": {}, "batches": {}, "plants": {}}
    print(f"THE RULINGS QUEUE — {N_ITEMS} items, {a.reps} worlds; register rows unblocked by ordering (ratchet batch)")
    print(f"{'ordering':9s}{'after 1 sitting':>17s}{'after 3':>9s}{'sittings to clear':>19s}{'reversals/100':>15s}")
    for rule in ("fifo", "tier", "frees", "random"):
        rs = [run(world(rng), rule, rng, batch_rule="ratchet") for _ in range(a.reps)]
        s = {"after_1": float(np.mean([r["unblocked_after_1"] for r in rs])), "after_3": float(np.mean([r["unblocked_after_3"] for r in rs])),
             "sittings": float(np.mean([r["sittings_to_clear"] or SITTINGS + 1 for r in rs])),
             "rev_per_100": float(100 * np.sum([r["reversals"] for r in rs]) / max(1, np.sum([r["decisions"] for r in rs])))}
        out["orderings"][rule] = s
        print(f"{rule:9s}{s['after_1']:17.2f}{s['after_3']:9.2f}{s['sittings']:19.2f}{s['rev_per_100']:15.2f}")
    print(f"\n{'batch':9s}{'decisions/sitting':>19s}{'reversals/100':>15s}{'sittings to clear':>19s}")
    for b in ("ratchet", "K", "3", "10"):      # "K": the live rule since 2026-10-09 (reported, not a plant)
        rs = [run(world(rng), "frees", rng, batch_rule=b) for _ in range(a.reps)]
        s = {"dec_per_sitting": float(np.mean([r["decisions"] / max(1, (r["sittings_to_clear"] or SITTINGS)) for r in rs])),
             "rev_per_100": float(100 * np.sum([r["reversals"] for r in rs]) / max(1, np.sum([r["decisions"] for r in rs]))),
             "sittings": float(np.mean([r["sittings_to_clear"] or SITTINGS + 1 for r in rs]))}
        out["batches"][b] = s
        print(f"{b:9s}{s['dec_per_sitting']:19.2f}{s['rev_per_100']:15.2f}{s['sittings']:19.2f}")
    # plants
    f1, ff = out["orderings"]["fifo"]["after_1"], out["orderings"]["frees"]["after_1"]
    out["plants"]["fifo_vs_frees"] = {"fifo": f1, "frees": ff, "result": "RED" if ff > f1 * 1.5 else "GREEN"}
    nd = out["batches"]["10"]["rev_per_100"]; rr = out["batches"]["ratchet"]["rev_per_100"]
    out["plants"]["never_down"] = {"fixed10": nd, "ratchet": rr, "result": "RED" if nd > rr else "GREEN"}
    nu = out["batches"]["3"]["sittings"]; rs_ = out["batches"]["ratchet"]["sittings"]
    out["plants"]["never_up"] = {"fixed3": nu, "ratchet": rs_, "result": "RED" if nu > rs_ else "GREEN"}
    # cycle plant: two rows blocked on each other, nothing on Hussain -> the queue must not present them
    import tempfile, os
    d = tempfile.mkdtemp(prefix="rq_"); os.makedirs(os.path.join(d, "05-build"))
    open(os.path.join(d, "05-build", "open-items.md"), "w", encoding="utf-8").write(
        "| Seq | id | What | Owner | Tier | Workstream | Milestone | Blocked on | Done when | Status |\n|---|---|---|---|---|---|---|---|---|---|\n"
        "| G01 | A | a | engineering | 2 | w | M | G02 | — | OPEN |\n| G02 | B | b | engineering | 2 | w | M | G01 | — | OPEN |\n"
        "| **CL-77** | ruled | x | y | *Dated disposition 2026-10-03: RATIFIED R1-R5 all taken* | none | eng | **YES** | — | OPEN |\n")
    repo = tempfile.mkdtemp(prefix="rq_repo_"); open(os.path.join(repo, "MILESTONE_LEDGER.md"), "w").write("# l\n")
    q = RL.queue(repo, d)
    out["plants"]["cycle"] = {"items": [i.id for i in q], "result": "RED" if not any(i.id in ("G01", "G02") for i in q) else "GREEN"}
    out["plants"]["already_ruled"] = {"result": "RED" if not any(i.id == "CL-77" for i in q) else "GREEN"}
    out["plants"]["agreement"] = {"result": "RED" if RL.is_agreement_only("okay") and not RL.is_agreement_only("The bar is 0.5 down, 0.9 up over two windows.") else "GREEN"}
    print()
    for k, v in out["plants"].items():
        print(f"PLANT {k:14s} -> {v['result']}" + ("" if v["result"] == "RED" else ": FIX THE HARNESS") + f"   {json.dumps({kk: vv for kk, vv in v.items() if kk != 'result'})[:120]}")
    all_red = all(v["result"] == "RED" for v in out["plants"].values())
    print("\nALL PLANTS RED" if all_red else "\nA PLANT WAS NOT CAUGHT")
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps({"seed": a.seed, "reps": a.reps, **out}, indent=2, sort_keys=True), encoding="utf-8")
        print(f"artifact: {a.artifact}")
    return 0 if all_red else 1


if __name__ == "__main__":
    sys.exit(main())
