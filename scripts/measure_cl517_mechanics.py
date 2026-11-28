"""CL-517 (F131) — the intraday family's MECHANICS on the cache, positions only.

Measured BEFORE the admission's pre-registration, and it reads NO RETURN: no
holdout is touched. For the candidate of `intraday_momentum` and of each
momentum first-pass variant (`config/theme_variants.yaml`), on the last
`LAST` 15m bars of each series:

* the phi coefficient between the new rule's 0/1 positions and each momentum
  variant's (the pre-registration's correlation input, as CL-473's was);
* the new rule's turnover (position flips per bar — `loop_background.TURNOVER`'s
  definition), its mean hold in bars, and the share of trading days it enters;
* the share of trading days whose signal could be read, and why the rest were
  held (`intraday_session.Roles.held_days`).

    py -3.14 scripts/measure_cl517_mechanics.py --fetched-on 2026-11-03

Writes `artifacts/cl517_intraday_2026-11-03/mechanics.json` through the record
writer, and nothing else.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

OUT = os.path.join(REPO, "artifacts", "cl517_intraday_2026-11-03")
SERIES = ("SPY.US", "AAPL.US", "AMD.US", "MSFT.US", "XOM.US",
          "BTC-USD.CC", "ETH-USD.CC", "EURUSD.FOREX", "CHFZAR.FOREX")
#: R1 — BASIS: chosen a priori. 20,000 15m bars is about two and a half years
#: of a US session and seven months of a 24/7 market: long enough for a stable
#: phi, short enough to run every variant on every series in minutes.
LAST = 20_000
NEW = "intraday_momentum"


def _phi(a, b):
    n = len(a)
    n11 = sum(1 for x, y in zip(a, b) if x and y)
    n1_ = sum(a)
    n_1 = sum(b)
    d = n1_ * (n - n1_) * n_1 * (n - n_1)
    return None if d <= 0 else (n * n11 - n1_ * n_1) / math.sqrt(d)


def _positions(rs, fam, s, p):
    fn = rs.SINGLE[fam]
    pos, out = 0, []
    for i in range(rs.WARMUP, len(s)):
        pos = fn(s, i, p, pos)
        out.append(1 if pos else 0)
    return out


def measure(fetched_on: str) -> dict:
    import scripts.run_specifications as rs
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.research import intraday_session as isn
    from adaptive_apex.research import theme_variants as tv
    momentum = list(tv.load(REPO).first_pass["momentum"])
    per, phis = {}, {f: [] for f in momentum}
    for sym in SERIES:
        s = md.get_bars({"symbol": sym}, interval="15m", fetched_on=fetched_on)[-LAST:]
        p = dict(rs.GRIDS[NEW][1], symbol=sym, interval="15m")
        mine = _positions(rs, NEW, s, p)
        roles = isn.roles_for(sym, "15m", s, open_min=p["open_min"],
                              hold_min=p["hold_min"])
        flips = sum(1 for a, b in zip(mine, mine[1:]) if a != b)
        trades = sum(1 for a, b in zip([0] + mine, mine) if b and not a)
        days = len({d for d in roles.days if d})
        row = {"bars": len(s), "first": s[0][0], "last": s[-1][0],
               "days": days, "entry_bars": len(roles.entries),
               "readable_days": sum(1 for e in roles.entries.values() if not e.held),
               "held": dict(sorted(roles.held_days.items())),
               "trades": trades, "share_of_days_entered": round(trades / days, 4) if days else None,
               "turnover": round(flips / max(len(mine) - 1, 1), 4),
               "mean_hold_bars": round(sum(mine) / trades, 3) if trades else None,
               "phi": {}}
        for f in momentum:
            ph = _phi(mine, _positions(rs, f, s, dict(rs.GRIDS[f][1])))
            row["phi"][f] = None if ph is None else round(ph, 4)
            if ph is not None:
                phis[f].append(ph)
        per[sym] = row
    allp = [x for v in phis.values() for x in v]
    return {
        "family": NEW, "candidate": dict(rs.GRIDS[NEW][1]), "interval": "15m",
        "last_bars": LAST, "momentum_first_pass": momentum,
        "returns_read": False,
        "per_series": per,
        "median_phi_by_variant": {f: (round(statistics.median(v), 4) if v else None)
                                  for f, v in phis.items()},
        "median_phi_all": round(statistics.median(allp), 4) if allp else None,
        "max_phi_all": round(max(allp), 4) if allp else None,
        "turnover_median": round(statistics.median(
            r["turnover"] for r in per.values()), 4),
        "fetched_on": fetched_on,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetched-on", required=True)
    a = ap.parse_args(argv)
    from adaptive_apex.governance import gate_report
    res = measure(a.fetched_on)
    path = os.path.join(OUT, "mechanics.json")
    got = gate_report.write_record(json.dumps(res, indent=1, sort_keys=True), path)
    print(json.dumps({k: res[k] for k in ("median_phi_all", "max_phi_all",
                                          "median_phi_by_variant", "turnover_median")},
                     sort_keys=True))
    print("record:", got)
    return 0


if __name__ == "__main__":
    sys.exit(main())
