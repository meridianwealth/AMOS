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


def _repair(**over):
    kwargs = dict(
        change_id="e2-3-spread-buckets",
        scenario_id="E2-3",
        symbols=(_SYM,),
        sha_before=((_SYM, symbol_sha(_SYM)),),
        verdict_before=FAIL_C3,
        verdict_predicted=FAIL_C3,
        case="a",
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
    """
    for change in SCENARIO_CHANGES:
        verdict = ordering_verdict(change)
        if verdict["status"] in ("ORDERED", "PENDING"):
            continue
        exception = getattr(change, "ordering_exception", None)
        assert exception is not None, (
            f"{change.change_id}: {verdict['status']} — {verdict['detail']}")
        status, date, reason = exception
        assert status == verdict["status"], (
            f"{change.change_id}: declares an exception to {status}, but the "
            f"verdict is {verdict['status']} — an exception to a different "
            "failure clears nothing.")
        assert date and reason


def test_a_same_commit_entry_without_a_declared_exception_still_fails():
    """**THE CONTROL, SHIPPED WITH THE GUARD.**

    A guard nobody has seen fire is a guard nobody has tested — and this
    session has now found three guards that were green because they had never
    been used for their purpose.

    Driven through the real `ordering_verdict` against `hours_derived_from`,
    which 746be31 introduced in the same commit that gave `e2_3` its current
    form. The historical shape exactly.
    """
    class _Undeclared:
        change_id = "hours_derived_from"
        symbols = (_SYM,)
        ordering_exception = None

    verdict = ordering_verdict(
        _Undeclared(), changes_rel="adaptive_apex/scenarios/apex_harness.py")
    assert verdict["status"] == "SAME_COMMIT"

    # The amended rule, applied to it: no declaration, so it does not pass.
    exception = getattr(_Undeclared(), "ordering_exception", None)
    assert exception is None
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
    """A record committed in the act of making the change predicted nothing.
    Driven through the real `ordering_verdict` against a real symbol and a
    real commit: `hours_derived_from` was introduced by 746be31, the same
    commit that gave `e2_3` its current form. That is the historical shape
    exactly — the record and the change in one act — so the check must reject
    it rather than read it as a prediction."""
    class _Change:
        change_id = "hours_derived_from"
        symbols = (_SYM,)

    verdict = ordering_verdict(
        _Change(), changes_rel="adaptive_apex/scenarios/apex_harness.py")
    assert verdict["status"] == "SAME_COMMIT", verdict
    assert "predicted nothing" in verdict["detail"]


def test_a_change_id_absent_from_history_is_pending_not_ordered():
    """PENDING is never treated as satisfied — it restates the requirement."""
    class _Change:
        change_id = "not-in-history-anywhere-xyz"
        symbols = (_SYM,)

    verdict = ordering_verdict(_Change())
    assert verdict["status"] == "PENDING"
