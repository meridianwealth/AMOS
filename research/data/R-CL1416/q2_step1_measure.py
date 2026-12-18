"""R-CL1416-1 Q2, step 1: what does criterion (b) of the 2026-09-01 cutover pre-registration measure on
our stores, and how much power does each reading of it carry?

Read-only over the live tree's stores. Usage:
    py -3.14 research/data/R-CL1416/q2_step1_measure.py --live <live root> --start 2026-10-01 --end 2026-12-18

(b), as the pre-registration words it: "Edge-screen episodes on each source's candidates that found edge
concentration meeting the screen's own recorded threshold, divided by episodes run. Measured from the trial
registry + edge-screen records."

Two readings are measured side by side:
  b_judge  - what gate d4d10c95 used: the timing judge's final_pass over judged strategies
             (judgement_record.reconcile), the reading under which C2 failed.
  b_screen - the words: RESOLVED `SCREEN-` episode trials in data/trials/kc4_pool.jsonl, present over run.
             Two screen versions resolve in the window: the sign rule ("edge present ..."/"edge absent ...")
             and the calibrated screen (CL-22 / R-CL22-1: "p=... edge present at level 0.050" / "... edge
             absent at level ..."). Each is counted, and split, because the screen changed mid-phase.
Instrument matched to today's targeting table through creation_universe_sync.row_symbols / lookup (stated
proxy: today's table stands in for each tick's; the fabric keeps no table history).

Also prints, per reading, the per-source N a one-sided two-proportion z test needs to tell a table 20% better
(relative) from the incumbent at alpha 0.05 with power 0.80 (normal approximation; chosen a priori, the
textbook formula, Fleiss, Levin and Paik 2003, ch. 4).
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from adaptive_apex.prospecting.creation_universe_sync import (  # noqa: E402
    load_targeting_rows, lookup, row_symbols)


def verdict(summary: str):
    """'present', 'absent' or None, from a RESOLVED screen trial's result_summary."""
    s = summary or ""
    if s.startswith("p="):
        if " edge present at level" in s:
            return "present", "calibrated"
        if " edge absent at level" in s:
            return "absent", "calibrated"
        return None, "calibrated"
    if s.startswith("edge present"):
        return "present", "sign"
    if s.startswith("edge absent"):
        return "absent", "sign"
    return None, "other"


def n_needed(p0: float, rel: float = 0.20, z_a: float = 1.6449, z_b: float = 0.8416) -> float:
    p1 = min(0.999999, p0 * (1 + rel))
    pbar = (p0 + p1) / 2
    num = (z_a * math.sqrt(2 * pbar * (1 - pbar)) + z_b * math.sqrt(p0 * (1 - p0) + p1 * (1 - p1))) ** 2
    return num / (p1 - p0) ** 2


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--start", default="2026-10-01")
    ap.add_argument("--end", required=True)
    a = ap.parse_args(argv)
    live = pathlib.Path(a.live)
    rows = load_targeting_rows(str(live / "data" / "prospecting" / "targeting_table.json"))
    on_table = {k: True for r in rows if r.get("instrument")
                for k in row_symbols(str(r["instrument"]), r.get("venue"))}

    # b_screen: the pre-registration's words
    screen = {}
    with open(live / "data" / "trials" / "kc4_pool.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if '"SCREEN-' not in line or '"RESOLVED"' not in line:
                continue
            r = json.loads(line)
            if r.get("event") != "RESOLVED" or not str(r.get("trial_id", "")).startswith("SCREEN-"):
                continue
            d = str(r.get("date", ""))[:10]
            if not (a.start <= d <= a.end):
                continue
            v, ver = verdict(str(r.get("result_summary") or ""))
            inst = str(r.get("instrument_bar_size") or "").split(" ")[0]
            screen[r["trial_id"]] = (v, ver, inst, d)
    out = {"window": [a.start, a.end], "table_rows": len(rows), "b_screen": {}}
    for ver in ("all", "sign", "calibrated"):
        sel = [x for x in screen.values() if x[0] is not None and (ver == "all" or x[1] == ver)]
        tab = [x for x in sel if lookup(on_table, x[2]) is not None]
        pres = lambda xs: sum(1 for x in xs if x[0] == "present")
        out["b_screen"][ver] = {
            "inc_n": len(sel), "inc_present": pres(sel),
            "inc_rate": round(pres(sel) / len(sel), 4) if sel else None,
            "tab_n": len(tab), "tab_present": pres(tab),
            "tab_rate": round(pres(tab) / len(tab), 4) if tab else None}
    out["b_screen"]["unclassified"] = sum(1 for x in screen.values() if x[0] is None)

    # b_judge: what gate d4d10c95 used
    from adaptive_apex.prospecting.handoff import spawned_strategies
    from adaptive_apex.research import judgement_record as JR
    from adaptive_apex.research import loop_record as LR
    state = live / "data" / "loop_state"
    pool = live / "data" / "trials" / "kc4_pool.jsonl"
    record = JR.reconcile(pool=pool, passes=state / "bg_passes.jsonl",
                          failures=state / "bg_failures.jsonl", events=state / LR.EVENTS_BASENAME)
    spawned = {s["strategy_id"]: s for s in spawned_strategies(pool)}
    inc, tab = [], []
    for batch, r in record.items():
        if r.get("judge") != JR.TIMING or not batch.startswith(JR.PREFIX):
            continue
        s = spawned.get(batch[len(JR.PREFIX):])
        if s is None or not (a.start <= s["date"] <= a.end):
            continue
        if r.get("status") not in (JR.ROW, JR.SUMMARY_ONLY) or r.get("final_pass") is None:
            continue
        inc.append(bool(r["final_pass"]))
        if lookup(on_table, s["instrument"]) is not None:
            tab.append(bool(r["final_pass"]))
    out["b_judge"] = {"inc_n": len(inc), "inc_pass": sum(inc),
                      "inc_rate": round(sum(inc) / len(inc), 5) if inc else None,
                      "tab_n": len(tab), "tab_pass": sum(tab),
                      "tab_rate": round(sum(tab) / len(tab), 5) if tab else None}

    out["n_needed_per_source_for_20pct"] = {
        "b_judge": round(n_needed(out["b_judge"]["inc_rate"])) if out["b_judge"]["inc_rate"] else None,
        "b_screen_all": round(n_needed(out["b_screen"]["all"]["inc_rate"])),
        "b_screen_calibrated": (round(n_needed(out["b_screen"]["calibrated"]["inc_rate"]))
                                if out["b_screen"]["calibrated"]["inc_rate"] else None)}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
