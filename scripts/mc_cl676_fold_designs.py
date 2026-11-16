r"""F140 / CL-676 gate: who writes a fold, and what each design costs. PRE-REGISTERED (committed before its run).

The fold today (D0) is written by the BUILDER, before its close, into four shared literal files
(`id_registry.CL_DISPOSITION`, `test_one_register.FOLDED_CL_IDS` and the unfolded ratchet, `fold_clusters`,
`benchmark.FAULT_CLASS`), under a claim. research/R-CL676-close-does-the-fold.md names two designs:

    D1   the close runner applies a committed per-cluster disposition on CLOSED, serially, under its lock
    D2   each fold is ONE NEW FILE per cluster, merged at import; nothing shared is written
         D2a  the ratchet stays a literal, moved by a periodic compaction
         D2b  the ratchet is measured at read

and amos-assistant's four break-test items, each a planted violation that MUST read RED:

    --plant-ungated   D1 applies on any finish, not only CLOSED          -> writes for NOT CLOSED closes
    --plant-replay    D1's apply is not idempotent by cluster            -> a re-run after DIED writes twice
    --plant-nolock    D1 applies without the runner's lock               -> two finishes together lose an update
    --plant-assumed   D1 keeps its first ratchet pin, never re-measured  -> slack: room a regression hides in

Each world is 7 days of folds. The inputs are MEASURED on the live record (2026-11-16):
  * close outcomes, data/governance/close_queue.jsonl: 86 finished = 41 CLOSED, 36 NOT_CLOSED, 9 DIED
  * submissions, the same record: 138 over about 10 days -> FOLDS_PER_DAY 14
  * claim waits on the four fold files, data/governance/fold_claims/claims.jsonl, 11-10..11-16: 101 of 133
The hold time of a builder's fold claim is CHOSEN A PRIORI (10 to 40 minutes), with no store measuring it;
D0's waits are REPORTED, never a criterion, so the a-priori figure cannot pass or fail anything.

CRITERIA (pre-registered):
  K1  D1 and D2b, as designed: 0 NOT-CLOSED writes, 0 double writes, 0 lost updates, 0 ratchet slack,
      and 0 builder claim waits on the fold files, in every world of every seed.
  K2  each plant is RED: its violation count is > 0 on every seed.
  K3  (report only) D0's builder waits a day and its NOT-CLOSED writes a day; D2a's mean ratchet slack in
      rows (the ratchet is "may only shrink", so a stale literal never reds: it hides up to that many
      regressed rows until the next compaction). That figure is decision 2's cost, for Hussain.
LIMIT, stated: this checks the designs' stated properties on a model, not the code a build would write.
The build's own plants (the four items above, against the real runner and fold files) are owed with it.

    py -3.14 scripts/mc_cl676_fold_designs.py [--seed N] [--worlds N] [--plant-ungated | --plant-replay |
                                               --plant-nolock | --plant-assumed]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report                # noqa: E402

R24 = {
    "red": ["--plant-ungated: D1 applies on any finish -> NOT CLOSED writes > 0",
            "--plant-replay: D1 not idempotent -> double writes > 0 after DIED re-runs",
            "--plant-nolock: D1 without the lock -> lost updates > 0 when finishes coincide",
            "--plant-assumed: D1 pin never re-measured -> ratchet slack > 0"],
    "green": ["D1 and D2b as designed: every violation count 0 and builder fold waits 0, every world; exit 0"],
    "same_path": "every design and plant reads the identical event stream of each world",
    "seeds": {"fixed": [7, 11], "fresh": "the run day's ordinal (2026-11-16 -> 739936)"},
}
#: MEASURED, data/governance/close_queue.jsonl on 2026-11-16 (86 finished)
P_OUTCOME = {"CLOSED": 41 / 86, "NOT_CLOSED": 36 / 86, "DIED": 9 / 86}
#: MEASURED, the same record: 138 submissions over about 10 days
FOLDS_PER_DAY = 14
#: CHOSEN A PRIORI: minutes a builder's fold claim holds the four files (no store measures it)
HOLD_MIN = (10, 40)
#: CHOSEN A PRIORI: minutes between two runner finishes counted as "together" (the apply takes about this)
TOGETHER_MIN = 2
#: CHOSEN A PRIORI: D2a's compaction moves the ratchet literal once a day
COMPACT_EVERY_MIN = 24 * 60
DAYS = 7
DESIGNS = ("D0", "D1", "D2a", "D2b")
PLANTS = ("ungated", "replay", "nolock", "assumed")


def stream(rng: random.Random) -> list:
    """One world's folds: (submit minute, cluster, rows it folds, close outcomes until CLOSED or given up)."""
    out, t = [], 0.0
    for i in range(int(FOLDS_PER_DAY * DAYS)):
        t += rng.expovariate(FOLDS_PER_DAY / (24 * 60))
        outcomes = []
        for _ in range(4):                         # a cluster is resubmitted at most 3 times in a week
            o = rng.choices(list(P_OUTCOME), weights=list(P_OUTCOME.values()))[0]
            outcomes.append(o)
            if o == "CLOSED":
                break
        out.append({"t": t, "cluster": f"C{i}", "rows": rng.randint(1, 4), "outcomes": outcomes,
                    "hold": rng.uniform(*HOLD_MIN), "close_gap": [rng.uniform(60, 400) for _ in outcomes]})
    return out


def run_design(world: list, design: str, plant: str = "") -> dict:
    v = {"not_closed_writes": 0, "double_writes": 0, "lost_updates": 0, "ratchet_slack_row_days": 0.0,
         "builder_waits": 0}
    applied = {}                                   # cluster -> times its rows were written
    if design == "D0":                             # the builder writes before the close, under a claim,
        free_at = 0.0                              # and re-measures the pin as it folds (no slack)
        for f in world:
            if f["t"] < free_at:
                v["builder_waits"] += 1
            free_at = max(free_at, f["t"]) + f["hold"]
            applied[f["cluster"]] = 1
            if f["outcomes"][-1] != "CLOSED":
                v["not_closed_writes"] += 1        # folded, and the close never succeeded
        return v
    finishes = []                                  # (minute, cluster, outcome, rows)
    for f in world:
        t = f["t"]
        for o, gap in zip(f["outcomes"], f["close_gap"]):
            t += gap
            finishes.append((t, f["cluster"], o, f["rows"]))
    finishes.sort()
    last_apply, truth, pin, last_t, last_compact = -1e9, 0, 0, 0.0, 0.0
    for t, c, o, rows in finishes:
        v["ratchet_slack_row_days"] += (pin - truth) * (t - last_t) / (24 * 60)   # the room a regression hides in
        last_t = t
        if design == "D2a" and t - last_compact >= COMPACT_EVERY_MIN:
            pin, last_compact = truth, t           # the compaction measures and moves the literal
        write = o == "CLOSED" or (plant == "ungated" and design == "D1")
        if design == "D1" and plant == "replay" and o == "DIED":
            write = True                           # the apply ran, the run died, the re-run applies again
        if not write:
            continue
        if design == "D1":
            if plant == "nolock" and t - last_apply < TOGETHER_MIN:
                v["lost_updates"] += 1             # two applies read the same shared bytes; one write is lost
            last_apply = t
            if applied.get(c) and plant != "replay":
                continue                           # idempotent by cluster
        if applied.get(c):
            v["double_writes"] += 1
        applied[c] = applied.get(c, 0) + 1
        if o != "CLOSED":
            v["not_closed_writes"] += 1
        truth -= rows                              # the unfolded count falls by the rows folded
        if design == "D2b" or (design == "D1" and plant != "assumed"):
            pin = truth                            # D1 measures at apply; D2b measures at read
    v["ratchet_slack_row_days"] = round(v["ratchet_slack_row_days"], 3)
    return v


def run(seed: int, worlds: int, plant: str = "") -> dict:
    rng = random.Random(seed)
    tot = {d: {} for d in DESIGNS}
    k1_ok = True
    for _ in range(worlds):
        w = stream(rng)
        for d in DESIGNS:
            r = run_design(w, d, plant if d == "D1" else "")
            for k, x in r.items():
                tot[d][k] = tot[d].get(k, 0) + x
            if d in ("D1", "D2b") and not plant and any(r.values()):
                k1_ok = False
    return {"totals": tot, "k1_ok": k1_ok,
            "d0_waits_per_day": round(tot["D0"]["builder_waits"] / (worlds * DAYS), 2),
            "d0_not_closed_writes_per_day": round(tot["D0"]["not_closed_writes"] / (worlds * DAYS), 2),
            "d2a_slack_rows_mean": round(tot["D2a"]["ratchet_slack_row_days"] / (worlds * DAYS), 2)}


PLANT_KEY = {"ungated": ("D1", "not_closed_writes"), "replay": ("D1", "double_writes"),
             "nolock": ("D1", "lost_updates"), "assumed": ("D1", "ratchet_slack_row_days")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--out", default=str(REPO / "artifacts" / "mc_cl676_fold_designs.json"))
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(a, f"plant_{p}")), "")
    res = run(a.seed, a.worlds, plant)
    rec = {"R24": R24, "seed": a.seed, "worlds": a.worlds, "plant": plant or None,
           "inputs": {"P_OUTCOME": P_OUTCOME, "FOLDS_PER_DAY": FOLDS_PER_DAY, "HOLD_MIN": HOLD_MIN,
                      "TOGETHER_MIN": TOGETHER_MIN, "COMPACT_EVERY_MIN": COMPACT_EVERY_MIN, "DAYS": DAYS}, **res}
    body = json.dumps(rec, indent=1, sort_keys=True) + "\n"
    if not plant:
        print("record", gate_report.write_record(body, a.out))
    print("sha1", hashlib.sha1(body.encode()).hexdigest()[:12])
    print(json.dumps(res, indent=1, sort_keys=True))
    if plant:
        d, k = PLANT_KEY[plant]
        return 1 if res["totals"][d][k] > 0 else 0     # RED is a nonzero exit
    return 0 if res["k1_ok"] else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
