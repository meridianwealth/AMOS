"""F257 -- the gate for R-F257-V-1, the machine probe's same-window vote
(research/R-F257-vote-reference-four-steps.md section 4, the pre-registration committed at 3150a3655 before this file).

It runs the build's own pure functions (`adaptive_apex/health/gate_budgets.py` `window_vote_line`, over
`adaptive_apex/health/machine_probe.py` `window_vote`) on synthetic records. Each seed draws every run time and
probe part around its plant's value (jitter +-5%). In every plant the budget's recorded measurement is taken on a
different machine state than the probe's baseline, as on the live record; that is the defect.

Plants, each RED on today's reader (`machine_probe.vote` on min(finished after) / measured) and as stated on the build:
  P1 machine slowed after the window: probe CPU and FILE 2x, gate GREEN 2x            -> MACHINE
  P2 the gate grew: probe 1x, gate GREEN 2x, plus a fast RED after the window         -> GATE
  P3 fast REDs: GREEN flat, REDs at 2% of the measurement                              -> STEADY
  P4 too few runs: 1 GREEN in the window                                               -> NO VOTE
  P5 FILE under unlike load: FILE 2.2x at 4 slots against a baseline median of 0, CPU 1x, gate 2x -> GATE
  P6 the slowdown predates the probe: gate 2.6x against the measurement, flat against the window -> STEADY
  P7 (repair pre-registration d313aaf09, section 6) the gate grew beyond the machine: probe 1.5x, gate 2x -> GATE
Twins: T1 no breach -> no line; T2 everything flat with a breach -> STEADY.
Replay R (only with --live): every breached gate, every night 2026-12-08..23, on the live stores; the overturn
rule fires if a gate whose after-window GREEN median moves under 10% flips MACHINE<->GATE on more than 2 nights.
VOID (exit 1) if a plant reads wrong, a twin speaks, or a plant reads right on today's reader; repaired under a
new pre-registration, never in place.

Never the wall clock. Writes only the record named by --out. Run after this file's own commit.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import random
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.health import gate_budgets as GB            # noqa: E402
from adaptive_apex.health import machine_probe as MP           # noqa: E402

R24 = {
    "red": ["P1 machine slowed after the window (today reads GATE)", "P2 gate grew + fast RED (today reads MACHINE)",
            "P3 fast REDs, GREEN flat (today reads MACHINE)", "P4 one GREEN in the window (today votes)",
            "P5 FILE 2.2x under unlike load (today reads MACHINE)",
            "P6 slowdown predates the probe (today reads GATE)",
            "P7 gate grew beyond the machine, probe 1.5x gate 2x + fast RED (today reads MACHINE)"],
    "green": ["T1 no breach: no line", "T2 flat with a breach: STEADY"],
    "same_path": "every plant and twin builds a synthetic verdict store and probe store the same way and runs "
                 "gate_budgets.window_vote_line on them; only the planted factors differ",
    "seeds": {"fixed": [257, 1634], "fresh": "the run day as YYYYMMDD, passed with --run-on, reported and judged"},
    "PREREG": "3150a3655", "REPAIR_PREREG": "d313aaf09", "JITTER": 0.05, "BAND": 1.10, "MIN_RUNS": 3, "RUNS_PER_SIDE": 5,
    "WINDOW": ["2026-12-08", "2026-12-14"], "RUN_ON": "2026-12-21",
}
GATE = "scripts/mc_plant.py"
D0 = dt.date(2026, 12, 8)


def _day(i: int) -> str:
    return str(D0 + dt.timedelta(i))


def _j(rng, x):
    return x * rng.uniform(1 - R24["JITTER"], 1 + R24["JITTER"])


def probe_rows(rng, after_cpu, after_file, after_slots, base_slots=0):
    rows = [{"cpu_s": _j(rng, 1.7), "file_s": _j(rng, 1.0), "work": MP.WORK_VERSION, "run_on": _day(i),
             "load": {"slots_held": base_slots}} for i in range(MP.BASELINE_N)]
    rows.append({"cpu_s": 1.7 * after_cpu, "file_s": 1.0 * after_file, "work": MP.WORK_VERSION,
                 "run_on": R24["RUN_ON"], "load": {"slots_held": after_slots}})
    return rows


def verdict_rows(rng, n_in, t_in, n_after, t_after, reds_after=()):
    rows = [{"gate": GATE, "verdict": "GREEN", "seconds": _j(rng, t_in), "on": _day(i % 7)} for i in range(n_in)]
    rows += [{"gate": GATE, "verdict": "GREEN", "seconds": _j(rng, t_after), "on": _day(8 + i % 5)}
             for i in range(n_after)]
    rows += [{"gate": GATE, "verdict": "RED", "seconds": s, "on": _day(9)} for s in reds_after]
    return rows


def naive(prs, vrs, measured):
    """Today's reader: the latest probe ratio against min(every finished run after the window) / measured."""
    fin = [float(r["seconds"]) for r in vrs if r["verdict"] in GB.FINISHED and GB._day(r) > R24["WINDOW"][1]]
    return MP.vote(MP.latest_ratios(prs), (min(fin) / measured) if fin else None)


def plant(seed: int, name: str) -> dict:
    rng = random.Random(f"{seed}:{name}")
    k = R24["RUNS_PER_SIDE"]
    breached = True
    if name == "P1":
        prs, vrs, measured, want = probe_rows(rng, 2.0, 2.0, 0), verdict_rows(rng, k, 1000, k, 2000), 500.0, MP.MACHINE
    elif name == "P2":
        prs, vrs, measured, want = (probe_rows(rng, 1.0, 1.0, 0), verdict_rows(rng, k, 1000, k, 2000, (30.0,)),
                                    500.0, MP.GATE)
    elif name == "P3":
        prs, vrs, measured, want = (probe_rows(rng, 1.0, 1.0, 0), verdict_rows(rng, k, 1000, k, 1000, (20.0, 22.0)),
                                    1000.0, MP.STEADY)
    elif name == "P4":
        prs, vrs, measured, want = probe_rows(rng, 1.0, 1.0, 0), verdict_rows(rng, 1, 1000, k, 2000), 1000.0, MP.NO_VOTE
    elif name == "P5":
        prs, vrs, measured, want = probe_rows(rng, 1.0, 2.2, 4), verdict_rows(rng, k, 1000, k, 2000), 1000.0, MP.GATE
    elif name == "P6":
        prs, vrs, measured, want = probe_rows(rng, 1.0, 1.0, 0), verdict_rows(rng, k, 2600, k, 2600), 1000.0, MP.STEADY
    elif name == "P7":
        prs, vrs, measured, want = (probe_rows(rng, 1.5, 1.5, 0), verdict_rows(rng, k, 1000, k, 2000, (30.0,)),
                                    500.0, MP.GATE)
    elif name == "T1":
        prs, vrs, measured, want, breached = (probe_rows(rng, 1.0, 1.0, 0), verdict_rows(rng, k, 1000, k, 1000),
                                              1000.0, "", False)
    else:                                                       # T2
        prs, vrs, measured, want = probe_rows(rng, 1.0, 1.0, 0), verdict_rows(rng, k, 1000, k, 1000), 1000.0, MP.STEADY
    line = GB.window_vote_line(GATE, vrs, prs, measured, "2026-10-28", R24["RUN_ON"], breached=breached)
    word = GB.vote_word(line)
    row = {"plant": name, "got": line, "word": word, "want": want, "right": word == want}
    if name.startswith("P"):
        nv = naive(prs, vrs, measured)
        row["naive"] = nv
        row["naive_wrong"] = nv != want
    return row


def replay(live: str) -> dict:
    """Replay R: the build's line per breached gate per night 2026-12-08..23, on the live stores."""
    import os
    from adaptive_apex.governance import release_gates as rg
    vrows = GB.load_rows(os.path.join(live, GB.RECORD_REL))
    prows = MP.read(os.path.join(live, MP.RECORD_REL))
    src = Path(live, GB.GATES_REL).read_text(encoding="utf-8")
    ents = GB.entries(rg.GATE_BUDGETS_S, src, rg.GATE_BUDGETS_MEASURED_ON)
    nights, words = [_day(i) for i in range(16)], {}
    for n in nights:
        readings, _ = GB.read(ents, vrows, n)
        pr = [p for p in prows if p.get("run_on", "") <= n]
        for x in readings:
            if x.state != GB.BREACHED:
                continue
            line = GB.window_vote_line(x.entry.gate, [r for r in vrows if GB._day(r) <= n], pr,
                                       x.entry.measured, x.entry.recorded_on, n)
            words.setdefault(x.entry.gate, []).append((n, GB.vote_word(line), line))
    overturn = []
    for g, seq in words.items():
        ws = [w for _, w, _ in seq if w in (MP.MACHINE, MP.GATE)]
        flips = sum(1 for a, b in zip(ws, ws[1:]) if a != b)
        aft = [float(r["seconds"]) for r in vrows if r.get("gate") == g and r.get("verdict") == "GREEN"
               and r.get("seconds") is not None and GB._day(r) > R24["WINDOW"][1]]
        flat = bool(aft) and max(aft) / max(min(aft), 1e-9) < 1.10
        if flips > 2 and flat:
            overturn.append(g)
    return {"gates": {g: [(n, w) for n, w, _ in seq] for g, seq in words.items()},
            "last_lines": {g: seq[-1][2] for g, seq in words.items()}, "overturn": overturn}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-on", help="YYYY-MM-DD: the fresh seed is this day as YYYYMMDD")
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--live", help="the live tree, for replay R")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seeds = a.seed or list(R24["seeds"]["fixed"]) + ([int(a.run_on.replace("-", ""))] if a.run_on else [])
    res = {"R24": {k: R24[k] for k in ("PREREG", "JITTER", "BAND", "MIN_RUNS", "RUNS_PER_SIDE")}, "seeds": []}
    for s in seeds:
        rows = [plant(s, p) for p in ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "T1", "T2")]
        ok = all(r["right"] and r.get("naive_wrong", True) for r in rows)
        res["seeds"].append({"seed": s, "rows": rows, "verdict": "PASS" if ok else "VOID"})
        print(f"seed {s}: {'PASS' if ok else 'VOID'}")
        for r in rows:
            print(f"  {r['plant']}: {r['word'] or '(no line)'} right={r['right']} "
                  f"naive={r.get('naive', '-')} naive_wrong={r.get('naive_wrong', '-')}")
    ok = all(x["verdict"] == "PASS" for x in res["seeds"])
    if a.live:
        res["replay"] = rp = replay(a.live)
        for g, seq in rp["gates"].items():
            print(f"  R {g}: " + " ".join(f"{n[5:]}={w}" for n, w in seq))
        print(f"  R overturn: {rp['overturn'] or 'none'}")
        ok = ok and not rp["overturn"]
    res["verdict"] = "GREEN" if ok else "RED"
    print(f"VERDICT {res['verdict']}")
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(res, indent=1), a.out)
    return 0 if ok else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
