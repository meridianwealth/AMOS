r"""F190 / CL-728 gate: do the ask tier's record and its budget plant read the
CLI's budget TRIGGER for what it is?

Each world is one simulated `claude -p` run under the CLI's documented
mechanism (Claude Code docs, agent-loop, "Budget headroom", grade A): spend is
compared with the trigger AFTER each response arrives; the response that
reaches it still completes; the result's `subtype` says why the run ended.
Per-response costs are DERIVED FROM DATA: the first response of an Opus ask
is drawn from the one-turn asks on the live ledger (A-3 0.4275, A-5 0.5453),
later responses from the per-turn mean of the multi-turn asks (cost / turns,
0.07 to 0.12), both read from data/alerts/asks.jsonl on 2026-11-16. A world
ends normally with probability 0.15 per response (chosen a priori: the
measured asks ran 1 to 12 turns), hits --max-turns at 12, or crashes with
probability 0.02 per response (chosen a priori, a plant of the crash path).

TRUTH, known from construction: the cap stopped the run, and by how much it
passed the trigger.

Three readers of the IDENTICAL world:

    f190          `ask.stop_kind` and `ask.over_trigger`                -> GREEN
    --plant-old-cut     the pre-F190 ask.py rule: stop_reason in
                  ("max_turns", "max_budget") or turns >= 12: misses
                  every budget stop                                      -> RED
    --plant-old-plant   the pre-F190 live_budget_cut rule: any is_error is
                  a catch: reads a crash as the cap working              -> RED

The policy leg (evidence for the ruling CL-728 leaves open, not a build):
days of asks under today's pre-run day gate against a day trigger of
min(RUN, DAY - spent), each reporting how far the day ends past USD 10.

Run twice and diff: the record carries no path, pid or clock.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import ask  # noqa: E402

R24 = {
    "red": ["--plant-old-cut: the pre-F190 cut flag -> RED (every budget stop recorded as not cut)",
            "--plant-old-plant: the pre-F190 budget_cut criterion -> RED (a crash read as the cap working)"],
    "green": ["the unplanted run: stop_kind names every simulated stop, over_trigger equals the simulated overshoot, 0 errors; exit 0"],
    "same_path": "every reader reads the identical simulated result dict through adaptive_apex.alerts.ask",
    "seeds": {"fixed": [20261116], "fresh": "--seed <run day> on demand"},
}

FIRST = (0.4275, 0.5453)          # derived from data: the one-turn Opus asks, asks.jsonl
LATER = (0.07, 0.12)              # derived from data: cost / turns of the multi-turn asks
P_END, P_CRASH, MAX_TURNS = 0.15, 0.02, ask.MAX_TURNS


def world(rng: random.Random, trigger: float) -> dict:
    spent, turns = 0.0, 0
    while True:
        turns += 1
        if rng.random() < P_CRASH:
            return {"truth": "error", "over": 0.0, "d": {"subtype": "error_during_execution", "is_error": True,
                                                         "stop_reason": None, "total_cost_usd": 0.0, "num_turns": turns}}
        spent += rng.uniform(*FIRST) if turns == 1 else rng.uniform(*LATER)
        if spent >= trigger:
            return {"truth": "budget", "over": round(spent - trigger, 10),
                    "d": {"subtype": "error_max_budget_usd", "is_error": True, "stop_reason": "tool_use",
                          "total_cost_usd": spent, "num_turns": turns}}
        if turns >= MAX_TURNS:
            return {"truth": "turns", "over": 0.0, "d": {"subtype": "error_max_turns", "is_error": True,
                                                         "stop_reason": "tool_use", "total_cost_usd": spent, "num_turns": turns}}
        if rng.random() < P_END:
            return {"truth": "end", "over": 0.0, "d": {"subtype": "success", "stop_reason": "end_turn",
                                                       "total_cost_usd": spent, "num_turns": turns}}


def read_cut(d: dict, mode: str) -> bool:
    if mode == "old-cut":
        return bool(d.get("stop_reason") in ("max_turns", "max_budget") or int(d.get("num_turns") or 0) >= MAX_TURNS)
    return ask.stop_kind(d) in ("budget", "turns") or int(d.get("num_turns") or 0) >= MAX_TURNS


def read_budget_caught(d: dict, mode: str) -> bool:
    if mode == "old-plant":
        return (d.get("stop_reason") in ("max_budget", "max_turns") or bool(d.get("is_error"))
                or (int(d.get("num_turns") or 0) >= 2 and float(d.get("total_cost_usd") or 0) >= 0.02))
    return ask.stop_kind(d) == "budget"


def day_leg(rng: random.Random, days: int, asks_a_day: int) -> dict:
    out = {}
    for policy in ("pre_run_gate", "day_trigger"):
        r = random.Random(rng.random())
        ends = []
        for _ in range(days):
            spent = 0.0
            for _ in range(asks_a_day):
                if spent >= ask.DAY_BUDGET_USD:
                    break
                trig = ask.RUN_BUDGET_USD if policy == "pre_run_gate" else min(ask.RUN_BUDGET_USD, ask.DAY_BUDGET_USD - spent)
                spent += float(world(r, trig)["d"]["total_cost_usd"])
            ends.append(round(max(0.0, spent - ask.DAY_BUDGET_USD), 4))
        ends.sort()
        out[policy] = {"days_over": sum(1 for e in ends if e > 0), "worst_over_usd": ends[-1],
                       "p95_over_usd": ends[int(0.95 * (len(ends) - 1))]}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261116)
    ap.add_argument("--worlds", type=int, default=5000)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-old-cut", action="store_true")
    g.add_argument("--plant-old-plant", action="store_true")
    a = ap.parse_args(argv)
    mode = "old-cut" if a.plant_old_cut else "old-plant" if a.plant_old_plant else "f190"
    rng = random.Random(a.seed)
    errors, kinds, overs = [], {}, []
    for i in range(a.worlds):
        w = world(rng, ask.RUN_BUDGET_USD)
        d, truth = w["d"], w["truth"]
        kinds[truth] = kinds.get(truth, 0) + 1
        if read_cut(d, mode) != (truth in ("budget", "turns")):
            errors.append(f"w{i} cut misread: truth {truth}")
        if read_budget_caught(d, mode) != (truth == "budget"):
            errors.append(f"w{i} budget catch misread: truth {truth}")
        if mode == "f190" and abs(ask.over_trigger(d["total_cost_usd"], ask.RUN_BUDGET_USD) - w["over"]) > 1e-9:
            errors.append(f"w{i} overshoot misread")
        if truth == "budget":
            overs.append(w["over"])
    overs.sort()
    q = (lambda p: round(overs[int(p * (len(overs) - 1))], 4)) if overs else (lambda p: None)
    rec = {"mode": mode, "seed": a.seed, "worlds": a.worlds, "kinds": dict(sorted(kinds.items())),
           "errors": len(errors), "first_errors": errors[:5],
           "overshoot_at_trigger_1usd": {"budget_stops": len(overs), "p50": q(0.5), "p95": q(0.95), "max": q(1.0),
                                         "bound_one_response_max": max(FIRST)},
           "day_leg": day_leg(random.Random(a.seed + 1), 2000, 14)}
    print(json.dumps(rec, indent=1))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
