"""R-CL1442-1 gate 3 (pre-registration 3, note section 14; gate 2 unchanged but for C6): does O2''(a) (research/cl1442/candidate_adjusted_breaks_2.py)
spare every genuine move a second reference refutes, cut every vendor break at
its record, cut an unreferenced record exactly when the reading crosses the
line (the stated cost, no wider), and never leave a break in what it serves?

Worlds: synthetic adjusted daily series, 600 bars, record at bar 400, daily
log returns Student-t (3 df) scaled to sd SD drawn from 0.01-0.03; ratio drawn
per world from {1.5, 2, 4, 10, 0.5}. An intraday reference, where a world has
one, is the session closes {date: close} of the RAW (or, marked, the ADJUSTED)
price, with timing noise N(0, 0.25 SD) on each session close (the last
intraday bar is not the daily close to the cent).
  A-REF   correct series, raw intraday reference
  N-REF   correct, the record bar moves m SD (m in 4, 6, 10, 15), raw intraday
  A-NOREF correct, no reference
  N-NOREF as N-REF, no reference
  A-ADJ   correct, intraday reference ADJUSTED (the vendor restated it)
  R-REF   the split left inside the daily, raw intraday
  R-ADJ   the split left inside, intraday ADJUSTED
  R-NOREF the split left inside, no reference
  X-REF   TECH's shape (bars before x16 on a 4:1 record), raw intraday
  X-VINT  TECH's shape, no intraday, a kept vintage that is correct
  X-NOREF TECH's shape, nothing
  T       two raw records (bars 200 and 400), no reference
  F       60 flat bars before the record, then a raw 2:1, no reference
  M       a raw 2:1 one bar AFTER the record's date (a stated miss)
Criteria (pre-registered in the note's section 14):
  C1  A-REF, N-REF: no cut
  C2  R-*, X-*, T, F: CUT with served_from = the record's bar (T: 400)
  C3  every served series reads with no CONFIRMED or UNREFERENCED break
  C4  A-NOREF, N-NOREF, A-ADJ: cut iff the realised |z| >= NOISE_K, exactly
  C6  never confirmed by a reference the world does not carry, on EVERY
      kind: a world with no intraday is never confirmed "intraday", one with
      no vintage never "vintage"; X-REF and R-ADJ by the intraday; X-VINT by
      the vintage or UNREFERENCED; R-NOREF by the ratio or UNREFERENCED (a
      genuine move of the session can hide the reference; still cut, C2)
  C5  M: reported; arm (b) on the same worlds: breaks served, reported
Plants (each must turn its criterion RED):
  --plant no-k2        intraday ignored -> C1 RED (N-REF's genuine moves cut)
  --plant adj-refutes  "intraday adjusted, daily correct" read as REFUTED ->
                       C2 RED (R-REF: a raw split served)
  --plant oldest       cut at the oldest break -> C3 RED on T
  --plant no-floor     sd floor 0 -> C2 RED on F
  --plant phantom      an UNREFERENCED break reported as confirmed by the
                       intraday -> C6 RED on the no-reference worlds
Usage: py -3.14 scripts/mc_r_cl1442_3_adjusted_breaks.py --seed N --worlds W [--plant P] [--out PATH]
"""
import argparse
import datetime as dt
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "research", "cl1442"))
import candidate_adjusted_breaks_2 as c2  # noqa: E402

R24 = {
    "red": [
        "--plant no-k2: the intraday reference ignored. C1 RED on N-REF (a genuine "
        "move of 10-15 SD on the record bar is cut), which proves the second "
        "reference is what spares Kothari et al.'s case.",
        "--plant adj-refutes: the ambiguous intraday reading taken as a refutation. "
        "C2 RED on R-REF (a raw split left inside is served), which proves the "
        "ambiguity must not refute.",
        "--plant oldest: cut at the oldest break. C3 RED on T.",
        "--plant no-floor: SD_FLOOR 0. C2 RED on F.",
        "--plant phantom: an unreferenced break named as intraday-confirmed. C6 RED "
        "on worlds with no intraday, which proves C6 reads the reference carried.",
    ],
    "green": ["O2''(a) as built: C1-C4 and C6 hold on every world of both fixed seeds (20261218, 20261219)"],
    "same_path": ("every arm runs the SAME candidate read/cut on the SAME worlds; a "
                  "plant changes one function or one constant only"),
    "seeds": {"fixed": [20261218, 20261219], "design": [1], "spent": [20261216, 20261217]},
}

N_BARS, AT = 600, 400
RATIOS = (1.5, 2.0, 4.0, 10.0, 0.5)


def _dates():
    d, out = dt.date(2010, 1, 4), []
    while len(out) < N_BARS:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


DATES = _dates()


def _t3(rng):
    z = rng.gauss(0, 1)
    c = sum(rng.gauss(0, 1) ** 2 for _ in range(3))
    return z / math.sqrt(c / 3) / math.sqrt(3)


def _true(rng, sd, flat=False):
    px, p = [], 100.0
    for k in range(N_BARS):
        if not (flat and AT - 61 <= k < AT):
            p *= math.exp(sd * _t3(rng))
        px.append(p)
    return px


def _intraday(rng, sd, px, raw_ratio):
    """Session closes of the intraday series: raw (before the record x ratio)
    or adjusted (raw_ratio None), each with timing noise."""
    out = {}
    for k, (d, v) in enumerate(zip(DATES, px)):
        f = raw_ratio if (raw_ratio and k < AT) else 1.0
        out[d] = v * f * math.exp(rng.gauss(0, 0.25 * sd))
    return out


def world(kind, rng, m=None):
    sd = rng.uniform(0.01, 0.03)
    ratio = 2.0 if kind in ("F", "M") else (4.0 if kind.startswith("X") else rng.choice(RATIOS))
    true = _true(rng, sd, flat=(kind == "F"))
    if kind.startswith("N"):
        f = true[AT - 1] * math.exp(m * sd) / true[AT]
        true = true[:AT] + [v * f for v in true[AT:]]
    recs = [(DATES[AT], ratio)]
    daily = list(true)
    if kind.startswith("R") or kind == "F":
        daily = [v * ratio for v in true[:AT]] + true[AT:]
    if kind.startswith("X"):
        daily = [v * 16 for v in true[:AT]] + true[AT:]
    if kind == "T":
        recs = [(DATES[200], 2.0), (DATES[AT], 2.0)]
        daily = [v * 4 for v in true[:200]] + [v * 2 for v in true[200:AT]] + true[AT:]
    if kind == "M":
        daily = [v * 2 for v in true[:AT + 1]] + true[AT + 1:]
    intr, vint = None, ()
    if kind.endswith("-REF"):
        intr = _intraday(rng, sd, true, ratio)
    if kind.endswith("-ADJ"):
        intr = _intraday(rng, sd, true, None)
    if kind == "X-VINT":
        vint = (list(zip(DATES, true)),)
    return list(zip(DATES, daily)), recs, intr, vint


def realised_z(dated):
    px = [v for _, v in dated]
    m, sd = c2._z(px, AT)
    return m / sd


KINDS = (("A-REF", [None]), ("N-REF", [4, 6, 10, 15]), ("A-NOREF", [None]),
         ("N-NOREF", [4, 6, 10, 15]), ("A-ADJ", [None]), ("R-REF", [None]),
         ("R-ADJ", [None]), ("R-NOREF", [None]), ("X-REF", [None]),
         ("X-VINT", [None]), ("X-NOREF", [None]), ("T", [None]), ("F", [None]),
         ("M", [None]))
EXPECT_BY = {"X-REF": ("intraday",), "R-ADJ": ("intraday",), "X-VINT": ("vintage", None),
             "R-NOREF": ("ratio", None)}


def run(seed, worlds, plant):
    rng = random.Random(seed)
    orig_judge, orig_read = c2.judge, c2.read
    if plant == "no-floor":
        c2.SD_FLOOR = 0.0
    if plant == "no-k2":
        c2.judge = lambda m, sd, e, d, prev, intraday, vintages: orig_judge(
            m, sd, e, d, prev, None, vintages)
    if plant == "adj-refutes":
        def judge_adj(m, sd, e, d, prev, intraday, vintages):
            if intraday and d in intraday and prev in intraday and abs(e) >= c2.WITNESS_MIN_LOG:
                mi = math.log(intraday[d] / intraday[prev])
                if abs(m - mi) <= c2.WITNESS_TOL * abs(e):
                    return c2.REFUTED, "intraday"
            return orig_judge(m, sd, e, d, prev, intraday, vintages)
        c2.judge = judge_adj
    if plant == "phantom":
        def judge_phantom(m, sd, e, d, prev, intraday, vintages):
            st, by = orig_judge(m, sd, e, d, prev, intraday, vintages)
            return (c2.CONFIRMED, "intraday") if st == c2.UNREFERENCED else (st, by)
        c2.judge = judge_phantom
    if plant == "oldest":
        def read_oldest(dated, records, intraday=None, vintages=()):
            r = orig_read(dated, records, intraday, vintages)
            if r.state != c2.CUT:
                return r
            cut = [b.date for b in r.breaks if b.state != c2.REFUTED]
            first = min(cut)
            return c2.BreakReading(c2.CUT, r.breaks, r.unread, served_from=first,
                                   withheld=sum(1 for d, _ in dated if str(d)[:10] < first))
        c2.read = read_oldest
    crit = ("C1", "C2", "C3", "C4", "C6")
    fails = {c: 0 for c in crit}
    counts = {c: 0 for c in crit}
    fail_kinds = {}
    misdate = [0, 0]
    arm_b_served = 0
    k1 = [0, 0]
    errors = 0
    for _ in range(worlds):
        for kind, params in KINDS:
            for p in params:
                dated, recs, intr, vint = world(kind, rng, p)
                try:
                    r = c2.read(dated, recs, intr, vint)
                except Exception:                      # noqa: BLE001
                    errors += 1
                    counts["C2"] += 1
                    fails["C2"] += 1
                    fail_kinds[f"C2:{kind}:raised"] = fail_kinds.get(f"C2:{kind}:raised", 0) + 1
                    continue
                served = c2.cut(dated, r)

                def fail(c, bad):
                    counts[c] += 1
                    if bad:
                        fails[c] += 1
                        key = f"{c}:{kind}"
                        fail_kinds[key] = fail_kinds.get(key, 0) + 1
                if kind in ("A-REF", "N-REF"):
                    fail("C1", r.state != c2.CLEAN)
                if kind[0] in "RXTF":
                    fail("C2", not (r.state == c2.CUT and r.served_from == DATES[AT]))
                if kind in ("A-NOREF", "N-NOREF", "A-ADJ"):
                    z = abs(realised_z(dated))
                    fail("C4", (r.state == c2.CUT) != (z >= c2.NOISE_K))
                bys = [b.by for b in r.breaks]
                carried = {"intraday"} if intr else set()
                carried |= {"vintage"} if vint else set()
                wrong = any(b in ("intraday", "vintage") and b not in carried for b in bys)
                if kind in EXPECT_BY:
                    by = [b.by for b in r.breaks if b.date == DATES[AT]]
                    fail("C6", wrong or len(by) != 1 or by[0] not in EXPECT_BY[kind])
                    if kind == "R-NOREF":
                        k1[0] += by == ["ratio"]
                        k1[1] += 1
                else:
                    fail("C6", wrong)
                if kind == "M":
                    misdate[0] += r.state == c2.CUT
                    misdate[1] += 1
                else:
                    again = orig_read(served, recs, intr, vint)
                    fail("C3", any(b.state != c2.REFUTED for b in again.breaks))
                # arm (b) on the same world: breaks it serves (reported)
                flag = c2.CUT_UNREFERENCED
                c2.CUT_UNREFERENCED = False
                try:
                    rb = orig_read(dated, recs, intr, vint)
                    sb = orig_read(c2.cut(dated, rb), recs, intr, vint)
                    arm_b_served += sum(1 for b in sb.breaks if b.state == c2.UNREFERENCED)
                finally:
                    c2.CUT_UNREFERENCED = flag
    c2.judge, c2.read, c2.SD_FLOOR = orig_judge, orig_read, 1e-4
    verdict = {c: ("GREEN" if fails[c] == 0 else "RED") for c in crit}
    return {"seed": seed, "worlds": worlds, "plant": plant, "counts": counts,
            "fails": fails, "fail_kinds": fail_kinds, "verdict": verdict, "errors": errors,
            "C5_misdate_cut": f"{misdate[0]}/{misdate[1]}",
            "arm_b_unreferenced_breaks_served": arm_b_served,
            "K1_confirms_R_NOREF": f"{k1[0]}/{k1[1]}",
            "overall": "GREEN" if all(v == "GREEN" for v in verdict.values()) else "RED"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--plant", choices=("no-k2", "adj-refutes", "oldest", "no-floor", "phantom"))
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
