"""F175 / CL-696 — do exit variants help the mean-reversion rules? A measurement.

CL-696 says the four reversion rules (`stretch_reversion`, `rsi_reversion`,
`stoch_rsi` and `divergence` in `scripts/run_specifications.py`) close a
position only on their own reversion signal. They have no stop and no time
exit, so on the live passes risk to reward is 1 : 0.75 to 1 : 1.23. The row
asks whether an exit variant improves the out-of-sample record. This script
answers that and writes two records. It touches no decision path and no
store.

LEG 1, `pass_trades`: the per-trade shape of every LIVE paper pass in those
families (`data/tester/registry.jsonl` through `forward_registry.read`).
Each trade has its hold in bars, its net return at the class side cost per
leg, and its maximum adverse close. This is IN-SAMPLE and SELECTED (the passes
passed), so it describes the shape and decides nothing.

LEG 2, `population`: the exit variants on a broad universe, not the passes.
PRE-REGISTERED in this docstring before any variant's return was read; the
registration is this text, and its sha256 is in the research note:
  * series: `measure_strategy_metrics._series`, the ADJUSTED source (CL-279),
    cleaned by `_clean_series`, as the metric store reads them.
  * universe: every 4th `*_US_daily.csv` name in sorted order, plus every
    `*_FOREX_daily.csv`, kept where at least 1,500 bars survive cleaning.
  * params: each family's PRE-REGISTERED candidate (`run_specifications.GRIDS`).
  * base: the rule as it runs.
  * time_N: exit at the close of bar entry + H, where H is the rule's own
    lookback (stretch N, rsi n, stoch_rsi n, divergence N). Then STAND ASIDE
    until the base rule itself goes flat, with no instant re-entry.
  * time_2N: H is twice the lookback. A sensitivity arm, counted, not chosen.
  * stop: exit when close < entry * (1 - 2 * sd * sqrt(L)), where sd is the
    population stdev of the L daily log returns before entry and L is the
    lookback. The same stand-aside applies.
  * read: per instrument and per time half (first and second half of its
    bars), the annualised Sharpe of the daily net strategy return (sqrt 252),
    the mean trade and the worst trade. Each variant is read minus the base.
  * cost: `asset_access.SIDE_COST_BY_CLASS` per leg, charged on every change
    of position.
R1: H = lookback is CHOSEN A PRIORI, on the reading that a reversion measured
against an N-bar window has had N bars to happen. The 2-sigma-of-an-L-bar-move
stop is CHOSEN A PRIORI as the conventional two-sided 95% width. Neither was
tuned. Both arms were registered before any read.

DETERMINISM: no clock, no randomness. `--measured-on` names the date for the
record. The live root is read through `governance.live_root`, read-only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import statistics as st
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.measure_strategy_metrics as M                    # noqa: E402
import scripts.run_specifications as rs                         # noqa: E402
from adaptive_apex.governance.live_root import live_root        # noqa: E402

FAMILIES = ("stretch_reversion", "rsi_reversion", "stoch_rsi", "divergence")
LOOK = {"stretch_reversion": "N", "rsi_reversion": "n", "stoch_rsi": "n",
        "divergence": "N"}
VARIANTS = ("time_N", "time_2N", "stop")
MIN_BARS = 1500


def _point_live(root: pathlib.Path) -> None:
    M.CACHE = root / "data" / "cache"
    M.REG = root / "data" / "tester" / "registry.jsonl"


def base_path(series, family, params):
    # The rule's own position object goes back to it unchanged: a rule may carry
    # state on it (volume_spike's countdown), and normalising it would drop that
    # (tests/test_volume_spike_exposure.py). Only the record is 0/1.
    fn, pos, out = rs.SINGLE[family], 0, [0] * len(series)
    for i in range(rs.WARMUP, len(series)):
        pos = fn(series, i, params, pos)
        out[i] = 1 if pos else 0
    return out


def variant_path(series, base, lookback, name):
    """`base` with a forced exit, then flat until `base` itself goes flat."""
    out, ent, aside, floor = [0] * len(series), None, False, 0.0
    for i in range(len(series)):
        if base[i] == 0:
            ent, aside = None, False
            continue
        if aside:
            continue
        if ent is None:
            ent = i
            if name == "stop":
                lr = [math.log(series[j][1] / series[j - 1][1])
                      for j in range(max(1, i - lookback), i)]
                sd = st.pstdev(lr) if len(lr) > 1 else 0.0
                floor = series[i][1] * (1 - 2 * sd * math.sqrt(lookback))
        held = i - ent
        hit = ((name == "time_N" and held >= lookback)
               or (name == "time_2N" and held >= 2 * lookback)
               or (name == "stop" and held > 0 and series[i][1] < floor))
        if hit:
            aside = True
            continue
        out[i] = 1
    return out


def evaluate(series, pos, cost, lo, hi):
    """Daily net returns on bars [lo, hi): the position at close i-1 earns bar i."""
    rets, trades, cur = [], [], None
    for i in range(max(lo, 1), hi):
        r = pos[i - 1] * (series[i][1] / series[i - 1][1] - 1)
        if pos[i] != pos[i - 1]:
            r -= cost
        rets.append(r)
        if pos[i] and not pos[i - 1]:
            cur = series[i][1] * (1 + cost)
        elif not pos[i] and pos[i - 1] and cur:
            trades.append(series[i][1] * (1 - cost) / cur - 1)
            cur = None
    sd = st.pstdev(rets) if len(rets) > 1 else 0.0
    return {"sharpe": (st.mean(rets) / sd * math.sqrt(252)) if sd else 0.0,
            "trades": len(trades),
            "mean_trade": st.mean(trades) if trades else 0.0,
            "worst_trade": min(trades) if trades else 0.0}


def pass_trades():
    from adaptive_apex.testing.averaged_position import forward_params, is_station
    from adaptive_apex.testing.forward_registry import read
    rows = []
    for s in read(live_root(REPO), path=str(M.REG)).live:
        if s["family"] not in FAMILIES:
            continue
        params = forward_params(s)
        if is_station(params):
            continue
        series, _ = M._clean_series(M._series(s["instrument"]))
        cls = M.asset_class_of(s["instrument"]) or "equity"
        cost = M.SIDE_COST_BY_CLASS.get(cls, M.SIDE_COST_BY_CLASS["equity"])
        pos = base_path(series, s["family"], params)
        trades, ent = [], None
        for i in range(1, len(series)):
            if pos[i] and not pos[i - 1]:
                ent = i
            elif not pos[i] and pos[i - 1] and ent is not None:
                e = series[ent][1]
                trades.append({"entry": series[ent][0], "exit": series[i][0],
                               "hold": i - ent,
                               "ret": series[i][1] / e * (1 - cost) / (1 + cost) - 1,
                               "mae": min(p for _, p in series[ent:i + 1]) / e - 1})
                ent = None
        rows.append({"strategy_id": s["strategy_id"], "family": s["family"],
                     "instrument": s["instrument"], "params": params,
                     "cost_side": cost, "trades": trades})
    return rows


def population():
    cache = M.CACHE
    paths = sorted(cache.glob("*_US_daily.csv"))[::4] + sorted(cache.glob("*_FOREX_daily.csv"))
    out = []
    for path in paths:
        sym, venue = path.name[:-len("_daily.csv")].rsplit("_", 1)
        cls = "fx" if venue == "FOREX" else "equity"
        cost = M.SIDE_COST_BY_CLASS[cls]
        try:
            series, _ = M._clean_series(M._series(f"{sym}.{venue}"))
        except OSError:
            continue
        if len(series) < MIN_BARS:
            continue
        half = len(series) // 2
        for fam in FAMILIES:
            params = rs.GRIDS[fam][1]
            base = base_path(series, fam, params)
            row = {"instrument": f"{sym}.{venue}", "class": cls, "family": fam,
                   "bars": len(series),
                   "base": [evaluate(series, base, cost, 0, half),
                            evaluate(series, base, cost, half, len(series))]}
            for v in VARIANTS:
                p = variant_path(series, base, params[LOOK[fam]], v)
                row[v] = [evaluate(series, p, cost, 0, half),
                          evaluate(series, p, cost, half, len(series))]
            out.append(row)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--measured-on", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    _point_live(live_root(REPO))
    from adaptive_apex.governance.gate_report import write_record
    out = pathlib.Path(a.out)
    reg = hashlib.sha256(__doc__.encode("utf-8")).hexdigest()
    for name, fn in (("pass_trades", pass_trades), ("population", population)):
        # A record under artifacts/ is never overwritten with other text
        # (gate_report.write_record; the run goes to scratch instead).
        held = write_record(json.dumps({"measured_on": a.measured_on,
                                        "registration_sha256": reg,
                                        "rows": fn()}),
                            out / f"{name}_{a.measured_on}.json")
        print("holds this run:", held)


if __name__ == "__main__":
    main()
