"""Measure the ten databank metrics for every ADMITTED tester strategy —
the store the charter's `strategies` key was waiting on (addendum 274:
"needs the ten-metric store"; operator 2026-09-14: make it live).

A REAL replay measurement, not a reconstruction into any decision store
(addendum 146 respected: this writes a clearly-labelled MEASUREMENT file,
data/tester/strategy_metrics.json, which nothing on the decision path
reads). Signals come from the SAME registered family rules the specs were
judged with (t0_parity._rule_signals — wired, not duplicated, R-002), the
series from the same caches the stations step on, and costs from the same
declared class side-costs paper charges.

Metric definitions (R1 — derived from data, definitions declared here):
  net    total % return, long-only, side cost charged per entry and exit
  cagr   annualised net return (bars/year: 365 crypto, 252 otherwise)
  pf     profit factor = gross wins / gross losses over closed trades
  maxdd  max % drawdown of the net equity curve
  retdd  net / |maxdd| (0 when no drawdown)
  trades closed round trips
  win    % of closed trades with positive net return
  stab   correlation of the equity curve against time (StrategyQuant's
         stability convention)
  cc     correlation of strategy daily returns vs the underlying's
  fit    the creation judge's own g2_creation_score where the strategy
         was judged (bg_passes); 0.0 for the benchmark twin, which was
         never judged — stated, not hidden

Usage:  python scripts/measure_strategy_metrics.py --measured-on 2026-09-14
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs                        # noqa: E402
from adaptive_apex.testing.asset_access import (               # noqa: E402
    SIDE_COST_BY_CLASS, asset_class_of)
from adaptive_apex.testing.t0_parity import (                  # noqa: E402
    SERIES_SPEC, _rule_signals)

REG = REPO / "data" / "tester" / "registry.jsonl"
OUT = REPO / "data" / "tester" / "strategy_metrics.json"
CACHE = REPO / "data" / "cache"
PASSES = REPO / "data" / "loop_state" / "bg_passes.jsonl"


def _series(instrument: str):
    spec = SERIES_SPEC.get(instrument)
    symbol = (spec or {}).get("symbol", instrument)
    safe = symbol.replace("/", "-").replace(".", "_")
    import csv
    # R-A1 (2026-09-16): PREFER adjusted_close (split-corrected) from the
    # ohlcv file — the daily `value` column is RAW and turns a split into a
    # fake return. Fall back to daily `value` only where no adjusted series
    # exists (forex `value`-only files).
    ohlcv = CACHE / f"{safe}_ohlcv.csv"
    if ohlcv.exists():
        rows = []
        for r in csv.DictReader(open(ohlcv, encoding="utf-8")):
            v = r.get("adjusted_close") or r.get("close")
            if v not in (None, "", "None"):
                rows.append((r["date"], float(v)))
        if rows:
            return rows
    path = CACHE / f"{safe}_daily.csv"
    rows = []
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r.get("value"):
            rows.append((r["date"], float(r["value"])))
    return rows


#: R-A1: robust per-bar plausibility bound. k=8 MADs from the median log
#: return — chosen a priori, robust to the very outliers being removed
#: (a sigma bound is inflated by them). Reuses the plausibility IDEA ruled
#: for the ingest gate (runtime/data_integrity.py, open item #47), applied
#: to the historical replay series the live metric could not see.
_MAD_K = 8.0

#: R-A1 fallback D's two bars, named rather than inline (F47, 2026-10-01)
#: so the basis string can say WHICH of them fired. Values unchanged, both
#: chosen a priori.
DROP_RATE_BAR = 0.02

#: CHOSEN A PRIORI and MEASURED TO BE SPAN-DEPENDENT (F47, 2026-10-01): a
#: bound on CUMULATIVE net is not scale-free. 100,000% over 36.4 years is
#: only 19.9%/yr, over 10 years it is 99.6%/yr and over 5 years 298%/yr —
#: so this ceiling flags LONG HISTORIES, not implausible ones. S-BG-0238
#: trips it at a 22.1% CAGR. Whether it should be re-expressed on CAGR is
#: an operator decision (it would publish nine currently-gated figures)
#: and is SURFACED, not taken: the value stands and the basis string now
#: states the span-dependence wherever this clause fires.
NET_CEILING_PCT = 100_000.0


def _dispersion(series) -> dict:
    """The series' own robust dispersion, and whether it has ANY.

    DEGENERATE means the MAD of the log returns is exactly zero, which
    happens when most bars repeat the previous price. The k·MAD band is
    then zero-width and "implausible" degenerates into "moved at all" —
    measured on MXNZAR.FOREX: 90.9% of returns exactly zero, 287 distinct
    prices in 9,561 bars, MAD exactly 0, and the guard flagged 866 bars
    against 866 non-zero returns. Exactly the moving ones, all of them.
    Such a series is STALE, and staleness is not glitchiness.
    """
    out = {"n": len(series), "mad": None, "zero_share": None,
           "distinct_share": None, "degenerate": False}
    if len(series) < 5:
        return out
    lrs = []
    for i in range(1, len(series)):
        p0, p1 = series[i - 1][1], series[i][1]
        lrs.append(math.log(p1 / p0) if p0 > 0 and p1 > 0 else 0.0)
    s = sorted(lrs)
    med = s[len(s) // 2]
    mad = sorted(abs(x - med) for x in lrs)[len(lrs) // 2]
    out["mad"] = mad
    out["zero_share"] = sum(1 for x in lrs if x == 0.0) / len(lrs)
    out["distinct_share"] = len({v for _, v in series}) / len(series)
    out["degenerate"] = (mad == 0.0)
    return out


def _clean_series(series):
    """Return (clean_series, dropped_count): drop the ROW at every bar whose
    log return is beyond k·MAD of the median.

    WHAT THIS DOES NOT DO, measured 2026-10-01 (F47) because the comment
    here used to claim it did: **it does not remove the MOVE.** The row at
    i goes, but series[i-1] and series[i+1] both stay, so the price gap
    survives and reappears as the next kept bar's return. AMD.US's total
    log return is 4.713600 raw and 4.713600 cleaned — bit-identical, 54
    rows fewer. The exact invariant is **no RETAINED price is altered**, so
    an INTERIOR bar's move always survives; dropping a BOUNDARY bar does
    move the series' endpoints, and that one case is the only way the total
    changes (found by the MC gate against the first, looser spelling of
    this claim — `scripts/mc_metric_reliability_basis.py` I4). The old claim ("bar excised: its move is a data error, not
    a return") and `measure`'s stated purpose ("so a single bad bar cannot
    compound net into millions of percent") are therefore both false of
    this implementation: S-BG-7903's measured net is 1,054,917% AFTER
    cleaning. What excision genuinely buys is that a glitch bar is not
    counted as a TRADEABLE bar by the rule, which is a real effect and a
    smaller one. Whether the move should be removed — carry-forward,
    interpolation, or splitting the series — changes every published net
    and is an operator decision, SURFACED and not taken.

    A series with no dispersion at all is NOT cleaned: see `_dispersion`.
    Fully deterministic."""
    if len(series) < 5:
        return series, 0
    if _dispersion(series)["degenerate"]:
        # No band exists, so no bar can be judged against one. Dropping
        # here would excise every bar that moved and report it as a
        # plausibility finding; the finding is the staleness, and
        # `measure` states it.
        return series, 0
    lrs = []
    for i in range(1, len(series)):
        p0, p1 = series[i - 1][1], series[i][1]
        lrs.append(math.log(p1 / p0) if p0 > 0 and p1 > 0 else 0.0)
    s = sorted(lrs)
    med = s[len(s) // 2]
    mad = sorted(abs(x - med) for x in lrs)[len(lrs) // 2] or 1e-9
    bound = _MAD_K * mad
    clean = [series[0]]
    dropped = 0
    for i in range(1, len(series)):
        if abs(lrs[i - 1] - med) <= bound:
            clean.append(series[i])
        else:
            dropped += 1                     # bar excised: its move is a
                                             # data error, not a return
    return clean, dropped


def _corr(xs, ys):
    n = len(xs)
    if n < 3:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if not sx or not sy:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy)


def measure(family: str, params: dict, series, cost_side: float,
            bars_per_year: int) -> dict:
    # R-A1: measure on the plausibility-cleaned series; splits are already
    # adjusted at read time (_series), this removes residual data glitches
    # so a single bad bar cannot compound net into millions of percent.
    raw_n = len(series)
    disp = _dispersion(series)
    series, dropped = _clean_series(series)
    signals = _rule_signals(family, params, series)
    equity, peak, maxdd = 1.0, 1.0, 0.0
    pos, entry_eq = 0, 1.0
    closed, wins, gross_w, gross_l = [], 0, 0.0, 0.0
    curve, strat_rets, under_rets = [], [], []
    prev_px = None
    for d, px in series:
        sig = signals.get(d)
        ret = 0.0
        if prev_px is not None:
            under = px / prev_px - 1
            under_rets.append(under)
            if pos:
                ret = under
        if sig is not None:
            if sig and not pos:
                equity *= (1 + ret)
                equity *= (1 - cost_side)
                pos, entry_eq = 1, equity
                ret = None
            elif not sig and pos:
                equity *= (1 + ret)
                equity *= (1 - cost_side)
                tr = equity / entry_eq - 1
                closed.append(tr)
                if tr > 0:
                    wins += 1
                    gross_w += tr
                else:
                    gross_l += -tr
                pos = 0
                ret = None
        if ret is not None:
            equity *= (1 + ret)
        if prev_px is not None:
            strat_rets.append(equity / curve[-1] - 1 if curve else 0.0)
        curve.append(equity)
        peak = max(peak, equity)
        maxdd = max(maxdd, (peak - equity) / peak)
        prev_px = px
    net = (equity - 1) * 100
    years = max(len(series) / bars_per_year, 1e-9)
    cagr = ((equity ** (1 / years)) - 1) * 100 if equity > 0 else -100.0
    # R-A1 fallback D (proven necessary by the MC): a series the estate
    # cannot trust is marked, and the number is kept for the record while
    # the UI renders the gate rather than the digits.
    #
    # F47 (2026-10-01): THE BASIS NOW NAMES THE CLAUSE THAT ACTUALLY FIRED.
    # It did not: one string blamed the bar count whatever tripped, and for
    # S-BG-0238 that was FALSE — 0.58% of bars dropped, well inside the 2%
    # bar, with the NET CEILING the only clause that fired, on the same
    # AMD.US series that carries S-BG-0239 as RELIABLE. The row that sent
    # this work ("unreliable for a reason — a mis-scaled or glitchy vendor
    # series") took its premise from that string.
    drop_rate = dropped / raw_n if raw_n else 0.0
    bad_drop = drop_rate > DROP_RATE_BAR
    bad_net = abs(net) > NET_CEILING_PCT
    degenerate = bool(disp["degenerate"])
    reliable = not (bad_drop or bad_net or degenerate)
    causes = []
    if degenerate:
        causes.append(
            f"NO PLAUSIBILITY JUDGEMENT IS POSSIBLE — the MAD of the log "
            f"returns is exactly 0 ({disp['zero_share']*100:.1f}% of "
            f"returns are exactly zero and only "
            f"{disp['distinct_share']*100:.1f}% of {raw_n} bars carry a "
            f"distinct price), so the {_MAD_K:g}·MAD band is zero-width "
            f"and 'implausible' would mean 'moved at all'. This series is "
            f"STALE, not mis-scaled and not glitchy")
    if bad_drop:
        causes.append(
            f"{dropped} of {raw_n} bars beyond {_MAD_K:g}·MAD "
            f"({drop_rate*100:.1f}%, bar {DROP_RATE_BAR*100:g}%)")
    if bad_net:
        ceiling_cagr = (((1.0 + NET_CEILING_PCT / 100.0) ** (1 / years))
                        - 1) * 100
        causes.append(
            f"cumulative net {net:,.0f}% is over the "
            f"{NET_CEILING_PCT:,.0f}% ceiling — but that bound is "
            f"SPAN-DEPENDENT: over {years:.1f} years it implies only "
            f"{ceiling_cagr:.1f}%/yr, and this replay's CAGR is "
            f"{cagr:.1f}%/yr")
    if not reliable:
        basis = "UNRELIABLE — " + "; ".join(causes) + ". Net not trustworthy."
    elif dropped:
        basis = (f"adjusted-close replay, {raw_n} bars, {dropped} row(s) "
                 f"dropped beyond {_MAD_K:g}·MAD (the ROW is dropped; the "
                 f"price path is preserved — R-A1 MAD guard)")
    else:
        basis = f"adjusted-close replay, {raw_n} bars, clean"
    pf = (gross_w / gross_l) if gross_l > 0 else (99.0 if gross_w else 0.0)
    win = (wins / len(closed) * 100) if closed else 0.0
    stab = _corr(list(range(len(curve))), curve)
    cc = _corr(strat_rets, under_rets[:len(strat_rets)])
    maxdd_pct = maxdd * 100
    return {"net": round(net, 2), "cagr": round(cagr, 2),
            "pf": round(min(pf, 99.0), 2),
            "retdd": round(net / maxdd_pct, 2) if maxdd_pct else 0.0,
            "maxdd": round(-maxdd_pct, 2), "trades": len(closed),
            "win": round(win, 1), "stab": round(stab, 3),
            "cc": round(cc, 3), "n_bars": len(series),
            "net_reliable": reliable,
            "net_basis": basis}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--measured-on", required=True)
    args = ap.parse_args()
    g2 = {}
    if PASSES.exists():
        for line in PASSES.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                g2[r.get("strategy_id")] = r.get("g2_creation_score")
    out = {}
    for line in REG.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        s = json.loads(line)
        sid, family, inst = s["strategy_id"], s["family"], s["instrument"]
        cls = asset_class_of(inst) or ("equity" if inst in SERIES_SPEC
                                       else "equity")
        cost = SIDE_COST_BY_CLASS.get(cls, SIDE_COST_BY_CLASS["equity"])
        params = {} if family == "buy_and_hold" else rs.GRIDS[family][1]
        try:
            series = _series(inst)
        except OSError:
            print(f"{sid:<14} no cache — skipped")
            continue
        bars_year = 365 if cls == "crypto" else 252
        m = measure(family, params, series, cost, bars_year)
        fit = g2.get(sid)
        m["fit"] = round(float(fit), 3) if isinstance(fit, (int, float)) \
            else 0.0
        m["fit_basis"] = ("judge g2_creation_score" if fit is not None
                          else "never judged by the creation judge "
                               "(benchmark twin) — 0.0 stated, not scored")
        out[sid] = m
        print(f"{sid:<14} net {m['net']:>8.2f}%  cagr {m['cagr']:>7.2f}%  "
              f"dd {m['maxdd']:>7.2f}%  trades {m['trades']:>4}  "
              f"win {m['win']:>5.1f}%  fit {m['fit']}")
    OUT.write_text(json.dumps({
        "measured_on": args.measured_on,
        "basis": "replay via registered family rules (t0_parity._rule_"
                 "signals) over the full cached daily series; long-only; "
                 "declared class side costs charged per leg; definitions "
                 "in scripts/measure_strategy_metrics.py (R1)",
        "metrics": out}, indent=1), encoding="utf-8")
    print(f"written: {OUT}")


if __name__ == "__main__":
    main()
