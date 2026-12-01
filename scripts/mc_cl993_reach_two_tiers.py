"""mc_cl993_reach_two_tiers — F20 / CL-993 step 4 gate (session A8, 2026-12-01).

Pre-registered in research/R-CL993-2-saturated-record-alarms-four-steps.md
section 4 (Step 4a), committed before this script. Read only.

On the 13 consecutive night pairs of research/R-CL993-2-replay.jsonl, plant a
K03-shaped module, a function, a hand-run module and a wired twin; run TODAY's
rule through the shipped reach_receipt and R3 as specified in section 3.4; score
C1-C6.

    py -3.14 scripts/mc_cl993_reach_two_tiers.py [--seed N] [--json]
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import random
import shutil
import string
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from adaptive_apex.health import reach as R  # noqa: E402

R24 = {
    "red": ["today's rule, shipped reach_receipt, MISSES a K03 module plant on at least 1 of 52 worlds (C6)"],
    "green": "R3 names every module and function plant (C1, C2 52/52), leaves the twin unmoved (C3 52/52), "
             "keeps the backlog count (C4 13/13), and does not raise the hand plant (C5 52/52)",
    "same_path": "one replay of 14 nightly trunk trees (research/R-CL993-2-replay.jsonl); both rules over the "
                 "same night pairs and the same plants",
    "decision": "C1-C5 all pass and C6 passes -> build R3; any of C1-C5 fails -> back to step 3, no build; "
                "C6 fails -> the instrument cannot fail, redesign the plant",
    "seeds": {"fixed": [1, 2, 3], "fresh": "the run day as YYYYMMDD"},
}

REPLAY = os.path.join(ROOT, "research", "R-CL993-2-replay.jsonl")
RECORD = os.path.join(ROOT, "research", "R-CL993-2-reach-record.json")


def _name(rng: random.Random) -> str:
    return "".join(rng.choice(string.ascii_lowercase) for _ in range(8))


def today_rule(night: dict, record: dict, run_on: str, tmp: str):
    """The SHIPPED reach_receipt, survey replaced by the night's lists."""
    hr = os.path.join(tmp, "health")
    shutil.rmtree(hr, ignore_errors=True)
    os.makedirs(hr)
    with open(os.path.join(hr, R.STATE_BASENAME), "w", encoding="utf-8") as fh:
        json.dump(record, fh)
    got = {"unreached": sorted(night["unreached"]), "uncalled": sorted(night["uncalled"]),
           "modules": 800, "reached": 800 - len(night["unreached"]), "defs": 6000,
           "reached_files": [], "tree_digest": ""}
    real = R.survey
    R.survey = lambda root=".": got
    try:
        receipt, _ = R.reach_receipt(run_on, root=tmp, health_root=hr, read_only=True)
    finally:
        R.survey = real
    return receipt.outcome, receipt.detail


def r3(prev: dict, night: dict, record: dict):
    """R3 as specified in section 3.4 of the note."""
    hand = set(night.get("hand_reached", ())) | set(night.get("hand_named", ()))
    new_m = set(night["unreached"]) - set(prev["unreached"])
    new_d = set(night["uncalled"]) - set(prev["uncalled"])
    raised = sorted((new_m | new_d) - hand)
    hand_new = sorted((new_m | new_d) & hand)
    backlog = (len(set(night["unreached"]) - set(record["unreached"]))
               + len(set(night["uncalled"]) - set(record["uncalled"])))
    outcome = "AMBER" if raised else "GREEN"
    detail = ((f"{len(raised)} joined since last night: " + "; ".join(raised) + " || ") if raised else "") + \
        f"backlog {backlog} since the record of {record['recorded_on']}" + \
        ((" || hand-run, not raised: " + "; ".join(hand_new)) if hand_new else "")
    return outcome, detail, raised, backlog


def run(seeds, rows, record):
    tally = {k: 0 for k in ("C1", "C2", "C3", "C5", "C6")}
    c4 = 0
    worlds = 0
    amber_r3 = amber_today = 0
    pkgs = sorted({m.split("/")[1] for r in rows for m in r["unreached"] if m.count("/") >= 2})
    tmp = tempfile.mkdtemp(prefix="mc_cl993_")
    try:
        for i, (a, b) in enumerate(zip(rows, rows[1:])):
            o, d, raised0, backlog = r3(a, b, record)
            amber_r3 += o == "AMBER"
            t_o, t_d = today_rule(b, record, b["night"], tmp)
            amber_today += t_o == "AMBER"
            c4 += backlog == len(set(b["unreached"]) - set(record["unreached"])) + \
                len(set(b["uncalled"]) - set(record["uncalled"]))
            for s in seeds:
                rng = random.Random(s * 1000 + i)
                worlds += 1
                mod = f"adaptive_apex/{rng.choice(pkgs)}/{_name(rng)}.py"
                fn = f"{rng.choice(sorted(set(b['uncalled']) or {'adaptive_apex/x.py::y'})).split('::')[0]}::{_name(rng)}"
                handm = f"adaptive_apex/{rng.choice(pkgs)}/{_name(rng)}.py"
                pm = dict(b, unreached=sorted(b["unreached"] + [mod]))
                pf = dict(b, uncalled=sorted(b["uncalled"] + [fn]))
                ph = dict(b, unreached=sorted(b["unreached"] + [handm]),
                          hand_reached=sorted(b["hand_reached"] + [handm]))
                _, dm, _, _ = r3(a, pm, record)
                _, df, _, _ = r3(a, pf, record)
                tw_o, _, tw_raised, _ = r3(a, dict(b), record)
                h_o, dh, h_raised, _ = r3(a, ph, record)
                tally["C1"] += mod in dm
                tally["C2"] += fn in df
                tally["C3"] += tw_o == o and tw_raised == raised0
                tally["C5"] += handm not in h_raised and handm in dh
                to, td = today_rule(pm, record, b["night"], tmp)
                tally["C6"] += to == "AMBER" and mod not in td
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    pairs = len(rows) - 1
    return {"worlds": worlds, "pairs": pairs, **tally, "C4": c4,
            "amber_nights_r3": amber_r3, "amber_nights_today": amber_today}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None, help="run one seed only")
    ap.add_argument("--json", action="store_true")
    ns = ap.parse_args(argv)
    rows = [json.loads(line) for line in open(REPLAY, encoding="utf-8")]
    rows.sort(key=lambda r: r["night"])
    with open(RECORD, encoding="utf-8") as fh:
        record = json.load(fh)
    fresh = int(datetime.date.today().strftime("%Y%m%d"))
    seeds = [ns.seed] if ns.seed is not None else R24["seeds"]["fixed"] + [fresh]
    res = run(seeds, rows, record)
    W, P = res["worlds"], res["pairs"]
    verdict = {"C1": res["C1"] == W, "C2": res["C2"] == W, "C3": res["C3"] == W,
               "C4": res["C4"] == P, "C5": res["C5"] == W, "C6": res["C6"] >= 1}
    build = all(verdict[k] for k in ("C1", "C2", "C3", "C4", "C5")) and verdict["C6"]
    out = {"gate": "mc_cl993_reach_two_tiers", "R24": R24, "seeds": seeds, **res,
           "verdict": verdict, "decision": "BUILD R3" if build else
           ("REDESIGN THE PLANT (C6)" if not verdict["C6"] else "BACK TO STEP 3")}
    print(json.dumps(out, indent=1) if ns.json else
          f"seeds {seeds}; worlds {W}; pairs {P}\n"
          + "\n".join(f"  {k}: {res[k]} -> {'PASS' if verdict[k] else 'FAIL'}" for k in verdict)
          + f"\n  AMBER nights (descriptive): R3 {res['amber_nights_r3']}/{P}, today's {res['amber_nights_today']}/{P}"
          + f"\nDECISION: {out['decision']}")
    return 0 if build else 1


if __name__ == "__main__":
    sys.exit(main())
