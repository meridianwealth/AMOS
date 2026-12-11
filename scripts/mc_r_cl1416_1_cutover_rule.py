"""R-CL1416-1 gate: can the PRE-REGISTERED cutover comparison (data/prospecting/cutover_preregistration.md,
written 2026-09-01) tell a better table from a worse one at the scale our stores run at?

Pre-registration: research/R-CL1416-creation-sole-source.md section "Step 4 — pre-registration" (its commit is
cited in the results). This gate is committed ALONE after it and before any scored run.

WHAT IT DOES.
  1. Measures its inputs from the live stores, read-only (derived from data):
     * criterion (a), data-gate ready rate: `data/loop_state/bg_data_gate.json` records, one per
       instrument@interval@vendor cell. Incumbent = every record; table = records whose instrument is
       on today's `data/prospecting/targeting_table.json` (matched through
       `creation_universe_sync.row_symbols` / `lookup`, exactly).
     * criterion (b), yield per look: the timing judge's BG batches (`judgement_record.reconcile`) for
       strategies spawned in the window, final_pass over judged. Incumbent = every judged strategy;
       table = those whose instrument is on today's table.
     These are a PARTIAL, PROXY read (today's table stands in for each tick's; the window is part of
     a phase) and are NOT the cutover read the pre-registration rules. They size the simulation only.
  2. Simulates one full phase (92 days) of the pre-registered rule, shipped verbatim: cutover iff the
     table's point estimate >= the incumbent's on BOTH criteria (ties pass). The phase N per source is
     the window's N scaled to 92 days. True rates: incumbent = measured; table = incumbent x (1 + d) on
     both criteria, d in DELTAS. Binomial draws; overlap is counted for both sources (the
     pre-registration's own attribution), so the table's draws are a subset of the incumbent's.
  3. Scores the pre-registered criteria C1-C3 (the pre-registration states them; nothing here changes
     them) and prints the record through gate_report.write_record.

RED --plant-coinflip: the rule is replaced by one fair coin per phase; C1 must fail.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.prospecting.creation_universe_sync import (  # noqa: E402
    load_targeting_rows, lookup, row_symbols)

R24 = {
    "red": ["--plant-coinflip: the rule replaced by a fair coin per phase; C1 must fail"],
    "green": ["the shipped pre-registered rule (point estimates, both criteria, ties pass), scored on C1-C3"],
    "same_path": "data/prospecting/cutover_preregistration.md decision rule, verbatim; "
                 "creation_universe_sync.row_symbols / lookup; judgement_record.reconcile",
    "seeds": {"fixed": [1416, 1712], "fresh": "the run day as YYYYMMDD"},
}

PHASE_DAYS = 92          # one calendar quarter (phase_calendar.phase_of: a quarter, a priori, UNRULED)
WINDOW_DAYS = 71         # 2026-10-01 .. 2026-12-11, the part of 2026-Q4 on record
PHASES = 2000            # simulated phases per (seed, delta)
DELTAS = (-0.20, -0.10, 0.0, 0.10, 0.20)


def measure(live: pathlib.Path, start: str, end: str) -> dict:
    rows = load_targeting_rows(str(live / "data" / "prospecting" / "targeting_table.json"))
    on_table = {k: True for r in rows if r.get("instrument")
                for k in row_symbols(str(r["instrument"]), r.get("venue"))}
    gate = json.loads((live / "data" / "loop_state" / "bg_data_gate.json").read_text(encoding="utf-8"))
    rec = gate.get("records", {})
    inc_a = [bool(v.get("ready")) for v in rec.values()]
    tab_a = [bool(v.get("ready")) for k, v in rec.items()
             if lookup(on_table, k.split("@", 1)[0]) is not None]

    from adaptive_apex.prospecting.handoff import spawned_strategies
    from adaptive_apex.research import judgement_record as JR
    from adaptive_apex.research import loop_record as LR
    state = live / "data" / "loop_state"
    pool = live / "data" / "trials" / "kc4_pool.jsonl"
    record = JR.reconcile(pool=pool, passes=state / "bg_passes.jsonl",
                          failures=state / "bg_failures.jsonl", events=state / LR.EVENTS_BASENAME)
    spawned = {s["strategy_id"]: s for s in spawned_strategies(pool)}
    inc_b, tab_b = [], []
    for batch, r in record.items():
        if r.get("judge") != JR.TIMING or not batch.startswith(JR.PREFIX):
            continue
        s = spawned.get(batch[len(JR.PREFIX):])
        if s is None or not (start <= s["date"] <= end):
            continue
        if r.get("status") not in (JR.ROW, JR.SUMMARY_ONLY) or r.get("final_pass") is None:
            continue
        ok = bool(r["final_pass"])
        inc_b.append(ok)
        if lookup(on_table, s["instrument"]) is not None:
            tab_b.append(ok)

    def rate(xs):
        return (sum(xs) / len(xs)) if xs else None
    return {"table_rows": len(rows), "gate_run_on": gate.get("run_on"), "window": [start, end],
            "a": {"inc_n": len(inc_a), "inc_rate": rate(inc_a), "tab_n": len(tab_a), "tab_rate": rate(tab_a)},
            "b": {"inc_n": len(inc_b), "inc_rate": rate(inc_b), "tab_n": len(tab_b), "tab_rate": rate(tab_b)}}


def _binom(rng, n: int, p: float) -> int:
    return int(rng.binomial(n, p)) if n > 0 else 0


def _phase_n(n_window: int, crit: str) -> int:
    # (a) is a per-cell verdict re-read each tick; the pre-registration counts instruments the gate
    # examined over the phase, so its N is the cell count, not scaled. (b) accrues per spawn.
    return n_window if crit == "a" else max(1, round(n_window * PHASE_DAYS / WINDOW_DAYS))


def simulate(m: dict, seed: int, coinflip: bool) -> dict:
    import numpy as np
    rng = np.random.default_rng(seed)
    out = {}
    for d in DELTAS:
        cut = 0
        for _ in range(PHASES):
            if coinflip:
                cut += rng.random() < 0.5
                continue
            ok = True
            for c in ("a", "b"):
                p_inc = m[c]["inc_rate"]
                p_tab = min(1.0, max(0.0, p_inc * (1 + d)))
                n_tab = _phase_n(m[c]["tab_n"], c)
                n_rest = _phase_n(m[c]["inc_n"], c) - n_tab
                k_tab = _binom(rng, n_tab, p_tab)
                k_rest = _binom(rng, max(0, n_rest), p_inc)
                r_tab = k_tab / n_tab
                r_inc = (k_tab + k_rest) / (n_tab + max(0, n_rest))   # overlap counts for both
                ok = ok and (r_tab >= r_inc)
            cut += ok
        out[f"{d:+.2f}"] = cut / PHASES
    return out


def criteria(p: dict) -> dict:
    # C1-C3 are stated in the pre-registration, verbatim in substance:
    #  C1 discrimination: P(cutover | table 20% worse on both) <= 0.05
    #  C2 power:          P(cutover | table 20% better on both) >= 0.80
    #  C3 the equal case: P(cutover | equal) is REPORTED, with no threshold (it is the rule's own tie policy)
    return {"C1": p["-0.20"] <= 0.05, "C2": p["+0.20"] >= 0.80}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True, help="the live tree's root (stores read-only)")
    ap.add_argument("--fresh", type=int, required=True, help="the run day as YYYYMMDD")
    ap.add_argument("--start", default="2026-10-01")
    ap.add_argument("--end", default="2026-12-11")
    ap.add_argument("--plant-coinflip", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    m = measure(pathlib.Path(a.live), a.start, a.end)
    seeds = R24["seeds"]["fixed"] + [a.fresh]
    per = []
    for s in seeds:
        p = simulate(m, s, a.plant_coinflip)
        per.append({"seed": s, "p_cutover": p, "criteria": criteria(p)})
    if a.plant_coinflip:
        outcome = "RED-AS-EXPECTED" if any(not x["criteria"]["C1"] for x in per) else "RED-MISSED"
    else:
        outcome = "PASS" if all(all(x["criteria"].values()) for x in per) else "FAIL"
    out = {"gate": "mc_r_cl1416_1_cutover_rule", "measured": m, "phase_days": PHASE_DAYS,
           "window_days": WINDOW_DAYS, "phases": PHASES, "deltas": list(DELTAS), "seeds": seeds,
           "r24": R24, "per_seed": per, "outcome": outcome,
           "run_on": _dt.date(a.fresh // 10000, a.fresh // 100 % 100, a.fresh % 100).isoformat()}
    text = json.dumps(out, indent=1, sort_keys=True) + "\n"
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        write_record(text, a.out)
    print(json.dumps({"outcome": outcome, "measured": m,
                      "per_seed": [{x["seed"]: x["p_cutover"]} for x in per]}))
    return 0 if outcome in ("PASS", "RED-AS-EXPECTED") else 1


if __name__ == "__main__":
    raise SystemExit(main())
