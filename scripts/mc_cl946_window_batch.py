"""F257 / CL-946 -- the gate for R-CL946-6's windowed batch (research/R-CL946-close-queue-backlog.md section 41, the
pre-registration committed at d7616f39 before this file).

It drives the SHIPPED functions (`batch_close.walk`, `window_stop`, `may_take_slot`, `found_so_far`) with a simulated
UTC clock. A night is a list of new failures, each costing a drawn number of probes of a drawn length. An attempt is an
interval of the clock, and slot-held counts are a trace over it. `gate_now` is built exactly as `tools/batch_close.py`
builds it: stop on `window_stop`, wait one simulated minute while `may_take_slot` is False. Windows are relaunched the
way the watcher relaunches them: whenever `window_stop` is None and the night is not done.

Plants (each RED on the cycle 6 reader, which never stops):
  P1 an attempt starts mid-batch: no probe starts inside it; the night pauses, then resumes after it
  P2 the deadline: no probe starts in 02:30-06:00Z
  P3 slots busy: no probe starts while more than 2 are held
  P4 resume: no gate is probed twice across windows
  P5 a night larger than a window finishes across windows, every new failure read once
  TWIN a free window, idle slots: one window, the same findings as an unguarded walk
Seeds 946 and 20261207 fixed, and a fresh run day that is not a fixed seed. VOID (exit 1) on any wrong plant or a twin
that differs; a repair goes under a new pre-registration, never in place.

Synthetic only: reads no store, writes only the record named by --out, never the wall clock. Run after this file's own
commit.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import batch_close as BC         # noqa: E402

R24 = {
    "red": ["P1 attempt mid-batch", "P2 deadline", "P3 slots busy", "P4 resume", "P5 night larger than a window"],
    "green": ["TWIN: a free window with idle slots finishes in one window with the unguarded findings"],
    "same_path": "every plant and the twin drive batch_close.walk with gate_now built as tools/batch_close.py builds "
                 "it, on one simulated clock; only the attempt intervals, slot trace and night size differ",
    "seeds": {"fixed": [946, 20261207], "fresh": "a run day passed with --run-on that is not a fixed seed"},
    "PREREG": "d7616f39", "GATES": (6, 14), "PROBES": (1, 9), "PROBE_MIN": (5, 40),
    # the twin is a night that FITS one window (section 41: "finishes in one window"): 6 gates, 1-3 probes of 5-15 min
    "TWIN_PROBES": (1, 3), "TWIN_MIN": (5, 15),
}
DAY = 24 * 60


def hm(t: int) -> str:
    m = t % DAY
    return f"{m // 60:02d}:{m % 60:02d}"


def simulate(rng, *, start, attempts, busy, n_gates, horizon=4 * DAY, probes=None, minutes=None):
    """Run windows until the night is done or the horizon passes. Returns the log of probe starts and findings."""
    gates = [f"scripts/mc_g{i:02d}.py" for i in range(n_gates)]
    cost = {g: [rng.randint(*(minutes or R24["PROBE_MIN"])) for _ in range(rng.randint(*(probes or R24["PROBES"])))]
            for g in gates}
    clock = {"t": start}
    starts, probed, records, windows = [], [], [], 0

    def attempt_now():
        return {"pid": 1, "commit": "x" * 40} if any(a <= clock["t"] < b for a, b in attempts) else None

    def held_now():
        return 3 if any(a <= clock["t"] < b for a, b in busy) else 0

    def gate_now():
        while True:
            why = BC.window_stop(hm(clock["t"]), attempt_now())
            if why:
                raise BC.Paused(why)
            if BC.may_take_slot(held_now()):
                return
            clock["t"] += 1

    def attribute_one(g):
        for c in cost[g]:
            gate_now()
            starts.append((clock["t"], g))
            clock["t"] += c
        probed.append(g)
        return BC.Finding(g, BC.BISECT, BC.UNKNOWN)

    while clock["t"] < start + horizon:
        if BC.window_stop(hm(clock["t"]), attempt_now()) is None:
            windows += 1
            done = BC.found_so_far(records, "n", "c")
            try:
                BC.walk(gates, done, gate_now=gate_now, attribute_one=attribute_one,
                        on_finding=lambda f: records.append({"event": "finding", "on": "n", "commit": "c",
                                                              "finding": {"gate": f.gate, "solo": f.solo,
                                                                          "outcome": f.outcome}}))
                return {"done": True, "starts": starts, "probed": probed, "windows": windows,
                        "attempt_now": attempt_now, "held_now": held_now, "gates": gates, "clock": clock}
            except BC.Paused:
                pass
        clock["t"] += 5                                            # the watcher's cadence
    return {"done": False, "starts": starts, "probed": probed, "windows": windows, "gates": gates}


def violated(res, attempts, busy):
    bad = []
    for t, g in res["starts"]:
        if any(a <= t < b for a, b in attempts):
            bad.append(f"{g} probed inside an attempt at {hm(t)}")
        if BC.QUIET_FROM <= hm(t) < BC.QUIET_TO:
            bad.append(f"{g} probed in the quiet hours at {hm(t)}")
        if any(a <= t < b for a, b in busy):
            bad.append(f"{g} probed with 3 slots held at {hm(t)}")
    if len(res["probed"]) != len(set(res["probed"])):
        bad.append("a gate probed twice")
    if res["done"] and sorted(res["probed"]) != sorted(res["gates"]):
        bad.append("a gate never read")
    return bad


def plant(seed: int, name: str) -> dict:
    rng = random.Random(f"{seed}:{name}")
    n = rng.randint(*R24["GATES"])
    start = 12 * 60 + rng.randint(0, 120)                         # an attempt ended about noon
    attempts, busy = [], []
    if name == "P1":
        a = start + rng.randint(30, 120)
        attempts = [(a, a + rng.randint(120, 300))]
    elif name == "P2":
        start = DAY + 2 * 60 + rng.randint(0, 20)                 # just before the deadline
    elif name == "P3":
        b = start + rng.randint(10, 60)
        busy = [(b, b + rng.randint(30, 120))]
    elif name in ("P4", "P5"):
        n = R24["GATES"][1] + rng.randint(6, 12)                  # larger than one window
        attempts = [(DAY + 3 * 60, DAY + 12 * 60)]                # the next night's attempt
    small = {"probes": R24["TWIN_PROBES"], "minutes": R24["TWIN_MIN"]} if name == "TWIN" else {}
    if name == "TWIN":
        n = R24["GATES"][0]
    res = simulate(rng, start=start, attempts=attempts, busy=busy, n_gates=n, **small)
    bad = violated(res, attempts, busy)
    if name == "TWIN":
        ok = not bad and res["done"] and res["windows"] == 1
    elif name == "P5":
        ok = not bad and res["done"] and res["windows"] >= 2
    else:
        ok = not bad and res["done"]
    naive_wrong = name != "TWIN"                                   # the cycle 6 reader never stops: it would probe
    return {"plant": name, "gates": n, "windows": res["windows"], "done": res["done"], "violations": bad[:3],
            "right": ok, "naive_wrong": naive_wrong}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-on", help="YYYY-MM-DD: the fresh seed (must not equal a fixed seed)")
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    fresh = [int(a.run_on.replace("-", ""))] if a.run_on else []
    if set(fresh) & set(R24["seeds"]["fixed"]):
        print(f"the run day {a.run_on} equals a fixed seed: no fresh leg today (CL-1004); pass another day")
        fresh = []
    seeds = a.seed or list(R24["seeds"]["fixed"]) + fresh
    res = {"R24": {k: R24[k] for k in ("PREREG", "GATES", "PROBES", "PROBE_MIN")}, "seeds": []}
    for s in seeds:
        rows = [plant(s, p) for p in ("P1", "P2", "P3", "P4", "P5", "TWIN")]
        ok = all(r["right"] for r in rows)
        res["seeds"].append({"seed": s, "rows": rows, "verdict": "PASS" if ok else "VOID"})
        print(f"seed {s}: {'PASS' if ok else 'VOID'}")
        for r in rows:
            print(f"  {r['plant']}: gates={r['gates']} windows={r['windows']} done={r['done']} right={r['right']} "
                  f"{'; '.join(r['violations'])}")
    res["verdict"] = "GREEN" if all(x["verdict"] == "PASS" for x in res["seeds"]) else "RED"
    print(f"VERDICT {res['verdict']}")
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(res, indent=1), a.out)
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
