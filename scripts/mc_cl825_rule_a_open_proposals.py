"""F53 / CL-825 gate — may Rule A's reader read MET while due proposals are open?

Pre-registered in research/R-F53-CL825-CL828-rule-a-reader-and-gate.md section
4 (commit 41b73e18) BEFORE this script existed. O0 is today's
`milestone_score.rule_a_class`, called. R is the step 3 rule, written here as
`rule_a_r` until the build; after the build `--shipped` checks the shipped
reader against `rule_a_r` on every world (the shipped-path proof).

Legs: D1 wrong MET in worse worlds (R <= O0 + 0.02); D2 the block in fair
worlds under a steady flow with late sweeps (O0 - R > 0.02); D3 no withdrawal
(an R MET never becomes NOT_MET once the same open proposals resolve at their
true outcomes; count 0); D4 cost, reported. Plant --plant-drop-open (open
proposals ignored) must turn D3 or D1 RED. Healthy twin: at p_late 0, s 0,
a 1.0 the readers differ only where O0 reads AWAITING_HORIZON.

*Dated amendment, 2026-12-02 (session A12; R-CL825-2 RULED by Hussain, "yes",
ledger addendum 1540; re-registered in the note's section 7 at bc67dec3, before
this edit):* D1 no longer decides. D1' does: in each worse cell, the share of
worlds where R reads MET and T = O0 on the completed record C (D3's completion)
is not MET, at most O0's same share + 0.02. K1 (D1''s R-side count equals D3's
withdrawn count over worse cells) and K2 (R and O0 agree on C wherever R reads
MET) are gate checks. D1 as registered, X1 (true-dated completion read at the
reading date) and X2 (the full record at its end) are reported and decide
nothing. Fresh seed 2026120221. The record goes to a NEW artifact
(`..._d1prime_results.json`); the section 4 record is left as it is.

Usage: py -3.14 scripts/mc_cl825_rule_a_open_proposals.py [--seed N] [--worlds N]
       [--plant-drop-open] [--shipped]
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import random
import sys
from datetime import date, timedelta
from typing import Dict, List

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import milestone_score as M  # noqa: E402

R24 = {
    "red": ["drop_open: open due proposals ignored (MET on the observed alone)"],
    "green": ["R: MET only if Rule A holds with every countable open due proposal a LOSS"],
    "same_path": "the same generated record and reading date, read by each reader",
    "seeds": {"fixed": [20261202, 20261203], "fresh": [2026120221]},
}

BASE = date(2026, 1, 5)
WEEKS = 26
FLOOR = M.RULE_A_MIN_OCCASIONS
UNIVERSE, REGIME = 1, 0


def tick(d: str) -> int:
    return date.fromisoformat(d[:10]).toordinal()


def countable_universe(raised: dict, rows: List[dict]) -> bool:
    """The universe claim can count only if applied by hand on or before its
    horizon (the latest decision stands), as `shadow_proposals` resolves it."""
    dec = None
    for r in rows:
        if r.get("kind") == "decided" and r.get("proposal_id") == raised["proposal_id"]:
            dec = r
    return bool(dec and dec.get("disposition") == "applied_by_hand"
                and tick(dec["on"]) <= int(raised["horizon_tick"]))


def rule_a_r(rows, run_on, *, claim, tick_of, countable=None, alpha=None, drop_open=False):
    """The step 3 rule R (and, with drop_open, the plant)."""
    alpha = 0.05 if alpha is None else alpha
    rows = [r for r in rows if str(r.get("run_on", "")) <= run_on]
    if not rows:
        return {"state": M.UNMEASURED, "reason": "NO_RECORD"}
    raised = {r["proposal_id"]: r for r in rows if r.get("kind") == "raised"}
    resolved = {r["proposal_id"]: r for r in rows if r.get("kind") == "resolved"}
    if not raised:
        return {"state": M.UNMEASURED, "reason": "NO_OCCASION"}
    now = tick_of(run_on)
    due_open = sorted(p for p, r in raised.items()
                      if p not in resolved and int(r.get("horizon_tick") or 0) <= now)
    if countable is not None:
        due_open = [p for p in due_open if countable(raised[p], rows)]
    occ: Dict[str, List[float]] = {}
    for p, res in resolved.items():
        if p not in raised:
            continue
        out, _ = claim(raised[p], res)
        if out is None:
            continue
        occ.setdefault(str(raised[p]["run_on"])[:10], []).append({"win": 1.0, "loss": -1.0, "tie": 0.0}[out])
    signs = [sum(v) / len(v) for v in occ.values()]
    wins, losses = sum(s > 0 for s in signs), sum(s < 0 for s in signs)
    if len(signs) >= FLOOR and M.sign_test_p(losses, wins) < alpha:
        return {"state": M.NOT_MET, "reason": "FAILED"}
    if len(signs) < FLOOR:
        return {"state": M.UNMEASURED, "reason": "BELOW_FLOOR"}
    if not due_open or drop_open:
        return {"state": M.MET, "reason": "MET"}
    worst = {k: list(v) for k, v in occ.items()}
    for p in due_open:
        worst.setdefault(str(raised[p]["run_on"])[:10], []).append(-1.0)
    ws = [sum(v) / len(v) for v in worst.values()]
    if M.sign_test_p(sum(s < 0 for s in ws), sum(s > 0 for s in ws)) < alpha:
        hb = lambda p: int(raised[p].get("horizon_bars") or 0)
        waiting = [p for p in due_open if not (hb(p) > 0 and now >= int(raised[p]["horizon_tick"]) + hb(p))]
        return {"state": M.UNMEASURED, "reason": "AWAITING_HORIZON" if waiting else "STOPPED_SERIES"}
    return {"state": M.MET, "reason": "MET"}


def rule_a_o0(rows, run_on, *, claim, tick_of, alpha=0.05):
    """O0 FROZEN (dated addition 2026-12-02, session A12, after the scored run
    8ba53c0d and before the build): `milestone_score.rule_a_class` as it stood
    at 8ba53c0d, state and reason only, so that once R is shipped the gate
    still compares R with TODAY's reader and `--shipped` proves the shipped
    reader equals `rule_a_r`. Re-running the scored seeds through this copy
    must reproduce the section 8 record byte for byte."""
    rows = [r for r in rows if str(r.get("run_on", "")) <= run_on]
    if not rows:
        return {"state": M.UNMEASURED, "reason": "NO_RECORD"}
    raised = {r["proposal_id"]: r for r in rows if r.get("kind") == "raised" and r.get("proposal_id")}
    resolved = {r["proposal_id"]: r for r in rows if r.get("kind") == "resolved" and r.get("proposal_id")}
    if not raised:
        return {"state": M.UNMEASURED, "reason": "NO_OCCASION"}
    now = tick_of(run_on)
    due_open = sorted(p for p, r in raised.items()
                      if p not in resolved and int(r.get("horizon_tick") or 0) <= now)
    occ: Dict[str, List[float]] = {}
    for p, res in resolved.items():
        if p not in raised:
            continue
        out, _ = claim(raised[p], res)
        if out is None:
            continue
        occ.setdefault(str(raised[p].get("run_on", ""))[:10], []).append(
            {"win": 1.0, "loss": -1.0, "tie": 0.0}[out])
    signs = [sum(v) / len(v) for v in occ.values()]
    wins, losses = sum(s > 0 for s in signs), sum(s < 0 for s in signs)
    if len(signs) >= FLOOR and M.sign_test_p(losses, wins) < alpha:
        return {"state": M.NOT_MET, "reason": "FAILED"}
    stopped = [p for p in due_open if int(raised[p].get("horizon_bars") or 0) > 0
               and now >= int(raised[p]["horizon_tick"]) + int(raised[p]["horizon_bars"])]
    if [p for p in due_open if p not in stopped]:
        return {"state": M.UNMEASURED, "reason": "AWAITING_HORIZON"}
    if len(signs) < FLOOR:
        return {"state": M.UNMEASURED, "reason": "BELOW_FLOOR"}
    if not stopped:
        return {"state": M.MET, "reason": "MET"}
    worst = {k: list(v) for k, v in occ.items()}
    for p in stopped:
        worst.setdefault(str(raised[p].get("run_on", ""))[:10], []).append(-1.0)
    ws = [sum(v) / len(v) for v in worst.values()]
    if M.sign_test_p(sum(s < 0 for s in ws), sum(s > 0 for s in ws)) < alpha:
        return {"state": M.UNMEASURED, "reason": "STOPPED_SERIES"}
    return {"state": M.MET, "reason": "MET"}


def _pair_rows(cls, pid, raised_on, h_days, outcome, applied):
    raised = {"kind": "raised", "proposal_id": pid, "run_on": raised_on,
              "horizon_tick": tick(raised_on) + h_days, "horizon_bars": h_days}
    if cls == REGIME:
        raised["declared_share"] = 0.10
        sc = {"no_change": {"actual_share": 0.20},
              "if_applied": {"actual_share": 0.12 if outcome == "win" else 0.30}}
    else:
        raised["forecasts"] = {"if_applied": {"passes_floor": 3}}
        sc = {"if_applied": {"class": ("AS_EXPECTED" if outcome == "win" else "WORSE")
                             if applied else "UNRESOLVABLE", "passes_floor": 3}}
    return raised, sc


def world(rng, cls, q, h_weeks, p_late, s, a, w):
    """(rows, truth) — truth[pid] = (resolved row dated at its true resolution or None if stopped)."""
    rows, truth = [], {}
    for t in range(WEEKS):
        d = (BASE + timedelta(weeks=t)).isoformat()
        rows.append({"kind": "considered", "run_on": d})
        if rng.random() >= q:
            continue
        pid = f"P{cls}-{t}"
        applied = cls == REGIME or rng.random() < a
        outcome = "win" if rng.random() < w else "loss"
        raised, sc = _pair_rows(cls, pid, d, 7 * h_weeks, outcome, applied)
        rows.append(raised)
        if cls == UNIVERSE and applied:
            rows.append({"kind": "decided", "proposal_id": pid, "run_on": d, "on": d,
                         "disposition": "applied_by_hand"})
        stops = rng.random() < s
        late = 7 if rng.random() < p_late else 0
        res_on = (date.fromisoformat(d) + timedelta(days=7 * h_weeks + late)).isoformat()
        res = {"kind": "resolved", "proposal_id": pid, "run_on": res_on, "scores": sc}
        truth[pid] = res
        if not stops:
            rows.append(res)
    return rows, truth


CELLS = []
for cls, h in ((UNIVERSE, 1), (REGIME, 9)):
    for q, pl, s, a, w in itertools.product((0.5, 1.0), (0.0, 0.3), (0.0, 0.10),
                                            (1.0, 0.5) if cls == UNIVERSE else (1.0,),
                                            (0.5, 0.15)):
        CELLS.append({"cls": cls, "h": h, "q": q, "p_late": pl, "s": s, "a": a, "w": w})


def run(seed: int, worlds: int, drop_open: bool, shipped: bool) -> dict:
    rng = random.Random(seed)
    out = []
    shipped_mismatch = 0
    for c in CELLS:
        claim = M.regime_claim if c["cls"] == REGIME else M.universe_claim
        cnt = countable_universe if c["cls"] == UNIVERSE else None
        n = {"o0_met": 0, "r_met": 0, "o0_block": 0, "r_block": 0, "withdrawn": 0, "twin_other": 0,
             "wrong_r": 0, "wrong_o0": 0, "k2_mismatch": 0, "x1_r": 0, "x1_o0": 0,
             "x2_r": 0, "x2_o0": 0}
        for _ in range(worlds):
            rows, truth = world(rng, c["cls"], c["q"], c["h"], c["p_late"], c["s"], c["a"], c["w"])
            on = (BASE + timedelta(weeks=rng.randint(10, WEEKS - 1))).isoformat()
            o0 = rule_a_o0(rows, on, claim=claim, tick_of=tick)
            r = rule_a_r(rows, on, claim=claim, tick_of=tick, countable=cnt, drop_open=drop_open)
            if shipped:
                # the shipped path: the class's own `countable`, as read_adaptation_record passes it
                sh = M.rule_a_class(rows, on, claim=claim, tick_of=tick,
                                    countable=M.class_countable()[c["cls"]])
                shipped_mismatch += (sh["state"], sh["reason"]) != (r["state"], r["reason"])
            n["o0_met"] += o0["state"] == M.MET
            n["r_met"] += r["state"] == M.MET
            n["o0_block"] += o0["reason"] in ("AWAITING_HORIZON", "STOPPED_SERIES")
            n["r_block"] += r["reason"] in ("AWAITING_HORIZON", "STOPPED_SERIES")
            if r["state"] == M.MET or o0["state"] == M.MET:
                raised_tick = {x["proposal_id"]: int(x["horizon_tick"]) for x in rows
                               if x.get("kind") == "raised"}
                have = {x["proposal_id"] for x in rows if x.get("kind") == "resolved"
                        and x["run_on"] <= on}
                kept = [x for x in rows if x.get("kind") != "resolved" or x["run_on"] <= on]
                due = [p for p in truth if p not in have and raised_tick[p] <= tick(on)]
                # C, the completed record (section 7): D3's completion, dated `on`.
                done = kept + [dict(truth[p], run_on=on) for p in due]
                t = rule_a_o0(done, on, claim=claim, tick_of=tick)
                # X1: the same proposals at their TRUE dates, read as of `on`.
                x1 = rule_a_o0(kept + [truth[p] for p in due], on, claim=claim, tick_of=tick)
                # X2: the full generated record, read at its last resolution date.
                end = max(v["run_on"] for v in truth.values())
                allr = [x for x in rows if x.get("kind") != "resolved"] + list(truth.values())
                x2 = rule_a_o0(allr, end, claim=claim, tick_of=tick)
                for who, rd in (("r", r), ("o0", o0)):
                    if rd["state"] == M.MET:
                        n["wrong_" + who] += t["state"] != M.MET
                        n["x1_" + who] += x1["state"] != M.MET
                        n["x2_" + who] += x2["state"] == M.NOT_MET
                if r["state"] == M.MET:
                    full = rule_a_r(done, on, claim=claim, tick_of=tick, countable=cnt)
                    n["withdrawn"] += full["state"] == M.NOT_MET
                    n["k2_mismatch"] += full["state"] != t["state"]
            if c["p_late"] == 0 and c["s"] == 0 and c["a"] == 1.0 and not shipped:
                if (o0["state"], o0["reason"]) != (r["state"], r["reason"]) \
                        and o0["reason"] != "AWAITING_HORIZON":
                    n["twin_other"] += 1
        counts = ("withdrawn", "twin_other", "k2_mismatch")
        out.append(dict(c, **{k: v / worlds if k not in counts else v for k, v in n.items()},
                        wrong_r_n=n["wrong_r"]))
    return {"seed": seed, "worlds": worlds, "cells": out, "shipped_mismatch": shipped_mismatch}


def judge(res: dict) -> dict:
    cells = res["cells"]
    worse = [c for c in cells if c["w"] == 0.15]
    d1 = all(c["r_met"] <= c["o0_met"] + 0.02 for c in worse)
    d1p = all(c["wrong_r"] <= c["wrong_o0"] + 0.02 for c in worse)
    steady = [c for c in cells if c["w"] == 0.5 and c["q"] == 1.0 and c["p_late"] == 0.3]
    d2 = all(c["o0_block"] - c["r_block"] > 0.02 for c in steady)
    d3 = sum(c["withdrawn"] for c in cells) == 0
    twin = sum(c["twin_other"] for c in cells) == 0
    k1 = sum(c["wrong_r_n"] for c in worse) == sum(c["withdrawn"] for c in worse)
    k2 = sum(c["k2_mismatch"] for c in cells) == 0
    return {"D1prime": d1p, "D2": d2, "D3": d3, "twin": twin, "K1": k1, "K2": k2,
            "D1prime_worst": max(round(c["wrong_r"] - c["wrong_o0"], 3) for c in worse),
            "D1_as_registered_reported": d1,
            "X1_worse": [(round(c["x1_r"], 3), round(c["x1_o0"], 3)) for c in worse],
            "X2_worse": [(c["cls"], c["q"], c["p_late"], c["s"], c["a"], round(c["x2_r"], 3),
                          round(c["x2_o0"], 3)) for c in worse],
            "verdict": "GREEN" if d1p and d2 and d3 and twin and k1 and k2 else "RED",
            "legacy": {"D1": d1,
            "D2_margins": [round(c["o0_block"] - c["r_block"], 3) for c in steady],
            "D4_fair_met": [(c["cls"], c["q"], c["p_late"], c["s"], c["a"], round(c["o0_met"], 3),
                             round(c["r_met"], 3)) for c in cells if c["w"] == 0.5],
            "withdrawn": sum(c["withdrawn"] for c in cells),
            "D1_worst": max(round(c["r_met"] - c["o0_met"], 3) for c in worse)}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--plant-drop-open", action="store_true")
    ap.add_argument("--shipped", action="store_true")
    a = ap.parse_args()
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"] + R24["seeds"]["fresh"]
    rep = []
    for s in seeds:
        res = run(s, a.worlds, a.plant_drop_open, a.shipped)
        rep.append({"seed": s, "judge": judge(res), "shipped_mismatch": res["shipped_mismatch"],
                    "cells": res["cells"]})
    print(json.dumps([{k: v for k, v in r.items() if k != "cells"} for r in rep], indent=1))
    if a.seed is None and not a.plant_drop_open:
        tag = "d1prime_shipped" if a.shipped else "d1prime_results"
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(rep, indent=1, sort_keys=True),
                     os.path.join("artifacts", f"mc_cl825_rule_a_open_proposals_{tag}.json"))
    ok = all(r["judge"]["verdict"] == "GREEN" for r in rep)
    if a.shipped:
        ok = ok and all(r["shipped_mismatch"] == 0 for r in rep)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
