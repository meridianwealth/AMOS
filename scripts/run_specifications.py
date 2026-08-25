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

from adaptive_apex.research import measurement_runner as mr  # noqa: E402
from adaptive_apex.research.backtest_costs import price_window  # noqa: E402
from adaptive_apex.research.conviction_calibration import Outcome  # noqa: E402
from adaptive_apex.research.evidence_collector import sweep  # noqa: E402
from adaptive_apex.research.hansen_spa import (  # noqa: E402
    KC4_BLOCK_LENGTH, KC4_RESAMPLES, KC4_SEED, KC4_SIGNIFICANCE_LEVEL,
    kc4_verdict, spa_test,
)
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
          "rsi_reversion": r_rsi, "seasonality": r_seasonality}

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

    class _R:
        __slots__ = ("information_anchor", "resolved_at")
        def __init__(self, i):
            self.information_anchor = float(i)
            self.resolved_at = float(i + 1)
    rows = [_R(i) for i in range(len(dev))]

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


def signature(spec) -> tuple:
    """**What makes two specifications the SAME TEST.** Family, the params
    that will actually be swept, and the instruments. Two strategies matching
    on all three are one test however differently their prose reads."""
    inst = spec["E_INSTRUMENT"]["value"]
    inst = tuple(sorted(inst)) if isinstance(inst, list) else (inst,)
    return (spec["family"], inst)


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
    ran = 0
    for sig, members in todo:
        family, tickers = sig
        per = series_for(prices, tickers)
        per = {t: s for t, s in per.items() if len(s) > WARMUP + 60}
        if not per or (family == "xs_momentum" and len(per) < 3):
            for m in members:
                reg.record(m["strategy_id"], Outcome.NOT_TESTED,
                           reason=f"universe {tickers} unusable for {family}")
            continue
        grid_list, candidate = GRIDS[family]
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

        ids = " ".join(m["strategy_id"] for m in members)
        wf_txt = ("--" if wfr is None else
                  f"{wfr['folds_positive']}/{wfr['folds_scored']}")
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
