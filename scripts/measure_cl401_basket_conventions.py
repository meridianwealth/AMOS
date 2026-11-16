"""CL-401 (F115-BASKET-PAPER-ROUTE) — what each candidate basket CONVENTION
would have returned on the live bucket, DEVELOPMENT window only.

RESEARCH ONLY. Writes one JSON record; decides nothing; no store a loop
reads is touched. It exists so the pooled-conventions ruling R-CL-27 asks
for a basket hold is put to Hussain with a measurement, not an argument.

THE QUESTION. The premium stage judges an equal-weight basket as
`R.mean(0)` over the members' LOG hold returns
(`adaptive_apex/research/premium_stage.py`, `hold_route.hold_returns`): the
mean of log returns is the log return of a GEOMETRIC-average index, which
no account can hold. A paper route must trade a defined object. The
candidates measured here, each net of the paper engine's own side cost
(`testing/asset_access.py` `SIDE_COST_BY_CLASS`):

  J   the judged object (mean of member log returns, a round trip each)
  BH  1/N at inception, no rebalance (what `scripts/t1_paper_run.py`
      would do today stepping each member as its own buy_and_hold leg)
  M21 1/N rebalanced every 21 bars, turnover charged at the side cost
  D1  1/N rebalanced every bar, turnover charged at the side cost

HOLDOUT. Only the development window (`holdout.boundary_for_dated`, the
stage's own split) is read: choosing a convention on the held-out returns
would reuse the holdout the basket is later judged on.

STATED LIMITS. Members are the cut's members of the class with a daily
cache file that is current and holds 3 years (the rule is in the code), on their COMMON dates; the stage also restricts to the
labeller's dates, which this script does not (it reads no labeller). The
cost is the paper engine's flat side cost, not the registry's per-member
schedule. One cut, one window: a reading, not an estimate of a population.

Usage: py -3.14 scripts/measure_cl401_basket_conventions.py --live-root PATH
       [--out PATH]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors.routing import asset_class_of  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated  # noqa: E402
from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS  # noqa: E402

ANNUAL = {"crypto": 365.0, "equity": 252.0}
REBAL = 21


def _series(cache: pathlib.Path, sym: str) -> dict:
    stem = sym.replace("/", "-").replace(".", "_")
    p = cache / f"{stem}_daily.csv"
    if not p.exists():
        return {}
    out = {}
    for row in csv.DictReader(io.StringIO(p.read_text(encoding="utf-8"))):
        try:
            v = float(row["value"])
        except (KeyError, ValueError):
            continue
        if v > 0:
            out[row["date"]] = v
    return out


def _stats(r: np.ndarray, ann: float) -> dict:
    sd = float(r.std(ddof=1))
    return {"sharpe_ann": (float(r.mean()) / sd * math.sqrt(ann)) if sd > 0 else None,
            "log_growth_ann": float(np.log1p(r).mean() * ann),
            "vol_ann": sd * math.sqrt(ann)}


def _rebalanced(S: np.ndarray, every: int, side: float) -> tuple:
    """1/N rebalanced every `every` bars; turnover charged at `side` per unit
    traded. Returns (daily net simple returns, total cost as a fraction)."""
    n, t = S.shape
    w = np.full(n, 1.0 / n)
    out, cost_total = [], side * 1.0          # the opening buy
    for j in range(t):
        g = w * (1.0 + S[:, j])
        port = g.sum()
        r = port - 1.0
        w = g / port
        if (j + 1) % every == 0 and j + 1 < t:
            tc = side * float(np.abs(w - 1.0 / n).sum())
            r = (1.0 + r) * (1.0 - tc) - 1.0
            cost_total += tc
            w = np.full(n, 1.0 / n)
        out.append(r)
    out[0] = (1.0 + out[0]) * (1.0 - side) - 1.0
    out[-1] = (1.0 + out[-1]) * (1.0 - side) - 1.0
    cost_total += side
    return np.array(out), cost_total


def measure(live_root: pathlib.Path) -> dict:
    cut = json.loads((live_root / "data" / "prospecting" / "bucket_cut_v1.json")
                     .read_text(encoding="utf-8"))
    cache = live_root / "data" / "cache"
    gate_doc = json.loads((live_root / "data" / "loop_state" / "bg_data_gate.json")
                          .read_text(encoding="utf-8"))
    gate = gate_doc["records"]
    groups: dict = {}
    for sym, b in sorted(cut["bucket_of"].items()):
        cls = asset_class_of(sym)
        if cls in ANNUAL:
            groups.setdefault((b, cls), []).append(sym)
    record = {"cut_version": cut.get("version"), "rebalance_bars": REBAL,
              "data_gate_run_on": gate_doc.get("run_on"),
              "groups": {}}
    for (b, cls), syms in sorted(groups.items()):
        # The loop's own data gate first (`bg_data_gate.json`, written by the
        # standing loop): a member whose daily series the gate refuses
        # (e.g. a wrong-asset file, addendum 226) never reaches the stage.
        refused = {s for s in syms if not any(
            v.get("ready") for k, v in gate.items() if k.startswith(f"{s}@1d@"))}
        data = {s: _series(cache, s) for s in syms if s not in refused}
        data = {s: d for s, d in data.items() if len(d) >= 61}
        # Membership rule, chosen a priori BEFORE any return was read (a
        # crypto cut mixes names whose files end in 2022 with one that
        # starts in 2026, and their common dates are empty): a member is
        # CURRENT (its last bar within 10 days of the group's newest) and has
        # at least 3 years of history. Who is dropped is recorded.
        newest = max(max(d) for d in data.values()) if data else ""
        import datetime as _dt
        def _days(a, b):
            return (_dt.date.fromisoformat(b) - _dt.date.fromisoformat(a)).days
        dropped = {s: ("stale" if _days(max(d), newest) > 10 else "young")
                   for s, d in data.items()
                   if _days(max(d), newest) > 10 or _days(min(d), newest) < 1095}
        data = {s: d for s, d in data.items() if s not in dropped}
        if len(data) < 3:
            continue
        dates = sorted(set.intersection(*(set(d) for d in data.values())))
        if len(dates) < 61:
            continue
        members = sorted(data)
        P = np.array([[data[m][d] for d in dates] for m in members])
        S = P[:, 1:] / P[:, :-1] - 1.0
        dev_n = boundary_for_dated([(d, 0.0) for d in dates[1:]]).index
        S = S[:, :dev_n]
        side = SIDE_COST_BY_CLASS[cls]
        ann = ANNUAL[cls]
        L = np.log1p(S)
        L[:, 0] -= side
        L[:, -1] -= side
        j = np.expm1(L.mean(0))
        curve = np.cumprod(1.0 + S, axis=1).mean(0)
        bh = np.concatenate([[curve[0] - 1.0], curve[1:] / curve[:-1] - 1.0])
        bh[0] = (1 + bh[0]) * (1 - side) - 1
        bh[-1] = (1 + bh[-1]) * (1 - side) - 1
        m21, c21 = _rebalanced(S, REBAL, side)
        d1, c1 = _rebalanced(S, 1, side)
        # How far apart the candidates are, day by day: the paper twin's
        # tracking error against the object the judge scored.
        te = {k: float((v - j).std(ddof=1) * math.sqrt(ann))
              for k, v in (("BH", bh), ("M21", m21), ("D1", d1))}
        record["groups"][f"{b}:{cls}"] = {
            "n_members": len(members), "common_dates": len(dates),
            "dropped": dropped, "refused_by_data_gate": sorted(refused),
            "dev_bars": int(dev_n), "dev_first": dates[1],
            "dev_last": dates[dev_n], "side_cost": side,
            "J": _stats(j, ann), "BH": _stats(bh, ann),
            "M21": {**_stats(m21, ann), "cost_total": c21},
            "D1": {**_stats(d1, ann), "cost_total": c1},
            "tracking_error_vs_J_ann": te,
            "max_member_weight_BH_at_dev_end": float(
                (np.cumprod(1 + S, axis=1)[:, -1]
                 / np.cumprod(1 + S, axis=1)[:, -1].sum()).max()),
        }
    return record


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-root", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rec = measure(pathlib.Path(a.live_root))
    text = json.dumps(rec, indent=2, sort_keys=True)
    if a.out:
        # A record under artifacts/ is append-only: the governed writer
        # creates it once and never overwrites a different one.
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
