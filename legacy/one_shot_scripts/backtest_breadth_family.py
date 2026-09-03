"""Index-proxy breadth strategies: one runner, one signal shape, several rules.

**WHY ONE RUNNER.** Four library strategies share a shape exactly — compute a
breadth statistic across the market, trade an index proxy on its extreme:

    S024  new 52-week highs surge      conviction 1.00   BUILT HERE
    S162  McClellan oscillator         conviction 0.75   BUILT HERE
    S245  up/down VOLUME ratio         conviction 0.38   needs volume
    S012  TRIN / Arms index            conviction 0.25   needs volume

Writing four scripts would put four copies of the same alignment, lag, cost
and scoring code in the estate, and MAF05's retraction is what four copies of
one rule look like when one of them drifts.

**S012 AND S245 ARE NOT BUILT AND THE REASON IS DATA, NOT EFFORT.** Both need
advancing and declining VOLUME; the point-in-time cache stores
`adjusted_close` only. Naming them here rather than omitting them means the
gap is visible at the site where it bites.

THE INSTRUMENT IS PROVISIONAL AND SAYS SO
==========================================
Neither S024 nor S162 has a ruled instrument cell — both say only *"index
proxy"*. Two things in the record bear on that and neither is a ruling for
these strategies:

  * The standing universe ruling (Hussain): *"any universe where edge is
    tradeable... our only constraint is the Sharia screen."*
  * The 2026-07-31 precedent putting S054 on ISUS *"same vehicle as S023, for
    batch consistency"*.

So ISUS is implemented as the STATED DEFAULT and every run records
`instrument_basis=PROVISIONAL`. Per CLAUDE.md: implement the stated default,
mark it provisional, surface it — do not resolve it and move on. **A ruling
naming a different proxy invalidates these runs and nothing else.**

WHAT IS THE LITERATURE'S AND WHAT IS NOT
=========================================
R1 — BASIS, per rule:

  * **S024** — "new 52-week highs" is the standard measure; the THRESHOLD is
    not standard and is swept, with 10% of the universe pre-registered as the
    candidate because it is the round number the indicator is usually
    discussed at. Constructed, not cited.
  * **S162** — the McClellan Oscillator is defined (Sherman & Marian
    McClellan, 1969): EMA-19 minus EMA-39 of daily advances minus declines,
    on the RATIO-ADJUSTED form. Its conventional oversold line is −100 on the
    ratio-adjusted scale, pre-registered. **The scale depends on the universe
    it is computed over** — the classic figure is NYSE-wide and this is the
    S&P 500 — so the line is swept around the convention rather than trusted.

DETERMINISM
===========
No clock, no randomness. Grids fixed and swept in full.

Usage:
    python scripts/backtest_breadth_family.py S024 --recorded-on 2026-08-25
    python scripts/backtest_breadth_family.py --all --recorded-on 2026-08-25
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import pathlib
import subprocess
import sys
from dataclasses import dataclass

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import scripts.rebuild_breadth_pit as rb  # noqa: E402
from adaptive_apex.research import measurement_runner as mr  # noqa: E402
from adaptive_apex.research import strategy_library as sl  # noqa: E402
from adaptive_apex.research.backtest_costs import price_window  # noqa: E402
from adaptive_apex.research.evidence_collector import sweep  # noqa: E402
from adaptive_apex.research.hansen_spa import (  # noqa: E402
    KC4_BLOCK_LENGTH, KC4_RESAMPLES, KC4_SEED, KC4_SIGNIFICANCE_LEVEL,
    kc4_verdict, spa_test,
)
from adaptive_apex.strategy_testing.kill_criteria import (  # noqa: E402
    KC1_MULTIPLE, evaluate_kill_criteria,
)

ISUS_CSV = REPO_ROOT / "data" / "backtests" / "s023" / "isus_daily_from2010.csv"
WINDOW_START, WINDOW_END = "2011-01-01", "2026-08-21"

INTERIM_PER_SIDE_BPS = 25.0
INTERIM_BASIS = ("ISUS_IBKR@v1 interim, UNMEASURED: one real fill (2026-08-05) "
                 "at GBP 77 notional where a flat GBP 3/side commission "
                 "dominates, so a fixed-bps shape is correct at one notional")

#: **PROVISIONAL, not ruled.** See the module docstring.
INSTRUMENT = "ISUS"
INSTRUMENT_BASIS = (
    "PROVISIONAL — neither strategy has a ruled instrument cell; both say "
    "'index proxy'. ISUS is the stated default on the 2026-07-31 precedent "
    "(S054 put on ISUS 'same vehicle as S023, for batch consistency') under "
    "the standing universe ruling. A ruling naming a different proxy "
    "invalidates this run.")

#: Data these need that the estate does not hold. Named, not omitted.
NOT_BUILT = {
    "S245": "needs advancing/declining VOLUME; the PIT cache stores "
            "adjusted_close only",
    "S012": "TRIN is (advances/declines) / (advancing volume/declining "
            "volume); the PIT cache stores adjusted_close only",
}

_COST_BASIS = None


class InputAbsent(Exception):
    """A required input is missing."""


@dataclass(frozen=True)
class _Row:
    information_anchor: float
    resolved_at: float


def _price_cost(dates) -> None:
    global _COST_BASIS
    _COST_BASIS = price_window(
        instrument_id=INSTRUMENT, venue_id="ibkr",
        account_class="retail_spot", dates=dates, size_usd=10_000.0,
        interim_per_side_bps=INTERIM_PER_SIDE_BPS,
        interim_basis=INTERIM_BASIS)


def _round_trip() -> float:
    if _COST_BASIS is None:
        raise InputAbsent("cost not resolved; call _price_cost(dates) first")
    return _COST_BASIS.round_trip_bps


# ── the signals ──────────────────────────────────────────────────────────────

def new_highs_share(prices, membership, dates, lookback=252):
    """Share of that date's MEMBERS at a new `lookback`-day high.

    Point-in-time on both axes: the members are that date's, and the high is
    over bars at or before it.
    """
    out = {}
    per = {t: sorted(s.items()) for t, s in prices.items()}
    idx = {t: {d: i for i, (d, _) in enumerate(s)} for t, s in per.items()}
    for d in dates:
        hi = n = 0
        for t in membership.members_on(d):
            s, ix = per.get(t), idx.get(t)
            if not s or d not in ix:
                continue
            i = ix[d]
            if i < lookback:
                continue
            window = [p for _, p in s[i - lookback:i + 1]]
            n += 1
            if s[i][1] >= max(window):
                hi += 1
        if n >= 50:
            out[d] = hi / n
    return out


def mcclellan(adv_less_dec, fast=19, slow=39):
    """Ratio-adjusted McClellan Oscillator: EMA19 − EMA39 of (A−D)/(A+D).

    **RATIO-ADJUSTED, not raw.** The raw form scales with the number of issues
    in the universe, so a figure computed on the S&P 500 could not be compared
    with the NYSE-wide convention its threshold comes from. The ratio form is
    what makes the conventional −100 line meaningful at all here, and it is
    still swept.
    """
    def ema(vals, span):
        k, out, cur = 2.0 / (span + 1), [], None
        for v in vals:
            cur = v if cur is None else v * k + cur * (1 - k)
            out.append(cur)
        return out
    dates = sorted(adv_less_dec)
    series = [adv_less_dec[d] * 1000.0 for d in dates]   # conventional scaling
    f, s = ema(series, fast), ema(series, slow)
    return {d: f[i] - s[i] for i, d in enumerate(dates)}


#: rule -> (signal builder, grid, pre-registered candidate, direction)
RULES = {
    "S024": {
        "grid": [(q, h) for q in (0.05, 0.10, 0.15, 0.20)
                 for h in (21, 63, 126)],
        "candidate": (0.10, 63),
        "note": "long while the share of the universe at a 52-week high is "
                "ABOVE the threshold; hold h bars after the last such bar",
    },
    "S162": {
        "grid": [(t, h) for t in (-150.0, -100.0, -50.0)
                 for h in (21, 63, 126)],
        "candidate": (-100.0, 63),
        "note": "long after the ratio-adjusted McClellan closes BELOW the "
                "oversold line; hold h bars",
    },
}


def positions_for(dates, signal, sid, params):
    """bar index -> 0/1, with the signal lagged one bar.

    **The lag is not decoration.** Breadth for date D is computed from D's
    closes and is not knowable until D closes.
    """
    threshold, hold = params
    out, until = {}, -1
    for i, d in enumerate(dates):
        prev = dates[i - 1] if i else None
        fires = False
        if prev is not None and prev in signal:
            v = signal[prev]
            fires = (v >= threshold) if sid == "S024" else (v <= threshold)
        if fires:
            until = max(until, i + hold)
        out[i] = 1 if i <= until else 0
    return out


def returns_for(dates, closes, pos):
    cost, out = _round_trip() / 10_000, []
    for i in range(1, len(dates)):
        held = pos.get(i - 1, 0)
        r = math.log(closes[dates[i]] / closes[dates[i - 1]]) if held else 0.0
        if pos.get(i, 0) != held:
            r -= cost / 2
        out.append(r)
    return out


def return_per_maxdd(rets):
    lvl, curve = 1.0, [1.0]
    for r in rets:
        lvl *= math.exp(r)
        curve.append(lvl)
    peak, dd = curve[0], 0.0
    for v in curve:
        peak = max(peak, v)
        dd = max(dd, (peak - v) / peak if peak else 0.0)
    return ((curve[-1] - 1.0) / dd) if dd > 0 else None


def trades_from(dates, closes, pos, cost_side):
    trades, entry = [], None
    for i in range(len(dates)):
        if pos.get(i) and entry is None:
            entry = i
        elif not pos.get(i) and entry is not None:
            trades.append({"entry_bar_index": entry, "exit_bar_index": i,
                           "entry_fill_price": closes[dates[entry]] * (1 + cost_side),
                           "exit_fill_price": closes[dates[i]] * (1 - cost_side)})
            entry = None
    return trades


def load_isus():
    out = {}
    with ISUS_CSV.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            out[r["date"]] = float(r["adjusted_close"])
    return out


def code_hash():
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"],
                                       cwd=REPO_ROOT, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return "unknown"


def run_one(sid: str, recorded_on: str) -> int:
    if sid in NOT_BUILT:
        print(f"{sid} NOT RUN: {NOT_BUILT[sid]}")
        return 2
    spec = RULES[sid]
    strategy = next(s for s in sl.strategies() if s.strategy_id == sid)

    prices, m = rb.load_prices(), rb.membership()
    isus = load_isus()
    dates = sorted({d for s in prices.values() for d in s})
    dates = [d for d in dates if WINDOW_START <= d <= WINDOW_END and d in isus]

    if sid == "S024":
        signal = new_highs_share(prices, m, dates)
    else:
        ratio = {}
        for d, prev in zip(dates[1:], dates[:-1]):
            a = dd = 0
            for t in m.members_on(d):
                s = prices.get(t)
                if not s:
                    continue
                x, y = s.get(d), s.get(prev)
                if x and y and y > 0:
                    a += x > y
                    dd += x < y
            if a + dd >= 50:
                ratio[d] = (a - dd) / (a + dd)
        signal = mcclellan(ratio)

    dates = [d for d in dates if d in signal or d == dates[0]]
    _price_cost(dates)
    print(f"{sid}  {strategy.spec.split('|')[0].strip()[:60]}")
    print(f"  bars {len(dates)}  {dates[0]} -> {dates[-1]}   "
          f"signal days {len(signal)}")
    print(f"  instrument {INSTRUMENT} — PROVISIONAL, not ruled")
    print(f"  {spec['note']}\n")

    grid = {f"p{i}": p for i, p in enumerate(spec["grid"])}
    evaluated = {k: returns_for(dates, isus,
                                positions_for(dates, signal, sid, p))
                 for k, p in sorted(grid.items())}
    base_key = next(k for k, p in grid.items() if p == spec["candidate"])
    base = evaluated[base_key]

    bh = [math.log(isus[dates[i]] / isus[dates[i - 1]])
          for i in range(1, len(dates))]
    rpm, bh_rpm = return_per_maxdd(base), return_per_maxdd(bh)
    ratio_kc1 = (rpm / bh_rpm) if (rpm and bh_rpm and bh_rpm > 0) else None

    print(f"  {'threshold':>10}{'hold':>6}{'ret/maxDD':>11}")
    for k in sorted(grid, key=lambda x: int(x[1:])):
        t, h = grid[k]
        mark = "  <- candidate" if k == base_key else ""
        print(f"  {t:>10}{h:>6}{_r(return_per_maxdd(evaluated[k])):>11}{mark}")

    print(f"\n  KC1 {_r(rpm)} vs buy-and-hold ISUS {_r(bh_rpm)} = "
          f"{_r(ratio_kc1, 3)}x against the {KC1_MULTIPLE}x floor  "
          f"pass={bool(ratio_kc1 and ratio_kc1 >= KC1_MULTIPLE)}")

    cost_side = _round_trip() / 20_000
    trades = trades_from(dates, isus,
                         positions_for(dates, signal, sid, spec["candidate"]),
                         cost_side)
    kc = evaluate_kill_criteria(candidate=INSTRUMENT,
                                validator_asset=INSTRUMENT, trades=trades,
                                closes=[isus[d] for d in dates])
    print(f"  closed trades {len(trades)}   KC2 {_r(kc.kc2_ratio,3)} "
          f"pass={kc.kc2_pass}   KC3 "
          f"{'pass=' + str(kc.kc3_pass) if kc.kc3_evaluated else 'not evaluated'}")

    pool = {k: v for k, v in evaluated.items() if k != base_key}
    spa = spa_test(candidate=sid, candidate_returns=base, pool_returns=pool,
                   benchmark_returns=bh, block_length=KC4_BLOCK_LENGTH,
                   resamples=KC4_RESAMPLES, seed=KC4_SEED)
    verdict = kc4_verdict(spa, alpha=KC4_SIGNIFICANCE_LEVEL)
    print(f"  KC4 vs buy-and-hold: p_consistent={spa.p_consistent:.4f} "
          f"verdict={verdict}")

    out_dir = REPO_ROOT / "data" / "backtests" / sid.lower()
    out_dir.mkdir(parents=True, exist_ok=True)
    collector = sweep(strategy_id=sid,
                      run_id=f"{sid}-breadth-family-{recorded_on}",
                      configurations=grid,
                      evaluate=lambda p: evaluated[
                          next(k for k, v in grid.items() if v == p)])
    for i, r in enumerate(base):
        collector.observe(index=i, ret=r)
    collector.reserve_holdout([_Row(float(i), float(i + 1))
                               for i in range(len(base))], fraction=0.25)
    out = collector.to_output(
        walk_forward_steps=5, walk_forward_purge=5, walk_forward_embargo=5,
        kill_criteria_result={
            "kc1_ratio":
                f"KC1 {'PASS' if (ratio_kc1 and ratio_kc1 >= KC1_MULTIPLE) else 'FAIL'}: "
                f"return-per-maxDD {_r(rpm)} vs buy-and-hold {INSTRUMENT} "
                f"{_r(bh_rpm)} = {_r(ratio_kc1, 3)}x against the "
                f"{KC1_MULTIPLE}x floor. INSTRUMENT IS PROVISIONAL: "
                f"{INSTRUMENT_BASIS}",
            "kc2_ratio": f"KC2 {'PASS' if kc.kc2_pass else 'FAIL'}: ratio "
                         f"{_r(kc.kc2_ratio,3)} over {len(trades)} trades",
            "kc3_ratio": (f"KC3 {'PASS' if kc.kc3_pass else 'FAIL'}"
                          if kc.kc3_evaluated else "KC3 not evaluated"),
        })
    result, path = mr.run_and_record(
        out, recorded_on=recorded_on, window_start=dates[0],
        window_end=dates[-1], cost_model_version=_COST_BASIS.summary(),
        benchmark_version=f"buy-and-hold {INSTRUMENT}, same window",
        data_snapshot_hash=hashlib.sha256(
            json.dumps(sorted(signal.items())).encode()).hexdigest(),
        code_hash=code_hash())
    print(f"  recorded -> {path}")
    return 0


def _r(v, nd=2):
    return None if v is None else round(v, nd)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("strategy_id", nargs="?")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--recorded-on", required=True)
    args = ap.parse_args()
    targets = sorted(RULES) if args.all else [args.strategy_id]
    for sid in targets:
        print("=" * 72)
        run_one(sid, args.recorded_on)
    for sid, why in sorted(NOT_BUILT.items()):
        print(f"\n{sid} NOT BUILT: {why}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
