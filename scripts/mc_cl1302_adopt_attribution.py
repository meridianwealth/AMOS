"""R-CL1302-1 gate: post-adoption attribution (O5'') against planted adopt timelines.

Session A10, F119 / CL-1302, 2026-12-21. Pre-registered at a123b8d8 in
research/R-CL1302-1-staged-adoption.md section 5, BEFORE this file existed; this
file implements that section and nothing else. It builds nothing in adaptive_apex/.

O5'' (section 4): an open error run is attributed to an adoption when its first
row is on release R, R is the newest release, and the loop has had no earlier
error run whose first row is on R. O5' (section 3, superseded) attributes when
the clean row just before the run is on a release other than R.

Every look goes through the BUILT adaptive_apex/health/loop_error.open_error_run
on a temporary file holding the ledger so far.

    py -3.14 scripts/mc_cl1302_adopt_attribution.py [--live ROOT] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)

from adaptive_apex.health import loop_error as LE  # noqa: E402

R24 = {"N": 400, "SEEDS": (1302, 20261221), "CYCLES": 60, "ADOPTS": (1, 3),
       "K_MAX": 5, "RUN_LEN": (3, 8), "P_CROSS": 0.3, "P_INDEP": 0.4}

LIVE_ROWS = (2395, 2410)          # the fabric's rows around M9, inclusive
LIVE_LEDGER = os.path.join("data", "prospecting", "loop_progress.jsonl")
LIVE_RELEASE = "r20261207-0ba5bb7"


def is_error(row: dict) -> bool:
    return bool(LE.error_fields(row))


def runs_of(rows):
    """[(onset, end_exclusive)] of consecutive error rows."""
    out, i = [], 0
    while i < len(rows):
        if is_error(rows[i]):
            j = i
            while j < len(rows) and is_error(rows[j]):
                j += 1
            out.append((i, j))
            i = j
        else:
            i += 1
    return out


def o5pp(rows, onset: int) -> bool:
    """O5'': first row on R, R the newest release, no earlier run whose first row is on R."""
    r = rows[onset].get("release")
    if r is None or r != rows[-1].get("release"):
        return False
    for a, _b in runs_of(rows[:onset]):
        if rows[a].get("release") == r:
            return False
    return True


def o5p(rows, onset: int) -> bool:
    """O5' (superseded): the clean row just before the run is on another release."""
    if onset == 0:
        return False
    return rows[onset - 1].get("release") != rows[onset].get("release")


def world(rng: random.Random):
    """One loop's ledger and the truth of each run, as section 5 states it."""
    C = R24["CYCLES"]
    while True:
        n_adopt = rng.randint(*R24["ADOPTS"])
        adopts = sorted(rng.sample(range(6, C - 14), n_adopt))
        runs = []                                     # (onset, length, kind)
        pa = rng.choice(adopts)
        runs.append((pa + rng.randint(0, R24["K_MAX"]), rng.randint(*R24["RUN_LEN"]), "adoption"))
        others = [a for a in adopts if a != pa]
        if others and rng.random() < R24["P_CROSS"]:
            a = rng.choice(others)
            on = a - rng.randint(1, 2)
            runs.append((on, max(rng.randint(*R24["RUN_LEN"]), a - on + 1), "crossing"))
        if rng.random() < R24["P_INDEP"]:
            runs.append((rng.randint(1, C - 9), rng.randint(*R24["RUN_LEN"]), "independent"))
        runs.sort()
        ok = all(o + l < C for o, l, _ in runs) and runs[0][0] >= 1
        for (o1, l1, _), (o2, _l2, _) in zip(runs, runs[1:]):
            ok = ok and o1 + l1 < o2                  # a clean row between any two
        if ok:
            break
    rel, k = [], 0
    for c in range(C):
        while k < len(adopts) and c >= adopts[k]:
            k += 1
        rel.append(f"r{k}")
    err = [None] * C
    for o, l, kind in runs:
        for c in range(o, o + l):
            err[c] = kind
    rows = []
    for c in range(C):
        row = {"cycle_on": f"d{c:03d}", "release": rel[c], "seq": c}
        if err[c]:
            row["presence_refresh_error"] = f"planted {err[c]}"
        rows.append(row)
    truth, seen = {}, set()
    for o, l, kind in runs:
        r = rel[o]
        truth[o] = {"kind": kind, "length": l, "first_on_release": r not in seen}
        seen.add(r)
    return rows, truth


def write(rows, path):
    offsets, pos = [], 0
    with open(path, "wb") as fh:
        for r in rows:
            b = (json.dumps(r, sort_keys=True) + "\n").encode("utf-8")
            offsets.append(pos)
            fh.write(b)
            pos += len(b)
    return offsets


def score_seed(seed: int, tmp: str) -> dict:
    rng = random.Random(seed)
    s = {"seed": seed, "C1_plants": 0, "C1_attributed": 0, "C2_crossing": 0, "C2_attributed": 0,
         "C3_second": 0, "C3_attributed": 0, "C4a_indep_first_attributed": 0,
         "C4b_plants_not_first": 0, "C5_looks": 0, "C5_agree": 0, "C6_o5p_missed_plants": 0}
    path = os.path.join(tmp, f"w{seed}.jsonl")
    for _ in range(R24["N"]):
        rows, truth = world(rng)
        decided = set()
        for t in range(1, len(rows) + 1):
            so_far = rows[:t]
            offsets = write(so_far, path)
            run = LE.open_error_run(path, loop="fabric", ledger="planted")
            tail = runs_of(so_far)
            open_truth = tail[-1] if tail and tail[-1][1] == t else None
            s["C5_looks"] += 1
            if open_truth is None:
                agree = run is None
            else:
                onset = open_truth[0]
                agree = (run is not None and run.length == t - onset
                         and run.onset_offset == offsets[onset])
                if agree and onset not in decided:
                    m_onset = offsets.index(run.onset_offset)
                    agree = o5pp(so_far, m_onset) == o5pp(so_far, onset)
            s["C5_agree"] += int(agree)
            if open_truth is None or open_truth[0] in decided:
                continue
            onset = open_truth[0]
            decided.add(onset)
            tr = truth[onset]
            att = o5pp(so_far, onset)
            if tr["kind"] == "adoption":
                if tr["first_on_release"]:
                    s["C1_plants"] += 1
                    s["C1_attributed"] += int(att)
                    s["C6_o5p_missed_plants"] += int(not o5p(so_far, onset))
                else:
                    s["C4b_plants_not_first"] += 1
            if tr["kind"] == "crossing":
                s["C2_crossing"] += 1
                s["C2_attributed"] += int(att)
            if not tr["first_on_release"]:
                s["C3_second"] += 1
                s["C3_attributed"] += int(att)
            if tr["kind"] == "independent" and tr["first_on_release"]:
                s["C4a_indep_first_attributed"] += int(att)
    s["pass"] = (s["C1_plants"] > 0 and s["C1_attributed"] == s["C1_plants"]
                 and s["C2_attributed"] == 0 and s["C3_attributed"] == 0
                 and s["C5_agree"] == s["C5_looks"] and s["C6_o5p_missed_plants"] > 0)
    return s


def live_replay(live: str, tmp: str) -> dict:
    src = os.path.join(live, LIVE_LEDGER)
    lo, hi = LIVE_ROWS
    rows = []
    with open(src, encoding="utf-8", errors="replace") as fh:
        for i, line in enumerate(fh):
            if i > hi:
                break
            if i >= lo:
                rows.append(json.loads(line))
    path = os.path.join(tmp, "live.jsonl")
    offsets = write(rows, path)
    run = LE.open_error_run(path, loop="fabric", ledger=LIVE_LEDGER)
    out = {"rows": [lo, hi], "run_open": run is not None}
    if run is not None:
        onset = offsets.index(run.onset_offset)
        out.update({"onset_row": lo + onset, "onset_release": rows[onset].get("release"),
                    "o5pp": o5pp(rows, onset), "o5p": o5p(rows, onset)})
    out["pass"] = bool(out.get("o5pp") and not out.get("o5p")
                       and out.get("onset_release") == LIVE_RELEASE)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default=r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        seeds = [score_seed(sd, tmp) for sd in R24["SEEDS"]]
        live = live_replay(a.live, tmp)
    verdict = "GREEN" if all(s["pass"] for s in seeds) and live["pass"] else "RED"
    text = json.dumps({"R24": {k: list(v) if isinstance(v, tuple) else v for k, v in R24.items()},
                       "seeds": seeds, "live_replay": live, "verdict": verdict}, indent=1) + "\n"
    print(text, end="")
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
