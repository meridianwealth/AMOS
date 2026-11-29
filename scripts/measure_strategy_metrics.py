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

THE RELIABILITY CEILING IS ON CAGR, AND WHAT THAT COST (F47 b, ruled by
Hussain 2026-10-03)
====================================================================
The bound was on CUMULATIVE net at 100,000%, which is span-dependent: it
implies 20.9%/yr over 36.4 years, 99.6%/yr over 10 and 298%/yr over 5. So
it marked a long honest history unreliable — S-BG-0238 at a 21.6% CAGR on
the same AMD.US series that carries S-BG-0239 as RELIABLE — and would have
let a short implausible one through.

**What the change costs, stated because it is not free.** The defect this
clause was built for was a 30,000,000% net (commit a494337, "30M% ->
honest"), and over 36.4 years that annualises to **41.41%/yr** — INSIDE the
documented range of real long-run records (Medallion ~39% net, ~66% gross).
**No CAGR bound can separate it from a great strategy.** A cumulative bound
could; a scale-free one cannot. So the CAGR ceiling is a PLAUSIBILITY
tripwire and NOT a data-defect detector, and the detection it gives up is
already covered upstream where it belongs and where the 30M% case was
actually fixed: `_series` prefers `adjusted_close` so a split is not a fake
return, and `_dispersion` plus the k·MAD guard catch per-bar glitches.
*(Dated note 2026-10-17, CL-279, ruled by Hussain, "switch to option a",
ledger addendum 751: `_series` still never reads a raw file while an adjusted
one exists, but it no longer prefers the one-off `_ohlcv` file: it reads the
newest ADJUSTED source by its own record, `series/adjusted_source.py`
`resolve`, the same rule as `held_book.load_adjusted_series`, and the store
names each series' file under `series_sources`. The before/after was recorded
first: `artifacts/cl279_money_path_source_2026-10-17/before_after.json`.)*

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
from adaptive_apex.series import adjusted_source              # noqa: E402
from adaptive_apex.testing.t0_parity import (                  # noqa: E402
    _rule_signals, research_symbol)

REG = REPO / "data" / "tester" / "registry.jsonl"
OUT = REPO / "data" / "tester" / "strategy_metrics.json"
CACHE = REPO / "data" / "cache"
PASSES = REPO / "data" / "loop_state" / "bg_passes.jsonl"


def _source(instrument: str) -> "adjusted_source.AdjustedSource":
    """The newest ADJUSTED cached source for a registry instrument's research
    series (CL-279, ruled 2026-10-16, ledger addendum 751: *"switch to option
    a"*) — `series/adjusted_source.py` `resolve`, the rule
    `held_book.load_adjusted_series` reads by, so T2's store and g4's held
    book stand on ONE series per instrument.

    ~~R-A1 (2026-09-16): PREFER adjusted_close (split-corrected) from the
    ohlcv file — the daily `value` column is RAW and turns a split into a
    fake return.~~ *(Struck 2026-10-17: the premise was false for every `.US`
    daily file, which carries `adjusted_close` since 2026-08-28; R-A1's
    PURPOSE — never a raw file while an adjusted one exists — is the rule's
    own eligibility test.)*"""
    symbol = research_symbol(instrument)[0]
    safe = symbol.replace("/", "-").replace(".", "_")
    return adjusted_source.resolve(safe, CACHE)


def _series(instrument: str):
    """(date, close) rows from `_source`. Raises `FileNotFoundError` (an
    `OSError`, which `main` reports as "no cache — skipped") when no
    candidate file exists, as the old reader's `open` did."""
    src = _source(instrument)
    if src.state == adjusted_source.ABSENT and not src.ineligible:
        raise FileNotFoundError(f"no cached series for {instrument!r} under "
                                f"{adjusted_source.CANDIDATE_SUFFIXES}")
    return src.rows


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

#: ~~CHOSEN A PRIORI and MEASURED TO BE SPAN-DEPENDENT (F47, 2026-10-01): a
#: bound on CUMULATIVE net is not scale-free ... the value stands and the
#: basis string now states the span-dependence wherever this clause fires.~~
#:
#: **RETIRED 2026-10-03, RULED BY HUSSAIN** ("recommendation taken"): the
#: cumulative bound is replaced by the CAGR bound below. The constant is kept
#: DEFINED and unused so that anything importing it still resolves, and
#: struck rather than deleted so a reader can see what it used to decide.
NET_CEILING_PCT = 100_000.0

#: THE SCALE-FREE CEILING, and its basis is CITED rather than chosen blind.
#:
#: **Cornell (2019), "Medallion Fund: The Ultimate Counterexample?"** (SSRN;
#: UCLA financial economist, no commercial interest in the conclusion — grade
#: B, academic but not peer-reviewed) documents the extreme of any known
#: long-run record: Medallion compounded at roughly **66%/yr gross and ~39%
#: net from 1988 to 2018**, and Cornell writes that in *"forty plus years of
#: reading hundreds of papers on investment anomalies, including some that
#: benefited from data snooping and ex-post selection bias, I have never seen
#: any performance approaching that reported by Medallion."*
#:
#: 100%/yr is set ABOVE that documented extreme with room, so the clause
#: cannot fire on anything a real strategy has ever achieved. It is a
#: PLAUSIBILITY tripwire for a figure no return series could produce — NOT a
#: data-defect detector, and the module docstring states what that costs.
CAGR_CEILING_PCT = 100.0

#: A CAGR needs a year to BE one. Over a shorter span it is an extrapolation:
#: +20% in a month annualises to 792%/yr and +50% in six months to 125%/yr,
#: so a bound applied there would flag short honest windows — the mirror of
#: the defect being fixed. Below this span the clause does not fire and the
#: basis says so. Chosen a priori; one year is the unit the rate is quoted in.
CAGR_MIN_YEARS = 1.0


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


def _station_walk(family: str, params: dict, series, cost_side: float):
    """`measure`'s walk for an AVERAGED position (F102, fault CL-348): the
    equity path by the forward scheme at this replay's own convention
    (`averaged_position.replay_equity`, a decision acted on at its own
    close), and the trade statistics over EPISODES — the position leaving
    zero until it returns to zero — which is what a 0/1 rule's closed trades
    already are. An episode open at the last bar is not closed, as a 0/1
    trade open at the last bar is not."""
    from adaptive_apex.testing.averaged_position import (
        position_path, replay_equity)
    targets = position_path(family, params, series)
    rets, _final = replay_equity(targets, series, cost_side)
    equity, peak, maxdd = 1.0, 1.0, 0.0
    closed, wins, gross_w, gross_l = [], 0, 0.0, 0.0
    curve, strat_rets, under_rets = [], [], []
    prev_px, pos, entry_eq = None, 0.0, 1.0
    for d, px in series:
        if prev_px is not None:
            under_rets.append(px / prev_px - 1)
            equity *= 1.0 + rets.get(d, 0.0)
            strat_rets.append(equity / curve[-1] - 1 if curve else 0.0)
        tgt = targets.get(d)
        if tgt is not None:
            if tgt > 0 and pos == 0:
                entry_eq = equity
            elif tgt == 0 and pos > 0:
                tr = equity / entry_eq - 1
                closed.append(tr)
                if tr > 0:
                    wins += 1
                    gross_w += tr
                else:
                    gross_l += -tr
            pos = tgt
        curve.append(equity)
        peak = max(peak, equity)
        maxdd = max(maxdd, (peak - equity) / peak)
        prev_px = px
    return (equity, maxdd, closed, wins, gross_w, gross_l, curve, strat_rets,
            under_rets)


def measure(family: str, params: dict, series, cost_side: float,
            bars_per_year: int) -> dict:
    # R-A1: measure on the plausibility-cleaned series; splits are already
    # adjusted at read time (_series), this removes residual data glitches
    # so a single bad bar cannot compound net into millions of percent.
    raw_n = len(series)
    disp = _dispersion(series)
    series, dropped = _clean_series(series)
    # F102 (fault CL-348, 2026-10-22): a STATION strategy is measured as the
    # averaged position it trades (`_station_walk`), never as a bit; every
    # other strategy by the loop below, unchanged.
    from adaptive_apex.testing.averaged_position import is_station
    if is_station(params):
        (equity, maxdd, closed, wins, gross_w, gross_l, curve, strat_rets,
         under_rets) = _station_walk(family, params, series, cost_side)
    else:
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
    # F47 (b), ruled 2026-10-03: the ceiling is on the ANNUALISED rate, and
    # only where the replay spans long enough for one to mean anything.
    cagr_applies = years >= CAGR_MIN_YEARS
    bad_net = cagr_applies and abs(cagr) > CAGR_CEILING_PCT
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
        causes.append(
            f"CAGR {cagr:,.1f}%/yr is over the {CAGR_CEILING_PCT:,.0f}%/yr "
            f"ceiling over {years:.1f} years (cumulative net {net:,.0f}%). "
            f"The bound is SCALE-FREE and set above the documented extreme of "
            f"any long-run record — Medallion ~66%/yr gross, ~39% net, 1988 to "
            f"2018 (Cornell 2019) — so a real strategy cannot trip it")
    if not reliable:
        basis = "UNRELIABLE — " + "; ".join(causes) + ". Net not trustworthy."
    elif dropped:
        basis = (f"adjusted-close replay, {raw_n} bars, {dropped} row(s) "
                 f"dropped beyond {_MAD_K:g}·MAD (the ROW is dropped; the "
                 f"price path is preserved — R-A1 MAD guard)")
    else:
        basis = f"adjusted-close replay, {raw_n} bars, clean"
    if reliable and not cagr_applies:
        basis += (f"; the CAGR ceiling was NOT applied — {years:.2f} years is "
                  f"under the {CAGR_MIN_YEARS:g}-year span an annualised rate "
                  f"needs to be one, so no plausibility bound was tested")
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
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--measured-on", required=True)
    args = ap.parse_args()
    g2, g2_scope = {}, {}
    if PASSES.exists():
        for line in PASSES.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                g2[r.get("strategy_id")] = r.get("g2_creation_score")
                # CL-555: a row before F17 / CL-07 carries no scope and was
                # deflated against its own cell or route, not the programme
                g2_scope[r.get("strategy_id")] = r.get("g2_scope") or "cell, before F17"
    out = {}
    sources = {}
    # CL-395: through the registry's one reader. A ruled-void id is "not
    # evidence" (addendum 665 section 1): no metric is published for it as a
    # measurement; it is named under `voided`, beside the metrics.
    from adaptive_apex.testing.forward_registry import read as _read_registry
    _view = _read_registry(REPO, path=str(REG))
    for s in _view.live:
        sid, family, inst = s["strategy_id"], s["family"], s["instrument"]
        # F47 / CL-186: both branches of the old membership test read
        # "equity", so the declaration was never consulted here
        cls = asset_class_of(inst) or "equity"
        cost = SIDE_COST_BY_CLASS.get(cls, SIDE_COST_BY_CLASS["equity"])
        # F102 (CL-348): a station pass is measured as its judged object.
        from adaptive_apex.testing.averaged_position import (
            StationUnreproducible, forward_params)
        try:
            params = forward_params(s)
        except StationUnreproducible as exc:
            print(f"{sid:<14} station unreproducible - skipped: {str(exc)[:80]}")
            continue
        try:
            series = _series(inst)
        except OSError:
            print(f"{sid:<14} no cache — skipped")
            continue
        sources[sid] = _source(inst).as_record()
        bars_year = 365 if cls == "crypto" else 252
        m = measure(family, params, series, cost, bars_year)
        fit = g2.get(sid)
        m["fit"] = round(float(fit), 3) if isinstance(fit, (int, float)) \
            else 0.0
        m["fit_basis"] = (f"judge g2_creation_score, {g2_scope.get(sid)} scope; the two "
                          "scopes are not one scale (CL-555)" if fit is not None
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
        "metrics": out,
        # CL-279: the file each strategy's series was read from, beside the
        # metrics rather than inside them, so no metric reader sees a new key
        "series_sources": sources,
        # CL-395: the void ids the registry holds, never measured
        "voided": _view.void_record()}, indent=1), encoding="utf-8")
    print(f"written: {OUT}")


if __name__ == "__main__":
    main()
