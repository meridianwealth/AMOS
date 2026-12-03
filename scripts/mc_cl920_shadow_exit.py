"""R-CL920-1 step 4 gate (F246 / CL-920, session A15, 2026-12-03): the shadow EXIT for HC.arch.ruled_behaviour.

Pre-registered in research/R-CL920-ruled-behaviour-plants.md (commit c0d5ecb7) before this file existed.

The candidate rule (E-B): at each nightly session start, a proof alarm (REGRESSED or PLANT_UNAPPLICABLE) on a
commit AFTER the lens's registration raises one line per (ruling, plant) proof; the line repeats until a
reader answers; "false" stops that proof's line and is counted; "caught" adopts the change and nothing is raised
after. E-C: a declared plant whose killing test file was born on or after the plant is counted.

Planted truth is computed from each world's drawn events by a separate day-by-day formulation, never by the
rule. Pass: every plant and twin read exactly on every world of both seeds.

    py -3.14 scripts/mc_cl920_shadow_exit.py [--module adaptive_apex.health.ruled_behaviour] [--live PATH]
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import random
import re
import subprocess
import sys
from typing import Dict, List, Optional, Sequence, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

R24 = {"N": 400, "SEEDS": (920, 20261203), "DAYS": (10, 40), "RULINGS": 6, "PLANTS": 3,
       "P_ALARM": 0.12, "P_REG_COMMIT": 0.08, "P_RENEWAL": 0.12, "P_STALE": 0.15,
       "P_ANSWER": 0.6, "P_CAUGHT": 0.4, "ANSWER_LAG": (0, 5), "DECLARED": (5, 30)}
PROOF_ALARMS = ("REGRESSED", "PLANT_UNAPPLICABLE")
RECORD = os.path.join("artifacts", "mc_cl920_shadow_exit", "run1.json")


# ------------------------------------------------------------------ the candidate rule
def exit_lines(receipts: Sequence[dict], registered_at: int, answers: Dict[Tuple[str, str], Tuple[int, str]]):
    """Lines raised per day, the adoption day (or None) and the count of "false" answers.
    receipts[d] = {"commit": int, "alarms": [(ruling, plant, state), ...]}; answers[key] = (day, "caught"|"false")."""
    open_: Dict[Tuple[str, str], int] = {}
    closed: set = set()
    adopted: Optional[int] = None
    false_n = 0
    lines: List[List[Tuple[str, str]]] = []
    for d, r in enumerate(receipts):
        if adopted is not None:
            lines.append([])
            continue
        if r["commit"] > registered_at:
            for ruling, plant, state in r["alarms"]:
                k = (ruling, plant)
                if state in PROOF_ALARMS and k not in closed and k not in open_:
                    open_[k] = d
        lines.append(sorted(open_))
        for k in sorted(open_):
            a = answers.get(k)
            if a and a[0] <= d:
                del open_[k]
                closed.add(k)
                if a[1] == "caught":
                    adopted = d
                else:
                    false_n += 1
    return lines, adopted, false_n


def self_killed(declared: Sequence[Tuple[int, int]]) -> int:
    """E-C: declared plants (plant_day, killing_file_born_day) whose killing file was born on or after the plant."""
    return sum(1 for plant_day, born in declared if born >= plant_day)


# ------------------------------------------------------------------ worlds and planted truth
def world(rng: random.Random) -> dict:
    n = rng.randint(*R24["DAYS"])
    reg = rng.randint(2, 6)
    keys = [(f"R-X-{i}", f"gut:p{j}") for i in range(R24["RULINGS"]) for j in range(R24["PLANTS"])]
    receipts, kinds = [], []
    for d in range(n):
        commit = reg if (d < 2 or rng.random() < R24["P_REG_COMMIT"]) else reg + d
        alarms, kind = [], "green"
        u = rng.random()
        if u < R24["P_ALARM"]:
            kind = "alarm"
            for k in rng.sample(keys, rng.randint(1, 3)):
                alarms.append((k[0], k[1], rng.choice(PROOF_ALARMS)))
        elif u < R24["P_ALARM"] + R24["P_RENEWAL"]:
            kind = "renewal"                      # renewal stopped: not a proof state
        elif u < R24["P_ALARM"] + R24["P_RENEWAL"] + R24["P_STALE"]:
            kind = "stale"
            for k in rng.sample(keys, rng.randint(1, 4)):
                alarms.append((k[0], k[1], "STALE"))
        receipts.append({"commit": commit, "alarms": alarms})
        kinds.append(kind)
    answers = {}
    for k in keys:
        if rng.random() < R24["P_ANSWER"]:
            answers[k] = (rng.randint(0, n - 1), "caught" if rng.random() < R24["P_CAUGHT"] else "false")
    declared = [(p, p + rng.randint(-40, 3)) for p in (rng.randint(*R24["DECLARED"]) for _ in range(rng.randint(3, 12)))]
    return {"receipts": receipts, "kinds": kinds, "reg": reg, "answers": answers, "declared": declared}


def truth(w: dict):
    """The same quantities computed key by key: first eligible alarm day, answer day, adoption."""
    rec, reg, ans = w["receipts"], w["reg"], w["answers"]
    n = len(rec)
    first: Dict[Tuple[str, str], int] = {}
    for d in range(n):
        if rec[d]["commit"] <= reg:
            continue
        for ruling, plant, state in rec[d]["alarms"]:
            if state in PROOF_ALARMS:
                first.setdefault((ruling, plant), d)
    # a key's window: from its first eligible alarm to the day its answer is read (the answer is read on the
    # first day at or after both); adoption ends every window
    close = {}
    for k, d0 in first.items():
        a = ans.get(k)
        close[k] = (max(a[0], d0), a[1]) if a else None
    caught = [c[0] for c in close.values() if c and c[1] == "caught"]
    adopted = min(caught) if caught else None
    lines = []
    for d in range(n):
        if adopted is not None and d > adopted:
            lines.append([])
            continue
        lines.append(sorted(k for k, d0 in first.items() if d0 <= d and (close[k] is None or d <= close[k][0])))
    false_n = sum(1 for k, c in close.items() if c and c[1] == "false" and (adopted is None or c[0] <= adopted))
    born = sum(1 for p, b in w["declared"] if b >= p)
    return lines, adopted, false_n, born


def score(rule, seed: int) -> dict:
    rng = random.Random(seed)
    ws = [world(rng) for _ in range(R24["N"])]
    out = {k: [0, 0] for k in ("C1", "C2", "C3", "C4", "C5", "T1", "T2", "T3", "T4", "T5")}
    for w in ws:
        got_lines, got_adopt, got_false = rule["exit_lines"](w["receipts"], w["reg"], w["answers"])
        t_lines, t_adopt, t_false, t_born = truth(w)
        exact = got_lines == t_lines
        for d, kind in enumerate(w["kinds"]):
            new_got = set(got_lines[d]) - set(got_lines[d - 1] if d else [])
            if kind == "alarm" and w["receipts"][d]["commit"] > w["reg"]:
                out["C1"][1] += 1; out["C1"][0] += int(exact)
            elif kind == "alarm":
                out["T3"][1] += 1; out["T3"][0] += int(exact and not (new_got - set(t_lines[d])))
            elif kind == "renewal":
                out["T1"][1] += 1; out["T1"][0] += int(not new_got)
            elif kind == "stale":
                out["T2"][1] += 1; out["T2"][0] += int(not new_got)
        if any(len(x) for x in t_lines):
            out["C2"][1] += 1; out["C2"][0] += int(exact)
        if t_false:
            out["C3"][1] += 1; out["C3"][0] += int(got_false == t_false and exact)
        if t_adopt is not None:
            out["C4"][1] += 1; out["C4"][0] += int(got_adopt == t_adopt and exact)
        if not any(k == "alarm" for k in w["kinds"]):
            out["T4"][1] += 1; out["T4"][0] += int(not any(got_lines) and got_adopt is None)
        c5 = rule["self_killed"](w["declared"])
        older = [(p, b) for p, b in w["declared"] if b < p]
        out["C5"][1] += 1; out["C5"][0] += int(c5 == t_born)
        out["T5"][1] += 1; out["T5"][0] += int(rule["self_killed"](older) == 0)
    rate = {k: (round(v[0] / v[1], 6) if v[1] else None) for k, v in out.items()}
    return {"seed": seed, "worlds": len(ws), "counts": out, "rate": rate,
            "pass": all(v[1] > 0 and v[0] == v[1] for v in out.values())}


# ------------------------------------------------------------------ live replay (reported, not the pass)
_ALARM = re.compile(r"\[(REGRESSED|PLANT_UNAPPLICABLE)\] (R-[A-Z]+-\d+): [^\[]*?((?:gut|edit):\S+?)(?=;|\s\[|\s\|\||$)")


def live_replay(ledger: str) -> dict:
    rows = []
    with open(ledger, encoding="utf-8") as fh:
        for line in fh:
            if "HC.arch.ruled_behaviour" not in line:
                continue
            r = json.loads(line)
            if r.get("question_id") != "HC.arch.ruled_behaviour" or "WO-" in (r.get("detail") or "")[:4]:
                continue
            rows.append(r)
    rows.sort(key=lambda r: r.get("run_on", ""))
    receipts = [{"commit": 1, "alarms": [(m.group(2), m.group(3), m.group(1)) for m in _ALARM.finditer(r.get("detail") or "")]}
                for r in rows]
    lines, adopted, _ = exit_lines(receipts, 0, {})
    raised = {}
    for r, ls in zip(rows, lines):
        for k in ls:
            raised.setdefault(k, r.get("run_on"))
    return {"receipts": len(rows), "first_raised": {f"{k[0]} {k[1]}": d for k, d in raised.items()}}


def live_declared() -> dict:
    from adaptive_apex.health import ruled_behaviour as RB
    rows = RB.records(ROOT)

    def g(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.strip()
    pairs = []
    for d in RB.DECLARED:
        key = RB.declared_key(d)
        added = g("log", "--reverse", "--format=%ad", "--date=short", "-S", d.quote[:40], "--",
                  "adaptive_apex/governance/declared_plants.py", "adaptive_apex/health/ruled_behaviour.py").splitlines()
        hit = [r for r in rows if r.get("plant") == key and r.get("outcome") == "ASSERTED"]
        files = sorted({n.split("::")[0] for n in (hit[-1].get("failed") or [])}) if hit else []
        born = [g("log", "--diff-filter=A", "--format=%ad", "--date=short", "--", f).splitlines()[-1:] for f in files]
        born = [b[0] for b in born if b]
        if added and born:
            pairs.append((added[0], max(born)))
    return {"declared": len(RB.DECLARED), "read": len(pairs),
            "self_killed": sum(1 for p, b in pairs if b >= p)}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--module", default=None)
    ap.add_argument("--live", default=None, help="the live tree's data/health/harness_ledger.jsonl")
    ap.add_argument("--out", default=RECORD)
    a = ap.parse_args(argv)
    rule = {"exit_lines": exit_lines, "self_killed": self_killed}
    if a.module:
        m = importlib.import_module(a.module)
        rule = {"exit_lines": m.shadow_exit_lines, "self_killed": m.self_killed_count}
    runs = [score(rule, s) for s in R24["SEEDS"]]
    rec = {"gate": "scripts/mc_cl920_shadow_exit.py", "prereg": "c0d5ecb7", "trial": 1, "R24": R24,
           "rule": a.module or "in-gate candidate", "runs": runs, "verdict": "GREEN" if all(r["pass"] for r in runs) else "RED"}
    if a.live:
        rec["live_L1"] = live_replay(a.live)
        rec["live_L2"] = live_declared()
    if not a.module:
        from adaptive_apex.governance import gate_report
        os.makedirs(os.path.dirname(os.path.join(ROOT, a.out)), exist_ok=True)
        gate_report.write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", os.path.join(ROOT, a.out))
    print(json.dumps({"verdict": rec["verdict"], "rates": [r["rate"] for r in runs],
                      "L1": rec.get("live_L1"), "L2": rec.get("live_L2")}, indent=1))
    return 0 if rec["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
