"""Whether this cell's holdout may be read again, and what the answer costs.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Fault `CL-140` found that the same
cell's holdout is read up to twenty times while every judged row claimed it
was read once. Addendum 642's build (`loop_background.holdout_note_for`)
corrected the ROW'S NOTE — the row now reports the real count — and said so
in its own commit message: *"the rest of CL-140 is NOT built"*. This module
is the rest.

**WHAT THE SYSTEM DOES TODAY, IN THE ABSENCE OF THIS MODULE** — the other
half of R3's naming requirement. The creation sweep re-keys a cell by the
data's latest bar date, so every new data day is a new dated question to the
loop; it re-runs the full judge, registers a fresh `HELD_OUT_BATCH` trial
under a brand-new strategy id, and deflates against the within-sweep grid
alone. Nothing anywhere reads the cell's earlier verdict. Measured on the
live stores 2026-10-08 (`data/loop_state/bg_passes.jsonl` +
`bg_failures.jsonl`, 5,461 rows, this session's own count): **902 of 3,200
distinct cells have been judged more than once, up to 20 times**, and **15
of the 23 final-pass rows are from re-read cells.**

THE TWO RULINGS THIS ENFORCES, AND WHY THEY ARE NOT IN TENSION
===============================================================
Both were ruled by Hussain in session on 2026-10-08, each after a break-test
that overturned the session's first recommendation.

**Addendum 642 (CL-140 (a)), his word: "adopt".** *"the first holdout read of
a cell is the verdict of record; a later read of the same held-out data can
never grant a pass to a cell that failed it (it may still take one away);
re-reads are not added to `effective_trials`; every judged row's holdout note
reports the cell's real read count."*

**Addendum 643 (CL-140 (b)), his word: "adopt".** *"(1) a cell whose verdict
of record is PASSED is not re-judged on held-out data; its later life is the
forward stage's monitoring; (2) a FAILED cell is re-judged only once its
held-out window has rolled forward by a MinTRL-sized block of new bars, with
one maximum holding period of embargo at the seam (R-CL-18 and R-CL-17
applied between reads); (3) each such retry is registered and counted as a
trial."*

**642 says re-reads do NOT enter `effective_trials`. 643 says each retry IS
counted as a trial. The line between them is HOW MUCH NEW DATA THE READ
SEES**, and it is not a reading of the two texts against each other — it was
confirmed by the session that wrote both addenda, in this tree, before this
module was written. The evidence is 642's own simulation: P(a null cell ever
passes) over k reads rises 0.048 -> 0.057 -> 0.088 at k = 1/3/19 when each
read sees ONE new bar, and 0.053 -> 0.155 -> 0.631 when each sees a fresh
250-bar window. An overlapping re-read is not an independent look and must
not inflate the hurdle; a rolled-forward retry is one and must.

WHAT THIS MODULE DOES THAT NO CHECK REQUIRES
=============================================
**It makes the refusal of a worthless read the normal case, and says what was
refused.** A re-read of a FAILED cell has, under 642, exactly one admissible
outcome: confirm the fail. It cannot grant a pass and there is no pass to
take away. So refusing it loses no information that the estate was allowed to
act on — the refusal is *correct*, not merely conservative, and that argument
is the reason this gate is fail-CLOSED rather than fail-open like the freeze
board beside it at the call site.

**It separates the verdict of record from the newest verdict**, which nothing
in the estate did before: the stores are append-only and ordered, so the
first row for a cell was always there to be read, and no reader read it.

**It reports the requirement a refused retry did not meet, with its units**,
so a reader can see how far off it was rather than only that it was refused.

**AND IT DECIDES NOTHING ABOUT A PASS'S LATER LIFE.** 643 assigns that to
forward monitoring, and whether anything today acts on a pass the judge would
have revoked is 643's own stated re-open condition.

~~is NOT verified~~ — *struck 2026-10-08, same day, by this build's own
check:* **it was verified, and nothing acts.**
`adaptive_apex/testing/promotion_judge.py` carries the routes — its own
docstring says *"promote · hold · demote · retire"* and *"T-R7 asymmetry:
demote on ONE alarm, immediately"*, with a `retire_dead_edge` route — but its
only first-party caller is `scripts/t2_live_run.py`, which is NOT in
`scripts/daemon_manager.py`'s `LOOPS`. What the tester loop does run is
`decay_monitor.run_monitor`, and every consumer of the lessons it files is a
reader or an instrument-level odds input; none changes a strategy's state.
The one revoked cell reached that stage — `data/tester/registry.jsonl` carries
`S-BG-7669` with `scorecard_status: passed`, `verified_on: 2026-09-11`.
**Logged as fault `CL-150` (class K03, cluster `F50-PASS-CANNOT-BE-REVOKED`)
and NOT built here**: what a forward decay flag DOES to a passed strategy is
Hussain's to rule, and 643's break-test found no policy separates a lucky
pass from a real one inside three years at these effect sizes, so a default
would be a fiat. `research/R-CL140-141-holdout-and-dominance.md` §4 carries
the reasoning.

THE MEASURED CONSEQUENCE, STATED BEFORE ANYONE READS A GREEN TEST
==================================================================
**Applied to the live stores as ruled, this gate refuses every re-read on the
record.** Measured 2026-10-08 over the 2,261 successive-read pairs: 537 pairs
carry an observation count on both rows (the rest predate the `g1_door_values`
field of 2026-09-19), the holdout rolls forward by a **median of 7
observations** between adjacent reads (min 5, max 122), and the later row's
own MinTRL requirement has a **median of 12,547 bars** across the 1,217 rows
where it is finite. **0 of the 537 decidable pairs clear the bar; 923 rows
carry an infinite MinTRL** (holdout Sharpe at or below zero), which can never
clear it by construction.

Replayed through `decide` over every judgement on the record, which is the
figure to trust because it runs this module rather than restating it:
FIRST_READ **3,200** (exactly one per cell), UNDECIDABLE **1,715**,
FAIL_OF_RECORD_STANDS **537**, PASS_STANDS **9**, RETRY_ALLOWED **0**, and the
clamp changes **0** recorded verdicts. The set of PASSED CELLS is identical
before and after, **15 either way**; what disappears is 8 duplicate pass ROWS
for cells that had already passed, and one revocation — CHFSGD.FOREX
stretch_reversion, passed 2026-09-09 and re-read 2026-10-02 reading FAILED —
which 643 (1) assigns to forward monitoring and which is logged as fault
**CL-150** because nothing standing does it.

So this is not a gate that will occasionally refuse: at the loop's own rate of
accrual a failed cell would wait years for a legitimate retry, and under
R-CL-18's own words — *"judging is batched against a MinTRL-sized rolling
held-out"* — that is the ruling's arithmetic rather than this module's
choice. **Nothing about the ruling was adjusted to make the build look
reasonable** (R3). The number that would change it is the holdout's size: the
F01 research note records that R-CL-18's MinTRL-sized window is *still open*
and the holdout is 25% by count, which is a different open item with its own
owner.

DETERMINISM
===========
No clock. No I/O. No randomness. Every input is supplied by the caller: the
prior rows as the caller read them from the stores, and the new observation
count the caller measured. Nothing here reads `data/`.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

#: The verdict of record is the cell's FIRST judgement, by store order.
#: Addendum 642: *"the first holdout read of a cell is the verdict of
#: record"*. Store order is the right order because both stores are
#: append-only — the loop opens them with mode "a" and never rewrites — so
#: row 0 for a cell is the earliest judgement that exists.
FIRST_READ = "FIRST_READ"
#: 643 (1). A pass is never re-judged on held-out data.
PASS_STANDS = "PASS_STANDS"
#: 642 + 643 (2). The fail of record stands; the window has not rolled far
#: enough for the retry 643 permits.
FAIL_OF_RECORD_STANDS = "FAIL_OF_RECORD_STANDS"
#: 643 (2) and (3) are both satisfied: judge, and count it.
RETRY_ALLOWED = "RETRY_ALLOWED"
#: CL-41 (i) (ledger addendum 665, Hussain "yes", 2026-10-12 — LATER than
#: 642 and 643): *"the re-judgement runs the whole judge, only on data that
#: did not select the cell: a new-calendar block ... or a FROZEN PRE-SAMPLE
#: BLOCK with the configuration fixed and the boundary fixed by date; every
#: look is a counted trial."* The forward block is 643 (2)'s RETRY_ALLOWED;
#: this is the second, and it was not built until F70. Its data lie strictly
#: before every bar the cell's series held (`series/presample.py`), so they
#: are disjoint from every earlier read — development AND holdout — and
#: 642's floor, which is about *"a later read of the SAME held-out data"*,
#: does not reach it: `clamp` lets its verdict stand in both directions.
PRESAMPLE_RETRY = "PRESAMPLE_RETRY"
#: F153 / CL-520 (R-CL517-2 (iv), ledger addendum 1057; RULED by Hussain in
#: the notes under addenda 1148 and 1155): a cell judged under the a-priori
#: delay bound, or under a derived bound that has since drifted, is RE-RUN on
#: the SAME consumed window with ONLY the delay changed. That is a later read
#: of the same held-out data, so 642's floor holds in full: `clamp` treats it
#: like any re-read, and a FAIL of record stays FAILED whatever the judge
#: computes. What the judge computed before the clamp is still READ
#: (`computed_final`), because the ruling sends a failed cell that would have
#: passed to T1 forward paper through its own admission record, never to the
#: pass ledger. Each re-run is a counted look (the live KC4 pool, and the
#: cell's own count below).
BOUND_REJUDGE = "BOUND_REJUDGE"
#: Something the decision needs is missing. **Unknown is not zero and it is
#: not "fine"** — the same rule `selection_overfit.holdout_reads` follows for
#: the prior count, and the rule whose absence let the "read once" note sit
#: on 899 cells it was false of.
UNDECIDABLE = "UNDECIDABLE"

DECISIONS = (FIRST_READ, PASS_STANDS, FAIL_OF_RECORD_STANDS,
             RETRY_ALLOWED, UNDECIDABLE, PRESAMPLE_RETRY, BOUND_REJUDGE)

#: Decisions on which the caller may run the judge.
MAY_JUDGE = (FIRST_READ, RETRY_ALLOWED, PRESAMPLE_RETRY, BOUND_REJUDGE)
#: Decisions whose look is a COUNTED trial beyond the first (643 (3), CL-41 (i)).
COUNTED_RETRIES = (RETRY_ALLOWED, PRESAMPLE_RETRY, BOUND_REJUDGE)

#: The clamp note's own first word when it lowered a computed pass. `clamp`
#: writes it and `computed_final` reads it, so the two cannot drift.
CLAMPED_MARK = "CLAMPED to the verdict of record"


#: R-CL774-1 (d) (F217 / CL-774; research/R-CL774-timing-leak-and-rolling-holdout-four-steps.md,
#: gate scripts/mc_cl774_retry_window.py 8a815bd2). The annual Sharpe a retry block is sized for.
#: R1 — BASIS: chosen a priori, the plant harness's strongest planted DRIFT and its TREND
#: perfect-follower strength (`scripts/plant_strategies.py` PLAN): the edge the judge is TESTED to
#: find. ~~**RECORDED ONLY (Rd-2): no bar in `decide` reads it.**~~ *(struck 2026-12-03: Rd-1
#: RATIFIED by Hussain, ledger addendum 1542 item 10, "adopted together with the change to
#: tests/test_cl140_holdout_discipline.py's pin of addendum 643's bar"; `decide` now sizes the
#: retry block by this target, built F217 by session A10.)* 643 (2)'s block as first built was the
#: failing read's OWN MinTRL, which Bailey and Lopez de Prado's eq. 13 makes infinite at a holdout
#: Sharpe <= 0, so no failed cell could ever retry; the block is now MinTRL at this target.
RETRY_TARGET_SHARPE_ANNUAL = 1.0
#: MinTRL's 95% (`deflated_sharpe.MINTRL_CONFIDENCE`), cited, not chosen.
MINTRL_Z = 1.6448536269514722


def mintrl_at_target(bars_per_year, skewness, kurtosis_raw,
                     target_annual: float = RETRY_TARGET_SHARPE_ANNUAL) -> Optional[float]:
    """Bailey and Lopez de Prado (2012) eq. 13 against SR* = 0, at a TARGET Sharpe.

    The paper's own a priori use (its s5: *"a 2.73 years track record is required for an annualized
    Sharpe of 2 to be considered greater than 1"*). The moments are the read's own holdout skew and
    RAW kurtosis. `None` where any input is missing: unknown is not a number."""
    if bars_per_year is None or skewness is None or kurtosis_raw is None or bars_per_year <= 0:
        return None
    sr = target_annual / math.sqrt(float(bars_per_year))
    return 1 + (1 - skewness * sr + (kurtosis_raw - 1) / 4 * sr ** 2) * (MINTRL_Z / sr) ** 2


class HoldoutDisciplineMisuse(Exception):
    """Raised rather than answered, where answering would invent a fact."""


@dataclass(frozen=True)
class PriorRead:
    """One earlier judgement of this cell, as the stores recorded it.

    `observations` is the HOLDOUT length that read faced, and `required` its
    own MinTRL. Both are `None` on rows written before `g1_door_values`
    landed (2026-09-19) — 3,151 of the 5,461 rows on the stores at
    2026-10-08 — and `None` propagates to `UNDECIDABLE` rather than to a
    default, because a default here is a silent permission to re-read.
    """

    run_on: Optional[str]
    passed: Optional[bool]
    observations: Optional[float] = None
    required: Optional[float] = None
    max_hold_bars: Optional[float] = None
    counted_retry: bool = False
    #: CL-1030: this read was a PRESAMPLE_RETRY. Its `observations` are the pre-sample block's,
    #: disjoint from the forward holdout (CL-41 (i)), so it is never the read a forward roll is
    #: measured from.
    presample: bool = False
    #: R-CL774-1: the read's own holdout moments (`performance.holdout`), for the target block.
    bars_per_year: Optional[float] = None
    skewness: Optional[float] = None
    kurtosis: Optional[float] = None


@dataclass(frozen=True)
class HoldoutDecision:
    """May this cell's holdout be read, and what does the answer stand on."""

    decision: str
    reason: str
    #: The verdict of record — the FIRST read's `final_pass`. `None` where no
    #: prior read exists (this read becomes the record) or where the stores
    #: did not say.
    verdict_of_record: Optional[bool] = None
    verdict_of_record_on: Optional[str] = None
    reads_before: int = 0
    new_observations: Optional[float] = None
    required_new: Optional[float] = None
    embargo_bars: Optional[float] = None
    #: How many EARLIER reads of this cell were themselves allowed retries.
    #: This is the figure 643 (3) asks be counted, and the only one this
    #: module offers to the deflation. It is NOT the read count: 642 rules
    #: that re-reads do not enter `effective_trials`, so an overlapping
    #: re-read contributes zero here by construction.
    counted_retries: int = 0
    #: R-CL774-1 (d): the MinTRL block at `RETRY_TARGET_SHARPE_ANNUAL` for the most recent forward
    #: read's own moments, or `None` where it carries none. Recorded only under Rd-2 (2026-12-02);
    #: since Rd-1's ratification (ledger addendum 1542, 2026-12-02) it IS `required_new`'s source.
    required_at_target: Optional[float] = None

    @property
    def may_judge(self) -> bool:
        return self.decision in MAY_JUDGE

    def as_record(self) -> dict:
        """The judged row's own account of why it was allowed to exist."""
        return {
            "decision": self.decision,
            "may_judge": self.may_judge,
            "reason": self.reason,
            "verdict_of_record": self.verdict_of_record,
            "verdict_of_record_on": self.verdict_of_record_on,
            "reads_before": self.reads_before,
            "new_observations": self.new_observations,
            "required_new_observations": self.required_new,
            "embargo_bars": self.embargo_bars,
            "counted_retries": self.counted_retries,
            "required_at_target": self.required_at_target,
            "target_sharpe_annual": RETRY_TARGET_SHARPE_ANNUAL,
            "rulings": "CL-140: addendum 642 (a), addendum 643 (b); R-CL774-1 (d) Rd-1, addendum 1542",
        }


def _door(row: dict) -> dict:
    return ((row.get("g1_door_values") or {}).get("sample_sufficiency")
            or {})


def _required_from(door: dict) -> Optional[float]:
    """The MinTRL that read faced, in observations.

    `threshold` carries it exactly when it is finite. When the holdout Sharpe
    is at or below zero the door's `threshold` is `None` and only the reason
    string says so — *"873 observations against a MinTRL of inf"* — so the
    reason is read for THAT case alone and never used to recover a number.
    An infinite requirement is returned as `math.inf`, which no amount of new
    data clears, which is the correct reading of a cell with no edge to
    establish: `sufficiency_attribution` already classes that door record
    NEVER rather than SHORT.
    """
    t = door.get("threshold")
    if isinstance(t, (int, float)) and not isinstance(t, bool):
        return float(t)
    reason = str(door.get("reason") or "")
    if "MinTRL of inf" in reason:
        return math.inf
    return None


def _num(v) -> Optional[float]:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def read_prior(rows: Sequence[dict]) -> list:
    """Parse judged rows for ONE cell into `PriorRead`s, OLDEST FIRST.

    **THE ORDER IS THIS MODULE'S PROBLEM AND NOT THE CALLER'S, and the first
    draft of this function got it wrong.** A cell's judgements do not live in
    one file: a pass is appended to `bg_passes.jsonl` and a fail to
    `bg_failures.jsonl`. Each file is append-only and therefore in order, but
    their CONCATENATION is not — a cell that failed in September and passed
    in October yields `[pass, fail]` if the passes file is read first, and
    `prior[0]` would then name the PASS as the verdict of record and refuse
    on 643 (1) where the ruling says the fail stands. The one case the whole
    cluster turns on, inverted by a file-read order.

    So the rows are sorted here, by `run_on`, which is a fixed-width ISO date
    with an optional time suffix and therefore sorts chronologically as a
    string. The sort is STABLE, so two rows of one sweep keep the caller's
    order; a row with no `run_on` sorts first, which `decide` then reads as
    `UNDECIDABLE` rather than as the earliest verdict.
    """
    rows = sorted(rows, key=lambda r: str(r.get("run_on") or ""))
    out = []
    for row in rows:
        door = _door(row)
        obs = door.get("value")
        sel = row.get("selection_overfit") or {}
        hold = sel.get("max_hold_bars_raw")
        disc = row.get("holdout_discipline") or {}
        mom = ((row.get("performance") or {}).get("holdout") or {})
        out.append(PriorRead(
            run_on=row.get("run_on"),
            passed=(bool(row["final_pass"]) if "final_pass" in row else None),
            observations=(float(obs) if isinstance(obs, (int, float))
                          and not isinstance(obs, bool) else None),
            required=_required_from(door),
            max_hold_bars=(float(hold) if isinstance(hold, (int, float))
                           and not isinstance(hold, bool) else None),
            counted_retry=(disc.get("decision") in COUNTED_RETRIES),
            presample=(disc.get("decision") == PRESAMPLE_RETRY),
            bars_per_year=_num(mom.get("bars_per_year")),
            skewness=_num(mom.get("skewness")),
            kurtosis=_num(mom.get("kurtosis")),
        ))
    return out


def decide(prior: Sequence[PriorRead], *,
           new_observations: Optional[float]) -> HoldoutDecision:
    """May this cell's holdout be read now, and on what basis.

    `prior` is every earlier judgement of this cell, in store order.
    `new_observations` is the holdout length THIS read would face. `None` is
    `UNDECIDABLE` and never zero.

    The order of the tests is deliberate and it is the reason the gate is
    usable at all: **the MinTRL requirement is checked before the embargo.**
    The embargo needs the maximum holding period of the read of record, which
    only rows written after 2026-10-08 carry (10 of 5,461 at the time of
    writing) — so testing it first would make almost every cell
    `UNDECIDABLE` for a reason that does not bind, while the MinTRL test
    decides 506 of 506 decidable pairs on its own.
    """
    prior = list(prior)
    if not prior:
        return HoldoutDecision(
            decision=FIRST_READ,
            reason=("no earlier judgement of this cell is on the stores, so "
                    "this read is the VERDICT OF RECORD (CL-140 (a), "
                    "addendum 642)"),
            new_observations=new_observations)

    record = prior[0]
    # **TWO DIFFERENT ROWS ANSWER TWO DIFFERENT QUESTIONS, and conflating
    # them was a real defect in this module's first draft — caught by a test
    # whose own arithmetic was wrong, which is the only reason it was caught
    # before wiring.**
    #
    # The VERDICT of record is `prior[0]`: addendum 642, *"the first holdout
    # read of a cell is the verdict of record"*.
    #
    # HOW FAR THE WINDOW HAS ROLLED is measured from `prior[-1]`, the most
    # recent read. Addendum 643 (2) says the embargo and the block are
    # *"applied between reads"*, and R-CL-17's own text is *"an embargo of
    # one maximum holding period separates ADJACENT windows"*. Measuring from
    # `prior[0]` instead is wrong in the PERMISSIVE direction and
    # reintroduces the fault one level up: once a cell has taken one
    # legitimate retry, its distance from the first read only grows, so every
    # later sweep would clear the bar too and the cell would be re-judged
    # forever on a block of new data it had already spent. The requirement
    # and the embargo come from that same most recent read, because R-CL-18
    # attaches them to the window being judged rather than to a historical
    # one.
    #
    # **CL-1030 (2026-12-02): "the most recent read" is the most recent FORWARD read.** A
    # PRESAMPLE_RETRY reads a block strictly before every bar the cell's series held (CL-41 (i)),
    # so its observation count is that block's length and says nothing about how far the forward
    # holdout has moved. Measured from it, CTAS.US stoch_rsi 1d rolled 2,253 - 335 = 1,918 bars on
    # 2026-11-06 when 9 were new, and was allowed a counted retry.
    forward = [p for p in prior if not p.presample]
    latest = forward[-1] if forward else prior[-1]
    counted = sum(1 for p in prior if p.counted_retry)
    base = dict(verdict_of_record=record.passed,
                verdict_of_record_on=record.run_on,
                reads_before=len(prior),
                new_observations=new_observations,
                counted_retries=counted,
                required_at_target=mintrl_at_target(latest.bars_per_year,
                                                    latest.skewness,
                                                    latest.kurtosis))

    # The order is load-bearing — see `read_prior`. A caller that assembled
    # `prior` itself gets the check rather than a silently inverted record.
    stamps = [p.run_on for p in prior]
    if any(s is None for s in stamps):
        return HoldoutDecision(
            decision=UNDECIDABLE,
            reason=("an earlier judgement of this cell carries no `run_on`, "
                    "so which read is the VERDICT OF RECORD cannot be "
                    "established — and the record is the whole basis of both "
                    "rulings"),
            **base)
    if stamps != sorted(stamps):
        raise HoldoutDisciplineMisuse(
            "the prior reads are not in chronological order "
            f"({stamps[:4]}...). `prior[0]` is read as the VERDICT OF "
            "RECORD, and a pass and a fail of the same cell live in "
            "DIFFERENT append-only files, so a concatenation is not an "
            "order. Use `read_prior`, which sorts.")

    if record.passed is None:
        return HoldoutDecision(
            decision=UNDECIDABLE,
            reason=("the verdict of record carries no `final_pass`, so "
                    "whether this cell passed is unknown — and unknown is "
                    "not a fail that may be retried"),
            **base)

    if record.passed:
        return HoldoutDecision(
            decision=PASS_STANDS,
            reason=("the verdict of record is a PASS, dated "
                    f"{record.run_on}, and a passed cell is NOT re-judged on "
                    "held-out data — its later life is the forward stage's "
                    "monitoring (CL-140 (b), addendum 643 (1); measured "
                    "there: re-judging a pass at the full bar keeps 1% of "
                    "true Sharpe-1 edges daily, 14% behind an embargo)"),
            **base)

    if new_observations is None or latest.observations is None:
        which = ("this read's" if new_observations is None
                 else "the most recent read's")
        return HoldoutDecision(
            decision=UNDECIDABLE,
            reason=(f"{which} holdout length is unknown, so how far the "
                    "window has rolled forward cannot be computed. Unknown "
                    "is not zero and it is not enough: rows written before "
                    "`g1_door_values` (2026-09-19) carry no observation "
                    "count"),
            **base)

    # **R-CL774-1 (d), Rd-1, RATIFIED (ledger addendum 1542 item 10, 2026-12-02).** The block a
    # failed cell must roll is MinTRL at `RETRY_TARGET_SHARPE_ANNUAL`, from the most recent
    # FORWARD read's own holdout moments, and no longer that read's OWN MinTRL (`latest.required`,
    # D0 as built 2026-10-08). D0 sized the block by the very Sharpe that failed: eq. 13 makes it
    # infinite at a holdout Sharpe <= 0 and enormous near it, so no failed cell could ever retry
    # (0 of 537 decidable pairs, measured 2026-10-08). The target asks the question 643 (2) means:
    # enough new bars that an edge the judge is tested to find would show. No moments on the read
    # is UNDECIDABLE, never D0's figure: falling back would re-open the bar just ruled out.
    required = base["required_at_target"]
    if required is None:
        return HoldoutDecision(
            decision=UNDECIDABLE,
            reason=("the most recent forward read carries no holdout moments "
                    "(`performance.holdout` bars_per_year, skewness, kurtosis), "
                    "so the MinTRL block at the target annual Sharpe of "
                    f"{RETRY_TARGET_SHARPE_ANNUAL:g} that R-CL774-1 (d) sizes a "
                    "retry by (ledger addendum 1542) is unknown"),
            **base)

    rolled = float(new_observations) - float(latest.observations)
    base["required_new"] = required
    if rolled < 0:
        # **A SHRINKING HOLDOUT IS NOT A SHORTFALL OF NEW DATA, and the two
        # must not share a reason string.** The refusal is the same either
        # way — a negative roll is below any requirement — so this clause
        # changes no decision; what it changes is the diagnosis, and that is
        # the whole reason it is here rather than folded into the branch
        # below.
        #
        # Named by session -10 on 2026-10-08 while building F43/CL-142
        # (R-TB-4's trusted prefix at the sweep's loader), measured there:
        # on the first sweep after that lands, **870 of 5,105 cells** have a
        # series one bar shorter than their own last judged row recorded,
        # because every row on disk recorded its holdout length BEFORE the
        # prefix was honoured. A one-off step, not a standing condition —
        # from the second sweep both sides of the comparison are
        # post-change. A reader who met this as "the holdout has rolled
        # forward -1 observations" would go looking for a defect in the
        # loader; a reader who meets it as its own named state will not.
        return HoldoutDecision(
            decision=FAIL_OF_RECORD_STANDS,
            reason=(f"the FAIL of record ({record.run_on}) stands, and the "
                    f"holdout SHRANK by {abs(rolled):.0f} observations "
                    f"against the most recent read ({latest.run_on}): this "
                    "cell's series is shorter than the one its own last row "
                    "was judged on, so the two reads are not comparable and "
                    "no amount of it is new data. Expected ONCE per cell "
                    "where a loader change narrows the series under a "
                    "recorded row; a standing occurrence is a defect in "
                    "whatever shortens the series, not here"),
            **base)
    if rolled < required:
        return HoldoutDecision(
            decision=FAIL_OF_RECORD_STANDS,
            reason=(f"the FAIL of record ({record.run_on}) stands: the "
                    f"holdout has rolled forward {rolled:.0f} observations "
                    f"since the most recent read ({latest.run_on}) "
                    f"against the MinTRL-sized block of "
                    f"{'inf' if required == math.inf else format(required, '.0f')} "
                    "that R-CL-18 requires between reads (MinTRL at an "
                    f"annual Sharpe of {RETRY_TARGET_SHARPE_ANNUAL:g}, "
                    "R-CL774-1 (d), addendum 1542). A re-read could "
                    "not have granted a pass in any case (CL-140 (a), "
                    "addendum 642), so nothing the estate may act on is "
                    "lost by not taking it"),
            **base)

    embargo = latest.max_hold_bars
    if embargo is None:
        return HoldoutDecision(
            decision=UNDECIDABLE,
            reason=("the new block is large enough, but the most recent read "
                    "states no maximum holding period, so R-CL-17's embargo "
                    "— one maximum holding period between adjacent windows "
                    "— cannot be applied. A retry without it would seam two "
                    "windows across open positions"),
            **base)
    base["embargo_bars"] = embargo
    if rolled < required + embargo:
        return HoldoutDecision(
            decision=FAIL_OF_RECORD_STANDS,
            reason=(f"the FAIL of record ({record.run_on}) stands: "
                    f"{rolled:.0f} new observations clears the MinTRL block "
                    f"of {required:.0f} but not the further {embargo:.0f} of "
                    "embargo R-CL-17 puts at the seam"),
            **base)

    return HoldoutDecision(
        decision=RETRY_ALLOWED,
        reason=(f"{rolled:.0f} new observations clears the MinTRL block of "
                f"{required:.0f} plus R-CL-17's embargo of {embargo:.0f}, so "
                "this is a genuinely new look at the data and not a re-read. "
                "It IS a counted trial (CL-140 (b), addendum 643 (3)): the "
                f"{counted} earlier counted retry(ies) of this cell enter "
                "the deflation hurdle for this judgement"),
        **base)


def clamp(decision: HoldoutDecision, final: bool) -> tuple:
    """642's floor, applied to a verdict that was computed anyway.

    Returns `(final, note)`. **A read that happened despite the gate can
    never turn a FAIL of record into a pass** — it may still take a pass
    away, which the ruling says in as many words, so this clamps in one
    direction only.

    **WHY THIS EXISTS WHEN THE GATE ALREADY REFUSES.** The gate lives at the
    sweep's call site and can be bypassed three ways that are not faults:
    `judge_survivor` is callable directly and is called directly by tests;
    the stores can be unreadable, in which case the caller has no prior rows
    to hand in; and a future caller may be written. This is defence in depth
    at the point the verdict is formed, and it is cheap.

    **IT READS THE RULED INPUT AND NOT THE SHADOW BLOCK.** The judge's own
    static guard, `test_final_in_the_judge_does_not_read_the_shadow_block`,
    exists because R-CL-23 rules the selection-overfit readings RECORDED and
    a verdict that reads them would be an unruled door. The verdict of record
    is not one of those readings: it is a prior row's own `final_pass`, and
    addendum 642 rules it. The distinction is tested, not asserted.
    """
    if decision.decision == PRESAMPLE_RETRY:
        # NOT clamped, in either direction: a frozen PRE-SAMPLE block (CL-41
        # (i), addendum 665) holds only bars before every bar this cell's
        # series held, so it is not "the same held-out data" 642's floor
        # speaks of. The note is EMPTY because the judge records
        # `clamped = bool(note)`; the reason travels in `decision.reason`,
        # which `as_record` writes on the row.
        return final, ""
    if final and decision.verdict_of_record is False:
        return False, (
            CLAMPED_MARK + ": this cell FAILED its first "
            f"holdout read ({decision.verdict_of_record_on}) and a later "
            "read of the same held-out data cannot grant it a pass "
            f"(CL-140 (a), addendum 642). The gate read "
            f"{decision.decision}; the judge computed a pass and it is not "
            "recorded as one")
    if decision.verdict_of_record is True and not final:
        return final, (
            "NOT clamped: the verdict of record is a PASS and this read "
            "takes it away, which addendum 642 permits in as many words — "
            "*it may still take one away*")
    return final, ""


def retry_trials(decision: HoldoutDecision) -> int:
    """How many prior counted retries enter THIS judgement's trial count.

    643 (3) only. Zero for a first read and zero for any refused read, so on
    the estate's present book this adds nothing to any hurdle — measured
    2026-10-08: no pair on the stores clears the retry bar, so every cell's
    `counted_retries` is 0 and the deflation is unmoved. That makes the
    wiring a provable no-op today and live for the first cell that ever
    earns a legitimate retry.
    """
    return decision.counted_retries if decision.decision in COUNTED_RETRIES else 0


def presample_decision(prior: Sequence[PriorRead], *, block_first: str,
                       block_last: str, boundary: str,
                       seam=None) -> HoldoutDecision:
    """CL-41 (i)'s frozen pre-sample retry, decided from the cell's own record.

    Refused (UNDECIDABLE) unless every bar of the block lies strictly before
    the boundary — the date the cell's series began — since only then is it
    data that did not select the cell. A PASS of record is never re-judged
    (643 (1) holds for this route too: its later life is forward
    monitoring). Earlier counted retries of this cell are carried, as 643
    (3) carries them, so the deflation sees every look.

    `seam` (CL-285, 2026-10-16) is `series.presample.seam_for`'s reading of
    the block against the loop series AS IT IS NOW. With it, the boundary
    checked is the seam's EFFECTIVE boundary (the earlier of the block's own
    and the series' first bar now, R-CL285-1), and a seam that may not be
    judged — the series respanned under the block, or on another field —
    refuses by the seam's name. Without it the check is the block's OWN
    boundary, which cannot see the series move; the reason says so, so a
    row written that way is readable as such."""
    seam_note = ""
    if seam is not None:
        if not seam.may_judge:
            return HoldoutDecision(
                UNDECIDABLE, f"CL-285 seam {seam.verdict}: {seam.reason}")
        boundary = seam.effective_boundary or boundary
        seam_note = f"; seam {seam.verdict} (effective boundary {boundary})"
    else:
        seam_note = "; no seam read — the block's own boundary (CL-285)"
    if not (block_first and block_last and boundary) or not block_last < boundary:
        return HoldoutDecision(
            UNDECIDABLE, "a pre-sample block must end strictly before the date "
            f"the cell's series began (block {block_first}..{block_last}, "
            f"boundary {boundary}){seam_note}")
    rec = prior[0] if prior else None
    if rec is not None and rec.passed is True:
        return HoldoutDecision(
            PASS_STANDS, "643 (1): a cell whose verdict of record is PASSED is "
            "not re-judged; its later life is forward monitoring",
            verdict_of_record=True, verdict_of_record_on=rec.run_on,
            reads_before=len(prior))
    return HoldoutDecision(
        PRESAMPLE_RETRY,
        f"CL-41 (i) frozen pre-sample block {block_first}..{block_last}, "
        f"strictly before the series' first bar {boundary}: disjoint from "
        f"every earlier read; judged once and counted{seam_note}",
        verdict_of_record=None if rec is None else rec.passed,
        verdict_of_record_on=None if rec is None else rec.run_on,
        reads_before=len(prior),
        counted_retries=sum(1 for p in prior if p.counted_retry))


def bound_rejudge_decision(prior: Sequence[PriorRead], *, of_strategy: str,
                           kind: str, figure_basis: str) -> HoldoutDecision:
    """CL-520's re-run, decided from the cell's own record.

    `prior` is this cell's earlier judgements in store order; the FIRST is the
    verdict of record (642). The re-run reads the same held-out data as that
    record, so it is never a fresh look in 643 (2)'s sense and `clamp` keeps
    a FAIL of record failed; a PASS of record may be taken away (642's own
    words), which is the retire-only half of the ruling. Refused
    (UNDECIDABLE) where the record is empty, since then there is nothing to
    re-run, or where the record does not say whether it passed."""
    rec = prior[0] if prior else None
    if rec is None or rec.passed is None:
        return HoldoutDecision(
            UNDECIDABLE, f"CL-520 re-run of {of_strategy}: no verdict of record "
            "on the stores for this cell, so there is nothing to re-run")
    return HoldoutDecision(
        BOUND_REJUDGE,
        f"CL-520 {kind} re-run of {of_strategy} on its own consumed window, "
        f"only the delay changed, now {figure_basis[:160]}; a later read of "
        "the same held-out data (642's floor holds: a FAIL of record stays "
        "FAILED); counted",
        verdict_of_record=rec.passed, verdict_of_record_on=rec.run_on,
        reads_before=len(prior),
        counted_retries=sum(1 for p in prior if p.counted_retry))


def computed_final(row: Mapping) -> Optional[bool]:
    """What the judge COMPUTED for a judged row before 642's clamp: the
    recorded `final_pass`, or True where the clamp note says it lowered a
    computed pass. None for a row that carries no `final_pass`.

    Read from the record the judge already writes (`holdout_discipline` with
    its `clamp_note`), so nothing about the judge changes to supply it."""
    if not isinstance(row, Mapping) or "final_pass" not in row:
        return None
    if bool(row.get("final_pass")):
        return True
    hd = row.get("holdout_discipline")
    note = str((hd or {}).get("clamp_note") or "") if isinstance(hd, Mapping) else ""
    return note.startswith(CLAMPED_MARK)
