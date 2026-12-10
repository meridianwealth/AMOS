"""MC gate for R-VERIFY-DESIGN-2026-12-10 section 6: the REPLICATION of section 4's question on new seeds.

Pre-registered in `research/R-VERIFY-DESIGN-2026-12-10.md` section 6, committed at 615f153e BEFORE this file was
written. Why a replication: section 4's pre-registration (70bbe8bf) named no gate (ask_readiness G1) and its input
label parsed as two inputs (F2); both are read at that commit, so only a re-registration cures them. Section 6
changes nothing of the question, model, inputs, decision rule, materiality or plants.

THE GATE UNDER TEST is `scripts/mc_verify_design.py` at blob c28fd61a, imported unchanged: this file adds no
simulation logic. It (i) computes the feasibility block BEFORE any world is scored
(`prereg_feasibility.require_inputs`, deciding input `worlds`, counted from the world grid with no outcome),
(ii) runs the gate under test's `run(seed, builds)` on section 6's seeds, (iii) applies the gate under test's own
decision rule, and (iv) writes the record `artifacts/mc_verify_design/rep_<run-on>.json` once (artifacts are
append-only: an existing record is never overwritten).

    py -3.14 scripts/mc_verify_design_rep.py --run-on 2026-12-11

DETERMINISM (S8): no wall clock; the fresh seed is the run day's ordinal, passed in. A fresh seed equal to one of
section 5's seeds (7, 20261210, 739960) is REFUSED, because section 6 registers that none is reused.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
sys.path.insert(0, HERE)

import mc_verify_design as G  # noqa: E402  the gate under test, unchanged
from adaptive_apex.governance import prereg_feasibility as PF  # noqa: E402

R24 = {
    "red": [
        "placebo: as the gate under test's, a layer with detection 0 added to H1 must NOT reduce H1's escapes by the "
        "material margin in any world; a reduction reads RED",
        "shared blindness: as the gate under test's, a same-model reading with RHO = 1 must catch NO SPEC fault in "
        "any world; a catch reads RED",
    ],
    "green": [
        "blind twin: a same-model reading with RHO = 0 catches at least one SPEC fault in every world, through the "
        "same simulate() path",
    ],
    "same_path": "every design, plant and twin runs through the gate under test's `simulate(design, world, builds, "
                 "rng)`, imported unchanged (blob c28fd61a)",
    "seeds": {"fixed": [11, 20261211], "fresh": "the run day's ordinal (--run-on)"},
}

FIXED = tuple(R24["seeds"]["fixed"])
SECTION5_SEEDS = frozenset({7, 20261210, 739960})
RECORD_DIR = os.path.join(REPO, "artifacts", "mc_verify_design")


def feasibility() -> dict:
    """The o4e block, read from the world grid alone, before any world is scored."""
    b = PF.require_inputs({"worlds": PF.times_entry(len(G.worlds()))})
    b["read_before_scoring"] = True
    return b


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True, help="YYYY-MM-DD; the fresh seed is its ordinal (S8)")
    ap.add_argument("--builds", type=int, default=G.BUILDS)
    ap.add_argument("--no-write", action="store_true", help="print only; a smoke, not a scored run")
    a = ap.parse_args(argv)
    fresh = _dt.date.fromisoformat(a.run_on).toordinal()
    seeds = list(FIXED) + [fresh]
    reused = sorted(set(seeds) & SECTION5_SEEDS)
    if reused:
        print(f"REFUSED: seed(s) {reused} were used by section 5; section 6 registers new seeds only "
              f"(run on another day)", file=sys.stderr)
        return 2
    path = os.path.join(RECORD_DIR, f"rep_{a.run_on}.json")
    if not a.no_write and os.path.exists(path):
        print(f"REFUSED: {path} exists; artifacts are append-only", file=sys.stderr)
        return 2
    feas = feasibility()                      # BEFORE any world is scored
    runs = [G.run(s, a.builds) for s in seeds]
    nW = runs[0]["worlds"]
    need = G.SHARE_OF * nW
    plants_ok = all(r["plants"]["placebo_red"] == 0 and r["plants"]["blind_red"] == 0
                    and r["plants"]["blind_twin_catches"] == nW for r in runs)
    stands = all(r["h4_beats_all_singles_and_h1_worlds"] >= need and r["h4_cost_ok_worlds"] >= need for r in runs)
    calib = all(r["h2_calibration_beats_h1_in_skim_worlds"] >= G.SHARE_OF * r["skim_worlds"] for r in runs)
    record = {"gate": "mc_verify_design_rep", "gate_under_test": "scripts/mc_verify_design.py@c28fd61a",
              "pre_registration": "615f153e", "run_on": a.run_on, "fresh_seed": fresh, "builds": a.builds,
              "feasibility": feas, "runs": runs, "plants_ok": plants_ok, "h4_stands": stands,
              "h2_calibration_works": calib}
    text = json.dumps(record, indent=1)
    if not a.no_write:
        from adaptive_apex.runtime.durable_replace import write_bytes
        os.makedirs(RECORD_DIR, exist_ok=True)
        write_bytes(path, (text + "\n").encode("utf-8"))
    print(text)
    verdict = "GREEN" if plants_ok else "RED"
    print(f"{verdict}: plants {'behave' if plants_ok else 'MISBEHAVE'}; H4 {'STANDS' if stands else 'DOES NOT STAND'} "
          f"under the pre-registered rule; H2 calibration {'WORKS' if calib else 'DOES NOT WORK'}")
    return 0 if plants_ok else 1


if __name__ == "__main__":
    sys.exit(main())
