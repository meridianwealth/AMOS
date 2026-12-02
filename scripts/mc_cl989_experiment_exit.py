"""R-CL989 step 4 gate (F263 / CL-989, session A15): does an experiment-exit register raise each ruled
experiment's exit exactly when it is due, and compute its summary from its own store?

Pre-registration: research/R-CL989-experiment-exit.md section 13 (commit 48226413), written before this file.
The candidate functions live HERE until the build; `--module` imports the built
`adaptive_apex/governance/experiment_exits.py` instead, and must read identical (the build's proof).

    py -3.14 scripts/mc_cl989_experiment_exit.py [--module] [--live]

Prints to stdout only; writes nothing.
"""
from __future__ import annotations

import argparse
import datetime as dt
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

R24 = {"N": 400, "SEEDS": (989, 20261202), "START": ("2026-10-01", "2026-11-30"), "WINDOW": (1, 14),
       "RUN_OFFSET": (-5, 30), "RUNS": (0, 40), "P_FINISHED": 0.9, "COST": (0.01, 0.10),
       "BARS": {"C3": 0.10, "C4": 0.05, "C5": 0.50, "C6": 0.05},
       "TRIAL": 2,
       "red": ["P1 NEVER-FIRES: a due() that never fires (the status quo E0) must fail C3",
               "P2 BARE-MENTION: a disposition matcher that clears on the id without RULED must fail C4",
               "P3 DOUBLE-COUNT: a summary counting the reserved and the finished row both must fail C5",
               "P4 DESCRIBES-RULE: trial 1's paragraph rule, cleared by a note describing the rule, must fail C6"],
       "green": ["the candidate (and, with --module, the built experiment_exits) agrees with planted truth on every world"],
       "same_path": ("plants and twin read the SAME worlds (world(), one rng per seed) and the same end_day; a plant "
                     "replaces only due(), disposed() or spend()"),
       "seeds": {"fixed": [989], "fresh": [20261202]}}
EX_ID = "EX-PLANTED"


# ---- the candidate (moved verbatim into the module at the build) -------------------------------------------
def disposed(ledger_text: str, ex_id: str) -> bool:
    """A disposition is the id IMMEDIATELY followed by RULED ("<id> RULED by Hussain: <verdict>"). Amended
    2026-12-02 (trial 2): the first rule, id and RULED anywhere in one paragraph, was cleared by addendum 1526's
    own description of the rule (found at the live replay; plant P4)."""
    return re.search(r"(?<![\w-])" + re.escape(ex_id) + r"\s+RULED\b", ledger_text or "") is not None


def end_day(start: str, window_days: int) -> str:
    return (dt.date.fromisoformat(start) + dt.timedelta(days=window_days)).isoformat()


def is_due(start, window_days: int, run_on: str, ledger_text: str, ex_id: str) -> bool:
    if not start:
        return False
    return run_on >= end_day(start, window_days) and not disposed(ledger_text, ex_id)


def spend(rows, expected: float) -> float:
    """Each run once: its finished cost, else the reservation (coordinator_figure_check.spent's rule)."""
    runs = {}
    for r in rows:
        rid = r.get("run_id")
        if not rid:
            continue
        if r.get("act") == "reserved":
            runs.setdefault(rid, None)
        elif r.get("act") in ("checked", "failed"):
            c = r.get("cost_usd")
            runs[rid] = float(c) if isinstance(c, (int, float)) else expected
    return round(sum(expected if c is None else c for c in runs.values()), 6)


# ---- plants -------------------------------------------------------------------------------------------------
def p1_due(*a, **k):
    return False


def p2_disposed(ledger_text, ex_id):
    return ex_id in (ledger_text or "")


def p4_disposed(ledger_text, ex_id):
    """Trial 1's rule: the id and RULED anywhere in one paragraph."""
    return any(ex_id in p and "RULED" in p for p in (ledger_text or "").split("\n\n"))


def p3_spend(rows, expected):
    return round(sum(float(r.get("cost_usd") or expected) for r in rows if r.get("run_id")), 6)


# ---- worlds -------------------------------------------------------------------------------------------------
def world(rng: random.Random):
    a, b = (dt.date.fromisoformat(x) for x in R24["START"])
    start = (a + dt.timedelta(days=rng.randint(0, (b - a).days))).isoformat()
    window = rng.randint(*R24["WINDOW"])
    run_on = (dt.date.fromisoformat(start) + dt.timedelta(days=rng.randint(*R24["RUN_OFFSET"]))).isoformat()
    rows, truth_spend = [], 0.0
    for i in range(rng.randint(*R24["RUNS"])):
        rid = f"r{i}"
        rows.append({"act": "reserved", "run_id": rid, "on": start})
        if rng.random() < R24["P_FINISHED"]:
            c = round(rng.uniform(*R24["COST"]), 6)
            rows.append({"act": "checked", "run_id": rid, "cost_usd": c, "on": start})
            truth_spend += c
        else:
            truth_spend += 0.046
    kind = rng.choice(("none", "ruled", "mention", "describes"))
    ledger = {"none": "## Addendum 1\n\nnothing here.",
              "ruled": f"## Addendum 1\n\n*Dated note* {EX_ID} RULED by Hussain: keep, window 7 days.",
              "mention": f"## Addendum 1\n\n{EX_ID} is due and was raised to the coordinator.",
              "describes": (f"## Addendum 1\n\nThe register declares `{EX_ID}`; a line clears when a ledger "
                            f"paragraph names the id AND says RULED.")}[kind]
    due = run_on >= end_day(start, window) and kind != "ruled"
    return dict(start=start, window=window, run_on=run_on, rows=rows, ledger=ledger, truth_due=due,
                truth_spend=round(truth_spend, 6))


def score(seed: int, impl) -> dict:
    rng = random.Random(seed)
    ws = [world(rng) for _ in range(R24["N"])]
    n = len(ws)

    def due_with(dfn, disp):
        return [(dfn(w["start"], w["window"], w["run_on"], w["ledger"], EX_ID) if disp is None
                 else (w["run_on"] >= end_day(w["start"], w["window"]) and not disp(w["ledger"], EX_ID)))
                for w in ws]

    healthy = due_with(impl["is_due"], None)
    c1 = sum(h == w["truth_due"] for h, w in zip(healthy, ws)) / n
    c2 = sum(abs(impl["spend"](w["rows"], 0.046) - w["truth_spend"]) < 1e-9 for w in ws) / n
    p1 = due_with(p1_due, None)
    c3 = sum(x != w["truth_due"] for x, w in zip(p1, ws)) / n
    p2 = due_with(None, p2_disposed)
    c4 = sum(x != w["truth_due"] for x, w in zip(p2, ws)) / n
    c5 = sum(abs(p3_spend(w["rows"], 0.046) - w["truth_spend"]) > 1e-9 for w in ws) / n
    p4 = due_with(None, p4_disposed)
    c6 = sum(x != w["truth_due"] for x, w in zip(p4, ws)) / n
    ok = (c1 == 1.0 and c2 == 1.0 and c3 >= R24["BARS"]["C3"] and c4 >= R24["BARS"]["C4"]
          and c5 >= R24["BARS"]["C5"] and c6 >= R24["BARS"]["C6"])
    return dict(seed=seed, C1=c1, C2=c2, C3=c3, C4=c4, C5=c5, C6=c6, ok=ok,
                share_due=sum(w["truth_due"] for w in ws) / n)


def live(run_on: str) -> None:
    from adaptive_apex.governance import experiment_exits as EE, live_root
    live_dir = live_root.live_root(str(ROOT))
    ledger = (ROOT / "MILESTONE_LEDGER.md").read_text(encoding="utf-8", errors="replace")
    for d in EE.due(run_on, live_dir, ledger):
        print("LIVE DUE", d.ex_id, "ended", d.ended, "days over", d.days_over, "|", d.summary)
    print("LIVE CENSUS undeclared:", EE.census(str(ROOT)))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--module", action="store_true")
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    impl = {"is_due": is_due, "spend": spend}
    if a.module:
        from adaptive_apex.governance import experiment_exits as EE
        impl = {"is_due": EE.is_due, "spend": EE.spend}
    res = [score(s, impl) for s in R24["SEEDS"]]
    for r in res:
        print(r)
    green = all(r["ok"] for r in res)
    print("GATE", "GREEN" if green else "RED", "(module)" if a.module else "(candidate)")
    if a.live:
        live("2026-12-02")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
