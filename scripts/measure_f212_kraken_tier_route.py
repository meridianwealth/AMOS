r"""F212 / CL-778 station 1: re-verify the Kraken tier row, and show what the
committed fee ladder does with each of the two routes to a cheaper rung.

READ-ONLY. It reads the live measurements ledger
(`data/health/venue_fee_measurements.jsonl`, under the live root) and writes
nothing there. The two route arms run on PLANTED rows in a temporary directory
handed to `fee_ladder.resolve_rung` as its `root`; nothing is traded and no
venue is called.

ARM A - TODAY. The newest Kraken TradeVolume row per instrument: the rung, the
30-day volume and the distance to the next rung, beside the oldest row, so the
row's evidence can be read as LIVE or not.

ARM B - THE VOLUME ROUTE. A planted same-day row at a 30-day volume past 2,500
with the venue stating the 60 bps rung. The committed ladder names that rung,
so it should resolve to 60 with no new act.

ARM C - THE ASSETS-ON-PLATFORM ROUTE (addendum 369's tier 3, ruled YES as R3 in
addendum 379). A planted same-day row with the venue stating 38 bps at today's
30-day volume. The ladder keys its rungs on volume alone and its ceiling is 80,
so 38 at a volume under 2,500 is off its own rung: the question this arm answers
is whether the registry would price that, interval it, or refuse.

ARM D - THE GREEN TWIN. The same planted path with the venue stating 80 bps at
today's volume, which must resolve to 80.

Run: py -3.14 scripts/measure_f212_kraken_tier_route.py [--root LIVE_ROOT] [--json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from adaptive_apex.execution import cost_registry as CR  # noqa: E402
from adaptive_apex.execution import fee_ladder as FL  # noqa: E402
from adaptive_apex.execution import venue_fee_measure as VFM  # noqa: E402
from adaptive_apex.governance import live_root as LR  # noqa: E402

LADDER = CR.KRAKEN_SPOT_RETAIL_LADDER
DECLARED = 80.0   # BTC-USD/kraken v2's registered commission (cost_registry.py)


def _rows(path: str) -> list:
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def arm_today(root: str) -> dict:
    path = os.path.join(root, "data", "health", VFM.LEDGER_BASENAME)
    rows = [r for r in _rows(path)
            if r.get("venue") == "kraken" and r.get("source") == "TradeVolume"
            and r.get("measured") and r.get("fee_bps") is not None]
    by = {}
    for r in rows:
        by.setdefault(r["instrument"], []).append(r)
    out = {"ledger": path, "rows": len(rows), "instruments": {}}
    for inst, rs in sorted(by.items()):
        first, last = rs[0], rs[-1]
        vols = [float(r["volume_30d"]) for r in rs if r.get("volume_30d") is not None]
        out["instruments"][inst] = {
            "first_run_on": first["run_on"], "last_run_on": last["run_on"],
            "n": len(rs), "fee_bps": last["fee_bps"],
            "volume_30d": last.get("volume_30d"),
            "next_fee_bps": last.get("next_fee_bps"),
            "next_volume": last.get("next_volume"),
            "distance_to_next": (None if last.get("volume_30d") is None
                                 or last.get("next_volume") is None
                                 else round(float(last["next_volume"])
                                            - float(last["volume_30d"]), 2)),
            "max_volume_30d_ever": max(vols) if vols else None,
            "distinct_fees": sorted({float(r["fee_bps"]) for r in rs}),
        }
    return out


def _plant(tmp: str, *, fee: float, maker: float, volume: float, on: date) -> None:
    row = {"source": "TradeVolume", "measured": True, "venue": "kraken",
           "instrument": "BTC-USD", "run_on": on.isoformat(), "fee_bps": fee,
           "maker_fee_bps": maker, "volume_30d": volume, "volume_currency": "ZUSD",
           "tier_volume": 0.0, "next_fee_bps": None, "next_volume": None,
           "venue_pair": "XXBTZUSD", "basis": "PLANTED by measure_f212 (F212 / CL-778)"}
    with open(os.path.join(tmp, VFM.LEDGER_BASENAME), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")


def _resolve(*, fee: float, maker: float, volume: float, on: date) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        _plant(tmp, fee=fee, maker=maker, volume=volume, on=on)
        try:
            r = FL.resolve_rung(LADDER, venue="kraken", instrument="BTC-USD",
                                known_by=on, declared_taker_bps=DECLARED, root=tmp)
        except FL.LadderContradiction as exc:
            return {"outcome": "LadderContradiction", "message": str(exc)[:400]}
        return {"outcome": "resolved", "point_bps": r.point_bps,
                "low_bps": r.low_bps, "high_bps": r.high_bps, "basis": r.basis}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None, help="live root (default: the live tree)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    root = str(a.root or LR.live_root(REPO))
    today = arm_today(root)
    btc = today["instruments"].get("BTC-USD", {})
    on = date.fromisoformat(btc["last_run_on"]) if btc else date(2026, 12, 2)
    vol = float(btc.get("volume_30d") or 0.0)
    out = {
        "A_today": today,
        "B_volume_route_60_at_2600": _resolve(fee=60.0, maker=30.0, volume=2600.0, on=on),
        "C_aop_route_38_at_today_volume": _resolve(fee=38.0, maker=22.0, volume=vol, on=on),
        "D_green_twin_80_at_today_volume": _resolve(fee=80.0, maker=40.0, volume=vol, on=on),
        "ladder": {"rungs": [(g.from_volume, g.taker_bps) for g in LADDER.rungs],
                   "floor": LADDER.floor_taker_bps, "ceiling": LADDER.ceiling_taker_bps,
                   "complete": LADDER.complete},
        "priced_on": on.isoformat(),
    }
    if a.json:
        print(json.dumps(out, indent=1, default=str))
        return 0
    print(f"ARM A  ledger {today['ledger']}  ({today['rows']} Kraken TradeVolume rows)")
    for inst, d in today["instruments"].items():
        print(f"  {inst:9s} {d['first_run_on']} .. {d['last_run_on']} n={d['n']:3d}  "
              f"fee {d['fee_bps']}  vol30 {d['volume_30d']}  next {d['next_fee_bps']} at "
              f"{d['next_volume']}  distance {d['distance_to_next']}  "
              f"max vol30 ever {d['max_volume_30d_ever']}  fees seen {d['distinct_fees']}")
    print(f"ladder {out['ladder']}")
    for k in ("B_volume_route_60_at_2600", "C_aop_route_38_at_today_volume",
              "D_green_twin_80_at_today_volume"):
        print(f"{k}: {out[k]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
