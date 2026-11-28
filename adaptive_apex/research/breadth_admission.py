"""Breadth admission and the never-fall record — CL-35 and CL-18, as ruled.

**THE GAP, NAMED BEFORE THE BUILD (R3).** CL-35: *"Breadth admission is not
measured — a new family is admitted by rule form, never by whether it raises
the effective number of bets"*. CL-18's disposition (addendum 533 R5, revised
and RATIFIED 2026-10-03): *"the effective rank is measured yearly with its sd,
may never fall, and every admission must raise it by R2's 0.5"*. R2 (CL-35, the
same sitting): *"a family is admitted only when it has passed CL-76's screen on
at least one cell AND raises the book's effective rank (exp-entropy of the
correlation eigenvalue shares, on the sample correlation at 3,300 bars) by at
least 0.5"*. The measurement existed (`family_collinearity`, F24); nothing on
the admission path read it, no record of the book's breadth existed to fall,
and a family entered `EFFECTS` by edit — F04's six did, ten days after R2.

WHAT EACH PIECE DOES THAT THE ROWS' CHECKS DO NOT REQUIRE
=========================================================
* **A stream with no exposure is not a bet** (pre-registration D5).
  `family_collinearity._pearson` returns 0.0 for a constant stream, so an
  all-zero family reads as a perfectly independent one: measured 2026-10-13,
  `dead_cat` is flat on EURUSD, SPY and XAUUSD and still "added" ~0.8 to the
  16-family rank. `prepare` EXCLUDES it and names it.
* **The screen conjunct is read as RULED, and its weakness is carried on
  every verdict** (D1). The live screen passes 7,458 of 9,799 looks and
  records no p-value, so its looks read UNMEASURED, never passed. Even a
  calibrated 5% screen passes a noise family "on at least one cell" with
  probability 1 - 0.95^k; the BHY reading (CL-77 (a)'s control) was
  pre-registered as R-F13-1 and DROPPED by its own power line (0.49 < 0.50).
  It is reported beside the ruled reading and decides nothing; which reading
  governs is Hussain's (`SCREEN_LEG_FINDING`).
  *Dated note, 2026-11-16 (F76 / CL-246, session A4):* he has ruled it — BH at
  q 0.15 over the family's looks, read weekly (`SCREEN_FDR_Q`, `week_mark`).
  The literal any-look 5% and the BHY control are now both REPORTED beside it.
* **The delta is aggregated across instruments by the median** (D4): a family
  is a breadth source for the estate, not for one series.
* **Never-fall is measured on cluster representatives** (D7, reading R-F13-2).
  Small correlation eigenvalues are SPREADS between near-duplicates (Plerou et
  al. 2002; Bouchaud-Potters 2009), so the ruled rank over the full spectrum
  falls when a duplicate is pruned with no source lost — measured: the R3 cap
  takes the 16-family book from ~7.0-7.7 to ~3.6-4.1. The comparison uses the
  SAME ruled statistic over one representative per correlation cluster, PAIRED
  on one window so window drift never reads as a fall, with a moving-block
  bootstrap sd.

THE RULED NUMBERS ARE PINNED, NOT CONFIGURED: `ADMISSION_BAR` 0.5 and
`RULED_WINDOW` 3,300 are addendum 533 R2's. Everything else carries its R1
basis where it is defined.

DETERMINISM: every resample is seeded by parameter (`random.Random(seed)`);
no clock; nothing seeded from a string hash.
"""

from __future__ import annotations

import math
import os
import random
import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research import family_collinearity as fc

#: R2 (addendum 533, RATIFIED 2026-10-03): "raises the book's effective rank
#: ... by at least 0.5". A ruling, pinned.
ADMISSION_BAR = 0.5
#: R2: "on the sample correlation at 3,300 bars". A ruling, pinned.
RULED_WINDOW = 3300
#: One-sided 5%, the estate's ruled level (screen_core.FALSE_PASS_LEVEL).
#: R1 — BASIS: chosen a priori (pre-registration D2).
FALL_Z = 1.645
#: Moving-block bootstrap. R1 — BASIS: chosen a priori — 20 bars is
#: screen_core.NULL_BLOCK_BARS, the estate's block length for daily
#: dependence; 200 resamples bound the sd's own Monte Carlo error near 5%.
BOOT_BLOCK = 20
BOOT_DRAWS = 200
#: The materiality floor on a FALL (pre-registration addendum 2, D8). R1 —
#: BASIS: primary — addendum 533 R5 as ratified: "measured yearly with its sd
#: (0.10 at 3,300 bars)". A drop inside the ruled measurement's own noise is
#: not a fall. D7 (significance alone) was REFUTED by the gate: a rho-0.999
#: copy's removal, delta -0.002, read FALL in 47.5% of development reps.
FALL_FLOOR = 0.10
#: Cluster cut for representatives. R1 — BASIS: chosen a priori — rho 0.50,
#: the level F04's pre-registration fixed as half of addendum 533's simulated
#: within-theme 0.70 (pre-registration addendum D7).
REP_CUT_RHO = 0.50


class BreadthMisuse(Exception):
    """A breadth figure the inputs cannot honestly support."""


# ---- the streams --------------------------------------------------------------
@dataclass(frozen=True)
class Prepared:
    streams: Mapping[str, Tuple[float, ...]]
    bars: int
    excluded: Mapping[str, str]
    exposure: Mapping[str, float]


def prepare(streams: Mapping[str, Sequence[float]],
            window: int = RULED_WINDOW) -> Prepared:
    """Aligned on the common prefix, the newest `window` bars, constant
    streams EXCLUDED and named (D5). Exposure = share of non-zero bars,
    reported beside each stream and never a floor."""
    if not streams:
        raise BreadthMisuse("no streams")
    length = min(len(v) for v in streams.values())
    w = min(window, length)
    kept, excluded, exposure = {}, {}, {}
    for name in sorted(streams):
        s = tuple(float(x) for x in list(streams[name])[:length][-w:])
        exposure[name] = (sum(1 for x in s if x != 0.0) / len(s)) if s else 0.0
        if len(s) < 2 or max(s) == min(s):
            excluded[name] = ("no exposure in the window: a constant stream "
                              "has no correlation and is not a bet")
            continue
        kept[name] = s
    return Prepared(streams=kept, bars=w, excluded=excluded, exposure=exposure)


def _sweeps(n: int) -> int:
    # family_collinearity.eigenvalues does one Jacobi rotation per sweep and
    # stops at convergence; its default 200 is not enough above ~18 streams
    # (measured 2026-10-13: error 0.018 at N=22). Sized to converge.
    return max(200, 12 * n * n)


def correlation(streams: Mapping[str, Sequence[float]]) -> Tuple[List[str], List[List[float]]]:
    """(sorted names, Pearson correlation matrix). The same arithmetic as
    `family_collinearity.correlation_matrix` on equal-length streams, in numpy
    because the paired bootstrap calls it thousands of times; a constant
    stream is REFUSED here, never read as correlation 0 (D5)."""
    import numpy as np
    names = sorted(streams)
    if len(names) < 2:
        raise BreadthMisuse("a correlation needs at least two streams")
    length = min(len(streams[k]) for k in names)
    x = np.asarray([list(streams[k])[:length] for k in names], dtype=float)
    sd = x.std(axis=1)
    if np.any(sd <= 0.0):
        flat = [n for n, v in zip(names, sd) if v <= 0.0]
        raise BreadthMisuse(f"constant stream(s) {flat} have no correlation")
    return names, np.corrcoef(x).tolist()


def effective_rank(streams: Mapping[str, Sequence[float]]) -> float:
    """The ruled statistic: exp-entropy of the correlation eigenvalue shares.
    The spectrum is `family_collinearity.eigenvalues` — the estate's one
    implementation, pinned against numpy by F24's tests."""
    if len(streams) == 1:
        return 1.0
    _names, matrix = correlation(streams)
    return fc.effective_number_of_bets(fc.eigenvalues(matrix, sweeps=_sweeps(len(matrix))))


# ---- cluster representatives (D7) ---------------------------------------------
def clusters(streams: Mapping[str, Sequence[float]],
             cut_rho: float = REP_CUT_RHO) -> Tuple[Tuple[str, ...], ...]:
    """Average-linkage agglomeration on sqrt(0.5 (1 - rho)), merged while the
    closest pair sits at or below the distance of `cut_rho`. Deterministic:
    ties break on the sorted names."""
    names = sorted(streams)
    if len(names) < 2:
        return tuple((n,) for n in names)
    _n, m = correlation(streams)
    idx = {n: i for i, n in enumerate(names)}
    dist = lambda a, b: math.sqrt(max(0.0, 0.5 * (1.0 - m[idx[a]][idx[b]])))
    cut = math.sqrt(0.5 * (1.0 - cut_rho))
    groups: List[List[str]] = [[n] for n in names]
    while len(groups) > 1:
        best = None
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                d = sum(dist(a, b) for a in groups[i] for b in groups[j]) / (
                    len(groups[i]) * len(groups[j]))
                if best is None or d < best[0] - 1e-15:
                    best = (d, i, j)
        if best[0] > cut + 1e-12:
            break
        _d, i, j = best
        groups[i] = sorted(groups[i] + groups[j])
        del groups[j]
    return tuple(sorted(tuple(g) for g in groups))


def _standardised(s: Sequence[float]) -> List[float]:
    mu = sum(s) / len(s)
    sd = math.sqrt(sum((x - mu) ** 2 for x in s) / len(s))
    return [(x - mu) / sd for x in s] if sd > 0 else [0.0] * len(s)


def representatives(streams: Mapping[str, Sequence[float]],
                    cut_rho: float = REP_CUT_RHO) -> Dict[str, List[float]]:
    """One stream per cluster: the equal-weight mean of its standardised
    members, keyed by the cluster's members joined with '+'."""
    out = {}
    for group in clusters(streams, cut_rho):
        z = [_standardised(streams[g]) for g in group]
        out["+".join(group)] = [sum(col) / len(z) for col in zip(*z)]
    return out


def representative_rank(streams: Mapping[str, Sequence[float]],
                        cut_rho: float = REP_CUT_RHO) -> float:
    return effective_rank(representatives(streams, cut_rho))


# ---- paired comparison --------------------------------------------------------
def _block_indices(n: int, rng: random.Random, block: int) -> List[int]:
    idx: List[int] = []
    while len(idx) < n:
        start = rng.randrange(0, max(n - block, 1))
        idx.extend(range(start, min(start + block, n)))
    return idx[:n]


@dataclass(frozen=True)
class Paired:
    old: float
    new: float
    sd: float
    draws: int
    seed: int

    @property
    def delta(self) -> float:
        return self.new - self.old


def paired(streams: Mapping[str, Sequence[float]], old: Sequence[str],
           new: Sequence[str], statistic=effective_rank, *, seed: int,
           draws: int = BOOT_DRAWS, block: int = BOOT_BLOCK) -> Paired:
    """statistic(new) - statistic(old) on ONE window, with the moving-block
    bootstrap sd of that difference (the same resampled bars for both)."""
    missing = sorted((set(old) | set(new)) - set(streams))
    if missing:
        raise BreadthMisuse(f"streams absent: {missing}")
    a = statistic({k: streams[k] for k in old})
    b = statistic({k: streams[k] for k in new})
    n = len(next(iter(streams.values())))
    rng = random.Random(seed)
    diffs = []
    for _ in range(draws):
        idx = _block_indices(n, rng, block)
        bs = {k: [streams[k][i] for i in idx] for k in set(old) | set(new)}
        try:
            diffs.append(statistic({k: bs[k] for k in new})
                         - statistic({k: bs[k] for k in old}))
        except (BreadthMisuse, fc.CollinearityMisuse):
            continue        # a resample that made a stream constant
    sd = statistics.stdev(diffs) if len(diffs) > 1 else float("nan")
    return Paired(old=a, new=b, sd=sd, draws=len(diffs), seed=seed)


FALL, HOLDS = "FALL", "HOLDS"


@dataclass(frozen=True)
class MembershipAct:
    """One membership change, read against R5's never-fall."""
    label: str
    representative: Paired
    raw: Paired
    state: str
    #: The act only ADDS families (old a strict subset of new): never a FALL
    #: (CL-266, ruled by Hussain, addendum 729).
    addition_only: bool = False
    #: What the representative statistic alone reads, before the addition rule:
    #: kept so a held addition the statistic would call a FALL stays visible.
    statistic_state: str = ""

    def as_dict(self) -> dict:
        r, w = self.representative, self.raw
        return {"label": self.label, "state": self.state,
                "addition_only": self.addition_only,
                "statistic_state": self.statistic_state or self.state,
                "representative": {"old": round(r.old, 4), "new": round(r.new, 4),
                                   "delta": round(r.delta, 4), "sd": round(r.sd, 4)},
                "raw_effective_rank": {"old": round(w.old, 4), "new": round(w.new, 4),
                                       "delta": round(w.delta, 4), "sd": round(w.sd, 4)},
                "rule": (f"FALL iff representative delta < -max({FALL_Z} x sd, {FALL_FLOOR}); "
                         "an act that only ADDS families is never a FALL (CL-266, addendum 729)")}


def never_fall(streams: Mapping[str, Sequence[float]], old: Sequence[str],
               new: Sequence[str], *, label: str, seed: int,
               draws: int = BOOT_DRAWS) -> MembershipAct:
    """R5 on a membership act, by reading R-F13-2: the representative rank,
    paired; the raw ruled rank is reported beside it, never hidden.

    ADDITION-ONLY RULE (CL-266, ruled "adopt" by Hussain, addendum 729): an act
    whose old membership is a strict subset of its new one is never a FALL. The
    hard cut at REP_CUT_RHO lets a family that BRIDGES two clusters merge them,
    so the statistic alone read a bridging addition as a fall (representative
    delta about -0.80 while the raw rank rose 0.39 to 0.48;
    `artifacts/breaktest_rf77_2_2026-10-15/cl266/`). No change to the
    statistic passed its pre-registered bars, so the statistic stays and this
    rule sits over it. The rule was designed after those rounds and was not
    pre-registered; it was presented as such. Both deltas are still computed
    and recorded, and `statistic_state` keeps what the statistic alone read.
    KNOWN GAP, stated with the ruling: an act that adds a bridge AND drops
    something reads by the statistic, so the false alarm can recur there; and
    once a bridge is in, a later drop of the source it merged reads as the
    statistic always read it (R-F13-2's own property, not this rule's)."""
    rep = paired(streams, old, new, representative_rank, seed=seed, draws=draws)
    raw = paired(streams, old, new, effective_rank, seed=seed, draws=draws)
    statistic = FALL if rep.delta < -max(FALL_Z * rep.sd, FALL_FLOOR) else HOLDS
    addition_only = set(old) < set(new)
    state = HOLDS if addition_only else statistic
    return MembershipAct(label=label, representative=rep, raw=raw, state=state,
                         addition_only=addition_only, statistic_state=statistic)


# ---- admission (R2) -------------------------------------------------------------
@dataclass(frozen=True)
class ScreenLeg:
    state: str          # PASSED / NOT_PASSED / UNMEASURED — the RULED reading
    looks: int
    measured: int
    survivors: Tuple[str, ...]
    reason: str
    #: The BHY reading (CL-77 (a)'s control), REPORTED beside the ruled one —
    #: tested as R-F13-1 and DROPPED by its pre-registered power line.
    bhy_state: str = "UNMEASURED"
    bhy_survivors: Tuple[str, ...] = ()
    #: CL-246: the literal any-look 5% reading, ruled until 2026-11-16 and REPORTED since,
    #: deciding nothing; and the looks dated on or after the weekly mark, left to the next one.
    literal_state: str = "UNMEASURED"
    deferred: int = 0


#: The per-look level. R1 — BASIS: primary — screen_core.FALSE_PASS_LEVEL,
#: CL-76 ruling (a).
SCREEN_LEVEL = 0.05

#: What the gate measured about the ruled conjunct, carried on every verdict
#: so no reader takes a PASSED screen leg as evidence against noise.
SCREEN_LEG_FINDING = (
    "R2's screen conjunct is NOT load-bearing as worded: 'passed on at least "
    "one cell' at 5% per cell admits a null family 65% of the time at 20 "
    "cells and 95% at 60 (scripts/mc_f13_breadth.py I1, 4,000 reps); the BHY "
    "reading holds nulls under 5% but reached power 0.49 at 10% edge cells "
    "over 60, under its pre-registered 0.50, and was dropped")


#: *Dated addition, 2026-11-13 (F76 / CL-246, session A6; ledger addendum 1006 ruled "measure,
#: then decide"):* the measurement 1006 asks for, carried beside the finding so a reader of a
#: verdict finds the table. It ADOPTS NOTHING: `SCREEN_LEVEL` and `screen_leg` are unchanged, and
#: both bars (the fake rate and the catch rate) are Hussain's, set after he reads it.
SCREEN_LEG_MEASURED = (
    "measured at estate scale for addendum 1006 (scripts/mc_cl246_screen_leg.py, "
    "artifacts/cl246_screen_leg_2026-11-13/, seeds 20261113 and 20261114): the ruled any-look "
    "pass at 5% admits 0.998-1.000 of null families at about 198 looks a week; BHY at 0.05 "
    "admits 0.003-0.012 and misses 0.01-0.04 of real families at the as-passed edge but "
    "0.80-0.87 at half of it; no bar is adopted — both are Hussain's")


#: *Dated addition, 2026-11-16 (F76 / CL-246, session A4):* the screen leg's admission
#: reading is **BH (Benjamini & Hochberg 1995, procedure (1), c = 1) at q 0.15 over every look
#: of the family, read weekly**. R1 — BASIS: RULED by Hussain, "yes" (MILESTONE_LEDGER.md,
#: dated note under addendum 1232, 2026-11-16), the bar addendum 1006 reserved to him; the
#: figure derived from data by A6's pre-registered expected loss (scripts/mc_cl246_loss.py,
#: artifacts/cl246_screen_leg_2026-11-13/loss_result.json: flat band 0.075-0.20 in arm A and
#: 0.10-0.30 in arm B). BH, not BHY: it rests on positive dependence within a family, which
#: is plausible and not established (stated with the ruling).
SCREEN_FDR_Q = 0.15


def week_mark(as_of: str) -> str:
    """The weekly mark a reading on `as_of` stands on: the Monday (ISO 8601 week start) of
    `as_of`'s own week. Looks dated before it are read; looks dated on or after it wait for
    the next mark, so `tools/breadth.py admit` gives one answer on every day of a week. The
    measurement read at each week's end (`mc_cl246_screen_leg.py` scheme `weekly`); reading
    more often is more looks at accumulating data (Armitage, McPherson & Rowe 1969), which
    the ruled figures did not measure. The Monday is chosen a priori (ISO's week)."""
    from datetime import date, timedelta
    d = date.fromisoformat(str(as_of)[:10])
    return (d - timedelta(days=d.weekday())).isoformat()


def look_date(trial_id: str) -> Optional[str]:
    """The ISO date in a CL-113 screen id, `SCREEN-{instrument}-{shape}-{rule}-{date}-{seq}`,
    whose date may carry a time (`2026-11-16 01:55`); None when the id carries no date."""
    from datetime import date
    parts = str(trial_id).split("-")
    if len(parts) < 6:
        return None
    text = "-".join(parts[-4:-1])[:10]
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        return None


def screen_leg(looks, *, family: str, as_of: Optional[str] = None) -> ScreenLeg:
    """R2's first conjunct as RULED since 2026-11-16 (CL-246): BH at `SCREEN_FDR_Q` over
    every look of the family that the weekly mark of `as_of` reads (all looks when `as_of`
    is None — a replay or a bench, never the admission tool). A look with no measured p
    counts in m at p = 1 and never passes; so does a look whose date cannot be placed
    against the mark. A family with no measured look is UNMEASURED. Reported beside it,
    deciding nothing: the literal any-look 5% (the reading ruled until CL-246) and the BHY
    phase-end control (R-F13-1, dropped by its gate; see `SCREEN_LEG_FINDING`)."""
    from adaptive_apex.research import look_ledger as LL
    looks = list(looks)
    deferred = 0
    if as_of is not None:
        mark = week_mark(as_of)
        kept = []
        for lk in looks:
            day = look_date(lk.trial_id)
            if day is None:
                kept.append(LL.Look(trial_id=lk.trial_id, p_value=None, shape=lk.shape,
                                    instrument=lk.instrument, rule=lk.rule,
                                    calibrated=lk.calibrated))
            elif day < mark:
                kept.append(lk)
            else:
                deferred += 1
        looks = kept
    if not looks:
        return ScreenLeg("UNMEASURED", 0, 0, (),
                         f"{family} has no screen look on record"
                         + (f" before the weekly mark ({deferred} wait for the next)"
                            if deferred else ""), deferred=deferred)
    measured = [lk for lk in looks if lk.p_value is not None]
    if not measured:
        return ScreenLeg("UNMEASURED", len(looks), 0, (),
                         f"{len(looks)} looks, none carries a measured p-value — "
                         "the live screen records none (CL-76's core is not wired)",
                         deferred=deferred)
    p = [1.0 if lk.p_value is None else float(lk.p_value) for lk in looks]
    rej, thr = LL.step_up(p, q=SCREEN_FDR_Q, c=1.0)
    survivors = tuple(looks[i].trial_id for i in rej)
    literal = tuple(lk.trial_id for lk in measured if lk.p_value <= SCREEN_LEVEL)
    ctl = LL.phase_end_control(looks, phase=f"admission:{family}")
    return ScreenLeg(
        "PASSED" if survivors else "NOT_PASSED", len(looks), len(measured), survivors,
        f"BH at q {SCREEN_FDR_Q}: {len(survivors)} of {len(looks)} looks survive "
        f"(threshold {thr:.3g}; {len(looks) - len(measured)} unscored"
        + (f"; {deferred} after the weekly mark {week_mark(as_of)} wait for the next"
           if as_of is not None else "") + "); reported, deciding nothing: "
        f"{len(literal)} clear the literal {SCREEN_LEVEL}, and BHY keeps "
        f"{len(ctl.discoveries)} at q {ctl.q}",
        bhy_state="PASSED" if ctl.discoveries else "NOT_PASSED",
        bhy_survivors=tuple(ctl.discoveries),
        literal_state="PASSED" if literal else "NOT_PASSED", deferred=deferred)


def family_looks(trials, family: str) -> list:
    """The family's own screen looks in a pool (`trial_registry.read`), read
    by `look_ledger.looks_from_trials`. Since CL-113 (2026-10-07) a screen id
    carries its RULE before the date — `SCREEN-{instrument}-{shape}-{rule}-
    {date}-{seq}` — so a look is this family's only by that token. Older ids
    carry no rule and are never attributed to a family by guesswork."""
    from adaptive_apex.research import look_ledger as LL
    want = family.upper()
    return [lk for lk in LL.looks_from_trials(trials)
            if len(lk.trial_id.split("-")) >= 6
            and lk.trial_id.split("-")[-5] == want]


@dataclass(frozen=True)
class InstrumentDelta:
    instrument: str
    bars: int
    book: Tuple[str, ...]
    before: float
    after: float
    excluded: Mapping[str, str] = field(default_factory=dict)

    @property
    def delta(self) -> float:
        return self.after - self.before


def instrument_delta(instrument: str, book: Mapping[str, Sequence[float]],
                     candidate: str, candidate_stream: Sequence[float],
                     window: int = RULED_WINDOW) -> InstrumentDelta:
    """ER(book + candidate) - ER(book) on one instrument, the ruled window.
    A candidate with no exposure there is refused here, never entered."""
    prep = prepare({**book, candidate: candidate_stream}, window)
    if candidate in prep.excluded:
        raise BreadthMisuse(f"{candidate} has no exposure on {instrument}")
    names = [k for k in prep.streams if k != candidate]
    if len(names) < 2:
        raise BreadthMisuse(f"a book of {len(names)} exposed streams on {instrument}")
    before = effective_rank({k: prep.streams[k] for k in names})
    after = effective_rank(prep.streams)
    return InstrumentDelta(instrument=instrument, bars=prep.bars,
                           book=tuple(names), before=before, after=after,
                           excluded=dict(prep.excluded))


ADMIT, REFUSE_BREADTH, REFUSE_SCREEN, UNMEASURED = (
    "ADMIT", "REFUSE_BREADTH", "REFUSE_SCREEN", "UNMEASURED")


@dataclass(frozen=True)
class AdmissionVerdict:
    family: str
    state: str
    median_delta: Optional[float]
    deltas: Tuple[InstrumentDelta, ...]
    screen: ScreenLeg
    reason: str

    def as_dict(self) -> dict:
        return {"family": self.family, "state": self.state,
                "median_delta": (None if self.median_delta is None
                                 else round(self.median_delta, 4)),
                "bar": ADMISSION_BAR, "window": RULED_WINDOW,
                "deltas": [{"instrument": d.instrument, "bars": d.bars,
                            "before": round(d.before, 4), "after": round(d.after, 4),
                            "delta": round(d.delta, 4), "book": list(d.book),
                            "excluded": dict(d.excluded)} for d in self.deltas],
                "screen": {"state": self.screen.state, "looks": self.screen.looks,
                           "measured": self.screen.measured,
                           "survivors": list(self.screen.survivors),
                           "bhy_state": self.screen.bhy_state,
                           "literal_state": self.screen.literal_state,
                           "deferred": self.screen.deferred,
                           "q": SCREEN_FDR_Q,
                           "reason": self.screen.reason,
                           "finding": SCREEN_LEG_FINDING,
                           # CL-246: was a second "measured" key, overwriting the count
                           "measurement": SCREEN_LEG_MEASURED},
                "reason": self.reason}


def assess(family: str, deltas: Sequence[InstrumentDelta],
           screen: ScreenLeg) -> AdmissionVerdict:
    """R2: ADMIT only when BOTH conjuncts hold. The breadth leg is never a
    gate on its own — noise is the most diversifying stream there is."""
    full = [d for d in deltas if d.bars >= RULED_WINDOW]
    if not full:
        return AdmissionVerdict(family, UNMEASURED, None, tuple(deltas), screen,
                                f"no in-scope instrument carries the ruled "
                                f"{RULED_WINDOW} bars")
    med = statistics.median(d.delta for d in full)
    if med < ADMISSION_BAR:
        return AdmissionVerdict(family, REFUSE_BREADTH, med, tuple(deltas), screen,
                                f"median delta {med:+.3f} over {len(full)} "
                                f"instruments < the ruled {ADMISSION_BAR}")
    if screen.state == "UNMEASURED":
        return AdmissionVerdict(family, UNMEASURED, med, tuple(deltas), screen,
                                f"breadth clears ({med:+.3f}); the screen leg is "
                                f"unmeasured: {screen.reason}")
    if screen.state != "PASSED":
        return AdmissionVerdict(family, REFUSE_SCREEN, med, tuple(deltas), screen,
                                f"breadth clears ({med:+.3f}); {screen.reason}")
    return AdmissionVerdict(family, ADMIT, med, tuple(deltas), screen,
                            f"median delta {med:+.3f} >= {ADMISSION_BAR} and "
                            f"{screen.reason}")


# ---- the admission register ------------------------------------------------------
REGISTER = os.path.join("config", "family_admissions.yaml")
#: R2's ratification date. An admission dated before it is PRE_RULING.
R2_RULED = "2026-10-03"
BASES = ("pre_ruling", "ruling", "r2")


@dataclass(frozen=True)
class Admission:
    family: str
    basis: str
    dated: str
    authority: str
    evidence: str = ""


def admissions_from(doc: Mapping) -> Dict[str, Admission]:
    """Validate the register. Refuses, never repairs: a family enters the
    hunt only with a dated basis, and an R2 admission only with its evidence."""
    out: Dict[str, Admission] = {}
    for raw in doc.get("admissions") or ():
        a = Admission(**{k: str(raw.get(k) or "").strip() for k in
                         ("family", "basis", "dated", "authority", "evidence")})
        if not a.family or a.basis not in BASES:
            raise BreadthMisuse(f"admission {raw!r}: family and a basis in {BASES}")
        if len(a.dated) != 10 or a.dated[4] != "-" or a.dated[7] != "-":
            raise BreadthMisuse(f"admission {a.family}: {a.dated!r} is not a date")
        if not a.authority:
            raise BreadthMisuse(f"admission {a.family}: no authority named")
        if a.basis == "pre_ruling" and a.dated >= R2_RULED:
            raise BreadthMisuse(
                f"{a.family} dated {a.dated} is on or after R2 ({R2_RULED}); "
                "it cannot be pre-ruling")
        if a.basis == "r2" and not a.evidence:
            raise BreadthMisuse(
                f"{a.family}: an R2 admission carries its measurement "
                "(the verdict artifact) as evidence")
        if a.family in out:
            raise BreadthMisuse(f"{a.family} is admitted twice")
        out[a.family] = a
    return out


def load_admissions(root: str = ".") -> Dict[str, Admission]:
    import yaml
    with open(os.path.join(root, REGISTER), encoding="utf-8") as fh:
        return admissions_from(yaml.safe_load(fh) or {})


def unadmitted(hunted: Sequence[str], register: Mapping[str, Admission]) -> Dict[str, list]:
    """{'unadmitted': hunted with no entry, 'stale': entries hunting nothing}."""
    return {"unadmitted": sorted(set(hunted) - set(register)),
            "stale": sorted(set(register) - set(hunted))}
