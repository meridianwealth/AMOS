"""R-CL1302-1 gate, run 2 (the SECOND counted trial): the release O5'' names.

Session A10, F119 / CL-1302, 2026-12-21. Pre-registered in
research/R-CL1302-1-staged-adoption.md section 8, BEFORE this file existed. The
gate under test is run 1's scripts/mc_cl1302_adopt_attribution.py, imported
UNCHANGED (pinned by git blob 3a2c51fc742457fe2f0056d870cbc4719125d350); this
file is the wrapper and adds only the per-run named-release record and arm D2.

    py -3.14 scripts/mc_cl1302_2_named_release.py [--live ROOT] [--out PATH]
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
sys.path.insert(0, HERE)

import mc_cl1302_adopt_attribution as G1  # noqa: E402

PINNED_BLOB = "3a2c51fc742457fe2f0056d870cbc4719125d350"
R24 = G1.R24                                # run 1's literal, unchanged


def score_seed(seed: int, tmp: str) -> dict:
    rng = random.Random(seed)
    s = {"seed": seed, "D1_plants": 0, "D1_attributed": 0, "D2_attributed_runs": 0,
         "D2_named_not_onset_release": 0, "D2_crossing_named_crossed_into": 0,
         "D3_second": 0, "D3_attributed": 0, "D4_indep_first_attributed": 0,
         "D4_crossing_attributed_own_release": 0, "D4_plants_not_first": 0,
         "D5_looks": 0, "D5_agree": 0, "D6_o5p_missed_plants": 0}
    path = os.path.join(tmp, f"w{seed}.jsonl")
    for _ in range(R24["N"]):
        rows, truth = G1.world(rng)
        decided = set()
        for t in range(1, len(rows) + 1):
            so_far = rows[:t]
            offsets = G1.write(so_far, path)
            run = G1.LE.open_error_run(path, loop="fabric", ledger="planted")
            tail = G1.runs_of(so_far)
            open_truth = tail[-1] if tail and tail[-1][1] == t else None
            s["D5_looks"] += 1
            if open_truth is None:
                agree = run is None
            else:
                onset = open_truth[0]
                agree = (run is not None and run.length == t - onset
                         and run.onset_offset == offsets[onset])
                if agree and onset not in decided:
                    m_onset = offsets.index(run.onset_offset)
                    agree = G1.o5pp(so_far, m_onset) == G1.o5pp(so_far, onset)
            s["D5_agree"] += int(agree)
            if open_truth is None or open_truth[0] in decided:
                continue
            onset = open_truth[0]
            decided.add(onset)
            tr = truth[onset]
            att = G1.o5pp(so_far, onset)
            if att:
                # the release O5'' names is the onset row's (section 7); recorded per run
                m_onset = offsets.index(run.onset_offset)
                named = so_far[m_onset].get("release")
                s["D2_attributed_runs"] += 1
                s["D2_named_not_onset_release"] += int(named != rows[onset]["release"])
                if tr["kind"] == "crossing":
                    end = onset + tr["length"] - 1
                    crossed_into = rows[end]["release"]
                    s["D2_crossing_named_crossed_into"] += int(named == crossed_into)
                    s["D4_crossing_attributed_own_release"] += int(named == rows[onset]["release"])
            if tr["kind"] == "adoption":
                if tr["first_on_release"]:
                    s["D1_plants"] += 1
                    s["D1_attributed"] += int(att)
                    s["D6_o5p_missed_plants"] += int(not G1.o5p(so_far, onset))
                else:
                    s["D4_plants_not_first"] += 1
            if not tr["first_on_release"]:
                s["D3_second"] += 1
                s["D3_attributed"] += int(att)
            if tr["kind"] == "independent" and tr["first_on_release"]:
                s["D4_indep_first_attributed"] += int(att)
    s["pass"] = (s["D1_plants"] > 0 and s["D1_attributed"] == s["D1_plants"]
                 and s["D2_named_not_onset_release"] == 0 and s["D2_crossing_named_crossed_into"] == 0
                 and s["D3_attributed"] == 0 and s["D5_agree"] == s["D5_looks"]
                 and s["D6_o5p_missed_plants"] > 0)
    return s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default=r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        seeds = [score_seed(sd, tmp) for sd in R24["SEEDS"]]
        live = G1.live_replay(a.live, tmp)
    verdict = "GREEN" if all(s["pass"] for s in seeds) and live["pass"] else "RED"
    text = json.dumps({"pinned_gate_blob": PINNED_BLOB,
                       "R24": {k: list(v) if isinstance(v, tuple) else v for k, v in R24.items()},
                       "seeds": seeds, "live_replay": live, "verdict": verdict}, indent=1) + "\n"
    print(text, end="")
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
