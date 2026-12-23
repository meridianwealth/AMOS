"""MC gate for F275 / CL-1633, R-CL1633-1 (research/R-CL1633-nightly-step-budget.md section 4,
pre-registered before this file existed). Session A9, worktree wt-A9, 2026-12-23.

Does the recommended pair (E: a 6za cap from the night's margin, rotated, reserve = 2 x the largest
recent after-6za stretch, floor 600 s; F: an AMBER when the last night used more than 75% of PT3H)
keep the tail of the nightly (the 16 steps after 6za, 9-page among them) on nights the bare PT3H
bound (A) would cut inside 6za, warn before the first cut, and stay quiet on healthy nights?

A night is three stretches, (before 6za, 6za, after 6za), resampled WHOLE from the 17 stamped nights
(so a slow night stays slow everywhere: H2 is kept, not averaged away). Scenarios are applied to the
resampled nights; nothing is fitted. Deterministic given the seed.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

R24 = {"plants": ["S2: the rest of the night grows to x3 over a 60-night path",
                  "S3: 6za grows to x2 over a 60-night path",
                  "S4: one night's 6za x2.2 (the 2026-12-01 shape)"],
       "twin": "S0: the same resampled nights, no plant",
       "red": ["A (PT3H alone) loses the tail on S4 nights whose total passes PT3H"],
       "green": ["C1 healthy: E caps on at most 1% of nights, F AMBER on at most 2%, no tail lost",
                 "C2 spike: E keeps the tail on at least 99% of the S4 nights A cuts",
                 "C3 rest trend: F's first AMBER precedes A's first cut in at least 90% of S2 paths",
                 "C4 6za trend: F precedes A's first cut in at least 90% of S3 paths, and E keeps the tail "
                 "on every S3 night whose before + after + reserve fits PT3H",
                 "C5 contention: under S1 (night x U(1.0, 1.6)) E never loses the tail on a night whose "
                 "before + after fits PT3H"],
       "same_path": "A, E and F read the same resampled night; E and A differ only in the 6za stop",
       "seeds": {"fixed": [1633, 20261223], "fresh": "passed as --seed, distinct from both"}}

FIXED_SEEDS = (1633, 20261223)
LIMIT = 10800.0              # PT3H, CL-434 (A)
FLOOR = 600.0                # forward_separation.LIMIT_RESERVE_S, reused (B7)
TAIL_FACTOR = 2.0            # step 3, chosen a priori
WINDOW = 14                  # stamped nights the reserve reads (step 3: "over the stamped nights read")
AMBER_SHARE = 0.75           # step 3, derived from data (worst rise 2244 s < 2700 s)
PATH = 60
SRC = Path(__file__).resolve().parents[1] / "research" / "data" / "R-CL1633" / "runner_log_phase_lines_2026-12-23.txt"


def record(path=SRC):
    import re
    from datetime import datetime
    ts = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
    out, cur = [], None
    for ln in path.read_text(encoding="utf-8").splitlines():
        m = re.search(r"nightly (started|finished) (\S+)$", ln)
        if m:
            if m.group(1) == "started":
                cur = {"start": ts(m.group(2))}
            else:
                cur["end"] = ts(m.group(2)); out.append(cur)
            continue
        m = re.search(r"nightly step 6za (started|finished) (\S+)$", ln)
        if m and cur is not None:
            cur["za_" + m.group(1)] = ts(m.group(2))
    rows = []
    for n in out:
        b = (n["za_started"] - n["start"]).total_seconds()
        z = (n["za_finished"] - n["za_started"]).total_seconds()
        a = (n["end"] - n["za_finished"]).total_seconds()
        rows.append((b, z, a))
    return rows


def night_A(b, z, a):
    """PT3H alone: the tail is kept only if the whole night fits."""
    return {"tail": b + z + a <= LIMIT, "capped": False, "total": min(LIMIT, b + z + a)}


def night_E(b, z, a, reserve):
    """6za stops at LIMIT - reserve elapsed; the tail then runs; PT3H still bounds the night."""
    stop_at = max(0.0, LIMIT - reserve - b)
    capped = z > stop_at
    z_run = min(z, stop_at)
    return {"tail": b + z_run + a <= LIMIT, "capped": capped, "total": min(LIMIT, b + z_run + a),
            "checked_share": (z_run / z) if z else 1.0}


def reserve_of(history_after):
    recent = history_after[-WINDOW:]
    return max(FLOOR, TAIL_FACTOR * max(recent))


def path(rng, rec, scenario):
    """One PATH-night run; returns per-night (A, E, amber, b, z, a, reserve)."""
    hist_after = [r[2] for r in rec]
    hist_total = [sum(r) for r in rec]
    spike_at = rng.randrange(PATH)
    out = []
    for t in range(PATH):
        b, z, a = rng.choice(rec)
        f = t / (PATH - 1)
        if scenario == "S1":
            k = rng.uniform(1.0, 1.6); b, z, a = b * k, z * k, a * k
        elif scenario == "S2":
            k = 1 + 2 * f; b, a = b * k, a * k
        elif scenario == "S3":
            z = z * (1 + f)
        elif scenario == "S4" and t == spike_at:
            z = z * 2.2
        reserve = reserve_of(hist_after)
        amber = hist_total[-1] > AMBER_SHARE * LIMIT
        A, E = night_A(b, z, a), night_E(b, z, a, reserve)
        out.append({"A": A, "E": E, "amber": amber, "b": b, "z": z, "a": a, "reserve": reserve,
                    "spike": scenario == "S4" and t == spike_at})
        # the record the next night reads is what E's night stamped (the estate runs E)
        hist_after.append(a)
        hist_total.append(b + z + a if not E["capped"] else E["total"])
    return out


def run_seed(seed, n):
    rec = record()
    res = {}
    for sc in ("S0", "S1", "S2", "S3", "S4"):
        rng = random.Random(f"{seed}:{sc}")
        nights = caps = ambers = tail_lost_E = tail_lost_A = 0
        lead_ok = lead_paths = spike_cut_A = spike_kept_E = fit_lost_E = s1_fit_lost = 0
        for _ in range(n):
            p = path(rng, rec, sc)
            first_cut = next((i for i, x in enumerate(p) if not x["A"]["tail"]), None)
            first_amber = next((i for i, x in enumerate(p) if x["amber"]), None)
            if first_cut is not None:
                lead_paths += 1
                lead_ok += first_amber is not None and first_amber < first_cut
            for x in p:
                nights += 1; caps += x["E"]["capped"]; ambers += x["amber"]
                tail_lost_E += not x["E"]["tail"]; tail_lost_A += not x["A"]["tail"]
                if x["spike"] and not x["A"]["tail"]:
                    spike_cut_A += 1; spike_kept_E += x["E"]["tail"]
                if sc == "S3" and x["b"] + x["a"] + x["reserve"] <= LIMIT and not x["E"]["tail"]:
                    fit_lost_E += 1
                if sc == "S1" and x["b"] + x["a"] <= LIMIT and not x["E"]["tail"]:
                    s1_fit_lost += 1
        res[sc] = {"nights": nights, "cap_rate": caps / nights, "amber_rate": ambers / nights,
                   "tail_lost_E": tail_lost_E, "tail_lost_A": tail_lost_A, "paths_with_A_cut": lead_paths,
                   "amber_before_first_cut": lead_ok, "spike_nights_A_cut": spike_cut_A,
                   "spike_nights_E_kept": spike_kept_E, "S3_fit_nights_E_lost": fit_lost_E,
                   "S1_fit_nights_E_lost": s1_fit_lost}
    s = res
    lead = lambda k: (s[k]["amber_before_first_cut"] / s[k]["paths_with_A_cut"]) if s[k]["paths_with_A_cut"] else None
    crit = {
        "C1": s["S0"]["cap_rate"] <= 0.01 and s["S0"]["amber_rate"] <= 0.02 and s["S0"]["tail_lost_E"] == 0,
        "C2": s["S4"]["spike_nights_A_cut"] > 0 and s["S4"]["spike_nights_E_kept"] >= 0.99 * s["S4"]["spike_nights_A_cut"],
        "C3": lead("S2") is not None and lead("S2") >= 0.90,
        "C4": lead("S3") is not None and lead("S3") >= 0.90 and s["S3"]["S3_fit_nights_E_lost"] == 0,
        "C5": s["S1"]["S1_fit_nights_E_lost"] == 0,
        "RED_A_loses_tail_on_spike": s["S4"]["spike_nights_A_cut"] > 0,
    }
    return {"per_scenario": res, "lead_S2": lead("S2"), "lead_S3": lead("S3"), "criteria": crit,
            "ok": all(crit.values())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.seed in FIXED_SEEDS:
        print(f"REFUSED: the fresh seed must differ from {FIXED_SEEDS}")
        return 2
    seeds = list(FIXED_SEEDS) + [a.seed]
    per = {s: run_seed(s, a.n) for s in seeds}
    for s, r in per.items():
        print(s, json.dumps(r, sort_keys=True))
    verdict = all(r["ok"] for r in per.values())
    print("VERDICT:", "RECOMMEND E+F (R-CL1633-1)" if verdict else "DO NOT RECOMMEND E+F as pre-registered")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"gate": "mc_cl1633_step_budget", "seeds": seeds, "n": a.n,
                                 "per_seed": {str(k): v for k, v in per.items()}, "verdict": verdict},
                                indent=1, sort_keys=True) + "\n", a.out)
    return 0


if __name__ == "__main__":
    sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))
    sys.exit(main())
