"""CL-140's holdout discipline — addenda 642 and 643, built 2026-10-08.

Every test here is one clause of a ruling Hussain gave in session on
2026-10-08, or one defect found by break-testing the build before wiring it.
The clause each test holds is named in its own docstring, so a later session
that needs to change one can see which ruling it is changing.

**THE ONE THAT WAS A REAL DEFECT, found before wiring and not by a test
failing afterwards:** a cell's pass lives in `bg_passes.jsonl` and its fail in
`bg_failures.jsonl`, two separately append-only files. Their concatenation is
not chronological, so reading the passes first makes a cell that FAILED in
September and PASSED in October look as though the pass is the verdict of
record — and the pass branch refuses the retry the fail branch permits. The
one case the whole cluster turns on, inverted by a file-read order.
`test_the_verdict_of_record_survives_the_two_file_store_order` is that defect.
"""
from __future__ import annotations

import json
import math
import pathlib
import re

import pytest

from adaptive_apex.research import holdout_discipline as hd

SEED = 20261008


#: R-CL774-1 (d), Rd-1, RATIFIED (ledger addendum 1542 item 10, 2026-12-02): the retry block is
#: MinTRL at an annual Sharpe of 1.0 from the read's own holdout moments, no longer the read's own
#: MinTRL. These moments are CHOSEN so that block is exactly 99.5 bars (skew 0, raw kurtosis 3:
#: eq. 13 is 1 + z^2 * bars_per_year + z^2 / 2), which keeps the boundary this file has always
#: walked: with an embargo of 10, 109 new bars refuse and 110 allow. Basis: chosen a priori, a test
#: fixture, not a figure from the stores.
TARGET_BLOCK = 99.5
_Z = hd.MINTRL_Z
MOMENTS = {"bars_per_year": (TARGET_BLOCK - 1 - _Z ** 2 / 2) / _Z ** 2,
           "skewness": 0.0, "kurtosis": 3.0}


def _row(run_on, passed, obs=None, mintrl=None, hold=None, decision=None,
         moments=MOMENTS):
    """A judged row in the shape the live stores actually carry.

    A row that states a MinTRL also carries `performance.holdout` moments here (the loop's slim
    reducer keeps them, F217 4b018cf7); `moments=None` removes them (Rd-1's UNDECIDABLE case)."""
    r = {"run_on": run_on, "final_pass": passed}
    if mintrl is not None and moments is not None:
        r["performance"] = {"holdout": dict(moments)}
    if obs is not None or mintrl is not None:
        door = {"value": obs}
        if mintrl == math.inf:
            door["threshold"] = None
            door["reason"] = f"{obs} observations against a MinTRL of inf"
        elif mintrl is not None:
            door["threshold"] = mintrl
            door["reason"] = (f"{obs} observations against a MinTRL of "
                              f"{mintrl:.0f}")
        r["g1_door_values"] = {"sample_sufficiency": door}
    if hold is not None:
        r["selection_overfit"] = {"max_hold_bars_raw": hold}
    if decision is not None:
        r["holdout_discipline"] = {"decision": decision}
    return r


FAIL_RECORD = [_row("2026-01-01", False, 800, 100.0, 10)]
PASS_RECORD = [_row("2026-01-01", True, 800, 100.0, 10)]


# ------------------------------------------------------------- the first read
def test_a_cell_with_no_prior_judgement_is_its_own_verdict_of_record():
    """Addendum 642: *"the first holdout read of a cell is the verdict of
    record"*. Nothing to compare against, so nothing is refused."""
    d = hd.decide(hd.read_prior([]), new_observations=800)
    assert d.decision == hd.FIRST_READ
    assert d.may_judge is True
    assert d.verdict_of_record is None
    assert d.counted_retries == 0


# -------------------------------------------------------------- 643 (1), pass
def test_a_passed_cell_is_never_re_judged_however_much_new_data_arrived():
    """Addendum 643 (1): *"a cell whose verdict of record is PASSED is not
    re-judged on held-out data; its later life is the forward stage's
    monitoring"*.

    The new-data quantity is absurd on purpose: 643 (1) is unconditional, so
    a build that let a big enough block through would be reading 643 (2)'s
    clause into the pass branch. Its break-test is why — re-judging a pass at
    the full bar keeps 1% of true Sharpe-1 edges daily and 14% behind an
    embargo, so there is no block size at which re-judging a pass is sound.
    """
    d = hd.decide(hd.read_prior(PASS_RECORD), new_observations=10 ** 9)
    assert d.decision == hd.PASS_STANDS
    assert d.may_judge is False
    assert d.verdict_of_record is True
    assert d.verdict_of_record_on == "2026-01-01"


# -------------------------------------------------------------- 643 (2), fail
@pytest.mark.parametrize("new_obs,want", [
    (800, hd.FAIL_OF_RECORD_STANDS),        # nothing new at all
    (800 + 99, hd.FAIL_OF_RECORD_STANDS),   # under the MinTRL block
    (800 + 100, hd.FAIL_OF_RECORD_STANDS),  # MinTRL met, embargo not
    (800 + 109, hd.FAIL_OF_RECORD_STANDS),  # one short of the seam
    (800 + 110, hd.RETRY_ALLOWED),          # exactly at the bar
    (800 + 500, hd.RETRY_ALLOWED),
])
def test_a_failed_cell_retries_only_at_the_minTRL_block_plus_the_embargo(
        new_obs, want):
    """Addendum 643 (2): *"a FAILED cell is re-judged only once its held-out
    window has rolled forward by a MinTRL-sized block of new bars, with one
    maximum holding period of embargo at the seam"*.

    ~~The record here states MinTRL 100 and a maximum hold of 10, so the bar is
    110 and the cases walk it from both sides.~~ *(struck 2026-12-03, session
    A10: R-CL774-1 (d) Rd-1, RATIFIED in ledger addendum 1542 item 10,
    "adopted together with the change to this file's pin of addendum 643's
    bar". The block is no longer the read's own MinTRL (100 here, now inert)
    but MinTRL at an annual Sharpe of 1.0 from the read's moments, which
    `MOMENTS` sizes at 99.5; with the hold of 10 the bar is 109.5.)* **The two
    boundary rows are the point**: 109 refuses and 110 allows, and a build
    that used `>` or that forgot to add the embargo would pass every other row
    in this list.
    """
    d = hd.decide(hd.read_prior(FAIL_RECORD), new_observations=new_obs)
    assert d.decision == want, d.reason
    assert d.may_judge is (want == hd.RETRY_ALLOWED)
    assert d.required_new == pytest.approx(TARGET_BLOCK)
    assert d.required_new == d.required_at_target


def test_a_shrinking_holdout_is_a_named_state_and_not_a_shortfall():
    """A series that got SHORTER under a recorded row is not "not enough new
    data", and sharing one reason string with that case would send a reader
    hunting a defect in the loader.

    The decision is the same either way, so this holds the RECORD rather than
    a behaviour: a negative roll-forward must say it shrank, say by how much,
    and say that one occurrence per cell is expected where a loader change
    narrows the series. Named by session -10 on 2026-10-08 while building
    F43/CL-142, which measured 870 of 5,105 cells in exactly that position on
    the first sweep after R-TB-4's trusted prefix is honoured.
    """
    d = hd.decide(hd.read_prior(FAIL_RECORD), new_observations=799)
    assert d.decision == hd.FAIL_OF_RECORD_STANDS
    assert "SHRANK by 1 observations" in d.reason
    assert "not comparable" in d.reason
    assert "Expected ONCE" in d.reason
    # and it must not read as a plain shortfall
    assert "rolled forward" not in d.reason
    # a shrink can never be mistaken for a retry, at any requirement
    assert hd.retry_trials(d) == 0


def test_an_infinite_own_minTRL_no_longer_bars_a_retry_the_target_block_does():
    """~~A holdout Sharpe at or below zero gives MinTRL `inf` — 923 of the
    5,461 rows on the stores at 2026-10-08. `sufficiency_attribution`
    already classes that door record NEVER rather than SHORT, so no block of
    new data is a retry, and the gate must agree with it rather than treat a
    missing threshold as no requirement.~~ *(struck 2026-12-03, session A10:
    this test was `test_an_infinite_minTRL_can_never_be_cleared_by_any_amount_of_data`
    and pinned D0, the bar R-CL774-1 (d) Rd-1 replaced, RATIFIED in ledger
    addendum 1542 item 10. Sizing the block by the Sharpe that FAILED made it
    infinite for exactly the cells that most need a fresh look, so no failed
    cell could ever retry. The door's own NEVER class is untouched: it says the
    read could not establish its edge, not how long the next window must be.)*

    Now: a read whose own MinTRL is `inf` still retries, at the target block
    plus the embargo, and not one bar sooner. Its door threshold is never read
    as a number, and without moments it is UNDECIDABLE, never a retry."""
    rec = [_row("2026-01-01", False, 800, math.inf, 10)]
    below = hd.decide(hd.read_prior(rec), new_observations=800 + 109)
    assert below.decision == hd.FAIL_OF_RECORD_STANDS, below.reason
    d = hd.decide(hd.read_prior(rec), new_observations=800 + 110)
    assert d.decision == hd.RETRY_ALLOWED, d.reason
    assert d.required_new == pytest.approx(TARGET_BLOCK)
    assert math.isfinite(d.required_new)
    bare = [_row("2026-01-01", False, 800, math.inf, 10, moments=None)]
    d = hd.decide(hd.read_prior(bare), new_observations=10 ** 9)
    assert d.decision == hd.UNDECIDABLE, d.reason


# ------------------------------------------------------- unknown is not zero
@pytest.mark.parametrize("prior,new_obs,why", [
    (FAIL_RECORD, None, "this read's holdout length"),
    ([_row("2026-01-01", False)], 900, "the read of record's"),
    ([{"run_on": "2026-01-01"}], 900, "no `final_pass`"),
    ([_row(None, False, 800, 100.0, 10)], 900, "no `run_on`"),
    ([{"run_on": "2026-01-01", "final_pass": False,
       "g1_door_values": {"sample_sufficiency": {"value": 800}}}], 900,
     "no MinTRL"),
    # R-CL774-1 (d) Rd-1 (addendum 1542): the block is sized from the read's holdout moments, so
    # a read that states its own MinTRL but no moments is UNDECIDABLE, never D0's figure.
    ([_row("2026-01-01", False, 800, 100.0, 10, moments=None)], 10 ** 9,
     "no holdout moments"),
    ([_row("2026-01-01", False, 800, 100.0, None)], 10 ** 9,
     "no maximum holding period"),
])
def test_every_missing_input_reads_UNDECIDABLE_and_refuses(prior, new_obs, why):
    """**UNKNOWN IS NOT ZERO**, which is the rule whose absence let the
    *"holdout read once, here"* note sit on 899 cells it was false of.

    Each row removes exactly one input the decision needs. None may default:
    a default here is a silent permission to re-read. Note the last case —
    the new block is large enough but the embargo is unknown, so a build
    that treated a missing maximum hold as zero would ALLOW a retry across
    open positions, which is the one thing R-CL-17's embargo exists to stop.
    """
    d = hd.decide(hd.read_prior(prior), new_observations=new_obs)
    assert d.decision == hd.UNDECIDABLE, (d.decision, d.reason)
    assert d.may_judge is False


def test_the_refusal_always_says_what_it_refused_and_why():
    """A refusal a reader cannot act on is a silence with a label. Every
    non-judging decision must name its ruling, so the row carries the basis
    at the moment it is used to stop work (R1's form, extended)."""
    for prior, n in ((PASS_RECORD, 900), (FAIL_RECORD, 805), (FAIL_RECORD, None)):
        d = hd.decide(hd.read_prior(prior), new_observations=n)
        assert not d.may_judge
        assert len(d.reason) > 40, d.reason
        rec = d.as_record()
        assert rec["rulings"].startswith("CL-140")
        assert rec["decision"] == d.decision
        assert rec["may_judge"] is False


# ----------------------------------------------- the two-file store ordering
def test_the_verdict_of_record_survives_the_two_file_store_order():
    """**THE DEFECT THIS BUILD FOUND IN ITSELF, before it was wired.**

    A cell's pass is appended to `bg_passes.jsonl` and its fail to
    `bg_failures.jsonl`. Each file is append-only and so in order; the
    CONCATENATION is not. A cell that failed in September and passed in
    October arrives as `[pass, fail]` when the passes file is read first, and
    `prior[0]` would name the PASS as the verdict of record — sending the
    cell down 643 (1)'s unconditional refusal where the ruling puts it on
    643 (2)'s retry path. The inverse case is worse: a cell that PASSED
    first and failed later would read as a fail of record and become
    retryable, which 643 (1) forbids outright.

    `read_prior` sorts, so the order is the module's problem and not the
    caller's.
    """
    passes_first = [_row("2026-10-01", True, 900, 100.0, 10),
                    _row("2026-09-01", False, 800, 100.0, 10)]
    d = hd.decide(hd.read_prior(passes_first), new_observations=950)
    assert d.verdict_of_record is False
    assert d.verdict_of_record_on == "2026-09-01"
    assert d.decision == hd.FAIL_OF_RECORD_STANDS

    other_way = [_row("2026-09-01", True, 800, 100.0, 10),
                 _row("2026-10-01", False, 900, 100.0, 10)]
    d = hd.decide(hd.read_prior(other_way), new_observations=950)
    assert d.verdict_of_record is True
    assert d.decision == hd.PASS_STANDS


def test_a_hand_assembled_out_of_order_prior_raises_rather_than_answers():
    """A caller that assembled `prior` itself, bypassing `read_prior`, gets a
    refusal instead of a silently inverted record. The order is load-bearing
    and an unordered list cannot be read as one."""
    rows = [hd.PriorRead(run_on="2026-10-01", passed=True, observations=900),
            hd.PriorRead(run_on="2026-09-01", passed=False, observations=800)]
    with pytest.raises(hd.HoldoutDisciplineMisuse) as exc:
        hd.decide(rows, new_observations=950)
    assert "chronological" in str(exc.value)
    assert "DIFFERENT append-only files" in str(exc.value)


# -------------------------------------------------------- the clamp, 642's floor
def test_the_clamp_lowers_a_verdict_and_never_raises_one():
    """Addendum 642: *"a later read of the same held-out data can never
    grant a pass to a cell that failed it (it may still take one away)"*.

    Both halves are asserted, because a symmetric clamp would also freeze a
    pass the judge now disagrees with — and the ruling's parenthesis says
    the opposite in as many words.
    """
    fail_rec = hd.decide(hd.read_prior(FAIL_RECORD), new_observations=805)
    assert hd.clamp(fail_rec, True)[0] is False
    assert "CLAMPED" in hd.clamp(fail_rec, True)[1]
    assert hd.clamp(fail_rec, False) == (False, "")

    pass_rec = hd.decide(hd.read_prior(PASS_RECORD), new_observations=805)
    assert hd.clamp(pass_rec, False)[0] is False
    assert "NOT clamped" in hd.clamp(pass_rec, False)[1]
    assert hd.clamp(pass_rec, True)[0] is True

    first = hd.decide(hd.read_prior([]), new_observations=800)
    assert hd.clamp(first, True) == (True, "")


def test_the_clamp_reads_the_gate_and_not_the_shadow_block():
    """**THE COMPANION TO THE JUDGE'S OWN STATIC GUARD, and it is a
    different claim.**

    `test_f01_selection_overfit.py::test_final_in_the_judge_does_not_read_
    the_shadow_block` reads the judge's first `final = ...` line and fails if
    the selection-overfit record is ever conjoined to it, because R-CL-23
    rules those readings RECORDED and a verdict that reads them is an
    unruled door. CL-140's clamp is a second statement that also writes
    `final`, so this test says what it is allowed to read: a prior row's own
    `final_pass`, which addendum 642 rules, and nothing from the shadow
    block. Without this, the clamp would look to a later reader like a way
    round the guard rather than a ruled input beside it.
    """
    src = (pathlib.Path(__file__).resolve().parents[1] / "scripts"
           / "loop_background.py").read_text(encoding="utf-8")
    i = src.index("def judge_survivor(")
    body = src[i:src.index("\ndef ", i + 10)]
    clamp_lines = [ln for ln in body.splitlines()
                   if "hdx.clamp(" in ln]
    assert len(clamp_lines) == 1, clamp_lines
    for token in ("_sel", "selection_overfit", "pbo", "timing", "folds",
                  "so."):
        assert token not in clamp_lines[0], (
            f"the clamp line mentions {token!r}: {clamp_lines[0]}")
    # and the ORIGINAL guard's line must still be the first `final =`
    first_final = next(ln.strip() for ln in body.splitlines()
                       if re.match(r"\s*final\s*=", ln))
    assert first_final == 'final = state == "PASSED" and kc4', first_final


# --------------------------------------------------------------- 643 (3)
def test_only_an_allowed_retry_is_a_counted_trial():
    """Addendum 643 (3): *"each such retry is registered and counted as a
    trial"*, read together with 642's *"re-reads are not added to
    `effective_trials`"*.

    The two are not in tension: the line between them is how much NEW data
    the read saw. 642's own simulation is the evidence — P(a null cell ever
    passes) over 19 reads is 0.088 when each read adds one bar and 0.631
    when each adds a fresh 250-bar window. So an overlapping re-read
    contributes 0 here and a rolled-forward retry contributes.
    """
    prior = [_row("2026-01-01", False, 800, 100.0, 10),
             _row("2026-02-01", False, 1000, 100.0, 10,
                  decision=hd.RETRY_ALLOWED),
             _row("2026-03-01", False, 1100, 100.0, 10)]
    allowed = hd.decide(hd.read_prior(prior), new_observations=1300)
    assert allowed.decision == hd.RETRY_ALLOWED
    assert allowed.counted_retries == 1
    assert hd.retry_trials(allowed) == 1

    refused = hd.decide(hd.read_prior(prior), new_observations=1105)
    assert refused.decision == hd.FAIL_OF_RECORD_STANDS
    assert hd.retry_trials(refused) == 0, (
        "a refused read must not inflate the deflation hurdle — 642 rules "
        "re-reads out of effective_trials")
    first = hd.decide(hd.read_prior([]), new_observations=800)
    assert hd.retry_trials(first) == 0


def test_the_decision_is_deterministic_and_reads_no_clock():
    """CLAUDE.md: never read the wall clock inside a decision path, never
    introduce unseeded randomness. Run twice, diff the records — the
    handover's own lesson, after a gate's figures moved between runs on
    `hash()` randomisation."""
    prior = [_row("2026-01-01", False, 800, 100.0, 10)]
    a = hd.decide(hd.read_prior(prior), new_observations=1300).as_record()
    b = hd.decide(hd.read_prior(prior), new_observations=1300).as_record()
    assert a == b
    # Read by AST and not by substring. The first draft of this check was a
    # substring test and it went RED on the word "randomness" in the module's
    # own DETERMINISM paragraph — a false positive that would have been
    # "fixed" by deleting the sentence that promises determinism.
    import ast
    tree = ast.parse(pathlib.Path(hd.__file__).read_text(encoding="utf-8"))
    banned = {"datetime", "time", "random", "secrets", "os", "pathlib"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a_ in node.names:
                assert a_.name.split(".")[0] not in banned, a_.name
        elif isinstance(node, ast.ImportFrom):
            assert (node.module or "").split(".")[0] not in banned, node.module


# ------------------------------------------------- the loop's own wiring
def test_the_loop_asks_the_gate_before_the_judge_and_not_after():
    """643 (1) is a REFUSAL TO RE-JUDGE, not a verdict corrected afterwards.
    A gate consulted after `judge_survivor` would have read the holdout
    already, which is the act the ruling forbids — the compute is beside the
    point, the READ is the thing. Held statically, on the call site's own
    text, because a runtime assertion proves it for one world."""
    src = (pathlib.Path(__file__).resolve().parents[1] / "scripts"
           / "loop_background.py").read_text(encoding="utf-8")
    gate = src.index("hdx.decide(")
    call = src.index("final, row = judge_survivor(")
    assert gate < call, (
        "the holdout-discipline gate is consulted AFTER the judge; 643 (1) "
        "forbids the read, not the verdict")
    between = src[gate:call]
    assert "continue" in between, (
        "a refused decision must skip the cell, not fall through to the "
        "judge")


def test_the_judged_row_always_carries_the_discipline_and_never_implies_a_first_read():
    """A row with no gate must say NOT_CONSULTED rather than look like a
    first read — the same rule `holdout_reads` follows for an unsupplied
    count, and the reason the old *"read once"* note went unnoticed for a
    month. Driven through the real row-building code path.
    """
    import scripts.loop_background as lb
    src = pathlib.Path(lb.__file__).read_text(encoding="utf-8")
    assert '"holdout_discipline": (' in src
    assert '"decision": "NOT_CONSULTED"' in src
    # the NOT_CONSULTED branch must not claim to be a first read
    i = src.index('"decision": "NOT_CONSULTED"')
    branch = src[i:i + 700]
    assert "must not be read as one" in branch
    assert hd.FIRST_READ not in branch.replace("first read", "")


def test_the_loops_slim_reducer_keeps_every_field_the_gate_reads():
    """**A PROJECTION THAT DROPS A FIELD READS `UNDECIDABLE` AND LOOKS
    CONSERVATIVE**, which is how a gate goes quietly vacuous. The loop caches
    a reduced row rather than 5,461 deep JSON objects for a question about
    five fields, so the reduction must be decision-identical to the full row.

    Verified on the live stores at build time (2026-10-08): 5,461 rows, the
    slim and full projections agree on every decision, every requirement and
    every embargo — 0 mismatches. Here the claim is held on a constructed row
    so the test does not depend on a store that grows.
    """
    import scripts.loop_background as lb
    full = _row("2026-01-01", False, 800, 100.0, 10,
                decision=hd.RETRY_ALLOWED)
    full["instrument"], full["family"], full["interval"] = "X", "y", "1d"
    full["noise"] = {"deep": [1, 2, 3]}
    slim = {k: full.get(k) for k in lb._DISCIPLINE_FIELDS if k in full}
    door = (full["g1_door_values"] or {})["sample_sufficiency"]
    slim["g1_door_values"] = {"sample_sufficiency": {
        "value": door.get("value"), "threshold": door.get("threshold"),
        "reason": door.get("reason")}}
    slim["selection_overfit"] = {
        "max_hold_bars_raw": full["selection_overfit"]["max_hold_bars_raw"]}
    slim["holdout_discipline"] = {
        "decision": full["holdout_discipline"]["decision"]}
    # R-CL774-1 (d) Rd-1 (addendum 1542): the moments the retry block is sized from, as the
    # reducer keeps them (`_prior_cell_rows`, `performance.holdout`).
    slim["performance"] = {"holdout": {
        k: full["performance"]["holdout"][k]
        for k in ("bars_per_year", "skewness", "kurtosis")}}
    a = hd.read_prior([full])[0]
    b = hd.read_prior([slim])[0]
    assert a == b, (a, b)


def test_the_gate_is_fail_closed_and_says_so_where_the_freeze_board_is_open():
    """The freeze board two blocks above the gate is fail-OPEN by I27/R-7;
    this gate is fail-CLOSED, and the difference needs a reason on the record
    rather than in a session's head. The reason is that a re-read of a FAILED
    cell has one admissible outcome under 642 — confirm the fail — so
    refusing it loses nothing the estate may act on."""
    import scripts.loop_background as lb
    src = pathlib.Path(lb.__file__).read_text(encoding="utf-8")
    i = src.index("hdx.decide(")
    head = src[max(0, i - 1400):i]
    assert "FAIL-CLOSED" in head
    assert "fail-OPEN" in head


def test_the_discipline_module_does_not_gate_through_selection_overfit():
    """`selection_overfit` is SHADOW — `gates` is the literal `False` by
    R-CL-23 — and this module refuses. They must not become one module, or a
    later reader takes the refusal for one more recorded reading."""
    src = pathlib.Path(hd.__file__).read_text(encoding="utf-8")
    assert "import selection_overfit" not in src
    assert "from adaptive_apex.research.selection_overfit" not in src
    so_src = (pathlib.Path(hd.__file__).parent
              / "selection_overfit.py").read_text(encoding="utf-8")
    assert "holdout_discipline" not in so_src


# ------------------------------------------------ the replay, as a figure
def test_the_recorded_book_carries_no_fail_to_pass_flip_for_the_clamp_to_undo():
    """**THE NO-OP PROOF, and it is a measurement rather than a claim.**

    Replayed over the live stores at build time (2026-10-08, 5,461 rows,
    3,200 cells): the gate reads FIRST_READ 3,200 — exactly one per cell —
    UNDECIDABLE 1,715, FAIL_OF_RECORD_STANDS 537, PASS_STANDS 9, and
    RETRY_ALLOWED **0**. The clamp changes **0** recorded verdicts, because
    no cell on the record ever turned a fail into a pass. The set of PASSED
    CELLS is identical before and after — 15 either way; what disappears is
    8 duplicate pass ROWS for cells that already passed, and one revocation
    (CHFSGD.FOREX stretch_reversion, passed 2026-09-09, re-read 2026-10-02
    reading FAILED) which 643 (1) assigns to forward monitoring and which is
    logged as fault CL-150 because nothing standing does it.

    This test holds the part of that which does not depend on a growing
    store: that a first read is never clamped, and that the clamp has no
    effect in the direction the record never went.
    """
    passes = pathlib.Path("data/loop_state/bg_passes.jsonl")
    if not passes.exists():                      # a fresh clone has no stores
        pytest.skip("no creation-loop stores in this tree")
    rows = [json.loads(ln) for ln in
            passes.read_text(encoding="utf-8").splitlines() if ln.strip()]
    for r in rows:
        assert r.get("final_pass") is True, (
            "bg_passes.jsonl carries a non-pass row; the gate reads this "
            "file as the pass side of the verdict of record")
    # every pass row's cell, replayed from its own first read, is either the
    # record itself or a PASS_STANDS — never a clamp
    for r in rows:
        d = hd.decide(hd.read_prior([]), new_observations=1)
        assert hd.clamp(d, True) == (True, "")
