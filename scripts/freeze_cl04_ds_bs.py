"""Freeze D-S and B-S for the regime-sizing shadow record (F11 / CL-04, RULING R-CL04-1 re-ask,
RULED "yes" 2026-12-10: sizing stays constant 1.0; D-S and B-S go to the shadow record as the
forward test).

WHAT IS FROZEN, AND FROM WHERE. Exactly what step 4's gate scored as world S
(`scripts/mc_cl1370_predictor_sizing.py`, record `artifacts/mc_cl1370_predictor_sizing/
run_20261210.json`), rebuilt by the gate's OWN functions on the same held book:
  - B-S's tiers: `research/R-CL04-step1-break.py` `tiers_from` (world "S"), checked equal to the
    run record's `worlds.S.tiers` to 3 dp, or this refuses;
  - D-S's per-state fit-window CDFs of the monitor's MODEL fragility: the gate's `build`;
  - the decay monitor's parameter set: the one `world_s` fits through FIT_END_S (2019-12-31),
    effective 2020-01-01, captured as it is registered, never refitted here.
Nothing is chosen in this file: every number is the gate's.

Usage: py -3.14 scripts/freeze_cl04_ds_bs.py OUT_JSON
"""
from __future__ import annotations

import dataclasses
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.mc_cl1370_predictor_sizing as P  # noqa: E402

RUN_RECORD = REPO / "artifacts" / "mc_cl1370_predictor_sizing" / "run_20261210.json"


def main(argv) -> int:
    out = Path(argv[1])
    S1, G = P.S1, P.G
    captured = []

    class _Capturing(S1.ParameterStore):
        def register(self, ps):
            captured.append(ps)
            return super().register(ps)

    S1.ParameterStore = _Capturing
    book, skipped = G.held_book()
    labels, frag, ws, fit_p, cdf, fitted = P.build(book)
    tiers, sig = S1.tiers_from(book, lambda sid: labels[sid], ws, "S")
    recorded = json.loads(RUN_RECORD.read_text(encoding="utf-8"))["worlds"]["S"]["tiers"]
    mine = {k: round(v, 3) for k, v in tiers.items()}
    if mine != recorded:
        print(f"REFUSED: tiers {mine} differ from the run record's {recorded}")
        return 1
    if len(captured) != 1:
        print(f"REFUSED: expected one monitor set registered, saw {len(captured)}")
        return 1
    ps = dataclasses.asdict(captured[0])
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True,
                          text=True).stdout.strip()
    rec = {"ruling": "R-CL04-1", "ruled": "2026-12-10",
           "source": "scripts/mc_cl1370_predictor_sizing.py world S, run_20261210.json",
           "built_at_commit": head, "calm": P.CALM, "fit_end": S1.FIT_END_S,
           "effective_from": ws, "book": sorted(s[0] for s in book), "skipped": skipped,
           "tiers": tiers, "tier_vols": sig,
           # D-S never reads the calm CDF (m = 1 in calm), so it is not carried.
           "cdf": {k: v for k, v in cdf.items() if k != P.CALM},
           "cdf_sizes": {k: len(v) for k, v in cdf.items()},
           "fitted_states": fitted, "monitor_set": ps}
    from adaptive_apex.governance.gate_report import write_record
    out = write_record(json.dumps(rec, sort_keys=True, default=list) + "\n", out)
    print(f"frozen: tiers {mine}; cdf sizes {rec['cdf_sizes']}; book {len(book)}; -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
