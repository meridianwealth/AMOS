"""R-CL1416-1 Q2 gate: with criterion (b) read by the 2026-09-01 pre-registration's WORDS (edge-screen
episodes, present over run), can the pre-registered cutover rule tell a better table from a worse one at our
scale, and does the mid-phase screen change bias the read?

Pre-registration: research/R-CL1416-2-cutover-power.md section 4 (fca84d24). This gate is committed ALONE after
it and before any scored run. The rule and C1-C3 are gate d4d10c95's (scripts/mc_r_cl1416_1_cutover_rule.py),
kept. Only the reading of (b) differs.

WHAT IT DOES.
  1. Measures its inputs from the live stores, read-only (derived from data):
     * (a) exactly as d4d10c95: `data/loop_state/bg_data_gate.json` records.
     * (b) `data/trials/kc4_pool.jsonl` RESOLVED `SCREEN-` episodes from --start to the run day, per screen
       version (sign rule; calibrated screen, CL-22), incumbent = every episode, table = episodes whose
       instrument is on today's targeting table (row_symbols / lookup). Stated proxy: today's table stands in
       for each tick's.
  2. Simulates one 92-day phase per draw. True rates: incumbent = measured, per criterion and per version;
     table = incumbent x (1 + d). Binomial draws, with overlap counted for both sources. Two reads of (b) on the
     SAME draws:
       R-pooled: present over run, pooled across versions per source (Q-0);
       R-std:    per-version rates weighted by the INCUMBENT's version mix (Q-4, direct standardisation).
  3. Scores C1 (d=-0.20 cutover <= 0.05) and C2 (d=+0.20 cutover >= 0.80) on every seed, reports C3 (d=0), and
     C4: the (b) leg alone at d=0 with each source's measured version mix; R-std must land within 0.05 of 0.5.

RED --plant-judge: (b) is the timing judge's final_pass (d4d10c95's reading); C2 must FAIL on every seed.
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
    "red": ["--plant-judge: (b) read as the timing judge's final_pass, gate d4d10c95's reading; C2 must fail"],
    "green": ["(b) by the pre-registration's words, R-pooled and R-std, scored on C1-C4"],
    "same_path": "data/prospecting/cutover_preregistration.md decision rule, verbatim; "
                 "creation_universe_sync.row_symbols / lookup; kc4_pool RESOLVED SCREEN- trials",
    "seeds": {"fixed": [1416, 1712], "fresh": "the run day as YYYYMMDD"},
}

PHASE_DAYS = 92
PHASES = 2000
DELTAS = (-0.20, -0.10, 0.0, 0.10, 0.20)
VERSIONS = ("sign", "calibrated")


def verdict(summary: str):
    """('present'|'absent'|None, version) from a RESOLVED screen trial's result_summary."""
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


def measure(live: pathlib.Path, start: str, end: str, judge: bool) -> dict:
    rows = load_targeting_rows(str(live / "data" / "prospecting" / "targeting_table.json"))
    on_table = {k: True for r in rows if r.get("instrument")
                for k in row_symbols(str(r["instrument"]), r.get("venue"))}
    gate = json.loads((live / "data" / "loop_state" / "bg_data_gate.json").read_text(encoding="utf-8"))
    rec = gate.get("records", {})
    inc_a = [bool(v.get("ready")) for v in rec.values()]
    tab_a = [bool(v.get("ready")) for k, v in rec.items()
             if lookup(on_table, k.split("@", 1)[0]) is not None]
    a = {"inc_n": len(inc_a), "inc_rate": sum(inc_a) / len(inc_a),
         "tab_n": len(tab_a), "tab_rate": (sum(tab_a) / len(tab_a)) if tab_a else None}

    b = {v: {"inc_n": 0, "inc_k": 0, "tab_n": 0, "tab_k": 0} for v in VERSIONS}
    with open(live / "data" / "trials" / "kc4_pool.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if '"SCREEN-' not in line or '"RESOLVED"' not in line:
                continue
            r = json.loads(line)
            if r.get("event") != "RESOLVED" or not str(r.get("trial_id", "")).startswith("SCREEN-"):
                continue
            if not (start <= str(r.get("date", ""))[:10] <= end):
                continue
            v, ver = verdict(str(r.get("result_summary") or ""))
            if v is None or ver not in b:
                continue
            inst = str(r.get("instrument_bar_size") or "").split(" ")[0]
            b[ver]["inc_n"] += 1
            b[ver]["inc_k"] += v == "present"
            if lookup(on_table, inst) is not None:
                b[ver]["tab_n"] += 1
                b[ver]["tab_k"] += v == "present"
    for ver in VERSIONS:
        x = b[ver]
        x["inc_rate"] = x["inc_k"] / x["inc_n"] if x["inc_n"] else None
        x["tab_rate"] = x["tab_k"] / x["tab_n"] if x["tab_n"] else None

    out = {"table_rows": len(rows), "window": [start, end], "a": a, "b": b}
    if judge:
        sys.path.insert(0, str(ROOT / "scripts"))
        import mc_r_cl1416_1_cutover_rule as G1
        out["b_judge"] = G1.measure(live, start, end)["b"]
    return out


def _binom(rng, n: int, p: float) -> int:
    return int(rng.binomial(n, min(1.0, max(0.0, p)))) if n > 0 else 0


def simulate(m: dict, seed: int, window_days: int, plant_judge: bool) -> dict:
    import numpy as np
    rng = np.random.default_rng(seed)
    scale = PHASE_DAYS / window_days
    res = {"R-pooled": {}, "R-std": {}}
    c4 = {"R-pooled": 0, "R-std": 0}
    wsum = sum(m["b"][v]["inc_n"] for v in VERSIONS)
    w = {v: m["b"][v]["inc_n"] / wsum for v in VERSIONS}
    for d in DELTAS:
        cut = {"R-pooled": 0, "R-std": 0}
        for _ in range(PHASES):
            # (a): identical to d4d10c95 (cell count, not scaled)
            p_inc = m["a"]["inc_rate"]
            n_tab, n_rest = m["a"]["tab_n"], m["a"]["inc_n"] - m["a"]["tab_n"]
            k_tab = _binom(rng, n_tab, p_inc * (1 + d))
            k_rest = _binom(rng, n_rest, p_inc)
            a_ok = (k_tab / n_tab) >= (k_tab + k_rest) / (n_tab + n_rest)
            if plant_judge:
                jb = m["b_judge"]
                nt = max(1, round(jb["tab_n"] * scale))
                nr = max(0, round(jb["inc_n"] * scale) - nt)
                kt = _binom(rng, nt, jb["inc_rate"] * (1 + d))
                kr = _binom(rng, nr, jb["inc_rate"])
                b_ok = (kt / nt) >= (kt + kr) / (nt + nr)
                for r in cut:
                    cut[r] += a_ok and b_ok
                continue
            kt, nt, ki, ni = {}, {}, {}, {}
            for v in VERSIONS:
                x = m["b"][v]
                nt[v] = max(1, round(x["tab_n"] * scale))
                ni[v] = max(nt[v], round(x["inc_n"] * scale))
                kt[v] = _binom(rng, nt[v], x["inc_rate"] * (1 + d))
                ki[v] = kt[v] + _binom(rng, ni[v] - nt[v], x["inc_rate"])
            pooled = (sum(kt.values()) / sum(nt.values())) >= (sum(ki.values()) / sum(ni.values()))
            std = (sum(w[v] * kt[v] / nt[v] for v in VERSIONS)
                   >= sum(w[v] * ki[v] / ni[v] for v in VERSIONS))
            cut["R-pooled"] += a_ok and pooled
            cut["R-std"] += a_ok and std
            if d == 0.0:
                c4["R-pooled"] += pooled
                c4["R-std"] += std
        for r in cut:
            res[r][f"{d:+.2f}"] = cut[r] / PHASES
    return {"p_cutover": res, "c4_b_leg_pass_at_equal": {r: c4[r] / PHASES for r in c4}}


def criteria(sim: dict, plant_judge: bool) -> dict:
    out = {}
    for r, p in sim["p_cutover"].items():
        c = {"C1": p["-0.20"] <= 0.05, "C2": p["+0.20"] >= 0.80}
        if r == "R-std" and not plant_judge:
            c["C4"] = abs(sim["c4_b_leg_pass_at_equal"]["R-std"] - 0.5) <= 0.05
        out[r] = c
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True, help="the live tree's root (stores read-only)")
    ap.add_argument("--fresh", type=int, required=True, help="the run day as YYYYMMDD")
    ap.add_argument("--start", default="2026-10-01")
    ap.add_argument("--plant-judge", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    run_on = _dt.date(a.fresh // 10000, a.fresh // 100 % 100, a.fresh % 100)
    end = run_on.isoformat()
    window_days = (run_on - _dt.date.fromisoformat(a.start)).days + 1
    m = measure(pathlib.Path(a.live), a.start, end, a.plant_judge)
    seeds = R24["seeds"]["fixed"] + [a.fresh]
    per = []
    for s in seeds:
        sim = simulate(m, s, window_days, a.plant_judge)
        per.append({"seed": s, **sim, "criteria": criteria(sim, a.plant_judge)})
    if a.plant_judge:
        outcome = ("RED-AS-EXPECTED" if all(not x["criteria"]["R-pooled"]["C2"] for x in per)
                   else "RED-MISSED")
    else:
        reads = {r: all(all(x["criteria"][r].values()) for x in per) for r in ("R-pooled", "R-std")}
        outcome = {"R-pooled": "PASS" if reads["R-pooled"] else "FAIL",
                   "R-std": "PASS" if reads["R-std"] else "FAIL"}
    out = {"gate": "mc_r_cl1416_2_b_reading", "measured": m, "phase_days": PHASE_DAYS,
           "window_days": window_days, "phases": PHASES, "deltas": list(DELTAS), "seeds": seeds,
           "r24": R24, "per_seed": per, "outcome": outcome, "run_on": end}
    text = json.dumps(out, indent=1, sort_keys=True) + "\n"
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        write_record(text, a.out)
    print(json.dumps({"outcome": outcome, "per_seed": [
        {"seed": x["seed"], "p": x["p_cutover"], "c4": x["c4_b_leg_pass_at_equal"],
         "crit": x["criteria"]} for x in per]}, indent=1))
    if a.plant_judge:
        return 0 if outcome == "RED-AS-EXPECTED" else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
