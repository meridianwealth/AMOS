"""What the creation judge's doors read when the judged object is the STATION.

F12 `ENSEMBLE-STATION` (CL-51, CL-326, CL-45; ruled by Hussain in ledger
addendum 814, "yes, recommendation taken"). The pre-registration is
`research/R-F12-station-build.md` §0, committed before any measurement.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The spec's edges
`[pilot_test, spec_ensemble, pass]` and `[spec_ensemble, regime_weight_test,
"strategy with averaged rule"]` put the station between the pilot and the
judge. Before this module the judge (`scripts/loop_background.judge_survivor`)
saw the cited grid point alone: `spec_ensemble.ensemble` had no caller in the
loop, and every door of gate 1 was written for ONE parameter point and a 0/1
position. **What this does that no check requires:** it gives every door a
reading for an averaged rule from the door's OWN owner — no door is re-defined
and no threshold moves — and it says, per door, which reading it took.

THE READINGS (R-F12-B3, self-resolved, provisional, routed to Hussain)
=======================================================================
* Returns-shaped doors read the station's net stream; nothing to choose.
* PARAMETER PLATEAU — R-CL-15's door 2 is *"fail if score turns negative one
  step away"*. An average over a registered set has one kind of step: leave
  one merged member out (`leave_one_bet_out`). The door's own score (the mean
  development return over at least 60 bars) and its own sign rule are kept;
  no unregistered parameter point is ever evaluated, which is the door's own
  first principle. Fewer than two bets: CANNOT_EVALUATE, with the reason.
* KC1-KC3 — `kill_criteria.evaluate_kill_criteria_exposure`, the ratified
  comparisons over the averaged position's curve, which reproduces the ledger
  curve exactly on a 0/1 path.
* COST SPEED LIMIT — turnover Σ|Δp̄|/2 per development bar, the station's own
  gross development Sharpe for the ceiling.
* REGIME LAG — the holding period is the member-weighted median of the
  members' holding episodes on the development window.
* MASTERS' TIMING (shadow) — positions p̄.

THE FILL (CL-476, R-CL476-1, ledger addendum 1019). `build` takes the
judge's `fill_convention.FillPlan`; every return the station and its
neighbours carry is then priced where the venue fills the decision
(`priced`). `spec_ensemble.ensemble` is called exactly as before — its
parameter set is pinned as having no performance knob — and only the
returns of the p-bar path it decides are re-priced. Without a plan, the same
close, as before.

DETERMINISM. Pure over its inputs: no clock, no randomness, no I/O.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from . import spec_ensemble as se
from .holdout import visit_boundary
from adaptive_apex.research.stepping_view import StepView as _StepView  # F199 / CL-851 (a)

#: The plateau door's own minimum, `loop_background.judge_survivor`'s
#: `if n >= 60` — read from there, restated here only so a station call and a
#: point call apply one figure; a test pins the two equal.
PLATEAU_MIN_BARS = 60

#: F147 / CL-584 (R-CL584-1, self-resolved, provisional). The ONE statement a
#: station carries when its family's pre-registered grid has one point.
#: `spec_ensemble.ensemble` refuses one member with nothing omitted and names
#: this route itself (*"state that via `omitted` reasons upstream"*); without
#: it a one-point family (`nr7_close`, admitted by F142) raised
#: `EnsembleMisuse` in the judge. Nothing was dropped: the station has every
#: point of its grid, and by the ensemble's own S0 a one-member station IS
#: that point's `single_returns` stream. The forward stage
#: (`averaged_position`) reads this exact entry and no other, so the record
#: is truthful about the call and still reproducible forward.
ONE_POINT_KEY = "_"
ONE_POINT_REASON = ("a one-point grid: the family's pre-registered sweep has "
                    "one point, so nothing was omitted and the one-member "
                    "station is that point")
ONE_POINT_OMISSION = {ONE_POINT_KEY: ONE_POINT_REASON}


def grid_omission(grid: Sequence[Mapping],
                  registered: Optional[Sequence[Mapping]]) -> Dict[str, str]:
    """The `omitted` statement a station over `grid` owes, or {}.

    `registered` is the family's WHOLE pre-registered grid, supplied by the
    caller that read it (the judge reads it from `family_convention`). The
    one-point statement is made only when the grid IS that whole set and it
    has one point. A caller that passes one point of a larger registered
    grid gets {} and the ensemble's guard refuses it, as before: that is the
    pick the guard exists to stop, and this never vouches for it. No
    `registered` vouches for nothing."""
    if registered is None or len(grid) != 1:
        return {}
    if sorted(member_key(p) for p in grid) != sorted(member_key(p)
                                                    for p in registered):
        return {}
    return dict(ONE_POINT_OMISSION)


def member_key(params: Mapping) -> str:
    """The judge's own key for a grid member (`k=v,...`, sorted)."""
    return ",".join(f"{k}={v}" for k, v in sorted(params.items()))


def member_positions(series: Sequence, fn: Callable, params: Mapping,
                     warmup: int) -> List:
    """The position DECIDED at each bar from `warmup`, by the family's own
    rule — the walk `run_specifications.single_returns` makes."""
    pos, out = 0, []
    for i in range(warmup, len(series)):
        pos = fn(_StepView(series, i), i, params, pos)
        out.append(pos)
    return out


def bar_logrets(series: Sequence, warmup: int) -> List[float]:
    """The bar log return ON each bar from `warmup` (0.0 where a price is not
    positive, which `single_returns` never reaches while flat)."""
    out = []
    for i in range(warmup, len(series)):
        a, b = series[i - 1][1], series[i][1]
        out.append(math.log(b / a) if a > 0 and b > 0 and i >= 1 else 0.0)
    return out


@dataclass(frozen=True)
class StationBuild:
    """The station on one cell, cut exactly as the judge cuts the candidate."""
    station: se.Station
    #: label-filtered (date, net) and (date, gross), the judge's `dated`
    dated: Tuple[Tuple[str, float], ...]
    dated_gross: Tuple[Tuple[str, float], ...]
    dev_n: int
    #: member key -> the position path (raw bars from warmup)
    positions: Mapping[str, Tuple]
    #: member key -> label-filtered (date, gross) on the full span
    member_gross: Mapping[str, Tuple[Tuple[str, float], ...]]
    warmup: int
    weighting: str
    #: the bar log returns the station was built on, one per date
    logret: Tuple[float, ...]
    #: single-linkage merge on the same span, REPORTED only (B1)
    single_linkage_bets: tuple
    #: the judge's fill plan as (a, b) per date, or None for the same close
    split: Optional[Tuple[Tuple[float, ...], Tuple[float, ...]]] = None


def build(series: Sequence, fn: Callable, grid: Sequence[Mapping], *,
          cost: float, labels: Mapping, warmup: int,
          weighting: str = se.WEIGHTING, line: float = se.MERGE_LINE,
          merge_span: str = "development", fills=None,
          registered: Optional[Sequence[Mapping]] = None,
          charge=None, reservation=None) -> StationBuild:
    """Build the station over the family's whole pre-registered grid.

    The merge reads the members' GROSS label-filtered returns on the
    DEVELOPMENT span (ruled); `merge_span="full"` exists only for the gate's
    planted leak and is refused anywhere else by `scripts/mc_f12_station.py`'s
    plant guard.

    `registered` (F147 / CL-584): the family's whole pre-registered grid, as
    the caller read it. Where `grid` is that set and has one point, the
    station states `ONE_POINT_OMISSION` (`grid_omission`); otherwise the
    ensemble is called exactly as before.

    `charge` (F12, CL-361 (a+), ratified 2026-11-17): what each change of
    p-bar is charged at, per order at the station's running equity
    (`cell_cost.RegistryCharge` for a registry-priced cell); None is
    `ProportionalCharge(cost)`.

    `reservation` (F62 / CL-1269, addendum 1743): the cell's holdout
    reservation. The development span then ends where
    `holdout.visit_boundary` places it, by the reservation's DATE, the
    boundary the judge cuts the candidate at; None is the rolling cut, as
    before."""
    if merge_span not in ("development", "full"):
        raise se.EnsembleMisuse(f"merge_span {merge_span!r}")
    dates = [series[i][0] for i in range(warmup, len(series))]
    logret = bar_logrets(series, warmup)
    split = None
    if fills is not None:
        _a, _b = fills.split([c for _, c in series])
        split = (tuple(_a[warmup:]), tuple(_b[warmup:]))
    positions = {member_key(p): member_positions(series, fn, p, warmup)
                 for p in grid}
    if fills is not None and fills.fill_bar:
        # R-CL521-2/3: each member is carried to where its decisions fill
        positions = {k: [fills.retimed(dict(enumerate(v, warmup))).positions[warmup + i]
                         for i in range(len(v))]
                     for k, v in positions.items()}
    # gross per member, label-filtered, on the judge's dates
    keep = [i for i, d in enumerate(dates) if d in labels]
    member_gross = {}
    for k, pos in positions.items():
        g, prev, prev2 = [], 0, 0
        for i in range(len(dates)):
            if split is None:
                g.append(logret[i] if prev else 0.0)
            else:
                g.append((split[0][i] if prev2 else 0.0)
                         + (split[1][i] if prev else 0.0))
            prev2, prev = prev, pos[i]
        member_gross[k] = tuple((dates[i], g[i]) for i in keep)
    filtered_dates = [dates[i] for i in keep]
    dev_n = visit_boundary([(d, 0.0) for d in filtered_dates], reservation).index
    span = dev_n if merge_span == "development" else len(filtered_dates)
    gross_span = {k: [r for _, r in v[:span]] for k, v in member_gross.items()}
    bets = se.merge_members(gross_span, line=line, linkage="complete")
    single = se.merge_members(gross_span, line=line, linkage="single")
    station = priced(se.ensemble(positions, dates=dates, logret=logret,
                                 cost=cost, bets=bets, weighting=weighting,
                                 omitted=grid_omission(grid, registered),
                                 charge=charge),
                     split)
    # F199 Part 2: the record carries the span and line this build merged on
    from dataclasses import replace as _replace
    station = _replace(station, merge_window=merge_span, merge_line=line)
    dated = tuple((dates[i], station.net[i]) for i in keep)
    dated_gross = tuple((dates[i], station.gross[i]) for i in keep)
    return StationBuild(station=station, dated=dated, dated_gross=dated_gross,
                        dev_n=dev_n,
                        positions={k: tuple(v) for k, v in positions.items()},
                        member_gross=member_gross, warmup=warmup,
                        weighting=weighting, logret=tuple(logret),
                        single_linkage_bets=single, split=split)


def priced(st: se.Station, split) -> se.Station:
    """The station's own p-bar path re-priced at the judge's fill plan
    (CL-476, R-CL476-1): p-bar decided two dates back earns ``a[i]``, the one
    decided one date back ``b[i]``, and c/2 * |delta p-bar| is charged on the
    date the fill lies in — `run_specifications.single_returns` under the same
    plan, `fill_convention.earned` with weights. ``split`` None returns the
    station unchanged (the same close).

    *(2026-11-17, F12, CL-361 (a+) and CL-362 (a), ratified:)* each leg earns
    the constant mix of its position (`se.constant_mix`), and the change is
    charged by the station's own `charge` at its running equity at the start
    of the bar the fill lies in (`se.charged`), exactly as `ensemble` does."""
    if split is None:
        return st
    from dataclasses import replace
    sa, sb = split
    if len(sa) != len(st.dates) or len(sb) != len(st.dates):
        raise se.EnsembleMisuse("the fill split and dates differ in length")
    changes, gross = [], []
    prev2 = prev = 0.0
    for i, p in enumerate(st.positions):
        gross.append(se.constant_mix(prev2, sa[i]) + se.constant_mix(prev, sb[i]))
        changes.append(prev - prev2)
        prev2, prev = prev, p
    charge = st.charge if st.charge is not None else se.ProportionalCharge(st.cost)
    net, ruined_at = se.charged(gross, changes, charge)
    return replace(st, net=net, gross=tuple(gross), ruined_at=ruined_at)


# --------------------------------------------------------------- the doors

@dataclass(frozen=True)
class PlateauReading:
    passed: Optional[bool]
    reason: str
    neighbours: Tuple[Tuple[Tuple[str, ...], Optional[float]], ...]


def leave_one_bet_out(b: StationBuild, *, labels: Mapping,
                      min_bars: int = PLATEAU_MIN_BARS) -> PlateauReading:
    """R-CL-15 door 2 for an averaged rule: each neighbour is the station
    without ONE merged member, weighted by the same rule; the door fails if
    any neighbour's mean development return is negative."""
    st = b.station
    if len(st.bets) < 2:
        if (ONE_POINT_KEY, ONE_POINT_REASON) in st.omitted:
            # F147 / CL-584: the same verdict, its cause named. The door
            # evaluates no unregistered point, so a one-point grid can never
            # be read here; the gate stays CANNOT_EVALUATE. That such a family
            # can never pass is fault CL-614, logged through the door.
            return PlateauReading(None, "the family's pre-registered grid has "
                                  "one point, so the station has no neighbour "
                                  "to step to and no unregistered point is "
                                  "evaluated", ())
        return PlateauReading(None, "the station has fewer than two merged "
                              "members, so it has no neighbour to step to", ())
    keep = [i for i, d in enumerate(st.dates) if d in labels]
    out, failed = [], []
    for bet in st.bets:
        rest = [x for x in st.bets if x != bet]
        members = {k: b.positions[k] for x in rest for k in x}
        nb = priced(se.ensemble(members, dates=st.dates,
                                logret=list(b.logret), cost=st.cost,
                                bets=rest, weighting=st.weighting,
                                omitted={"/".join(bet): "left out: plateau neighbour"},
                                charge=st.charge),
                    b.split)
        dev = [nb.net[i] for i in keep][:b.dev_n]
        if len(dev) < min_bars:
            out.append((bet, None))
            continue
        score = sum(dev) / len(dev)
        out.append((bet, score))
        if score < 0:
            failed.append(bet)
    scored = [s for _, s in out if s is not None]
    if not scored:
        return PlateauReading(None, f"no neighbour has {min_bars} development "
                              "bars", tuple(out))
    if failed:
        return PlateauReading(False, "score turns negative one merged member "
                              "away: without " + "; ".join("/".join(x) for x in failed),
                              tuple(out))
    return PlateauReading(True, f"evaluated: {len(scored)} leave-one-bet-out "
                          "neighbours, none negative", tuple(out))


def round_trips_per_bar(b: StationBuild, dev_end_raw: int) -> float:
    """Turnover / 2 per raw development bar (`dev_end_raw` raw bars from
    warmup): the station's `trips`."""
    return b.station.round_trips_per_bar(dev_end_raw)


def median_hold(b: StationBuild, dev_end_raw: int) -> Optional[float]:
    """The member-weighted median of the members' holding episodes on the
    first `dev_end_raw` raw bars — the station's holding period for the
    regime-lag door."""
    pairs = []
    for k, pos in b.positions.items():
        w = b.station.weights[k]
        run = 0
        for p in pos[:dev_end_raw]:
            if p:
                run += 1
            elif run:
                pairs.append((run, w))
                run = 0
        if run:
            pairs.append((run, w))
    if not pairs:
        return None
    pairs.sort()
    total = sum(w for _, w in pairs)
    acc = 0.0
    for length, w in pairs:
        acc += w
        if acc >= total / 2.0 - 1e-15:
            return float(length)
    return float(pairs[-1][0])


def exposure_for_kc(b: StationBuild, n_bars: int) -> List[float]:
    """The averaged position on bar indices 0..n_bars-1 of the series (zero
    before warmup), for `kill_criteria.evaluate_kill_criteria_exposure`."""
    out = [0.0] * n_bars
    for j, p in enumerate(b.station.positions):
        i = b.warmup + j
        if i < n_bars:
            out[i] = min(1.0, max(0.0, p))
    return out


def timing_tuples(series: Sequence, b: StationBuild, dev_end: str,
                  labels: Mapping, fill_path=None) -> List[Tuple[str, float, float]]:
    """(date, position held into the bar, the bar's log return) on the
    development window, label-filtered — the loop's `_tim` for the station.

    With the judge's `fill_path` (CL-476) the return paired with a position is
    the one that position was EXPOSED to, fill to fill: the decision of bar
    i-1 from ``fill_path[i-1]`` to ``fill_path[i]``. A pair whose second fill
    lies past the development window is left out, so no holdout price enters."""
    out = []
    prev = 0.0
    last = len(series) - 1
    if fill_path is not None:
        last = max((i for i, (d, _) in enumerate(series) if d <= dev_end),
                   default=-1)
    for j, d in enumerate(b.station.dates):
        if d > dev_end:
            break
        i = b.warmup + j
        if fill_path is None:
            if i >= 1 and series[i - 1][1] > 0 and series[i][1] > 0 and d in labels:
                out.append((d, float(prev), math.log(series[i][1] / series[i - 1][1])))
        elif i + 1 <= last and d in labels:
            a, z = fill_path[i - 1], fill_path[i]
            if a and z and a > 0 and z > 0:
                out.append((d, float(prev), math.log(z / a)))
        prev = b.station.positions[j]
    return out
