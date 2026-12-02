"""Station-1 measurement for F130 / CL-516: F59's gate run under BOTH labellers.

READ-ONLY. It imports `scripts/mc_f59_regime_proposals.py` and calls its own
`run()` (never `main()`, which writes the committed artifact), once on the live
labeller (FILTERED-2, the bounded 1,008-bar threshold depth) and once with
`regime_proposals.filtered_labels` bound to `depth=None` (FILTERED-1, the
unbounded labeller the gate was registered on, kept by regime_estimator "for
reproduction only"). Every check in the gate reaches the labeller through
`regime_proposals.hit_sequence` -> `filtered_labels`, so the one binding swaps
the labeller for the whole gate and nothing else.

It writes nothing: the full result is printed as one JSON line, last. CL-516's evidence cell
quotes prod-8a's figures from a throwaway worktree at 1b5c2d2a (2026-11-03);
this re-runs them on the head it is run at, R4 step 1, fault-build-order
station 1.

Run:  py -3.14 scripts/measure_f130_gate_labeller.py [--seeds 7 11]
"""
from __future__ import annotations

import argparse
import functools
import importlib.util
import json
import pathlib
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from adaptive_apex.research import regime_proposals as RP  # noqa: E402
from adaptive_apex.runtime import regime_estimator as RE  # noqa: E402


def _gate():
    spec = importlib.util.spec_from_file_location(
        "mc_f59_gate", REPO / "scripts" / "mc_f59_regime_proposals.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _summary(res: dict) -> dict:
    """The figures CL-516's evidence cell quotes, per seed."""
    out = {"plants_red": res["plants_red"], "plants_run": res["plants_run"],
           "green_quiet": res["green_quiet"], "discriminates": res["discriminates"],
           "per_seed": []}
    for i, seed in enumerate(res["seeds"]):
        g = res["green"][i]
        u = res["plants"]["uncorrected"][i]
        h = res["plants"]["hindsight"][i]
        d = res["discrimination"][i]
        out["per_seed"].append({
            "seed": seed,
            "twin_corrected_rate": g["corrected_rate"],
            "twin_raw_rate": g["raw_rate"],
            "twin_mean_share": g["mean_share"],
            "twin_declared_share": g["declared_share"],
            "twin_untestable": g["untestable"],
            "twin_quiet": g["quiet"],
            "uncorrected_raw": u["raw_rate"],
            "uncorrected_corrected": u["corrected_rate"],
            "uncorrected_red": u["plant_red"],
            "hindsight_red": h["plant_red"],
            "hindsight_detail": h["detail"],
            "size": d["size"], "power": d["power"],
            "discriminates": d["discriminates"],
        })
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[7, 11])
    args = ap.parse_args()

    gate = _gate()
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    live = RP.filtered_labels
    result = {"head": head, "seeds": args.seeds,
              "live_labeller": RE.LABELLER_VERSION,
              "depths": {k: v for k, v in RE.LABELLER_DEPTHS.items()},
              "worlds_per_cell": gate.WORLDS_PER_CELL,
              "size_band": list(gate.SIZE_BAND), "labellers": {}}
    for name in ("FILTERED-2", "FILTERED-1"):
        RP.filtered_labels = (live if name == RE.LABELLER_VERSION else
                              functools.partial(live, depth=RE.LABELLER_DEPTHS[name]))
        t0 = time.monotonic()
        try:
            res = gate.run(tuple(args.seeds))
        finally:
            RP.filtered_labels = live
        result["labellers"][name] = dict(_summary(res),
                                         seconds=round(time.monotonic() - t0, 1))
        print(name, json.dumps(result["labellers"][name]["per_seed"], default=str))
    print(json.dumps(result, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
