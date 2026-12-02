"""MC gate for R-CL774-1 (d): a failed cell's retry block as MinTRL at a TARGET Sharpe (Rd-1), against D0.

Pre-registered in `research/R-CL774-timing-leak-and-rolling-holdout-four-steps.md` section 4, committed
before this file. D0 is `adaptive_apex.research.holdout_discipline.decide` as it stands; Rd-1 is the same
call with the most recent read's `required` replaced by MinTRL at `RETRY_TARGET_SHARPE_ANNUAL`, computed
with that read's own holdout skew and raw kurtosis (Bailey and Lopez de Prado 2012, eq. 13, SR* = 0), and
UNDECIDABLE where the read carries no moments or no bars_per_year.

    py -3.14 scripts/mc_cl774_retry_window.py --seed N [--live ROOT] > research/R-CL774-gate/run_<sha>.json

R24: plants P-ROLL (RED under D0: it must read RETRY_ALLOWED under Rd-1 and is refused under D0),
P-SHORT, P-PASS, P-NOMOMENTS, twin T-HEALTHY; fixed seed 774 and a fresh seed (refused if equal).
Reads the live stores read-only; writes stdout only. Deterministic for a given seed; no clock (S8).
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import math
import random
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import holdout_discipline as hd  # noqa: E402

#: R1 — BASIS: chosen a priori (R-CL774-1 section 3.2): the plant harness's strongest planted
#: DRIFT and its TREND perfect-follower strength (`scripts/plant_strategies.py` PLAN).
RETRY_TARGET_SHARPE_ANNUAL = 1.0
#: MinTRL's 95% (`deflated_sharpe.MINTRL_CONFIDENCE`), cited.
Z95 = 1.6448536269514722
FIXED_SEED = 774
R24 = {"plants": ["P-ROLL", "P-SHORT", "P-PASS", "P-NOMOMENTS"], "twin": "T-HEALTHY",
       "fixed_seed": FIXED_SEED, "fresh_seed": "--seed, distinct from 774"}


def mintrl(sr_bar: float, skew: float, kurt_raw: float) -> float:
    if sr_bar <= 0:
        return math.inf
    return 1 + (1 - skew * sr_bar + (kurt_raw - 1) / 4 * sr_bar ** 2) * (Z95 / sr_bar) ** 2


def target_required(moments):
    """Rd-1's block, or None (UNDECIDABLE) where the read carries no moments."""
    if not moments or moments.get("bpy") is None or moments.get("skew") is None \
            or moments.get("kurt") is None:
        return None
    return mintrl(RETRY_TARGET_SHARPE_ANNUAL / math.sqrt(moments["bpy"]),
                  moments["skew"], moments["kurt"])


def moments_of(row):
    h = ((row.get("performance") or {}).get("holdout") or {})
    if not h.get("bars_per_year"):
        return None
    return {"bpy": h["bars_per_year"], "skew": h.get("skewness"), "kurt": h.get("kurtosis")}


def decide_rd1(prior, moments_latest, new_obs):
    if not prior:
        return hd.decide(prior, new_observations=new_obs)
    req = target_required(moments_latest)
    d0 = hd.decide(prior, new_observations=new_obs)
    if d0.decision in (hd.FIRST_READ, hd.PASS_STANDS):
        return d0
    if req is None:
        return hd.HoldoutDecision(decision=hd.UNDECIDABLE,
                                  reason="Rd-1: the most recent read carries no holdout moments")
    latest = dataclasses.replace(prior[-1], required=req)
    return hd.decide(list(prior[:-1]) + [latest], new_observations=new_obs)


# ------------------------------------------------------------------ plants
def plant_cell(rng, moments_pool, *, passed, roll_extra, with_moments=True):
    m = rng.choice(moments_pool)
    m = {"bpy": 252, "skew": m[0], "kurt": m[1]}
    req = target_required(m)
    hold = 20.0
    rec = hd.PriorRead(run_on="2026-09-01", passed=passed, observations=1000.0,
                       required=math.inf, max_hold_bars=hold)
    new_obs = 1000.0 + (math.ceil(req + hold) + roll_extra if roll_extra is not None else 0.0)
    return [rec], (m if with_moments else None), new_obs


def run_plants(seed, moments_pool):
    rng = random.Random(seed)
    out = {}
    cases = {"P-ROLL": dict(passed=False, roll_extra=1),
             "P-SHORT": dict(passed=False, roll_extra=-2),
             "P-PASS": dict(passed=True, roll_extra=1),
             "P-NOMOMENTS": dict(passed=False, roll_extra=1, with_moments=False),
             "T-HEALTHY": dict(passed=False, roll_extra=None)}
    expect = {"P-ROLL": (hd.FAIL_OF_RECORD_STANDS, hd.RETRY_ALLOWED),
              "P-SHORT": (hd.FAIL_OF_RECORD_STANDS, hd.FAIL_OF_RECORD_STANDS),
              "P-PASS": (hd.PASS_STANDS, hd.PASS_STANDS),
              "P-NOMOMENTS": (hd.FAIL_OF_RECORD_STANDS, hd.UNDECIDABLE),
              "T-HEALTHY": (hd.FAIL_OF_RECORD_STANDS, hd.FAIL_OF_RECORD_STANDS)}
    for name, kw in cases.items():
        prior, m, new_obs = plant_cell(rng, moments_pool, **kw)
        d0 = hd.decide(prior, new_observations=new_obs).decision
        r1 = decide_rd1(prior, m, new_obs).decision
        out[name] = {"d0": d0, "rd1": r1, "expected": list(expect[name]),
                     "holds": (d0, r1) == expect[name]}
    return out


# ------------------------------------------------------------------ replay
def load(live):
    cells = defaultdict(list)
    for name in ("bg_passes.jsonl", "bg_failures.jsonl"):
        with open(Path(live) / "data" / "loop_state" / name, encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                cells[(r.get("instrument"), r.get("family"), r.get("interval"))].append(r)
    return cells


def replay(cells):
    c0, c1 = Counter(), Counter()
    changed, retry_cells = 0, []
    passed0, passed1 = set(), set()
    to_roll = defaultdict(list)
    for cell, rows in cells.items():
        rows = sorted(rows, key=lambda r: str(r.get("run_on") or ""))
        reads = hd.read_prior(rows)
        for k, row in enumerate(rows):
            prior = reads[:k]
            new_obs = reads[k].observations
            d0 = hd.decide(prior, new_observations=new_obs)
            d1 = decide_rd1(prior, moments_of(rows[k - 1]) if k else None, new_obs)
            c0[d0.decision] += 1
            c1[d1.decision] += 1
            rec_final = bool(row.get("final_pass"))
            f0, _ = hd.clamp(d0, rec_final)
            f1, _ = hd.clamp(d1, rec_final)
            changed += (f1 != f0)
            if f0:
                passed0.add(cell)
            if f1:
                passed1.add(cell)
            if d1.decision == hd.RETRY_ALLOWED:
                retry_cells.append("|".join(map(str, cell)))
        if reads and reads[0].passed is False:
            req = target_required(moments_of(rows[-1]))
            emb = reads[-1].max_hold_bars
            if req is not None and emb is not None:
                to_roll[cell[2]].append(req + emb)
    return {"d0": dict(c0), "rd1": dict(c1), "R1_verdicts_changed": changed,
            "R2_passed_cells_identical": passed0 == passed1,
            "R2_passed_cells": len(passed1), "R3_retry_allowed": len(retry_cells),
            "R3_cells": sorted(set(retry_cells))[:50],
            "R4_bars_to_roll": {iv: {"failed_cells": len(v), "median": round(st.median(v), 1),
                                     "min": round(min(v), 1)} for iv, v in sorted(to_roll.items())}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--live", default=r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    a = ap.parse_args(argv)
    if a.seed == FIXED_SEED:
        print(json.dumps({"refused": "the fresh seed equals the fixed seed 774"}))
        return 2
    cells = load(a.live)
    pool = sorted({(m["skew"], m["kurt"]) for rows in cells.values() for r in rows
                   for m in [moments_of(r)] if m and m["skew"] is not None and m["kurt"] is not None})
    plants = {str(s): run_plants(s, pool) for s in (FIXED_SEED, a.seed)}
    plants_hold = all(v["holds"] for p in plants.values() for v in p.values())
    rep = replay(cells)
    build = plants_hold and rep["R1_verdicts_changed"] == 0 and rep["R2_passed_cells_identical"]
    print(json.dumps({"gate": "mc_cl774_retry_window", "R24": R24,
                      "target_sharpe_annual": RETRY_TARGET_SHARPE_ANNUAL,
                      "moments_pool": len(pool), "cells": len(cells),
                      "plants": plants, "plants_hold": plants_hold, "replay": rep,
                      "verdict": ("BUILD Rd-1 PROVISIONAL" if build else "NO BUILD of Rd-1: Rd-2"),
                      "R3_heads_the_ask": rep["R3_retry_allowed"] > 0},
                     indent=1, sort_keys=True))
    return 0 if plants_hold else 1


if __name__ == "__main__":
    raise SystemExit(main())
