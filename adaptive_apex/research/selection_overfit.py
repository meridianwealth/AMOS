"""The four selection-overfit validators, assembled into ONE shadow block.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Four validators are built, shipped
and reach the judge's path from nowhere (faults CL-25 to CL-29, cluster
F01-JUDGE-VALIDATION-SET):

  * `research/pbo.py` — CSCV. **Ruled RECORDED by R-CL-23** (*"PBO is
    recorded, not gated"*) and recorded nowhere: no `pbo` field exists on any
    judged row in `bg_passes.jsonl` or `bg_failures.jsonl`. Its only importer
    is `research/measurement_runner.py`, the library backtest. (CL-27's row
    names `walk_forward.py` as a second importer; it is not one — `pbo` appears
    there in a docstring sentence at `:39` and in no import.)
  * `research/monte_carlo.py` `signal_permutation` — Masters' timing test.
    CL-28's row says *"zero callers"*; re-verified 2026-10-08 that is **no
    longer true and the correction makes it worse**: `research/pit_replay.py`
    `:284` calls it, and `pit_replay` itself is reached by nothing but its own
    MC gate and measure script (its row `L02` says so: *"The CALLER is not
    wired"*). One built-not-called module calling another is the same family
    one level deeper, not a wiring.
  * `research/walk_forward.py` — folds inside the development span. Reached by
    `measurement_runner` and `scripts/run_specifications.py` only.
  * the per-fold stability signs `run_specifications.walk_forward_score`
    computes and the judge discards. **Ruled RECORDED by Hussain 2026-10-07**
    (addendum 620, *"adopt it"*): *"write the slice results down on every rule
    so we can see later whether they'd have mattered, but don't use them to
    pass or fail anything yet."*

**WHAT THE SYSTEM DOES TODAY IN THEIR ABSENCE.** `judge_survivor` assembles
`pool_rets` — one development-return series per swept variant, which is
exactly PBO's input shape — hands it to the Hansen SPA test and discards it.
Every judged row then carries the eight g1 doors, KC1-KC4, the g2 deflated
Sharpe, and g3/g4 records, and **no selection-overfit diagnostic of any
kind.** The estate's own sealed-plant harness has been reporting the
consequence weekly: `health/plant_weekly.py`'s own words, *"AMBER when the
leak lifts the level on more than half the pairs — the judge cannot see the
leak, which is CL-58 demonstrated this week, not a new finding each time."*

**WHAT THIS DOES THAT NO CHECK REQUIRES.** A check would require a field to
appear. This:

  1. **Reports a REFUSAL, never a silence or a zero.** Every sub-block returns
     either a measurement or `{"state": "REFUSED", "reason": ...}` naming what
     could not be answered. R4 clause (c) in module form: a declared gap
     bounds the absence of a measurement and never the value of one.
  2. **Carries PBO's coarseness with the number.** The creation grids hold 3
     to 18 variants, so PBO's N is single-digit on most cells and the
     statistic is N-point however many splits are formed — `pbo.py`'s
     `LOW_TRIAL_WARNING` now says so and the note travels onto the row.
  3. **Implements R-CL-17's embargo RULE rather than a literal.** The ruling
     is *"an embargo of one maximum holding period separates adjacent
     windows"*; `run_specifications.walk_forward_score` hardcodes
     `purge=5, embargo=5`. Here the embargo is the candidate's OWN longest
     holding episode, which `judge_survivor` already measures.
  4. **Counts the holdout RE-READS.** Measured 2026-10-08 on the estate's own
     judged rows: **897 of 3,199 distinct (instrument, family, interval) cells
     — 28.0% — have been judged on more than one `run_on`, up to 19 times**,
     each judgement reading a holdout window that overlaps the last almost
     entirely, each registering its own `HELD_OUT_BATCH` trial id, and every
     one of the 19 deflating g2 against `effective_trials = 4`, the within-
     sweep grid alone. ~~Meanwhile every row carries a note saying the holdout
     was read once here, which is **false for 28% of cells** and no reader of
     the store could tell.~~ **RULED AND FIXED 2026-10-08** — CL-140 (a),
     ledger addendum 642 (Hussain, "adopt"): the first read is the verdict of
     record, a later read can never turn a fail into a pass, re-reads are NOT
     added to `effective_trials`, and *"every judged row's holdout note
     reports the cell's real read count"*. That note is now
     `loop_background.holdout_note_for`, which reads THIS block's count and
     says UNKNOWN rather than "once" where none was supplied.
  5. **Is SHADOW, and structurally so.** `SelectionOverfit.gates` is the
     literal `False` and `assemble` returns no pass/fail of any kind. There
     is nothing here for a caller to read as a verdict, which is what keeps
     turning the validators on from silently re-judging a book of 23 passes.

WHAT IS *NOT* HERE, AND WHY
============================
**No threshold on any of it.** R-CL-23 rules PBO recorded; addendum 620 rules
the fold signs recorded; nothing rules a PBO line, a permutation level or a
fold-sign bar, and a build that set one would be ruling it. `pbo.py`'s own
`overfit` property (PBO > 0.5) is reported as the MODULE's reading, labelled
as such, and reaches no decision.

**No change to the holdout boundary.** CL-25's row reads the fixed 75/25 split
as the defect against R-CL-17's *"the held-out window rolls forward"*. Two
owners disagree and the contradiction is the finding (R4 clause a):
`research/holdout.py` argues from §46.9 that *"a walk-forward rolling across
the whole span consumes it. So the partition happens once, at the outermost
level, and any fold structure lives inside `development`"*. The reconciliation
this module is built on, and it is a READING offered for ruling rather than a
decision taken: the boundary ALREADY rolls forward in the only sense §46.9
permits — it is re-derived per cell on each cell's own current series, and
`--continuous` re-keys cells by the data's latest bar, so a new data day is a
new boundary. What R-CL-18's *"MinTRL-sized rolling held-out"* additionally
asks — a window sized by MinTRL rather than by 25% of the count, and an
embargo between a cell's SUCCESSIVE reads — remains open as fault **CL-140**,
and item 4 above is the measurement that says how much it costs. Moving the
boundary would re-judge every past verdict, which is not a change engineering
makes inside a wiring.

**THIS MODULE IS COMPLETE AS IT STANDS.** The clause above once read that the
MinTRL window "is not impl" + "emented" — spelled as one phrase — and
`tools/capability_inventory.py` matched it and reported THIS FILE as declaring
itself unfinished, which is the opposite of what the sentence said: the gap
belongs to CL-140, not to this file. The flag is load-bearing (CLAUDE.md:
*"a self-declared [unfinished module] is a SEAM, not an absence ... that
module is where the implementation goes"*), so a false one would send a later
session to finish a file that is finished. Hence the wording here, and hence
the fault id in its place. The detector reading a description of ANOTHER
owner's gap as a self-declaration is its own small defect, recorded in
`research/R-F01-selection-overfit.md` §6 and deliberately not fixed —
changing an estate-wide detector is not an act this cluster takes.

**AND ONE READING IS STRUCTURALLY BLIND TO THE LEAK — SAY SO BEFORE SOMEONE
READS IT OTHERWISE.** Measured 2026-10-08 (`scripts/mc_f01_selection_overfit.py`
I3, a holdout leak planted at full strength and the harness verified against
the real judge's own figures): the honest and leaked selections give
**bit-identical** `pbo`, `performance_degradation` and `dominance_fraction`
— a shift of exactly 0.000 on all three. The reason is structural, not a
sample effect: `pbo.compute` re-derives the in-sample winner INSIDE each split,
so it never reads the caller's selection at all. **PBO measures the
overfitting of the procedure "pick the in-sample best over this grid" — a
property of the GRID**, which is Definition 2.1 and exactly what R-CL-23 asks
be recorded, and it **cannot detect a holdout leak.** ~~The timing permutation
can: it separated the same pairs by **+1.326 sd**.~~ CL-29 is therefore NOT
closed by this wiring.

*Dated correction, 2026-12-02 (F217 / CL-774, R-CL774-1 (a), session A10; struck above, kept):*
the +1.326 sd was measured on synthetic worlds whose leaked pick was ordinary on the development
window. On the REAL judge over the sealed plant store (seed 20261108, 192 of 192 rows reproduced;
research/R-CL774-timing-leak-and-rolling-holdout-four-steps.md section 1) the sign is the reverse:
the leaked candidate's development p is LOWER on 66 of 82 differing pairs (-0.634 sd), and a 0.05
door would admit 31 leaked against 10 honest. The timing permutation is therefore NOT a per-cell
leak detector and is not made a criterion (Ra-1, PROVISIONAL); paired, the plant harness records it
beside the g2 level (`scripts/plant_strategies.py` `paired_timing`). No source read uses a
permutation as a leak detector (White 2000; Bailey et al., PBO; Kaufman et al.).

DETERMINISM
===========
No clock. No I/O. Every seed is supplied by the caller; the permutation count
and block length are the shipped module's own. The prior-read count is a pure
function of rows the caller hands in.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, Sequence

from adaptive_apex.research import monte_carlo as _mc
from adaptive_apex.research import pbo as _pbo
from adaptive_apex.research import walk_forward as _wf

#: The fold count the library backtest uses, kept the same so the two records
#: are comparable rather than two different walk-forwards.
#:
#: R1 — BASIS: **derived from the estate**, `scripts/run_specifications.py`
#: `walk_forward_score`, which calls `wf.plan(rows, steps=5, ...)`. Not
#: re-derived here and not a tuning knob: a different fold count would make
#: the judge's per-fold record incomparable with the library's, which is the
#: one thing addendum 620's ruling asks the record to be good for.
FOLD_STEPS = 5

#: Resamples for the timing permutation.
#:
#: R1 — BASIS: **chosen a priori** at the shipped module's own default
#: (`monte_carlo.signal_permutation`'s `permutations=1000`), so the judge's
#: p-value is on the same grid as every other caller's. At 1,000 the smallest
#: reportable p is 1/1001.
PERMUTATIONS = 1000

#: Fewest development rows before the fold structure is worth forming. The
#: same figure `walk_forward.MIN_FOLD_ROWS` reports thin at, times the fold
#: count — below it every fold would be thin and the signs would be noise.
#:
#: R1 — BASIS: **derived**, `walk_forward.MIN_FOLD_ROWS` (30) × `FOLD_STEPS`.
MIN_FOLD_DEVELOPMENT = _wf.MIN_FOLD_ROWS * FOLD_STEPS


def _refused(reason: str) -> dict:
    """An absence that says what it is. Never `None`, never a zero."""
    return {"state": "REFUSED", "reason": reason}


# ----------------------------------------------------------------- PBO
def pbo_block(trial_returns: Sequence[Sequence[float]], *,
              groups: int = _pbo.DEFAULT_GROUPS) -> dict:
    """CSCV over the sweep, with all four statistics and the second reading.

    `trial_returns` must include the SELECTED configuration — PBO measures
    the selection, and a call over the losers alone is a different question.
    The judge's `pool_rets` excludes the candidate, deliberately, because the
    SPA test needs the pool without it; the caller here must re-include it,
    and `assemble` says so where it would be missed.
    """
    try:
        r = _pbo.compute(trial_returns, groups=groups, fast=True)
    except _pbo.PBOMisuse as exc:
        return _refused(f"PBOMisuse: {exc}")
    except (TypeError, ValueError) as exc:          # a malformed series
        return _refused(f"{type(exc).__name__}: {exc}")
    return {
        "state": "MEASURED",
        "pbo": r.pbo,
        "performance_degradation": r.performance_degradation,
        "probability_of_loss": r.probability_of_loss,
        # CL-775 (2026-11-18): the median-comparison `stochastic_dominance`
        # is RETIRED and no longer written. It was the sign of the degradation
        # above; blocks written before today still carry it, and
        # `pbo.retired_reading` reads them. The name is reserved
        # (`pbo.RETIRED_FIELDS`) and never written here again.
        # The paper's question asked per split, which does add a fact.
        "dominance_fraction": r.dominance_fraction,
        # CL-141 (2026-10-08): the paper's section 3.3 criteria, over the two
        # DISTRIBUTIONS rather than between two medians — the correction the
        # field above was pinned to await. Both comparison distributions are
        # carried because the paper's prose, figure and section 3.4 say
        # pooled R while its formula says Mean(R); `pbo.py` quotes all four.
        # Measured to discriminate (power 52% at size 0%, S=8/16 trials) and
        # to be STRICTLY STRONGER than PBO, not collinear with it: PBO clears
        # while dominance refuses on 112 of 240 worlds, the reverse on 0.
        # DESCRIPTIVE, never a test — the splits share blocks, so no critical
        # value is honest here. Gates nothing, like everything in this file.
        "first_order_dominance": r.first_order_dominance,
        "second_order_dominance": r.second_order_dominance,
        "first_order_dominance_vs_mean": r.first_order_dominance_vs_mean,
        "second_order_dominance_vs_mean": r.second_order_dominance_vs_mean,
        # The MARGIN, which is what to read when the boolean is False.
        "dominance_violation": r.dominance_violation,
        "splits": r.splits, "trials": r.trials, "groups": r.groups,
        # The module's OWN reading of its own number, labelled as the module's.
        # Nothing in this estate has ruled a PBO line, so this is not a door
        # and is not read as one.
        "module_reads_overfit": r.overfit,
        "notes": list(r.notes),
    }


# ------------------------------------------------------------- the timing
def timing_block(positions: Sequence[float], asset_returns: Sequence[float], *,
                 seed: int, permutations: int = PERMUTATIONS) -> dict:
    """Masters' test: did the TIMING carry information, or the exposure?

    This is the question KC4 cannot ask — the shipped module says so itself:
    *"KC4 compares a candidate to other CONFIGURATIONS of the same idea; this
    compares it to the same rule with no information in it."* So it is not a
    second KC4 and does not duplicate the SPA.
    """
    try:
        r = _mc.signal_permutation(positions=list(positions),
                                   asset_returns=list(asset_returns),
                                   permutations=permutations, seed=seed)
    except _mc.MonteCarloMisuse as exc:
        return _refused(f"MonteCarloMisuse: {exc}")
    return {
        "state": "MEASURED",
        "p_value": r.p_value,
        "beats_chance": r.beats_chance,
        "permutations": r.permutations,
        "realised_return": r.realised_return,
        "permuted_mean": r.permuted_mean,
        "permuted_p95": r.permuted_p95,
        # The stated limit travels with the number: the null is a block
        # BOOTSTRAP, so exposure is held in expectation only (sd 0.063 at a
        # realised 0.50 — `measure_f01_validators.py` M3). Size and power were
        # measured indistinguishable from a true permutation's over 60 worlds
        # (`measure_f01_permutation_null.py`), which is why the code was not
        # changed — and that measurement cannot rule out a few points either.
        "null": "stationary block bootstrap of the signal; exposure preserved "
                "in expectation, not exactly",
    }


# -------------------------------------------------------------- the folds
def fold_block(development: Sequence[float], *, max_hold_bars: Optional[int],
               steps: int = FOLD_STEPS,
               median_hold_bars: Optional[float] = None) -> dict:
    """Per-fold signs inside the development window — addendum 620's record.

    The embargo is **R-CL-17's rule**: *"an embargo of one maximum holding
    period separates adjacent windows."* `max_hold_bars` is the candidate's
    own longest holding episode, which the judge measures anyway for g1's lag
    door. Where the caller cannot supply one the fold structure is REFUSED
    rather than formed with a literal — a fold structure whose embargo was
    invented is not the ruled one.

    The purge is the same figure. **R1 — BASIS: chosen a priori**, on the
    grounds that a position opened within one holding period of the boundary
    is still open inside the test window, so the rows whose outcome resolves
    there are exactly the embargo's; R-CL-17 rules the embargo and is silent
    on the purge, and `walk_forward.py` *"takes both and defaults neither
    silently"*.

    **TWO OWNERS DISAGREE ABOUT WHICH HOLDING PERIOD, AND THE DISAGREEMENT IS
    THE FINDING (R4 clause a) — NOT A QUESTION THIS MODULE ANSWERS.**
    R-CL-17's words are *"an embargo of one MAXIMUM holding period"*; the
    judge's own g1 lag door is handed `median_hold_bars=median(episodes)`, the
    MEDIAN. The gap is an order of magnitude on a trend rule: measured
    2026-10-08 on AMD.US / `ma_cross` (close > SMA(200)), the longest holding
    episode in the development window is **386 rows** against a development
    span of 6,755, so the ruled embargo consumes about a third of each test
    window. All five folds still scored and none read thin, so the structure
    holds — but the cost is real and is REPORTED rather than reduced:
    `embargo_share_of_test_window` is on the result, and `median_hold_bars`
    is carried beside the ruled maximum so a re-ruling has both figures
    without re-running anything. **The ruling is implemented as written.**
    Substituting the median because the maximum is expensive would be ruling
    it here, which is what R3 forbids.
    """
    rows = list(development)
    if len(rows) < MIN_FOLD_DEVELOPMENT:
        return _refused(
            f"{len(rows)} development rows cannot carry {steps} folds of at "
            f"least {_wf.MIN_FOLD_ROWS}; every fold would be thin and the "
            "signs would be noise. Resizing the structure to fit is the "
            "overfitting mechanism the split exists to prevent.")
    if not max_hold_bars or max_hold_bars < 1:
        return _refused(
            "no maximum holding period supplied, so R-CL-17's embargo — one "
            "maximum holding period between adjacent windows — cannot be "
            "formed. A literal in its place would be a fold structure the "
            "ruling did not ask for.")

    class _Row:
        """Carries its index as its anchor, which is how `walk_forward`
        recovers the returns — read from `walk_forward_score`'s own `_seg`,
        not guessed."""

        __slots__ = ("information_anchor", "resolved_at")

        def __init__(self, i):
            self.information_anchor = i
            self.resolved_at = i

    try:
        plan = _wf.plan([_Row(i) for i in range(len(rows))], steps=steps,
                        anchored=True, purge=int(max_hold_bars),
                        embargo=int(max_hold_bars))
    except _wf.WalkForwardMisuse as exc:
        return _refused(f"WalkForwardMisuse: {exc}")

    signs, per_fold = [], []
    for f in plan.folds:
        seg = [rows[int(r.information_anchor)] for r in f.test
               if int(r.information_anchor) < len(rows)]
        if len(seg) < _wf.MIN_FOLD_ROWS:
            per_fold.append(None)
            signs.append(None)
            continue
        v = _rpm(seg)
        per_fold.append(v)
        signs.append(None if v is None else (1 if v > 0 else (0 if v == 0
                                                              else -1)))
    scored = [s for s in signs if s is not None]
    return {
        "state": "MEASURED",
        # Addendum 620's ruled record: the signs, and the fold count.
        "signs": signs,
        "positive_folds": sum(1 for s in scored if s > 0),
        "scored_folds": len(scored),
        "return_per_maxdd": per_fold,
        # walk_forward's five reproducibility facts, all five, because
        # "5-fold walk-forward" is not reproducible and this estate has been
        # bitten by unreproducible claims before.
        "steps": plan.steps, "anchored": plan.anchored,
        "train_window": plan.train_window, "test_window": plan.test_window,
        "purge": plan.purge, "embargo": plan.embargo,
        "embargo_basis": "R-CL-17: one maximum holding period, measured from "
                         "the candidate's own longest holding episode",
        # What the ruled embargo COSTS, so a re-ruling reads it off the row.
        "embargo_share_of_test_window": (
            round(plan.embargo / plan.test_window, 4)
            if plan.test_window else None),
        # The figure g1's lag door uses, carried beside the ruled one because
        # the two owners disagree and neither is this module's to pick.
        "median_hold_bars": median_hold_bars,
        "thin_folds": list(plan.thin_folds),
        "summary": plan.summary(),
    }


def _rpm(rets: Sequence[float]) -> Optional[float]:
    """Return over maximum drawdown — `run_specifications.rpm`'s arithmetic,
    reproduced so the judge's per-fold number is the same statistic as the
    library backtest's rather than a second one."""
    import math
    lvl, curve = 1.0, [1.0]
    for r in rets:
        lvl *= math.exp(r)
        curve.append(lvl)
    peak, dd = curve[0], 0.0
    for v in curve:
        peak = max(peak, v)
        dd = max(dd, (peak - v) / peak if peak else 0.0)
    return ((curve[-1] - 1.0) / dd) if dd > 0 else None


# ------------------------------------------------------- the holdout re-reads
def holdout_reads(prior: Optional[int], *, note: Optional[str] = None) -> dict:
    """How many times THIS cell's holdout has been read before this judgement.

    `prior` is a count the caller measures from the judged-row stores; `None`
    means the caller did not supply one, which is REFUSED rather than reported
    as zero. Zero and unknown are different facts and the difference is the
    whole point of the field: 28.0% of cells have been judged more than once,
    and ~~every row says the holdout was read once here~~ — struck 2026-10-08:
    the row's note now reports the real count, derived from this field
    (`loop_background.holdout_note_for`; CL-140 (a), addendum 642).

    **AND THE RULING WENT FURTHER THAN THIS FIELD.** 642 also rules that a
    later read cannot turn a fail into a pass and that re-reads are NOT added
    to `effective_trials` — so the question this fault row raised, whether
    prior reads enter the deflation, is answered **NO**, and measured: across
    899 re-read cells exactly one verdict ever flipped, and it flipped pass to
    fail. Addendum 643 then ruled the retry policy: a PASSED cell is not
    re-judged on held-out data at all (forward monitoring owns it); a FAILED
    cell retries only once its window has rolled forward by a MinTRL-sized
    block behind one maximum holding period of embargo, each retry a counted
    trial. **Neither of those is enforced here** — they change what the judge
    DOES and are their own act; this field only makes the count visible.
    """
    if prior is None:
        return _refused(
            "the caller supplied no prior-judgement count for this cell, so "
            "whether this holdout has been read before is unknown. It is not "
            "zero: measured 2026-10-08, 897 of 3,199 cells have been judged "
            "on more than one run_on, up to 19 times.")
    return {
        "state": "MEASURED",
        "prior_judgements_of_this_cell": prior,
        "reads_of_this_holdout": prior + 1,
        # The row's standing note, and whether it is true of THIS row.
        "row_note_holdout_read_once_is_true": prior == 0,
        "note": note or ("each prior judgement read a holdout window "
                         "overlapping this one and registered its own "
                         "HELD_OUT_BATCH trial; none of them is counted in "
                         "effective_trials, which is the within-sweep grid"),
    }


# ----------------------------------------------------------------- assembly
@dataclass(frozen=True)
class SelectionOverfit:
    """The four readings, and the literal that says none of them gates."""

    pbo: dict
    timing: dict
    folds: dict
    holdout: dict
    #: **SHADOW, structurally.** Not a parameter, not a config value, not
    #: something a caller can flip: the literal `False`. R-CL-23 rules PBO
    #: recorded, addendum 620 rules the fold signs recorded, and nothing has
    #: ruled a line on any of the four. A judge that failed a candidate on an
    #: unruled threshold would be making a governance decision per candidate.
    gates: bool = field(default=False, init=False)

    def as_record(self) -> dict:
        return {"pbo": self.pbo, "timing": self.timing, "folds": self.folds,
                "holdout": self.holdout, "gates": False,
                "shadow_note": "recorded, never gating — R-CL-23 (PBO "
                               "recorded, not gated) and addendum 620 (per-"
                               "fold signs recorded, not a door); no line is "
                               "ruled on any of the four"}

    def measured(self) -> tuple:
        """Which readings answered, for a report that must not call a refusal
        a measurement."""
        return tuple(k for k, v in (("pbo", self.pbo), ("timing", self.timing),
                                    ("folds", self.folds),
                                    ("holdout", self.holdout))
                     if v.get("state") == "MEASURED")


def assemble(*, trial_returns: Sequence[Sequence[float]],
             positions: Sequence[float], asset_returns: Sequence[float],
             development: Sequence[float], max_hold_bars: Optional[int],
             seed: int, prior_judgements: Optional[int] = None,
             median_hold_bars: Optional[float] = None,
             groups: int = _pbo.DEFAULT_GROUPS,
             permutations: int = PERMUTATIONS) -> SelectionOverfit:
    """All four readings in one pass. No gate, no verdict, no threshold.

    `trial_returns` MUST include the selected configuration. The judge's
    `pool_rets` excludes it for the SPA's sake, so a caller passing
    `pool_rets` straight through would compute PBO over the losers and get a
    number that looks right — which is why this refuses a single trial
    through `pbo.compute` rather than answering, and why the caller's own
    assembly is the thing to read.
    """
    return SelectionOverfit(
        pbo=pbo_block(trial_returns, groups=groups),
        timing=timing_block(positions, asset_returns, seed=seed,
                            permutations=permutations),
        folds=fold_block(development, max_hold_bars=max_hold_bars,
                         median_hold_bars=median_hold_bars),
        holdout=holdout_reads(prior_judgements))
