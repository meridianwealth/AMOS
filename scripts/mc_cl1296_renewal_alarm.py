"""R-CL1296-1 gate (F256 / CL-1296, CL-1472; session A9, 2026-12-21). Pre-registered at 2d5c6aad in
research/R-CL1296-ruled-behaviour-residue.md, section "Pre-registration of the R-CL1296-1 gate", before this file.

Does the demand-conditioned "renewal stopped" alarm name every stop it can see, and nothing else, on simulated
nightly histories (random demand, random nightly absences, planted stops of random length)? Arms C1 (plants),
C2 (twins silent), C3 (the old window rule fires falsely, so C2 is not vacuous), C4 (the built
`ruled_behaviour.renewal_stopped` agrees with the candidate on every night). Pass: C1 100% of seeable stops, C2 0,
C3 > 0, C4 100%, both seeds.

    py -3.14 scripts/mc_cl1296_renewal_alarm.py
"""
from __future__ import annotations

import datetime as dt
import json
import random
import sys
from typing import Dict, List, Optional, Tuple

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

R24 = {"N": 400, "SEEDS": (1296, 20261221), "NIGHTS": 40, "P_DUE": 0.4,
       "P_ABSENT": 0.05, "STOP_LEN": (1, 5), "WINDOW": 2}

BASE = dt.date(2026, 1, 1)


def day(i: int) -> str:
    return (BASE + dt.timedelta(days=i)).isoformat()


def world(rng: random.Random, planted: bool) -> Tuple[List[dict], Optional[Tuple[int, int]]]:
    """One world's nights: present, due (the receipt's backlog), renewed; and the stop (start, length) or None."""
    nights: List[dict] = []
    backlog = 0
    stop: Optional[Tuple[int, int]] = None
    want_stop = planted
    for i in range(R24["NIGHTS"]):
        present = rng.random() >= R24["P_ABSENT"]
        if rng.random() < R24["P_DUE"]:
            backlog += rng.randint(1, 200)
        due = backlog if present else None
        stopped = stop is not None and stop[0] <= i < stop[0] + stop[1]
        if want_stop and present and backlog and i > 2 and rng.random() < 0.15:
            stop = (i, rng.randint(*R24["STOP_LEN"]))
            want_stop, stopped = False, True
        renewed = bool(present and backlog and not stopped)
        nights.append({"present": present, "due": due, "renewed": renewed})
        if renewed:
            backlog = 0
    return nights, stop


def candidate(i: int, nights: List[dict]) -> bool:
    """A stop: an earlier night within WINDOW whose receipt read due > 0, with no renewal on or after it."""
    if not nights[i]["due"]:
        return False
    last = max((j for j in range(i) if nights[j]["renewed"]), default=None)
    for p in range(max(0, i - R24["WINDOW"]), i):
        if nights[p]["present"] and nights[p]["due"] and (last is None or last < p):
            return True
    return False


def old_rule(i: int, nights: List[dict]) -> bool:
    if not nights[i]["due"]:
        return False
    last = max((j for j in range(i) if nights[j]["renewed"]), default=None)
    return last is None or i - last >= R24["WINDOW"]


def module_rule(i: int, nights: List[dict]) -> bool:
    from adaptive_apex.health import ruled_behaviour as RB
    last = max((j for j in range(i) if nights[j]["renewed"]), default=None)
    before = [(day(p), nights[p]["due"]) for p in range(i) if nights[p]["present"]]
    return RB.renewal_stopped(day(i), [1] if nights[i]["due"] else [], day(last) if last is not None else None,
                              due_before=before)


def true_fire(i: int, nights: List[dict], stop: Optional[Tuple[int, int]]) -> bool:
    """A firing is TRUE when a stop night with a nightly lies within WINDOW before it."""
    if stop is None:
        return False
    s, n = stop
    return any(nights[p]["present"] and 1 <= i - p <= R24["WINDOW"] for p in range(s, s + n))


def run(seed: int) -> Dict[str, object]:
    rng = random.Random(seed)
    seen = caught = unseen = false_new = old_false_twin = agree = total = 0
    for w in range(R24["N"]):
        planted = w % 2 == 0
        nights, stop = world(rng, planted)
        fires = [candidate(i, nights) for i in range(len(nights))]
        for i in range(len(nights)):
            if not nights[i]["present"]:
                continue
            total += 1
            agree += module_rule(i, nights) == fires[i]
            if fires[i] and not true_fire(i, nights, stop):
                false_new += 1
            if stop is None and old_rule(i, nights):
                old_false_twin += 1
        if stop is not None:
            s = stop[0]
            first = next((m for m in range(s + 1, min(len(nights), s + R24["WINDOW"] + 1)) if nights[m]["present"]),
                         None)
            if first is None:
                unseen += 1
            else:
                seen += 1
                caught += fires[first]
    return {"seed": seed, "C1_caught": caught, "C1_seeable": seen, "C1_unseen_no_nightly": unseen,
            "C2_false_new": false_new, "C3_old_false_on_twins": old_false_twin,
            "C4_agree": agree, "C4_nights": total}


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ok = True
    for seed in R24["SEEDS"]:
        r = run(seed)
        p = (r["C1_caught"] == r["C1_seeable"] and r["C1_seeable"] > 0 and r["C2_false_new"] == 0
             and r["C3_old_false_on_twins"] > 0 and r["C4_agree"] == r["C4_nights"])
        ok = ok and p
        print(json.dumps({**r, "PASS": p}))
    print("GATE R-CL1296-1:", "GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
