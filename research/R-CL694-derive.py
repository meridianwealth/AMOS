"""R-CL694 derivation: the Roll-15m one-sided 99% upper bound for each of the
32 HOLD-route instruments T2 refuses (F128 / CL-694), on the same footing as
R-CL504-1 (ledger addendum 1044; `research/R-CL504-unpriced-t2-registrations.md`).

Research only, not a gate and not imported by anything. Committed so the
figures are recomputable after a clear (CL-504's derivation lived at a path
outside the repository).

Window: one year of 15-minute closes ending (exclusive) at --end. Band: the
sample sd of the bound over five year-stepped windows ending --end, --end - 1y,
... (a window with fewer than 1,000 closes is skipped and the count printed).
Bound: `spread_estimate.roll_upper_bound_bps` at its default z, the registry's.

    py -3.14 research/R-CL694-derive.py --cache <live data/cache> --end 2026-11-16
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.execution import spread_estimate as SE  # noqa: E402

NAMES = (
    "005930.KO 1308.HK AAPL.US ADI.US AI.PA ASML.AS AVGO.US AZO.US BHP.AU "
    "CAH.US CAT.US COR.US COST.US CTAS.US DE.US DOL.TO EXPD.US FAST.US GWW.US "
    "IMO.TO LIN.US LRCX.US MSFT.US ORLY.US PME.AU RSG.US SCCO.US STN.TO TIH.TO "
    "TJX.US TT.US WM.US").split()


def _rows(path: Path):
    with path.open(newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                yield r["date"], float(r["value"])
            except (KeyError, ValueError):
                continue


def _window(rows, start: str, end: str):
    return [v for d, v in rows if start <= d[:10] < end and v > 0]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fixture", help="print one name's registered window as "
                    "fixture CSV on stdout (redirect it to tests/fixtures/"
                    "<STEM>_15m_roll_window.csv); --tag 2022 prints FAST.US's "
                    "2021-11-16..2022-11-16 window, its registered point")
    ap.add_argument("--tag", default="")
    a = ap.parse_args(argv)
    end = date.fromisoformat(a.end)
    if a.fixture:
        rows = list(_rows(Path(a.cache) / f"{a.fixture.replace('.', '_')}_15m.csv"))
        s, e = end.replace(year=end.year - 1), end
        if a.tag == "2022":
            s, e = end.replace(year=end.year - 5), end.replace(year=end.year - 4)
        print("date,value")
        for d, v in rows:
            if s.isoformat() <= d[:10] < e.isoformat() and v > 0:
                print(f"{d},{v}")
        return 0
    out = []
    for inst in NAMES:
        p = Path(a.cache) / f"{inst.replace('.', '_')}_15m.csv"
        rows = list(_rows(p))
        bounds = []
        for k in range(5):
            e = end.replace(year=end.year - k)
            s = end.replace(year=end.year - k - 1)
            w = _window(rows, s.isoformat(), e.isoformat())
            if len(w) < 1000:
                continue
            b = SE.roll_upper_bound_bps(w)
            bounds.append(b)
        if not bounds:
            out.append({"inst": inst, "error": "no window of 1,000 closes"})
            continue
        b0 = bounds[0]
        i = b0.identification
        w0 = _window(rows, end.replace(year=end.year - 1).isoformat(), end.isoformat())
        out.append({
            "inst": inst, "closes": len(w0), "first": rows[0][0], "last": rows[-1][0],
            "bound": round(b0.bound_bps, 2),
            "band": round(statistics.stdev([b.bound_bps for b in bounds]), 2) if len(bounds) > 1 else None,
            "windows": len(bounds), "verdict": i.verdict, "z": round(i.z, 2),
            "raw": round(i.spread_bps, 2) if i.spread_bps is not None else None,
            "rho1": round(i.rho1, 4), "last_price": w0[-1],
        })
    if a.json:
        print(json.dumps(out, indent=1))
    else:
        for r in out:
            print(r)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
