"""T-R14's edge lab — is a passed strategy's edge still there on FRESH data?
(fault CL-150, cluster F50, `CR-FORWARD-JUDGE`).

**THE GAP, NAMED (R3).** T-R14 of the ratified testing-loop spec v3 reads:
*"when the running score falls with NO F28 dial crossed, the edge lab
re-checks fresh data for the edge itself: edge present but capture ratio
fallen -> family-convention re-validation route; edge absent -> genuine
decay -> retire"*. `promotion_judge.discriminate_decay` takes the answer as
a boolean, and no code anywhere asked the question. Without it the judge
can either never retire on decay, or retire on a falling score — which
T-R11 forbids (*"it does NOT re-verify edge; forward samples are MinTRL-scale
too small"*) and the design Monte Carlo measured as false-killing 35% of
genuine strategies.

THE QUESTION, AND WHY IT HAS THREE ANSWERS
==========================================
"Not significant" is not "absent". A test that cannot reject zero on twenty
bars says nothing about whether the edge died, so an answer of ABSENT must be
a POSITIVE claim: the evidence EXCLUDES every edge worth keeping. That is
equivalence/futility logic against a smallest effect size of interest
(SESOI): retire only when the upper confidence bound of the edge falls BELOW
the SESOI; confirm presence only when the lower bound clears zero; otherwise
UNDECIDED. A genuine edge at or above the SESOI is retired with probability
at most alpha, BY CONSTRUCTION, whatever the sample size — which is the
property T-R11's measurement says a returns test lacks.

* **THE STATISTIC.** The frozen rule's GROSS return per bar (cost 0) on bars
  strictly after the verdict of record — T-R14's *"the edge itself"*, not the
  paper P&L, which carries the simulator's costs and fills.
  `research/held_book.replay_daily_returns` replays the frozen params, so the
  rule is replayed by the same arithmetic every other forward reader uses.
* **FRESH, AND NEVER THE HOLDOUT.** Addendum 643 (1): a passed cell is never
  re-judged on held-out data. Only bars dated after the cell's FIRST
  judgement (its verdict of record, addendum 642) are read, and the position
  open across that seam is PURGED until it closes: its return straddles the
  holdout and the fresh window, which is the leak an embargo exists to stop.
  Purging the straddling trade closes that leak exactly; a blanket embargo of
  one maximum holding period (643's rule for RETRYING a failed cell, a
  different act) would also close it, at a cost measured in
  `scripts/mc_f50_forward_judge.py` (the estate's longest hold is 693 bars).
* **SERIAL DEPENDENCE.** Per-bar returns of a held position inherit any
  autocorrelation in the instrument, and a rule's in/out pattern clusters.
  The bars are therefore averaged in NON-OVERLAPPING blocks of THREE times
  the rule's own median holding period (measured on the dev bars, before the
  seam; `BLOCK_MULT` carries the measurement), and the bound is computed on
  the block means — fewer, nearly independent observations. Residual
  POSITIVE dependence, measured on the same rule's dev block means, inflates
  the variance by Lo's AR(1) factor (1+rho)/(1-rho); above `RHO_CAP` the
  reading may not be ABSENT at all. Ignoring dependence retired a genuine
  edge 78% of the time in this build's simulation at rho 0.3.
* **ANYTIME-VALID.** The tester re-asks every hourly cycle and acts on the
  first ABSENT — a stopping rule, not a one-off test. The bound is
  `testing/containment.uniform_half_width`, Robbins' normal-mixture boundary
  (Howard, Ramdas, McAuliffe & Sekhon 2021), the estate's one
  implementation, already break-tested (addendum 294: a fixed-n width under
  repeated looks leaked 0.2198, the uniform width 0.0130).
* **THE SESOI IS THE STRATEGY'S OWN REGISTERED COST.** An edge whose gross
  return per bar cannot pay for the round trips the rule takes is
  economically absent: SESOI = registered round-trip cost (bps, from
  `execution/cost_registry.py` via `testing/cost_dial.resolve_cost_dial`,
  as of the cycle day) x the rule's own trades per bar on its dev bars. It
  is a primary-sourced number, never a fitted or chosen constant; an
  instrument the registry cannot price has NO SESOI and its answer is
  UNDECIDED with the registry's reason.

DETERMINISM: no clock (the cycle day is a parameter), no randomness.

Dated note, 2026-10-13 (F68 / CL-210): THIS THRESHOLD IS A BREAK-EVEN, NOT THE SESOI
===================================================================================
The bullet above calls the threshold "THE SESOI". Since 2026-10-12 the estate
has a RULED SESOI (`research/sesoi.py`, CL-65 decision 2: max(4c, c + 50 bps)
- c over volatility, "a LABEL ... never a pass mark", read by no gate), and the
two quantities shared one word on the same day's records — a reader of a
verdict row (`registered-cost SESOI -> ABSENT`) could take the ruled label
for what retires a strategy, the opposite of the ruling. The threshold here
is the registered round-trip cost spread over the rule's own round trips per
bar: the edge's BREAK-EVEN COST, the literature's name for "the cost at which
net capture is zero" (Grundy & Martin 2001; Frazzini, Israel & Moskowitz),
stated per round trip. It is now named `breakeven` on the reading and its
record, `breakeven_per_bar` computes it, and the verdict text says
break-even. The arithmetic is unchanged, and `edge_state` still accepts the
legacy keyword `sesoi=` (the F50 gate and its tests call it) — as an alias for
`breakeven=`, never as a second quantity.
"""

from __future__ import annotations

import json
import math
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.testing.containment import uniform_half_width
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

#: One-sided error of each claim (ABSENT and PRESENT are each a one-sided
#: bound). 0.05 is the estate's convention for a single decision (T-R3's 95%,
#: containment's ALPHA) — chosen a priori, matching, not tuned.
ALPHA = 0.05
#: The boundary is tuned tightest here (blocks). A priori: containment's own
#: tuning point, T-R3's n >= 30 floor.
RHO_TUNE_N = 30
#: Fewer blocks than this and no bound is computed. DERIVED FROM DATA (this
#: build's floor sweep, `scripts/mc_f50_forward_judge.py` leg F): the Robbins
#: boundary plugs in an ESTIMATED variance, and from 3 blocks that estimate is
#: noise — at a floor of 3 a genuine Sharpe-1 edge was retired 4.3% of the
#: time over 2,000 bars; at 10, 20 and 30 it was 0.0, with the same power on
#: a negative edge. 10 is the smallest floor at which the leak closed.
MIN_BLOCKS = 10
#: Block length = this x the rule's median holding period. DERIVED FROM DATA
#: on the 14 replayable registered strategies' dev bars (2026-10-08): lag-1
#: autocorrelation of block means was within +/-0.07 for 13 of 14 at 3x the
#: median, against three outside +/-0.18 at 1x; one maximum hold left the
#: long-hold rules 13-19 blocks without reducing it. The research leg
#: converges on the same multiplier (3x the holding period; 1x left a 7.9%
#: false-retire rate, 3x 3.9%, in its overlapping-hold world).
BLOCK_MULT = 3
#: The AR(1) inflation is capped here: an estimate above it from dev data is
#: read as "dependence too strong for this bound", and the reading cannot be
#: ABSENT (see `edge_state`). A priori: (1+0.5)/(1-0.5) = 3x the variance.
RHO_CAP = 0.5

PRESENT, ABSENT, UNDECIDED = "PRESENT", "ABSENT", "UNDECIDED"

#: F68 / CL-210: what the threshold IS, on every record.
THRESHOLD_NAME = ("T-R14 break-even: the registered round-trip cost x the "
                  "rule's own round trips per bar — NOT the CL-65 SESOI label "
                  "(research/sesoi.py), which gates nothing")


class EdgeCheckMisuse(Exception):
    """Asked in a way that would read the holdout or invent a threshold."""


# ------------------------------------------------------------ pure parts

def positions(signals: Mapping[str, Optional[bool]],
              series: Sequence[Tuple[str, float]]) -> Dict[str, int]:
    """The rule's position HELD over each bar's return, by the same
    accumulation `held_book.replay_daily_returns` uses: a signal on day d
    acts at d's close, so d's return is earned by the position held into d."""
    pos, out = 0, {}
    for d, _ in series:
        out[d] = pos
        sig = signals.get(d)
        if sig is not None:
            # F102 (CL-348): an averaged rule's position is its fraction;
            # a 0/1 rule's signal is an int and is read exactly as before.
            pos = sig if isinstance(sig, float) else (1 if sig else 0)
    return out


def holding_lengths(held: Mapping[str, int],
                    dates: Sequence[str]) -> List[int]:
    """Completed runs of a held position, in bars."""
    runs, cur = [], 0
    for d in dates:
        if held.get(d):
            cur += 1
        elif cur:
            runs.append(cur)
            cur = 0
    return runs


def fresh_window(rets: Mapping[str, float], held: Mapping[str, int],
                 dates: Sequence[str], *, verdict_on: str) -> Tuple[List[float], dict]:
    """Bars strictly after the verdict of record, with the straddling
    position purged: if the rule holds a position INTO the first fresh bar,
    every bar until that position closes is dropped."""
    after = [d for d in dates if d > verdict_on]
    purged = 0
    i = 0
    if after and held.get(after[0]):
        while i < len(after) and held.get(after[i]):
            i += 1
            purged += 1
    kept = [rets[d] for d in after[i:] if d in rets]
    return kept, {"bars_after_verdict": len(after), "purged_straddle": purged,
                  "fresh_bars": len(kept)}


def block_means(xs: Sequence[float], block: int) -> List[float]:
    """Non-overlapping block means; a trailing partial block is dropped (a
    block shorter than the rest would carry a different variance)."""
    if block < 1:
        raise EdgeCheckMisuse("a block shorter than one bar is not a block")
    n = len(xs) // block
    return [sum(xs[k * block:(k + 1) * block]) / block for k in range(n)]


@dataclass(frozen=True)
class EdgeReading:
    state: str
    n_blocks: int
    block: int
    mean: Optional[float]           # per-bar gross, fraction
    half_width: Optional[float]
    #: F68 / CL-210: T-R14's break-even cost per bar, fraction — NOT the
    #: ruled SESOI (research/sesoi.py), which no gate reads.
    breakeven: Optional[float]
    basis: str

    def as_record(self) -> dict:
        return {"state": self.state, "n_blocks": self.n_blocks,
                "block": self.block, "mean": self.mean,
                "half_width": self.half_width, "breakeven": self.breakeven,
                "threshold": THRESHOLD_NAME,
                "basis": self.basis}


def lag1(xs: Sequence[float]) -> Optional[float]:
    """Lag-1 autocorrelation; None below 4 points or with zero variance."""
    if len(xs) < 4:
        return None
    m = sum(xs) / len(xs)
    v = sum((x - m) ** 2 for x in xs)
    if v <= 0:
        return None
    return sum((xs[i] - m) * (xs[i - 1] - m) for i in range(1, len(xs))) / v


_UNSET = object()


def edge_state(fresh: Sequence[float], *, block: int,
               breakeven=_UNSET, alpha: float = ALPHA,
               dev_rho: Optional[float] = None, sesoi=_UNSET,
               breakeven_why: Optional[str] = None) -> EdgeReading:
    """THE RULE. Block means m_1..m_n, their mean and sample variance, the
    uniform half-width hw. ABSENT iff mean + hw < SESOI; PRESENT iff
    mean - hw > 0; else UNDECIDED. Both bounds are per bar.

    `dev_rho` is the lag-1 autocorrelation of the SAME rule's block means on
    its dev bars (before the seam — reading them judges nothing). Positive
    dependence makes a plug-in variance too small, so the variance is
    inflated by (1+rho)/(1-rho) (Lo 2002's AR(1) correction for the Sharpe
    ratio's standard error, grade A); negative dependence is NOT deflated,
    because narrowing a bound on a dev estimate is the anti-conservative
    direction. Above `RHO_CAP` the reading can never be ABSENT.

    `sesoi=` is the legacy keyword for `breakeven=` (F68 / CL-210); passing
    both is refused, and passing neither is refused.

    F68 / CL-1272 (session A2, 2026-12-21): `breakeven_why` is the caller's
    CAUSE for a None break-even, and the basis carries it. The basis named
    the cost registry whenever the break-even was None, while the one store
    caller passes None for a strategy with NO T2 DEPLOYMENT, whatever the
    registry can price: 55 of the 165 readings on record named a registry gap
    that was not their cause. A caller that gives no cause gets a basis that
    says so and names both candidates, never one as the cause."""
    if breakeven is _UNSET and sesoi is _UNSET:
        raise EdgeCheckMisuse("edge_state needs its break-even threshold")
    if breakeven is not _UNSET and sesoi is not _UNSET:
        raise EdgeCheckMisuse("breakeven= and its legacy alias sesoi= both given")
    breakeven = sesoi if breakeven is _UNSET else breakeven
    bm = block_means(list(fresh), block)
    n = len(bm)
    if breakeven is None:
        why = (str(breakeven_why) if breakeven_why else
               "no cause given by the caller (the registry may not price this "
               "instrument, or no cost was supplied)")
        return EdgeReading(UNDECIDED, n, block, None, None, None,
                           f"no break-even: {why}; so no edge can be called "
                           "too small")
    if breakeven <= 0:
        raise EdgeCheckMisuse("a non-positive break-even calls every dead edge "
                              "present-or-undecided and can never retire")
    if n < MIN_BLOCKS:
        return EdgeReading(UNDECIDED, n, block, None, None, breakeven,
                           f"{n} fresh block(s) of {block} bar(s) — below the "
                           f"{MIN_BLOCKS}-block floor for a variance")
    m = sum(bm) / n
    rho = max(0.0, dev_rho) if dev_rho is not None else 0.0
    too_dependent = rho > RHO_CAP
    infl = (1 + min(rho, RHO_CAP)) / (1 - min(rho, RHO_CAP))
    var = statistics.variance(bm) * infl
    hw = uniform_half_width(var, n, rho=1.0 / RHO_TUNE_N, alpha=alpha)
    if m + hw < breakeven and not too_dependent:
        st = ABSENT
    elif m - hw > 0:
        st = PRESENT
    else:
        st = UNDECIDED
    return EdgeReading(
        st, n, block, m, hw, breakeven,
        f"{n} blocks of {block} bar(s): gross mean {m * 1e4:.2f}bps/bar, "
        f"anytime-valid half-width {hw * 1e4:.2f}bps (alpha {alpha} one-sided, "
        f"variance x{infl:.2f} for dev lag-1 rho {rho:.2f}"
        f"{'; ABOVE THE CAP, ABSENT withheld' if too_dependent else ''}), "
        f"break-even {breakeven * 1e4:.2f}bps/bar (registered round trip x the "
        f"rule's own round trips per bar; not the CL-65 SESOI) -> {st}")


def breakeven_per_bar(round_trip_bps: Optional[float],
                      trades: int, bars: int) -> Optional[float]:
    """The registered round-trip cost, spread over the bars the rule's own
    dev history took per round trip — the edge's break-even cost per bar.
    None where either is unknown. (Named `sesoi_per_bar` until F68 /
    CL-210; that name is kept below as an alias for any importer.)"""
    if round_trip_bps is None or bars <= 0 or trades <= 0:
        return None
    return (float(round_trip_bps) / 1e4) * (trades / bars)


#: Legacy name (F68 / CL-210): the same function, never a second quantity.
sesoi_per_bar = breakeven_per_bar


def check(*, family: str, params: Mapping, series: Sequence[Tuple[str, float]],
          verdict_on: str, round_trip_bps: Optional[float],
          alpha: float = ALPHA, cost_why: Optional[str] = None) -> dict:
    """One strategy's T-R14 reading from its frozen rule and its series.

    F68 / CL-1272: `cost_why` is why `round_trip_bps` is None, from the
    caller that read the cost; the reading's basis carries it (or, where the
    cost is present, why no break-even could be formed from the dev trades)."""
    from adaptive_apex.research.held_book import replay_daily_returns
    from adaptive_apex.testing.t0_parity import _rule_signals
    series = list(series)
    if not series:
        return {"state": UNDECIDED, "basis": "no series to replay"}
    dates = [d for d, _ in series]
    # F102 (CL-348): a station strategy's path is its averaged position, and
    # its trade count for the break-even is its ROUND-TRIP EQUIVALENTS on the
    # development bars, sum |change in p-bar| / 2 — the unit the creation cost
    # door reads for the station (`station_doors`), and exactly the completed
    # round trips of a 0/1 rule. Its holding runs are its episodes in the
    # market (p-bar above zero), as a 0/1 rule's are.
    from adaptive_apex.testing.averaged_position import is_station, position_path
    station = is_station(params)
    signals = (position_path(family, params, series) if station
               else _rule_signals(family, dict(params), series))
    rets, _ = replay_daily_returns(family, params, series, 0.0)
    held = positions(signals, series)
    dev = [d for d in dates if d <= verdict_on]
    runs = holding_lengths(held, dev)
    if not runs:
        return {"state": UNDECIDED,
                "basis": "the frozen rule completed no trade on its dev bars; "
                         "no holding period and no trade rate to scale by"}
    block = max(1, BLOCK_MULT * int(round(statistics.median(runs))))
    fresh, win = fresh_window(rets, held, dates, verdict_on=verdict_on)
    dev_rho = lag1(block_means([rets[d] for d in dev if d in rets], block))
    trades = len(runs)
    if station:
        prev, turn = 0.0, 0.0
        for d in dev:
            p = float(signals.get(d, prev))
            turn += abs(p - prev)
            prev = p
        trades = turn / 2.0
    if round_trip_bps is None:
        be_why = cost_why or "no round-trip cost was supplied for this strategy"
    else:
        be_why = (f"the round trip {float(round_trip_bps):.2f}bps is known but the "
                  f"rule's dev history gives {trades} trade(s) over {len(dev)} bar(s) "
                  "to spread it over")
    reading = edge_state(fresh, block=block, breakeven=breakeven_per_bar(
        round_trip_bps, trades, len(dev)), alpha=alpha, dev_rho=dev_rho,
        breakeven_why=be_why)
    out = reading.as_record()
    out.update(win)
    out.update({"verdict_on": verdict_on, "dev_trades": len(runs),
                "dev_bars": len(dev), "round_trip_bps": round_trip_bps,
                "series_last": dates[-1]})
    return out


# -------------------------------------------------------------- the stores

def _jsonl(path) -> List[dict]:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def verdict_dates(pass_rows: Sequence[Mapping],
                  fail_rows: Sequence[Mapping] = ()) -> Dict[str, str]:
    """Each strategy's verdict of record day: the FIRST judgement of its cell
    (addendum 642), where the cell is (instrument, family, interval). The
    earliest `run_on` across both ledgers, so a later re-read never moves
    the seam forward into data the holdout already saw."""
    first_by_cell: Dict[tuple, str] = {}
    cell_of: Dict[str, tuple] = {}
    for r in list(pass_rows) + list(fail_rows):
        cell = (r.get("instrument"), r.get("family"), r.get("interval") or "1d")
        d = str(r.get("run_on") or "")[:10]
        if not d:
            continue
        if cell not in first_by_cell or d < first_by_cell[cell]:
            first_by_cell[cell] = d
        if r.get("strategy_id"):
            cell_of[str(r["strategy_id"])] = cell
    return {sid: first_by_cell[c] for sid, c in cell_of.items()
            if c in first_by_cell}


def edge_check_from_stores(repo, *, on: str) -> Callable[[Mapping], dict]:
    """The injected T-R14 check for `testing/forward_judge.run_cycle`."""
    from adaptive_apex.research.held_book import load_research_series
    repo = Path(repo)
    frozen = {r["strategy_id"]: r for r in
              _jsonl(repo / "data" / "tester" / "t0_frozen.jsonl")}
    vdates = verdict_dates(
        _jsonl(repo / "data" / "loop_state" / "bg_passes.jsonl"),
        _jsonl(repo / "data" / "loop_state" / "bg_failures.jsonl"))
    # F02 (2026-10-12, CL-65 decision 3, addendum 665 — *"yes"*): T-R14's
    # break-even is the ALL-IN round trip at the size the framework deploys
    # the strategy, read from the deployment the T2 station wrote this cycle
    # (`testing/framework_deployment.py` via scripts/t2_live_run.py, which
    # `scripts/loop_tester.py` runs before the forward judge). It was the
    # RATE at the GBP 25 pilot, read as USD; "the £25 pilot cost is a label
    # that never decides". No deployment for a strategy = no cost = no SESOI,
    # so the check cannot read ABSENT on it — never the pilot rate instead.
    st_path = repo / "data" / "tester" / "t2_status.json"
    try:
        _status = (json.loads(st_path.read_text(encoding="utf-8")).get("status")
                   or {}) if st_path.exists() else {}
    except (json.JSONDecodeError, OSError):
        _status = {}
    cache = repo / "data" / "cache"

    def _check(row: Mapping) -> dict:
        sid = str(row.get("strategy_id"))
        inst = row.get("instrument") or (row.get("instruments") or [None])[0]
        fz = frozen.get(sid)
        if fz is None:
            return {"state": UNDECIDED,
                    "basis": "no frozen params (t0_frozen.jsonl)"}
        vd = vdates.get(sid) or str(row.get("verified_on") or "")[:10]
        if not vd:
            return {"state": UNDECIDED, "basis": "no verdict-of-record day"}
        rs = load_research_series(str(inst), cache)
        dep = (_status.get(sid) or {}).get("deployment") or {}
        rt = (dep.get("dial_at_deployed") or {}).get("all_in_round_trip_bps")
        cost_basis = (
            f"all-in round trip {rt:.2f}bps at the deployed GBP "
            f"{dep.get('deployed_gbp')} (addendum 665, decision 3)"
            if rt is not None else
            "no deployed-size cost for this strategy ("
            + str(dep.get("why") or "no deployment row") [:120]
            + "): no break-even, so ABSENT cannot be read")
        # F68 / CL-1272: the reading's basis names THIS cause (no T2
        # deployment), never the cost registry it named before.
        out = check(family=fz["family"], params=fz.get("params", {}),
                    series=rs.rows, verdict_on=vd, round_trip_bps=rt,
                    cost_why=None if rt is not None else
                    "no T2 deployment carries a deployed-size cost for this "
                    "strategy (" + str(dep.get("why") or "no deployment row")[:120]
                    + "), whatever the registry can price")
        out["cost_basis"] = cost_basis
        out["series_symbol"] = rs.symbol
        out["series_declared"] = rs.declared
        return out

    return _check
