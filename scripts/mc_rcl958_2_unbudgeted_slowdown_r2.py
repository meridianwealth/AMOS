"""MC gate (a replay) for R-CL958-2 (F74 / CL-958, Q2): is the load-only four's 0 of n release finishes probable under
the slowdown UNBUDGETED gates have suffered in the release lane since 2026-11-20?

Pre-registered in research/R-CL958-2-never-green-timeouts-four-steps.md, section "4. Step 4a — pre-registration
(committed before the gate script exists)", commit 5b4b27ed, and RE-REGISTERED in section "4b. Step 4a (round 2)",
commit 272bda6f, before this file was written: round 1's file with the R24 seeds in dict form, plus a print that
compares this run with round 1's printed run. Read only: it reads
data/governance/gate_verdicts.jsonl of the LIVE tree (governance/live_root), rows dated through 2026-11-30.

U = unbudgeted gates, not the nine, with >= 5 finished release runs through 2026-11-19; baseline = their median
seconds; R = post-period (2026-11-20..30) release-run seconds / baseline, TIMEOUT = infinity. For each of the four:
p = share of R <= 900 / solo; P(0 of n) = (1 - p)^n; joint P = product. DECISION: joint P >= 0.05 -> CONTENTION;
else LANE-SPECIFIC. PLANTS: P-FAST (solo 100 s, 14 unfinished: P < 0.05), P-SLOW (solo 5000 s, 14 unfinished:
P >= 0.95), P-EXCLUDED, P-POPULATED (U >= 30 gates, R >= 300 runs).

    py -3.14 scripts/mc_rcl958_2_unbudgeted_slowdown.py
"""
from __future__ import annotations

import json
import math
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": ["P-FAST: a synthetic gate with solo 100 s and 14 unfinished runs reads P < 0.05"],
    "green": "P-SLOW: a synthetic gate with solo 5000 s and 14 unfinished runs reads P >= 0.95",
    "same_path": "one replay of one snapshot; every gate's P from the same pooled distribution R",
    "decision": "joint P(0 finishes) >= 0.05 -> CONTENTION (CL-946); < 0.05 -> LANE-SPECIFIC (owners)",
    "seeds": {"fixed": "none: a deterministic replay of gate_verdicts.jsonl rows through 2026-11-30",
              "fresh": "not applicable: a later snapshot is the fresh leg"},
}
NINE = ("mc_cl245_weekly_cadence", "mc_cl490_whole_window", "mc_cl616_robust_szz", "mc_cl880_forward_label",
        "mc_cl894_world_inputs", "mc_f12_station_four_step", "mc_f12_station_refined", "mc_f12_station_rejudge",
        "mc_meta_plants_fire")
FOUR = {"mc_cl245_weekly_cadence": 810.5, "mc_f12_station_four_step": 869.9,
        "mc_f12_station_refined": 843.5, "mc_f12_station_rejudge": 507.1}
PRE_END, POST_START, POST_END = "2026-11-19", "2026-11-20", "2026-11-30"
DEFAULT_S, BAR = 900.0, 0.05
#: round 1's printed run (af6ba8f0, uncommitted results, declared in section 4b): joint P and per-gate P(0 of n)
ROUND1 = {"joint_p": 0.000412, "mc_f12_station_four_step": 0.527, "mc_f12_station_refined": 0.411,
          "mc_f12_station_rejudge": 0.0019}


def stem(g: str) -> str:
    return Path(g or "").name[:-3] if (g or "").endswith(".py") else ""


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    from adaptive_apex.governance import release_gates as RG
    from adaptive_apex.governance.live_root import live_root
    utf8_stdio()
    store = Path(live_root()) / "data" / "governance" / "gate_verdicts.jsonl"
    rows = []
    with open(store, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("source") == "release_gate" and (r.get("date") or "") <= POST_END:
                    rows.append(r)
    budgeted = {stem(g) for g in RG.GATE_BUDGETS_S}
    pre, post = {}, {}
    for r in rows:
        g, d = stem(r.get("gate")), r.get("date") or ""
        if not g:
            continue
        if d <= PRE_END and r["verdict"] in ("GREEN", "RED") and r.get("seconds"):
            pre.setdefault(g, []).append(float(r["seconds"]))
        elif POST_START <= d <= POST_END:
            post.setdefault(g, []).append(r)
    U = {g: statistics.median(v) for g, v in pre.items()
         if len(v) >= 5 and g not in budgeted and g not in NINE}
    R = []
    for g, base in U.items():
        for r in post.get(g, []):
            if r["verdict"] in ("GREEN", "RED") and r.get("seconds"):
                R.append(float(r["seconds"]) / base)
            elif r["verdict"] == "TIMEOUT":
                R.append(math.inf)
    n_R = len(R)

    def p_finish(solo: float) -> float:
        return sum(x <= DEFAULT_S / solo for x in R) / n_R if n_R else float("nan")

    def p_zero(solo: float, n: int) -> float:
        return (1 - p_finish(solo)) ** n

    plants = {
        "P-FAST": p_zero(100.0, 14) < BAR,
        "P-SLOW": p_zero(5000.0, 14) >= 0.95,
        "P-EXCLUDED": not any(g in U for g in NINE) and not any(g in U for g in budgeted),
        "P-POPULATED": len(U) >= 30 and n_R >= 300,
    }
    finite = sorted(x for x in R if math.isfinite(x))
    q = statistics.quantiles(finite, n=10) if len(finite) >= 10 else []
    print(f"U {len(U)} gates; R {n_R} post-period runs ({n_R - len(finite)} TIMEOUT); finished-ratio median "
          f"{statistics.median(finite):.2f} p90 {q[8]:.2f}" if q else f"U {len(U)}; R {n_R}")
    joint, per = 1.0, {}
    for g, solo in FOUR.items():
        runs = post.get(g, [])
        n = len(runs)
        fin = sum(r["verdict"] in ("GREEN", "RED") for r in runs)
        allrec = sum(1 for r in rows if stem(r.get("gate")) == g)
        pf = p_finish(solo)
        pz = (1 - pf) ** n if fin == 0 else None
        per[g] = {"solo": solo, "post_runs": n, "post_finished": fin, "all_release_runs": allrec,
                  "p_finish_900": pf, "p_zero": pz}
        if pz is not None:
            joint *= pz
        print(f"  {g}: solo {solo} s, post-period release runs {n} (finished {fin}; all release runs {allrec}); "
              f"p(finish <= 900 s) {pf:.3f}; P(0 of {n}) {pz if pz is None else f'{pz:.3g}'}")
    print(f"plants {plants}")
    record = {"gate": "mc_rcl958_2_unbudgeted_slowdown", "R24": R24, "U_gates": len(U), "R_runs": n_R,
              "plants": plants, "per_gate": per, "joint_p": joint}
    print("record " + json.dumps({k: record[k] for k in ("U_gates", "R_runs", "joint_p")}))
    same = (abs(joint - ROUND1["joint_p"]) <= 5e-7 and all(
        per[g]["p_zero"] is not None and abs(per[g]["p_zero"] - v) <= 5e-4
        for g, v in ROUND1.items() if g != "joint_p"))
    print(f"round 1 compared: {'EQUAL' if same else 'DIFFERS'} (round 1 joint P {ROUND1['joint_p']})")
    if not all(plants.values()):
        print("GATE UNSOUND: a plant failed; no verdict is read")
        return 1
    if any(v["post_finished"] for v in per.values()):
        print("NOTE: a gate of the four finished in the post period; the 0-of-n premise does not hold for it")
    verdict = "CONTENTION (route to CL-946)" if joint >= BAR else "LANE-SPECIFIC (route to owners)"
    print(f"VERDICT: {verdict} (joint P {joint:.3g} vs {BAR})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
