"""R-CL1476-1 gate: a run-room command's duration is read against its own limit, from the emit's wall time sampled
all day and from the run store, and warned at a third of the limit (PROVISIONAL, F120 / CL-1476).

    py -3.14 scripts/mc_rcl1476_headroom.py                 # fixed seeds
    py -3.14 scripts/mc_rcl1476_headroom.py --seed N        # plus a fresh one
    py -3.14 scripts/mc_rcl1476_headroom.py --record        # through gate_report.write_record

Pre-registered in research/R-CL1476-command-headroom.md section 4 (commit 10198ac0), before this script and before
any build code.
  M1  live, read-only: emit_wall on the live L.json equals mtime minus emitted_at computed here; grade over the live
      run store and that one sample is REPORTED with its N, not predicted.
  M2  400 planted duration histories per seed (60 samples, 120 s limit, base 3-60 s, creep 0-3% a sample linear or
      compounding, lognormal load sigma 0.1-0.4, bursts x1.5-2.5 on 1 sample in 10 in half the worlds). Lines T1 (the
      BUILD's grade), T2 (> 60 s), T3 (at 120 s), XmR (alive.xmr_limit of the first 10). PASS: T1 recall >= 0.95,
      T1 recall >= T2's, T1 recall >= XmR's on smooth worlds without bursts. Precision and lead reported, not gated.
  M3  grade equals the reference rule of section 4 on every planted and boundary world (outcome).
  M4  sample_emit: one row per new seq, none for a repeat, none and no raise for a missing, torn or meta-less L.json.
  M5  the gate's own plants: (a) median for worst turns M2 or M3 RED; (b) grading across releases turns M3 RED;
      (c) a sampler appending every poll turns M4 RED; (d) the AMBER line at the limit turns M2 RED (lead 0).

AMENDED 2026-12-21 (comment only), after the first scored run (record artifacts/mc_rcl1476_headroom/run_2026-12-21.json,
GREEN): the first commit of this file, 4e1d6f84, also carried its NON_RECORD_SITES declaration in
adaptive_apex/governance/gate_report.py (the census requires it in the same commit). This file is committed ALONE
again so that the gate under the results is a commit that carries the gate only. No invariant, threshold or seed
changed.
AMENDED AGAIN 2026-12-21: R24's "seeds" entry is written as the literal [20261221, 1476], the same values that
FIXED_SEEDS holds, because the R-24 (c) census reads R24 as a literal and `list(FIXED_SEEDS)` is a call. Committed
alone. No invariant, threshold or seed changed.

Reads the live tree read-only. Writes nothing but temporary planted files and, under --record, its own record.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import random
import statistics
import sys
import tempfile
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report                              # noqa: E402
from adaptive_apex.runtime import durable_replace as dr                       # noqa: E402
from adaptive_apex.health.checkers.alive import xmr_limit                     # noqa: E402

try:
    from adaptive_apex.health import command_headroom as CH                   # noqa: E402
except ImportError:                                                           # the build is not landed
    CH = None

BUILT = CH is not None and all(hasattr(CH, n) for n in
                               ("WARN_FRACTION", "emit_wall", "sample_emit", "grade", "headroom_receipt"))

FIXED_SEEDS = (20261221, 1476)
RECORD = REPO / "artifacts" / "mc_rcl1476_headroom" / "run_2026-12-21.json"
LIVE = pathlib.Path(os.environ.get("AMOS_LIVE_ROOT", r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"))
LIVE_L = pathlib.Path(os.environ.get("AMOS_LIVE_L",
                                     r"C:\dev\AdaptiveApex\apex_wiring_charter_v41\charter\state\L.json"))
LIMIT = 120.0
WORLDS, SAMPLES, XMR_N = 400, 60, 10
CUR, OLD = "r-current", "r-old"

R24 = {
    "red": ["emit_wall disagrees with mtime minus emitted_at on the live L.json (M1)",
            "T1 misses more than 1 timing-out world in 20, or warns on fewer than T2 or than XmR on smooth worlds (M2)",
            "grade's outcome differs from the pre-registered rule on any world (M3)",
            "the sampler appends twice for one seq, misses a new seq, or raises on a bad L.json (M4)",
            "any of the four gate plants passes the invariant it targets (M5)"],
    "green": ["emit_wall exact on the live file; the live grade reported with N (M1)",
              "T1 recall >= 0.95 and >= T2 and >= XmR on smooth worlds (M2)",
              "grade == reference on every world (M3); the sampler idempotent and silent on bad input (M4)"],
    "same_path": "plants and the built grade and sampler run on the same seeded histories, the same boundary worlds "
                 "and the same planted L.json files; only the statistic, the release filter, the dedupe or the "
                 "line differs",
    "seeds": {"fixed": [20261221, 1476], "fresh": "--seed N, any integer"},
}


# ------------------------------------------------------------------------------ the independent reference (sec. 4)
def _timed_out(run):
    return str(run.get("detail") or "").startswith("timed out after")


def ref_grade(samples, runs, limits, release_id):
    graded = []
    w = [s["wall_s"] for s in samples if s.get("release_id") == release_id and s.get("wall_s") is not None]
    if w and "CMD-006" in limits:
        graded.append((max(w), limits["CMD-006"]))
    timeout = False
    for cmd, lim in limits.items():
        d = [r["dur_s"] for r in runs if r.get("cmd") == cmd and r.get("dur_s") is not None]
        timeout = timeout or any(_timed_out(r) for r in runs if r.get("cmd") == cmd)
        if d and lim:
            graded.append((max(d), lim))
    if not graded and not timeout:
        return "SKIPPED"
    if timeout or any(x >= lim for x, lim in graded):
        return "RED"
    if any(x > lim / 3.0 for x, lim in graded):
        return "AMBER"
    return "GREEN"


def _sample(wall, rel=CUR, seq=1):
    return {"seq": seq, "wall_s": wall, "release_id": rel}


# ------------------------------------------------------------------------------------------------- M1 live
def m1_live():
    out, fails = {}, []
    try:
        meta = json.loads(LIVE_L.read_text(encoding="utf-8"))["meta"]
        mtime = os.path.getmtime(LIVE_L)
        st = time.mktime(time.strptime(meta["emitted_at"], "%Y-%m-%dT%H:%M:%S"))
        mine = round(mtime - st, 3)
        built = CH.emit_wall(meta, mtime)
        out["m1_live"] = {"seq": meta.get("seq"), "emitted_at": meta.get("emitted_at"), "wall_s_gate": mine,
                          "wall_s_build": built}
        if built is None or abs(built - mine) > 1e-6:
            fails.append(f"M1: emit_wall {built} != {mine}")
        runs_path = LIVE / "data" / "runs" / "runs.jsonl"
        runs = [json.loads(x) for x in runs_path.read_text(encoding="utf-8").splitlines() if x.strip()]
        from adaptive_apex.runtime.command_executor import COMMAND_MAP
        limits = {k: v.timeout_s for k, v in COMMAND_MAP.items()}
        o, line, _ = CH.grade([_sample(mine)], [r for r in runs if "dur_s" in r], limits, CUR)
        out["m1_live"]["grade"] = o
        out["m1_live"]["line"] = line
    except Exception as exc:                                   # noqa: BLE001 - said, and RED
        fails.append(f"M1: live read failed: {type(exc).__name__}: {exc}")
    out["m1_fails"] = fails
    return out


# --------------------------------------------------------------------------------------------- M2 histories
def world(rng):
    base = rng.uniform(3, 60)
    creep = rng.uniform(0, 0.03)
    compound = rng.random() < 0.5
    sigma = rng.uniform(0.1, 0.4)
    bursts = rng.random() < 0.5
    xs = []
    for i in range(SAMPLES):
        trend = base * ((1 + creep) ** i if compound else (1 + creep * i))
        x = trend * math.exp(rng.gauss(-sigma * sigma / 2, sigma))
        if bursts and rng.random() < 0.1:
            x *= rng.uniform(1.5, 2.5)
        xs.append(x)
    return xs, bursts


def first_timeout(xs):
    return next((i for i, x in enumerate(xs) if x >= LIMIT), None)


def warn_build(xs, grade_f):
    for i in range(len(xs)):
        o, _, _ = grade_f([_sample(x, CUR, k) for k, x in enumerate(xs[:i + 1])], [], {"CMD-006": LIMIT}, CUR)
        if o in ("AMBER", "RED"):
            return i
    return None


def warn_line(xs, line):
    return next((i for i, x in enumerate(xs) if x > line or (line >= LIMIT and x >= LIMIT)), None)


def warn_xmr(xs):
    lim = xmr_limit(xs[:XMR_N])
    if lim is None:
        return None
    return next((i for i, x in enumerate(xs) if i >= XMR_N and x > lim), None)


def score(worlds, warns):
    hit = lead = warned = true_warned = 0
    leads = []
    to = [(xs, w) for (xs, _), w in zip(worlds, warns) if first_timeout(xs) is not None]
    for xs, w in to:
        t = first_timeout(xs)
        if w is not None and w <= t - 1:
            hit += 1
            leads.append(t - w)
    for (xs, _), w in zip(worlds, warns):
        if w is not None:
            warned += 1
            true_warned += first_timeout(xs) is not None
    return {"timing_out": len(to), "recall": round(hit / len(to), 4) if to else None,
            "precision": round(true_warned / warned, 4) if warned else None,
            "median_lead": statistics.median(leads) if leads else 0}


def m2(seed, grade_f):
    rng = random.Random(seed)
    ws = [world(rng) for _ in range(WORLDS)]
    smooth = [w for w in ws if not w[1]]
    res = {}
    for name, f in (("T1", lambda xs: warn_build(xs, grade_f)), ("T2", lambda xs: warn_line(xs, LIMIT / 2)),
                    ("T3", lambda xs: warn_line(xs, LIMIT)), ("XmR", warn_xmr)):
        res[name] = score(ws, [f(xs) for xs, _ in ws])
        res[name + "_smooth"] = score(smooth, [f(xs) for xs, _ in smooth])
    fails = []
    r1, r2 = res["T1"]["recall"] or 0, res["T2"]["recall"] or 0
    if r1 < 0.95:
        fails.append(f"M2 seed {seed}: T1 recall {r1} < 0.95")
    if r1 < r2:
        fails.append(f"M2 seed {seed}: T1 recall {r1} < T2 {r2}")
    s1, sx = res["T1_smooth"]["recall"] or 0, res["XmR_smooth"]["recall"] or 0
    if s1 < sx:
        fails.append(f"M2 seed {seed}: T1 smooth recall {s1} < XmR {sx}")
    return res, fails


# ------------------------------------------------------------------------------------------------ M3 exact
def m3_worlds(seed):
    rng = random.Random(seed + 3)
    lim = {"CMD-006": 120, "CMD-007": 300}
    ws = [([], [], lim), ([_sample(40.0)], [], lim), ([_sample(40.001)], [], lim), ([_sample(120.0)], [], lim),
          ([_sample(119.9)], [], lim), ([_sample(200.0, OLD)], [], lim),
          ([_sample(200.0, OLD), _sample(10.0)], [], lim),
          ([], [{"cmd": "CMD-007", "dur_s": 300.0, "detail": "timed out after 300s - killed"}], lim),
          ([], [{"cmd": "CMD-007", "dur_s": 100.0, "detail": "verified"}], lim),
          ([], [{"cmd": "CMD-007", "dur_s": 100.001, "detail": "verified"}], lim),
          ([_sample(3.0), _sample(3.0), _sample(39.0, seq=3)], [], lim),
          ([_sample(5.0), _sample(5.0), _sample(60.0)], [], lim)]
    for _ in range(300):
        ss = [_sample(rng.uniform(0, 160), rng.choice((CUR, CUR, OLD)), k) for k in range(rng.randint(0, 6))]
        rs = [{"cmd": rng.choice(("CMD-006", "CMD-007")), "dur_s": rng.uniform(0, 320),
               "detail": rng.choice(("verified", "verified", "timed out after 120s - killed"))}
              for _ in range(rng.randint(0, 3))]
        ws.append((ss, rs, lim))
    return ws


def m3(seed, grade_f):
    fails = []
    for i, (ss, rs, lim) in enumerate(m3_worlds(seed)):
        want = ref_grade(ss, rs, lim, CUR)
        got = grade_f(ss, rs, lim, CUR)[0]
        if got != want:
            fails.append(f"M3 seed {seed} world {i}: grade {got} != reference {want}")
    return fails


# ------------------------------------------------------------------------------------------------ M4 sampler
def m4(tmp, sample_f):
    fails = []
    root = pathlib.Path(tmp)
    charter = root / "charter"
    (charter / "state").mkdir(parents=True, exist_ok=True)
    lp = charter / "state" / "L.json"
    store = root / "data" / "health" / "command_headroom" / "emit_times.jsonl"
    rel = {"release_id": CUR, "commit": "0" * 40}

    def rows():
        return [json.loads(x) for x in store.read_text(encoding="utf-8").splitlines() if x.strip()] \
            if store.exists() else []

    def put(seq, at):
        dr.write_text(lp, json.dumps({"meta": {"seq": seq, "emitted_at": at}}))
    try:
        sample_f(str(root), str(charter), "2026-12-21T21:00:00", release=rel)          # no L.json
        if rows():
            fails.append("M4: a row with no L.json")
        bad = '{"meta": {"seq": 1, "emitt'                                              # torn
        dr.write_text(lp, bad)
        sample_f(str(root), str(charter), "2026-12-21T21:00:00", release=rel)
        bad = '{"other": 1}'                                                            # no meta
        dr.write_text(lp, bad)
        sample_f(str(root), str(charter), "2026-12-21T21:00:00", release=rel)
        if rows():
            fails.append("M4: a row from a torn or meta-less L.json")
        put(7, time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 30)))
        sample_f(str(root), str(charter), "2026-12-21T21:05:00", release=rel)
        sample_f(str(root), str(charter), "2026-12-21T21:10:00", release=rel)
        if len(rows()) != 1:
            fails.append(f"M4: {len(rows())} rows for one seq polled twice")
        put(8, time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 20)))
        sample_f(str(root), str(charter), "2026-12-21T21:15:00", release=rel)
        if len(rows()) != 2:
            fails.append(f"M4: {len(rows())} rows after a new seq (want 2)")
    except Exception as exc:                                   # noqa: BLE001 - a raise is the failure
        fails.append(f"M4: sampler raised {type(exc).__name__}: {exc}")
    return fails


# ------------------------------------------------------------------------------------------------ M5 plants
def _grade_median(samples, runs, limits, release_id):
    med = [dict(s, wall_s=statistics.median([x["wall_s"] for x in samples if x.get("release_id") == release_id]))
           for s in samples if s.get("release_id") == release_id]
    return CH.grade(med[:1], runs, limits, release_id)


def _grade_all_releases(samples, runs, limits, release_id):
    return CH.grade([dict(s, release_id=release_id) for s in samples], runs, limits, release_id)


def _grade_at_limit(samples, runs, limits, release_id):
    o, line, rows = CH.grade(samples, runs, limits, release_id)
    return ("GREEN" if o == "AMBER" else o), line, rows


def _sample_every_poll(live, charter_root, observed_at, *, release=None):
    store = pathlib.Path(live) / "data" / "health" / "command_headroom" / "emit_times.jsonl"
    ok = CH.sample_emit(live, charter_root, observed_at, release=release)
    if not ok and store.exists() and store.read_text(encoding="utf-8").strip():
        text = store.read_text(encoding="utf-8")
        dup = text + text.splitlines()[-1] + "\n"
        dr.write_text(store, dup)
    return True


def run(seeds):
    out = {"r24": R24}
    if not BUILT:
        return {**out, "verdict": "RED (1 failure(s))",
                "failures": ["adaptive_apex/health/command_headroom.py (WARN_FRACTION, emit_wall, sample_emit, grade, "
                             "headroom_receipt) does not exist (the build is not landed)"]}
    fails = []
    out.update(m1_live())
    fails += out["m1_fails"]
    out["warn_fraction"] = CH.WARN_FRACTION
    if abs(CH.WARN_FRACTION - 1 / 3) > 1e-12:
        fails.append(f"WARN_FRACTION {CH.WARN_FRACTION} is not the pre-registered 1/3")
    out["m2"], out["plants"] = {}, {}
    for s in seeds:
        res, f = m2(s, CH.grade)
        out["m2"][s] = res
        fails += f
        fails += m3(s, CH.grade)
        pa = m2(s, _grade_median)[1] + m3(s, _grade_median)
        pb = m3(s, _grade_all_releases)
        pd = m2(s, _grade_at_limit)[1]
        out["plants"][s] = {"a_median": bool(pa), "b_all_releases": bool(pb), "d_line_at_limit": bool(pd)}
        fails += [f"M5 seed {s}: plant ({k}) passed" for k, v in
                  (("a", pa), ("b", pb), ("d", pd)) if not v]
    with tempfile.TemporaryDirectory() as tmp:
        fails += m4(tmp, CH.sample_emit)
    with tempfile.TemporaryDirectory() as tmp:
        pc = m4(tmp, _sample_every_poll)
    out["plants"]["c_every_poll"] = bool(pc)
    if not pc:
        fails.append("M5: plant (c) passed M4")
    out["verdict"] = "GREEN" if not fails else f"RED ({len(fails)} failure(s))"
    out["failures"] = fails[:60]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    res = run(list(FIXED_SEEDS) + (a.seed or []))
    text = json.dumps(res, indent=1, default=str)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
