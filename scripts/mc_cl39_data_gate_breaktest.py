"""CL-39 break-test: the PROPOSED real data gate, run in SHADOW, adversarially.

RESEARCH ONLY. Writes nothing but its own artefacts under
`artifacts/cl39_data_gate_2026-10-09/`. Reads cached series (never fetches),
the loop's own stores, the universe files and the screening register. Edits
nothing, gates nothing, restarts nothing.

Five parts, each one JSON artefact:

  A  shadow verdicts on the 14 distinct passing cells (bg_passes.jsonl): every
     proposed check, with the measurement and the a-priori line it was read
     against, plus a sensitivity sweep of each grade-E line
  B  planted faults in COPIES of cached series: detection by today's gate (as
     the loop calls it), by the loop's inline gates, and by each proposed /
     existing detector; false-alarm rate on the unplanted copies
  C  trials the remedy routes would add, read from the loop's own judged rows,
     and the holdout overlap a backward history extension would create
  D  sensitivity of each grade-E threshold over the WHOLE daily cache
  E  `tradeable` from the screening record instead of the class constant:
     what the merged universe's own records say, and what that would refuse

Seeded (SEED below), no clock: every "as of" is a date from the data or the
pass row. Python: py -3.14 scripts/mc_cl39_data_gate_breaktest.py [--part A..E]
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import os
import random
import statistics
import sys
import zlib
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

SEED = 20261009
CACHE = os.path.join(ROOT, "data", "cache")
OUT = os.path.join(ROOT, "artifacts", "cl39_data_gate_2026-10-09")
#: The as-of for whole-cache readings (Part D, E). The newest daily bar in the
#: cache is 2026-10-08; this is DATA's date, never the wall clock.
CACHE_AS_OF = "2026-10-08"


def _rng(*key) -> random.Random:
    return random.Random(SEED ^ zlib.crc32("|".join(map(str, key)).encode()))


# ----------------------------------------------------------------- loading

def cache_stem(sym: str) -> str:
    return sym.replace(".", "_")


def load_close(sym: str, suffix: str, trusted: bool = True):
    """date,value cache -> [(date, close)], trusted prefix applied (R-TB-4)."""
    path = os.path.join(CACHE, f"{cache_stem(sym)}_{suffix}.csv")
    if not os.path.exists(path):
        return None
    out = []
    with open(path, encoding="utf-8") as fh:
        rd = csv.reader(fh)
        next(rd, None)
        for row in rd:
            if len(row) < 2:
                continue
            try:
                v = float(row[1])
            except ValueError:
                continue
            out.append((row[0], v))
    if trusted:
        side = os.path.join(CACHE, f"{cache_stem(sym)}_{suffix}.provenance.json")
        try:
            tb = json.load(open(side, encoding="utf-8")).get("trusted_bars")
            if isinstance(tb, int) and 0 < tb <= len(out):
                out = out[:tb]
        except Exception:
            pass
    return out


def load_ohlcv(sym: str):
    path = os.path.join(CACHE, f"{cache_stem(sym)}_ohlcv.csv")
    if not os.path.exists(path):
        return None
    rows = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                rows.append({"date": r["date"][:10], "open": float(r["open"]),
                             "high": float(r["high"]), "low": float(r["low"]),
                             "close": float(r["close"]),
                             "volume": float(r.get("volume") or 0.0)})
            except (KeyError, ValueError):
                continue
    return rows


def logret(series):
    return [math.log(series[i][1] / series[i - 1][1])
            for i in range(1, len(series))
            if series[i][1] > 0 and series[i - 1][1] > 0]


def max_abs_logret(series):
    r = logret(series)
    return max((abs(x) for x in r), default=0.0)


def age_days(last, as_of):
    try:
        return (date.fromisoformat(as_of[:10]) - date.fromisoformat(last[:10])).days
    except ValueError:
        return None


# --------------------------------------------------------- the gate, as-is

def current_gate(sym, series, iv, *, tradeable=True):
    """`research/data_gate.evaluate` exactly as `creation_feedback.
    data_gate_record` calls it from the loop: fields ("close",), no cells."""
    from adaptive_apex.research.data_gate import evaluate
    v = evaluate(instrument=sym, dated_closes=dict(series),
                 fields_present=("close",), bar_size=iv,
                 provenance=f"vendor cache via get_bars(interval={iv}); adjusted closes",
                 tradeable=tradeable, regime_labels={},
                 family_trips_per_bar=0.0024, minimum_trades_per_cell=30,
                 minimum_trades_provenance="chosen a priori: 30-trade rule (break-test)")
    return {"ready": v.ready,
            "hard": [c.name for c in v.checks if not c.met and not c.waiver],
            "waivers": [c.name for c in v.waivers]}


HUNT_BARS_PER_DAY = {"15m": 96.0, "1h": 24.0, "4h": 6.0, "8h": 3.0, "1d": 1.0}


def loop_inline_gate(series, iv, run_on, reference=None):
    """The loop's own inline gates (`prepare_instrument`): floor, stale 30d,
    identity 3x. Reproduced from `scripts/loop_background.py` 2470-2510."""
    from adaptive_apex.prospecting.sentinel import (
        IDENTITY_MAX_RATIO, STALE_MAX_AGE_DAYS)
    floor = int(round(504 * HUNT_BARS_PER_DAY.get(iv, 1.0)))
    if len(series) < floor:
        return "floor"
    a = age_days(series[-1][0], run_on)
    if a is not None and a > STALE_MAX_AGE_DAYS:
        return "stale30"
    if reference and series[-1][1] > 0:
        if abs(math.log(series[-1][1] / reference)) > math.log(IDENTITY_MAX_RATIO):
            return "identity"
    return None


# ------------------------------------------------------ proposed detectors

INTERVAL_SECONDS = {"15m": 900, "1h": 3600, "4h": 14400, "8h": 28800, "1d": 86400}


def _ts(d):
    try:
        return datetime.fromisoformat(d.strip())
    except ValueError:
        pass
    d = d.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(d, fmt)
        except ValueError:
            pass
    return None


def det_missing_newest_bars(series, iv, as_of_ts, continuous=True):
    """`freshness.py`'s idea (staleness in MISSING BARS, one bar of
    tolerance) emulated for a continuous venue; for a session venue at 1d,
    weekdays are counted. Returns bars missing."""
    last = _ts(series[-1][0])
    if last is None:
        return None
    if iv == "1d" and not continuous:
        d, n = last.date(), 0
        while d < as_of_ts.date():
            d += timedelta(days=1)
            if d.weekday() < 5:
                n += 1
        return n
    return int((as_of_ts - last).total_seconds() // INTERVAL_SECONDS[iv])


def det_max_gap_bars(series, iv, continuous=True):
    """Largest interior gap in BARS (not days)."""
    ts = [_ts(d) for d, _ in series]
    worst = 0
    for a, b in zip(ts, ts[1:]):
        if a is None or b is None:
            continue
        if iv == "1d" and not continuous:
            n, d = 0, a.date()
            while d < b.date():
                d += timedelta(days=1)
                if d.weekday() < 5:
                    n += 1
            worst = max(worst, n - 1)
        else:
            worst = max(worst, int((b - a).total_seconds() // INTERVAL_SECONDS[iv]) - 1)
    return worst


def det_flat_run(series):
    """Longest run of IDENTICAL consecutive closes (a vendor fill-forward)."""
    best = run = 1
    for i in range(1, len(series)):
        if series[i][1] == series[i - 1][1]:
            run += 1
            best = max(best, run)
        else:
            run = 1
    return best


def det_zero_return_share(series):
    r = logret(series)
    return sum(1 for x in r if x == 0.0) / len(r) if r else 0.0


def det_granularity(series):
    """Median relative price increment (MXNZAR's one-significant-digit
    quantisation reads ~0.12; a liquid series ~1e-4)."""
    steps = []
    for i in range(1, len(series)):
        a, b = series[i - 1][1], series[i][1]
        if a > 0 and b != a:
            steps.append(abs(b - a) / a)
    if not steps:
        return 1.0
    steps.sort()
    # the 5th percentile of non-zero steps ~ the tick, relative to price
    return steps[len(steps) // 20]


def det_clock_aligned(series, iv):
    """Share of timestamps on the interval's own UTC boundary."""
    if iv in ("1d",):
        return 1.0
    sec = INTERVAL_SECONDS[iv]
    n = ok = 0
    for d, _ in series:
        t = _ts(d)
        if t is None:
            continue
        n += 1
        if (t.hour * 3600 + t.minute * 60 + t.second) % sec == 0:
            ok += 1
    return ok / n if n else 0.0


def det_phase_consistency(series, iv):
    """Share of bars on the series' MODAL phase (seconds into the interval).
    Replaces UTC alignment, which misfires on session-anchored equity bars
    (US 1h bars open at :30 UTC by construction) - found by running it."""
    if iv == "1d":
        return 1.0
    sec = INTERVAL_SECONDS[iv]
    ph = collections.Counter()
    for d, _ in series:
        t = _ts(d)
        if t is not None:
            ph[(t.hour * 3600 + t.minute * 60 + t.second) % sec] += 1
    n = sum(ph.values())
    return ph.most_common(1)[0][1] / n if n else 0.0


def det_neighbour(series):
    from adaptive_apex.research.outlier_policy import load_policy, scan_with_policy
    pol = load_policy(ROOT)
    scan = scan_with_policy([p for _, p in series], pol)
    return len(scan.exclusions)


# ============================================================ PART A

PASS_FAMILY_SHAPE = {
    # the map's own bindings, inverted (shape_family_map.SHAPE_TO_FAMILY)
    "stretch_reversion": "stretch", "rsi_reversion": "oscillator_extreme",
    "ma_cross": "ma_cross", "breakout": "breakout", "ts_momentum": "trend",
    # families with NO shape in shape-family-map-1: UNDECLARED, never guessed
    "stoch_rsi": None, "divergence": None, "macd": None, "ma_crossover": None,
}
REVERSION_SHAPES = {"stretch", "oscillator_extreme"}
#: the estate's registered fx-cross spreads (CLAUDE.md cost note 2026-09-11,
#: Corwin-Schultz on each cross's own daily OHLC) — reused, not re-derived
FX_SPREAD_BPS = {"CHFSGD.FOREX": 11.51, "CHFZAR.FOREX": 20.37, "MXNZAR.FOREX": 29.25}


def _sharpe(xs):
    if len(xs) < 2:
        return 0.0
    m = sum(xs) / len(xs)
    v = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
    return m / math.sqrt(v) if v > 0 else 0.0


def _moments(xs):
    n = len(xs)
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / n
    if v <= 0:
        return 0.0, 3.0
    s = sum((x - m) ** 3 for x in xs) / n / v ** 1.5
    k = sum((x - m) ** 4 for x in xs) / n / v ** 2
    return s, k


def cell_returns(series, family, cost):
    """The loop's own arithmetic: rs.single_returns on the GRIDS candidate,
    dated, filtered to bars carrying a FILTERED label, split at §46.9's
    boundary (holdout.boundary_for_dated)."""
    import scripts.run_specifications as rs
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    from adaptive_apex.research.holdout import boundary_for_dated
    cand = rs.GRIDS[family][1]
    rs._ema.__defaults__[0].clear()          # the EMA cache bug: clean per cell
    net = rs.single_returns({"X": series}, family, cand, cost)
    labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
    dated = [(series[i][0], net[i - rs.WARMUP]) for i in range(rs.WARMUP, len(series))]
    dated = [(d, r) for d, r in dated if d in labels]
    dev_n = boundary_for_dated(dated).index
    return dated, dev_n


def part_a():
    from adaptive_apex.research.deflated_sharpe import (
        minimum_detectable_sharpe, minimum_track_record_length)
    lat = json.load(open(os.path.join(
        ROOT, "artifacts", "data_requirements_2026-10-08", "bar_latency_real.json"),
        encoding="utf-8"))
    ret_by = {(c["symbol"], c["family"]): c for c in lat["passing_cells"]}
    costs = lat["costs"]
    rows = [json.loads(l) for l in open(os.path.join(
        ROOT, "data", "loop_state", "bg_passes.jsonl"), encoding="utf-8") if l.strip()]
    cells = collections.OrderedDict()
    for r in rows:
        cells[(r["instrument"], r["family"])] = r      # newest row per cell
    out = []
    for (sym, fam), r in cells.items():
        run_on = r["run_on"]
        full = load_close(sym, "daily")
        series = [(d, p) for d, p in full if d[:10] <= run_on]
        rec = {"instrument": sym, "family": fam, "run_on": run_on,
               "bars": len(series), "first": series[0][0], "last": series[-1][0]}
        rec["current_gate"] = current_gate(sym, series, "1d")
        # --- history, seam, staleness, granularity
        rec["max_abs_logret"] = round(max_abs_logret(series), 3)
        rec["seam_dates"] = [series[i][0] for i in range(1, len(series))
                             if series[i][1] > 0 and series[i - 1][1] > 0
                             and abs(math.log(series[i][1] / series[i - 1][1])) > 3.0][:5]
        rec["age_days_at_run_on"] = age_days(series[-1][0], run_on)
        rec["zero_return_share_all"] = round(det_zero_return_share(series), 3)
        rec["granularity_p5_step"] = round(det_granularity(series), 5)
        rec["neighbour_exclusions"] = det_neighbour(series)
        # --- shape requirements
        shape = PASS_FAMILY_SHAPE.get(fam, None)
        rec["shape"] = shape or "UNDECLARED (family has no shape in shape-family-map-1)"
        oh = load_ohlcv(sym)
        vol_ok = bool(oh) and sum(1 for x in oh if x["volume"] > 0) / len(oh) > 0.9
        rec["ohlcv_cache"] = bool(oh)
        rec["ohlcv_last"] = oh[-1]["date"] if oh else None
        rec["volume_mark_available"] = vol_ok
        rec["volume_required"] = shape == "oscillator_extreme"
        # --- U2 noise share at the tested bar
        # sigma over the last 504 returns, seam bars (|r| > 3) excluded so a
        # splice cannot masquerade as volatility (MXNZAR's first run read 0)
        rets = [x for x in logret(series[-505:]) if abs(x) <= 3.0]
        sigma = statistics.pstdev(rets)
        if sym in FX_SPREAD_BPS:
            s_bps, s_src = FX_SPREAD_BPS[sym], "registry fx-cross CS figure"
        elif oh:
            from adaptive_apex.execution.spread_estimate import cs_spread_from_ohlcv_csv
            lo = (date.fromisoformat(oh[-1]["date"]) - timedelta(days=730)).isoformat()
            s_bps = cs_spread_from_ohlcv_csv(os.path.join(
                CACHE, f"{cache_stem(sym)}_ohlcv.csv"), start=lo, end=oh[-1]["date"])["spread_bps"]
            s_src = "Corwin-Schultz on own ohlcv, last 730 days"
        else:
            s_bps, s_src = None, "UNMEASURED: no ohlcv, no quote"
        rec["spread_bps"], rec["spread_source"] = s_bps, s_src
        rec["sigma_daily_bps"] = round(sigma * 1e4, 1)
        rec["rho_noise_share"] = (round(((s_bps / 1e4) ** 2 / 2) / sigma ** 2, 4)
                                  if s_bps is not None and sigma > 0 else None)
        # --- U4 delay retention (yesterday's artefact, same cells)
        lc = ret_by.get((sym, fam))
        if lc and lc.get("d0_sharpe"):
            rec["retention_d1"] = round(lc["d1_sharpe"] / lc["d0_sharpe"], 3)
            rec["retention_next_open"] = (round(lc["next_open_sharpe"] / lc["d0_sharpe"], 3)
                                          if lc.get("next_open_sharpe") is not None else None)
        # --- MinTRL: what the holdout can certify, and what the cell showed
        cost = costs.get(sym, [0.001102])[0]
        dated, dev_n = cell_returns(series, fam, cost)
        held = [x for _, x in dated[dev_n:]]
        dev = [x for _, x in dated[:dev_n]]
        hd0, hd1 = dated[dev_n][0], dated[-1][0]
        years = (date.fromisoformat(hd1[:10]) - date.fromisoformat(hd0[:10])).days / 365.25
        bpy = len(held) / years if years > 0 else 252
        sk, ku = _moments(held)
        sr_h = _sharpe(held)
        rec["holdout"] = {"from": hd0, "to": hd1, "bars": len(held), "years": round(years, 2),
                          "sr_ann": round(sr_h * math.sqrt(bpy), 3),
                          "dev_sr_ann": round(_sharpe(dev) * math.sqrt(bpy), 3)}
        try:
            mds = minimum_detectable_sharpe(observations=len(held), threshold=0.0,
                                            skewness=0.0, kurtosis=3.0)
            rec["holdout"]["min_detectable_sr_ann_normal"] = round(mds * math.sqrt(bpy), 3)
        except Exception as exc:
            rec["holdout"]["min_detectable_sr_ann_normal"] = f"{type(exc).__name__}"
        if sr_h > 0:
            mt = minimum_track_record_length(sharpe=sr_h, threshold=0.0,
                                             skewness=sk, kurtosis=ku)
            rec["holdout"]["mintrl_years_at_observed"] = round(mt / bpy, 2)
        # pre-registered target SR: how many calendar years of HOLDOUT, and of
        # SERIES (holdout is 25% by count), a true SR of S* needs (normal)
        rec["mintrl_target"] = {}
        for s_star in (0.5, 0.75, 1.0, 1.5):
            per_bar = s_star / math.sqrt(bpy)
            t = minimum_track_record_length(sharpe=per_bar, threshold=0.0,
                                            skewness=0.0, kurtosis=3.0)
            need_hold = t / bpy
            rec["mintrl_target"][str(s_star)] = {
                "holdout_years_needed": round(need_hold, 1),
                "series_years_needed": round(need_hold / 0.25, 1),
                "refused": years < need_hold}
        # --- tradeable from the screening record
        rec["screening_note"] = r.get("screening_note")
        out.append(rec)
    # MXNZAR seam dependence (CL-40)
    mx = [x for x in out if x["instrument"] == "MXNZAR.FOREX"]
    seam = {}
    if mx:
        full = load_close("MXNZAR.FOREX", "daily")
        run_on = mx[0]["run_on"]
        series = [(d, p) for d, p in full if d[:10] <= run_on]
        k = next(i for i in range(1, len(series))
                 if abs(math.log(series[i][1] / series[i - 1][1])) > 3.0)
        pre = series[:k]
        seam["seam_date"], seam["seam_index"] = series[k][0], k
        seam["pre_seam_distinct_prices"] = len({p for _, p in pre})
        seam["pre_seam_zero_return_share"] = round(det_zero_return_share(pre), 3)
        seam["pre_seam_bars"], seam["post_seam_bars"] = k, len(series) - k
        for fam in ("stretch_reversion", "stoch_rsi"):
            dated, dev_n = cell_returns(series, fam, 0.0004)
            seam_ret = [x for d, x in dated if d == series[k][0]]
            held = [x for _, x in dated[dev_n:]]
            dev = [x for _, x in dated[:dev_n]]
            no_seam = [x for d, x in dated[dev_n:] if d != series[k][0]]
            # rescale pre-seam by the triangulated ratio is NOT possible
            # honestly (quantised); report the post-seam-only verdict instead
            q_part = [x for d, x in dated[dev_n:] if d < series[k][0]]
            r_part = [x for d, x in dated[dev_n:] if d > series[k][0]]
            seam[fam + "_holdout_split"] = {
                "quantised_part_bars": len(q_part),
                "quantised_part_sr_ann": round(_sharpe(q_part) * math.sqrt(252), 3),
                "real_part_bars": len(r_part),
                "real_part_sr_ann": round(_sharpe(r_part) * math.sqrt(252), 3)}
            seam[fam] = {"holdout_from": dated[dev_n][0],
                         "seam_bar_return": seam_ret[0] if seam_ret else None,
                         "dev_zero_share": round(sum(1 for x in dev if x == 0) / len(dev), 3),
                         "holdout_sr_ann": round(_sharpe(held) * math.sqrt(252), 3),
                         "holdout_sr_ann_seam_bar_removed": round(_sharpe(no_seam) * math.sqrt(252), 3),
                         "dev_sr_ann": round(_sharpe(dev) * math.sqrt(252), 3),
                         "post_seam_floor_504_met": len(series) - k >= 504}
    # summary: what each line refuses, at the proposed value and its neighbours
    def refuse(rec, check, val):
        if check == "seam":
            return rec["max_abs_logret"] > val
        if check == "rho":
            return (rec["shape"] in REVERSION_SHAPES and rec["rho_noise_share"] is not None
                    and rec["rho_noise_share"] > val)
        if check == "retention":
            return rec.get("retention_d1") is not None and rec["retention_d1"] < val
        if check == "retention_next_open":
            return rec.get("retention_next_open") is not None and rec["retention_next_open"] < val
        if check == "zero_share":
            return rec["zero_return_share_all"] > val
        if check == "volume":
            return rec["volume_required"] and not rec["volume_mark_available"]
        if check == "undeclared":
            return rec["shape"].startswith("UNDECLARED")
        if check == "mintrl":
            return rec["mintrl_target"][str(val)]["refused"]
        if check == "stale":
            return rec["age_days_at_run_on"] > val
        if check == "granularity":
            return rec["granularity_p5_step"] > val
        return False
    sens = {}
    for check, vals in (("seam", (1.5, 2.0, 3.0, 4.0)), ("rho", (0.02, 0.05, 0.10, 0.20)),
                        ("retention", (0.5, 0.6, 0.7, 0.8, 0.9)),
                        ("retention_next_open", (0.5, 0.6, 0.7, 0.8)),
                        ("zero_share", (0.1, 0.2, 0.3, 0.5)), ("volume", (None,)),
                        ("undeclared", (None,)), ("mintrl", (0.5, 0.75, 1.0, 1.5)),
                        ("stale", (3, 7, 30)), ("granularity", (0.005, 0.01, 0.05))):
        sens[check] = {str(v): sorted(f"{x['instrument']}|{x['family']}" for x in out
                                       if refuse(x, check, v)) for v in vals}
    res = {"cells": out, "mxnzar_seam": seam, "sensitivity": sens,
           "note": "14 distinct (instrument, family) cells, all 1d; series cut at each "
                   "pass's own run_on; EMA cache cleared per cell (judge_configs finding)"}
    _write("A_passes_shadow.json", res)
    return res


# ============================================================ PART B

def _pool(iv, n, suffix):
    """Seeded pool of clean, fresh series at one interval."""
    files = sorted(f for f in os.listdir(CACHE) if f.endswith(f"_{suffix}.csv"))
    rng = _rng("pool", iv)
    rng.shuffle(files)
    out = []
    floor = int(round(504 * HUNT_BARS_PER_DAY[iv]))
    for f in files:
        sym = f[: -len(f"_{suffix}.csv")]
        s = load_close(sym, suffix)
        if not s or len(s) < max(floor, 2600 if iv == "1d" else floor) + 400:
            continue
        if age_days(s[-1][0], CACHE_AS_OF) is None or age_days(s[-1][0], CACHE_AS_OF) > 3:
            continue
        if max_abs_logret(s) > 0.5 or det_flat_run(s) > 4:
            continue
        if iv != "1d" and det_phase_consistency(s[-5000:], iv) < 0.99:
            continue
        cap = {"15m": 60000, "1h": 20000}.get(iv)
        out.append((sym, s[-cap:] if cap else s))
        if len(out) >= n:
            break
    return out


def _is_continuous(sym, iv):
    return sym.endswith("_CC") or iv != "1d"


def plant(kind, s, iv, rng, donor=None):
    s = list(s)
    n = len(s)
    if kind == "none":
        return s, {}
    if kind == "stale_tail_10d":
        cut = _ts(s[-1][0]) - timedelta(days=10)
        return [x for x in s if _ts(x[0]) <= cut], {}
    if kind == "stale_tail_45d":
        cut = _ts(s[-1][0]) - timedelta(days=45)
        return [x for x in s if _ts(x[0]) <= cut], {}
    if kind == "frozen_tail":
        k = 30 if iv == "1d" else int(30 * HUNT_BARS_PER_DAY[iv] / 4)
        p = s[n - k - 1][1]
        return s[: n - k] + [(d, p) for d, _ in s[n - k:]], {}
    if kind == "seam_x1000":
        j = int(n * rng.uniform(0.3, 0.6))
        return [(d, p / 1000.0) if i < j else (d, p) for i, (d, p) in enumerate(s)], {"at": j}
    if kind == "split_x4":
        j = int(n * rng.uniform(0.3, 0.6))
        return [(d, p * 4.0) if i < j else (d, p) for i, (d, p) in enumerate(s)], {"at": j}
    if kind == "bad_print_x1.5":
        j = int(n * rng.uniform(0.3, 0.9))
        s[j] = (s[j][0], s[j][1] * 1.5)
        return s, {"at": j}
    if kind == "quantised_1sd":
        j = int(n * rng.uniform(0.4, 0.7))

        def q(p):
            if p <= 0:
                return p
            e = math.floor(math.log10(p))
            return round(p / 10 ** e) * 10 ** e
        return [(d, q(p)) if i < j else (d, p) for i, (d, p) in enumerate(s)], {"at": j}
    if kind == "collision_varied":
        # first half replaced by ANOTHER series' returns, chained to join with
        # no seam: varied, plausible, and about the wrong asset
        j = n // 2
        dr = logret(donor)
        if len(dr) < j:
            return s, {"skipped": True}
        off = rng.randrange(0, len(dr) - j + 1)
        seg = dr[off:off + j]
        prices = [0.0] * j
        prices[j - 1] = s[j][1] * math.exp(-seg[-1])
        for i in range(j - 2, -1, -1):
            prices[i] = prices[i + 1] / math.exp(seg[i])
        return [(s[i][0], prices[i]) for i in range(j)] + s[j:], {"at": j}
    if kind == "interior_hole":
        days = 20 if iv == "1d" else 3
        j = int(n * rng.uniform(0.3, 0.8))
        t0 = _ts(s[j][0])
        t1 = t0 + timedelta(days=days)
        return [x for x in s if not (t0 <= _ts(x[0]) < t1)], {}
    if kind == "stride_phase_shift":
        # market_data.py's own resample (`hourly[k-1::k]`) after ONE missing
        # 1h bar early in the series: every later 4h bar shifts phase
        if iv != "1h":
            return None, {}
        j = int(n * 0.2)
        h = s[:j] + s[j + 1:]
        return h[3::4], {"iv": "4h"}
    raise ValueError(kind)


DETECTORS = ("loop_today_refuses", "proposed_any",
             "cur_refuse", "cur_waiver", "loop_inline_refuse",
             "seam3_hard", "neighbour", "stale_missing_bars>2", "gap_bars>2x",
             "flat_run>5", "zero_share>0.2", "granularity>0.005", "clock<0.99", "phase<0.95",
             "identity3x")


def detect(sym, s, iv, ref_last, as_of_ts, orig_gap):
    cont = _is_continuous(sym, iv)
    d = {}
    try:
        g = current_gate(sym, s, iv)
        d["cur_refuse"] = not g["ready"]
        # ohlc_fields is waived on EVERY loop record (fields_present is a
        # constant), so it carries no information; counted apart
        d["cur_waiver"] = bool([w for w in g["waivers"] if w != "ohlc_fields"])
    except Exception:
        d["cur_refuse"], d["cur_waiver"] = True, False
    d["loop_inline_refuse"] = loop_inline_gate(s, iv, as_of_ts.date().isoformat(),
                                               reference=ref_last) is not None
    d["seam3_hard"] = max_abs_logret(s) > 3.0
    d["neighbour"] = det_neighbour(s) > 0
    mb = det_missing_newest_bars(s, iv, as_of_ts, cont)
    d["stale_missing_bars>2"] = mb is not None and mb > 2
    d["gap_bars>2x"] = det_max_gap_bars(s, iv, cont) > max(2 * orig_gap, 2)
    d["flat_run>5"] = det_flat_run(s) > 5
    d["zero_share>0.2"] = det_zero_return_share(s) > 0.2
    d["granularity>0.005"] = det_granularity(s) > 0.005
    d["clock<0.99"] = det_clock_aligned(s, iv) < 0.99
    d["phase<0.95"] = det_phase_consistency(s, iv) < 0.95
    d["identity3x"] = (ref_last and s[-1][1] > 0
                       and abs(math.log(s[-1][1] / ref_last)) > math.log(3.0))
    d["loop_today_refuses"] = d["cur_refuse"] or d["loop_inline_refuse"]
    d["proposed_any"] = any(d.get(k) for k in (
        "seam3_hard", "neighbour", "stale_missing_bars>2", "gap_bars>2x",
        "flat_run>5", "zero_share>0.2", "phase<0.95", "identity3x"))
    return d


def part_b():
    pools = {"1d": _pool("1d", 12, "daily"), "1h": _pool("1h", 6, "1h"),
             "15m": _pool("15m", 6, "15m")}
    kinds = ("none", "stale_tail_10d", "stale_tail_45d", "frozen_tail", "seam_x1000",
             "split_x4", "bad_print_x1.5", "quantised_1sd", "collision_varied",
             "interior_hole", "stride_phase_shift")
    table, rows = {}, []
    for iv, pool in pools.items():
        for idx, (sym, s) in enumerate(pool):
            donor = pool[(idx + 1) % len(pool)][1]
            as_of_ts = _ts(s[-1][0])
            ref_last = s[-1][1]
            orig_gap = det_max_gap_bars(s, iv, _is_continuous(sym, iv))
            for kind in kinds:
                rng = _rng("plant", iv, sym, kind)
                ps, meta = plant(kind, s, iv, rng, donor=donor)
                if ps is None or meta.get("skipped"):
                    continue
                piv = meta.get("iv", iv)
                if piv != iv:
                    og = det_max_gap_bars(ps, piv, True)
                    og = 1   # a clean 4h series has gap 0; compare against 1
                else:
                    og = orig_gap
                d = detect(sym, ps, piv, ref_last, as_of_ts, og)
                rows.append({"iv": iv, "sym": sym, "plant": kind, **d})
    for r in rows:
        key = f"{r['iv']}|{r['plant']}"
        t = table.setdefault(key, {"n": 0, **{k: 0 for k in DETECTORS}})
        t["n"] += 1
        for k in DETECTORS:
            if r.get(k):
                t[k] += 1
    res = {"pools": {iv: [s for s, _ in p] for iv, p in pools.items()},
           "table": table, "rows": rows,
           "note": "counts of series on which each detector fired; 'none' is the "
                   "false-alarm baseline. cur_* = data_gate.evaluate as the loop "
                   "calls it; loop_inline = floor/stale30/identity3x in "
                   "prepare_instrument; neighbour run on 1d only (cost)"}
    _write("B_plants.json", res)
    return res


# ============================================================ PART C

def part_c():
    judged = []
    for f in ("bg_failures.jsonl", "bg_passes.jsonl"):
        for l in open(os.path.join(ROOT, "data", "loop_state", f), encoding="utf-8"):
            if l.strip():
                r = json.loads(l)
                judged.append((r["instrument"], r["family"], r.get("interval") or "1d",
                               r.get("effective_trials"), bool(r.get("final_pass")),
                               r.get("kc4_spa_p")))
    by_if = collections.defaultdict(set)
    by_fam = collections.defaultdict(set)
    by_inst = collections.defaultdict(set)
    eff = collections.Counter()
    for inst, fam, iv, e, fp, p in judged:
        by_if[(inst, fam)].add(iv)
        by_fam[fam].add((inst, iv))
        by_inst[inst].add((fam, iv))
        eff[e] += 1
    multi_iv = sum(1 for v in by_if.values() if len(v) > 1)
    passes = {(i, f) for i, f, iv, e, fp, p in judged if fp}
    sib = {}
    for inst, fam in sorted(passes):
        sib[f"{inst}|{fam}"] = {
            "judged_cells_same_family_any_instrument": len(by_fam[fam]),
            "judged_cells_same_instrument_any_family": len(by_inst[inst]),
            "intervals_judged_this_pair": sorted(by_if[(inst, fam)]),
            "effective_trials_recorded": sorted({e for i, f, iv, e, fp, p in judged
                                                 if i == inst and f == fam})}
    # bg_progress: all cells the loop has ever attempted (the sweep's breadth)
    prog = collections.Counter()
    for l in open(os.path.join(ROOT, "data", "loop_state", "bg_progress.jsonl"), encoding="utf-8"):
        if l.strip():
            try:
                prog[json.loads(l).get("outcome", "")[:22]] += 1
            except ValueError:
                pass
    # holdout overlap from a BACKWARD history extension (route 2): the
    # boundary is int(0.75 * total) by count, so prepending M bars moves the
    # boundary 0.25*M bars earlier into what was development
    overlap = {}
    for n in (2000, 5000, 9000):
        for m in (252, 1260, 2520):
            old_b = int(n * 0.75)
            new_b = int((n + m) * 0.75) - m           # in old indices
            overlap[f"N{n}_M{m}"] = {"old_dev_bars_now_holdout": old_b - new_b,
                                     "share_of_new_holdout": round((old_b - new_b) /
                                                                   (n + m - int((n + m) * 0.75)), 3)}
    res = {"judged_rows": len(judged), "distinct_instrument_family": len(by_if),
           "instrument_family_judged_at_more_than_one_interval": multi_iv,
           "effective_trials_distribution": dict(sorted(eff.items(), key=lambda x: str(x[0]))),
           "passes_siblings": sib, "progress_outcomes": dict(prog.most_common(25)),
           "progress_total": sum(prog.values()), "backward_extension_overlap": overlap}
    _write("C_trials.json", res)
    return res


# ============================================================ PART D

def part_d():
    files = sorted(f for f in os.listdir(CACHE) if f.endswith("_daily.csv"))
    recs = []
    for f in files:
        sym = f[:-len("_daily.csv")]
        s = load_close(sym, "daily")
        if not s or len(s) < 3:
            continue
        recs.append({"sym": sym, "n": len(s), "max_abs": max_abs_logret(s),
                     "age": age_days(s[-1][0], CACHE_AS_OF),
                     "flat": det_flat_run(s), "zero": det_zero_return_share(s),
                     "gran": det_granularity(s),
                     "flat_recent": det_flat_run(s[-505:]),
                     "zero_recent": det_zero_return_share(s[-505:])})
    rng = _rng("neigh")
    samp = rng.sample(recs, min(150, len(recs)))
    neigh = {}
    for r in samp:
        s = load_close(r["sym"], "daily")
        if len(s) > 120:
            neigh[r["sym"]] = det_neighbour(s)
    N = len(recs)

    def cnt(fn):
        return sum(1 for r in recs if fn(r))
    sens = {
        "N_daily_series": N,
        "history_floor": {str(v): cnt(lambda r, v=v: r["n"] < v) for v in (252, 504, 756, 1008, 2520)},
        "seam_bound": {str(v): cnt(lambda r, v=v: r["max_abs"] > v) for v in (1.0, 1.5, 2.0, 3.0, 4.0)},
        "stale_days": {str(v): cnt(lambda r, v=v: r["age"] is not None and r["age"] > v)
                       for v in (3, 7, 14, 30, 60, 365)},
        "flat_run": {str(v): cnt(lambda r, v=v: r["flat"] > v) for v in (3, 5, 10, 20)},
        "zero_return_share": {str(v): cnt(lambda r, v=v: r["zero"] > v) for v in (0.05, 0.1, 0.2, 0.4)},
        "granularity_p5": {str(v): cnt(lambda r, v=v: r["gran"] > v) for v in (0.001, 0.005, 0.01, 0.05)},
        "flat_run_last504": {str(v): cnt(lambda r, v=v: r["flat_recent"] > v) for v in (3, 5, 10)},
        "zero_share_last504": {str(v): cnt(lambda r, v=v: r["zero_recent"] > v) for v in (0.05, 0.1, 0.2)},
        "neighbour_any_flag_sample": {"sampled": len(neigh),
                                      "flagged": sum(1 for v in neigh.values() if v > 0)},
    }
    clock = {}
    for iv, suf in (("15m", "15m"), ("1h", "1h")):
        fs = sorted(f for f in os.listdir(CACHE) if f.endswith(f"_{suf}.csv"))
        rng2 = _rng("clock", iv)
        fs = rng2.sample(fs, min(200, len(fs)))
        shares, phases, ages = [], [], collections.Counter()
        for f in fs:
            ss = load_close(f[:-len(f"_{suf}.csv")], suf)
            if ss and len(ss) > 100:
                shares.append(det_clock_aligned(ss[-5000:], iv))
                phases.append(det_phase_consistency(ss[-5000:], iv))
                a = age_days(ss[-1][0], CACHE_AS_OF)
                ages["<=1d" if a <= 1 else "2-3d" if a <= 3 else "4-30d" if a <= 30
                     else ">30d"] += 1
        clock[iv] = {"sampled": len(shares),
                     "phase_consistent_ge_0.95": sum(1 for x in phases if x >= 0.95),
                     "phase_lt_0.8": sum(1 for x in phases if x < 0.8),
                     "age_vs_2026-10-08": dict(ages),
                     "aligned_ge_0.99": sum(1 for x in shares if x >= 0.99),
                     "aligned_lt_0.5": sum(1 for x in shares if x < 0.5),
                     "median_share": round(statistics.median(shares), 3) if shares else None}
    # 4h made the way market_data.py makes it (`hourly[k-1::k]`) from REAL
    # 1h caches: how many come out on more than one phase
    fs = sorted(f for f in os.listdir(CACHE) if f.endswith("_1h.csv"))
    fs = _rng("stride4h").sample(fs, min(200, len(fs)))
    st = []
    for f in fs:
        ss = load_close(f[:-len("_1h.csv")], "1h")
        if ss and len(ss) > 400:
            st.append(det_phase_consistency(ss[3::4], "4h"))
    clock["4h_from_1h_stride"] = {"sampled": len(st),
                                  "phase_consistent_ge_0.95": sum(1 for x in st if x >= 0.95),
                                  "phase_lt_0.5": sum(1 for x in st if x < 0.5),
                                  "median": round(statistics.median(st), 3) if st else None}
    sens["intraday_clock_alignment_last5000"] = clock
    _write("D_sensitivity.json", {"sensitivity": sens, "as_of": CACHE_AS_OF})
    return sens


# ============================================================ PART E

def classify_screening(s):
    s = str(s or "")
    u = s.upper()
    if not s or s == "None":
        return "NO_RECORD"
    if "UNREVIEWED" in u or "NO FUNCTION SCREEN" in u:
        return "UNREVIEWED_ADMITTED"
    if "NEEDS_LOOKTHROUGH" in u:
        return "NEEDS_LOOKTHROUGH"
    if "FAIL" in u:
        return "FAIL"
    if "PASS" in u or "DJIM MEMBER" in u or "SHARIAH" in u or "AUTO-ADMITTED" in u:
        return "PASS"
    return "OTHER"


def part_e():
    import yaml
    from adaptive_apex.prospecting.creation_universe_sync import merge_universes
    hand = yaml.safe_load(open(os.path.join(ROOT, "config", "instrument_universe.yaml"), encoding="utf-8"))
    from adaptive_apex.prospecting import universe_files as _UF      # R-CL244-5: under data/
    syn = yaml.safe_load(open(_UF.machine_path(_UF.SYNCED, ROOT), encoding="utf-8"))
    dis = yaml.safe_load(open(_UF.machine_path(_UF.DISCOVERED, ROOT), encoding="utf-8"))
    uni = merge_universes(merge_universes(hand, syn), dis)
    by_cls = {}
    sym_class = {}
    for cls, rows in uni.items():
        c = collections.Counter()
        for r in rows:
            k = classify_screening(r.get("screening"))
            c[k] += 1
            sym_class[r.get("symbol")] = (cls, k)
        by_cls[cls] = dict(c)
    # what the loop actually judged, by screening state
    judged_state = collections.Counter()
    seen = set()
    for f in ("bg_failures.jsonl", "bg_passes.jsonl"):
        for l in open(os.path.join(ROOT, "data", "loop_state", f), encoding="utf-8"):
            if l.strip():
                r = json.loads(l)
                if r["instrument"] in seen:
                    continue
                seen.add(r["instrument"])
                judged_state[sym_class.get(r["instrument"], ("?", "NOT_IN_MERGED"))[1]] += 1
    # the eligibility registry and the screening register, for contrast
    reg = [json.loads(l) for l in open(os.path.join(ROOT, "data", "compliance",
                                                    "screening_register.jsonl"), encoding="utf-8") if l.strip()]
    last = {}
    for r in reg:
        last[r["instrument"]] = r["verdict"]
    by_suffix = collections.Counter()
    for k, v in last.items():
        by_suffix[(k.split(".")[-1] if "." in k else "bare", v)] += 1
    try:
        from adaptive_apex.compliance.eligibility_registry import build_default_registry
        er = build_default_registry()
        er_n = len(getattr(er, "_records", {}) or {})
    except Exception as exc:
        er_n = f"{type(exc).__name__}: {exc}"[:120]
    res = {"merged_universe_by_class": by_cls,
           "merged_total": sum(sum(v.values()) for v in by_cls.values()),
           "judged_instruments_by_screening_state": dict(judged_state),
           "screening_register_latest_by_suffix": {f"{a}|{b}": n for (a, b), n in sorted(by_suffix.items())},
           "screening_register_instruments": len(last),
           "eligibility_registry_records": er_n}
    _write("E_tradeable.json", res)
    return res


def _write(name, obj):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True, default=str)
    print(f"wrote {name}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", default="ABCDE")
    a = ap.parse_args()
    for p in a.part:
        {"A": part_a, "B": part_b, "C": part_c, "D": part_d, "E": part_e}[p]()
