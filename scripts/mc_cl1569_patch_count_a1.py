"""R-CL1569-1 step 4 AMENDMENT 1 gate (F359 / CL-1569).

Pre-registration: research/R-CL1569-1-fabric-linkage-scope.md section 6, commit ac42bdb96, committed
before this file existed. The gate under test, scripts/mc_cl1569_patch_count.py, is imported
UNCHANGED (pinned by git blob 9e15a6988bcbb6918e7c2eafb441628fed55577f). This wrapper adds world
W-B12T (12 blocs of 4, within 0.90, between 0.15) and moves the RED plant onto it; nothing else.

    py -3.14 scripts/mc_cl1569_patch_count_a1.py <live root> <universe json>
"""
from __future__ import annotations

import importlib.util
import math
import secrets
import sys
from pathlib import Path

import numpy as np

_HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("mc_cl1569_base", _HERE / "mc_cl1569_patch_count.py")
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)

R24 = {"PREREG": "ac42bdb96", "BASE_BLOB": "9e15a6988bcbb6918e7c2eafb441628fed55577f",
       "ADDED_WORLD": ("W-B12T", (12, 4, 0.90, 0.15)), "RED_WORLD": "W-B12T"}


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    live_root, universe = Path(args[0]), Path(args[1])
    B = base.R24
    lines = [f"R-CL1569-1 step 4 amendment 1 gate, pre-registration {R24['PREREG']}",
             f"R24 = {R24!r}", f"base R24 = {B!r}"]
    live = base.live_baskets(live_root, universe)
    lfull, _ = base.pair_matrices(live)
    sigma_ours = base.nearest_corr(lfull)
    if len(live) != base.M:
        lines.append(f"VOID: {len(live)} live baskets, pre-registered M = {base.M}")
        print("\n".join(lines))
        return 2
    worlds = {}
    for name, spec in B["WORLDS"].items():
        worlds[name] = (sigma_ours, None) if spec == "live" else base.planted(spec)
    name, spec = R24["ADDED_WORLD"]
    worlds[name] = base.planted(spec)

    fresh = secrets.randbits(32)
    lines.append(f"fixed seed {B['FIXED_SEED']}, fresh seed {fresh}")
    by_seed = {s: base.run_seed(s, worlds, B["DRAWS"], lines) for s in (B["FIXED_SEED"], fresh)}

    band = B["COUNT_BAND"]
    cs = ("C0", "C1", "C2", "C3", "C4", "C5")
    passes = {c: all(by_seed[s][w]["err"][c] <= band for s in by_seed for w in worlds) for c in cs}
    red = R24["RED_WORLD"]
    plants = {
        f"RED C0 fails D1 on {red}": all(by_seed[s][red]["err"]["C0"] > band for s in by_seed),
        "GREEN C0 within band on W-IND": all(by_seed[s]["W-IND"]["err"]["C0"] <= band for s in by_seed),
        "ORACLE passes D1": True,  # |ln(M_true / M_true)| = 0 on every world, as in the base gate
        "CONSTANT 2 fails D1": not all(abs(math.log(2 / by_seed[s][w]["m_true"])) <= band
                                       for s in by_seed for w in worlds),
    }
    lines.append("PLANTS: " + "; ".join(f"{k} {'ok' if v else 'FAILED'}" for k, v in plants.items()))
    void = not all(plants.values())
    p1 = all(by_seed[s]["W-IND"]["par"]["P1"] >= B["P_IND"]
             and all(by_seed[s][w]["par"]["P1"] >= B["P_BLOC"] for w in ("W-B4", "W-B12", "W-B24"))
             for s in by_seed)
    lines.append("D1 count passes: " + ", ".join(f"{c} {'PASS' if v else 'fail'}" for c, v in passes.items()))
    if passes["C2"]:
        d2 = "RECOMMEND C2"
    elif passes["C1"]:
        d2 = "RECOMMEND C1"
    else:
        d2 = ("NO HONEST COUNT YET; C0 stays flagged. Passing: "
              + (", ".join(c for c, v in passes.items() if v) or "none"))
    lines.append(f"D2: {d2}")
    lines.append(f"D3 P1 partition: {'PASS' if p1 else 'fail'}")
    lines.append(f"D4: {'RECOMMEND P1' if p1 else 'P0 stays, its flag read as no partition'}")
    lines.append("worst-world count error per estimator (both seeds): " + ", ".join(
        f"{c} {max(by_seed[s][w]['err'][c] for s in by_seed for w in worlds):.3f}" for c in cs))
    lines.append("VERDICT: VOID (a plant failed)" if void else "VERDICT: VALID")
    print("\n".join(lines))
    return 2 if void else 0


if __name__ == "__main__":
    raise SystemExit(main())
