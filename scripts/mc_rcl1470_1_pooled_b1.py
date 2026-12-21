r"""R-CL1470-1 step 4 gate: does decision B's B1, read POOLED over fresh seeds, establish B-HOLD over B-END after CL-966?

F118 / CL-1470 (session A4, 2026-12-21). Pre-registered in `research/R-CL1470-cl409-flip-localised.md` section 4
(b71f19d1) BEFORE this file existed; committed alone after it and run once as committed.

    py -3.14 scripts/mc_rcl1470_1_pooled_b1.py [--record artifacts/mc_rcl1470_1_pooled_b1/run_2026-12-21.json]

The gate under test, `scripts/mc_cl409_g4_intraday.py`, is pinned at blob 8c3ce08ab6ab2c9f325b02b8944185eaf9ed3bcc and
its `run_b_seed`, `two_prop_p` and `B_KS` are called unchanged. This file only pools and reads. Writes only with
--record, through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": ["plant: B-PLANT (the gate's own arm that reproduces B-END) read pooled against B-END must NOT be over it "
            "(margin below 0.05 or p at least 0.01) at both k"],
    "green": ["O5: pooled over the fresh seeds, B-END's permissive rate exceeds B-HOLD's by at least 0.05 with "
              "two_prop_p below 0.01, at each k"],
    "same_path": ("every read pools the SAME run_b_seed output of the pinned gate; reads differ only in which two "
                  "arms are compared"),
    "seeds": {"fixed": [14701, 14702, 14703, 14704, 14705], "fresh": "the fixed list is the fresh draw, declared "
              "at b71f19d1 before any run; the gate's own seeds and seeds 1-5 are seen and not scored"},
}

GATE_BLOB = "8c3ce08ab6ab2c9f325b02b8944185eaf9ed3bcc"
MARGIN, P_BAR, WORLDS = 0.05, 0.01, 200


def _gate():
    blob = subprocess.run(["git", "-C", str(REPO), "hash-object", "scripts/mc_cl409_g4_intraday.py"],
                          capture_output=True, text=True).stdout.strip()
    if blob != GATE_BLOB:
        raise SystemExit(f"REFUSED: the gate under test is blob {blob}, not the pinned {GATE_BLOB}")
    spec = importlib.util.spec_from_file_location("_cl409", REPO / "scripts" / "mc_cl409_g4_intraday.py")
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    return g


def pooled(g, by_seed, k, a, b):
    xa = sum(r["by_k"][k][a]["permissive"] for r in by_seed.values())
    na = sum(r["by_k"][k][a]["scored"] for r in by_seed.values())
    xb = sum(r["by_k"][k][b]["permissive"] for r in by_seed.values())
    nb = sum(r["by_k"][k][b]["scored"] for r in by_seed.values())
    margin = (xa / na if na else 0.0) - (xb / nb if nb else 0.0)
    p = g.two_prop_p(xa, na, xb, nb)
    return {"a": a, "b": b, "a_counts": [xa, na], "b_counts": [xb, nb], "margin": round(margin, 4), "p": p,
            "over": margin >= MARGIN and p < P_BAR}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--record")
    a = ap.parse_args()
    g = _gate()
    seeds = R24["seeds"]["fixed"]
    by_seed = {s: g.run_b_seed(s, WORLDS) for s in seeds}
    reads, per_seed = {}, {}
    for k in g.B_KS:
        reads[f"k{k}|O5"] = pooled(g, by_seed, k, "B-END", "B-HOLD")
        reads[f"k{k}|plant"] = pooled(g, by_seed, k, "B-END", "B-PLANT")
    for s, r in by_seed.items():
        per_seed[str(s)] = {}
        for k in g.B_KS:
            e, h = r["by_k"][k]["B-END"], r["by_k"][k]["B-HOLD"]
            m = (e["rate"] or 0) - (h["rate"] or 0)
            per_seed[str(s)][f"k{k}"] = {"END": [e["permissive"], e["scored"]], "HOLD": [h["permissive"], h["scored"]],
                                        "margin": round(m, 4), "every_cell_b1": m >= MARGIN and
                                        g.two_prop_p(e["permissive"], e["scored"], h["permissive"], h["scored"]) < P_BAR}
    plant_held = not any(reads[f"k{k}|plant"]["over"] for k in g.B_KS)
    o5 = all(reads[f"k{k}|O5"]["over"] for k in g.B_KS)
    verdict = ("PLANT FAILED: no verdict" if not plant_held else
               "O5 HOLDS: re-register B1 pooled (to Hussain by the 46.3 route)" if o5 else
               "O5 FAILS: fall back to O1, the RED stands")
    out = {"gate": "scripts/mc_rcl1470_1_pooled_b1.py", "prereg": "b71f19d1", "gate_under_test_blob": GATE_BLOB,
           "R24": R24, "worlds": WORLDS, "reads": reads, "per_seed": per_seed,
           "every_cell_b1_failures": sum(1 for s in per_seed.values() for c in s.values() if not c["every_cell_b1"]),
           "verdict": verdict}
    text = json.dumps(out, indent=1, default=str)
    print(text)
    if a.record:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.record)


if __name__ == "__main__":
    main()
