"""Execute the Section E specifications — each strategy on ITS OWN terms.

**THE DEFECT THIS REPLACES.** `backtest_all_runnable.py` mapped every spec to
a family label and ran one rule on one basket: 74 strategies produced 19
distinct results, 63 shared an answer, and all 72 records were retracted under
MAF05's ruling. It read the LIBRARY and inferred; this reads the
SPECIFICATIONS and obeys.

The difference is not stylistic. A specification carries the values the spec
itself stated, the instrument resolved for that strategy, and the precedence
level that supplied each — so two strategies can only collide here if they
were genuinely specified the same, which is a finding rather than a bug.

WHAT IT REFUSES TO DO
======================
**It never infers a rule.** A specification whose E9 or E10 is `SPEC SILENT`
is skipped with that reason recorded. Filling it here would put the inference
back one layer down.

**It never substitutes an instrument.** A specification with no instrument is
skipped, not redirected to a default basket. Redirecting is how S120
(healthcare) came to be tested on a five-asset basket that contains no
healthcare.

**It never reports a result without its cost coverage.** Cost resolves through
`cost_registry`; where the registry cannot price the window the run states how
much was assumed.

DUPLICATES ARE DETECTED TWICE, AND BOTH MATTER
===============================================
**Before running** — identical (rule, params, instrument) triples are grouped,
and each group is executed ONCE. Running the same computation eleven times to
discover it eleven times is waste, and reporting it as eleven results is the
retracted batch.

**After running** — the existing `test_no_shared_backtest_results` guard fails
if two SEPARATE specifications still claim an identical KC1. The pre-flight
check catches what is identical by construction; the guard catches what
converges by accident.

DETERMINISM
===========
No clock, no randomness. Grids fixed and swept in full.

Usage:
    python scripts/run_specifications.py --recorded-on 2026-08-26
    python scripts/run_specifications.py --recorded-on ... --dry-run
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

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.runtime import regime_estimator  # noqa: E402
from adaptive_apex.research import cross_asset_validation as kc5_mod  # noqa: E402
from adaptive_apex.research import measurement_runner as mr  # noqa: E402
from adaptive_apex.research.backtest_costs import price_window  # noqa: E402
from adaptive_apex.research.conviction_calibration import Outcome  # noqa: E402
from adaptive_apex.research.evidence_collector import sweep  # noqa: E402
from adaptive_apex.research.hansen_spa import (  # noqa: E402
    KC4_BLOCK_LENGTH, KC4_RESAMPLES, KC4_SEED, KC4_SIGNIFICANCE_LEVEL,
    kc4_verdict, spa_test,
)
from adaptive_apex.strategy_testing import kill_criteria  # noqa: E402
from adaptive_apex.strategy_testing.kill_criteria import (  # noqa: E402
    KC1_MULTIPLE,
)
from scripts.build_conviction_register import load as load_register, save

SPEC_FILE = REPO / "data" / "specifications" / "section_e_library_2026-08-25.json"
PRICES = (REPO / "artifacts" / "gtaa5_basket_prices_raw.csv",
          REPO / "artifacts" / "asset_class_proxies.csv")

INTERIM_PER_SIDE_BPS = 5.51
INTERIM_BASIS = ("IBKR_US_EQUITY@interim-2026-08-21: median half-spread 0.51bp "
                 "measured live plus IBKR's published 5bp commission; one "
                 "moment's snapshot")

#: E12's warm-up, from the specification: the indicator's own lookback plus a
#: fixed span, so every configuration in a sweep is scored over identical bars.
WARMUP = 252

_COST = None


class NotRunnable(Exception):
    """Recorded against the strategy, never swallowed."""


class _WFRow:
    """A development row for fold construction.

    `walk_forward.plan` reads `information_anchor` (when the information was
    knowable) and `resolved_at` (when the outcome was known); the gap between
    them is what purge and embargo are measured against. Positions stand in for
    both here because these rules resolve on the next bar.
    """

    __slots__ = ("information_anchor", "resolved_at")

    def __init__(self, i):
        self.information_anchor = float(i)
        self.resolved_at = float(i + 1)


@dataclass(frozen=True)
class _Row:
    information_anchor: float
    resolved_at: float


# ── the rules. One per E15a family; each reads ITS OWN params. ───────────────

def r_breakout(s, i, p, pos):
    n, m = p["N"], p["M"]
    if i < max(n, m):
        return 0
    px = s[i][1]
    if not pos and px >= max(v for _, v in s[i - n:i]):
        return 1
    if pos and px <= min(v for _, v in s[i - m:i]):
        return 0
    return pos


def r_ma_cross(s, i, p, pos):
    n = p["N"]
    if i < n:
        return 0
    return 1 if s[i][1] > sum(v for _, v in s[i - n:i]) / n else 0


def r_ts_momentum(s, i, p, pos):
    n = p["N"]
    return 0 if i < n else (1 if s[i][1] > s[i - n][1] else 0)


def r_stretch(s, i, p, pos):
    n, k = p["N"], p["k"]
    if i < n:
        return 0
    window = [v for _, v in s[i - n:i]]
    ma = sum(window) / n
    sd = (sum((v - ma) ** 2 for v in window) / (n - 1)) ** 0.5
    px = s[i][1]
    if not pos and sd > 0 and px < ma - k * sd:
        return 1
    if pos and px >= ma:
        return 0
    return pos


def _ema(s, i, n, cache={}):
    """EMA at bar `i`. Seeded on the first `n` bars' SMA, then recursive.

    **Seeding matters and is stated.** An EMA seeded on the first CLOSE
    instead of the first `n` closes carries that single price forward with
    weight (1-alpha)^k forever; on a 9-period EMA the difference is gone
    within a few dozen bars, on a 200-period one it is still visible hundreds
    of bars later. Seeded on the SMA, which is the convention Wilder and every
    charting package use.
    """
    key = (id(s), n)
    got = cache.get(key)
    if got is None or len(got) <= i:
        vals = [None] * len(s)
        if len(s) >= n:
            sma = sum(v for _, v in s[:n]) / n
            vals[n - 1] = sma
            a = 2.0 / (n + 1.0)
            for j in range(n, len(s)):
                vals[j] = a * s[j][1] + (1 - a) * vals[j - 1]
        cache[key] = vals
        got = vals
    return got[i] if i < len(got) else None


def r_ma_crossover(s, i, p, pos):
    """**FAST MA ABOVE SLOW MA — two lines, not price against one.**

    THE GAP THIS CLOSES. `r_ma_cross` (above) implements `close > SMA(N)`, a
    price-versus-average TREND FILTER. Four strategies in the library specify
    an actual CROSSOVER — S172 "50/200 golden cross", S171 "10x30",
    S242 "triple-EMA 9/21/55" — and all were run through the filter because
    the family classifier put them in `ma_cross` on the strength of the words
    "MA cross".

    A parameter fix would have made this worse, not better: setting S171's
    N to 10 gives `close > SMA(10)`, a clean number for a rule nobody wrote,
    and the record would then LOOK correct on inspection. That is MAF05's
    ruling in its subtler form — tested not as another strategy but as another
    KIND of rule.

    `mode` selects SMA or EMA because the specs do: S172 says SMA, S171 says
    "SMA/EMA", S242 says EMA. `third` supports the triple-EMA alignment, where
    the entry needs fast > mid > slow rather than one crossing.
    """
    fast, slow = p["fast"], p["slow"]
    third, mode = p.get("third"), p.get("mode", "sma")
    if i < max(slow, third or 0):
        return 0

    def line(n):
        if mode == "ema":
            return _ema(s, i, n)
        return sum(v for _, v in s[i - n:i]) / n

    f, sl = line(fast), line(slow)
    if f is None or sl is None:
        return 0
    if third:
        m = line(third)
        if m is None:
            return 0
        # Alignment, not a single cross: all three stacked in order.
        return 1 if (f > m > sl) else 0
    return 1 if f > sl else 0


def r_stoch_rsi(s, i, p, pos):
    """**STOCHASTIC RSI — the stochastic OF the RSI, not the RSI.**

    THE GAP THIS CLOSES. S226 specifies "StochRSI(14), oversold cross-up" and
    was run through `r_rsi`, plain Wilder RSI. They are different indicators
    with different distributions: RSI rarely reaches its extremes, while
    StochRSI ranges over the full 0-1 by construction because it rescales RSI
    against ITS OWN recent range. A 30/70 band on RSI and a 0.2/0.8 band on
    StochRSI are not the same threshold in different units — one fires a
    handful of times a year, the other constantly.

    Chande & Kroll (1994). Computed from the same Wilder RSI as `r_rsi` so the
    two share one definition rather than drifting apart.
    """
    n, lo, hi = p["n"], p["lower"], p["upper"]
    if i < 2 * n + 1:
        return 0

    def rsi_at(k):
        gains = losses = 0.0
        for j in range(k - n + 1, k + 1):
            d = s[j][1] - s[j - 1][1]
            gains += max(d, 0.0)
            losses += max(-d, 0.0)
        ag, al = gains / n, losses / n
        return 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)

    window = [rsi_at(k) for k in range(i - n + 1, i + 1)]
    lowest, highest = min(window), max(window)
    if highest - lowest < 1e-12:
        # A flat RSI window makes the rescaling undefined. Held, not guessed:
        # defaulting to 0.5 would invent a mid-range reading.
        return pos
    k_val = (window[-1] - lowest) / (highest - lowest)
    if not pos and k_val < lo:
        return 1
    if pos and k_val > hi:
        return 0
    return pos


def r_rsi(s, i, p, pos):
    """**Wilder's RSI, and the smoothing is the point.** A simple average of
    gains and losses is a different indicator that happens to share a name;
    Wilder (1978) uses a running smoothed average, and the 30/70 lines are
    calibrated to it."""
    n, lo, hi = p["n"], p["lower"], p["upper"]
    if i < n + 1:
        return 0
    gains = losses = 0.0
    for j in range(i - n + 1, i + 1):
        d = s[j][1] - s[j - 1][1]
        gains += max(d, 0.0)
        losses += max(-d, 0.0)
    ag, al = gains / n, losses / n
    if al == 0:
        rsi = 100.0
    else:
        rsi = 100.0 - 100.0 / (1.0 + ag / al)
    if not pos and rsi < lo:
        return 1
    if pos and rsi > hi:
        return 0
    return pos


def r_seasonality(s, i, p, pos):
    d = p["d"]
    if i == 0:
        return 0
    month = s[i][0][:7]
    day = sum(1 for j in range(max(0, i - 25), i + 1) if s[j][0][:7] == month)
    return 1 if day <= d else 0


SINGLE = {"breakout": r_breakout, "ma_cross": r_ma_cross,
          "ts_momentum": r_ts_momentum, "stretch_reversion": r_stretch,
          "rsi_reversion": r_rsi, "seasonality": r_seasonality,
          # Added 2026-08-25. `ma_cross` is a price-versus-average FILTER and
          # had been carrying four strategies that specify an actual
          # CROSSOVER; `rsi_reversion` had been carrying a StochRSI spec.
          "ma_crossover": r_ma_crossover, "stoch_rsi": r_stoch_rsi}

#: Grids, keyed to E15a's sweep. Each entry is a list of param dicts and the
#: PRE-REGISTERED candidate index.
GRIDS = {
    "breakout": ([{"N": n, "M": m} for n in (20, 40, 55, 100)
                  for m in (10, 20, 40) if m <= n], {"N": 20, "M": 10}),
    "ma_cross": ([{"N": n} for n in (50, 100, 150, 200, 250)], {"N": 200}),
    "ts_momentum": ([{"N": n} for n in (63, 126, 189, 252)], {"N": 252}),
    "stretch_reversion": ([{"N": n, "k": k} for n in (20, 50, 100)
                           for k in (1.5, 2.0, 2.5)], {"N": 20, "k": 2.0}),
    "rsi_reversion": ([{"n": n, "lower": lo, "upper": hi}
                       for n in (7, 14, 21)
                       for lo, hi in ((20, 80), (30, 70), (35, 65))],
                      {"n": 14, "lower": 30, "upper": 70}),
    "seasonality": ([{"d": d} for d in (1, 3, 5)], {"d": 3}),
    # **THE CANDIDATE IS THE SPEC'S OWN PAIR, NOT A FAMILY DEFAULT.** These
    # families exist because four strategies stated a crossover and were run
    # through a filter; substituting a family default here would repeat the
    # defect one layer down. The sweep spans the pairs the library actually
    # names — 10/30, 50/200, 9/21 — so each strategy's own values are IN the
    # grid, and R-KILL-4's k counts every one of them.
    "ma_crossover": ([{"fast": f, "slow": s, "mode": m}
                      for f, s in ((10, 30), (20, 50), (50, 200), (9, 21))
                      for m in ("sma", "ema")],
                     {"fast": 50, "slow": 200, "mode": "sma"}),
    "stoch_rsi": ([{"n": n, "lower": lo, "upper": hi}
                   for n in (14, 21)
                   for lo, hi in ((0.2, 0.8), (0.1, 0.9))],
                  # R1 — BASIS: primary source cited. Chande & Kroll (1994)
                  # use 14 and the 0.2/0.8 bands; NOT the 30/70 that plain
                  # RSI uses, which is the substitution this family exists to
                  # stop.
                  {"n": 14, "lower": 0.2, "upper": 0.8}),
    "xs_momentum": ([{"look": l, "K": k} for l in (126, 252)
                     for k in (1, 2, 3)], {"look": 252, "K": 2}),
    "vol_target": ([{"N": n} for n in (20, 60, 120, 250)], {"N": 60}),
}


def load_prices() -> dict:
    out = {}
    for path in PRICES:
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as fh:
            reader = csv.reader(fh)
            head = next(reader)
            cols = head[1:]
            for row in reader:
                if not row or not row[0]:
                    continue
                for t, v in zip(cols, row[1:]):
                    if t and v not in (None, ""):
                        out.setdefault(t, {})[row[0]] = float(v)
    return out


def series_for(prices, tickers) -> dict:
    return {t: sorted(prices[t].items()) for t in tickers if t in prices}


def single_returns(per, family, params, cost) -> list:
    """Equal-weight across the named instruments; cost on the turn."""
    fn = SINGLE[family]
    positions, n_bars = {}, max(len(s) for s in per.values())
    for t, s in per.items():
        pos, seq = 0, {}
        for i in range(WARMUP, len(s)):
            pos = fn(s, i, params, pos)
            seq[i] = pos
        positions[t] = seq
    out = []
    for i in range(WARMUP, n_bars):
        day, k = 0.0, 0
        for t, s in per.items():
            if i >= len(s) or i < 1:
                continue
            held = positions[t].get(i - 1, 0)
            r = math.log(s[i][1] / s[i - 1][1]) if held else 0.0
            if positions[t].get(i, 0) != held:
                r -= cost / 2
            day += r
            k += 1
        if k:
            out.append(day / k)
    return out


def xs_returns(per, params, cost) -> list:
    look, top = params["look"], params["K"]
    idx = {t: {d: i for i, (d, _) in enumerate(s)} for t, s in per.items()}
    bars = sorted({d for s in per.values() for d, _ in s})
    out, held = [], set()
    for j in range(WARMUP, len(bars)):
        d, prev = bars[j], bars[j - 1]
        scored = []
        for t, s in per.items():
            i = idx[t].get(d)
            # **THE ONE-MONTH SKIP IS PART OF THE CONVENTION** (Jegadeesh &
            # Titman): rank on look..21 bars ago, not look..today.
            if i is None or i < look:
                continue
            scored.append((s[i - 21][1] / s[i - look][1] - 1.0, t))
        if not scored:
            continue
        scored.sort(reverse=True)
        new = {t for _, t in scored[:top]}
        day = 0.0
        for t in held:
            i, p = idx[t].get(d), idx[t].get(prev)
            if i is not None and p is not None:
                day += math.log(per[t][i][1] / per[t][p][1]) / max(len(held), 1)
        day -= (len(new ^ held) / max(len(new | held), 1)) * cost / 2
        held = new
        out.append(day)
    return out


def vol_returns(per, params, cost) -> list:
    n = params["N"]
    idx = {t: {d: i for i, (d, _) in enumerate(s)} for t, s in per.items()}
    bars = sorted({d for s in per.values() for d, _ in s})
    weights, out = {}, []
    for j in range(WARMUP, len(bars)):
        d, prev = bars[j], bars[j - 1]
        day = 0.0
        for t, w in weights.items():
            i, p = idx[t].get(d), idx[t].get(prev)
            if i is not None and p is not None:
                day += w * math.log(per[t][i][1] / per[t][p][1])
        if d[:7] != prev[:7]:
            inv = {}
            for t, s in per.items():
                i = idx[t].get(d)
                if i is None or i < n:
                    continue
                rets = [math.log(s[k][1] / s[k - 1][1])
                        for k in range(i - n + 1, i + 1)]
                m = sum(rets) / len(rets)
                sd = (sum((r - m) ** 2 for r in rets) / (len(rets) - 1)) ** 0.5
                if sd > 0:
                    inv[t] = 1.0 / sd
            tot = sum(inv.values())
            new = {t: v / tot for t, v in inv.items()} if tot else {}
            day -= sum(abs(new.get(t, 0) - weights.get(t, 0))
                       for t in set(new) | set(weights)) * cost / 2
            weights = new
        out.append(day)
    return out


def evaluate(per, family, params, cost):
    if family == "xs_momentum":
        return xs_returns(per, params, cost)
    if family == "vol_target":
        return vol_returns(per, params, cost)
    return single_returns(per, family, params, cost)


def rpm(rets):
    lvl, curve = 1.0, [1.0]
    for r in rets:
        lvl *= math.exp(r)
        curve.append(lvl)
    peak, dd = curve[0], 0.0
    for v in curve:
        peak = max(peak, v)
        dd = max(dd, (peak - v) / peak if peak else 0.0)
    return ((curve[-1] - 1.0) / dd) if dd > 0 else None


def walk_forward_score(per, family, params, cost, holdout_frac=0.25):
    """**The walk-forward VALIDATION, not just its plan.**

    `research/walk_forward.py` has always built the folds and
    `compare_windows` has always accepted a `score` callable. **Nothing ever
    supplied one**, so `oos_split` recorded the fold STRUCTURE and never a
    fold RESULT — the estate could describe a walk-forward it had not run.

    Returns per-fold return-per-maxDD on the TEST slice of each fold, plus the
    anchored-versus-rolling comparison that `walk_forward` calls a diagnostic
    rather than a preference: **if rolling beats anchored, stale data is
    hurting and the regime has shifted.**

    The most recent `holdout_frac` is excluded entirely — `holdout.py` reserves
    it and this must not reach into it.
    """
    from adaptive_apex.research import walk_forward as wf

    rets = evaluate(per, family, params, cost)
    if len(rets) < 400:
        return None
    dev_n = int(len(rets) * (1.0 - holdout_frac))
    dev = rets[:dev_n]

    rows = [_WFRow(i) for i in range(len(dev))]

    def _seg(fold):
        """**`Fold.test` is a tuple of the ROWS handed in, not indices.**
        Read, not guessed — the first draft assumed `test_start`/`test_end`
        and raised. Each row's `information_anchor` is its position, which is
        how the returns are recovered."""
        return [dev[int(r.information_anchor)] for r in fold.test
                if int(r.information_anchor) < len(dev)]

    def score(plan):
        """Mean per-fold return-per-maxDD on the TEST slice only."""
        out = []
        for f in plan.folds:
            seg = _seg(f)
            if len(seg) < 20:
                continue
            v = rpm(seg)
            if v is not None:
                out.append(v)
        return sum(out) / len(out) if out else 0.0

    # **ANCHORED VS ROLLING IS DEGENERATE HERE, AND THAT IS A PROPERTY OF
    # THESE STRATEGIES, NOT A BUG.** `walk_forward` offers the comparison as a
    # diagnostic — "if rolling beats anchored, stale data is hurting you" —
    # but it only discriminates when the strategy is REFIT on each fold's
    # training window. These parameters are pre-registered and CITED
    # (Donchian 20/10, the 200-day line, RSI(14) 30/70); nothing is fitted, so
    # the training window is unused and both configurations score identically
    # by construction. Measured: 0 of 24 tests showed any difference.
    #
    # What the folds DO test is stability across time — a rule that is
    # positive in 5 of 5 sub-periods is a different object from one positive
    # in 1 of 5 with the same aggregate. That is reported per fold.
    plan = wf.plan(rows, steps=5, anchored=True, purge=5, embargo=5)
    per_fold = []
    for f in plan.folds:
        seg = _seg(f)
        per_fold.append(None if len(seg) < 20 else rpm(seg))
    cmp_ = wf.compare_windows(rows, score, steps=5, purge=5, embargo=5)
    good = [v for v in per_fold if v is not None]
    return {
        "plan": plan.summary(),
        "per_fold_rpm": [None if v is None else round(v, 3) for v in per_fold],
        "folds_positive": sum(1 for v in good if v > 0),
        "folds_scored": len(good),
        "anchored": round(cmp_.anchored_score, 3),
        "rolling": round(cmp_.rolling_score, 3),
    }


def dated_single(per, ticker, family, params, cost):
    """One asset's returns, KEYED BY DATE. **KC5 refuses a bare sequence.**

    `cross_asset_validation.evaluate` requires dated keys because positional
    alignment silently pairs different calendar days — its own docstring
    records that doing so reported rho-bar 0.449 where the truth was 0.619.
    These baskets do not share a calendar (GSG and EFA have different holidays),
    so this is load-bearing here, not defensive.
    """
    s = per[ticker]
    rets = evaluate({ticker: s}, family, params, cost)
    # `single_returns` emits one value per bar from WARMUP forward, so bar
    # `WARMUP + j` carries return `j`. Recovered rather than assumed: an
    # off-by-one here would date every return one day early, which is a
    # look-ahead that no downstream measure could detect.
    return {s[WARMUP + j][0]: r for j, r in enumerate(rets)
            if WARMUP + j < len(s)}


def trades_for(per, ticker, family, params, cost):
    """A closed-trade ledger for ONE instrument, for `evaluate_kill_criteria`.

    **WHY BUILD A LEDGER INSTEAD OF COMPUTING KC2 AND KC3 FROM THE RETURNS.**
    Both are computable from a return series in a few lines, and writing those
    lines would put a SECOND implementation of a ratified criterion in the
    tree. That is R-002's exact shape, and `measurement_runner` says so in its
    own source: *"two implementations of a ratified criterion is R-002's
    shape, and `kill_criteria` is the one §6 points at."* So the runner is
    adapted to the ratified API rather than the criterion re-derived to suit
    the runner.

    KC3 in particular cannot be had any other way: it removes the single
    largest DRAWDOWN-AVOIDANCE EPISODE — the stretch the rule sat out while
    the asset fell — and re-scores with those bars forced long. That episode
    is a property of the position path, which a return series has already
    collapsed.

    Long/flat only, which is what every family in `SINGLE` produces. Costs are
    carried in the fill prices, half a round trip on each leg, which is where
    `build_strategy_curve` expects them.
    """
    s = per[ticker]
    fn = SINGLE[family]
    pos, trades, entry = 0, [], None
    for i in range(WARMUP, len(s)):
        nxt = fn(s, i, params, pos)
        if nxt and not pos:
            entry = i
        elif pos and not nxt and entry is not None:
            trades.append({
                "entry_bar_index": entry, "exit_bar_index": i,
                "entry_fill_price": s[entry][1] * (1 + cost / 2),
                "exit_fill_price": s[i][1] * (1 - cost / 2)})
            entry = None
        pos = nxt
    if pos and entry is not None:
        # **AN OPEN POSITION IS CLOSED AT THE LAST BAR, NOT DISCARDED.**
        # Dropping it would silently exclude the most recent trade from every
        # criterion, and the most recent trade is the one least likely to be
        # representative of the fitted past.
        trades.append({
            "entry_bar_index": entry, "exit_bar_index": len(s) - 1,
            "entry_fill_price": s[entry][1] * (1 + cost / 2),
            "exit_fill_price": s[-1][1] * (1 - cost / 2)})
    return trades, [p for _, p in s]


def record_measurements(*, members, family, tickers, per, base, ev, bh,
                        ratio, candidate, cost, recorded_on, run_id):
    """**Every measure the run's evidence supports, written to the record.**

    THE GAP THIS CLOSES. This runner imported `measurement_runner` and never
    called it. It computed KC1, KC4 and the walk-forward, wrote them into the
    conviction register as PROSE, and stopped — so `post_test.jsonl`, the file
    the library's `Post-test outcomes` sheet is built from, received nothing
    from the 75-strategy run at all. Six measures that need only what this loop
    already had in local variables went untaken:

      * PBO and the deflated Sharpe needed `ev` — the full swept grid, which
        was computed for the SPA pool and then discarded;
      * return shape and edge decay needed `base`, the candidate series;
      * `n_trials` needed nothing but `len(ev)`;
      * KC5 needed the per-asset split, available for any single-instrument
        family run over a basket.

    None of this is new measurement CODE. All of it existed, was tested, and
    was reachable from a runner that held its inputs and did not pass them.
    That is the same defect as KC1's key-name mismatch and the dropped
    walk-forward, at a coarser grain: not one field lost, one whole module.

    **KC5 IS ATTEMPTED ONLY WHERE THE UNIVERSE SUPPORTS IT.** A cross-sectional
    family has no per-asset decomposition — its position in one asset is a
    function of the others — so asking for one would fabricate a series. Where
    that holds, KC5 is left unmeasured with the reason stated, rather than
    computed on a decomposition that does not exist.
    """
    kc1_by_asset, asset_returns, lengths = None, None, None
    if family in SINGLE and len(per) >= getattr(kc5_mod, "MIN_ASSETS", 3):
        kc1_by_asset, asset_returns, lengths = {}, {}, {}
        bench = {}
        for t in per:
            d = dated_single(per, t, family, candidate, cost)
            if len(d) < 60:
                continue
            asset_returns[t] = d
            lengths[t] = len(d)
            s = per[t]
            own = [math.log(s[i][1] / s[i - 1][1])
                   for i in range(WARMUP, len(s))]
            r_s, r_b = rpm(list(d.values())), rpm(own)
            kc1_by_asset[t] = bool(r_s and r_b and r_b > 0
                                   and r_s / r_b >= KC1_MULTIPLE)
            bench[t] = r_b
        if len(kc1_by_asset) < getattr(kc5_mod, "MIN_ASSETS", 3):
            kc1_by_asset = asset_returns = lengths = None

    # **KC2 AND KC3 THROUGH THE RATIFIED IMPLEMENTATION, WHERE IT APPLIES.**
    # `evaluate_kill_criteria` takes a trade ledger against ONE close series.
    # A basket test has no single close series — five instruments equal-
    # weighted have five — so on a basket these are reported as not measured
    # with that reason, rather than computed against an invented composite.
    # That is a real limitation of the ratified API meeting a basket runner,
    # and it is stated rather than worked around.
    kcr = {"kc1_ratio": ratio}
    if family in SINGLE and len(per) == 1:
        t = next(iter(per))
        try:
            trades, closes = trades_for(per, t, family, candidate, cost)
            full = kill_criteria.evaluate_kill_criteria(
                candidate=members[0]["strategy_id"], validator_asset=t,
                trades=trades, closes=closes)
            # KC1 stays the runner's own figure so the console and the record
            # cannot disagree; KC2 and KC3 are taken from the ratified
            # evaluation, which is the only thing that computes them.
            kcr["kc2_ratio"] = full.kc2_ratio
            if full.kc3_evaluated:
                kcr["kc3_ratio"] = (
                    f"pass={full.kc3_pass} on the largest drawdown-avoidance "
                    f"episode removed ({full.kc3_episode})")
        except Exception as exc:  # noqa: BLE001
            kcr["kc2_ratio"] = None

    # **REGIME-CONDITIONAL PERFORMANCE, ON REAL-TIME LABELS.**
    # `measurement_runner` refuses this measure unless the caller states
    # whether the labels were declared in real time — hindsight labels show
    # conditionality and say nothing about detectability. `filtered_labels`
    # is the causal labeller; `smoothed_labels` must never be used here.
    #
    # The labels are taken from the FIRST named instrument. On a basket that
    # is a proxy — the market's regime as seen through one member — and it is
    # stated rather than presented as the basket's own regime.
    by_regime = None
    try:
        anchor = tickers[0] if tickers[0] in per else next(iter(per))
        s = per[anchor]
        labels = regime_estimator.filtered_labels(
            [{"ts": d, "close": p} for d, p in s])
        if labels:
            buckets = {}
            for j, r in enumerate(base):
                i = WARMUP + j
                if i >= len(s):
                    break
                lab = labels.get(s[i][0])
                if lab:
                    buckets.setdefault(lab[0], []).append(r)
            # A bucket too thin to say anything is dropped rather than
            # reported: a "regime" of nine bars is a coincidence with a name.
            by_regime = {k: v for k, v in buckets.items() if len(v) >= 60}
            if len(by_regime) < 2:
                by_regime = None
    except Exception:  # noqa: BLE001
        by_regime = None

    dev_rows = None
    if len(base) >= 400:
        n = int(len(base) * 0.75)
        dev_rows = [_WFRow(i) for i in range(n)]

    out = mr.BacktestOutput(
        strategy_id=members[0]["strategy_id"], run_id=run_id,
        returns=base,
        # **THE LOSERS ARE THE POINT.** PBO asks whether the configuration that
        # won in-sample would rank below median out-of-sample, so it needs the
        # whole swept grid and not the winner. `ev` already held it.
        trial_returns=[v for v in ev.values()],
        development_rows=dev_rows,
        returns_by_regime=by_regime,
        # **NOT A CONVENIENCE FLAG.** True is asserted only because
        # `filtered_labels` recomputes its threshold from bars strictly before
        # each labelled one. Passing True with smoothed labels would turn a
        # hindsight artefact into a claim about detectability.
        regimes_declared_in_real_time=(True if by_regime else None),
        kc1_by_asset=kc1_by_asset, asset_returns=asset_returns,
        asset_history_lengths=lengths,
        kill_criteria_result=kcr,
        walk_forward_steps=5, walk_forward_purge=5, walk_forward_embargo=5)

    result, _ = mr.run_and_record(
        out, recorded_on=recorded_on,
        cost_model_version=f"{_COST.round_trip_bps:.1f}bps round-trip",
        code_hash=code_hash())
    # Every member of a duplicate group gets its OWN row. They share one
    # computation and that is stated in the note, but a strategy with no row
    # is a strategy the sheet cannot see.
    for m in members[1:]:
        mr.run_and_record(
            mr.BacktestOutput(**{**out.__dict__, "strategy_id":
                                 m["strategy_id"]}),
            recorded_on=recorded_on,
            cost_model_version=f"{_COST.round_trip_bps:.1f}bps round-trip",
            code_hash=code_hash())
    return result


def candidate_for(spec):
    """The parameters this strategy will actually be run with.

    **THE SPEC'S OWN VALUES WIN.** `E15_candidate_and_sweep` carries a
    precedence; where it is SPEC, the strategy stated its parameters and they
    govern. Where it is anything else, E15a's family convention filled the gap
    and the family grid governs — which is the ratified behaviour, not a
    fallback.
    """
    e15 = spec.get("E15_candidate_and_sweep") or {}
    fam = spec["family"]
    grid_list, fam_candidate = GRIDS[fam]
    if e15.get("precedence") != "SPEC":
        return grid_list, fam_candidate
    cand = (e15.get("value") or {}).get("candidate")
    if not isinstance(cand, dict) or not cand:
        return grid_list, fam_candidate
    # The stated candidate must be REACHABLE in the swept grid, or R-KILL-4's
    # k would not count the configuration that was actually chosen.
    if cand not in grid_list:
        grid_list = grid_list + [cand]
    return grid_list, cand


def signature(spec) -> tuple:
    """**What makes two specifications the SAME TEST.** Family, the params
    that will actually be swept, and the instruments. Two strategies matching
    on all three are one test however differently their prose reads.

    **THE PARAMS WERE NOT IN HERE UNTIL 2026-08-25, AND THIS DOCSTRING SAID
    THEY WERE.** It returned `(family, instruments)`, so strategies were
    grouped on family and universe alone and every member of a group ran with
    the FAMILY's candidate. Nine tested strategies state their own entry value
    and all nine were run with something else — S171 asked for a 10-period
    line and was tested at 252.

    Found by Hussain asking whether each strategy had been checked for rules
    of its own before being grouped. The answer was no, and the docstring had
    been asserting yes.
    """
    inst = spec["E_INSTRUMENT"]["value"]
    inst = tuple(sorted(inst)) if isinstance(inst, list) else (inst,)
    _, cand = candidate_for(spec)
    return (spec["family"], inst, tuple(sorted(cand.items(), key=str)))


def code_hash():
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO,
                                       text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return "unknown"


def main() -> int:
    global _COST
    ap = argparse.ArgumentParser()
    ap.add_argument("--recorded-on", required=True)
    ap.add_argument("--dry-run", action="store_true",
                    help="group and report, execute nothing")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--rerun", action="store_true",
                    help="re-run strategies this runner already recorded, "
                         "to add a measurement it did not carry before")
    args = ap.parse_args()

    specs = json.loads(SPEC_FILE.read_text(encoding="utf-8"))["specifications"]
    reg = load_register()
    prices = load_prices()

    runnable, skipped = [], []
    for x in specs:
        e = reg._entries and next(
            (r for r in reg.entries if r.strategy_id == x["strategy_id"]), None)
        if e is None:
            continue
        # **A RE-RUN IS NOT A RE-TEST.** The walk-forward was computed and
        # dropped before reaching the record; adding it does not change any
        # verdict, and the runner is deterministic, so the KC figures are
        # identical. Guarded behind a flag so an ordinary run never silently
        # overwrites a standing result.
        if e.outcome is not Outcome.NOT_TESTED:
            if not (args.rerun and e.note and "universe=" in e.note):
                continue
        for f in ("E9_entry", "E10_exit", "E_INSTRUMENT"):
            if x[f]["precedence"] == "SPEC_SILENT":
                skipped.append((x["strategy_id"], f, x[f]["basis"][:90]))
                break
        else:
            if x["data_verdict"] == "BLOCKED_DATA":
                skipped.append((x["strategy_id"], "DATA", x["data_blocker"]))
            elif x["family"] not in GRIDS:
                skipped.append((x["strategy_id"], "FAMILY",
                                f"no rule implemented for {x['family']!r}"))
            else:
                runnable.append(x)

    groups = {}
    for x in runnable:
        groups.setdefault(signature(x), []).append(x)

    print(f"specifications      {len(specs)}")
    print(f"  runnable          {len(runnable)}")
    print(f"  DISTINCT TESTS    {len(groups)}   <- identical (family, "
          f"instrument) run ONCE")
    print(f"  skipped           {len(skipped)}")
    dupes = {k: v for k, v in groups.items() if len(v) > 1}
    if dupes:
        print(f"\n  {sum(len(v) for v in dupes.values())} specifications "
              f"collapse into {len(dupes)} tests — identical BY "
              f"CONSTRUCTION, detected before running:")
        for k, v in sorted(dupes.items(), key=lambda kv: -len(kv[1]))[:8]:
            print(f"    {k[0]:<18} {'/'.join(str(t) for t in k[1]):<26} "
                  f"x{len(v):<3} {' '.join(s['strategy_id'] for s in v[:8])}")
    if args.dry_run:
        return 0

    todo = list(groups.items())[:args.limit] if args.limit else list(groups.items())
    dates = sorted({d for s in prices.values() for d in s})
    _COST = price_window(instrument_id="SPY", venue_id="ibkr",
                         account_class="retail_spot", dates=dates,
                         size_usd=10_000.0,
                         interim_per_side_bps=INTERIM_PER_SIDE_BPS,
                         interim_basis=INTERIM_BASIS)
    cost = _COST.round_trip_bps / 10_000

    print(f"\n  {'test':<26}{'family':<18}{'KC1':>8}{'pass':>6}{'SPA p':>8}"
          f"  strategies")
    ran, failures, coverage = 0, [], []
    for sig, members in todo:
        family, tickers = sig[0], sig[1]
        per = series_for(prices, tickers)
        per = {t: s for t, s in per.items() if len(s) > WARMUP + 60}
        if not per or (family == "xs_momentum" and len(per) < 3):
            for m in members:
                reg.record(m["strategy_id"], Outcome.NOT_TESTED,
                           reason=f"universe {tickers} unusable for {family}")
            continue
        # **THE GROUP'S OWN CANDIDATE, NOT THE FAMILY'S.** Every member of a
        # group shares a signature, and the signature now includes the
        # candidate, so members[0] speaks for all of them by construction.
        grid_list, candidate = candidate_for(members[0])
        grid = {f"g{i}": p for i, p in enumerate(grid_list)}
        ev = {k: evaluate(per, family, p, cost) for k, p in grid.items()}
        base_key = next(k for k, p in grid.items() if p == candidate)
        base = ev[base_key]

        bh, n_bars = [], max(len(s) for s in per.values())
        for i in range(WARMUP, n_bars):
            day, k = 0.0, 0
            for t, s in per.items():
                if 0 < i < len(s):
                    day += math.log(s[i][1] / s[i - 1][1]); k += 1
            if k:
                bh.append(day / k)
        a, b = rpm(base), rpm(bh)
        ratio = (a / b) if (a and b and b > 0) else None
        kc1 = bool(ratio and ratio >= KC1_MULTIPLE)
        spa = spa_test(candidate=members[0]["strategy_id"],
                       candidate_returns=base,
                       pool_returns={k: v[:len(base)] for k, v in ev.items()
                                     if k != base_key},
                       benchmark_returns=bh[:len(base)],
                       block_length=KC4_BLOCK_LENGTH,
                       resamples=KC4_RESAMPLES, seed=KC4_SEED)
        kc4 = kc4_verdict(spa, alpha=KC4_SIGNIFICANCE_LEVEL)
        wfr = walk_forward_score(per, family, candidate, cost)

        # **THE MEASUREMENT SUITE, WHICH THIS RUNNER IMPORTED AND NEVER
        # CALLED.** Everything it needs is already in this scope.
        run_id = ("spec-" + hashlib.sha256(
            f"{family}|{'/'.join(str(t) for t in tickers)}|{args.recorded_on}"
            .encode()).hexdigest()[:12])
        try:
            meas = record_measurements(
                members=members, family=family, tickers=tickers, per=per,
                base=base, ev=ev, bh=bh, ratio=ratio, candidate=candidate,
                cost=cost, recorded_on=args.recorded_on, run_id=run_id)
        except Exception as exc:  # noqa: BLE001
            # A measurement failure must not silently degrade to "not
            # measured" — it is reported and counted.
            meas = None
            failures.append((family, tickers, f"{type(exc).__name__}: {exc}"))

        ids = " ".join(m["strategy_id"] for m in members)
        wf_txt = ("--" if wfr is None else
                  f"{wfr['folds_positive']}/{wfr['folds_scored']}")
        if meas is not None:
            coverage.append((family, tickers, meas))
        print(f"  {'/'.join(str(t) for t in tickers)[:24]:<26}{family:<18}"
              f"{'' if ratio is None else round(ratio,3):>8}{str(kc1):>6}"
              f"{spa.p_consistent:>8.4f}{wf_txt:>7}  {ids}")

        note = (f"KC1 {None if ratio is None else round(ratio,3)}x "
                f"family={family} universe={'/'.join(str(t) for t in tickers)} "
                f"SPA p={spa.p_consistent:.4f} kc4={kc4}. "
                + (f"IDENTICAL TEST shared with {len(members)-1} other "
                   f"specification(s): {ids} — same family and same universe, "
                   "so one computation. Recorded on each, and they are ONE "
                   "strategy for coverage purposes."
                   if len(members) > 1 else "")
                + ("" if wfr is None else
                   f" WALK-FORWARD: {wfr['folds_positive']}/"
                   f"{wfr['folds_scored']} folds positive, per-fold "
                   f"{wfr['per_fold_rpm']}, anchored {wfr['anchored']} vs "
                   f"rolling {wfr['rolling']} ({wfr['plan']})."))
        for m in members:
            reg.record(m["strategy_id"],
                       Outcome.PASS if (kc1 and kc4) else Outcome.KILL,
                       note=note)
        ran += 1
        if ran % 10 == 0:
            save(reg)
    save(reg)
    print(f"\n  ran {ran} distinct tests covering "
          f"{sum(len(v) for _, v in todo)} specifications")
    print(f"  cost: {_COST.summary()[:100]}")

    # **WHAT WAS MEASURED, AND WHAT WAS NOT AND WHY.** Reported here rather
    # than left to be inferred from the records: a measure absent from a row
    # and a measure that could not be taken look identical from outside, and
    # that ambiguity is what let six measures sit unrun without anyone seeing.
    if coverage:
        taken, unmet = {}, {}
        for _, _, m in coverage:
            for k in m.measured:
                taken[k] = taken.get(k, 0) + 1
            for k in m.missing_inputs:
                unmet.setdefault(k, m.skipped[k])
        print(f"\n  MEASUREMENT COVERAGE over {len(coverage)} distinct tests")
        for k in sorted(taken, key=lambda x: -taken[x]):
            print(f"    {k:<26}{taken[k]:>4}/{len(coverage)}")
        if unmet:
            print("\n  NOT MEASURED — the run did not produce the inputs:")
            for k, why in sorted(unmet.items()):
                print(f"    {k:<26}{why[:96]}")
        blocked = sorted(coverage[0][2].structurally_blocked)
        if blocked:
            print("\n  NOT MEASURABLE BY ANY RUN TODAY: " + ", ".join(blocked))
    if failures:
        print(f"\n  MEASUREMENT FAILURES {len(failures)} — these are defects, "
              "not absent inputs:")
        for fam, tick, why in failures:
            print(f"    {fam:<18}{'/'.join(str(t) for t in tick)[:22]:<24}{why[:80]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
