r"""R-CL1468-1 step 4 gate: J5's ratio against the machine's busy share at injected loads.

F118 / CL-1468 (session A4, 2026-12-18). Pre-registered in `research/R-CL1468-1-j5-on-a-shared-machine-four-steps.md`
section 4 (bcb04197) BEFORE this file existed; committed alone after it and run once as committed.

    py -3.14 scripts/mc_rcl1468_1_quiet_ceiling.py [--record artifacts/mc_rcl1468_1_quiet_ceiling/<day>.json]

The arms are the shipped gate's own, unchanged: `kill_trial.arm_contend_journal(d, 15.0, "defer")` (CONTEND build)
and `mc_cl351_cache_pair_journal.arm_shared(d, 15.0)` (SHARED). Burners are `python -c "while True: pass"`, started
before a pair and killed by their own PIDs after it. Writes only with --record, through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": ["level 32 (the highest injected load): at least 2 of 3 runs read J5's ratio below 10, so the "
            "measurement can see J5 fail under load"],
    "green": ["level 0: all 3 runs read J5's ratio at least 10 with nothing deferred, as addendum 1015's solo runs "
              "and the 2026-10-22 record did"],
    "same_path": ("every level runs the SAME two shipped arms (kill_trial.arm_contend_journal 'defer' and "
                  "mc_cl351_cache_pair_journal.arm_shared), 15 s each; levels differ only by the number of "
                  "burner processes running beside them"),
    # Round 2 (pre-registration 9026d50b): the R24 literal's form only. 1468 is a run label: the arms have no
    # randomness and the ABBA order is fixed, so a fixed run must reproduce the VERDICTS, not the figures.
    "seeds": {"fixed": [1468], "fresh": "none: timed arms with no randomness; the order is fixed (ABBA passes)"},
}

LEVELS = (0, 4, 8, 12, 16, 32)
SECS = 15.0
BAR = 10


def _cl351():
    spec = importlib.util.spec_from_file_location("_mc_cl351", REPO / "scripts" / "mc_cl351_cache_pair_journal.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _burners(n):
    return [subprocess.Popen([sys.executable, "-c", "while True: pass"]) for _ in range(n)]


def _kill(procs):
    for p in procs:
        p.kill()
    for p in procs:
        p.wait(timeout=30)
    return [p.pid for p in procs if p.poll() is None]


def one_run(m, K, level):
    import psutil
    procs = _burners(level)
    d = tempfile.mkdtemp(prefix="rcl1468-")
    try:
        psutil.cpu_percent(interval=None)
        build = K.arm_contend_journal(d, SECS, "defer")
        shared = m.arm_shared(d, SECS)
        busy = round(psutil.cpu_percent(interval=None) / 100.0, 3)
    finally:
        alive = _kill(procs)
        shutil.rmtree(d, ignore_errors=True)
    return {"level": level, "busy_share": busy, "shared": shared["publishes"], "build": build["publishes"],
            "deferred": shared["deferred"], "ratio": round(shared["publishes"] / max(1, build["publishes"]), 2),
            "burners_left": alive}


def decide(runs):
    by = {lv: [r for r in runs if r["level"] == lv] for lv in LEVELS}
    lv_pass = {lv: all(r["ratio"] >= BAR and r["deferred"] == 0 for r in rs) for lv, rs in by.items()}
    busy = {lv: statistics.median(r["busy_share"] for r in rs) for lv, rs in by.items()}
    void = (busy[32] < busy[0] + 0.15) or any(r["burners_left"] for r in runs)
    ceiling = None
    for lv in LEVELS:
        if not lv_pass[lv]:
            break
        ceiling = busy[lv]
    plant_red = sum(1 for r in by[32] if r["ratio"] < BAR) >= 2
    twin_green = lv_pass[0]
    if void:
        verdict = "VOID"
    elif not twin_green:
        verdict = "ADOPT NEITHER (level 0 does not pass)"
    else:
        verdict = f"CEILING {ceiling:.3f} (adopted rounded down to {int(ceiling * 20) / 20:.2f})"
    return {"levels": {str(lv): {"pass": lv_pass[lv], "median_busy": busy[lv],
                                 "ratios": [r["ratio"] for r in by[lv]]} for lv in LEVELS},
            "plant_red": plant_red, "twin_green": twin_green, "void": void, "ceiling": ceiling,
            "verdict": verdict}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--record", help="a NEW record under artifacts/ (gate_report.write_record)")
    a = ap.parse_args(argv)
    m = _cl351()
    from adaptive_apex.runtime import kill_trial as K
    order = list(LEVELS) + list(reversed(LEVELS)) + list(LEVELS)
    runs = []
    for lv in order:
        r = one_run(m, K, lv)
        runs.append(r)
        print(json.dumps(r), flush=True)
    out = {"gate": "mc_rcl1468_1_quiet_ceiling", "R24": R24, "prereg": "bcb04197 as re-registered at 9026d50b and c8de5d45", "runs": runs, **decide(runs)}
    text = json.dumps(out, indent=1) + "\n"
    if a.record:
        from adaptive_apex.governance.gate_report import write_record
        print("record", write_record(text, a.record))
    print(json.dumps({k: out[k] for k in ("levels", "plant_red", "twin_green", "void", "verdict")}, indent=1))
    ok = (not out["void"]) and out["twin_green"] and out["plant_red"]
    print(("GREEN" if ok else "RED") + f": {out['verdict']}; plant RED {out['plant_red']}, twin GREEN {out['twin_green']}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
