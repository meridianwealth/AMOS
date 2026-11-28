"""Run every strategy whose spec names a computable trigger. One pass.

**SCOPE.** `classify_testability.py` splits the 234 untested three ways:
82 RUNNABLE, 78 BLOCKED_DATA, 74 NOT_SPECIFIED. This runs the 82, in
conviction order, and records each outcome to the register.

**THE UNIVERSE IS PROVISIONAL FOR ALL OF THEM AND EVERY RECORD SAYS SO.** None
of the 82 carries a ruled instrument cell. Two things in the record bear on
that and neither is a ruling for these strategies:

  * the standing universe ruling (Hussain): *"any universe where edge is
    tradeable... our only constraint is the Sharia screen"*;
  * the 2026-07-31 ruling adopting SPY/EFA/IEF/GSG/VNQ as S096's basket, which
    S076 was then also tested against.

So the ruled GTAA5 basket is the STATED DEFAULT for multi-asset rules and ISUS
for index-proxy rules, `instrument_basis=PROVISIONAL` is recorded on every
run, and **a ruling naming a different universe invalidates that run and no
other.** Per CLAUDE.md: implement the stated default, mark it provisional,
surface it.

**THE MECHANISM IS TAKEN FROM THE SPEC, NEVER INFERRED.** A strategy reaches
this runner only if `classify_testability` found a named trigger. Where a spec
names several, the FIRST in `FAMILY_ORDER` wins — a fixed precedence, so two
runs of one library give one mapping. MAF05 is why: its mechanism was
inferred, it ran as a copy of S096, and produced byte-identical results for
two different strategies.

**EVERY FAMILY'S CANDIDATE IS PRE-REGISTERED**, fixed here before any sweep,
on the classic parameterisation of that rule rather than the grid's middle
element. S024 and S162 showed this costs something: neither pre-registered
candidate was its grid's best, and choosing after the sweep would have roughly
doubled both reported KC1s.

DETERMINISM
===========
No clock, no randomness. Grids fixed and swept in full.

Usage:
    python scripts/backtest_all_runnable.py --recorded-on 2026-08-25
    python scripts/backtest_all_runnable.py --recorded-on ... --limit 5
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import pathlib
import subprocess
import sys
from dataclasses import dataclass

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.research import measurement_runner as mr  # noqa: E402
from adaptive_apex.research import strategy_library as sl  # noqa: E402
from adaptive_apex.research.backtest_costs import price_window  # noqa: E402
from adaptive_apex.research.conviction_calibration import Outcome  # noqa: E402
from adaptive_apex.research.evidence_collector import sweep  # noqa: E402
from adaptive_apex.research.hansen_spa import (  # noqa: E402
    KC4_BLOCK_LENGTH, KC4_RESAMPLES, KC4_SEED, KC4_SIGNIFICANCE_LEVEL,
    kc4_verdict, spa_test,
)
from adaptive_apex.strategy_testing.kill_criteria import (  # noqa: E402
    KC1_MULTIPLE, evaluate_kill_criteria,
)
from scripts.build_conviction_register import load as load_register, save
from scripts.classify_testability import classify
from adaptive_apex.research.stepping_view import StepView as _StepView  # F199 / CL-851 (a)  # noqa: E402

BASKET_CSV = REPO_ROOT / "artifacts" / "gtaa5_basket_prices_raw.csv"
PROXY_CSV = REPO_ROOT / "artifacts" / "asset_class_proxies.csv"
BASKET = ("SPY", "EFA", "IEF", "GSG", "VNQ")

INTERIM_PER_SIDE_BPS = 5.51
INTERIM_BASIS = ("IBKR_US_EQUITY@interim-2026-08-21: median half-spread 0.51bp "
                 "measured live across this basket plus IBKR's published 5bp "
                 "commission; ONE MOMENT's snapshot")

UNIVERSE_BASIS = (
    "PROVISIONAL — this strategy has no ruled instrument cell. The GTAA5 "
    "basket (SPY/EFA/IEF/GSG/VNQ) is the stated default, adopted by ruling "
    "2026-07-31 for S096 and used for S076, under the standing universe "
    "ruling. A ruling naming a different universe invalidates this run.")

#: Precedence where a spec names several mechanisms. Fixed, so one library
#: gives one mapping.
FAMILY_ORDER = ("vol_target", "ratio", "seasonality", "threshold_macro",
                "xs_momentum", "breakout", "stretch_reversion",
                "ma_cross", "ts_momentum")

#: family -> (grid, PRE-REGISTERED candidate, one-line basis)
FAMILIES = {
    "breakout": ([(e, x) for e in (20, 40, 60, 100) for x in (10, 20, 40)
                  if x <= e], (20, 10),
                 "Donchian 20/10 — the classic Turtle parameterisation"),
    "ma_cross": ([(n,) for n in (50, 100, 150, 200, 250)], (200,),
                 "the 200-day moving average, the conventional line"),
    "ts_momentum": ([(n,) for n in (63, 126, 189, 252)], (252,),
                    "12-month absolute momentum (Faber/Antonacci)"),
    "stretch_reversion": ([(n, k) for n in (20, 50, 100) for k in (5, 10, 15)],
                          (50, 10),
                          "10% stretch below a 50-day MA"),
    "xs_momentum": ([(n, k) for n in (63, 126, 252) for k in (1, 2, 3)],
                    (252, 2),
                    "12-1 cross-sectional momentum, top 2 of 5"),
    "vol_target": ([(n,) for n in (20, 60, 120, 250)], (60,),
                   "60-day trailing vol for inverse-vol weights"),
    "seasonality": ([(m,) for m in (1, 2, 3)], (1,),
                    "turn-of-month: long the first m days of each month"),
}

#: **THE SPEC NAMES THE UNIVERSE, AND IGNORING IT IS MAF05's ERROR IN A NEW
#: SHAPE.** S120 is "Healthcare Sector Trend"; running cross-sectional
#: momentum on SPY/EFA/IEF/GSG/VNQ tests whether rotation works on a five-asset
#: basket, which is S096-adjacent and is NOT S120. The right family on the
#: wrong universe is a different strategy wearing the right name.
#:
#: So a spec naming an asset class gets THAT asset class. Each entry is a
#: liquid US-listed ETF proxy, and the proxy is recorded on the run — an ETF
#: is not the asset, and "healthcare" tested through XLV is a claim about XLV.
#:
#: R1 — BASIS: chosen a priori, on liquidity and the obvious single-name
#: proxy for each class. Not optimised, and not the only defensible choice.
ASSET_CLASS_PROXY = {
    r"healthcare|health care|biotech|pharma": ("XLV",),
    r"\boil\b|crude|energy sector|wti|brent": ("USO", "XLE"),
    r"treasur|govern(ment)? bond|duration|\bbond\b": ("TLT", "IEF"),
    r"gold": ("GLD",),
    r"silver|precious metal": ("GLD", "SLV"),
    r"copper": ("CPER",),
    r"commodit": ("DBC", "GSG"),
    r"india|nifty": ("INDA",),
    r"china|hang seng|csi": ("FXI",),
    r"japan|nikkei|topix": ("EWJ",),
    r"emerging market|\bem\b equit": ("EEM",),
    r"europe|euro stoxx|dax|ftse": ("VGK",),
    r"real estate|reit": ("VNQ",),
    r"infrastructur": ("IGF",),
    r"utilit": ("XLU",),
    r"financial|bank": ("XLF",),
    r"technology|\btech\b|semiconduct|nasdaq": ("QQQ", "XLK"),
    r"consumer staple|defensive": ("XLP",),
    r"small.?cap|russell 2000": ("IWM",),
    r"volatility|\bvix\b": ("VXX",),
    r"bitcoin|\bbtc\b|crypto": ("BTC-USD.CC",),
    r"currenc|\bfx\b|dollar|\busd\b": ("UUP",),
    r"inflation|\btips\b|breakeven": ("TIP",),
    r"high.?dividend|dividend": ("VYM",),
    r"low.?vol": ("USMV",),
    r"value": ("VTV",),
    r"growth": ("VUG",),
    r"music|royalt|private equity|\bbdc\b|niche|thematic": (),
}

_COST_BASIS = None


class NotRunnable(Exception):
    """This strategy cannot be run, with a reason for the register."""


@dataclass(frozen=True)
class _Row:
    information_anchor: float
    resolved_at: float


def _round_trip() -> float:
    if _COST_BASIS is None:
        raise NotRunnable("cost not resolved")
    return _COST_BASIS.round_trip_bps


def universe_for(strategy) -> tuple:
    """(tickers, basis). **Raises where the spec names a class we cannot buy.**

    An empty proxy tuple in `ASSET_CLASS_PROXY` means the class is real and
    has no liquid single-name proxy — music royalties, private equity. Those
    are refused rather than silently redirected to the default basket, which
    would test something else under this strategy's name.
    """
    import re as _re
    # **MATCH THE RULE, NOT THE COMMENTARY.** The spec is
    # "<rule> | Params: ... | Edge source: ... | History: ...", and the tail
    # carries incidental mentions — this is a crypto estate, so "History:
    # aligns with your crypto dip-buy result" appears on strategies that
    # trade nothing of the kind. Matching the whole string sent 36 generic
    # trend rules (MAF01, S155, S211 "SPY trend 200dma") to Bitcoin.
    rule_text = _re.split(r"\|\s*(Edge source|History)\s*:",
                          str(strategy.spec or ""))[0]
    text = f"{rule_text} {strategy.instruments or ''}"
    for pattern, proxy in ASSET_CLASS_PROXY.items():
        if _re.search(pattern, text, _re.I):
            if not proxy:
                raise NotRunnable(
                    f"the spec names an asset class with no liquid listed "
                    f"proxy in this map (matched {pattern!r}); redirecting it "
                    "to the default basket would test a different strategy "
                    "under this one's name")
            return tuple(proxy), (
                f"PROVISIONAL — no ruled instrument cell. The spec names an "
                f"asset class (matched {pattern!r}), so the run uses "
                f"{'/'.join(proxy)} as its listed proxy. AN ETF IS NOT THE "
                f"ASSET: this is a claim about {'/'.join(proxy)}. A ruling "
                "naming different instruments invalidates this run.")
    return BASKET, UNIVERSE_BASIS


def load_basket():
    """**The date column has an EMPTY header in this file**, so it is read by
    POSITION rather than by name — reading it by name silently made the date
    string the first ticker's price."""
    rows = {}
    with BASKET_CSV.open(encoding="utf-8") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        tickers = [c for c in header[1:] if c]
        for r in reader:
            if not r or not r[0]:
                continue
            rows[r[0]] = {t: float(v) for t, v in zip(tickers, r[1:])
                          if v not in (None, "")}
    if PROXY_CSV.exists():
        with PROXY_CSV.open(encoding="utf-8") as fh:
            reader = csv.reader(fh)
            head = next(reader)
            extra = [c for c in head[1:] if c]
            for r in reader:
                if not r or not r[0]:
                    continue
                row = rows.setdefault(r[0], {})
                for t, v in zip(extra, r[1:]):
                    if v not in (None, ""):
                        row[t] = float(v)
            tickers = list(tickers) + extra
    dates = sorted(rows)
    return rows, dates, tickers


# ── the rules. Each returns a position in {0,1} for one asset at bar i. ──────

def rule_breakout(series, i, entry_n, exit_n, pos):
    if i < entry_n:
        return 0
    px = series[i][1]
    if not pos and px >= max(p for _, p in series[i - entry_n:i]):
        return 1
    if pos and px <= min(p for _, p in series[i - exit_n:i]):
        return 0
    return pos


def rule_ma_cross(series, i, n, pos):
    if i < n:
        return 0
    ma = sum(p for _, p in series[i - n:i]) / n
    return 1 if series[i][1] > ma else 0


def rule_ts_momentum(series, i, n, pos):
    if i < n:
        return 0
    return 1 if series[i][1] > series[i - n][1] else 0


def rule_stretch(series, i, n, k, pos):
    if i < n:
        return 0
    ma = sum(p for _, p in series[i - n:i]) / n
    px = series[i][1]
    if not pos and px < ma * (1 - k / 100.0):
        return 1
    if pos and px >= ma:
        return 0
    return pos


def rule_seasonality(series, i, m, pos):
    """Long the first `m` trading days of each calendar month."""
    if i == 0:
        return 0
    month = series[i][0][:7]
    day_index = sum(1 for j in range(max(0, i - 25), i + 1)
                    if series[j][0][:7] == month)
    return 1 if day_index <= m else 0


RULES = {"breakout": rule_breakout, "ma_cross": rule_ma_cross,
         "ts_momentum": rule_ts_momentum, "stretch_reversion": rule_stretch,
         "seasonality": rule_seasonality}

WARMUP = 252


def per_asset(rows, dates, tickers):
    return {t: [(d, rows[d][t]) for d in dates if rows[d].get(t)]
            for t in tickers}


def portfolio_returns(per, family, params):
    """Equal-weight across the basket; cost on the bar a position turns."""
    cost = _round_trip() / 10_000
    fn = RULES[family]
    out = []
    n_bars = max(len(s) for s in per.values())
    positions = {}
    for t, s in per.items():
        pos, seq = 0, {}
        for i in range(WARMUP, len(s)):
            pos = fn(_StepView(s, i), i, *params, pos)
            seq[i] = pos
        positions[t] = seq
    for i in range(WARMUP, n_bars):
        day, n = 0.0, 0
        for t, s in per.items():
            if i >= len(s) or i - 1 < 0:
                continue
            held = positions[t].get(i - 1, 0)
            r = math.log(s[i][1] / s[i - 1][1]) if held else 0.0
            if positions[t].get(i, 0) != held:
                r -= cost / 2
            day += r
            n += 1
        if n:
            out.append(day / n)
    return out


def xs_momentum_returns(per, dates, n, top_k):
    """Rank the basket on trailing `n`-bar return; hold the top `k`."""
    cost = _round_trip() / 10_000
    idx = {t: {d: i for i, (d, _) in enumerate(s)} for t, s in per.items()}
    out, held = [], set()
    bars = sorted({d for s in per.values() for d, _ in s})
    for j in range(WARMUP, len(bars)):
        d, prev = bars[j], bars[j - 1]
        scored = []
        for t, s in per.items():
            i = idx[t].get(d)
            if i is None or i < n:
                continue
            scored.append((s[i][1] / s[i - n][1] - 1.0, t))
        if not scored:
            continue
        scored.sort(reverse=True)
        new = {t for _, t in scored[:top_k]}
        day = 0.0
        for t in held:
            i = idx[t].get(d)
            p = idx[t].get(prev)
            if i is not None and p is not None:
                day += math.log(per[t][i][1] / per[t][p][1]) / max(len(held), 1)
        turnover = len(new ^ held) / max(len(new | held), 1)
        day -= turnover * cost / 2
        held = new
        out.append(day)
    return out


def vol_target_returns(per, n):
    """Inverse-vol weights, rebalanced monthly."""
    cost = _round_trip() / 10_000
    bars = sorted({d for s in per.values() for d, _ in s})
    idx = {t: {d: i for i, (d, _) in enumerate(s)} for t, s in per.items()}
    weights, out = {}, []
    for j in range(WARMUP, len(bars)):
        d, prev = bars[j], bars[j - 1]
        day = 0.0
        for t, w in weights.items():
            i, p = idx[t].get(d), idx[t].get(prev)
            if i is not None and p is not None:
                day += w * math.log(per[t][i][1] / per[t][p][1])
        if d[:7] != prev[:7]:                      # month turn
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
            turnover = sum(abs(new.get(t, 0) - weights.get(t, 0))
                           for t in set(new) | set(weights))
            day -= turnover * cost / 2
            weights = new
        out.append(day)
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


def code_hash():
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"],
                                       cwd=REPO_ROOT, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return "unknown"


def family_for(mechanisms):
    for f in FAMILY_ORDER:
        if f in mechanisms and f in FAMILIES:
            return f
    raise NotRunnable(
        f"named mechanisms {mechanisms} have no implemented rule; running one "
        "would mean inventing it (MAF05's shape)")


def run_one(sid, strategy, mechanisms, rows, dates, all_tickers, _unused,
            recorded_on) -> tuple:
    family = family_for(mechanisms)
    tickers, universe_basis = universe_for(strategy)
    tickers = [t for t in tickers if t in all_tickers]
    if not tickers:
        raise NotRunnable(
            "no price series on disk for the universe this spec names")
    per = per_asset(rows, dates, tickers)
    per = {t: s for t, s in per.items() if len(s) > WARMUP + 60}
    if not per:
        raise NotRunnable(
            f"{'/'.join(tickers)} has too little history for a "
            f"{WARMUP}-bar warm-up plus a scored window")
    if family == "xs_momentum" and len(per) < 3:
        raise NotRunnable(
            f"cross-sectional momentum needs a cross-section; the spec's "
            f"universe resolves to {len(per)} instrument(s)")
    grid_list, candidate, basis = FAMILIES[family]
    grid = {f"c{i}": p for i, p in enumerate(grid_list)}

    if family == "xs_momentum":
        ev = {k: xs_momentum_returns(per, dates, *p) for k, p in grid.items()}
    elif family == "vol_target":
        ev = {k: vol_target_returns(per, *p) for k, p in grid.items()}
    else:
        ev = {k: portfolio_returns(per, family, p) for k, p in grid.items()}

    base_key = next(k for k, p in grid.items() if p == candidate)
    base = ev[base_key]

    eq = []
    n_bars = max(len(s) for s in per.values())
    for i in range(WARMUP, n_bars):
        day, n = 0.0, 0
        for t, s in per.items():
            if 0 < i < len(s):
                day += math.log(s[i][1] / s[i - 1][1])
                n += 1
        if n:
            eq.append(day / n)

    rpm, bh = return_per_maxdd(base), return_per_maxdd(eq)
    ratio = (rpm / bh) if (rpm and bh and bh > 0) else None
    passed = bool(ratio and ratio >= KC1_MULTIPLE)

    pool = {k: v[:len(base)] for k, v in ev.items() if k != base_key}
    spa = spa_test(candidate=sid, candidate_returns=base,
                   pool_returns=pool, benchmark_returns=eq[:len(base)],
                   block_length=KC4_BLOCK_LENGTH, resamples=KC4_RESAMPLES,
                   seed=KC4_SEED)
    kc4 = kc4_verdict(spa, alpha=KC4_SIGNIFICANCE_LEVEL)

    out_dir = REPO_ROOT / "data" / "backtests" / sid.lower()
    out_dir.mkdir(parents=True, exist_ok=True)
    collector = sweep(strategy_id=sid, run_id=f"{sid}-runnable-{recorded_on}",
                      configurations=grid,
                      evaluate=lambda p: ev[
                          next(k for k, v in grid.items() if v == p)])
    for i, r in enumerate(base):
        collector.observe(index=i, ret=r)
    collector.reserve_holdout([_Row(float(i), float(i + 1))
                               for i in range(len(base))], fraction=0.25)
    out = collector.to_output(
        walk_forward_steps=5, walk_forward_purge=5, walk_forward_embargo=5,
        kill_criteria_result={
            "kc1_ratio":
                f"KC1 {'PASS' if passed else 'FAIL'}: return-per-maxDD "
                f"{None if rpm is None else round(rpm,2)} vs equal-weight "
                f"buy-and-hold {None if bh is None else round(bh,2)} = "
                f"{None if ratio is None else round(ratio,3)}x against the "
                f"{KC1_MULTIPLE}x floor. Family {family} ({basis}). "
                f"UNIVERSE {'/'.join(tickers)}. {universe_basis}",
            "kc2_ratio": "KC2 not evaluated: portfolio rule, no trade ledger",
            "kc3_ratio": "KC3 not evaluated: no closed-trade ledger",
        })
    result, path = mr.run_and_record(
        out, recorded_on=recorded_on, window_start=dates[WARMUP],
        window_end=dates[-1], cost_model_version=_COST_BASIS.summary(),
        benchmark_version=f"equal-weight buy-and-hold {'/'.join(tickers)}",
        data_snapshot_hash=hashlib.sha256(
            BASKET_CSV.read_bytes()).hexdigest(), code_hash=code_hash())
    return family, ratio, passed, spa.p_consistent, kc4


def main() -> int:
    global _COST_BASIS
    ap = argparse.ArgumentParser()
    ap.add_argument("--recorded-on", required=True)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    rows, dates, tickers = load_basket()
    per = per_asset(rows, dates, tickers)
    _COST_BASIS = price_window(
        instrument_id="SPY", venue_id="ibkr", account_class="retail_spot",
        dates=dates, size_usd=10_000.0,
        interim_per_side_bps=INTERIM_PER_SIDE_BPS,
        interim_basis=INTERIM_BASIS,
        known_by=args.recorded_on)                        # CL-222

    reg = load_register()
    lib = {s.strategy_id: s for s in sl.strategies()}
    todo = []
    for e in reg.entries:
        if e.outcome is not Outcome.NOT_TESTED:
            continue
        c = classify(lib[e.strategy_id])
        if c["verdict"] == "RUNNABLE":
            todo.append((e, lib[e.strategy_id], c["mechanisms"]))
    if args.limit:
        todo = todo[:args.limit]

    print(f"basket {'/'.join(tickers)}  bars {len(dates)}  "
          f"{dates[0]} -> {dates[-1]}")
    print(f"cost: {_COST_BASIS.summary()[:110]}")
    print(f"running {len(todo)} strategies in conviction order\n")
    print(f"  {'#':>4} {'id':<7}{'conv':>6}  {'family':<18}{'KC1':>8}"
          f"{'pass':>6}{'SPA p':>8}")

    done = 0
    for e, s, mech in todo:
        try:
            fam, ratio, passed, p, kc4 = run_one(
                e.strategy_id, s, mech, rows, dates, tickers, per,
                args.recorded_on)
            # **PASS REQUIRES KC1 *AND* KC4.** Recording on KC1 alone marked
            # 35 strategies PASS in the first batch while every one of them
            # failed the SPA test at p=1.0000. Both facts are real and they
            # answer different questions: KC1 asks whether risk-adjusted
            # return improved, KC4 whether the edge survives deflation
            # against the benchmark. A long/flat rule sitting out a bull
            # market improves the first and loses the second, and calling
            # that a pass would promote a strategy that earns less than
            # holding.
            reg.record(e.strategy_id,
                       Outcome.PASS if (passed and kc4) else Outcome.KILL,
                       note=(f"KC1 {None if ratio is None else round(ratio,3)}x "
                             f"family={fam} SPA p={p:.4f} kc4={kc4}. "
                             f"UNIVERSE PROVISIONAL (GTAA5)."))
            print(f"  {e.test_rank:>4} {e.strategy_id:<7}{e.conviction:>6}  "
                  f"{fam:<18}{'' if ratio is None else round(ratio,3):>8}"
                  f"{str(passed):>6}{p:>8.4f}")
            done += 1
        except NotRunnable as exc:
            reg.record(e.strategy_id, Outcome.NOT_TESTED,
                       reason=str(exc)[:180])
            print(f"  {e.test_rank:>4} {e.strategy_id:<7} SKIPPED: {exc}")
        except Exception as exc:                    # recorded, never silent
            reg.record(e.strategy_id, Outcome.NOT_TESTED,
                       reason=f"runner error: {type(exc).__name__}: "
                              f"{str(exc)[:140]}")
            print(f"  {e.test_rank:>4} {e.strategy_id:<7} ERROR: "
                  f"{type(exc).__name__}: {str(exc)[:90]}")
        if done % 10 == 0 and done:
            save(reg)
    save(reg)
    print(f"\nran {done} of {len(todo)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
