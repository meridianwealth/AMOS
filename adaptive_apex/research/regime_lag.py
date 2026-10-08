"""How many bars the real-time regime label runs behind the truth.

**THE GAP, NAMED BEFORE THE BUILD (R3).** R-CL-15 makes regime lag gate 1's
third door — *"measured filtered-label lag < median holding period"* — and
R-CL-12 makes the same number F28's regime-lag dial. **Nothing measured it.**
`regime_estimator.score_agreement` reports agreement, persistence and
calibration between the filtered calls and the smoothed labels, and none of
those is a lag: a filter that catches every regime change twenty bars late can
still score high agreement on a long sample, and twenty bars late is precisely
what the door exists to catch.

**What the system does in its absence:** treats detection quality as a rate
when the loop needs it as a DELAY. A strategy holding for ten bars conditioned
on a label that arrives fifteen bars late is trading yesterday's regime for
its whole holding period — the door's comparison against the median hold is
the entire point.

HOW LAG IS MEASURED
====================
For each regime TRANSITION in the smoothed (hindsight) sequence — the scoring
target `smoothed_labels` already produces — count the bars until the filtered
sequence first declares the same state at or after the transition bar. The
per-transition counts are the sample; the door reads their median.

**Median, not mean, and the choice is load-bearing.** A filter that misses one
regime change entirely produces an unresolved transition of unbounded length;
a mean over such a sample is dominated by the one miss, while the median says
what the TYPICAL delay is. The misses are not dropped — they are reported
separately as `unresolved`, because "never caught up" is worse than any lag
number and must not be averaged into one.

**The same refusal discipline as `score_agreement`, inherited deliberately.**
The target must be marked SMOOTHED and the calls must NOT be — measuring lag
between two filtered sequences would measure two guesses drifting, and lag
against a filtered "truth" would flatter the filter by however much the truth
itself lags. §35 reserves the marking to make exactly this checkable.

DETERMINISM
===========
No clock, no randomness, no I/O. Timestamps are compared by sort order, which
is what the estate's `{ts: (state, marking)}` mappings already guarantee.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional


class RegimeLagMisuse(Exception):
    """The lag was asked for in a way that could not measure it."""


@dataclass(frozen=True)
class LagMeasurement:
    """The filtered label's delay behind the smoothed truth, in bars."""

    #: Bars of delay per caught transition, in chronological order.
    lags: tuple
    #: Transitions the filtered sequence NEVER caught — worse than any lag,
    #: and reported apart rather than averaged in.
    unresolved: int
    #: How many transitions the smoothed sequence contains at all.
    transitions: int
    #: **The door's number.** None where no transition was caught.
    median_lag: Optional[float]
    mean_lag: Optional[float]
    worst_lag: Optional[int]
    #: I50 / CL-03 (2026-10-05, research/R-I50-door-rulings.md §4): the bars
    #: the filtered label spent STALE across every transition — a caught
    #: transition costs its lag, a missed one costs the whole regime it
    #: missed — and the bars those regimes spanned. Their ratio is the
    #: STALE SHARE: the quantity that carries the harm of lag (the simulation
    #: found no lag quantile against the hold discriminates; this does). The
    #: door does NOT read it: ~~its bound is a number and the ruling is
    #: open~~ — RULED 2026-10-07 (addendum 623): bound 0.25, in SHADOW first;
    #: `stale_share_shadow` below is that shadow, and it still gates nothing.
    stale_bars: int = 0
    regime_bars: int = 0

    @property
    def stale_share(self) -> Optional[float]:
        """Stale bars over regime bars; None where no regime was observed."""
        return (self.stale_bars / self.regime_bars) if self.regime_bars else None

    def door_passes(self, *, median_holding_period_bars: float) -> bool:
        """Gate 1's third door: measured lag under the median hold.

        **An unmeasurable lag FAILS the door rather than passing it.** No
        caught transition means the filter's delay is unknown or unbounded,
        and a door that passed on missing evidence would wave through exactly
        the estimator the check exists to stop.
        """
        if median_holding_period_bars <= 0:
            raise RegimeLagMisuse(
                f"a median holding period of {median_holding_period_bars} bars "
                "cannot anchor the comparison; the door would pass or fail on "
                "a strategy that never holds")
        if self.median_lag is None:
            return False
        if self.unresolved > len(self.lags):
            # More misses than catches: the median of the caught ones no
            # longer describes the filter. Fail on the evidence of the misses.
            return False
        return self.median_lag < median_holding_period_bars


#: THE RULED BOUND (Hussain, in session 2026-10-07, addendum 623, a §51
#: amendment to the gate-1 door: *"I'd set the limit at 25% of the time, but
#: first run it on the side for a while, recording what it would reject
#: without rejecting anything"* — "adopt it."). Provenance of the figure
#: itself: R-I50 §4's oracle threshold, grade E, a priori, pre-registered.
STALE_SHARE_BOUND = 0.25

#: Shadow until a LATER ruling makes it binding on the shadow record. A
#: literal, not a flag a caller could flip — the same posture as
#: `selection_overfit.SelectionOverfit.gates`.
STALE_SHARE_GATES = False


def stale_share_shadow(m: Optional[LagMeasurement], *,
                       basis: str = "") -> dict:
    """What the ruled stale-share door WOULD say about one judged cell.

    **SHADOW (addendum 623).** It is persisted on every judged row and decides
    nothing: `gates` is the literal False, and the median-lag door the gate
    still reads is untouched. `would_reject` is True when the share EXCEEDS
    the bound — "25% of the time" is the most the label may be wrong and
    still pass, so equality passes. None, with the reason, where no regime
    was observed or nothing was measured: a share over zero bars is not zero,
    and an unmeasured cell must not read as one the door would pass.

    The ruling's own re-open condition is a property of the WHOLE record —
    *"the shadow record showing the bound rejects nearly everything or
    nothing"* — so this function says only what one cell would read, and the
    tally is the shadow record's (`scripts/mc_f02_gates.py`).
    """
    rec = {"statistic": "stale_share", "bound": STALE_SHARE_BOUND,
           "comparison": "<=", "gates": STALE_SHARE_GATES,
           "ruling": "addendum 623 (CL-03): shadow first, then a later "
                     "ruling on the shadow record",
           "basis": basis}
    if m is None:
        return {**rec, "value": None, "would_reject": None,
                "reason": "no lag measurement for this cell"}
    share = m.stale_share
    rec.update({"stale_bars": m.stale_bars, "regime_bars": m.regime_bars,
                "transitions": m.transitions, "unresolved": m.unresolved,
                "median_lag": m.median_lag})
    if share is None:
        return {**rec, "value": None, "would_reject": None,
                "reason": "no regime observed: a share over zero bars is "
                          "undefined, not zero"}
    return {**rec, "value": share, "would_reject": share > STALE_SHARE_BOUND,
            "reason": (f"label stale {m.stale_bars} of {m.regime_bars} "
                       f"regime bars ({share:.3f}) vs bound "
                       f"{STALE_SHARE_BOUND}")}


def _sequence(labels: Mapping, *, expected_marking: str, forbid: str,
              role: str) -> list:
    ordered = []
    for ts in sorted(labels):
        value = labels[ts]
        if not (isinstance(value, tuple) and len(value) == 2):
            raise RegimeLagMisuse(
                f"{role} at {ts} is not a (state, marking) pair. The marking "
                "is what makes filtered-versus-smoothed checkable at all.")
        state, marking = value
        if marking == forbid:
            raise RegimeLagMisuse(
                f"{role} at {ts} is marked {forbid}. Lag measured against the "
                "wrong information set flatters the filter by however much "
                "the 'truth' itself lags — the same refusal score_agreement "
                "makes, for the same reason.")
        if marking != expected_marking:
            raise RegimeLagMisuse(
                f"{role} at {ts} carries marking {marking!r}, not "
                f"{expected_marking!r}; §35 admits no third condition.")
        ordered.append((ts, state))
    return ordered


def measure_lag(filtered: Mapping, smoothed: Mapping) -> LagMeasurement:
    """Bars between each smoothed transition and the filter catching it.

    `filtered` — {ts: (state, "FILTERED")}, the real-time calls.
    `smoothed` — {ts: (state, "SMOOTHED")}, the hindsight labels.
    Only timestamps present in BOTH are compared, so a warm-up gap at the
    start of the filtered series shortens the sample rather than counting as
    lag.
    """
    calls = _sequence(filtered, expected_marking="FILTERED",
                      forbid="SMOOTHED", role="filtered call")
    truth = _sequence(smoothed, expected_marking="SMOOTHED",
                      forbid="FILTERED", role="smoothed label")
    if not calls or not truth:
        raise RegimeLagMisuse(
            "an empty sequence has no lag. 'Not measured' must not be "
            "reported as a delay of zero.")

    shared = sorted(set(dict(calls)) & set(dict(truth)))
    if len(shared) < 2:
        raise RegimeLagMisuse(
            f"{len(shared)} shared timestamp(s) between the filtered and "
            "smoothed sequences — lag needs an overlapping span to count "
            "bars in.")
    call_at = dict(calls)
    truth_at = dict(truth)

    lags = []
    unresolved = 0
    transitions = 0
    stale_bars = 0
    regime_bars = 0
    previous_state = truth_at[shared[0]]
    for i in range(1, len(shared)):
        ts = shared[i]
        state = truth_at[ts]
        if state == previous_state:
            continue
        transitions += 1
        caught = None
        end = len(shared)
        for j in range(i, len(shared)):
            if truth_at[shared[j]] != state:
                end = j      # the regime ended here
                break
            if caught is None and call_at[shared[j]] == state:
                caught = j - i
        length = end - i
        regime_bars += length
        if caught is None:
            unresolved += 1
            stale_bars += length          # the whole regime, on a stale label
        else:
            lags.append(caught)
            stale_bars += caught
        previous_state = state

    ordered = sorted(lags)
    median = None
    if ordered:
        mid = len(ordered) // 2
        median = (float(ordered[mid]) if len(ordered) % 2
                  else (ordered[mid - 1] + ordered[mid]) / 2.0)
    return LagMeasurement(
        lags=tuple(lags), unresolved=unresolved, transitions=transitions,
        median_lag=median,
        mean_lag=(sum(lags) / len(lags)) if lags else None,
        worst_lag=max(lags) if lags else None,
        stale_bars=stale_bars, regime_bars=regime_bars)
