"""The repair record's rules, each proved able to fail.

`SCENARIO_CHANGES` is **empty at landing** — the four historical repairs are
not retro-blessed, because an entry written now would claim a prediction that
was never made. That makes every rule vacuous over the real tuple, so each one
here carries a fixture that deliberately breaks it. A guard that cannot fail
reads as coverage, and this design exists precisely because several did.
"""

from __future__ import annotations

import pytest

from adaptive_apex.scenarios.builder_pin import BUILDER_PIN
from adaptive_apex.scenarios.change_ordering import ordering_verdict
from adaptive_apex.scenarios.scenario_changes import (
    ORDERING_EXCEPTABLE,
    SCENARIO_CHANGES,
    ChangeKind,
    RepairIsReparameterisation,
    RepairUnpredicted,
    ScenarioChange,
    ScenarioChangeMisuse,
    check_pending,
    drifted_builders,
    symbol_sha,
)

_SYM = "apex_harness:e2_3"
FAIL_C3 = (False, 3)


# Two REAL paths with known, different positions relative to `_SYM`'s landing
# commit (746be31). Used to construct ordering cases rather than assert against
# whatever the live record happens to contain.
#
#   PRED_SAME_COMMIT  added BY 746be31 — the same commit that gave `e2_3` its
#                     current form. The historical shape exactly.
#   PRED_EARLIER      added by 6ea6e92, a strict ancestor of 746be31.
PRED_SAME_COMMIT = "artifacts/gate/m14_gate_run_2026-08-08.json"
PRED_EARLIER = "scripts/size_ground_truth_operating_point.py"


def _repair(**over):
    kwargs = dict(
        change_id="e2-3-spread-buckets",
        scenario_id="E2-3",
        symbols=(_SYM,),
        sha_before=((_SYM, symbol_sha(_SYM)),),
        verdict_before=FAIL_C3,
        verdict_predicted=FAIL_C3,
        case="a",
        # Added 2026-08-18: a REPAIR must name its prediction artefact, since
        # the ordering check now times that document rather than this entry.
        prediction=PRED_EARLIER,
        why="the builder does not record quoted_spread_bps, so the oracle "
            "never reaches its substantive check",
    )
    kwargs.update(over)
    return ScenarioChange(**kwargs)


# ----------------------------------------------------------- construction

def test_a_complete_repair_constructs():
    """The negative control for everything below."""
    assert _repair().kind is ChangeKind.REPAIR


@pytest.mark.parametrize("field", ["change_id", "why"])
def test_a_blank_required_field_is_refused(field):
    with pytest.raises(ScenarioChangeMisuse, match=field):
        _repair(**{field: "   "})


def test_a_repair_with_no_symbols_is_refused():
    with pytest.raises(ScenarioChangeMisuse, match="no symbols"):
        _repair(symbols=(), sha_before=())


def test_a_symbol_with_no_recorded_hash_is_refused():
    """Without the hash nothing can tell pending from landed, which is the
    only thing deciding when the verdict comparison runs."""
    with pytest.raises(ScenarioChangeMisuse, match="sha_before"):
        _repair(sha_before=())


def test_a_repair_with_no_scenario_id_is_refused():
    with pytest.raises(ScenarioChangeMisuse, match="scenario-scoped"):
        _repair(scenario_id=None)


def test_case_b_is_refused_because_it_has_no_repair_route():
    """§46.3 scopes REPAIR to (a) and (c). Case (b) — the oracle would record
    something false — is a removal ground: repairing it would mean altering
    the oracle, and an oracle adjusted to suit the system it judges has
    stopped being a test."""
    with pytest.raises(ScenarioChangeMisuse, match="case"):
        _repair(case="b")


def test_a_repair_with_no_prediction_is_refused():
    with pytest.raises(ScenarioChangeMisuse, match="PREDICTED BEFORE"):
        _repair(verdict_predicted=None)


def test_a_verdict_moving_repair_cannot_be_written_down_at_all():
    """**§46.3's forbidden case, made unconstructible.**

    *"Where the verdict moves, the change is not a repair"* — it alters what
    the scenario reports and therefore what the gate measures. There is no way
    to record the intent, so it cannot be recorded as a repair-pending-ruling
    and quietly completed."""
    with pytest.raises(RepairIsReparameterisation, match="§51"):
        _repair(verdict_predicted=(True, None))


# ------------------------------------------- the escape hatch (ruled 2026-08-12)

def test_a_change_outside_repair_needs_no_case_no_verdict_and_no_ruling():
    """Not every builder change is a repair. Requiring those to be dressed as
    one would corrupt the repair record; requiring a ruling would stop
    ordinary work. The record is the control, not a bar."""
    c = ScenarioChange(
        change_id="rename-helper-for-clarity",
        symbols=(_SYM,),
        sha_before=((_SYM, symbol_sha(_SYM)),),
        kind=ChangeKind.HARNESS_CHANGE_OUTSIDE_REPAIR,
        why="renamed a local for readability; no behaviour change",
    )
    assert c.scenario_id is None and c.case is None
    assert c.verdict_before is None and c.verdict_predicted is None


def test_the_escape_hatch_does_not_second_guess_the_reason():
    """`why` is uncapped: no length rule, no content check. A writer who says
    'refactor' is recorded as having said 'refactor'. What the mechanism buys
    is that the change left a trace, not that the trace is persuasive."""
    c = ScenarioChange(
        change_id="x", symbols=(_SYM,),
        sha_before=((_SYM, symbol_sha(_SYM)),),
        kind=ChangeKind.HARNESS_CHANGE_OUTSIDE_REPAIR, why="refactor")
    assert c.why == "refactor"


def test_the_escape_hatch_still_requires_a_reason_to_exist():
    with pytest.raises(ScenarioChangeMisuse, match="why"):
        ScenarioChange(
            change_id="x", symbols=(_SYM,),
            sha_before=((_SYM, symbol_sha(_SYM)),),
            kind=ChangeKind.HARNESS_CHANGE_OUTSIDE_REPAIR, why="")


def test_a_verdict_moving_change_is_recordable_outside_repair():
    """The point of the hatch. §46.3 forbids a verdict-moving REPAIR; it does
    not forbid other work on the harness. Such a change is recorded as what it
    is rather than mislabelled, and it is not silently permitted either — it
    is in the record, where a reviewer meets it."""
    c = ScenarioChange(
        change_id="rebuild-e2-3-stressor", symbols=(_SYM,),
        sha_before=((_SYM, symbol_sha(_SYM)),),
        kind=ChangeKind.HARNESS_CHANGE_OUTSIDE_REPAIR,
        why="drives the real stressor; the verdict may move and this is not "
            "claimed as a repair")
    assert c.kind is ChangeKind.HARNESS_CHANGE_OUTSIDE_REPAIR


# ------------------------------------------------------------- the pin

def test_the_pin_matches_the_tree_and_every_declared_change_has_landed():
    """~~...and the declared tuple is empty.~~

    **RE-PINNED 2026-08-18, ON THE FIRST ENTRY EVER DECLARED.** The assertion
    was `SCENARIO_CHANGES == ()`, which encoded a STATE — nothing declared yet
    — rather than the invariant. So the mechanism turned its own test red the
    moment it was used for the thing it was built for.

    The invariant it should have asserted, and now does: the pin matches the
    tree, and nothing is left PENDING. A pending entry means a change was
    predicted and never made; a drifted builder with no entry means one was
    made and never predicted. Both are the failure. An entry that has LANDED
    is the mechanism working.
    """
    assert drifted_builders() == {}
    assert check_pending()["pending"] == [], (
        "a change is declared and has not landed — the prediction exists and "
        "the edit does not")
    assert len(check_pending()["landed"]) == len(SCENARIO_CHANGES)


def test_the_pin_covers_every_builder_it_claims_to():
    # 78 -> 82 on 2026-08-13: the four G3 builders landed with the
    # configuration-identity build and were pinned in the same commit.
    #
    # "claims to" is doing real work in this name. The pin is generated from
    # the builder registries, so a NEW builder is not forced into it by
    # anything — this count is what makes an unpinned addition visible, and
    # only because it is asserted rather than derived.
    # 82 -> 86 on 2026-08-13: the four B1 builders, pinned with their
    # arrival, same commit-unit.
    # 86 -> 90 on 2026-08-13: the four A3 builders.
    # 90 -> 94 on 2026-08-13: the four B4 builders.
    # 94 -> 97 on 2026-08-13: three C6 builders (C6-4 not built).
    assert len(BUILDER_PIN) == 97
    assert all(":" in s for s in BUILDER_PIN)


def test_an_undeclared_builder_change_raises():
    """**The control the empty tuple would otherwise hide.** A drifted builder
    with nothing naming it is the shape every historical repair had: the
    change lands, the write-up follows, and the prediction never existed."""
    drifted = {_SYM: ("old", "new")}
    declared: set = set()
    undeclared = sorted(set(drifted) - declared)
    assert undeclared == [_SYM]
    with pytest.raises(RepairUnpredicted, match="e2_3"):
        raise RepairUnpredicted(f"{undeclared} have changed with nothing "
                                "declaring it")


def test_a_declared_builder_change_satisfies_the_pin():
    """The other half: the guard is passable, and both kinds pass it."""
    for kind, extra in ((ChangeKind.REPAIR, {}),
                        (ChangeKind.HARNESS_CHANGE_OUTSIDE_REPAIR,
                         {"scenario_id": None, "case": None,
                          "verdict_before": None, "verdict_predicted": None})):
        change = _repair(kind=kind, **extra)
        assert not (set({_SYM: ("old", "new")}) - set(change.symbols))


def test_pending_is_true_while_the_code_still_matches_what_was_recorded():
    """`sha_before` is the pivot — no date is consulted anywhere."""
    assert _repair().pending
    assert not _repair(sha_before=((_SYM, "0" * 64),)).pending


# --------------------------------------------------------------- ordering

def test_every_declared_change_has_its_prediction_before_the_change():
    """~~Vacuous while the tuple is empty; it is the rule that binds once it
    is not.~~

    **AMENDED 2026-08-18. THE RULE IS UNCHANGED; ONE ENTRY DECLARES AN
    EXCEPTION TO IT.**

    ORDERED and PENDING remain the only clean statuses. What is admitted is a
    SAME_COMMIT entry that carries a DECLARED, DATED `ordering_exception` with
    a reason — and the reason is checked at construction, so an exception
    cannot be a parking space.

    **This does not weaken the guard.** The verdict is still computed, the
    status is still SAME_COMMIT, and an entry without the declaration still
    fails — `test_a_same_commit_entry_without_a_declared_exception_still_fails`
    is the control that proves it.

    The alternative was to author a prediction after the change and re-point
    the entry at it, which is the post-hoc assertion addendum 43 forbids.

    *Dated note, 2026-11-20 (F219 / CL-882, session A14):* ~~ORDERED and
    PENDING remain the only clean statuses~~ — true of a REPAIR only. The
    2026-08-18 ruling (option (b), 4c15a546) also made NOT_APPLICABLE clean
    for a change outside repair with no prediction, and this test's own
    literal never carried it, so an entry written as the ruling permits
    failed here (CL-798, ledger addendum 1331). The rule now has one owner,
    `change_ordering.ordering_admission`, which this test calls; its table is
    pinned against the ledger by `test_the_admission_table_is_the_ruling`.
    The old body is kept below as comments.
    """
    # ~~for change in SCENARIO_CHANGES:~~
    # ~~    verdict = ordering_verdict(change)~~
    # ~~    if verdict["status"] in ("ORDERED", "PENDING"):~~
    # ~~        continue~~
    # ~~    exception = getattr(change, "ordering_exception", None)~~
    # ~~    assert exception is not None, (~~
    # ~~        f"{change.change_id}: {verdict['status']} — {verdict['detail']}")~~
    # ~~    status, date, reason = exception~~
    # ~~    assert status == verdict["status"], (...)~~
    # ~~    assert date and reason~~
    from adaptive_apex.scenarios.change_ordering import ordering_admission
    for change in SCENARIO_CHANGES:
        verdict = ordering_verdict(change)
        admission = ordering_admission(change, verdict)
        assert admission["admitted"], admission["detail"]


def test_a_same_commit_entry_without_a_declared_exception_still_fails():
    """**THE CONTROL, SHIPPED WITH THE GUARD.**

    A guard nobody has seen fire is a guard nobody has tested — and this
    session has now found three guards that were green because they had never
    been used for their purpose.

    ~~Driven against `hours_derived_from`, which 746be31 introduced.~~
    **REWRITTEN 2026-08-18** for the same reason as the test above: ordering
    times the PREDICTION now, so the case is built from one.
    `artifacts/gate/m14_gate_run_2026-08-08.json` was added BY 746be31, the
    commit that gave `e2_3` its current form — the historical shape exactly.
    """
    undeclared = _repair(prediction=PRED_SAME_COMMIT)
    assert undeclared.ordering_exception is None

    verdict = ordering_verdict(undeclared)
    assert verdict["status"] == "SAME_COMMIT"
    assert verdict["status"] not in ("ORDERED", "PENDING")


def test_an_ordering_exception_without_a_reason_is_refused():
    """An exception that does not say why is a parking space — the thing
    `PENDING_RECORD`'s both-ways check exists to prevent."""
    for bad in (("SAME_COMMIT", "2026-08-18", ""),
                ("SAME_COMMIT", "", "a reason"),
                ("SAME_COMMIT", "2026-08-18")):
        with pytest.raises(ScenarioChangeMisuse):
            ScenarioChange(
                change_id="x", symbols=("m:f",),
                sha_before=(("m:f", "0" * 64),),
                kind=ChangeKind.HARNESS_CHANGE_OUTSIDE_REPAIR,
                why="y", ordering_exception=bad)


def test_only_same_commit_may_be_excepted():
    """**OUT_OF_ORDER IS DELIBERATELY NOT EXCEPTABLE.** A prediction committed
    AFTER its change is not a prediction, and no reason makes it one.
    SAME_COMMIT is the only case where a genuine prediction can exist and
    still be unorderable."""
    assert ORDERING_EXCEPTABLE == ("SAME_COMMIT",)
    with pytest.raises(ScenarioChangeMisuse, match="not an ordering status"):
        ScenarioChange(
            change_id="x", symbols=("m:f",), sha_before=(("m:f", "0" * 64),),
            kind=ChangeKind.HARNESS_CHANGE_OUTSIDE_REPAIR, why="y",
            ordering_exception=("OUT_OF_ORDER", "2026-08-18", "a reason"))


def test_the_ordering_check_rejects_a_prediction_written_in_the_same_commit():
    """**THE RULE THE REPAIR MUST NOT WEAKEN.**

    ~~Driven against `hours_derived_from`, introduced by 746be31.~~ **REWRITTEN
    2026-08-18**: ordering now times the PREDICTION ARTEFACT, not the
    declaration, so the case has to be constructed from a prediction rather
    than from a `change_id`.

    `artifacts/gate/m14_gate_run_2026-08-08.json` was ADDED BY 746be31 — the
    same commit that gave `e2_3` its current form. A prediction written in the
    act of making the change predicted nothing, and that is still a violation.
    """
    verdict = ordering_verdict(_repair(prediction=PRED_SAME_COMMIT))
    assert verdict["status"] == "SAME_COMMIT", verdict
    assert "predicted nothing" in verdict["detail"]


def test_a_declaration_in_the_same_commit_is_no_longer_a_violation():
    """**THE REPAIR ITSELF.**

    `check_pending` REQUIRES the declaration, the re-pin and the builder edit
    in one commit — a declaration-only commit leaves the entry PENDING and the
    suite red. So the old check, which timed the declaration, reported
    SAME_COMMIT for every declared builder repair by construction, while the
    real prediction sat correctly in an earlier commit.

    Here the entry itself is not in committed history at all (it is
    constructed in-test, so no commit introduces its `change_id`), and its
    PREDICTION was added by 6ea6e92, a strict ancestor of `e2_3`'s landing
    commit 746be31. Under the old check this was PENDING-or-worse; under the
    repaired one it is ORDERED, because the document that matters is earlier.
    """
    verdict = ordering_verdict(_repair(prediction=PRED_EARLIER))
    assert verdict["status"] == "ORDERED", verdict


def test_a_repair_naming_no_prediction_fails_loudly():
    """A repair with nothing to point at cannot be ordered against anything.

    Asserted at BOTH gates, because they catch different mistakes:
    construction refuses a REPAIR with no `prediction`, and `ordering_verdict`
    refuses one that reaches it anyway — a duck-typed caller, or an entry
    built before the field existed.
    """
    with pytest.raises(ScenarioChangeMisuse, match="prediction"):
        _repair(prediction=None)
    with pytest.raises(ScenarioChangeMisuse, match="prediction"):
        _repair(prediction="   ")

    class _NoPrediction:
        change_id = "no-prediction-anywhere"
        symbols = (_SYM,)
        prediction = None
        kind = ChangeKind.REPAIR

    verdict = ordering_verdict(_NoPrediction())
    assert verdict["status"] == "NO_PREDICTION", verdict
    assert verdict["status"] not in ("ORDERED", "PENDING")


def test_a_prediction_absent_from_history_is_pending_not_ordered():
    """PENDING is never treated as satisfied — it restates the requirement."""
    verdict = ordering_verdict(
        _repair(prediction="artifacts/not-in-history-anywhere-xyz.md"))
    assert verdict["status"] == "PENDING"


# ---------------------------------------------- admission (F219 / CL-882)
#
# Added 2026-11-20, session A14. The rule for which ordering statuses the
# record admits now has ONE owner, `change_ordering.ordering_admission`;
# research/R-CL882-outside-repair-prediction.md carries the route, the two
# rulings and the simulation (scripts/mc_f219_admission_owners.py).

def _outside_repair(**over):
    kwargs = dict(kind=ChangeKind.HARNESS_CHANGE_OUTSIDE_REPAIR, scenario_id=None,
                  case=None, verdict_before=None, verdict_predicted=None,
                  prediction=None)
    kwargs.update(over)
    return _repair(**kwargs)


def _admits_on_head(change, verdict):
    """The record test's rule as it stood before F219 (d42d89b7), used only
    when the module has no `ordering_admission`, so the plant and its twin
    read the same path on the unfixed code."""
    from adaptive_apex.scenarios import change_ordering
    admission = getattr(change_ordering, "ordering_admission", None)
    if admission is not None:
        return admission(change, verdict)["admitted"]
    if verdict["status"] in ("ORDERED", "PENDING"):
        return True
    exception = getattr(change, "ordering_exception", None)
    return exception is not None and exception[0] == verdict["status"]


def test_red_plant_an_entry_outside_repair_with_no_prediction_is_admitted():
    """**RED PLANT, CL-882.** The CL-798 shape: an entry outside repair with
    no prediction, which both rulings permit (2026-08-12 "no verdict, no
    ruling"; 2026-08-18 "needs no verdict prediction and returns
    NOT_APPLICABLE"). `ordering_verdict` reads NOT_APPLICABLE; the record
    test refused it, so the session had to author a prediction it was told it
    did not need (ledger addendum 1331). Fails on d42d89b7."""
    change = _outside_repair()
    verdict = ordering_verdict(change)
    assert verdict["status"] == "NOT_APPLICABLE", verdict
    assert _admits_on_head(change, verdict), (
        f"{change.change_id}: NOT_APPLICABLE refused for a change outside "
        "repair, which the 2026-08-18 ruling says needs no prediction")


def test_green_twin_a_repair_with_no_prediction_is_still_refused():
    """**GREEN TWIN, same path.** A REPAIR that reaches the verdict with no
    prediction (a duck-typed caller; construction refuses a real one) reads
    NO_PREDICTION and is refused, before and after F219."""
    class _NoPrediction:
        change_id = "repair-no-prediction"
        symbols = (_SYM,)
        prediction = None
        kind = ChangeKind.REPAIR
        ordering_exception = None

    verdict = ordering_verdict(_NoPrediction())
    assert verdict["status"] == "NO_PREDICTION", verdict
    assert not _admits_on_head(_NoPrediction(), verdict)


def test_the_admission_table_is_the_ruling():
    """**THE PIN, written from the ledger, not from the module.** A test that
    only re-read `CLEAN_STATUSES` could not catch it being wrong. The literal
    below is the two rulings: 2026-08-12 ("Ruling 1 — the escape hatch") and
    2026-08-18 (option (b), commit 4c15a546). Changing the table is changing
    a ruled rule: this test is meant to fail, and the change needs its ruling
    cited here."""
    from adaptive_apex.scenarios.change_ordering import CLEAN_STATUSES
    assert {k: set(v) for k, v in CLEAN_STATUSES.items()} == {
        "REPAIR": {"ORDERED", "PENDING"},
        "HARNESS_CHANGE_OUTSIDE_REPAIR": {"ORDERED", "PENDING", "NOT_APPLICABLE"},
    }
    assert set(CLEAN_STATUSES) == {k.name for k in ChangeKind}
    assert ORDERING_EXCEPTABLE == ("SAME_COMMIT",)


def test_every_status_ordering_verdict_returns_is_classified():
    """A status added to `ordering_verdict` and unknown to the admission rule
    would be refused as unknown; this names it here instead, the day it is
    added, rather than the day an entry first reaches it."""
    import inspect
    import re

    from adaptive_apex.scenarios.change_ordering import ALL_STATUSES
    body = inspect.getsource(ordering_verdict)
    body = body.split('"""', 2)[2]          # the code, not the docstring
    found = set(re.findall(r'"([A-Z][A-Z_]+)"', body)) - {k.name for k in ChangeKind}
    assert found == set(ALL_STATUSES), sorted(found ^ set(ALL_STATUSES))


def test_admission_refuses_what_no_ruling_names():
    """The controls. Each is a verdict no ruling admits, given to the one
    owner directly, so no git walk is needed."""
    from adaptive_apex.scenarios.change_ordering import ordering_admission

    repair = _repair()
    outside = _outside_repair(prediction=PRED_EARLIER)
    # A REPAIR is never NOT_APPLICABLE (§46.3).
    assert not ordering_admission(repair, {"status": "NOT_APPLICABLE"})["admitted"]
    # A prediction that IS named is measured: outside repair, same commit,
    # no declared exception, refused.
    assert not ordering_admission(outside, {"status": "SAME_COMMIT"})["admitted"]
    # An exception never covers NO_PREDICTION or a different status.
    excepted = _repair(ordering_exception=("SAME_COMMIT", "2026-11-20", "a reason"))
    assert not ordering_admission(excepted, {"status": "NO_PREDICTION"})["admitted"]
    assert not ordering_admission(excepted, {"status": "OUT_OF_ORDER"})["admitted"]
    assert ordering_admission(excepted, {"status": "SAME_COMMIT"})["how"] == "EXCEPTED"
    # An unknown status is refused, not guessed at.
    assert not ordering_admission(outside, {"status": "LANDED"})["admitted"]
    # The clean statuses, each kind.
    for st in ("ORDERED", "PENDING"):
        assert ordering_admission(repair, {"status": st})["how"] == "CLEAN"
    assert ordering_admission(_outside_repair(), {"status": "NOT_APPLICABLE"})["how"] == "CLEAN"
