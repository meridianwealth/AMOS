"""R-CL1442-1 gate: does O2' (a declared cut keyed on the vendor's split record,
research/cl1442/candidate_adjusted_breaks.py) withhold every vendor break it
claims to, never cut a correctly adjusted series without a large move on the
record's own bar, and never leave a break in what it serves?

Worlds (synthetic adjusted daily series, 600 bars, record at bar 400, daily
log returns Student-t with 3 df scaled to sd SD, SD drawn from 0.01-0.03):
  A  CORRECT: a correctly adjusted series, record date carries an ordinary bar
  N  NEWS:    correctly adjusted, the record's bar moves by m sd, m in
              {4, 6, 10, 15} (Kothari et al.'s case: a genuine return)
  R  RAW:     the split left inside: bars before the record x ratio, ratio
              in {1.5, 2, 4, 10} and reverse 0.5
  X  RESCALE: the TECH shape: bars before the record x 16 against a 4:1 record
  T  TWO:     two records, both raw, at bars 200 and 400
  M  MISDATE: a raw 2:1 left one bar AFTER the record's date (a stated miss)
  F  FLAT:    60 flat bars before the record, then a raw 2:1
Criteria (pre-registered in the note's section 8):
  C1  A: no cut, in every world
  C2  R, X, T, F: CUT in every world, served_from = the record's bar (T: 400)
  C3  every served series reads CLEAN when read again (nothing left inside)
  C4  N: cut iff m >= NOISE_K (8), exactly - the cost is stated, not hidden
  C5  M: reported (a stated miss), not scored
Plants (each must turn its criterion RED):
  --plant-no-floor  sd floor 0: F divides by zero or reads every move a break -> C2 RED (raises)
  --plant-oldest    cut at the OLDEST break, not the newest -> C3 RED on T
  --plant-any-day   read the largest move anywhere, not the record's bar -> C1 RED
Usage: py -3.14 scripts/mc_r_cl1442_1_adjusted_breaks.py --seed N --worlds W [--plant-...] [--out PATH]
"""
import argparse
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "research", "cl1442"))
import candidate_adjusted_breaks as cab  # noqa: E402

R24 = {
    "red": [
        "--plant-no-floor: SD_FLOOR 0. C2 RED on the FLAT world (sd 0 makes the "
        "reading divide by zero), which proves the floor is load-bearing.",
        "--plant-oldest: cut at the oldest break. C3 RED on the TWO world (the "
        "newer raw split is still served), which proves the cut must be at the newest.",
        "--plant-any-day: read the largest move anywhere. C1 RED on CORRECT worlds "
        "(a fat-tailed day elsewhere is cut), which proves the reading must be keyed "
        "on the vendor's record, Kothari et al.'s objection.",
    ],
    "green": [
        "O2' as built: C1-C4 hold on every world of the fixed and the fresh seeds",
    ],
    "same_path": ("every arm runs the SAME candidate read/cut on the SAME worlds; "
                  "a plant changes one function only"),
    "seeds": {"fixed": [20261214, 20261215], "fresh": "pre-registered in section 8"},
}

N_BARS, AT = 600, 400


def _t3(rng):
    # Student-t, 3 df, scaled to unit variance (var of t3 = 3)
    z = rng.gauss(0, 1)
    c = sum(rng.gauss(0, 1) ** 2 for _ in range(3))
    return z / math.sqrt(c / 3) / math.sqrt(3)


def _series(rng, sd, flat_before=None):
    px, p = [], 100.0
    for k in range(N_BARS):
        if flat_before is not None and flat_before - 61 <= k < flat_before:
            px.append(p)
            continue
        p *= math.exp(sd * _t3(rng))
        px.append(p)
    return px


def _dates():
    import datetime as dt
    d, out = dt.date(2010, 1, 4), []
    while len(out) < N_BARS:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


DATES = _dates()


def world(kind, rng, param=None):
    sd = rng.uniform(0.01, 0.03)
    if kind == "F":
        px = _series(rng, sd, flat_before=AT)
    else:
        px = _series(rng, sd)
    recs = [DATES[AT]]
    if kind == "N":
        # the record's bar moves m sd exactly (a genuine return)
        step = param * sd
        base = px[AT - 1] * math.exp(step)
        f = base / px[AT]
        px = px[:AT] + [v * f for v in px[AT:]]
        # m is in the series' ROBUST sd; recompute the realised z so C4 is
        # scored on what the reading sees
    if kind in ("R", "F"):
        ratio = param if param is not None else 2.0
        px = [v * ratio for v in px[:AT]] + px[AT:]
    if kind == "X":
        px = [v * 16 for v in px[:AT]] + px[AT:]
    if kind == "T":
        recs = [DATES[200], DATES[AT]]
        px = [v * 4 for v in px[:200]] + [v * 2 for v in px[200:AT]] + px[AT:]
    if kind == "M":
        px = [v * 2 for v in px[:AT + 1]] + px[AT + 1:]
    return list(zip(DATES, px)), recs


def realised_z(dated, rd, reader):
    # z of the record bar regardless of threshold: the UNPLANTED reader, K = 0
    k0 = cab.NOISE_K
    cab.NOISE_K = 0.0
    try:
        z = reader(dated, [rd]).breaks[0][1]
    finally:
        cab.NOISE_K = k0
    return z


def run(seed, worlds, plant):
    rng = random.Random(seed)
    if plant == "no-floor":
        cab.SD_FLOOR = 0.0
    orig_read = cab.read
    if plant == "oldest":
        def read_oldest(dated, records):
            r = orig_read(dated, records)
            if r.state != cab.CUT:
                return r
            first = min(d for d, _ in r.breaks)
            return cab.BreakReading(cab.CUT, r.breaks, r.unread, served_from=first,
                                    withheld=sum(1 for d, _ in dated if str(d)[:10] < first))
        cab.read = read_oldest
    if plant == "any-day":
        def read_any(dated, records):
            px = [v for _, v in dated]
            i = max(range(1, len(px)), key=lambda k: abs(math.log(px[k] / px[k - 1])))
            return orig_read(dated, [str(dated[i][0])[:10]])
        cab.read = read_any
    fails = {c: 0 for c in ("C1", "C2", "C3", "C4")}
    counts = {c: 0 for c in ("C1", "C2", "C3", "C4")}
    misdate_cut = misdate_n = 0
    errors = 0
    for _ in range(worlds):
        for kind, params in (("A", [None]), ("N", [4, 6, 10, 15]),
                             ("R", [1.5, 2, 4, 10, 0.5]), ("X", [None]),
                             ("T", [None]), ("M", [None]), ("F", [2.0])):
            for p in params:
                dated, recs = world(kind, rng, p)
                try:
                    r = cab.read(dated, recs)
                except Exception:                     # noqa: BLE001
                    errors += 1
                    if kind in ("R", "X", "T", "F"):
                        counts["C2"] += 1
                        fails["C2"] += 1
                    continue
                served = cab.cut(dated, r)
                if kind == "A":
                    counts["C1"] += 1
                    fails["C1"] += r.state != cab.CLEAN
                if kind in ("R", "X", "T", "F"):
                    counts["C2"] += 1
                    fails["C2"] += not (r.state == cab.CUT and r.served_from == DATES[AT])
                if kind == "N":
                    counts["C4"] += 1
                    z = abs(realised_z(dated, recs[0], orig_read))
                    fails["C4"] += (r.state == cab.CUT) != (z >= cab.NOISE_K)
                if kind == "M":
                    misdate_n += 1
                    misdate_cut += r.state == cab.CUT
                if kind != "M":
                    counts["C3"] += 1
                    again = orig_read(served, recs)
                    fails["C3"] += again.state != cab.CLEAN
    cab.read = orig_read
    cab.SD_FLOOR = 1e-4
    verdict = {c: ("GREEN" if fails[c] == 0 else "RED") for c in fails}
    return {"seed": seed, "worlds": worlds, "plant": plant, "counts": counts,
            "fails": fails, "verdict": verdict, "errors": errors,
            "C5_misdate_cut": f"{misdate_cut}/{misdate_n}",
            "overall": "GREEN" if all(v == "GREEN" for v in verdict.values()) else "RED"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--plant", choices=("no-floor", "oldest", "any-day"))
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    res = run(a.seed, a.worlds, a.plant)
    print(json.dumps(res, indent=1))
    if a.out:
        sys.path.insert(0, os.path.join(HERE, ".."))
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(res, indent=1), a.out)
    return 0 if res["overall"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
