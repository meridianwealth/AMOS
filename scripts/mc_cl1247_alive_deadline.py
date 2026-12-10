"""CL-1247's gate (F20): which spacings may set a liveness deadline.

    py -3.14 scripts/mc_cl1247_alive_deadline.py --seed <fresh> [--n 200] [--out PATH]

Pre-registered at 02c8380d (research/R-CL1247-alive-deadline-outages.md, "Pre-registration"),
committed alone after it. Synthetic stores (hourly, daily, weekly writes) looked at by a nightly
that skips 3% of nights, each look going through the SHIPPED `AliveBaselines.observe` (read-only, in
memory). Three arms read the deadline from the same samples: A0 as built (XmR over every spacing),
A1 the exclusion replay (carried here as `ExclusionReplay` / `admitted`, to move unchanged into
the library), A2 Wheeler's mean + 3.145 x median moving range. Nothing is written but the record;
no clock; seeded only.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import sys
import tempfile
from typing import Dict, List, Optional, Sequence

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health.checkers.alive import (  # noqa: E402
    AliveBaselines, PROVISIONAL_FLOOR, XMR_CONSTANT)

R24 = {"plants": ["P-OUTAGE"],
       "twin": "T-HEALTHY",
       "red": ["P-OUTAGE: after a 60-day history with k >= 1 long outages, a store that stops writing must AMBER (age > deadline) by the 3rd look, in >= 90% of hourly and daily timelines"],
       "green": ["T-HEALTHY: the same timelines with no final outage must AMBER on <= 1% of looks, every cadence",
                 "C-SLOWER: a permanent halving of the write cadence from day 60 must AMBER on <= 5% of looks in days 90-120"],
       "same_path": "every arm reads its deadline from the same samples the shipped AliveBaselines.observe recorded on the same timeline",
       "seeds": {"fixed": [1247, 20261210], "fresh": "passed as --seed, distinct from 1247 and 20261210 (pre-registered at 02c8380d)"}}

FIXED_SEEDS = (1247, 20261210)
#: the estate's existing three-count (freeze_policy's three ambers, the watcher's STALL_DAYS)
ADMIT_RUN = 3
#: Wheeler's scaling for the median moving range (Quality Digest 1997, as sourced in the note)
MEDIAN_MR_CONSTANT = 3.145
SKIP_P = 0.03
HISTORY_D, EVAL_D, OUTAGE_D = 60, 30, 10
CADENCES = {"hourly": 1 / 24, "daily": 1.0, "weekly": 7.0}
DETECT_BY_LOOK = 3
BAR_DETECT, BAR_FALSE, BAR_CHANGE = 0.90, 0.01, 0.05


# ------------------------------------------------------------------ mechanism (A1)
def xmr_limit(xs: Sequence[float]) -> Optional[float]:
    """The shipped rule: mean + 2.66 x mean moving range, None under the floor or with no dispersion."""
    if len(xs) < PROVISIONAL_FLOOR:
        return None
    mrs = [abs(b - a) for a, b in zip(xs, xs[1:])]
    mr = statistics.fmean(mrs) if mrs else 0.0
    return None if mr == 0 else statistics.fmean(xs) + XMR_CONSTANT * mr


class ExclusionReplay:
    """A1, fed one spacing at a time in the order recorded: a spacing above the limit in force when
    it closed is held out; ADMIT_RUN held out in a row are admitted together (a change of cadence)."""

    def __init__(self) -> None:
        self.keep: List[float] = []
        self.run: List[float] = []
        self.excluded: List[float] = []

    def feed(self, x: float) -> None:
        d = xmr_limit(self.keep)
        if d is not None and x > d:
            self.run.append(x)
            if len(self.run) >= ADMIT_RUN:
                self.keep.extend(self.run)
                self.run = []
        else:
            self.excluded.extend(self.run)
            self.run = []
            self.keep.append(x)

    def limit(self) -> Optional[float]:
        return xmr_limit(self.keep)


def admitted(xs: Sequence[float]) -> List[float]:
    r = ExclusionReplay()
    for x in xs:
        r.feed(x)
    return r.keep


def median_mr_limit(xs: Sequence[float]) -> Optional[float]:
    if len(xs) < PROVISIONAL_FLOOR:
        return None
    mrs = [abs(b - a) for a, b in zip(xs, xs[1:])]
    m = statistics.median(mrs) if mrs else 0.0
    return None if m == 0 else statistics.fmean(xs) + MEDIAN_MR_CONSTANT * m


# ------------------------------------------------------------------ the world
def writes(rng: random.Random, cadence: str, start: float, end: float, slow_from: Optional[float] = None,
           gaps: Sequence[tuple] = ()) -> List[float]:
    step = CADENCES[cadence]
    out, t = [], start + rng.uniform(0, step)
    while t < end:
        if not any(a <= t < b for a, b in gaps):
            out.append(t)
        s = step * (2 if slow_from is not None and t >= slow_from else 1)
        t += s * (1 + rng.uniform(-0.1, 0.1)) if cadence == "hourly" else s
        if cadence == "daily" and (slow_from is None or t < slow_from):
            t = int(t) + rng.uniform(0, 1)            # a uniform hour each day
    return out


def timeline(rng: random.Random, cadence: str, k: int, scenario: str) -> Dict[str, list]:
    """Returns per-arm AMBER flags for every look after day HISTORY_D, with the look index."""
    gaps = []
    for _ in range(k):
        a = rng.uniform(5, HISTORY_D - 25)
        gaps.append((a, a + rng.uniform(5, 21)))
    end = HISTORY_D + EVAL_D * (2 if scenario == "C-SLOWER" else 1) + 1
    if scenario == "P-OUTAGE":
        gaps.append((HISTORY_D, HISTORY_D + OUTAGE_D + 1))
        end = HISTORY_D + OUTAGE_D
    ws = writes(rng, cadence, 0.0, end, slow_from=HISTORY_D if scenario == "C-SLOWER" else None, gaps=gaps)
    tmp = tempfile.mkdtemp(prefix="cl1247_")
    b = AliveBaselines(root=os.path.join(tmp, "none"), read_only=True)
    a1 = ExclusionReplay()
    fed = 0
    out = {"A0": [], "A1": [], "A2": []}
    wi = -1
    for day in range(int(end)):
        if rng.random() < SKIP_P:
            continue
        look = day + 0.125
        while wi + 1 < len(ws) and ws[wi + 1] <= look:
            wi += 1
        if wi < 0:
            continue
        age = look - ws[wi]
        b.observe("s", age, look * 86400.0, on=f"d{day}", persist=False)
        xs = b.samples.get("s", [])
        while fed < len(xs):
            a1.feed(xs[fed]); fed += 1
        if look <= HISTORY_D:
            continue
        for arm, lim in (("A0", xmr_limit(xs)), ("A1", a1.limit()), ("A2", median_mr_limit(xs))):
            out[arm].append((day, lim is not None and age > lim))
    try:
        os.rmdir(tmp)
    except OSError:
        pass
    return out


def run_seed(seed: int, n: int) -> dict:
    rng = random.Random(seed)
    res: Dict[str, dict] = {}
    for cad in CADENCES:
        for k in (0, 1, 2):
            cell = {}
            for scen in ("P-OUTAGE", "T-HEALTHY", "C-SLOWER"):
                tally = {arm: [0, 0] for arm in ("A0", "A1", "A2")}
                for _ in range(n):
                    o = timeline(rng, cad, k, scen)
                    for arm, flags in o.items():
                        if scen == "P-OUTAGE":
                            tally[arm][0] += int(any(f for _, f in flags[:DETECT_BY_LOOK]))
                            tally[arm][1] += 1
                        elif scen == "T-HEALTHY":
                            tally[arm][0] += sum(f for _, f in flags)
                            tally[arm][1] += len(flags)
                        else:
                            late = [f for d, f in flags if d >= HISTORY_D + EVAL_D]
                            tally[arm][0] += sum(late)
                            tally[arm][1] += len(late)
                cell[scen] = {arm: (t[0] / t[1] if t[1] else None) for arm, t in tally.items()}
            res[f"{cad}/k{k}"] = cell
    return res


def adoptable(res: dict, arm: str) -> dict:
    why = []
    for cad in ("hourly", "daily"):
        for k in (1, 2):
            v = res[f"{cad}/k{k}"]["P-OUTAGE"][arm]
            if v is None or v < BAR_DETECT:
                why.append(f"detect {cad}/k{k} {v}")
    for key, cell in res.items():
        v = cell["T-HEALTHY"][arm]
        if v is not None and v > BAR_FALSE:
            why.append(f"false {key} {v:.4f}")
        v = cell["C-SLOWER"][arm]
        if v is not None and v > BAR_CHANGE:
            why.append(f"change {key} {v:.4f}")
    return {"ok": not why, "why": why}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.seed in FIXED_SEEDS:
        print(f"REFUSED: the fresh seed must differ from {FIXED_SEEDS}")
        return 2
    seeds = list(FIXED_SEEDS) + [a.seed]
    per = {s: run_seed(s, a.n) for s in seeds}
    verdict = {arm: all(adoptable(per[s], arm)["ok"] for s in seeds) for arm in ("A0", "A1", "A2")}
    for s in seeds:
        print(f"== seed {s}")
        for key, cell in per[s].items():
            print("  " + key.ljust(10) + "  ".join(
                f"{scen}: " + " ".join(f"{arm}={'-' if v is None else f'{v:.3f}'}" for arm, v in cell[scen].items())
                for scen in cell))
        for arm in ("A0", "A1", "A2"):
            ad = adoptable(per[s], arm)
            print(f"  {arm}: {'ADOPTABLE' if ad['ok'] else 'NOT: ' + '; '.join(ad['why'][:6])}")
    pick = "A1" if verdict["A1"] else ("A2" if verdict["A2"] else None)
    print("VERDICT:", f"ADOPT {pick}" if pick else "ADOPT NEITHER (CL-1247 stays open on this reading)")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"gate": "mc_cl1247_alive_deadline", "prereg": "02c8380d", "seeds": seeds,
                                 "n": a.n, "per_seed": {str(k): v for k, v in per.items()},
                                 "adoptable": verdict, "verdict": pick}, indent=1, sort_keys=True) + "\n", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
