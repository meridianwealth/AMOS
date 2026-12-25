"""F304 / CL-1312 measurement, READ-ONLY: the capacity reading on every budgeted row of the live T2 status.

Reads the live tree's data/tester/t2_status.json (evidence, ceiling, deployment), data/tester/telemetry.jsonl
(fills) and data/cache (ADV, volatility) through the shipped `t2_live_run._capacity_for`, with the module's
store paths pointed at the live tree. Writes nothing there. Fills are counted over the WHOLE current series
(the path's own dates are not rebuilt here), so a fill before a window restart counts: the conservative
direction (more fills, smaller capacity).

    py -3.14 research/data/R-CL1312/measure_live_capacity.py <live repo> <as_of>
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "scripts"))

import t2_live_run as T  # noqa: E402

live = pathlib.Path(sys.argv[1])
as_of = sys.argv[2]
T.TELEMETRY = live / "data" / "tester" / "telemetry.jsonl"
T.CACHE_DIR = live / "data" / "cache"
status = json.loads((live / "data" / "tester" / "t2_status.json").read_text(encoding="utf-8"))["status"]
from adaptive_apex.testing.forward_registry import read as read_registry  # noqa: E402
_view = read_registry(live / T.VOID_ROOT.relative_to(T.REPO), path=str(live / T.REG.relative_to(T.REPO)))
LEGS = {s["strategy_id"]: T.legs_of(s) for s in _view.live + _view.void}
from collections import Counter  # noqa: E402

c = Counter()
for sid, row in sorted(status.items()):
    b = row.get("budget")
    if not isinstance(b, dict) or "evidence" not in b:
        continue
    legs = LEGS.get(sid)
    if not legs:
        c["no legs on the status row"] += 1
        print(f"{sid:24s} legs not on the status row; skipped")
        continue
    cap = T._capacity_for(sid, list(legs), [("0000-00-00", 1.0), ("9999-12-31", 1.0)], b, as_of,
                          pilot_gbp=(row.get("deployment") or {}).get("deployed_gbp"))
    c[cap["status"]] += 1
    if cap["status"] == "MEASURED":
        dem = cap["demonstrated"]
        c["demonstrated" if isinstance(dem, dict) else "not demonstrated"] += 1
        vc = cap.get("vs_ceiling") or {}
        c["consumed below ceiling" if vc.get("edge_consumed_below_ceiling") else "not below ceiling"] += 1
        print(f"{sid:24s} m={cap['mean_step']:.6f} f={cap["fill_rate"]:.4f} est=GBP{cap["established_capacity"]["gbp"]:,.0f} sqrt=GBP{cap['breakeven_sqrt_gbp']:,.0f} "
              f"band={cap['breakeven_band_gbp'][0]:,.0f}..{cap['breakeven_band_gbp'][1]:,.0f} "
              f"ceil={b.get('ceiling_gbp')} phi={cap['legs'][0]['breakeven']['sqrt']['participation']:.3g} "
              f"demonstrated={'yes' if isinstance(dem, dict) else 'no'}")
    else:
        print(f"{sid:24s} {cap['status']}: {cap.get('why', '')[:150]}")
print(dict(c))
