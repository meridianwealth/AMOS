"""F118 / CL-1099, R-CL1099-1 step 4: the pre-registered gate for O3', how the release gate reads a gate run that
died on a MemoryError. Pre-registration: research/R-CL1099-1-memoryerror-reading-four-steps.md section 4
(commit 8fe48957), fixed before this file was written. Simulated worlds only; reads and writes no store.

    py -3.14 scripts/mc_r_cl1099_1_memory_rerun.py --run-on 2026-12-05 [--plant P1|P2|P3] [--worlds 20]

Exit 0 GREEN (every criterion on every seed; a plant run exits 0 when the plant is CAUGHT), 1 otherwise.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import random
import re

R24 = {
    "red": [
        "C5: O1 (keep RED) reads a machine-only memory death as RED in every world: the hazard is reproduced.",
        "P1 (a second memory death read GREEN) breaks C2; P2 (no numpy form) breaks C1; P3 (a rerun that clears "
        "a real RED) breaks C3.",
    ],
    "green": [
        "C1: under O3', no machine-only death the rerun clears reads RED; a twice-drawn machine death reads ERROR.",
        "C2: no leaking gate's night reads GREEN under O3'.",
        "C3: every real RED reads RED under O3'.",
        "C4: O3' extra runs <= 1 per 200 gate runs.",
    ],
    "same_path": "every policy reads the same drawn runs of the same world; only the reading differs.",
    "seeds": {"fixed": [1099, 20261205], "fresh": "the ordinal of --run-on"},
    "o3b": "pre-registration 2 (note section 7, 6568833a): --policy o3b reads O3b, R = 2 reruns a release run; C4 splits into C4a (machine reruns <= 1/200) and C4b (<= R a night); P4 ignores the cap",
}

N_GATES, N_NIGHTS = 600, 60
R_CAP = 2                     # a priori: note section 6
P_MACHINE = 5 / 2370          # derived from data: section 1 of the note
F_LEAK, P_REAL_RED = 0.01, 0.02   # a priori: section 4 of the note
MEMORY_TAILS = ("Traceback (most recent call last):\n  ...\nMemoryError",
                "Traceback (most recent call last):\n  ...\nnumpy._core._exceptions._ArrayMemoryError: "
                "Unable to allocate 8.57 MiB for an array with shape (1122751,) and data type int64")

_MEM_LAST = re.compile(r"(?:^|\.)(?:MemoryError|_ArrayMemoryError)\b|Unable to allocate\b")


def died_on_memory(rc, tail: str, *, numpy_form: bool = True) -> bool:
    """The candidate reading: a non-zero exit whose LAST line is a MemoryError (or numpy's form)."""
    if rc in (0, None):
        return False
    lines = [ln for ln in str(tail or "").strip().splitlines() if ln.strip()]
    if not lines:
        return False
    last = lines[-1]
    if not numpy_form:
        return last.strip().endswith("MemoryError")
    return bool(_MEM_LAST.search(last))


def draw_run(rng, leaking: bool, real_red: bool) -> dict:
    if leaking:
        return {"rc": 1, "tail": rng.choice(MEMORY_TAILS), "truth": "LEAK"}
    if real_red:
        return {"rc": 1, "tail": "VERDICT RED (3 of 4 invariants)", "truth": "REAL_RED"}
    if rng.random() < P_MACHINE:
        return {"rc": 1, "tail": rng.choice(MEMORY_TAILS), "truth": "MACHINE"}
    return {"rc": 0, "tail": "VERDICT GREEN", "truth": "GREEN"}


def read_o1(run, rerun_f):
    return ("GREEN" if run["rc"] == 0 else "RED"), 0


def read_o2(run, rerun_f):
    if died_on_memory(run["rc"], run["tail"]):
        return "ERROR", 0
    return ("GREEN" if run["rc"] == 0 else "RED"), 0


def read_o3(run, rerun_f, *, plant=None):
    if not died_on_memory(run["rc"], run["tail"], numpy_form=(plant != "P2")):
        if run["rc"] != 0 and plant == "P3":
            again = rerun_f()
            return ("GREEN" if again["rc"] == 0 else "GREEN"), 1    # P3: a rerun "clears" a real RED
        return ("GREEN" if run["rc"] == 0 else "RED"), 0
    again = rerun_f()
    if died_on_memory(again["rc"], again["tail"], numpy_form=(plant != "P2")):
        return ("GREEN" if plant == "P1" else "ERROR"), 1
    return ("GREEN" if again["rc"] == 0 else "RED"), 1


def read_o3b(run, rerun_f, budget, *, plant=None):
    """O3b: O3' while the release run's rerun budget lasts; past it a memory death reads ERROR (P4 ignores the cap)."""
    if died_on_memory(run["rc"], run["tail"], numpy_form=(plant != "P2")) and budget[0] <= 0 and plant != "P4":
        return "ERROR", 0
    v, extra = read_o3(run, rerun_f, plant=plant)
    budget[0] -= extra
    return v, extra


def world(seed: int, plant=None, policy="o3p") -> dict:
    rng = random.Random(seed)
    leaking = set(rng.sample(range(N_GATES), int(N_GATES * F_LEAK)))
    m = {"runs": 0, "o1_machine_red": 0, "o3_machine_red": 0, "o3_machine_twice_error": 0,
         "o3_leak_green": 0, "o3_real_red_not_red": 0, "o3_extra_runs": 0, "o2_leak_error": 0,
         "o3_machine_extra": 0, "o3_max_extra_night": 0}
    for _night in range(N_NIGHTS):
        budget = [R_CAP]
        night_extra = 0
        for g in range(N_GATES):
            real = (g not in leaking) and rng.random() < P_REAL_RED
            run = draw_run(rng, g in leaking, real)
            reruns = []

            def rerun_f():
                r = draw_run(rng, g in leaking, real)
                reruns.append(r)
                return r
            m["runs"] += 1
            v1, _ = read_o1(run, rerun_f)
            if policy == "o3b":
                v3, extra = read_o3b(run, rerun_f, budget, plant=plant)
            else:
                v3, extra = read_o3(run, rerun_f, plant=plant)
            m["o3_extra_runs"] += extra
            night_extra += extra
            if run["truth"] == "MACHINE":
                m["o3_machine_extra"] += extra
            t = run["truth"]
            if t == "MACHINE":
                m["o1_machine_red"] += v1 == "RED"
                cleared = not (reruns and reruns[-1]["truth"] == "MACHINE")
                if cleared and v3 == "RED":
                    m["o3_machine_red"] += 1
                if not cleared:
                    m["o3_machine_twice_error"] += v3 == "ERROR"
            elif t == "LEAK":
                m["o3_leak_green"] += v3 == "GREEN"
                m["o2_leak_error"] += read_o2(run, rerun_f)[0] == "ERROR"
            elif t == "REAL_RED":
                m["o3_real_red_not_red"] += v3 != "RED"
        m["o3_max_extra_night"] = max(m["o3_max_extra_night"], night_extra)
    m["C1"] = m["o3_machine_red"] == 0
    m["C2"] = m["o3_leak_green"] == 0
    m["C3"] = m["o3_real_red_not_red"] == 0
    m["C4"] = m["o3_extra_runs"] <= m["runs"] / 200
    m["C5"] = m["o1_machine_red"] > 0
    m["C4a"] = m["o3_machine_extra"] <= m["runs"] / 200
    m["C4b"] = m["o3_max_extra_night"] <= R_CAP
    return m


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--plant", choices=("P1", "P2", "P3", "P4"), default=None)
    ap.add_argument("--policy", choices=("o3p", "o3b"), default="o3p")
    ap.add_argument("--worlds", type=int, default=20)
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [_dt.date.fromisoformat(a.run_on).toordinal()]
    crit = ("C1", "C2", "C3", "C4", "C5") if a.policy == "o3p" else ("C1", "C2", "C3", "C4a", "C4b", "C5")
    out = {"run_on": a.run_on, "policy": a.policy, "plant": a.plant, "seeds": seeds, "worlds_per_seed": a.worlds, "by_seed": {}}
    ok = True
    for s in seeds:
        ws = [world(s * 1000 + i, a.plant, a.policy) for i in range(a.worlds)]
        agg = {c: all(w[c] for w in ws) for c in crit}
        agg["o3_max_extra_night"] = max(w["o3_max_extra_night"] for w in ws)
        agg["o1_machine_red_total"] = sum(w["o1_machine_red"] for w in ws)
        agg["o3_extra_runs_per_200"] = round(200 * sum(w["o3_extra_runs"] for w in ws) / sum(w["runs"] for w in ws), 3)
        agg["o3_machine_twice_error"] = sum(w["o3_machine_twice_error"] for w in ws)
        out["by_seed"][str(s)] = agg
        ok = ok and all(agg[c] for c in crit)
    print(json.dumps(out, indent=1))
    if a.plant:
        caught = not ok
        print(f"PLANT {a.plant}: {'CAUGHT (RED)' if caught else 'NOT CAUGHT'}")
        return 0 if caught else 1
    print(f"VERDICT {'GREEN' if ok else 'RED'} ({a.policy}): {', '.join(crit)} on seeds {seeds}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
