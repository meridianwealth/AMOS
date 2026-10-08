r"""CL-65 (addendum 624): the SESOI TIED TO CAPITAL — derived, NOT wired.

    python scripts/derive_cl65_sesoi.py

Hussain's ruling, verbatim: *"edge has to be tied to capital and what I dont
want is us missing real edges because we were being too careful."* The
figures are owed by a dedicated session and go BACK TO HIM; this script
derives them under that ruling so the session starts from numbers, and
**nothing in the estate reads its output** (HALT class 7: no new number in a
decision path). Its artifact is a research record.

THE METHOD (R-I50 §5, the method the ruling adopted): the SESOI is the
smallest TRUE annualised Sharpe at which the paper book would size a strategy
ABOVE its venue's cost floor, once forward evidence reaches a given count —
below it a real edge is not actionable at this capital, so missing it costs
nothing; above it a miss is a missed discovery. Every ingredient is the
estate's own and is CALLED, not restated:

  * the size: `testing.evidence_sizing._evidence_sizing` (ruled quarter-Kelly
    x Baker-McHale shrink x full Kelly, capped) on a constructed series with
    exactly the planted mean and variance;
  * the floor: `testing.budget_estimator.cost_floor_gbp` at each venue's
    declared per-side cost (ISUS/ibkr 5.51 bps, addendum 324; Kraken 80 bps);
  * capital: an INPUT, swept — it is not a ruled figure
    (`budget_estimator.estimate_budget` refuses without it).

STATED, NOT HIDDEN: the strategy's volatility is swept a priori (10%, 30%
annualised); the evidence counts are the ruled 30-observation floor and one
trading year; returns are daily. The shrink is evaluated at the TRUE Sharpe's
expected t^2 (n x SR_pp^2) — an a-priori simplification, since a realised t^2
scatters around it.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing.budget_estimator import cost_floor_gbp  # noqa: E402
from adaptive_apex.testing.evidence_sizing import _evidence_sizing  # noqa: E402

ANN = 252
CAPITALS = (1_000, 5_000, 10_000, 25_000, 50_000)
VENUES = {"ibkr": 5.51, "kraken": 80.0}
VOLS = (0.10, 0.30)
COUNTS = (30, 252)


def _series(sr_ann: float, vol_ann: float, n: int) -> list:
    """n daily returns with EXACTLY the planted mean and sample variance."""
    s = vol_ann / math.sqrt(ANN)
    m = sr_ann * s / math.sqrt(ANN)
    half = n // 2
    dev = s * math.sqrt((n - 1) / n)          # sample (n-1) variance == s^2
    out = [m + dev] * half + [m - dev] * (n - half)
    if n % 2:                                  # keep the mean exact
        out[-1] = m * n - sum(out[:-1])
    return out


def sized_fraction(sr_ann, vol_ann, n) -> float:
    es = _evidence_sizing(_series(sr_ann, vol_ann, n))
    return es.sized_fraction


def sesoi(capital, venue, vol_ann, n) -> float:
    floor = cost_floor_gbp(venue=venue, declared_side_cost_bps=VENUES[venue])
    need = floor / capital
    lo, hi = 0.0, 10.0
    if sized_fraction(hi, vol_ann, n) < need:
        return math.inf
    for _ in range(60):
        mid = (lo + hi) / 2
        if sized_fraction(mid, vol_ann, n) >= need:
            hi = mid
        else:
            lo = mid
    return hi


def main() -> int:
    rows = []
    for venue in VENUES:
        floor = cost_floor_gbp(venue=venue, declared_side_cost_bps=VENUES[venue])
        for vol in VOLS:
            for n in COUNTS:
                for cap in CAPITALS:
                    v = sesoi(cap, venue, vol, n)
                    rows.append({"venue": venue, "floor_gbp": round(floor, 2),
                                 "vol_ann": vol, "evidence_n": n,
                                 "capital_gbp": cap,
                                 "sesoi_sharpe_ann": None if math.isinf(v) else round(v, 3)})
                    print(f"{venue:6s} floor {floor:8.0f}  vol {vol:.2f}  n {n:3d}  "
                          f"capital {cap:6d}  SESOI {v:.3f}")
    out = {"derived_on_ruling": "addendum 624 (CL-65): tied to capital; wired nowhere",
           "status": "RESEARCH RECORD — owed back to Hussain; no decision path reads it",
           "rows": rows}
    (REPO / "artifacts" / "derive_cl65_sesoi.json").write_text(
        json.dumps(out, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
