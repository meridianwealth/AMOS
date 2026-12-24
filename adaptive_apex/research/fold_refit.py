"""The sample-size door's reading: walk-forward WITH per-fold refit, plus the holdout.

F176 / CL-697, session A3, 2026-11-16. RULED by Hussain (ledger note
f5c169cc under addendum 1231, *"yes with two conditions"*): *"the creation
judge's sample-size door is judged on walk-forward WITH per-fold refit (purge
and embargo at least the maximum holding period) plus the holdout, as one
look"*. The research and its pre-registered simulation are
`research/R-CL697-sample-size-and-basket.md` and
`scripts/mc_cl697_sample_size_basket.py`.

THE GAP (R3), NAMED BEFORE THE BUILD
====================================
The door (`robustness_gate.assemble`, `sample_sufficiency`) read the holdout
alone: about 2,016 of a daily cell's ~7,056 honest out-of-sample bars, so a
real Sharpe-0.5 edge passed 41% of the time on planted worlds.
`walk_forward.plan` builds folds inside the development span and nothing
refit anything on them (CL-721). Reading those folds WITHOUT a refit is the
simulation's WFN arm: every fold's test span sat inside the sample the cell
was selected on, and the null false pass was 0.12-0.14 against 0.05.

WHAT IS REFIT, AND WHY IT IS NOT THE SIMULATION'S ARGMAX
========================================================
The simulation modelled selection as the argmax of K variants. The live judge
reads the STATION (`JUDGED_OBJECT = "station"`): the average over the
family's whole grid, so no variant is chosen by its returns. What the live
path DOES fit on the development span, and so what a fold must re-fit on its
own training span alone, is read from `run_cell_pipeline` and
`station_doors.build`:

  1. the TOLL GATE: dev gross capture per round trip against the registry
     round-trip cost times the ruled multiple, and the R6 cost band's NOT
     SURE abstention (a return statistic);
  2. the SCREEN: mean log return on position-on days against position-off
     days, dev only (a return statistic);
  3. the window FEASIBILITY: the a-priori trade-count window must fit the
     span (activity, but it is span-dependent, so it is re-asked);
  4. the station's MERGE: members whose gross development returns correlate
     at or above 0.95 are one bet (a correlation, not a return ranking, but it
     is read on the span, so it is re-read).

The pilot is NOT re-run: its continue/kill reads trade counts and regimes
spanned (`pilot_test.py`, the `kills` list), never a return figure. Stated so
a reader can check the omission rather than find it.

A fold whose training span does not select the cell contributes NO bars: the
pipeline would have had no strategy to read there. Dropping it is decided on
the training span alone, so it is not a selection on the test span. (Chosen
a priori over reading the fold as flat zeros: the two leave the PSR
statistic nearly unchanged, and zeros inflate the measured kurtosis.)

PURGE AND EMBARGO
=================
Both are set to the maximum holding period, as ruled: the longest run of an
unchanged non-zero position held by any grid member over the development
span, counted in raw bars (`max_hold_bars`). Raw bars are at least as many
as label-filtered bars over the same run, so applying the count to the
filtered folds is conservative.

DETERMINISM
===========
No clock, no randomness. The fold plan is `walk_forward.plan`'s, five
anchored steps, the simulation's and the research note's figure.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research import spec_ensemble as se
from adaptive_apex.research import walk_forward as wf

#: Walk-forward steps, anchored.
#:
#: R1 — BASIS: **chosen a priori, and the figure the ruling stood on**:
#: `walk_forward.plan`'s default, the five anchored folds the research
#: (`research/R-CL697-sample-size-and-basket.md` §9) and live-review's
#: analytic (5,040 out-of-sample bars from 6,048 development bars) used.
STEPS = 5

#: What the reading is called on the judged row.
READING = "walk_forward_refit_plus_holdout"


def capture_per_trip(series: Sequence, posmap: Mapping[int, object],
                     iidx: Mapping[str, int], dates: Sequence[str], *,
                     warmup: int, trips_per_bar: float) -> float:
    """The toll gate's statistic over `dates`: gross log return earned with
    the position held into the bar, per estimated round trip.

    ONE copy: `run_cell_pipeline` calls this for the development span and
    `refit_reading`'s selector for each fold's training span.

    **F198 / CL-37 (2026-11-19, session A1).** `trips_per_bar` is COMPLETED
    ROUND TRIPS per bar over `dates` (`pilot_test.trade_unit(...).trips_per_bar`),
    the unit `pilot_test.window_bars_for` already declares. ~~`trips =
    max(trips_per_bar * max(len(dates), 1) / 2, 1e-9)`~~ divided by two because
    every caller handed position FLIPS per bar; the halving was a local unit
    conversion, and with the unit fixed at the source it would halve a correct
    figure (`research/R-F198-pilot-trade-unit-wiring.md`, G2: measured on 237
    cells, the corrected capture moves 1 toll verdict)."""
    gross = 0.0
    for d in dates:
        i = iidx[d]
        if i > warmup and posmap.get(i - 1):
            gross += math.log(series[i][1] / series[i - 1][1])
    trips = max(trips_per_bar * max(len(dates), 1), 1e-9)
    return gross / trips


@dataclass(frozen=True)
class ScreenReading:
    """The screen's answer over one span."""
    present: bool
    m_on: Optional[float]
    m_off: Optional[float]
    #: "" when decided; the reason when one side has no sample
    undecidable: str = ""
    #: F08 / R-CL22-1: the calibrated reading's result line (its p-value first),
    #: "" for the coin
    line: str = ""
    #: F08 / CL-77, R-CL77-2 W1b (PROVISIONAL): the look's phase-end p
    #: (`screen_core.PhaseP`) when the caller asked for one with
    #: `Calibration.phase_cap`; a READING for `phase_ledger`, never the verdict,
    #: and never in `line` (the pool's row is the same bytes with or without it)
    phase: Optional[object] = None


@dataclass(frozen=True)
class Calibration:
    """F08 / CL-22, CL-76, R-CL22-1 (PROVISIONAL, O1): what `screen` needs to
    ask the per-shape calibrated screen instead of the coin. `trial_id` is the
    REGISTERED trial's id at both sites: the sweep's own look, and a fold's
    re-ask inside that same one look (CL-697, *"as one look"*), which opens no
    trial. `look` only varies the null's seed between a trial's folds
    ("#fold<k>"); "" is the sweep's own look."""
    shape: str
    instrument: str
    trial_id: str
    total_bars: int
    holdout_is_thin: bool = False
    available_marks: Tuple[str, ...] = ()
    look: str = ""
    #: F08 / CL-77, R-CL77-2 W1b (PROVISIONAL): passed to `run_screen` as its
    #: `phase_cap`. The sweep's own look sets `screen_core.CALIBRATION_DRAWS`,
    #: which costs no draw past the verdict's and SNAPSHOTS a look whose
    #: 999-draw p is at or below 0.010 (g < h); `phase_ledger`'s nightly job
    #: continues it. None (a fold's re-ask, every other caller): no phase p.
    phase_cap: Optional[int] = None


def screen(series: Sequence, posmap: Mapping[int, object],
           iidx: Mapping[str, int], dates: Sequence[str], *,
           warmup: int, calibrate: Optional[Calibration] = None) -> ScreenReading:
    """Mean log return on position-on bars against position-off bars over
    `dates`. ONE copy, as `capture_per_trip`.

    F08 / CL-22, CL-76, R-CL22-1 (PROVISIONAL, O1; research/R-CL22-1-fold-refit-
    screen-four-steps.md): with `calibrate`, the SAME call asks the per-shape
    calibrated screen (`calibrated_screen` -> `screen_core.run_screen`), so the
    sweep's registered look and a fold's refit re-ask one copy with one
    statistic (Varma & Simon 2006: *"all steps ... be repeated in each CV
    loop"*). Without it, the coin, bit for bit as before (the ruled
    `test_the_moved_statistics_are_the_old_arithmetic`; the CL-697 gate)."""
    if calibrate is not None:
        return calibrated_screen(
            series, posmap, iidx, dates, warmup=warmup, shape=calibrate.shape,
            instrument=calibrate.instrument, trial_id=calibrate.trial_id,
            total_bars=calibrate.total_bars,
            holdout_is_thin=calibrate.holdout_is_thin,
            available_marks=calibrate.available_marks, look=calibrate.look,
            phase_cap=calibrate.phase_cap)[0]
    on_r, off_r = [], []
    for d in dates:
        i = iidx[d]
        if i <= warmup:
            continue
        r = math.log(series[i][1] / series[i - 1][1])
        (on_r if posmap.get(i - 1) else off_r).append(r)
    if len(on_r) < 2 or len(off_r) < 2:
        return ScreenReading(False, None, None,
                             "undecidable: one side has no sample")
    m_on = sum(on_r) / len(on_r)
    m_off = sum(off_r) / len(off_r)
    return ScreenReading(m_on > m_off, m_on, m_off)


def screen_frame(series: Sequence, posmap: Mapping[int, object],
                 iidx: Mapping[str, int], dates: Sequence[str], *, warmup: int,
                 total_bars: int, holdout_is_thin: bool = False):
    """F08 / CL-22, CL-76: the development span as `screen_core.DevFrame`, read
    EXACTLY as `screen` reads it: the bar's log return against the position
    held going into it (`posmap[i - 1]`), over `dates` only, past the warmup.
    The holdout is not in `dates`, so it cannot reach the frame."""
    import numpy as np
    from adaptive_apex.research.screen_core import DevFrame
    rets, pos = [], []
    for d in dates:
        i = iidx[d]
        if i <= warmup:
            continue
        rets.append(math.log(series[i][1] / series[i - 1][1]))
        pos.append(float(posmap.get(i - 1) or 0))
    return DevFrame(returns=np.asarray(rets, dtype=float),
                    positions=np.asarray(pos, dtype=float),
                    dev_bars=len(dates), total_bars=int(total_bars),
                    holdout_bars=int(total_bars) - len(dates),
                    holdout_is_thin=bool(holdout_is_thin))


def calibrated_screen(series: Sequence, posmap: Mapping[int, object],
                      iidx: Mapping[str, int], dates: Sequence[str], *,
                      warmup: int, shape: str, instrument: str, trial_id: str,
                      total_bars: int, holdout_is_thin: bool = False,
                      available_marks: Sequence[str] = (), look: str = "",
                      phase_cap: Optional[int] = None):
    """F08 / CL-22, CL-76 (ratified, ledger addendum 1095; recorded 1581): the
    sweep's REGISTERED screen through `screen_core.run_screen`, the per-shape
    statistic calibrated against its own null at the ruled 5% false-pass level,
    in place of `screen`'s bare mean comparison (the coin: 0.750 pass rate on
    17,165 looks, research/R-F08-screen-wiring-2026-11-20.md).

    Returns (ScreenReading, result line). The reading's `present` is the
    calibrated verdict; `m_on`/`m_off` are reported beside it, as the coin's
    were. A refusal by the core (persistence, a thin frame, a level below the
    calibration's floor) is `present=False` with the refusal as `undecidable`,
    never a pass. The seed is derived from the trial id, so a re-read of the
    same trial draws the same null (S8). `screen` itself is unchanged: a fold's
    refit re-asks it on unregistered training spans, which `run_screen`
    refuses by design (a look with no trial id)."""
    import hashlib
    from adaptive_apex.research import screen_core as sc
    from adaptive_apex.research.shape_family_map import SpecSilent
    coin = screen(series, posmap, iidx, dates, warmup=warmup)
    # R-CL22-1: `look` ("#fold<k>") varies a fold's null seed; the trial id
    # handed to the core stays the registered one
    seed = int.from_bytes(hashlib.sha256((trial_id + look).encode("utf-8")).digest()[:8], "big")
    try:
        frame = screen_frame(series, posmap, iidx, dates, warmup=warmup,
                             total_bars=total_bars, holdout_is_thin=holdout_is_thin)
        out = sc.run_screen(instrument=instrument, shape=shape, trial_id=trial_id,
                            frame=frame, seed=seed, available_marks=available_marks,
                            phase_cap=phase_cap)
    except (sc.ScreenRefused, SpecSilent) as exc:
        why = f"screen refused: {type(exc).__name__}: {exc}"[:300]
        return ScreenReading(False, coin.m_on, coin.m_off, why, why), why
    # R-CL77-2 W1b: the pool's line is the line without the phase p, so a row
    # written with the snapshot on is byte-identical to one written without it
    import dataclasses as _dc
    line = _dc.replace(out, phase=None).result_summary()
    return ScreenReading(bool(out.present), coin.m_on, coin.m_off, "", line,
                         phase=out.phase), line


def max_hold_bars(positions: Mapping[str, Sequence], upto: int) -> int:
    """The longest run of one unchanged non-zero position held by any member,
    over the first `upto` raw bars of each member's path (positions from
    warmup, as `station_doors.StationBuild.positions` carries them)."""
    longest = 0
    for path in positions.values():
        run, prev = 0, None
        for p in list(path)[:max(upto, 0)]:
            if p and p == prev:
                run += 1
            elif p:
                run = 1
            else:
                run = 0
            prev = p
            longest = max(longest, run)
    return longest


@dataclass(frozen=True)
class FoldRead:
    index: int
    train_bars: int
    test_bars: int
    #: True where the fold's own training span selected the cell
    selected: bool
    reason: str
    #: the refit station's net return on the fold's test bars (empty when
    #: not selected)
    returns: Tuple[float, ...] = ()
    bets: int = 0


@dataclass(frozen=True)
class RefitReading:
    """The door's input: the folds' refit out-of-sample returns, then the
    holdout's, as one look."""
    folds: Tuple[FoldRead, ...]
    held: Tuple[float, ...]
    purge: int
    embargo: int
    plan_summary: str
    notes: Tuple[str, ...] = field(default_factory=tuple)
    #: F01 / CL-1294: True for the door's reading (the ruled anchored walk-forward); False for the
    #: ROLLING shadow `validation_shadow` records beside it, never read by a door.
    anchored: bool = True

    @property
    def oos(self) -> Tuple[float, ...]:
        out = []
        for f in self.folds:
            out.extend(f.returns)
        return tuple(out)

    @property
    def returns(self) -> Tuple[float, ...]:
        return self.oos + self.held

    @property
    def observations(self) -> int:
        return len(self.returns)

    def walk_forward_only(self) -> dict:
        """The folds' out-of-sample returns alone, read with the judge's own
        estimator (mean over sample sd, ddof 1, per bar: `performance_profile`
        CONVENTION), so it annualises as dev and holdout do."""
        xs = self.oos
        sr = None
        if len(xs) > 1:
            m = sum(xs) / len(xs)
            var = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
            sr = m / math.sqrt(var) if var > 0 else 0.0
        return {"sharpe_per_bar": sr, "bars": len(xs),
                "basis": "folds' refit out-of-sample returns only, holdout excluded "
                         "(CL-978); mean / sample sd, ddof 1, per bar"}

    def record(self) -> dict:
        return {
            "reading": READING,
            "steps": STEPS, "anchored": self.anchored,
            "purge": self.purge, "embargo": self.embargo,
            "purge_basis": "max holding period, raw bars, any grid member, "
                           "development span (ruled f5c169cc)",
            "plan": self.plan_summary,
            "folds": [{"index": f.index, "train_bars": f.train_bars,
                       "test_bars": f.test_bars, "selected": f.selected,
                       "reason": f.reason, "bets": f.bets,
                       "read_bars": len(f.returns)} for f in self.folds],
            "oos_bars": len(self.oos), "holdout_bars": len(self.held),
            "observations": self.observations,
            # F184 / CL-978 (R-CL978-1 (a), PROVISIONAL, session A6): the folds'
            # OWN Sharpe, apart from the holdout. The door reads the two
            # concatenated; the forward expectation needs the walk-forward alone
            # (`forward_expectation.WALK_FORWARD_READMITTED`). None, never 0,
            # where fewer than two fold bars were read.
            "walk_forward_only": self.walk_forward_only(),
            "refit": ["toll gate", "cost band NOT SURE", "screen",
                      "window feasibility", "station merge"],
            "not_refit": {"pilot": "reads trade counts and regimes spanned, "
                                   "never a return figure"},
            "notes": list(self.notes),
        }


def station_net_on(sb, bets) -> Tuple[float, ...]:
    """The station rebuilt with `bets`, its net return on the judge's
    label-filtered dates, priced at the build's own fill split."""
    from adaptive_apex.research import station_doors as sd
    st = sd.priced(se.ensemble(
        {k: list(v) for k, v in sb.positions.items()},
        dates=sb.station.dates, logret=list(sb.logret),
        cost=sb.station.cost, bets=bets, weighting=sb.weighting,
        omitted=dict(sb.station.omitted) if sb.station.omitted else (),
        charge=sb.station.charge),
        sb.split)
    keep = {d for d, _ in sb.dated}
    return tuple(st.net[i] for i, d in enumerate(st.dates) if d in keep)


SelectFn = Callable[[Sequence[str]], Tuple[bool, str]]


def refit_reading(sb, select: SelectFn, *, purge: int, embargo: int,
                  steps: int = STEPS,
                  line: float = se.MERGE_LINE,
                  anchored: bool = True) -> RefitReading:
    """Read the station walk-forward with every dev-fitted step re-fit on each
    fold's training span, then append the holdout as the judge reads it.

    `sb` is the judge's `station_doors.StationBuild`. `select(train_dates)`
    re-asks the pipeline's selection (toll gate, cost band, screen, window
    feasibility) on the training span's label-filtered dates ONLY and
    returns (selected, reason). The station's merge is re-read on the same
    training span. The holdout returns are the judge's own, built with the
    development-span merge, unchanged.

    `anchored` (F01 / CL-1294): the door's reading is anchored, as ruled, and is
    the default. `anchored=False` reads the ROLLING walk-forward on the same
    folds' test spans, each fold re-fit on its own fixed-length training window
    (`walk_forward.plan`), for the recorded-only shadow `validation_shadow`:
    the rolling-versus-anchored comparison means something only where each fold
    is RE-FIT, which this function does and `run_specifications.walk_forward_score`
    (fixed parameters, "0 of 24 tests showed any difference") does not.
    """
    dates = [d for d, _ in sb.dated]
    dev_n = sb.dev_n
    held = tuple(r for _, r in sb.dated[dev_n:])
    notes = []
    try:
        plan = wf.plan(range(dev_n), steps=steps, anchored=anchored,
                       purge=purge, embargo=embargo)
    except wf.WalkForwardMisuse as exc:
        return RefitReading(folds=(), held=held, purge=purge,
                            embargo=embargo, plan_summary="no plan",
                            notes=(f"no walk-forward formed: {exc}; the "
                                   "reading is the holdout alone",),
                            anchored=anchored)
    notes.extend(plan.notes)
    folds = []
    for fold in plan.folds:
        train_dates = [dates[i] for i in fold.train]
        ok, why = select(train_dates)
        if not ok:
            folds.append(FoldRead(fold.index, len(fold.train),
                                  len(fold.test), False, why))
            continue
        # the training span is one contiguous block of rows: 0..len(train)-1
        # when anchored, a fixed-length window ending before the purge when
        # rolling (CL-1294). Anything else is a plan this reading cannot use.
        lo, hi = fold.train[0], fold.train[-1]
        if hi - lo != len(fold.train) - 1 or (anchored and lo != 0):
            raise wf.WalkForwardMisuse(
                "refit_reading reads contiguous training spans only"
                + (" starting at row 0 when anchored" if anchored else ""))
        gross_train = {k: [r for _, r in v[lo:hi + 1]]
                       for k, v in sb.member_gross.items()}
        bets = se.merge_members(gross_train, line=line, linkage="complete")
        net = station_net_on(sb, bets)
        folds.append(FoldRead(fold.index, len(fold.train), len(fold.test),
                              True, why or "selected on its training span",
                              tuple(net[i] for i in fold.test), len(bets)))
    if not any(f.selected for f in folds):
        notes.append("no fold's training span selected the cell; the reading "
                     "is the holdout alone")
    return RefitReading(folds=tuple(folds), held=held, purge=purge,
                        embargo=embargo, plan_summary=plan.summary(),
                        notes=tuple(notes), anchored=anchored)


@dataclass(frozen=True)
class SplitRead:
    index: int
    test_groups: Tuple[int, ...]
    train_bars: int
    selected: bool
    reason: str
    bets: int = 0


@dataclass(frozen=True)
class CpcvReading:
    """F300 / CL-1304: the station re-fit on every CPCV split of the development span
    (`research/cpcv.py`), its out-of-sample returns assembled into paths. RECORDED beside the door's
    anchored walk-forward by `validation_shadow`; no door reads it."""
    plan: object
    splits: Tuple[SplitRead, ...]
    paths: Tuple[object, ...]

    def record(self) -> dict:
        from adaptive_apex.research import cpcv
        p = self.plan
        return {
            "reading": cpcv.READING,
            "groups": p.groups, "test_groups": p.test_groups,
            "purge": p.purge, "embargo": p.embargo,
            "purge_basis": "max holding period, raw bars, any grid member, development span "
                           "(the door's own, ruled f5c169cc), before AND after every tested group",
            "plan": p.summary(),
            "splits": [{"index": s.index, "test_groups": list(s.test_groups),
                        "train_bars": s.train_bars, "selected": s.selected,
                        "reason": s.reason, "bets": s.bets} for s in self.splits],
            "splits_selected": sum(1 for s in self.splits if s.selected),
            "distribution": cpcv.distribution(self.paths),
            "window": "development only (the holdout is the judge's)",
            "notes": list(p.notes),
        }


def cpcv_reading(sb, select: SelectFn, *, purge: int, embargo: int,
                 groups: Optional[int] = None,
                 test_groups: Optional[int] = None,
                 line: float = se.MERGE_LINE) -> CpcvReading:
    """F300 / CL-1304: the same re-fit `refit_reading` does on each walk-forward fold, done on every
    CPCV split of the development span instead: `select(train_dates)` re-asks the pipeline's
    selection on the split's training rows only (non-contiguous: the groups either side of a tested
    group, purge and embargo removed), the station's merge is re-read on the same rows, and the
    station rebuilt with those bets is read on the split's tested groups. The holdout is never
    reached: the plan is formed over `sb.dev_n` rows.

    A split whose training rows do not select contributes no bars to its paths, as a walk-forward
    fold that does not select contributes none (this module's docstring)."""
    from adaptive_apex.research import cpcv
    p = cpcv.plan(sb.dev_n,
                  groups=cpcv.GROUPS if groups is None else groups,
                  test_groups=cpcv.TEST_GROUPS if test_groups is None else test_groups,
                  purge=purge, embargo=embargo)
    dates = [d for d, _ in sb.dated]
    reads, tested = [], {}
    for s in p.splits:
        if not s.train:
            reads.append(SplitRead(s.index, s.test_groups, 0, False,
                                   "no training rows left after purge and embargo"))
            tested[s.index] = None
            continue
        ok, why = select([dates[i] for i in s.train])
        if not ok:
            reads.append(SplitRead(s.index, s.test_groups, len(s.train), False, why))
            tested[s.index] = None
            continue
        gross_train = {k: [v[i][1] for i in s.train] for k, v in sb.member_gross.items()}
        bets = se.merge_members(gross_train, line=line, linkage="complete")
        net = station_net_on(sb, bets)
        tested[s.index] = {g: [net[i] for i in range(*p.bounds[g])] for g in s.test_groups}
        reads.append(SplitRead(s.index, s.test_groups, len(s.train), True,
                               why or "selected on its training rows", len(bets)))
    return CpcvReading(plan=p, splits=tuple(reads), paths=cpcv.assemble(p, tested))
