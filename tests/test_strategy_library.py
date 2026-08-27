"""The strategy library, and whether it agrees with the repo.

**WHY THIS FILE EXISTS.** On 2026-08-21 Apex reasoned for hours about strategy
selection from `alpha/registry.py`'s three entries, and placed S023 at the
centre of the KC4 chain — while the library ranked it **P17 of 20**. Nothing
in the codebase could see the library, so nothing could contradict the
assumption.

**EVERY TEST HERE SKIPS RATHER THAN FALLS BACK.** The workbook is the source
of truth; a test that substituted an inline copy when it was locked would be
asserting against the copy, which is the drift the module refuses to create.
"""

from __future__ import annotations

import pathlib

import pytest

from adaptive_apex.research import strategy_library as sl

pytestmark = pytest.mark.skipif(
    not sl.available(),
    reason="strategy scorecard workbook absent or locked by an open Excel "
           "session — the library is not transcribed, so there is nothing to "
           "check against")


# ═══════════════════════════════════════════ the workbook's shape

def test_the_column_map_still_matches_the_workbook():
    """**THE LOAD-BEARING GUARD.** Every read in the module is POSITIONAL. A
    column inserted into the scorecard would shift `verdict` into
    `dispersion` and be reported as data rather than as a break."""
    sl.verify_schema()


def test_the_library_is_read_and_never_transcribed():
    """A second copy of 244 rows would drift from the workbook — R-002's
    shape, and the defect this programme exists to remove."""
    import inspect
    import re

    src = inspect.getsource(sl)
    # **COUNTED, NOT NAME-MATCHED.** A first draft forbade the string
    # "S076 ·" and failed on the DOCSTRING that explains the id parser — the
    # same false-positive shape as the cost guard matching FEED for FEE.
    # Prose may name a strategy; a TRANSCRIPTION would carry hundreds of ids.
    ids = set(re.findall(r"S\d{3}", src))
    assert len(ids) < 10, (
        f"{len(ids)} distinct strategy ids appear in the module — that is a "
        "transcription, not prose, and the workbook is no longer the only "
        "source of truth")


# ═══════════════════════════════════════════ what the library contains

def test_the_library_holds_the_whole_screened_book():
    strategies = sl.strategies()
    assert len(strategies) == 244, (
        "the library's size moved — a strategy was added or removed, which "
        "changes the multiple-comparisons count KC4 reads")
    assert all(s.strategy_id for s in strategies)


def test_the_test_queue_is_the_slotted_and_costed_subset():
    """Both conditions are required. A slot verdict with no feasibility level
    has not been costed; a feasibility level on a rejected strategy is not a
    candidate."""
    queue = sl.test_queue()
    assert len(queue) == 19
    assert all(s.slotted for s in queue)
    assert all(s.feasibility_level is not None for s in queue)
    # And it is a strict subset of the slotted set, which is larger.
    slotted = [s for s in sl.strategies() if s.slotted]
    assert len(slotted) == 56 and len(queue) < len(slotted)


def test_the_queue_is_ordered_by_evoi_not_by_conviction():
    """**The panel answered a specific question and the order encodes it:**
    EVoI is `f(conviction, resolvable dispersion, test cost)`. A strategy
    everyone agrees about teaches little by being tested, however good it
    looks. Re-sorting on conviction would substitute a different question."""
    queue = sl.test_queue()
    ranks = [s.evoi_order for s in queue]
    assert ranks == sorted(ranks), "the queue is not in EVoI order"
    assert queue[0].strategy_id == "S076", (
        "P1 is no longer S076 — the library's own top pick has changed and "
        "any plan built on the old one needs re-reading")


def test_s023_is_seventeenth_and_that_is_the_finding():
    """**The specific error this module was built to make impossible.** S023
    was treated as THE candidate; the library ranks it P17 of 20."""
    queue = sl.test_queue()
    s023 = next(s for s in queue if s.strategy_id == "S023")
    assert s023.evoi_order == 17
    ahead = [s.strategy_id for s in queue if s.evoi_order < s023.evoi_order]
    assert len(ahead) >= 10, (
        "S023 is no longer far down the queue — the ranking moved and the "
        "priority argument needs re-making")


def test_every_strategy_carries_a_full_blind_panel():
    """Five judges, no gaps. A strategy judged by fewer would have a verdict
    resting on a smaller panel than the protocol requires."""
    judgments = sl.judgments()
    assert len(judgments) == 1220
    by_strategy = {}
    for j in judgments:
        by_strategy.setdefault(j.strategy_id, set()).add(j.model_id)
    assert len(by_strategy) == 244
    sizes = {len(v) for v in by_strategy.values()}
    assert sizes == {5}, f"panel sizes are not uniform: {sorted(sizes)}"


def test_judgments_carry_a_reason_not_just_a_verdict():
    """The rubric requires `rationale_why` and `rationale_threat`. A verdict
    with neither cannot be challenged, which is what the panel is for."""
    for j in sl.judgments("S076"):
        if j.abstained:
            continue
        assert j.verdict and (j.why or j.threat), (
            f"{j.model_id} judged S076 with no recorded reasoning")


# ═══════════════════════════════════════════ the sync check

def test_the_repo_and_the_library_disagree_about_what_has_been_tested():
    """**THE POINT OF THE MODULE, PINNED AS IT STANDS TODAY.**

    `Post-test outcomes` is EMPTY while `data/backtests/s023/` holds a
    complete run. Two systems hold halves of one fact, which is R-002's shape
    at the level of the programme rather than the code.

    **This test asserts the gap EXISTS**, because it does. It is written to
    fail the day the gap closes — at which point the assertion is inverted
    deliberately, not deleted, so the closure is recorded.
    """
    gaps = sl.sync_gaps()
    # **NOTHING IS UNRECORDED.** This is the state that was alarming and it
    # is now empty: S023's run was written to
    # `data/backtests/s023/post_test.jsonl` on 2026-08-21 by
    # `research/post_test_record.py`.
    assert gaps["unrecorded"] == [], (
        f"{gaps['unrecorded']} have artefacts on disk and NO post-test "
        "record anywhere — a run whose numbers reached nobody")
    # The workbook has not imported it. That is a QUEUE, not a defect: the
    # repo is authoritative for outcomes and the workbook lags by design.
    # ~~`== ["S023"]`~~ — **GREW 2026-08-21, and growth here is the system
    # working.** `scripts/library_backtest.py` ran the ruled-basket
    # candidates and wrote a post-test record for each: S076, S096, MAF04 and
    # S207 join S023 in the queue. The workbook lags by design, so a longer
    # queue means more runs have reached the repo — the opposite of the
    # alarming state, which is `claimed_not_tested` below.
    #
    # **Asserted as a SET, and that is deliberate.** The first version pinned
    # a single-element list, so every honest run would have reddened this
    # test and invited a re-pin without a re-read. What matters is which
    # strategies are queued, not how many.
    # **S054 JOINED 2026-08-24** — the first strategy scored on FRED macro
    # data and the PIT universe, and it carries a DECLINE rather than a kill:
    # 3 independent crisis episodes in 13.9 years against a floor of 5. The
    # queue growing on a decline matters as much as on a kill; a strategy
    # that could not be tested is a result the workbook needs.
    # **S210 JOINED 2026-08-24** — the first strategy tested under the
    # conviction-order ruling, and the first with a sample that can carry a
    # verdict: 261 index-addition events against the 2-to-9 trades every
    # earlier run rested on.
    # **S024 and S162 JOINED 2026-08-25** — the breadth family, both killed,
    # and both on a PROVISIONAL instrument: neither has a ruled cell, so ISUS
    # is the stated default under the standing universe ruling and a ruling
    # naming a different proxy invalidates those two runs.
    #
    # **THE QUEUE THEN GREW BY 72 RETRACTIONS ON THE SAME DAY.**
    # `backtest_all_runnable.py` wrote a row for every strategy it ran, and
    # its family mapping collapsed distinct specs onto one rule and one
    # universe — 74 strategies, 19 distinct KC1 values. Every one of those
    # rows now carries a `*-BATCH-RETRACTION-2026-08-25` record beside it.
    # They stay in the queue rather than being deleted, on MAF05's precedent:
    # the workbook imports the retraction too, and a bad row quietly removed
    # is a row nobody learns from.
    #
    # Asserted as a FLOOR rather than an exact set: the queue now grows
    # whenever anything is run OR retracted, and pinning the exact membership
    # made every honest act redden this test.
    queued = set(gaps["awaiting_import"])
    assert {"S023", "S076", "S096", "MAF04", "S207", "MAF05", "S054",
            "S210", "S024", "S162"} <= queued
    assert len(queued) >= 10
    # **MAF05 IS IN THE QUEUE CARRYING A RETRACTION, NOT A RESULT.** Its
    # first run executed S096's rule and produced byte-identical numbers for
    # two different strategies; `MAF05-RETRACTION-2026-08-21` supersedes it
    # and records that MAF05 is untested. It stays in the queue rather than
    # being deleted so the workbook imports the retraction too — a bad row
    # quietly removed is a row nobody learns from.
    assert gaps["claimed_not_tested"] == [], (
        "a workbook row has no artefacts on disk — a claim with nothing "
        "behind it, and the only one of the three states that is alarming")


def test_backtested_is_not_one_thing():
    """**"Backtested" covers several different states and the module says
    which one**, rather than letting one word carry all of them.

    *(Updated 2026-08-24. This test previously asserted S023 had NO deflated
    statistic and was in-sample only — true of the 2026-08-10 backfilled row
    it was written against, and superseded by real work: the 2026-08-24 run
    over survivorship-free breadth reserves a holdout and computes PBO. The
    assertions moved; the intent did not, and S023 is now a SHARPER example
    of it than before — it carries a deflation statistic and still has no
    out-of-sample split, which is exactly the distinction one word would
    hide.)*

    *(Updated again 2026-08-26: the walk-forward WAS built — `walk_forward.py`
    existed and was wired — and its result was being dropped between the
    runner and the record. `oos_split` is populated now. `n_trials` still is
    not.)*
    """
    e = sl.backtest_evidence("S023")
    assert e.has_repo_artifacts is True
    assert e.in_post_test_sheet is False
    # Read from the REPO record now, not from the workbook's empty sheet.
    assert e.is_in_sample_only is False
    assert e.deflated_t_and_pbo is not None and "PBO" in e.deflated_t_and_pbo
    # **`oos_split` IS NOW POPULATED, and that is the half that moved.**
    # `research/walk_forward.py` had existed and been wired all along — every
    # runner passed `walk_forward_steps=5` and `measurement_runner` called it
    # — but the payload mapping had no entry for it, so a computed fold
    # summary was dropped before the record. Fixed 2026-08-26; identical in
    # shape to the KC1 defect fixed the day before.
    assert e.is_oos_split is not None and "steps" in e.is_oos_split
    # ~~**`n_trials` is STILL absent**, and that is the half that has not
    # moved: KC4's k is recorded in the run's own note, not in this column.~~
    #
    # **STRUCK 2026-08-26 — IT MOVED, AND THIS TEST IS HOW WE KNOW.** `n_trials`
    # was the fourth of six instances of one defect found on 2026-08-25: a
    # measurement computed and then lost between the runner and the record.
    # It was null on all 231 rows while the count sat in
    # `len(output.trial_returns)` the whole time.
    #
    # It is now COUNTED from the trial series a run actually supplied, never
    # declared — a k that can be edited independently of the grid is a k that
    # will eventually disagree with it. R-KILL-4 defines k as every
    # configuration compared, and the deflated Sharpe reported beside it
    # corrects for exactly that number, so leaving it blank stated the
    # correction without stating what was corrected for.
    assert e.n_trials is not None, (
        "n_trials has gone absent again — the count is computed at every run "
        "with trials, so a null here means it is being dropped between the "
        "runner and the record, which is the defect this line used to record")
    assert "configurations compared" in e.n_trials
    assert any("has not imported" in n for n in e.notes)
    # And the record STATES its gaps rather than leaving them inferred.
    assert any("NOT MEASURED" in n or "walk-forward" in n for n in e.notes)


def test_the_n_trials_column_exists_and_is_the_k_kc4_needs():
    """R-KILL-2 leaves KC4's `k` unruled while the library reserves a column
    for it. Asserted so the two are known to be the same question."""
    import openpyxl

    wb = openpyxl.load_workbook(sl.WORKBOOK, read_only=True, data_only=True)
    header = next(wb[sl.SHEET_POST_TEST].iter_rows(
        min_row=1, max_row=1, values_only=True))
    assert "n_trials" in str(header[5])
    assert "Bonferroni" in str(header[5])


# ═══════════════════════════════════════════ the failure modes

def test_a_missing_workbook_answers_nothing_rather_than_guessing():
    """The module must never substitute a stale inline copy."""
    original = sl.WORKBOOK
    try:
        sl.WORKBOOK = pathlib.Path("no_such_workbook.xlsx")
        assert sl.available() is False
        with pytest.raises(sl.StrategyLibraryUnavailable, match="repo root"):
            sl.strategies()
    finally:
        sl.WORKBOOK = original
    assert sl.available() is True, "the seam was not restored"


def test_the_id_join_drops_the_version_stamp():
    """`'S076 · v1.7'` joins to `data/backtests/s076/`, which carries no
    version. A join that kept it would report every strategy as untested."""
    assert sl._clean_id("S076 · v1.7") == "S076"
    assert sl._clean_id("S023") == "S023"
    assert sl._clean_id(None) == ""


def test_unranked_strategies_sort_last_not_first():
    """A missing EVoI rank must not become priority zero."""
    ranked = sl.Strategy(
        strategy_id="X", spec="", asset_class="", clock="", status="",
        verdict="slot", conviction=None, dispersion=None, evoi_rank="P3",
        archetype=None, feasibility_level=1)
    unranked = sl.Strategy(
        strategy_id="Y", spec="", asset_class="", clock="", status="",
        verdict="slot", conviction=None, dispersion=None, evoi_rank=None,
        archetype=None, feasibility_level=1)
    assert ranked.evoi_order < unranked.evoi_order


# ═══════════════════════════════ the outcome record itself

def test_a_record_must_state_its_gaps():
    """**AN EMPTY STRING IS REFUSED, NOT DEFAULTED.** A run with no stated
    limitations reads as a validated one — and S023 spent three weeks being
    described that way."""
    from adaptive_apex.research.post_test_record import (
        PostTestRecord, PostTestRecordMisuse)

    with pytest.raises(PostTestRecordMisuse, match="state its gaps"):
        PostTestRecord(strategy_id="X", run_id="r", recorded_on="2026-08-21")


def test_in_sample_only_is_derived_not_asserted():
    """A caller cannot claim a run was validated; the record decides from
    whether the three validation fields carry values."""
    from adaptive_apex.research.post_test_record import PostTestRecord

    bare = PostTestRecord(strategy_id="X", run_id="r",
                          recorded_on="2026-08-21", stated_gaps="none stated")
    assert bare.is_in_sample_only is True
    assert bare.missing_validation == (
        "oos_split", "n_trials", "deflated_t_and_pbo")

    validated = PostTestRecord(
        strategy_id="X", run_id="r", recorded_on="2026-08-21",
        stated_gaps="holdout reserved",
        measured={"oos_split": "75/25", "n_trials": 46,
                  "deflated_t_and_pbo": "t=2.1 PBO=0.18"})
    assert validated.is_in_sample_only is False
    assert validated.missing_validation == ()


def test_an_unmeasured_field_is_present_as_none_not_omitted():
    """A row that simply LEFT OUT `oos_split` would be indistinguishable from
    one where the question was never asked."""
    import json

    from adaptive_apex.research.post_test_record import (
        MEASURED_FIELDS, PostTestRecord)

    payload = json.loads(PostTestRecord(
        strategy_id="X", run_id="r", recorded_on="2026-08-21",
        stated_gaps="nothing measured").to_json())
    assert set(payload["measured"]) == set(MEASURED_FIELDS)
    assert all(v is None for v in payload["measured"].values())


def test_a_typo_in_a_measured_field_is_an_error_not_a_dropped_measurement():
    from adaptive_apex.research.post_test_record import (
        PostTestRecord, PostTestRecordMisuse)

    with pytest.raises(PostTestRecordMisuse, match="unknown measured field"):
        PostTestRecord(strategy_id="X", run_id="r", recorded_on="2026-08-21",
                       stated_gaps="g", measured={"retrun_over_maxdd": 1.0})


def test_the_record_reads_no_clock():
    """`recorded_on` is threaded in. A record that stamped itself would
    differ between two replays of the same run."""
    import inspect

    from adaptive_apex.research import post_test_record

    src = inspect.getsource(post_test_record)
    for forbidden in ("time.time", "datetime.now", "utcnow", "date.today"):
        assert forbidden not in src, f"{forbidden} in a recorded artefact"


def test_s023s_backfilled_record_carries_its_measured_figures_and_its_absences():
    """The 2026-08-10 row was backfilled from the ledger, and says so. What it
    MEASURED is present; what it did NOT do is present as None rather than
    missing.

    *(Updated 2026-08-24. This previously asserted `len(rows) == 1` — true
    when S023 had one row and false the moment it was re-tested. A count is
    not an identity: the subject is now named by its run id, so re-testing
    S023 again does not break a test about the backfilled row.)*
    """
    from adaptive_apex.research.post_test_record import read

    rows = [r for r in read("S023")
            if r.get("run_id") == "s023-shadow-alpha-2026-08-10"]
    assert len(rows) == 1, "the backfilled 2026-08-10 row is not on file"
    row = rows[0]
    assert row["is_in_sample_only"] is True
    assert row["measured"]["return_over_maxdd"] == 36.16
    assert row["measured"]["oos_split"] is None
    assert row["measured"]["n_trials"] is None
    assert "Backfilled" in row["stated_gaps"]
    assert row["data_snapshot_hash"] and row["code_hash"]


def test_s023s_two_superseded_rows_are_marked_as_superseded():
    """**A wrong row left un-marked reads as a result.** The two
    `S023-breadth-pit-2026-08-24` rows recorded a null KC1 on the key-name
    defect, and the first of them scored KC4 against cash rather than
    buy-and-hold. They are retained as the only evidence the defect existed,
    so something on the file has to say they are not to be read."""
    from adaptive_apex.research.post_test_record import read

    rows = read("S023")
    superseded = [r for r in rows
                  if r.get("run_id") == "S023-breadth-pit-2026-08-24"]
    assert len(superseded) == 2, "the superseded rows are not on file"

    marker = [r for r in rows
              if r.get("run_id") == "S023-SUPERSESSION-2026-08-24"]
    assert len(marker) == 1
    gaps = marker[0]["stated_gaps"]
    assert "SUPERSED" in gaps and "S023-breadth-pit-2026-08-24" in gaps
    assert "kc1_ratio" in gaps          # names the defect, not just the fact

    # The STANDING result is the last row, so `backtest_evidence` reads the
    # measurement and not the retraction.
    #
    # ~~`assert rows[-1]["run_id"].startswith("S023-breadth-pit-vs-bh-")`~~
    #
    # **STRUCK 2026-08-26. THE PREFIX WAS PINNED TWICE AND BROKE TWICE.** The
    # comment above records the first repair — the exact DATE was pinned, and
    # an ordinary re-run looked like a regression — and the fix was to pin the
    # PREFIX instead. That is the same mistake one step weaker: it assumes the
    # last row will always come from that particular runner.
    #
    # It broke when consolidation appended a `S023-CONSOLIDATED-*` row, which
    # is a legitimate later row carrying the union of every measurement since
    # the last retraction. Pinning a naming convention cannot survive a new
    # kind of row, and new kinds of row are exactly what an append-only ledger
    # accumulates.
    #
    # **THE PROPERTY, NOT THE NAME.** What must hold is that the standing
    # result is a MEASUREMENT and not a retraction or supersession marker —
    # that is what makes `backtest_evidence` read a figure rather than a
    # withdrawal.
    last = rows[-1]
    assert not any(w in last["run_id"].upper()
                   for w in ("SUPERSESSION", "RETRACTION")), (
        f"S023's standing row is {last['run_id']}, a withdrawal rather than a "
        "measurement; `backtest_evidence` would read no figure at all")
    assert any(v is not None for v in (last.get("measured") or {}).values()), (
        f"S023's standing row {last['run_id']} carries no measurement")
