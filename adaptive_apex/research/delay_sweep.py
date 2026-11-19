"""How much of a judged rule's edge survives the DELAY between its signal and
its fill: the delay sweep, and the F28 delay dial it measures (CL-762, F196).

THE GAP (R3)
============
`creation_feedback.f28_block` wrote ``"delay_dial_bars": None`` with the basis
*"never measured: no delay sweep exists (declared)"* on every judged row, so a
strategy reached T1 (and would reach T2) with no reading of how its edge
decays as its entry is delayed, and the decay monitor
(`forward_feedback.attribute`) skipped the delay dial BY NAME on every
strategy: a fade caused by latency could only ever route to "genuine edge
decay — retire". Measured 2026-11-19 on the 14 frozen T1 timing strategies
(`research/R-CL762-delay-sweep.md`): gross capture per trip falls by 0% to 57%
at one bar and by up to 90% at ten, and the curves are NOT monotone.

WHAT THIS MODULE IS
===================
1. `walk` — the judge's own position walk (``pos = fn(view, i, params, pos)``
   from the warmup), so the sweep reads the positions the verdict read.
2. `curve` — gross capture per round trip with every decision executed ``k``
   bars LATE, for k = 0 .. K, through the ONE copy of the statistic the toll
   gate and the cost dial use (`fold_refit.capture_per_trip`), on the
   development dates (never the holdout), and on the SAME dates at every k.
   A decision made at the close of bar j is held from the close of bar j+k:
   k = 0 is the close the rule read (the cost dial's own reading), k = 1 the
   next close (the paper twin's fill). Each point carries an iid standard
   error (serial dependence uncorrected, and the record says so).
3. `dial` — the delay, in bars and interpolated between whole bars, at which
   the capture first meets the round-trip cost (net capture zero): the cost
   dial's own definition turned on the other axis. Which reading of a noisy
   curve the dial takes is `DIAL_RULE`, chosen by the pre-registered gate
   `scripts/mc_cl762_delay_sweep.py`; the others are kept so the gate can
   re-run them.
4. `record` — the block the judged row carries in its F28 profile. It never
   raises (a record may not take the judge down) and gates nothing.

WHAT IT IS NOT
==============
Not a gate. Making the dial a T2 condition is Hussain's (the row: *"the
measurement asks no ruling, while making it a T2 gate would be his"*). The
consumer that reads it is the decay monitor's attribution, which routes a
LESSON and never edits a recipe.

DETERMINISM: pure; no clock, no draw.
"""

from __future__ import annotations

import math
from typing import Callable, Dict, List, Mapping, Optional, Sequence

from adaptive_apex.research import fold_refit as _fr

VERSION = "delay-sweep-1"

#: The longest delay swept, in bars, by interval. CHOSEN A PRIORI: ten bars
#: (two trading weeks on a daily bar) and at least one calendar day of bars on
#: a sub-day bar, because the estate's intraday vendor bars arrive 18 to 19
#: hours late (`project_eodhd_intraday_not_realtime`), so a one-hour strategy
#: fed from them can lag a day.
MAX_DELAY_BARS = {"1d": 10, "8h": 10, "4h": 10, "1h": 24}
DEFAULT_MAX_DELAY_BARS = 10

POINT = "first_point_crossing"
ISOTONIC = "isotonic_crossing"
LOWER_BAND = "lower_band_crossing"
RULES = (POINT, ISOTONIC, LOWER_BAND)

#: The dial rule in force. Set from the pre-registered gate's verdict
#: (`scripts/mc_cl762_delay_sweep.py`, pre-registration 301ccc55 in
#: `research/R-CL762-delay-sweep.md`); provisional until Hussain rules.
#: ~~ISOTONIC~~ (the a-priori favourite, written before any run). The gate's
#: first run (seeds 762 and 20261119) found NO rule meets the 0.25 early cap;
#: by the pre-registered fallback the lowest worst-late rule is chosen, and
#: that is LOWER_BAND on both seeds (worst late 0.08 / 0.10; early up to 0.90).
#: So the dial is a ONE-STANDARD-ERROR EARLY bound: the delay by which net
#: capture may already be gone, never a point estimate of where it is.
#: ~~DIAL_RULE = LOWER_BAND~~ (struck 2026-11-19, same session, A5: Hussain sent
#: the asks back for the four steps; the redo's fresh pre-registered gate,
#: `scripts/mc_cl762_redo.py`, pre-registration 85981ce2, results c827779e, found
#: the lower band reads a dial at or under 1.0 bar on up to 95% of draws whose
#: true crossing is past 2 bars, which on T1's built-in 1.0-bar fill reads "delay
#: crossed" every day; and NO reading of one strategy's curve is reliable at
#: 17-264 round trips. Its pre-registered consequence is CURVE ONLY, in force at
#: amos-assistant's GO pending Hussain's ruling on R-CL762-1.)
CURVE_ONLY = "curve_only"
DIAL_RULE = CURVE_ONLY

#: The band of LOWER_BAND, in standard errors. CHOSEN A PRIORI (one standard
#: error, the materiality line `fill_convention.MATERIAL_SE` uses).
BAND_SE = 1.0


class DelaySweepUnmeasurable(ValueError):
    """The inputs cannot carry a sweep; the record names why."""


def max_delay_for(interval: str) -> int:
    return MAX_DELAY_BARS.get(interval, DEFAULT_MAX_DELAY_BARS)


def walk(rule: Callable, series: Sequence, params: Mapping, warmup: int,
         *, view: Optional[Callable] = None) -> Dict[int, object]:
    """bar index -> the position decided at that bar's close, exactly as the
    judge walks it (``view`` is `run_specifications._StepView` there)."""
    pos, out = 0, {}
    for i in range(warmup, len(series)):
        pos = rule(view(series, i) if view else series, i, params, pos)
        out[i] = pos
    return out


def shifted(posmap: Mapping[int, object], k: int) -> Dict[int, object]:
    """The positions as HELD when every decision executes ``k`` bars late:
    the decision of bar j becomes the holding of bar j+k."""
    return {i + k: v for i, v in posmap.items()} if k else dict(posmap)


def _se(series, posmap, iidx, dates, trips) -> Optional[float]:
    on = []
    for d in dates:
        i = iidx[d]
        if i >= 1 and posmap.get(i - 1):
            on.append(math.log(series[i][1] / series[i - 1][1]))
    if len(on) < 2 or trips <= 0:
        return None
    m = sum(on) / len(on)
    sd = math.sqrt(sum((x - m) ** 2 for x in on) / (len(on) - 1))
    return sd * math.sqrt(len(on)) / trips


def curve(series: Sequence, posmap: Mapping[int, object],
          dates: Sequence[str], *, warmup: int, trips_per_bar: float,
          max_delay: int) -> List[dict]:
    """Capture per round trip at each delay 0 .. max_delay, log units, on the
    dates every delay can price (a date whose bar is within ``max_delay`` of
    the warmup is dropped at EVERY k, so no delay reads a different window)."""
    if max_delay < 1:
        raise DelaySweepUnmeasurable("a sweep needs at least one delayed bar")
    iidx = {d: i for i, (d, _) in enumerate(series)}
    use = [d for d in dates if d in iidx and iidx[d] > warmup + max_delay]
    if len(use) < 2:
        raise DelaySweepUnmeasurable(
            f"{len(use)} development bars past the warmup plus the sweep")
    # F198 / CL-37 (2026-11-19): `trips_per_bar` is the judge's `trips`, the
    # pilot's COMPLETED round trips per bar; ~~`* len(use) / 2`~~ halved it as
    # if it were flips, and `capture_per_trip` no longer halves it either.
    trips = max(trips_per_bar * len(use), 1e-9)
    out = []
    for k in range(max_delay + 1):
        pm = shifted(posmap, k)
        cap = _fr.capture_per_trip(series, pm, iidx, use, warmup=warmup,
                                   trips_per_bar=trips_per_bar)
        out.append({"k": k, "capture": cap,
                    "se": _se(series, pm, iidx, use, trips)})
    return out


def _isotonic_down(ys: Sequence[float], ws: Sequence[float]) -> List[float]:
    """Weighted least-squares NON-INCREASING fit (pool adjacent violators)."""
    blocks: List[List[float]] = []          # [mean, weight, count]
    for y, w in zip(ys, ws):
        blocks.append([y, w, 1])
        while len(blocks) > 1 and blocks[-2][0] < blocks[-1][0]:
            m2, w2, c2 = blocks.pop()
            m1, w1, c1 = blocks.pop()
            wt = w1 + w2
            blocks.append([(m1 * w1 + m2 * w2) / wt, wt, c1 + c2])
    fit: List[float] = []
    for m, _, c in blocks:
        fit.extend([m] * c)
    return fit


def _crossing(values: Sequence[float], cost: float) -> Optional[float]:
    """First delay at which ``values`` meets ``cost``, linearly interpolated
    between whole bars; 0.0 where the first point is already at or below it."""
    if values[0] <= cost:
        return 0.0
    for k in range(1, len(values)):
        if values[k] <= cost:
            a, b = values[k - 1], values[k]
            return (k - 1) + (a - cost) / (a - b) if a != b else float(k)
    return None


def dial(points: Sequence[Mapping], cost: float, *, rule: str = None
         ) -> dict:
    """The delay dial from a curve: ``bars`` (None never; censored at the
    sweep's end as a LOWER bound), ``censored``, and the rule that read it."""
    rule = rule or DIAL_RULE
    if rule == CURVE_ONLY:
        raise DelaySweepUnmeasurable(
            "the rule in force is curve only: no reading of one strategy's "
            "curve is reliable (research/R-CL762-four-step-redo.md); name a "
            "reading to compute one")
    if rule not in RULES:
        raise DelaySweepUnmeasurable(f"unknown dial rule {rule!r}")
    caps = [float(p["capture"]) for p in points]
    if rule == POINT:
        vals = caps
    elif rule == ISOTONIC:
        ws = [1.0 / (p["se"] ** 2) if p.get("se") else 1.0 for p in points]
        vals = _isotonic_down(caps, ws)
    else:
        vals = [c - BAND_SE * (p.get("se") or 0.0)
                for c, p in zip(caps, points)]
    k = _crossing(vals, cost)
    last = len(points) - 1
    if k is None:
        return {"bars": float(last), "censored": True, "rule": rule}
    return {"bars": round(k, 4), "censored": False, "rule": rule}


def record(series: Sequence, posmap: Mapping[int, object],
           dev_dates: Sequence[str], *, warmup: int, trips_per_bar: float,
           cost: float, interval: str, object_note: str = "") -> dict:
    """The block an F28 profile carries. Never raises."""
    k_max = max_delay_for(interval)
    base = {"version": VERSION, "gates": False, "interval": interval,
            "max_delay_bars": k_max, "cost_round_trip": cost,
            "window": "development", "units": "log return per round trip"}
    if object_note:
        base["object_note"] = object_note
    try:
        pts = curve(series, posmap, dev_dates, warmup=warmup,
                    trips_per_bar=trips_per_bar, max_delay=k_max)
        d = None if DIAL_RULE == CURVE_ONLY else dial(pts, cost)
    except Exception as exc:                            # noqa: BLE001
        return {**base, "state": "UNMEASURED", "dial_bars": None,
                "reason": f"{type(exc).__name__}: {exc}"[:200]}
    c0 = pts[0]["capture"]
    for p in pts:
        p["retained"] = (p["capture"] / c0) if c0 > 0 else None
    if d is None:
        return {**base, "state": "MEASURED", "dial_bars": None,
                "censored": None, "rule": CURVE_ONLY, "curve": pts,
                "basis": (f"delay sweep 0..{k_max} bars MEASURED on the "
                          "development dates and recorded as a curve with its "
                          "standard errors; no dial, because no reading of one "
                          "strategy's curve places the crossing reliably at the "
                          "estate's trade counts (pre-registered gate "
                          "mc_cl762_redo, 85981ce2 / c827779e)")}
    basis = (f"delay sweep 0..{k_max} bars on the development dates: the "
             f"delay at which gross capture per trip meets the round-trip "
             f"cost, rule {d['rule']}")
    if d["rule"] == LOWER_BAND:
        basis += (f" (capture less {BAND_SE:g} iid se: an EARLY bound, not a "
                  "point estimate)")
    if d["censored"]:
        basis += (f"; never met within {k_max} bars, so {k_max} is a LOWER "
                  "bound")
    return {**base, "state": "MEASURED", "dial_bars": d["bars"],
            "censored": d["censored"], "rule": d["rule"], "curve": pts,
            "basis": basis}
