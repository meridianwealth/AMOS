r"""CL-41 — a per-strategy data-depth requirement composed BEFORE spawn: the
prototype, its census on the estate's own cache and stores, and its break test.

    py -3.14 scripts/mc_cl41_required_depth.py [--seed 20261009] [--reps 2000]

RESEARCH RECORD. Nothing in the estate imports this file and no decision path
reads its artifact (`artifacts/cl41_required_depth_2026-10-09/`). The two
numbers it needs — the target Sharpe and the trial cap — are Hussain's
rulings (CL-41's own row); every option is MEASURED here and none is chosen.

THE GAP (R3), NAMED BEFORE THE BUILD
====================================
Before a cell spawns, the loop asks two depth questions and both are blind to
what the strategy is: a duration floor (`hunt_floor_bars`, 504 daily bars'
worth at every interval — X18/R7, addendum 493) and a pilot window sized in
FLIPS (CL-37). MinTRL is asked only AFTER the run, on the observed Sharpe;
MinBTL exists nowhere in library code; §46.9's regime-window term is computed
for a UNIVERSE (`compliance/shortlist.py`), never at a strategy's own holding
period. So whether a cell can EVER certify an edge worth having is unknown
until its trial has been spent — and §18 makes every spent trial permanent
(k_eff is monotonic, never reset).

WHAT THE PROTOTYPE DOES (`required_depth`)
=========================================
From (bar size, the family's measured holding period and round-trip rate on
this instrument, the measured lag-1 autocorrelation, the trials already spent
on this instrument, a TARGET Sharpe) and nothing else, it states — in
CALENDAR years, the unit MinTRL is invariant in (R-F18-1):

  D1  the holdout span at which the DOOR AS BUILT (R-CL-15: PSR >= 0.95 at
      threshold 0, iid) passes a true target-Sharpe edge with probability
      0.50 (BLdP's MinTRL evaluated ex ante — the 50% line is MinTRL's own
      definition) and 0.80 (§18's ruled power bar);
  D1h the same with the threshold ALSO serial-correlation corrected (Lo 2002),
      i.e. what the truth needs, beside what the door will do;
  D2  §46.9's "20 non-overlapping regime windows, each at least 10 times the
      strategy holding period", at THIS strategy's holding period, on the
      development span (the holdout is 25%, §46.9);
  D3  the ruled 30-trade pilot window in COMPLETED ROUND TRIPS (CL-37's unit);
  D4  the MinBTL trial cap: the most configurations this instrument's
      development span supports before the best of that many zero-edge
      configurations is EXPECTED to show the target Sharpe (Bailey, Borwein,
      López de Prado & Zhu 2014, via the estate's own `expected_max_sharpe`).

And a TIER, using the architecture's own consequences rather than a new one:
CONFIRMATORY (power >= 0.80 at the target, §18), EXPLORATORY (§18: may be
registered, carries no confirmatory weight; §46.9 shortfalls are WAIVERS with
a stated consequence), PARK (a true target edge fails the door more often than
it passes, or the pilot window does not fit, or the trial cap is spent) —
parked cells carry their shortfall and the CL-54 route that reaches it.

Seeded and deterministic: no clock is read; the date is a constant.
"""
from __future__ import annotations

import argparse
import ast
import datetime as _dt
import hashlib
import json
import math
import pathlib
import re
import sys
from collections import Counter, OrderedDict, defaultdict

import numpy as np
from scipy.stats import norm

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research.deflated_sharpe import (  # noqa: E402
    expected_max_sharpe, minimum_track_record_length)
from adaptive_apex.research.pilot_test import round_trips  # noqa: E402
from adaptive_apex.research.sufficiency_attribution import (  # noqa: E402
    instruments_for_sharpe_multiple)
import scripts.run_specifications as rs  # noqa: E402

RUN_ON = "2026-10-09"
OUT = REPO / "artifacts" / "cl41_required_depth_2026-10-09"
STATE = REPO / "data" / "loop_state"
CACHE = REPO / "data" / "cache"

#: R-CL-15 / MINTRL_CONFIDENCE: the door's one-sided 0.95. Not a choice.
Z_DOOR = norm.ppf(0.95)
#: §18: "Where detection_power is below 0.80 the hypothesis may be registered
#: only as exploratory". Ruled (ARCH-06 v1.6 §18), not chosen here.
POWER_CONFIRM = 0.80
#: MinTRL's own definition: the length at which an OBSERVED Sharpe equal to the
#: target is significant — i.e. 50% power at a true target edge. Not chosen.
POWER_PARK = 0.50
#: §46.9, quoted by `compliance/shortlist.py` (each constant cites §46).
HOLDOUT_FRACTION = 0.25
REGIME_WINDOWS = 20
WINDOW_TO_HOLD = 10
#: The loop's ruled pilot floor (`MIN_TRADES`, loop_background.py).
MIN_TRADES = 30

#: SESOI candidates DERIVED under addendum 624 by `scripts/derive_cl65_sesoi.py`
#: (artifact `artifacts/derive_cl65_sesoi.json`) at GBP 10,000 per venue
#: (Hussain, 2026-10-09), one year of evidence (n 252). Owed to Hussain, NOT
#: ruled: shown as an OPTION only. Kraken at 30% vol; IBKR FX at 10%, IBKR
#: equity at 30% — the vol class is an a-priori assignment, stated.
SESOI_10K = {"kraken": 0.145, "ibkr_fx": 0.471, "ibkr_equity": 0.684}

TARGET_OPTIONS = ("SESOI@10k", 0.25, 0.50, 0.75, 1.00, 1.50)


def log(msg, _buf=[]):
    print(msg, flush=True)
    _buf.append(msg)
    return _buf


# ----------------------------------------------------------------- the prototype
def lo_kappa(rho1: float) -> float:
    """Long-run variance inflation of a mean under AR(1) at lag-1 rho
    (Lo 2002 §III's correction in its large-q limit; grade A for the form)."""
    rho1 = max(min(rho1, 0.95), -0.95)
    return (1.0 + rho1) / (1.0 - rho1)


def door_power(sr_ann: float, holdout_years: float, kappa: float = 1.0) -> float:
    """P(the door as built passes) for a TRUE annual Sharpe on a holdout of
    this many calendar years. The door's statistic is SR_hat*sqrt(T-1) against
    z_0.95 with an iid variance; under serial correlation the statistic's
    variance is kappa, which the door does not know."""
    if holdout_years <= 0:
        return 0.0
    return float(norm.cdf((sr_ann * math.sqrt(holdout_years) - Z_DOOR)
                          / math.sqrt(kappa)))


def holdout_years_for(sr_ann: float, power: float, kappa: float = 1.0,
                      honest: bool = False) -> float:
    """The holdout span (calendar years) for `power` at a true `sr_ann`.
    honest=False: the door as built (iid threshold). honest=True: the
    threshold also HAC-corrected — what the truth needs."""
    zp = norm.ppf(power)
    if honest:
        return kappa * ((Z_DOOR + zp) / sr_ann) ** 2
    return ((Z_DOOR + zp * math.sqrt(kappa)) / sr_ann) ** 2


def detectable_sr(holdout_years: float, power: float, kappa: float = 1.0) -> float:
    """The inverse: the smallest true annual Sharpe the door passes with
    `power` on this holdout span."""
    if holdout_years <= 0:
        return math.inf
    return (Z_DOOR + norm.ppf(power) * math.sqrt(kappa)) / math.sqrt(holdout_years)


def emax(n: int) -> float:
    """E[max] of n zero-edge unit-variance Sharpe estimates — the estate's own
    `expected_max_sharpe` (Bailey & López de Prado eq. 1); 0 at n = 1."""
    if n <= 1:
        return 0.0
    return expected_max_sharpe(trials=n, trial_sr_variance=1.0)


def minbtl_cap(dev_years: float, sr_bar: float, ceiling: int = 100000) -> int:
    """MinBTL turned round: the most configurations a development span of
    `dev_years` supports before the best of them is EXPECTED to show an annual
    Sharpe of `sr_bar` with no edge (BBLZ 2014, Theorem 2, in years)."""
    if dev_years <= 0:
        return 1
    bound = sr_bar * math.sqrt(dev_years)
    lo, hi = 1, 2
    while hi < ceiling and emax(hi) <= bound:
        lo, hi = hi, hi * 2
    if hi >= ceiling:
        return ceiling
    while hi - lo > 1:                       # emax is increasing in n
        mid = (lo + hi) // 2
        if emax(mid) <= bound:
            lo = mid
        else:
            hi = mid
    return lo


def required_depth(*, span_years: float, bars_per_year: float,
                   holding_bars: float | None, trips_per_bar: float | None,
                   rho1: float, target_sr: float, trials_spent: int,
                   pilot_feasible: bool | None = None,
                   kappa: float | None = None, cap_span: str = "holdout") -> dict:
    """The composed requirement and the tier. Calendar years throughout.
    `kappa` is the long-run variance ratio of the strategy's own P&L where it
    was MEASURED (VR at q = 20, see `measure_family`); absent, Lo's AR(1)
    closed form from rho1 stands in."""
    kappa = lo_kappa(rho1) if kappa is None else min(max(kappa, 0.5), 3.0)
    hy = span_years * HOLDOUT_FRACTION
    dy = span_years * (1 - HOLDOUT_FRACTION)
    d1_50 = holdout_years_for(target_sr, POWER_PARK, kappa) / HOLDOUT_FRACTION
    d1_80 = holdout_years_for(target_sr, POWER_CONFIRM, kappa) / HOLDOUT_FRACTION
    d1h_80 = holdout_years_for(target_sr, POWER_CONFIRM, kappa, honest=True) / HOLDOUT_FRACTION
    d2 = d3 = None
    if holding_bars:
        d2 = REGIME_WINDOWS * WINDOW_TO_HOLD * holding_bars / bars_per_year / (1 - HOLDOUT_FRACTION)
    if trips_per_bar:
        d3 = MIN_TRADES / trips_per_bar / bars_per_year / (1 - HOLDOUT_FRACTION)
    p_door = door_power(target_sr, hy, kappa)
    # MinBTL on the span where the SELECTION happens. BBLZ state it for the
    # in-sample (development) span; in this loop the cells that survive are
    # the ones that pass the HOLDOUT, read once per cell — so across the cells
    # of one instrument the holdout is where the best-of-N is taken (S4).
    cap = minbtl_cap(hy if cap_span == "holdout" else dy, target_sr)
    cap_dev = minbtl_cap(dy, target_sr)
    cap_hold = minbtl_cap(hy, target_sr)
    if pilot_feasible is None and d3 is not None:
        pilot_feasible = span_years >= d3
    waivers = []
    if d2 is not None and span_years < d2:
        waivers.append("regime_windows@holding_period")
    waivers.append("volatility_cycles: UNMEASURABLE (no definition; §46.9 last para)")
    if pilot_feasible is False:
        tier, why = "PARK", "pilot window (30 round trips) does not fit the dev span"
    elif p_door < POWER_PARK:
        tier, why = "PARK", "a true target edge fails the door more often than it passes"
    elif trials_spent + 1 > cap:
        tier, why = "PARK", "MinBTL trial cap spent on this instrument"
    elif p_door >= POWER_CONFIRM:
        tier, why = "CONFIRMATORY", "power >= 0.80 at the target (§18)"
    else:
        tier, why = "EXPLORATORY", "0.50 <= power < 0.80 at the target (§18 exploratory)"
    m_cal = d1_50 / span_years if span_years > 0 else math.inf
    return {"tier": tier, "why": why, "door_power_at_target": round(p_door, 4),
            "detectable_sr_50": round(detectable_sr(hy, POWER_PARK, kappa), 4),
            "detectable_sr_80": round(detectable_sr(hy, POWER_CONFIRM, kappa), 4),
            "years_D1_50": round(d1_50, 2), "years_D1_80": round(d1_80, 2),
            "years_D1h_80": round(d1h_80, 2),
            "years_D2_469": None if d2 is None else round(d2, 2),
            "years_D3_pilot": None if d3 is None else round(d3, 2),
            "trial_cap_minbtl": cap, "trial_cap_dev": cap_dev,
            "trial_cap_holdout": cap_hold, "trials_spent": trials_spent,
            "waivers": waivers,
            "route_calendar_multiple": round(m_cal, 2),
            "route_breadth_K_rho0.3": instruments_for_sharpe_multiple(
                max(math.sqrt(m_cal), 1.0), 0.3) if m_cal < math.inf else None}


# ----------------------------------------------------------------- estate inputs
def effect_family_map() -> dict:
    """`EFFECTS` read from loop_background.py by AST — importing the loop would
    start its module-level machinery."""
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", None) == "EFFECTS" for t in node.targets):
            return dict(ast.literal_eval(node.value))
    raise SystemExit("EFFECTS not found in loop_background.py")


def _first_last(path: pathlib.Path):
    with open(path, "rb") as fh:
        fh.readline()
        first = fh.readline().decode().split(",")[0]
        fh.seek(0, 2)
        size = fh.tell()
        fh.seek(max(0, size - 4096))
        last = [ln for ln in fh.read().decode(errors="ignore").splitlines() if ln.strip()][-1]
    return first, last.split(",")[0]


def _date(s):
    return _dt.datetime.fromisoformat(s.strip()[:16].replace(" ", "T") if " " in s else s.strip()[:10])


def census_spans() -> dict:
    """(symbol, interval) -> span facts, from the loop's own trusted-prefix
    record (which file, how many bars kept) and that file's first/last date."""
    rd = json.loads((STATE / "bg_trusted_prefix.json").read_text())["readings"]
    out = {}
    for key in sorted(rd):
        v = rd[key]
        f = CACHE / v["data_file"]
        if not f.exists():
            continue
        try:
            a, b = _first_last(f)
            yrs = (_date(b) - _date(a)).days / 365.25
        except Exception:
            continue
        if yrs <= 0:
            continue
        bars_file = v["bars_in"] * v.get("factor", 1)
        bpy = (v["bars_in"]) / yrs
        kept_years = v["bars_kept"] / bpy
        sym, iv = v["symbol"], v["interval"]
        prev = out.get((sym, iv))
        if prev is None or kept_years > prev["years"]:
            out[(sym, iv)] = {"years": kept_years, "bpy": bpy, "file": v["data_file"],
                              "factor": v.get("factor", 1), "bars": v["bars_kept"],
                              "file_bars": bars_file}
    return out


def venue_class(sym: str) -> str:
    if sym.endswith(".CC"):
        return "kraken"
    if sym.endswith(".FOREX"):
        return "ibkr_fx"
    return "ibkr_equity"


def target_for(option, sym):
    return SESOI_10K[venue_class(sym)] if option == "SESOI@10k" else float(option)


def load_series(fname: str, factor: int, tail: int | None = None):
    rows = []
    with open(CACHE / fname, encoding="utf-8") as fh:
        next(fh)
        for ln in fh:
            p = ln.rstrip().split(",")
            if len(p) < 2 or not p[1]:
                continue
            try:
                rows.append((p[0], float(p[1])))
            except ValueError:
                continue
    if factor > 1:
        rows = rows[factor - 1::factor]
    if tail:
        rows = rows[-tail:]
    return [r for r in rows if r[1] > 0]


def measure_family(series, family):
    """The family's PRE-REGISTERED candidate on one series: completed round
    trips per bar (CL-37's unit, `pilot_test.round_trips`), holding period
    (in-market bars per opened trip) and the lag-1 autocorrelation of its
    per-bar P&L."""
    fn = rs.SINGLE[family]
    cand = rs.GRIDS[family][1]
    pos, seq = 0, []
    for i in range(rs.WARMUP, len(series)):
        pos = fn(series, i, cand, pos)
        seq.append(pos)
    if len(seq) < 50:
        return None
    opened, completed = round_trips(seq)
    inmkt = sum(1 for p in seq if p)
    rets = [math.log(series[rs.WARMUP + k][1] / series[rs.WARMUP + k - 1][1])
            * (1 if seq[k - 1] else 0) for k in range(1, len(seq))]
    r = np.array(rets)
    rho = float(np.corrcoef(r[:-1], r[1:])[0, 1]) if r.std() > 0 and inmkt > 2 else 0.0
    vr = None
    q = 20
    if r.std() > 0 and len(r) > 10 * q:
        agg = np.add.reduceat(r[: len(r) // q * q], np.arange(0, len(r) // q * q, q))
        vr = float(agg.var(ddof=1) / (q * r.var(ddof=1)))
    return {"tpb": completed / len(seq), "hold": (inmkt / opened) if opened else None,
            "rho1": 0.0 if math.isnan(rho) else rho, "vr20": vr, "bars": len(seq)}


def family_profiles(spans, fam_names, per_iv=10, tail=6000):
    """Measured on a deterministic stride sample per interval (stated limit):
    median round trips/bar, holding bars and rho1 per (family, interval)."""
    by_iv = defaultdict(list)
    for (sym, iv), v in sorted(spans.items()):
        by_iv[iv].append((sym, v))
    prof = {}
    raw = defaultdict(list)
    for iv, lst in sorted(by_iv.items()):
        step = max(1, len(lst) // per_iv)
        sample = lst[::step][:per_iv]
        for sym, v in sample:
            try:
                s = load_series(v["file"], v["factor"], tail=tail)
            except Exception:
                continue
            if len(s) < rs.WARMUP + 300:
                continue
            for fam in fam_names:
                try:
                    m = measure_family(s, fam)
                except Exception:
                    m = None
                if m:
                    raw[(fam, iv)].append(m)
    for k, ms in raw.items():
        tp = sorted(m["tpb"] for m in ms)
        ho = sorted(m["hold"] for m in ms if m["hold"])
        rh = sorted(m["rho1"] for m in ms)
        vr = sorted(m["vr20"] for m in ms if m["vr20"] is not None)
        prof[k] = {"n": len(ms), "tpb_med": tp[len(tp) // 2],
                   "hold_med": ho[len(ho) // 2] if ho else None,
                   "rho1_med": rh[len(rh) // 2],
                   "rho1_p90": rh[int(0.9 * (len(rh) - 1))],
                   "vr20_med": vr[len(vr) // 2] if vr else None,
                   "vr20_p90": vr[int(0.9 * (len(vr) - 1))] if vr else None}
    return prof


def progress_cells(effmap):
    """Every progress row in FILE ORDER (the loop appends chronologically), as
    (sym, family, interval, cell, outcome)."""
    out = []
    with open(STATE / "bg_progress.jsonl", encoding="utf-8") as fh:
        for ln in fh:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            parts = str(r.get("cell", "")).split("|")
            if len(parts) < 2:
                continue
            sym, eff = parts[0], parts[1]
            iv = parts[2][1:] if len(parts) > 2 and parts[2].startswith("@") else "1d"
            fam = r.get("family") or effmap.get(eff, eff)
            out.append((sym, fam, iv, r["cell"], r.get("outcome", "")))
    return out


#: Outcomes that consumed the cell's DEVELOPMENT data on PERFORMANCE — a
#: selection trial in BBLZ's/AHM's sense. "infeasible window" read turnover,
#: not performance; data gates read nothing. Stated, a-priori classification.
TRIAL_OUTCOMES = ("toll gate", "screen", "pilot", "judged", "holdout discipline",
                  "cost abstain", "hunt-config")


def is_trial(outcome: str) -> bool:
    return outcome.startswith(TRIAL_OUTCOMES)


# ----------------------------------------------------------------- simulation kit
def bases_from_cache():
    """Daily log returns of six liquid real series, standardised — the
    bootstrap pools (block bootstrap keeps their tails and clustering)."""
    names = ["SPY_US_daily.csv", "BTC-USD_CC_daily.csv", "EURUSD_FOREX_daily.csv",
             "AMD_US_daily.csv", "XAUUSD_FOREX_daily.csv", "GBPUSD_FOREX_daily.csv"]
    # MXNZAR was the first sixth base and was DROPPED on the first run: its
    # standardised daily returns carry a kurtosis of ~7,100 (one quantised
    # print, the series R-F18 names) — a noise generator, not a market.
    out = []
    for n in names:
        if not (CACHE / n).exists():
            continue
        s = load_series(n, 1)
        p = np.array([v for _, v in s])
        r = np.diff(np.log(p))
        r = r[np.isfinite(r)]
        r = (r - r.mean()) / r.std()
        out.append(r)
    return out


def boot(rng, base, n, block=20):
    """Block bootstrap; block=1 keeps the real MARGINAL (tails) and drops
    all dependence — the iid world the door's variance assumes."""
    k = n // block + 1
    starts = rng.integers(0, len(base) - block, size=k)
    idx = (starts[:, None] + np.arange(block)[None, :]).ravel()[:n]
    return base[idx]


def door_vec(H):
    """The loop's door, vectorised: per-bar Sharpe (ddof 1), population skew
    and NON-excess kurtosis, MinTRL at threshold 0 and 0.95; Sharpe <= 0 is
    'never'. Checked against the estate's own function below (I0)."""
    n = H.shape[1]
    m = H.mean(1)
    sd1 = H.std(1, ddof=1)
    sr = np.divide(m, sd1, out=np.zeros_like(m), where=sd1 > 0)
    c = H - m[:, None]
    v0 = (c ** 2).mean(1)
    sk = (c ** 3).mean(1) / np.where(v0 > 0, v0 ** 1.5, 1)
    ku = (c ** 4).mean(1) / np.where(v0 > 0, v0 ** 2, 1)
    V = 1 - sk * sr + (ku - 1) / 4 * sr ** 2
    with np.errstate(divide="ignore", invalid="ignore"):
        mintrl = 1 + V * (Z_DOOR / sr) ** 2
    return (sr > 0) & (V > 0) & (n >= mintrl), sr, sk, ku


def worlds(rng, bases, reps, n, sr_ann, bpy=252, rho=0.0, block=20):
    out = np.empty((reps, n))
    for i in range(reps):
        e = boot(rng, bases[i % len(bases)], n, block)
        if rho:
            x = np.empty(n)
            x[0] = e[0]
            for t in range(1, n):
                x[t] = rho * x[t - 1] + math.sqrt(1 - rho * rho) * e[t]
            e = x
        out[i] = e + sr_ann / math.sqrt(bpy)
    return out


# ----------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261009)
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--skip-profiles", action="store_true")
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    OUT.mkdir(parents=True, exist_ok=True)
    res = OrderedDict(seed=a.seed, reps=a.reps, run_on=RUN_ON,
                      status="RESEARCH RECORD — no decision path reads it")
    verdicts = OrderedDict()

    # ---------------- 0. the prototype on its own, per bar size (calendar invariance)
    log("== 0. required_depth: the requirement in calendar years is invariant to bar size")
    inv = {}
    for iv, bpy in (("1d", 252), ("4h", 6 * 252), ("1h", 24 * 252), ("15m", 96 * 252)):
        rd = required_depth(span_years=10, bars_per_year=bpy, holding_bars=None,
                            trips_per_bar=None, rho1=0.0, target_sr=0.5,
                            trials_spent=0)
        inv[iv] = rd["years_D1_50"]
    spread = max(inv.values()) - min(inv.values())
    # PLANT P1: the bar-count unit (a fixed bar floor, the 504 shape): years
    # implied by "MinTRL in bars at the DAILY per-bar Sharpe" at each bar size
    plant_p1 = {iv: round(inv["1d"] * 252 / bpy, 3) for iv, bpy in
                (("1d", 252), ("4h", 6 * 252), ("1h", 24 * 252), ("15m", 96 * 252))}
    p1_red = (max(plant_p1.values()) - min(plant_p1.values())) > 0.5
    log(f"   D1(50%) years at SR 0.5: {inv}  spread {spread:.3g}  -> "
        f"{'GREEN' if spread < 1e-9 else 'RED'}")
    log(f"   plant P1 (bars as the unit): {plant_p1} -> {'RED' if p1_red else 'GREEN(!)'}")
    verdicts["I1_calendar_invariance"] = spread < 1e-9
    verdicts["P1_bar_unit_plant_red"] = p1_red
    table0 = []
    for s in (0.145, 0.25, 0.471, 0.5, 0.684, 0.75, 1.0, 1.5):
        table0.append({"target_sr": s,
                       "total_years_D1_50": round(holdout_years_for(s, 0.5) / HOLDOUT_FRACTION, 1),
                       "total_years_D1_80": round(holdout_years_for(s, 0.8) / HOLDOUT_FRACTION, 1),
                       "trial_cap_at_10y": minbtl_cap(7.5, s),
                       "trial_cap_at_30y": minbtl_cap(22.5, s)})
        log(f"   SR* {s:5.3f}: span for 50% {table0[-1]['total_years_D1_50']:6.1f}y, "
            f"80% {table0[-1]['total_years_D1_80']:6.1f}y; MinBTL cap at 10y span "
            f"{table0[-1]['trial_cap_at_10y']}, at 30y {table0[-1]['trial_cap_at_30y']}")
    res["prototype_table"] = table0
    # I4: the cap reproduces BBLZ's own worked figure — five years, an
    # expected-maximum bar of 1.0, "at most about 45" configurations (quoted
    # on CL-41's row; the Theorem is R-F18's grade-A read)
    c45 = minbtl_cap(5.0, 1.0)
    verdicts["I4_minbtl_reproduces_bblz_45"] = c45 == 45
    log(f"   I4 MinBTL cap at 5 years, bar 1.0: {c45} (BBLZ: about 45)")

    # ---------------- 1. census on the estate's cache
    log("== 1. census: spans per (instrument, interval) from the loop's trusted-prefix record")
    spans = census_spans()
    yrs_by_iv = defaultdict(list)
    for (sym, iv), v in spans.items():
        yrs_by_iv[iv].append(v["years"])
    cen = {}
    for iv, ys in sorted(yrs_by_iv.items()):
        ys.sort()
        q = lambda f: round(ys[int(f * (len(ys) - 1))], 2)
        cen[iv] = {"n": len(ys), "years_q10_q50_q90": [q(.1), q(.5), q(.9)],
                   "detectable_sr50_at_median": round(detectable_sr(q(.5) * HOLDOUT_FRACTION, .5), 3),
                   "detectable_sr80_at_median": round(detectable_sr(q(.5) * HOLDOUT_FRACTION, .8), 3)}
        log(f"   {iv:>3}: n {len(ys):4d}  years q10/q50/q90 {cen[iv]['years_q10_q50_q90']}  "
            f"door detects (50%/80%) SR {cen[iv]['detectable_sr50_at_median']}/"
            f"{cen[iv]['detectable_sr80_at_median']} at the median span")
    res["census_spans"] = cen

    effmap = effect_family_map()
    fam_names = sorted(set(effmap.values()))
    prof = {}
    if not a.skip_profiles:
        log("== 1b. family profiles (pre-registered candidate, stride sample of 10 per interval, last 6,000 bars)")
        prof = family_profiles(spans, fam_names)
        for (fam, iv), p in sorted(prof.items()):
            if iv == "1d":
                d2 = (REGIME_WINDOWS * WINDOW_TO_HOLD * p["hold_med"] / 252 / 0.75
                      if p["hold_med"] else None)
                log(f"   {fam:18s} {iv}: rt/bar {p['tpb_med']:.4f} hold {p['hold_med'] or 0:7.1f} bars "
                    f"rho1 {p['rho1_med']:+.3f} VR20 {p['vr20_med'] or 0:.2f} (p90 {p['vr20_p90'] or 0:.2f})  §46.9 D2 span "
                    f"{(d2 or 0):6.1f}y  pilot D3 {MIN_TRADES / max(p['tpb_med'],1e-9) / 252 / .75:6.1f}y  (n {p['n']})")
        res["family_profiles"] = {f"{k[0]}@{k[1]}": v for k, v in sorted(prof.items())}
        rh = [p["rho1_p90"] for p in prof.values()]
        res["rho1_p90_max"] = max(rh) if rh else None

    # ---------------- 2. the estate's populations, re-tiered
    log("== 2. populations from bg_progress.jsonl (file order) and bg_passes.jsonl")
    cells = progress_cells(effmap)
    last_out = OrderedDict()
    for sym, fam, iv, cell, o in cells:
        last_out.setdefault((sym, fam, iv), []).append(o)
    passes = []
    seen = set()
    for ln in open(STATE / "bg_passes.jsonl", encoding="utf-8"):
        if not ln.strip():
            continue
        r = json.loads(ln)
        k = (r["instrument"], r["family"], r.get("interval", "1d"))
        if k not in seen:
            seen.add(k)
            passes.append(k)
    pops = {
        "infeasible_window": [b for b, os_ in last_out.items()
                              if "infeasible window ex ante" in os_],
        "judged": [b for b, os_ in last_out.items() if any(o.startswith("judged") for o in os_)],
        "spent_trial": [b for b, os_ in last_out.items() if any(is_trial(o) for o in os_)],
        "passes": passes,
    }
    rows_inf = sum(1 for c in cells if c[4] == "infeasible window ex ante")
    log(f"   infeasible rows {rows_inf} over {len(pops['infeasible_window'])} distinct cells; "
        f"judged cells {len(pops['judged'])}; trial-spending cells {len(pops['spent_trial'])}; "
        f"passes {len(passes)}")
    res["populations"] = {k: len(v) for k, v in pops.items()}
    res["populations"]["infeasible_rows"] = rows_inf

    # the duration-floor kills (X18/R7: "gate: N bars < F", F = 2 years of bars):
    # what target Sharpe would the composed rule need before any of them spawns?
    # (these rows key the cell as the bare series, e.g. "TON-USD.CC" or
    # "SYM|@1h", so they are read from the raw store, not `progress_cells`)
    fl = {}
    with open(STATE / "bg_progress.jsonl", encoding="utf-8") as fh:
        for ln in fh:
            if '"gate: ' not in ln:
                continue
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            mm = re.match(r"gate: (\d+) bars < (\d+)", r.get("outcome", ""))
            if mm:
                fl[r["cell"]] = 2.0 * int(mm.group(1)) / int(mm.group(2))
    if fl:
        ds = sorted(detectable_sr(y * HOLDOUT_FRACTION, POWER_PARK) for y in fl.values() if y > 0)
        res["floor_kills"] = {"series": len(fl), "min_detectable_sr50": round(ds[0], 3),
                              "median_detectable_sr50": round(ds[len(ds) // 2], 3),
                              "spawnable_at_SR*<=1.5": sum(1 for d in ds if d <= 1.5)}
        log(f"   duration-floor kills: {len(fl)} series; the smallest target at which ANY "
            f"would spawn is SR* {ds[0]:.2f} (median {ds[len(ds)//2]:.2f}); spawnable at "
            f"SR* <= 1.5: {res['floor_kills']['spawnable_at_SR*<=1.5']}")

    # trials per instrument, in file order (nominal: every dated trial cell)
    trial_order = []
    seen_cells = set()
    for sym, fam, iv, cell, o in cells:
        if is_trial(o) and cell not in seen_cells:
            seen_cells.add(cell)
            trial_order.append((sym, fam, iv, cell))
    per_inst_total = Counter(t[0] for t in trial_order)
    per_inst_iv_total = Counter((t[0], t[2]) for t in trial_order)
    tq = sorted(per_inst_total.values())
    res["trials_per_instrument"] = {"instruments": len(tq), "q50": tq[len(tq) // 2],
                                    "q90": tq[int(.9 * (len(tq) - 1))], "max": tq[-1]}
    log(f"   nominal trial cells per instrument: median {tq[len(tq)//2]}, "
        f"q90 {tq[int(.9*(len(tq)-1))]}, max {tq[-1]} over {len(tq)} instruments")

    def prof_for(fam, iv):
        return prof.get((fam, iv)) or prof.get((fam, "1d"))

    # the count of trials spent on an instrument BEFORE each judged/pass cell
    first_trial_index = {}
    running = Counter()
    running_iv = Counter()
    before = {}
    before_iv = {}
    for sym, fam, iv, cell in trial_order:
        b = (sym, fam, iv)
        if b not in before:
            before[b] = running[sym]
            before_iv[b] = running_iv[(sym, iv)]
        running[sym] += 1
        running_iv[(sym, iv)] += 1

    def tier_of(b, option, cap_mode):
        sym, fam, iv = b
        sp = spans.get((sym, iv))
        if sp is None:
            return "NO_SPAN"
        p = prof_for(fam, iv) or {}
        tgt = target_for(option, sym)
        spent = 0
        if cap_mode.startswith("instrument_interval"):
            spent = before_iv.get(b, 0)
        elif cap_mode.startswith("instrument"):
            spent = before.get(b, 0)
        rd = required_depth(span_years=sp["years"], bars_per_year=sp["bpy"],
                            holding_bars=p.get("hold_med"), trips_per_bar=p.get("tpb_med"),
                            rho1=max(p.get("rho1_med", 0.0), 0.0), target_sr=tgt,
                            trials_spent=spent if cap_mode != "none" else -10 ** 9,
                            pilot_feasible=(False if b in infeasible_set else True),
                            cap_span=("dev" if cap_mode.endswith("dev") else "holdout"))
        return rd["tier"], rd

    infeasible_set = set(pops["infeasible_window"])
    flips = OrderedDict()
    for option in TARGET_OPTIONS:
        for cap_mode in ("none", "instrument_holdout", "instrument_dev",
                         "instrument_interval_holdout"):
            key = f"SR*={option}|cap={cap_mode}"
            row = {}
            for pname in ("infeasible_window", "spent_trial", "judged", "passes"):
                c = Counter()
                for b in pops[pname]:
                    t = tier_of(b, option, cap_mode)
                    c[t if isinstance(t, str) else t[0]] += 1
                row[pname] = dict(c)
            if cap_mode in ("none", "instrument_holdout"):
                row["passes_detail"] = {f"{b[0]}|{b[1]}|{b[2]}": tier_of(b, option, cap_mode)[0]
                                        for b in pops["passes"]}
            flips[key] = row
            if not cap_mode.startswith("instrument_interval"):
                log(f"   {key:42s} spent {row['spent_trial']}  judged {row['judged']}  passes {row['passes']}")
    res["flips"] = flips

    # THE SPLIT (the session's proposal, not a ruling): the two jobs one
    # target was doing, given two numbers. PARK at a CEILING (a true edge of
    # that size fails the door more often than it passes, so a pass here would
    # need an implausibly large edge); CONFIRMATORY at the REGISTERED effect
    # (§18 power 0.80 at the capital-tied SESOI). Trial cap on the holdout span.
    split = OrderedDict()
    for ceiling in (1.0, 1.5):
        for cap_bar in ("ceiling", "SESOI@10k"):
            key = f"park@{ceiling}|confirm@SESOI@10k|cap@{cap_bar}"
            row = {}
            for pname in ("infeasible_window", "spent_trial", "judged", "passes"):
                c = Counter()
                for b in pops[pname]:
                    sym, fam, iv = b
                    sp = spans.get((sym, iv))
                    if sp is None:
                        c["NO_SPAN"] += 1
                        continue
                    p = prof_for(fam, iv) or {}
                    k = lo_kappa(max(p.get("rho1_med", 0.0), 0.0))
                    hy = sp["years"] * HOLDOUT_FRACTION
                    sesoi = SESOI_10K[venue_class(sym)]
                    bar = ceiling if cap_bar == "ceiling" else sesoi
                    if b in infeasible_set or door_power(ceiling, hy, k) < POWER_PARK \
                            or before.get(b, 0) + 1 > minbtl_cap(hy, bar):
                        c["PARK"] += 1
                    elif door_power(sesoi, hy, k) >= POWER_CONFIRM:
                        c["CONFIRMATORY"] += 1
                    else:
                        c["EXPLORATORY"] += 1
                row[pname] = dict(c)
            split[key] = row
            log(f"   SPLIT {key:44s} spent {row['spent_trial']}  judged {row['judged']}  passes {row['passes']}")
    res["split_proposal"] = split

    # remedy routes for the parked judged cells (CL-54), at SR* 0.5 and 1.0
    routes = {}
    for option in (0.5, 1.0):
        cm, kb = [], []
        for b in pops["judged"]:
            t = tier_of(b, option, "none")
            if isinstance(t, tuple) and t[0] == "PARK":
                cm.append(t[1]["route_calendar_multiple"])
                kb.append(t[1]["route_breadth_K_rho0.3"])
        cm.sort()
        reach = [k for k in kb if k is not None]
        routes[str(option)] = {
            "parked": len(cm),
            "calendar_multiple_q25_q50_q75": [round(cm[int(f * (len(cm) - 1))], 2) for f in (.25, .5, .75)] if cm else None,
            "breadth_reachable_at_rho0.3": len(reach),
            "breadth_K_median": sorted(reach)[len(reach) // 2] if reach else None}
        log(f"   routes at SR* {option}: {routes[str(option)]}")
    res["routes_for_parked_judged"] = routes

    # the passes, one line each, at the recommended pair
    res["passes_required_depth"] = {}
    for b in pops["passes"]:
        sp = spans.get((b[0], b[2]))
        p = prof_for(b[1], b[2]) or {}
        if not sp:
            continue
        rd = required_depth(span_years=sp["years"], bars_per_year=sp["bpy"],
                            holding_bars=p.get("hold_med"), trips_per_bar=p.get("tpb_med"),
                            rho1=max(p.get("rho1_med", 0.0), 0.0), target_sr=0.5,
                            trials_spent=before.get(b, 0), pilot_feasible=True)
        rd["span_years"] = round(sp["years"], 1)
        res["passes_required_depth"]["|".join(b)] = rd
        log(f"   pass {b[0]:13s} {b[1]:17s} span {sp['years']:5.1f}y  detect50/80 "
            f"{rd['detectable_sr_50']:.2f}/{rd['detectable_sr_80']:.2f}  D2 {rd['years_D2_469']}y  "
            f"trials before {rd['trials_spent']} cap(hold/dev)@0.5 {rd['trial_cap_holdout']}/{rd['trial_cap_dev']}  -> {rd['tier']}")

    # ---------------- 3. break tests by simulation
    bases = bases_from_cache()
    log(f"== 3. break tests (block bootstrap of {len(bases)} real daily series, block 20)")
    R = a.reps

    # I0: the vectorised door equals the estate's own MinTRL on a sample
    W = worlds(rng, bases, 200, 750, 0.8)
    pv, sr, sk, ku = door_vec(W)
    agree = 0
    for i in range(200):
        if sr[i] <= 0:
            ok = not pv[i]
        else:
            try:
                ok = (750 >= minimum_track_record_length(
                    sharpe=float(sr[i]), threshold=0.0, skewness=float(sk[i]),
                    kurtosis=float(ku[i]))) == bool(pv[i])
            except Exception:
                ok = not pv[i]
        agree += ok
    verdicts["I0_door_matches_estate"] = agree == 200
    log(f"   I0 vectorised door vs estate MinTRL: {agree}/200 agree")

    # I2 (model validity): with real MARGINALS and no dependence (block 1),
    # the analytic door power must predict the simulated door.
    spans_grid = (2, 3, 5, 8, 12, 20, 30)
    srs = (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0)
    pred_err = []
    for Y in (3, 8, 20):
        nh = int(Y * 252 * HOLDOUT_FRACTION)
        for s in (0.25, 0.5, 1.0):
            pr = float(door_vec(worlds(rng, bases, R, nh, s, block=1))[0].mean())
            pred_err.append(abs(pr - door_power(s, Y * HOLDOUT_FRACTION)))
    verdicts["I2_power_model_predicts_door_iid"] = max(pred_err) < 0.04
    log(f"   I2 analytic door power vs simulated door (real tails, no dependence): "
        f"max |err| {max(pred_err):.3f} -> {'GREEN' if max(pred_err) < 0.04 else 'RED'}")

    # S3a: REAL dependence (block 20) — each base's variance ratio of the
    # holdout t-statistic, and whether kappa = that ratio restores the model.
    s3a = {}
    errs_iid, errs_k = [], []
    for bi, base in enumerate(bases):
        nh = 504
        Wn = np.stack([boot(rng, base, nh) for _ in range(max(R, 1000))])
        tvar = float((Wn.mean(1) * math.sqrt(nh) / Wn.std(1, ddof=1)).var())
        for s in (0.5, 1.0):
            Ws = Wn + s / math.sqrt(252)
            pr = float(door_vec(Ws)[0].mean())
            e1 = abs(pr - door_power(s, 2.0, 1.0))
            e2 = abs(pr - door_power(s, 2.0, tvar))
            errs_iid.append(e1)
            errs_k.append(e2)
        s3a[f"base{bi}"] = {"t_stat_variance_ratio": round(tvar, 3)}
        log(f"     base {bi}: holdout t-statistic variance ratio {tvar:.2f} (1.00 iid)")
    # FINDING, not an invariant: on the estate's real dependence the iid
    # model's error is bounded, and a variance-ratio kappa did NOT improve it
    # on the first run (0.063 vs 0.046) — so VR is reported and NOT used.
    res["S3a_model_error_iid_vs_vr"] = [round(max(errs_iid), 4), round(max(errs_k), 4)]
    verdicts["I3a_iid_model_error_bounded_on_real_dependence"] = max(errs_iid) < 0.07
    log(f"   S3a door model error on real dependence: iid {max(errs_iid):.3f} vs "
        f"kappa=VR {max(errs_k):.3f}")
    res["S3a_real_dependence"] = s3a

    # S3b: AR(1) rho 0.2 on iid-marginal noise: the Lo closed form
    s3 = {}
    for s in (0.0, 0.5, 1.0):
        Wh = worlds(rng, bases, max(R, 1000), 504, s, rho=0.2, block=1)
        pr = float(door_vec(Wh)[0].mean())
        k = lo_kappa(0.2)
        s3[str(s)] = {"door_sim": round(pr, 4),
                      "pred_iid": round(door_power(s, 2.0, 1.0) if s else 0.05, 4),
                      "pred_lo_kappa": round(door_power(s, 2.0, k) if s else
                                             float(norm.cdf(-Z_DOOR / math.sqrt(k))), 4)}
        log(f"     AR(1) 0.2, s={s}: door {pr:.3f}  model iid {s3[str(s)]['pred_iid']:.3f}  "
            f"Lo kappa {s3[str(s)]['pred_lo_kappa']:.3f}")
    e_i = max(abs(v["door_sim"] - v["pred_iid"]) for v in s3.values())
    e_l = max(abs(v["door_sim"] - v["pred_lo_kappa"]) for v in s3.values())
    verdicts["I3b_lo_kappa_fits_ar1_door"] = e_l < 0.03
    verdicts["P5_iid_model_at_ar1_plant_red"] = e_i > 0.03
    res["S3b_ar1"] = s3

    # S1: false kills by the PARK line, on the estate's span distribution,
    # REAL dependence (block 20) — the door as it behaves on market-like P&L.
    s1 = {}
    for Y in spans_grid:
        nh = int(Y * 252 * HOLDOUT_FRACTION)
        for s in srs:
            s1[f"{Y}y|{s}"] = float(door_vec(worlds(rng, bases, R, nh, s))[0].mean())
    jy = [spans[(b[0], b[2])]["years"] for b in pops["judged"]
          if b[2] == "1d" and (b[0], b[2]) in spans]
    wts = Counter(min(spans_grid, key=lambda g: abs(g - y)) for y in jy)
    tot = sum(wts.values()) or 1
    park_cost = {}
    for option in (0.25, 0.5, 0.75, 1.0, 1.5):
        rowp = {}
        for s in srs:
            passed = lost = 0.0
            for Y in spans_grid:
                w = wts.get(Y, 0) / tot
                pr = s1[f"{Y}y|{s}"]
                parked = door_power(option, Y * HOLDOUT_FRACTION) < POWER_PARK
                passed += w * pr
                lost += w * pr * parked
            rowp[str(s)] = {"door_pass": round(passed, 4), "lost_to_park": round(lost, 4),
                            "share_of_passes_lost": round(lost / passed, 3) if passed else None}
        park_cost[str(option)] = rowp
        log(f"   S1 park at SR* {option}: door-passing edges lost "
            + " ".join(f"s={s}:{rowp[str(s)]['share_of_passes_lost']}" for s in srs))
    # FDR among door passes at a 10% prior of real edges (CL-65's frame), with
    # and without the park, true edges at s = 0.5 and 1.0
    fdr = {}
    for option in ("none", 0.75, 1.0):
        for s in ("0.5", "1.0"):
            if option == "none":
                pn = sum(wts.get(Y, 0) / tot * s1[f"{Y}y|0.0"] for Y in spans_grid)
                pe = sum(wts.get(Y, 0) / tot * s1[f"{Y}y|{s}"] for Y in spans_grid)
            else:
                keep = {Y: door_power(option, Y * .25) >= POWER_PARK for Y in spans_grid}
                pn = sum(wts.get(Y, 0) / tot * s1[f"{Y}y|0.0"] * keep[Y] for Y in spans_grid)
                pe = sum(wts.get(Y, 0) / tot * s1[f"{Y}y|{s}"] * keep[Y] for Y in spans_grid)
            fdr[f"park={option}|s={s}"] = round(0.9 * pn / (0.9 * pn + 0.1 * pe), 3) if pe else None
    log(f"   S1 FDR among door passes at a 10% prior: {fdr}")
    res["S1_span_weights_judged_daily"] = {str(k): v for k, v in sorted(wts.items())}
    res["S1_door_pass_by_span_sr"] = s1
    res["S1_park_cost"] = park_cost
    res["S1_fdr_prior10"] = fdr

    # S2: CIRCULARITY — the target taken from the cell's own observed dev
    # Sharpe (hindsight), against a fixed pre-registered target of 0.75 on a
    # 20-year span (where the fixed target keeps the cell).
    log("   S2 circularity: SR* := the cell's own DEVELOPMENT Sharpe vs a fixed 0.75, 20y span")
    s2 = {}
    Y = 20
    n = Y * 252
    nd = int(n * (1 - HOLDOUT_FRACTION))
    fixed_keep = door_power(0.75, Y * HOLDOUT_FRACTION) >= POWER_PARK
    for s in (0.0, 0.5, 1.0):
        Wf = worlds(rng, bases, R, n, s)
        dev_sr = Wf[:, :nd].mean(1) / Wf[:, :nd].std(1, ddof=1) * math.sqrt(252)
        pas = door_vec(Wf[:, nd:])[0]
        circ_keep = np.array([door_power(d, Y * HOLDOUT_FRACTION) >= POWER_PARK
                              if d > 0 else False for d in dev_sr])
        s2[str(s)] = {"fixed_target_kept": float(fixed_keep),
                      "circular_kept": round(float(circ_keep.mean()), 4),
                      "door_pass_all": round(float(pas.mean()), 4),
                      "door_pass_kept_circular": round(float((pas & circ_keep).mean()), 4),
                      "edges_lost_circular": round(float((pas & ~circ_keep).mean()), 4)}
        log(f"     s={s}: fixed keeps {fixed_keep}; circular keeps {circ_keep.mean():.3f}; "
            f"door passes {pas.mean():.3f}, of which the circular park loses "
            f"{(pas & ~circ_keep).mean():.3f}")
    p4_red = fixed_keep and s2["1.0"]["edges_lost_circular"] > 0.02
    verdicts["P4_circular_target_plant_red"] = bool(p4_red)
    res["S2_circularity"] = s2

    # S4: MinBTL — N zero-edge cells of ONE instrument (common factor rho 0.5,
    # a priori), each judged once on the same 5-year holdout of a 20-year span.
    log("   S4 MinBTL: N null cells of one instrument, 20y span (dev 15y, holdout 5y), SR* 0.75")
    s4 = {}
    nd, nh = 15 * 252, 5 * 252
    cap_h, cap_d = minbtl_cap(5.0, 0.75), minbtl_cap(15.0, 0.75)
    reps4 = max(R // 10, 200)
    for N in sorted({cap_h, 4 * cap_h, cap_d}):
        anyp, mx, nps = 0, [], []
        for _ in range(reps4):
            base = bases[rng.integers(0, len(bases))]
            F = boot(rng, base, nh)
            k = min(N, 300)
            X = np.stack([math.sqrt(0.5) * F + math.sqrt(0.5) * boot(rng, base, nh)
                          for _ in range(k)])
            pv = door_vec(X)[0]
            anyp += int(pv.any())
            nps.append(pv.sum() * N / k)
            mx.append(float((X.mean(1) / X.std(1, ddof=1)).max() * math.sqrt(252)))
        s4[f"N{N}"] = {"cap_holdout": cap_h, "cap_dev": cap_d,
                       "p_any_null_pass": round(anyp / reps4, 3),
                       "expected_null_passes": round(float(np.mean(nps)), 3),
                       "mean_best_holdout_sr": round(float(np.mean(mx)), 3)}
        log(f"     N {N:5d} (cap hold {cap_h}, dev {cap_d}): P(any null pass) {anyp/reps4:.3f}, "
            f"E[null passes] {np.mean(nps):.2f}, E[best holdout SR] {np.mean(mx):.3f}")
    verdicts["I5_holdout_cap_keeps_best_null_below_target"] =         s4[f"N{cap_h}"]["mean_best_holdout_sr"] <= 0.75 + 0.05
    verdicts["P6_dev_span_cap_plant_red"] = s4[f"N{cap_d}"]["mean_best_holdout_sr"] > 0.75
    res["S4_minbtl"] = s4

    # S5: uncounted trials — K bar sizes of one instrument counted separately
    log("   S5 uncounted trials: K correlated cells (bar sizes) of one null instrument")
    s5 = {}
    for K, rho in ((3, 0.6), (5, 0.6), (5, 0.3)):
        hits = 0
        reps5 = max(R // 2, 400)
        for _ in range(reps5):
            base = bases[rng.integers(0, len(bases))]
            F = boot(rng, base, 504)
            X = np.stack([math.sqrt(rho) * F + math.sqrt(1 - rho) * boot(rng, base, 504)
                          for _ in range(K)])
            hits += int(door_vec(X)[0].any())
        s5[f"K{K}|rho{rho}"] = round(hits / reps5, 3)
        log(f"     K {K} rho {rho}: P(any null cell passes the door) {hits/reps5:.3f} "
            f"(per-cell nominal 0.05)")
    verdicts["P3_per_interval_count_plant_red"] = max(s5.values()) > 0.08
    res["S5_uncounted"] = s5

    # S6: net, not gross — the depth a NET target needs, at registry costs
    log("   S6 cost: depth computed on GROSS vs NET Sharpe (trips/yr, round-trip cost, vol)")
    s6 = []
    for venue, rt in (("kraken", 0.016), ("ibkr_equity", 0.0011)):
        for trips, vol in ((3, 0.3), (10, 0.3), (10, 0.6)):
            drag = trips * rt / vol
            g = 0.75
            net = g - drag
            yg = holdout_years_for(g, .5) / HOLDOUT_FRACTION
            yn = holdout_years_for(net, .5) / HOLDOUT_FRACTION if net > 0 else math.inf
            pw = door_power(net, yg * HOLDOUT_FRACTION) if net > 0 else 0.0
            s6.append({"venue": venue, "trips_yr": trips, "vol": vol, "gross": g,
                       "drag_sr": round(drag, 3), "net": round(net, 3),
                       "span_on_gross": round(yg, 1), "span_on_net": round(yn, 1),
                       "door_power_on_gross_span": round(pw, 3)})
            log(f"     {venue:11s} trips {trips:2d} vol {vol}: drag {drag:.3f} net {net:+.3f}; "
                f"span gross {yg:5.1f}y net {yn:6.1f}y; power at the gross span {pw:.2f}")
    verdicts["P7_gross_plant_red"] = any(r["door_power_on_gross_span"] < 0.45 for r in s6)
    res["S6_net_vs_gross"] = s6

    # ---------------- verdict
    res["verdicts"] = verdicts
    green = all(v for k, v in verdicts.items() if k.startswith("I"))
    red = all(v for k, v in verdicts.items() if k.startswith("P"))
    res["gate"] = ("GREEN" if green and red else "RED") + \
        f": {sum(v for k, v in verdicts.items() if k.startswith('I'))} of " \
        f"{sum(1 for k in verdicts if k.startswith('I'))} invariants hold; " \
        f"{sum(v for k, v in verdicts.items() if k.startswith('P'))} of " \
        f"{sum(1 for k in verdicts if k.startswith('P'))} plants read RED"
    log("== " + res["gate"])
    body = json.dumps(res, indent=1, default=str, sort_keys=False)
    (OUT / "result.json").write_text(body, encoding="utf-8")
    (OUT / "run.log").write_text("\n".join(log("")[:-1]), encoding="utf-8")
    print("sha1", hashlib.sha1(body.encode()).hexdigest())


if __name__ == "__main__":
    main()
