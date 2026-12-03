"""CL-401 / R-CL401-1, step 3 (session A1, 2026-12-03): the inputs a simulated world needs to carry OUR buckets'
shape, derived from data, development window only.

RESEARCH ONLY. Prints, and writes one JSON record through the governed writer; decides nothing.

Per class, on the groups of `research/measure_cl401_step1_breaks.py` (same members, same dev window):
  * the group factor's daily log-return sd (the cross-sectional mean of member log returns);
  * the median member's daily sd of its RELATIVE log return (member minus the group mean);
  * the observed median VR21 of the relative log price (re-read here, so the record stands alone).
The world of step 4 is: member log return = factor + d(relative), relative log price = a random walk plus an
AR(1) transitory part with persistence PHI_U. Given the measured relative sd and VR21, the transitory part's
share of the relative variance follows (`share_for_vr`). PHI_U is chosen a priori (see the note).

Usage: py -3.14 research/calibrate_cl401_world.py --live-root PATH [--out artifacts/...json]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
_spec = importlib.util.spec_from_file_location("s1", REPO / "research" / "measure_cl401_step1_breaks.py")
S1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S1)

PHI_U = 0.9


def vr_of(share: float, q: int = 21, phi: float = PHI_U) -> float:
    """VR(q) of x = RW + AR(1)(phi), where `share` is the AR part's share of Var(dx). Unit Var(dx)."""
    # Var(dx) = a2 + 2 V (1 - phi);  Var(x_q - x_0) = q a2 + 2 V (1 - phi**q)
    tv = share                       # 2 V (1 - phi)
    v = tv / (2 * (1 - phi))
    a2 = 1.0 - share
    return (q * a2 + 2 * v * (1 - phi ** q)) / q


def share_for_vr(target: float, q: int = 21, phi: float = PHI_U) -> float:
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if vr_of(mid, q, phi) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def calibrate(live_root: pathlib.Path) -> dict:
    out = {"phi_u": PHI_U, "classes": {}}
    for (b, cls), g in S1.groups_for(live_root).items():
        key, S = f"{b}:{cls}", g["S"]
        L = np.log1p(S)
        f = L.mean(0)
        rel = L - f[None, :]
        vr = S1._reversion(S)["vr21_median"]
        out["classes"][cls] = {"group": key, "n_members": int(S.shape[0]), "dev_bars": int(S.shape[1]),
                               "factor_sd_daily": float(f.std(ddof=1)),
                               "factor_mean_daily": float(f.mean()),
                               "relative_sd_daily_median": float(np.median(rel.std(1, ddof=1))),
                               "vr21_median": vr,
                               "transitory_share_at_phi_u": share_for_vr(vr)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-root", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    text = json.dumps(calibrate(pathlib.Path(a.live_root)), indent=2, sort_keys=True)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
