"""How much of a found edge is left after the pipeline's latency: C-O9's factor,
measured from FORWARD evidence, or withheld with its reason (F321 / CL-1440,
PROVISIONAL R-CL1440-1).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Contract clause C-O9 (P-R23, ruled):
*"multiply the index by the fraction of edge life left after the measured
pipeline latency for the family"*. CL-1433's build measured the latency L and
found no edge life to take it from: its basis said no store could measure one.
That was scoped to the KC4 pool's repeat screens. The FORWARD store can:
`research/forward_edge_check.py` already replays each admitted strategy's
frozen rule gross on the bars strictly after its verdict of record, straddling
trade purged. Nothing folded those bars by AGE SINCE DISCOVERY.
research/R-CL1440-1-edge-life-four-steps.md section 1 measured it: 284 fresh
in-market bars from 12 usable strategies. A half-life is out of reach (a level
per age bucket to +/-0.12 needs ~145,000 bars), but a BOUND on the loss over a
short latency is not, because its interval scales with L.

**THE MEASUREMENT.** Each fresh in-market bar's gross return is divided by its
strategy's dev in-market mean (the edge as discovered) and paired with its age
in calendar days since the verdict. beta is the pooled OLS slope of that ratio
on age, with a standard error clustered by strategy (CR1) and a Student-t
critical value on G - 1 degrees of freedom. life(L) = clip(1 + beta L, 0, 1).

**WHY A SLOPE AND NEVER A LEVEL.** The forward level sits below the dev level
mostly because selection overfits (McLean & Pontiff's ~26% out-of-sample
drop; Wiecki et al. 2016; Rej, Seager & Bouchaud 2019 — section 2). A level
ratio would read that discount as edge lost to latency; the slope in age does
not. The normaliser is in-sample and inflated, which shrinks beta toward 0:
this UNDER-states decay, the direction disclosed with R-CL1440-1.

**WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE.** Every patch's basis carries
the fit (bars, strategies, excluded, beta, se) and, where the factor is
withheld, which condition withheld it and the half-width reached, so a reader
sees how far C-O9 is from being enforced; and it enforces itself, with no
rebuild, on the tick the latency and the interval allow.

DETERMINISM: pure functions of the rows supplied; no clock, no randomness.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence, Tuple

#: Fewest dev in-market bars for a strategy's normaliser.
#: R1 — BASIS: chosen a priori, the step-1 measurement's own floor.
MIN_DEV_IN_BARS = 30

#: Fewest strategies (clusters) for a fit.
#: R1 — BASIS: chosen a priori; a cluster-robust se on few clusters is too
#: narrow, and the gate (scripts/mc_cl1440_edge_life.py) measures coverage at
#: 8, 12 and 30 strategies.
MIN_STRATEGIES = 10

#: Widest interval half-width (on beta x L) at which the factor is emitted.
#: R1 — BASIS: chosen a priori, the level-error bar the sibling multiplier
#: C-O10 was held to (R-CL1433-1, J2 <= 0.12), so the two meet one standard.
MAX_HALF_WIDTH = 0.12

#: Two-sided level of the interval.
ALPHA = 0.05

Point = Tuple[str, float, float]          # (strategy, age in days, normalised return)
Strategy = Tuple[str, float, int, Sequence[Tuple[float, float]]]
#            (id, dev in-market mean, dev in-market bars, [(age, fresh return)])


@dataclass(frozen=True)
class Fit:
    bars: int
    strategies: int
    excluded: int
    beta: Optional[float]
    se: Optional[float]
    tcrit: Optional[float]
    max_age: Optional[float]
    reason: Optional[str]           # set where no slope could be fitted

    def text(self) -> str:
        head = (f"forward evidence {self.bars} in-market bar(s) from "
                f"{self.strategies} strateg{'y' if self.strategies == 1 else 'ies'}"
                + (f" ({self.excluded} excluded)" if self.excluded else ""))
        if self.beta is None:
            return f"{head}; no slope: {self.reason}"
        return (f"{head}; slope {self.beta:+.4f}/day of the dev edge, "
                f"cluster se {self.se:.4f}, oldest age {self.max_age:g} day(s)")


@dataclass(frozen=True)
class Life:
    value: Optional[float]
    lo: Optional[float]
    hi: Optional[float]
    half_width: Optional[float]
    basis: str


def normalise(strategies: Iterable[Strategy]) -> Tuple[List[Point], int]:
    """Points from each strategy's fresh in-market bars, divided by its dev
    in-market mean. A strategy with a dev mean <= 0 (no edge to lose), fewer
    than MIN_DEV_IN_BARS dev bars, or no fresh bar is excluded and counted."""
    pts: List[Point] = []
    excluded = 0
    for sid, dev_mean, dev_n, fresh in strategies:
        fresh = list(fresh)
        if dev_mean is None or dev_mean <= 0 or dev_n < MIN_DEV_IN_BARS or not fresh:
            excluded += 1
            continue
        pts.extend((str(sid), float(a), float(r) / float(dev_mean)) for a, r in fresh)
    return pts, excluded


def _tcrit(df: int) -> float:
    from scipy.stats import t
    return float(t.ppf(1 - ALPHA / 2, df))


def fit(points: Sequence[Point], excluded: int = 0) -> Fit:
    """Pooled OLS of normalised return on age; CR1 cluster-robust se by strategy."""
    pts = list(points)
    clusters = sorted({s for s, _, _ in pts})
    g, n = len(clusters), len(pts)
    if g < 2 or n < 3:
        return Fit(n, g, excluded, None, None, None, None,
                   "fewer than 2 strategies or 3 bars")
    am = statistics.fmean(a for _, a, _ in pts)
    ym = statistics.fmean(y for _, _, y in pts)
    sxx = sum((a - am) ** 2 for _, a, _ in pts)
    if sxx <= 0:
        return Fit(n, g, excluded, None, None, None, None, "every bar at one age")
    beta = sum((a - am) * (y - ym) for _, a, y in pts) / sxx
    c0 = ym - beta * am
    score = {}
    for s, a, y in pts:
        score[s] = score.get(s, 0.0) + (a - am) * (y - c0 - beta * a)
    var = (g / (g - 1)) * sum(u * u for u in score.values()) / sxx ** 2
    return Fit(n, g, excluded, beta, var ** 0.5, _tcrit(g - 1),
               max(a for _, a, _ in pts), None)


def life(f: Fit, latency_days: Optional[float]) -> Life:
    """C-O9's factor at latency L, or None with the condition that withheld it."""
    base = f.text()
    if latency_days is None:
        return Life(None, None, None, None, f"{base}; latency unmeasured, no factor")
    if f.beta is None:
        return Life(None, None, None, None, f"{base}; no factor")
    L = float(latency_days)
    if f.strategies < MIN_STRATEGIES:
        return Life(None, None, None, None,
                    f"{base}; {f.strategies} strategies, below the {MIN_STRATEGIES} floor, no factor")
    if L > f.max_age:
        return Life(None, None, None, None,
                    f"{base}; latency {L:g} day(s) beyond the oldest age read, no factor")
    hw = f.tcrit * f.se * L
    point = 1.0 + f.beta * L
    lo, hi = min(1.0, max(0.0, point - hw)), min(1.0, max(0.0, point + hw))
    if hw > MAX_HALF_WIDTH:
        return Life(None, lo, hi, hw,
                    f"{base}; at latency {L:g} day(s) the half-width {hw:.3f} exceeds "
                    f"{MAX_HALF_WIDTH}, no factor")
    v = min(1.0, max(0.0, point))
    return Life(v, lo, hi, hw,
                f"{base}; life at latency {L:g} day(s) {v:.3f} "
                f"(interval {lo:.3f}..{hi:.3f}, PROVISIONAL R-CL1440-1)")


def strategies_from_stores(repo) -> Tuple[List[Strategy], Optional[str]]:
    """Each admitted strategy's dev in-market mean and its fresh in-market
    bars by age, replayed gross by `forward_edge_check`'s own arithmetic.
    Returns ([], reason) where the stores cannot be read."""
    from datetime import date
    from pathlib import Path
    from adaptive_apex.research.forward_edge_check import (
        _jsonl, fresh_window, positions, verdict_dates)
    from adaptive_apex.research.held_book import (
        load_research_series, replay_daily_returns)
    from adaptive_apex.testing.averaged_position import is_station, position_path
    from adaptive_apex.testing.t0_parity import _rule_signals
    repo = Path(repo)
    frozen = _jsonl(repo / "data" / "tester" / "t0_frozen.jsonl")
    if not frozen:
        return [], "no frozen rules (data/tester/t0_frozen.jsonl)"
    vd = verdict_dates(_jsonl(repo / "data" / "loop_state" / "bg_passes.jsonl"),
                       _jsonl(repo / "data" / "loop_state" / "bg_failures.jsonl"))
    cache = repo / "data" / "cache"
    out: List[Strategy] = []
    for fz in frozen:
        sid, v = fz.get("strategy_id"), vd.get(fz.get("strategy_id"))
        if not sid or not v:
            continue
        try:
            series = list(load_research_series(str(fz.get("instrument")), cache).rows)
        except (OSError, ValueError, KeyError):
            continue
        if not series:
            continue
        fam, params = fz["family"], fz.get("params", {})
        sig = (position_path(fam, params, series) if is_station(params)
               else _rule_signals(fam, dict(params), series))
        rets, _ = replay_daily_returns(fam, params, series, 0.0)
        held = positions(sig, series)
        dates = [d for d, _ in series]
        _, win = fresh_window(rets, held, dates, verdict_on=v)
        after = [d for d in dates if d > v and d in rets][win["purged_straddle"]:]
        dev_in = [rets[d] for d in dates if d <= v and d in rets and held.get(d)]
        vday = date.fromisoformat(v)
        fresh = [((date.fromisoformat(d) - vday).days, rets[d])
                 for d in after if held.get(d)]
        out.append((sid, statistics.fmean(dev_in) if dev_in else 0.0,
                    len(dev_in), fresh))
    return out, None
