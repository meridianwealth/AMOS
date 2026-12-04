"""F276 / CL-1076 step 1 -- the held-out replays split into GROSS and COST, with
max drawdown, measured on the point-in-time replays the creation judge already
ran (CL-721 / R-L02-1).

READ-ONLY over the live stores. Inputs, named (R4 step 1):

* <root>/data/trials/pit_replays.jsonl -- one row per judged holdout replay: the
  replayed candidate (`candidate`, the params the engine was handed), window
  start and end, the recorded `paper_net_return` / `paper_sharpe` /
  `paper_trades`, the admissibility label.
* <root>/data/loop_state/bg_failures.jsonl and bg_passes.jsonl -- the judged
  row of each strategy: `cost.round_trip_bps` (the cost the judge charged, so
  the replay's `cost_side` was round_trip / 2, `scripts/loop_background.py`
  replay_judged call), interval, route, the development-span figures.
* <root>/data/trials/kc4_pool.jsonl -- `instrument_bar_size`, `regime_label`.
* <root>/data/cache/ -- read ONLY through the door, `market_data.get_bars`,
  with every vendor fetch patched to raise (as research/measure_cl695_pit_capture.py).

THE WINDOWS ARE SPENT (R-CL695-3 O8d). This script re-runs the SHIPPED paper
engine (`pit_replay.replay_window`, which never writes the replay ledger; only
`record_replay` does) into a scratch store, twice per window: at the judge's
cost_side (the FIDELITY leg: it must reproduce the recorded net return) and at
GROSS_SIDE, numerically zero (the GROSS leg; the engine refuses exactly 0). It is a DESCRIPTIVE decomposition of looks
already taken. Nothing here selects, ranks for adoption, or judges; anything
read off it is a hypothesis for a pre-registration judged on replays appended
after that pre-registration's commit (the CL-1076 row's own condition).

Per window:
  net, gross        compounded return over the window (engine equity)
  cost_drag         gross - net (return points); cost_share = cost_drag / |gross|
  sharpe_net/gross  `pit_replay._sharpe` on the engine's equity returns
  mdd_net/gross     max peak-to-trough fall of the engine equity
  bh_ret, bh_mdd    buy-and-hold over the same window bars (the instrument)
  exposure          mean |position| over the window (judged_positions)
  trades_per_year   engine trades / window years (bars per year from the interval)

No wall clock is read: dates come from the rows and the series.

Usage:
    py -3.14 research/measure_r_cl1076.py --root LIVE_TREE --out OUT.jsonl
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.data_vendors import market_data as md  # noqa: E402
from adaptive_apex.research import pit_replay as pr  # noqa: E402
import scripts.run_specifications as rs  # noqa: E402

#: bars per year per interval, chosen a priori from the calendar (daily: 252
#: session days for equities, 365 for 24/7 crypto, decided per instrument by the
#: .CC suffix); sub-day intervals are reported but not annualised here.
DAILY_BARS = {"equity": 252, "crypto": 365}

#: the GROSS leg's side cost. The engine refuses cost_side <= 0 by design (T-R1:
#: "a zero or negative side cost is an optimistic fill"), so the gross leg runs
#: at 1e-8 a side (0.0001 bp), chosen a priori as numerically zero against the
#: smallest registered side cost in the set (tens of bps). It is a MEASUREMENT
#: of what the signal earned before cost, never a fill and never evidence.
GROSS_SIDE = 1e-8


def _no_fetch(*a, **k):
    raise RuntimeError("vendor fetch refused: this measurement reads the cache only")


def _rows(path):
    out = []
    p = pathlib.Path(path)
    if not p.exists():
        return out
    with open(p, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip("\x00").strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def max_drawdown(eq):
    peak, mdd = None, 0.0
    for v in eq:
        peak = v if peak is None or v > peak else peak
        if peak and peak > 0:
            mdd = min(mdd, v / peak - 1.0)
    return mdd


def _adm():
    return pr.Admissibility(state="MEASUREMENT", reason="research re-run, not a look",
                            reserved_on=None, first_look_on=None, first_look_id=None,
                            family_fixed_on=None, map_version=None)


def _run(row, series, dev_n, cost_side, positions, td, tag):
    return pr.replay_window(
        strategy_id=f"{row['strategy_id']}-{tag}", family=row["family"],
        instrument=row["instrument"], candidate=dict(row["candidate"]),
        candidate_basis="pre-registered", series=series, dev_n=dev_n, cost_side=cost_side,
        positions=positions, regime_labels={}, admissibility=_adm(),
        replay_store_dir=pathlib.Path(td) / "replay" / tag)


def measure(row, judged, pool):
    sid = row["strategy_id"]
    base = {"strategy_id": sid, "family": row["family"], "instrument": row["instrument"],
            "admissibility": (row.get("admissibility") or {}).get("state"),
            "window_start": row["window_start"], "window_end": row["window_end"],
            "window_bars": row.get("window_bars"), "replay_on": row["replay_on"],
            "rec_net": row.get("paper_net_return"), "rec_sharpe": row.get("paper_sharpe"),
            "rec_trades": row.get("paper_trades"),
            "engine": "averaged" if "station" in (row.get("candidate") or {}) else "point"}
    bs = pool.get("instrument_bar_size")
    if not bs:
        return dict(base, state="NO-BAR-SIZE")
    sym, iv = bs.rsplit(" ", 1)
    cost = (judged.get("cost") or {}).get("round_trip_bps")
    base.update(interval=iv, regime_label=pool.get("regime_label"),
                route=judged.get("route"), cost_rt_bps=cost,
                cost_source=(judged.get("cost") or {}).get("source"),
                g3_in_sample=judged.get("g3_in_sample"),
                g3_out_of_sample=judged.get("g3_out_of_sample"),
                performance=judged.get("performance"))
    if cost is None:
        return dict(base, state="NO-COST")
    try:
        series = md.get_bars({"symbol": sym}, interval=iv, fetched_on=str(row["replay_on"])[:10])
    except Exception as exc:  # noqa: BLE001
        return dict(base, state="NOT-SERVED", why=f"{type(exc).__name__}: {str(exc)[:160]}")
    we, ws = str(row["window_end"]), str(row["window_start"])
    series = [b for b in series if str(b[0]) <= we]
    idx = next((i for i, b in enumerate(series) if str(b[0]) == ws), None)
    if idx is None:
        return dict(base, state="WINDOW-START-NOT-IN-SERIES")
    dev_n = idx - rs.WARMUP
    try:
        positions = pr.judged_positions(row["family"], row["candidate"], series)
    except Exception as exc:  # noqa: BLE001
        return dict(base, state="POSITIONS-FAILED", why=f"{type(exc).__name__}: {str(exc)[:160]}")
    cost_side = float(cost) / 1e4 / 2.0
    try:
        with tempfile.TemporaryDirectory(prefix="cl1076_") as td:
            net = _run(row, series, dev_n, cost_side, positions, td, "net")
            gross = _run(row, series, dev_n, GROSS_SIDE, positions, td, "gross")
    except Exception as exc:  # noqa: BLE001
        return dict(base, state="REPLAY-FAILED", why=f"{type(exc).__name__}: {str(exc)[:200]}")
    closes = [float(b[1]) for b in series[idx - 1:]]
    bh = [c / closes[0] for c in closes] if closes and closes[0] > 0 else []
    win_pos = [abs(float(p)) for p in positions[dev_n:]]
    crypto = sym.endswith(".CC")
    years = None
    if iv == "1d":
        years = len(win_pos) / DAILY_BARS["crypto" if crypto else "equity"]
    n_net, n_gross = net.paper_net_return, gross.paper_net_return
    drag = (n_gross - n_net) if (n_net is not None and n_gross is not None) else None
    return dict(
        base, state="MEASURED", asset_class="crypto" if crypto else "equity",
        window_bars_rebuilt=net.window_bars, years=years,
        net=n_net, gross=n_gross, cost_drag=drag,
        cost_share=(drag / abs(n_gross)) if drag is not None and n_gross else None,
        sharpe_net=net.paper_sharpe, sharpe_gross=gross.paper_sharpe,
        mdd_net=max_drawdown(net.equity_points), mdd_gross=max_drawdown(gross.equity_points),
        trades=net.paper_trades, round_trips=net.round_trips_completed,
        trades_per_year=(net.paper_trades / years) if years else None,
        exposure=(sum(win_pos) / len(win_pos)) if win_pos else None,
        bh_ret=(bh[-1] - 1.0) if bh else None, bh_mdd=max_drawdown(bh) if bh else None,
        fidelity_net=(abs(n_net - row["paper_net_return"]) if n_net is not None
                      and row.get("paper_net_return") is not None else None),
        fidelity_trades=(net.paper_trades - row["paper_trades"])
        if row.get("paper_trades") is not None else None)


#: a rebuilt window counts as REPRODUCED when its net return is within this of
#: the recorded one (chosen a priori: float noise is ~1e-10; anything larger is
#: a different path, e.g. a lead_lag leader the rebuild could not serve).
FIDELITY_TOL = 1e-6


def _med(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    n = len(xs)
    return xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2])


def _line(label, rs_):
    g = [r["gross"] for r in rs_]
    n = [r["net"] for r in rs_]
    return {
        "set": label, "n": len(rs_),
        "med_gross": _med(g), "med_net": _med(n), "med_cost_drag": _med([r["cost_drag"] for r in rs_]),
        "gross_pos": sum(1 for x in g if x > 0), "net_pos": sum(1 for x in n if x > 0),
        "cost_flips_sign": sum(1 for r in rs_ if r["gross"] > 0 and r["net"] <= 0),
        "med_sharpe_gross": _med([r["sharpe_gross"] for r in rs_]),
        "med_sharpe_net": _med([r["sharpe_net"] for r in rs_]),
        "med_mdd_net": _med([r["mdd_net"] for r in rs_]),
        "med_bh_ret": _med([r["bh_ret"] for r in rs_]), "med_bh_mdd": _med([r["bh_mdd"] for r in rs_]),
        "med_exposure": _med([r["exposure"] for r in rs_]),
        "med_trades_per_year": _med([r["trades_per_year"] for r in rs_]),
        "med_cost_rt_bps": _med([r["cost_rt_bps"] for r in rs_]),
        "beats_bh_net": sum(1 for r in rs_ if r["bh_ret"] is not None and r["net"] > r["bh_ret"]),
        "shallower_dd_than_bh": sum(1 for r in rs_ if r["bh_mdd"] is not None
                                    and r["mdd_net"] > r["bh_mdd"]),
    }


def summarise(path):
    rows = [r for r in _rows(path)]
    states = {}
    for r in rows:
        states[r["state"]] = states.get(r["state"], 0) + 1
    meas = [r for r in rows if r["state"] == "MEASURED"]
    ok = [r for r in meas if r.get("fidelity_net") is not None and r["fidelity_net"] <= FIDELITY_TOL]
    bad = [r for r in meas if r not in ok]
    out = {"states": states, "reproduced": len(ok), "not_reproduced": len(bad),
           "not_reproduced_by_family": {}}
    for r in bad:
        out["not_reproduced_by_family"][r["family"]] = out["not_reproduced_by_family"].get(r["family"], 0) + 1
    out["sets"] = []
    for adm in ("ADMISSIBLE", "WINDOW-CONTAMINATED"):
        sub = [r for r in ok if r["admissibility"] == adm]
        out["sets"].append(_line(adm, sub))
        for ac in ("crypto", "equity"):
            out["sets"].append(_line(f"{adm} {ac}", [r for r in sub if r["asset_class"] == ac]))
    adm = [r for r in ok if r["admissibility"] == "ADMISSIBLE"]
    fams = sorted({r["family"] for r in adm})
    out["families_admissible"] = [_line(f, [r for r in adm if r["family"] == f]) for f in fams]
    # turnover against cost: Spearman rank correlation of trades/yr with cost drag, ADMISSIBLE
    pairs = [(r["trades_per_year"], r["cost_drag"]) for r in adm
             if r["trades_per_year"] is not None and r["cost_drag"] is not None]
    if len(pairs) > 2:
        def ranks(v):
            o = sorted(range(len(v)), key=lambda i: v[i])
            rk = [0.0] * len(v)
            for k, i in enumerate(o):
                rk[i] = float(k)
            return rk
        a_, b_ = ranks([p[0] for p in pairs]), ranks([p[1] for p in pairs])
        ma, mb = sum(a_) / len(a_), sum(b_) / len(b_)
        cov = sum((x - ma) * (y - mb) for x, y in zip(a_, b_))
        va = math.sqrt(sum((x - ma) ** 2 for x in a_))
        vb = math.sqrt(sum((y - mb) ** 2 for y in b_))
        out["spearman_trades_vs_cost_drag_admissible"] = cov / (va * vb) if va and vb else None
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root")
    ap.add_argument("--out")
    ap.add_argument("--summary", help="summarise a written OUT.jsonl and print JSON; reads no store")
    a = ap.parse_args(argv)
    if a.summary:
        print(json.dumps(summarise(a.summary), indent=1, sort_keys=True, default=str))
        return
    if not (a.root and a.out):
        ap.error("--root and --out are required unless --summary is given")
    root = pathlib.Path(a.root)
    md.CACHE = root / "data" / "cache"
    for name in ("eod_rows", "eodhd_minutes", "binance_minutes", "_api_key"):
        setattr(md, name, _no_fetch)
    replays = _rows(root / "data" / "trials" / "pit_replays.jsonl")
    ids = {r["strategy_id"] for r in replays}
    judged = {}
    for name in ("bg_failures.jsonl", "bg_passes.jsonl"):
        for r in _rows(root / "data" / "loop_state" / name):
            if r.get("strategy_id") in ids:
                judged[r["strategy_id"]] = r
    pool = {}
    for r in _rows(root / "data" / "trials" / "kc4_pool.jsonl"):
        if r.get("strategy_id") in ids and r.get("instrument_bar_size"):
            pool[r["strategy_id"]] = r
    out = []
    for row in replays:
        out.append(measure(row, judged.get(row["strategy_id"], {}),
                           pool.get(row["strategy_id"], {})))
        o = out[-1]
        print(o["strategy_id"], o["state"], o.get("net"), o.get("gross"), o.get("fidelity_net"),
              flush=True)
    from adaptive_apex.governance.gate_report import write_record
    write_record("".join(json.dumps(o, sort_keys=True, default=str) + "\n" for o in out), a.out)


if __name__ == "__main__":
    main()
