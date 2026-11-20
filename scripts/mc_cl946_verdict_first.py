"""MC gate for R-CL946 (F257 / CL-946): does VERDICT FIRST cut the close queue's lag, at what cost?

Pre-registered in research/R-CL946-close-queue-backlog.md section 6 (commit 65a5b1a9), before this file existed.
A trace-driven replay of the close queue. It is NOT the shipped scheduler (no code for arm A exists); the
adoption proof after any build replays the same trace through the built `close_queue` scheduler.

TRACE (fixed, derived from data): every `submitted` row of the live record from 2026-11-10T00:00Z to
2026-11-20T15:00Z at its own time; jobs open at 2026-11-10T00:00Z sit at the head of the queue.
ATTRIBUTES (bootstrap, seeded), from runs finished 2026-11-10..20:
  * outcome and total hours drawn jointly from one finished non-DIED run (deaths are drawn apart, below, so a
    DIED run is not also a duration);
  * NOT_CLOSED: verify share f drawn from the stamped NOT_CLOSED runs' verify / (verify + red cause);
  * CLOSED: no localisation;
  * per attempt, a death with the record's rate (DIED runs / runs), at a time drawn from the DIED runs' hours.
ARMS: BASE (2 slots, FIFO, a run holds verdict + localisation, a death re-runs the close, at most 3 attempts);
A (the verdict frees the slot, localisation joins the same FIFO queue as its own job; a death before the
verdict re-runs the close, after it only the localisation job, each at most 3); D (BASE, 3 slots);
PL (--plant: A with the localisation job dropped).
METRICS over jobs submitted by 2026-11-18T00:00Z (unfinished ones count at the trace end, a floor):
M1 submit-to-verdict median h; M2 submit-to-cause median h (red closes); M3 slot-hours; M4 open at end;
M5 share of red closes with a cause by the end.
HYPOTHESES (pooled over the trace, judged across worlds):
  H1 A.M1 <= 0.5 x BASE.M1 in >= 95% of worlds
  H2 A.M3 <= 1.02 x BASE.M3 in >= 95% of worlds
  H3 A.M2 <= 1.5 x BASE.M2 in >= 50% of worlds (a failure sends A back to step 3)
  H4 A.M1 <= D.M1 in >= 50% of worlds
  H5 PL.M5 == 0 while A.M5 >= BASE.M5 in >= 95% of worlds (the plant must read RED)

Run: py -3.14 scripts/mc_cl946_verdict_first.py [--seed N ...] [--worlds N] [--plant] [--json]
Reads the live record and run outputs; writes nothing.
"""
from __future__ import annotations

import argparse
import datetime as dt
import heapq
import json
import random
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import close_phases as CP  # noqa: E402
from adaptive_apex.governance import close_queue as CQ  # noqa: E402

R24 = {
    "red": [
        "--plant: arm PL, verdict first with the localisation job DROPPED. H5: PL's M5 (share of red closes with a "
        "cause) is 0, so a gate that cannot tell skipped work from saved work fails.",
    ],
    "green": [
        "Arm A on the SAME worlds as BASE and D: H1 halves the median lag in >= 95% of worlds, H2 adds <= 2% "
        "slot-hours, H3 cause latency <= 1.5x BASE in >= 50%, H4 lag <= D's in >= 50%.",
    ],
    "same_path": (
        "One world per draw: the trace's arrival times are fixed and every job's outcome, hours, verify share and "
        "death draws are fixed by the seed; BASE, A, D and PL differ only in the scheduling rule."),
    "seeds": {
        "fixed": [946, 20261120],
        "fresh": "the run day and hour as YYYYMMDDHH, passed with --seed, run once after the fixed seeds",
    },
}

T0 = "2026-11-10T00:00:00Z"
T_END = "2026-11-20T15:00:00Z"
COUNT_BY = "2026-11-18T00:00:00Z"
MAX_ATTEMPTS = CQ.MAX_ATTEMPTS
WORLDS = 1000


def _t(s: str) -> float:
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp() / 3600.0


def load(root=None):
    record = CQ.record_path(root)
    rows = CQ.read(record)
    sub, done_before = {}, set()
    for r in rows:
        e, i, t = r.get("event"), r.get("id"), r.get("t", "")
        if e == "submitted" and t <= T_END:
            sub[i] = t
        if e in ("canceled",) and t < T0:
            done_before.add(i)
        if e == "finished" and t < T0 and r.get("outcome") != "DIED":
            done_before.add(i)
    trace = sorted((max(_t(t), _t(T0)), i, t) for i, t in sub.items() if i not in done_before)
    runs = [r for r in CP.runs(rows) if r.get("ended") and (r.get("started") or "") >= T0[:10]
            and r["ended"] <= T_END]
    dur = lambda r: (_t(r["ended"]) - _t(r["started"]))
    pool = [(r["outcome"], dur(r)) for r in runs if r["outcome"] in ("CLOSED", "NOT_CLOSED")]
    died = [dur(r) for r in runs if r["outcome"] == "DIED"]
    shares = []
    for r in runs:
        if r["outcome"] != "NOT_CLOSED" or not r.get("output"):
            continue
        p = Path(r["output"])
        if not p.exists():
            continue
        sp = CP.split(p.read_text(encoding="utf-8", errors="replace"), ended=r["ended"])["seconds"]
        v, rc = sp.get("verify"), sp.get("red cause")
        if v and rc:
            shares.append(v / (v + rc))
    return {"trace": trace, "pool": pool, "died": died, "p_death": len(died) / max(1, len(runs)),
            "shares": shares, "n_runs": len(runs)}


def draw_jobs(data, rng):
    jobs = {}
    for _at, i, _t_s in data["trace"]:
        outcome, hours = rng.choice(data["pool"])
        f = rng.choice(data["shares"]) if outcome == "NOT_CLOSED" else 1.0
        deaths = [rng.choice(data["died"]) if rng.random() < data["p_death"] else None
                  for _ in range(2 * MAX_ATTEMPTS)]
        jobs[i] = {"outcome": outcome, "H": hours, "V": f * hours, "L": (1 - f) * hours, "deaths": deaths}
    return jobs


def simulate(data, jobs, arm):
    """Replay one world under one arm. Returns per-job verdict and cause times (hours, absolute)."""
    slots = 3 if arm == "D" else 2
    split = arm in ("A", "PL")
    end = _t(T_END)
    queue = []                     # FIFO of (kind, job id, attempt)
    arrivals = [(at, i) for at, i, _ in data["trace"]]
    ai, now, busy, used = 0, arrivals[0][0] if arrivals else 0.0, [], 0.0
    verdict, cause, dcount = {}, {}, {}

    def start(kind, i, att):
        j = jobs[i]
        if kind == "loc" and att == 1:
            # the same draw as the close attempt that reached its verdict: a death BASE would have met at d,
            # V <= d < H, meets the localisation job at d - V (section 6: one death process, not two)
            d = j.get("_loc_death")
        else:
            k = dcount.get(i, 0)
            dcount[i] = k + 1
            d = j["deaths"][min(k, len(j["deaths"]) - 1)]
        if kind == "close":
            dur = j["V"] if split else j["H"]
            if split:
                j["_loc_death"] = (d - j["V"]) if d is not None and j["V"] <= d < j["H"] else None
        else:
            dur = j["L"]
        dies = d is not None and d < dur
        heapq.heappush(busy, (now + (d if dies else dur), kind, i, att, dies, now))

    while True:
        while len(busy) < slots and queue:
            start(*queue.pop(0))
        nxt_arr = arrivals[ai][0] if ai < len(arrivals) else float("inf")
        nxt_fin = busy[0][0] if busy else float("inf")
        if min(nxt_arr, nxt_fin) > end or (nxt_arr == float("inf") and nxt_fin == float("inf")):
            for (fin, kind, i, att, dies, st) in busy:
                used += end - st
            break
        if nxt_arr <= nxt_fin:
            now = nxt_arr
            queue.append(("close", arrivals[ai][1], 1))
            ai += 1
            continue
        fin, kind, i, att, dies, st = heapq.heappop(busy)
        now = fin
        used += fin - st
        j = jobs[i]
        if dies:
            if att < MAX_ATTEMPTS:
                queue.append((kind, i, att + 1))
            elif kind == "close":
                verdict[i] = now          # reported as DIED, no cause
            continue
        if kind == "close":
            verdict[i] = now
            if j["outcome"] == "NOT_CLOSED":
                if split:
                    if arm == "A" and j["L"] > 0:
                        queue.append(("loc", i, 1))
                else:
                    cause[i] = now
        else:
            cause[i] = now
    return verdict, cause, used


def metrics(data, jobs, verdict, cause, used):
    end, cut = _t(T_END), _t(COUNT_BY)
    counted = [(at, i) for at, i, _ in data["trace"] if at <= cut]
    m1 = statistics.median([verdict.get(i, end) - at for at, i in counted])
    reds = [(at, i) for at, i in counted if jobs[i]["outcome"] == "NOT_CLOSED"]
    m2 = statistics.median([cause.get(i, end) - at for at, i in reds]) if reds else 0.0
    m4 = sum(1 for _at, i, _ in data["trace"] if i not in verdict)
    m5 = sum(1 for _at, i in reds if i in cause) / len(reds) if reds else 1.0
    return {"M1": m1, "M2": m2, "M3": used, "M4": m4, "M5": m5}


def run(data, seed, worlds, plant):
    arms = ["BASE", "A", "D"] + (["PL"] if plant else [])
    out = {a: [] for a in arms}
    for w in range(worlds):
        rng = random.Random(f"{seed}:{w}")
        jobs = draw_jobs(data, rng)
        for a in arms:
            out[a].append(metrics(data, jobs, *simulate(data, jobs, a)))
    share = lambda f: sum(1 for k in range(worlds) if f(k)) / worlds
    b, A, D = out["BASE"], out["A"], out["D"]
    h = {
        "H1": share(lambda k: A[k]["M1"] <= 0.5 * b[k]["M1"]),
        "H2": share(lambda k: A[k]["M3"] <= 1.02 * b[k]["M3"]),
        "H3": share(lambda k: A[k]["M2"] <= 1.5 * b[k]["M2"]),
        "H4": share(lambda k: A[k]["M1"] <= D[k]["M1"]),
        "H5_A_keeps_causes": share(lambda k: A[k]["M5"] >= b[k]["M5"]),
    }
    verdicts = {"H1": h["H1"] >= 0.95, "H2": h["H2"] >= 0.95, "H3": h["H3"] >= 0.50, "H4": h["H4"] >= 0.50,
                "H5": h["H5_A_keeps_causes"] >= 0.95}
    if plant:
        pl0 = all(r["M5"] == 0 for r in out["PL"])
        verdicts["H5_plant_red"] = pl0
    med = {a: {m: round(statistics.median(r[m] for r in out[a]), 2) for m in ("M1", "M2", "M3", "M4", "M5")}
           for a in arms}
    return {"seed": seed, "worlds": worlds, "shares": h, "verdicts": verdicts, "medians": med}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--plant", action="store_true", help="add arm PL; H5 must read it RED")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root", help="the live root (default: the estate's)")
    a = ap.parse_args(argv)
    data = load(a.root)
    head = {"trace_jobs": len(data["trace"]), "pool": len(data["pool"]), "died": len(data["died"]),
            "p_death": round(data["p_death"], 4), "shares": len(data["shares"]), "runs": data["n_runs"]}
    results = [run(data, s, a.worlds, a.plant) for s in (a.seed or R24["seeds"]["fixed"])]
    ok = all(all(v for k, v in r["verdicts"].items() if k != "H5_plant_red") for r in results)
    if a.plant:
        ok = ok and all(r["verdicts"].get("H5_plant_red") for r in results)
    if a.json:
        print(json.dumps({"data": head, "results": results, "pass": ok}, indent=1))
    else:
        print("DATA", head)
        for r in results:
            print(f"seed {r['seed']} worlds {r['worlds']}: verdicts {r['verdicts']}")
            print("  shares", {k: round(v, 3) for k, v in r["shares"].items()})
            for arm, m in r["medians"].items():
                print(f"  {arm:5} {m}")
        print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
