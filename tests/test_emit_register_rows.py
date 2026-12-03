"""The emitter proposes; it never numbers, never closes, never writes.

Every case has a test proving it emits and one proving it does not emit when
it should not. Suppression gets its own fixture because #54 already covers
four of the six demoted scenarios, and an emitter without it would re-raise
them on its first run.
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.runtime.parameter_store import (
    CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER as CROSS_ASSET,
)
from adaptive_apex.runtime.spread_monitor import (
    ORDER_BOOK_UNBLOCKER as ORDER_BOOK,
)
from adaptive_apex.runtime.universe_applicability import (
    not_applicable_at_current_scope,
)
from adaptive_apex.scenarios.apex_harness_m11 import classify, scenario_ids
from adaptive_apex.scenarios.decline_evidence import DeclineEvidence, Route

REGISTER_GATED = frozenset(not_applicable_at_current_scope())
from scripts.emit_register_rows import (
    OWNER_BY_ROUTE,
    OwnerOverrideRefused,
    PROPOSED_STATUS,
    already_raised,
    build_candidates,
    evidence_key,
    load_artifact,
    register_rows,
    render,
    _row,
)

_ARTIFACT = {"run_date": "2026-08-08", "scenarios": [], "declines": {}}

#: A one-member Milestone 8 register, PLANTED (2026-12-03, CL-794). The live
#: register has been empty since R-CL794-1 dropped G4-3's NOT_APPLICABLE
#: label, so case 3's grouping can only be exercised on a plant. G4-3 is used
#: because it is a real BLOCKED decline, which is what case 3 selects from.
PLANTED_REGISTER = ("G4-3",)


def _plant_register(monkeypatch):
    import adaptive_apex.runtime.universe_applicability as ua
    monkeypatch.setattr(ua, "not_applicable_at_current_scope",
                        lambda: PLANTED_REGISTER)


def _fixture_rows():
    """Two real-shaped register rows, one of them #54."""
    return [
        ("52", "| 52  | **A1-3 passed without either branch firing.** | ... |"),
        ("54", "| 54  | **Four scenarios are unscoreable: J1-1, A5-3, B3-1, "
               "G2-4 — their oracles discriminate only on an order.** | ... |"),
    ]


# ------------------------------------------------------------ the row shape

def test_a_row_has_the_registers_five_columns():
    row = _row(Route.ARCH_GAP_RAISED, ["C4-1"], None, "why")
    rendered = render(row)
    assert rendered.startswith("| —   |"), "the emitter must never number a row"
    assert rendered.count("|") == 6, f"five columns expected: {rendered}"


def test_the_status_is_only_ever_proposed_open():
    """The register's vocabulary also has CLOSED, Resolved, WITHDRAWN and
    DEFERRED. A script may propose the first and none of the others."""
    row = _row(Route.SCENARIO_DEFECT, ["A1-3"], None, "why")
    assert row["status"] == PROPOSED_STATUS
    assert "CLOSED" not in row["status"] and "WITHDRAWN" not in row["status"]


def test_owner_is_derived_from_the_route_and_not_chosen():
    assert OWNER_BY_ROUTE[Route.ARCH_GAP_RAISED] == "Architecture"
    assert OWNER_BY_ROUTE[Route.OUT_OF_SCOPE_REGISTER] == "Architecture"
    assert "do not rebuild on the same reading" in \
        OWNER_BY_ROUTE[Route.R3_MECHANISM_ABSENT], (
            "case 4 quotes R3's own instruction rather than paraphrasing it")


def test_the_row_carries_the_evidence_a_reviewer_needs():
    ev = DeclineEvidence(
        route=Route.ARCH_GAP_RAISED, raised_ref="#59",
        record_field="regime_uncertainty_reason",
        sections_searched=(("21", "defines the closed set"),))
    row = _row(Route.ARCH_GAP_RAISED, ["C4-4"], ev, "no closed set produced")
    assert "regime_uncertainty_reason" in row["body"]
    assert "§21" in row["body"]


# ------------------------------------------------------------ key stability

def test_the_key_is_stable_across_runs_with_unchanged_evidence():
    a = _row(Route.ARCH_GAP_RAISED, ["C4-1"], None, "same body")
    b = _row(Route.ARCH_GAP_RAISED, ["C4-1"], None, "same body")
    assert a["key"] == b["key"], "re-running must not propose the row again"


def test_the_key_changes_when_the_evidence_changes():
    a = evidence_key("ARCH_GAP_RAISED", ["C4-1"], "body one")
    b = evidence_key("ARCH_GAP_RAISED", ["C4-1"], "body two")
    assert a != b


# ------------------------------------------------------------- suppression

def test_a_scenario_already_in_the_register_is_suppressed():
    """#54's four. Without this the first run re-raises all of them."""
    assert already_raised(["J1-1"], _fixture_rows()) == "54"
    assert already_raised(["A1-3"], _fixture_rows()) == "52"


def test_a_scenario_not_in_the_register_is_not_suppressed():
    """The negative control — a suppressor that matched everything would pass
    the test above and silence the whole emitter."""
    assert already_raised(["Z9-9"], _fixture_rows()) == ""


def test_suppressed_candidates_are_reported_rather_than_dropped(tmp_path):
    """A suppressed candidate is still counted and named. Dropping it would
    make the silent count wrong in the direction that reads as coverage."""
    result = build_candidates(_ARTIFACT, _ARTIFACT, _fixture_rows())
    assert "suppressed" in result and "silent" in result
    total = len(result["candidates"]) + len(result["suppressed"])
    assert total >= 1


# ------------------------------------------------------------------ cases

def test_the_open_row_54_suppresses_its_four_and_the_closed_47_suppresses_none():
    """**Why suppression is part of step 9, and why only OPEN rows suppress.**

    ~~#54 is open and covers J1-1, A5-3, B3-1 and G2-4 — four of the six
    demoted. An emitter without suppression re-raises all four on its first
    run against a register that already has them.~~

    *Dated note, 2026-12-03 (CL-794, R-CL794-1, F203; RATIFIED by Hussain as recommended, ledger addendum 1542 item 3):* J1-1, A5-3, B3-1 and G2-4 (and A1-3) are re-routed SCENARIO_DEFECT
    -> BLOCKED on their own unblockers, so they are no longer raisable as
    defects at all and cannot show suppression. The claim this test makes is
    unchanged and is now shown on two scenarios still raisable as defects:
    an OPEN row covering C4-1 and C4-2 suppresses them. Kept under its old
    name so the collected count does not move.

    #47 is CLOSED 2026-08-06 and mentions A1-2 and A1-3 as context, 3,800
    characters into its body. It must NOT suppress them: a closed row covering
    scenarios that still decline is the finding, not a reason to stay quiet.
    A1-2 is still a §46.3(c) defect, so it still carries that half."""
    rows = [
        ("47", "| 47 | Apex has no staleness control: A1-2, A1-3 | Arch | x "
               "| ☑ **CLOSED 2026-08-06** |"),
        ("54", "| 54 | C4-1, C4-2 retired under R-CER-1 | Eng | x | ☐ Open |"),
    ]
    result = build_candidates(_ARTIFACT, _ARTIFACT, rows)

    suppressed = {sid: c["suppressed_by"]
                  for c in result["suppressed"] for sid in c["scenario_ids"]}
    assert suppressed == {"C4-1": "54", "C4-2": "54"}

    raised = {sid for c in result["candidates"] for sid in c["scenario_ids"]}
    assert "A1-2" in raised, (
        "a CLOSED row silenced a scenario that still declines")
    # The re-routed five are BLOCKED on engineering work, which this emitter
    # does not examine (its own 2026-08-20 note: that question is the
    # operator's). Recorded so the move is visible here, not inferred.
    assert not raised & {"A1-3", "A5-3", "B3-1", "J1-1", "G2-4"}


def test_a_closed_row_never_suppresses():
    rows = [("47", "| 47 | mentions J1-1 | Arch | x | ☑ **CLOSED 2026-08-06** |")]
    assert already_raised(["J1-1"], rows) == ""


def test_an_open_row_does_suppress():
    """The negative control for the rule above — otherwise a matcher that
    suppressed nothing at all would pass it."""
    rows = [("54", "| 54 | mentions J1-1 | Eng | x | ☐ Open |")]
    assert already_raised(["J1-1"], rows) == "54"


def test_without_suppression_the_same_six_would_all_be_raised():
    """The negative control. If this ever returns fewer than six, the test
    above stops proving anything — it would be passing because nothing was
    raisable, not because suppression worked.

    **6 -> 10 on 2026-08-21.** C1-4, C4-1, C4-2 and C4-3 were routed
    SCENARIO_DEFECT that day, recording a retirement R-CER-1 had ruled on
    2026-08-13 and which the harness had never carried — it lived only in a
    test docstring, and for C1-4 alone, understating the ruling by three.

    **The claim this control makes is a FLOOR, not a count**, and it is
    re-expressed as one so that recording an existing ruling never again
    reddens a test that does not care about the number. A rise is fine and
    expected as more retirements are recorded; a FALL is what would hollow
    out the suppression test above.

    *Dated note, 2026-12-03 (CL-794, R-CL794-1, F203; RATIFIED by Hussain as recommended, ledger addendum 1542 item 3):* ~~`len(defects) >= 6`~~ — 10 -> 5 by a RULED re-route, not a
    hollowing: the five order-only scenarios left SCENARIO_DEFECT for BLOCKED.
    The floor is re-expressed as what the suppression test above actually
    needs: every scenario it names is raisable with no suppression, so its
    suppression cannot be passing on an empty set.
    """
    result = build_candidates(_ARTIFACT, _ARTIFACT, [])
    defects = [c for c in result["candidates"]
               if c["route"] == Route.SCENARIO_DEFECT.value]
    raisable = {sid for c in defects for sid in c["scenario_ids"]}
    assert {"A1-2", "C4-1", "C4-2"} <= raisable, (
        f"only {sorted(raisable)} are raisable as defects; the suppression "
        "test above would now pass because nothing was raisable rather than "
        "because suppression worked.")
    assert not result["suppressed"]


def test_a_scenario_that_now_scores_is_not_raised_at_all():
    """The cycle completed, so there is nothing to raise — it clears silently
    and is counted in the silent total rather than dropped.

    *Dated note, 2026-12-03 (CL-794, R-CL794-1, F203; RATIFIED by Hussain as recommended, ledger addendum 1542 item 3):* ~~J1-1~~ -> A1-2: J1-1 is BLOCKED now, not a defect, so the
    defect path this test exercises no longer reaches it. A1-2 is still a
    §46.3(c) defect and takes the same path."""
    scored = {"run_date": "2026-08-08",
              "scenarios": [{"scenario_id": "A1-2", "verdict": "PASS"}],
              "declines": {}}
    result = build_candidates(_ARTIFACT, scored, [])
    raised = {sid for c in result["candidates"] for sid in c["scenario_ids"]}
    assert "A1-2" not in raised
    assert any("A1-2" in s for s in result["silent"])


def test_case_3_emits_the_m8_register_as_one_grouped_row(monkeypatch):
    """#54's precedent: several scenario ids in a single row.

    **RE-ROUTED 2026-08-18 (R-COV-13).** ~~`route == OUT_OF_SCOPE_REGISTER`~~ —
    the ten are now `BLOCKED` under §46.3. The row is unchanged in shape; what
    moved is the disposition it carries.

    **AND THE OWNER IS ASSERTED AGAINST THE DERIVATION, NOT WITH IT.**
    `OWNER_BY_ROUTE[BLOCKED]` is Engineering. This row must say Architecture
    anyway (ruling 3), so the assertion below is only meaningful because it
    disagrees with what the route derives — which is the whole point of the
    override and the reason it is spelled out here rather than inherited.
    """
    # *Dated note, 2026-12-03 (CL-794, R-CL794-1, ledger addendum 1542 item
    # 3):* G4-3, the register's last member, lost its NOT_APPLICABLE label,
    # so the live register is EMPTY and case 3 rightly emits no row (asserted
    # first). The grouping and owner claims are then shown on a PLANTED
    # one-member register, G4-3 itself, which is BLOCKED as case 3 requires.
    # Planted through `monkeypatch`, because case 3 consults the register
    # rather than copying it, so the plant is the honest way in.
    import adaptive_apex.runtime.universe_applicability as _ua
    assert not _ua.not_applicable_at_current_scope()
    assert not [c for c in build_candidates(_ARTIFACT, _ARTIFACT, [])["candidates"]
                if c["route"] == Route.BLOCKED.value and c["unblocked_by"] is None
                and c["owner"] == "Architecture"], (
        "an empty register still emitted a grouped row")
    _plant_register(monkeypatch)
    from adaptive_apex.runtime.universe_applicability import (
        not_applicable_at_current_scope)

    result = build_candidates(_ARTIFACT, _ARTIFACT, [])
    # **SELECTOR TIGHTENED 2026-08-20, ASSERTION UNCHANGED.** ~~`if c["route"]
    # == Route.BLOCKED.value`~~ was unambiguous while this was the only BLOCKED
    # row. It no longer is: case 5 raises the data-source-blocked scenarios
    # individually, also under BLOCKED. The claim being made — the M8 TEN are
    # ONE grouped row — is untouched; what changed is that identifying that row
    # now has to say which row it means. Selected by the register that owns the
    # set, consulted rather than copied, exactly as case 3 itself selects.
    register_gated = set(not_applicable_at_current_scope())
    m8 = [c for c in result["candidates"]
          if c["route"] == Route.BLOCKED.value
          and set(c["scenario_ids"]) == register_gated]
    assert len(m8) == 1, "the register-gated set must be one row, not many"
    # ~~10~~ **2 from 2026-08-20.** Eight were scored on
    # `runtime/universe_state.py` and left the set. The GROUPING claim this
    # test makes is unaffected by the size — one row for whatever the
    # register declines — which is why the selector was already written to
    # consult `not_applicable_at_current_scope()` rather than a literal list.
    # That tightening was made the same morning for an unrelated reason and
    # is what let the set shrink by eight without this test needing to be
    # told which eight.
    # ~~2~~ -> 1. 2026-08-21: B2-2 left this register when `runtime/liquidity_profile.py` supplied the per-name liquid/thin split its entry named as missing. G4-3 alone remains, blocked on #54. R-COV-16 exempts a FALL from the trigger, not from the record.
    assert len(m8[0]["scenario_ids"]) == 1
    assert m8[0]["owner"] == "Architecture"
    assert m8[0]["owner"] != OWNER_BY_ROUTE[Route.BLOCKED], (
        "the override no longer disagrees with the derivation — either "
        "OWNER_BY_ROUTE changed or the override was dropped, and ruling 3's "
        "point (Engineering cannot trade a second instrument) has been lost")


def test_case_3_does_not_sweep_in_the_engineering_blocked_scenarios(monkeypatch):
    """**THE SELECTOR MOVED FROM ROUTE TO REGISTER MEMBERSHIP, AND THIS IS WHY.**

    Before R-COV-13 the ten WERE the whole of `OUT_OF_SCOPE_REGISTER`, so the
    route was a safe selector. They now share `BLOCKED` with declines that are
    genuinely engineering-blocked — an order path, a producer, a constructor
    wiring. Selecting on the route alone would group those into the Milestone 8
    row and hand them an owner who is not waiting on them.
    """
    # *Dated note, 2026-12-03 (CL-794, R-CL794-1):* the live register is
    # empty since G4-3 lost its label; the control runs on a planted
    # one-member register (see `_plant_register`).
    _plant_register(monkeypatch)
    from adaptive_apex.runtime.universe_applicability import (
        not_applicable_at_current_scope)
    from adaptive_apex.scenarios.apex_harness_m11 import classify, scenario_ids

    blocked = {s for s in scenario_ids()
               if getattr(classify(s).evidence, "route", None) is Route.BLOCKED}
    register_gated = set(not_applicable_at_current_scope())
    engineering_blocked = blocked - register_gated
    assert engineering_blocked, (
        "no engineering-blocked scenario remains, so this control proves "
        "nothing — it needs at least one BLOCKED decline outside the register")

    result = build_candidates(_ARTIFACT, _ARTIFACT, [])
    # ~~`if c["route"] == Route.BLOCKED.value][0]`~~ 2026-12-03: that took the
    # FIRST BLOCKED row, which is a data-source row when the register row is
    # absent; the M8 row is the one carrying the register's members.
    m8 = [c for c in result["candidates"]
          if c["route"] == Route.BLOCKED.value
          and set(c["scenario_ids"]) == set(not_applicable_at_current_scope())][0]
    assert not set(m8["scenario_ids"]) & engineering_blocked, (
        f"case 3 swept in {sorted(set(m8['scenario_ids']) & engineering_blocked)}"
        " — these are blocked on work engineering can actually do")


def test_a_redundant_owner_override_is_refused():
    """An override that agrees with the derivation records a disagreement that
    does not exist, and would go stale invisibly if `OWNER_BY_ROUTE` ever moved
    to agree with it. Same rule as the harness's declared field overrides."""
    with pytest.raises(OwnerOverrideRefused):
        _row(Route.BLOCKED, ["B2-1"], None, "why", owner="Engineering")

    # And the override still works where it genuinely disagrees.
    assert _row(Route.BLOCKED, ["B2-1"], None, "why",
                owner="Architecture")["owner"] == "Architecture"


def test_silence_means_nothing_to_raise_and_an_unblocker_means_a_row():
    """**RE-PINNED AS AN INVARIANT 2026-08-20, ruled by Hussain.**

    ~~`test_case_4_does_not_fire_while_the_mechanism_is_still_absent`: "C3's
    four scenarios name a symbol that does not resolve... They appear in the
    silent count" — `assert len(result["silent"]) == 4`.~~

    **THAT LITERAL WAS NOT STALE — IT CAUGHT A REAL CHANGE, AND WAS LEFT RED ON
    PURPOSE FOR A TURN.** When C3-2/3/4 moved to BLOCKED on 2026-08-19 they left
    case 4's `R3_MECHANISM_ABSENT` walk, and the count fell 4 → 1. The question
    it raised — should three BLOCKED scenarios be raised as register rows? — was
    a question, not a pin, and it was ruled separately. It is answered now, so
    the check is re-pinned to the RULE rather than to the number.

    **THE INVARIANT.** A declined scenario the mechanism examines is *silent*
    when there is nothing to raise, and *raised* when it carries an unblocking
    condition. Stated that way, a future reclassification moves it without a
    hand edit — which the `== 4` could not do.

    **R3's position, stated rather than assumed.** This check moves in the act
    that changes what it measures. That is normally forbidden. It is permitted
    here because the change to what it measures is the RULED SUBJECT of the
    act, not an accommodation of a build: the operator ruled that the three are
    raised, and a check asserting they are silent would then be asserting
    something the ruling made false.
    """
    result = build_candidates(_ARTIFACT, _ARTIFACT, [])
    raised = {sid for c in result["candidates"] for sid in c["scenario_ids"]}
    silent = {entry.split(":")[0] for entry in result["silent"]}

    assert not raised & silent, "a scenario cannot be both raised and silent"

    # Nothing R3_MECHANISM_ABSENT is raised, because no such build has landed —
    # the half of the original assertion that was always true and stays true.
    assert not [c for c in result["candidates"]
                if c["route"] == Route.R3_MECHANISM_ABSENT.value]

    # THE RULE, in both directions.
    for sid in silent:
        assert classify(sid).evidence.unblocked_by is None, (
            f"{sid} is silent while carrying an unblocking condition — it has "
            "something to raise and the mechanism is not raising it")
    for sid in raised - {s for c in result["candidates"]
                         for s in c["scenario_ids"] if len(c["scenario_ids"]) > 1}:
        evidence = classify(sid).evidence
        if evidence.route is Route.BLOCKED:
            assert evidence.unblocked_by, (
                f"{sid} is raised as BLOCKED with no unblocking condition — "
                "the row states no way to retire it")


def test_c3_1_is_still_silent_and_still_names_its_absent_symbol():
    """~~**THE DISCRIMINATING CASE.** The act raises three of four. A change
    that raised everything would satisfy every assertion above and would be
    wrong.~~

    **NOW FOUR OF FOUR, AND THIS TEST PREDICTED ITS OWN CHANGE.** Its final
    assertion carried the message *"C3-1 now carries an unblocker, so the
    invariant above requires it to be raised — a finding, not a test to
    update."* On 2026-08-21 `runtime/liquidity_regime.py` was built, C3-1
    moved to BLOCKED with an unblocker, and the tripwire fired exactly as
    written. **The instruction it left was followed rather than overridden:**
    the invariant is that a scenario carrying an unblocker is RAISED, and
    C3-1 now satisfies it.

    **BUT NOT RAISED — AND THAT IS A SECOND FINDING, MEASURED HERE RATHER
    THAN ASSUMED.** An invariant of "raised if and only if it carries an
    unblocker" was written first and FAILED: this emitter raises BLOCKED rows
    only where the unblocker is one of the two DATA-SOURCE anchors, held by
    identity. That selector is deliberate — case 5's own comment refuses
    "routing on BLOCKED alone" because it would sweep in declines blocked on
    engineering work. C3-1 is now blocked on #54, which is engineering.

    **So C3-1 moved OUT of `silent` and did not arrive in `raised`.** It
    joined the group this module already documents: *"45 of the 62 declined
    scenarios carrying evidence are neither raised nor silent."* That group
    grew by one on 2026-08-21, and the growth is asserted below rather than
    left to be rediscovered — an invisible scenario is worse than either a
    raised or a silent one, which is case 5's own finding.
    """
    result = build_candidates(_ARTIFACT, _ARTIFACT, [])
    silent = {entry.split(":")[0] for entry in result["silent"]}
    raised = {sid for c in result["candidates"] for sid in c["scenario_ids"]}

    # ~~The three blocked on DATA are raised.~~ **ONE, from 2026-08-21.**
    # C3-2 and C3-4 were SCORED under R-COV-18 when their order-book condition
    # was met, so they raise nothing: the register carries open questions, and
    # an answered one emitted as a row would ask the architecture to rule on
    # something already settled.
    assert "C3-3" in raised, "C3-3 is blocked on data and was not raised"
    for sid in ("C3-2", "C3-4"):
        assert sid not in raised, (
            f"{sid} is scored under R-COV-18 and must raise no row")

    # C3-1 is blocked on ENGINEERING and is therefore invisible to this
    # emitter. Asserted explicitly so the gap is countable.
    assert "C3-1" not in silent, "C3-1 is no longer mechanism-absent"
    assert "C3-1" not in raised, (
        "C3-1 is now raised — case 5's selector has widened beyond the two "
        "data-source anchors, which is a change to what this report claims "
        "to cover and needs its own reading")

    evidence = classify("C3-1").evidence
    assert evidence.route is Route.BLOCKED
    assert evidence.absent_symbol is None
    assert "#54" in evidence.unblocked_by


#: ~~C3-2 and C3-4~~ removed 2026-08-21: SCORED under R-COV-18, so they
#: raise no row at all. A discharged condition emits nothing, which is the
#: point — the register carries open questions, not answered ones. C3-3 is
#: the only C3 member still raised.
@pytest.mark.parametrize("sid,anchor", [("C3-3", "cross_asset")])
def test_each_raised_c3_row_names_its_own_unblocker_by_identity(sid, anchor):
    """**Consulted, never copied.** The row carries the OBJECT the owning
    module holds, so a pasted wording fails even though it would compare
    equal."""
    from adaptive_apex.runtime.parameter_store import (
        CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER)
    from adaptive_apex.runtime.spread_monitor import ORDER_BOOK_UNBLOCKER

    result = build_candidates(_ARTIFACT, _ARTIFACT, [])
    row = next(c for c in result["candidates"] if c["scenario_ids"] == [sid])

    expected = (ORDER_BOOK_UNBLOCKER if anchor == "order_book"
                else CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER)
    assert row["unblocked_by"] is expected
    # And the rendered body states it, so a human reading the register row can
    # see the condition without opening the code.
    assert expected in row["body"]


#: ~~C3-2 and C3-4~~ removed 2026-08-21: SCORED under R-COV-18, so they
#: raise no row at all. A discharged condition emits nothing, which is the
#: point — the register carries open questions, not answered ones. C3-3 is
#: the only C3 member still raised.
@pytest.mark.parametrize("sid", ["C3-3"])
def test_each_raised_c3_row_carries_an_EXPLICIT_architecture_owner(sid):
    """**ASSERTED AGAINST THE DERIVATION, NOT WITH IT** — the discipline
    `test_case_3_emits_the_m8_register_as_one_grouped_row` already applies to
    the M8 row, for the same reason.

    Ruled 2026-08-20: BLOCKED derives Engineering, and Engineering can act on
    neither of these conditions. An order-book feed is a procurement decision;
    a non-crypto estimator input is a governance one. `_row`'s own docstring
    names the hazard the override exists to prevent — deriving the owner
    *"would have silently transferred ten scenarios to a team with no means to
    act on them."*

    The second assertion is what makes this test load-bearing rather than
    decorative: if `OWNER_BY_ROUTE[BLOCKED]` ever became Architecture, the
    override would stop disagreeing with the derivation, the mechanism would
    start REFUSING it as redundant, and this check must be the thing that says
    so rather than the row quietly inheriting a value nobody chose.
    """
    result = build_candidates(_ARTIFACT, _ARTIFACT, [])
    row = next(c for c in result["candidates"] if c["scenario_ids"] == [sid])

    assert row["owner"] == "Architecture"
    assert row["owner"] != OWNER_BY_ROUTE[Route.BLOCKED], (
        "the override no longer disagrees with the derivation — either "
        "OWNER_BY_ROUTE changed or the override was dropped, and the ruling's "
        "point (Engineering cannot buy a feed) has been lost")


def test_without_the_override_the_c3_rows_would_read_engineering():
    """**THE CONTROL PROVING THE OVERRIDE IS LOAD-BEARING.**

    Constructed rather than argued: the same route, the same evidence, no
    `owner` argument — and the row reads Engineering. A future reader can see
    from this that dropping the override does not leave the value unchanged,
    it hands three scenarios to a team that cannot act on them.
    """
    evidence = classify("C3-3").evidence
    derived = _row(Route.BLOCKED, ["C3-3"], evidence, "why")
    assert derived["owner"] == "Engineering"
    assert derived["owner"] == OWNER_BY_ROUTE[Route.BLOCKED]

    overridden = _row(Route.BLOCKED, ["C3-3"], evidence, "why",
                      owner="Architecture")
    assert overridden["owner"] == "Architecture"
    assert overridden["owner"] != derived["owner"], (
        "the override changes nothing — it is decorative")


def test_the_override_refusal_fires_on_a_redundant_one():
    """**Confirmed, not assumed.** The mechanism refuses an override that
    agrees with the derivation, so the C3 rows only got theirs because it
    genuinely disagrees. Both directions are exercised: the redundant one
    raises, the non-redundant one is accepted."""
    evidence = classify("C3-3").evidence

    with pytest.raises(OwnerOverrideRefused):
        _row(Route.BLOCKED, ["C3-3"], evidence, "why",
             owner=OWNER_BY_ROUTE[Route.BLOCKED])

    assert _row(Route.BLOCKED, ["C3-3"], evidence, "why",
                owner="Architecture")["owner"] == "Architecture"


def test_the_m8_row_was_not_touched(monkeypatch):
    """Its override already stood. This act adds three rows beside it and
    changes nothing about it.

    *Dated note, 2026-12-03 (CL-794, R-CL794-1):* run on the planted
    one-member register, the live one being empty since G4-3 lost its label."""
    _plant_register(monkeypatch)
    result = build_candidates(_ARTIFACT, _ARTIFACT, [])
    m8 = next(c for c in result["candidates"]
              if set(c["scenario_ids"]) == set(PLANTED_REGISTER))
    assert m8["owner"] == "Architecture"
    # ~~10~~ 2 from 2026-08-20; see case 3 above. The OWNER is what this test
    # guards and it is unmoved: the row still says Architecture against a
    # route that derives Engineering.
    # ~~2~~ -> 1. 2026-08-21: B2-2 left this register when `runtime/liquidity_profile.py` supplied the per-name liquid/thin split its entry named as missing. G4-3 alone remains, blocked on #54. R-COV-16 exempts a FALL from the trigger, not from the record.
    assert len(m8["scenario_ids"]) == 1
    assert m8["unblocked_by"] is None, (
        "the M8 row carries evidence now — it passed `ev=None` deliberately, "
        "writing its condition into its own prose")


def test_c3_2s_row_states_its_known_defect_and_c3_4s_does_not():
    """The rows differ where the scenarios differ. A row set that said the same
    thing about all three would be describing the family, not the members."""
    result = build_candidates(_ARTIFACT, _ARTIFACT, [])
    rows = {c["scenario_ids"][0]: c for c in result["candidates"]
            if len(c["scenario_ids"]) == 1}

    # ~~C3-2's row states its KnownDefect and C3-4's does not.~~
    # **RE-EXPRESSED 2026-08-21.** Both were scored under R-COV-18 and neither
    # raises a row now, so there is no row to carry the statement. **The
    # KnownDefect itself is NOT discharged** — R-COV-18 scored two scenarios
    # and repaired no defect — so what is pinned is that it still exists and
    # still names its limb, at its own home rather than in a register row it
    # no longer has.
    assert "C3-2" not in rows and "C3-4" not in rows, (
        "a scored scenario is raising a register row")
    assert "KnownDefect" not in rows["C3-3"]["body"]

    from adaptive_apex.scenarios.register_ceremony import C3_2_KNOWN_DEFECT
    assert "order_size_gbp > cap" in str(C3_2_KNOWN_DEFECT), (
        "the known defect no longer names the limb it is about — scoring the "
        "scenario must not have quietly retired it")


def test_the_selector_cannot_sweep_in_an_engineering_blocked_scenario():
    """**THE FIRING CONTROL FOR THE SELECTOR.** Case 3 documents the mistake of
    routing on BLOCKED alone; case 5 must not repeat it. Seven declines are
    BLOCKED on engineering work and none may appear."""
    result = build_candidates(_ARTIFACT, _ARTIFACT, [])
    raised = {sid for c in result["candidates"] for sid in c["scenario_ids"]}

    engineering_blocked = [
        sid for sid in scenario_ids()
        if (ev := classify(sid).evidence) is not None
        and ev.route is Route.BLOCKED
        and ev.unblocked_by not in (ORDER_BOOK, CROSS_ASSET)
        and sid not in REGISTER_GATED]
    assert len(engineering_blocked) >= 5, (
        f"only {len(engineering_blocked)} engineering-blocked declines — this "
        "control is measuring a near-empty collection and proves little")
    assert not set(engineering_blocked) & raised


def test_the_identity_selector_FIRES_on_a_pasted_unblocker():
    """**CONSTRUCTED FAILING CASE.** A scenario BLOCKED with an equal-but-copied
    unblocker must NOT be selected — that is what `is` buys over `==`, and
    without this the selector could be equality in disguise.

    `_a_copy_of` is imported from `test_c3_reclassification.py` rather than
    rewritten: `text[:]` and `"".join([text])` both return the original in
    CPython, so a naive copy would test interning rather than the harness, and
    two implementations of that subtlety would be one too many.
    """
    from tests.test_c3_reclassification import _a_copy_of

    pasted = _a_copy_of(ORDER_BOOK)
    assert pasted == ORDER_BOOK and pasted is not ORDER_BOOK

    selected_by_identity = any(pasted is u for u in (ORDER_BOOK, CROSS_ASSET))
    selected_by_equality = any(pasted == u for u in (ORDER_BOOK, CROSS_ASSET))
    assert selected_by_equality, "the paste is not faithful"
    assert not selected_by_identity, (
        "a pasted unblocker would be selected — the mechanism is comparing by "
        "equality, and a drifting copy would be raised as if it were the "
        "owning module's own condition")


def test_a_blocked_scenario_with_no_unblocker_is_refused_by_the_invariant():
    """**THE OTHER FIRING CASE.** The invariant says a raised BLOCKED row
    states how to retire it. Constructed here because no such scenario exists
    today, and asserting against the current three only would prove nothing.
    """
    from adaptive_apex.scenarios.decline_evidence import (
        DeclineEvidence, DeclineEvidenceMisuse)

    # The strongest form: the record refuses to represent one at all.
    with pytest.raises(DeclineEvidenceMisuse):
        DeclineEvidence(route=Route.BLOCKED)
    with pytest.raises(DeclineEvidenceMisuse):
        DeclineEvidence(route=Route.BLOCKED, unblocked_by="")


def test_case_2_is_computed_from_the_repair_record_not_an_artifact_diff():
    """§8.2 called case 2 underivable because no repair record existed. It
    exists now, so it is computed.

    ~~"and reports zero because the record is empty, which is different from
    being uncomputable"~~ — **REPAIRED 2026-08-18. The assertion was
    `declared_repairs == 0`, which pinned a STATE and not an invariant.**
    Zero was true only because the sole `SCENARIO_CHANGES` entry was a
    `HARNESS_CHANGE_OUTSIDE_REPAIR`; the first genuine §46.3 repair ever
    declared turned it red, and the repair was correct.

    **THE RECURRENCE IS THE FINDING, NOT THIS INSTANCE. This is the THIRD
    time in this estate a test has pinned a state a legitimate act would
    move:**

    1. `test_scenario_changes` asserted `SCENARIO_CHANGES == ()` and turned
       its own mechanism red the first time it was used for its purpose;
    2. `declared_repairs` itself counted EVERY change rather than repairs —
       indistinguishable from correct while the tuple was empty;
    3. this assertion, `== 0`, for the same reason one level up.

    All three were satisfied by *emptiness*, and all three passed loudest
    exactly when they were measuring least. A count that is only correct
    while nothing has happened is not a check; it is a description of a
    quiet period.

    What it asserts now is the invariant the producer implements: the
    reported figure equals the number of REPAIR-kind entries **computed from
    the same source the production code reads**, so the two cannot drift and
    no literal has to be re-pinned by a future act.
    """
    from adaptive_apex.scenarios.scenario_changes import (
        SCENARIO_CHANGES, ChangeKind)

    expected = sum(1 for c in SCENARIO_CHANGES if c.kind is ChangeKind.REPAIR)

    result = build_candidates(_ARTIFACT, _ARTIFACT, [])
    assert result["declared_repairs"] == expected
    assert result["verdict_moved"] == 0

    # The figure must count REPAIRS, not entries. Asserted separately because
    # `expected` above would agree with a producer that counted everything on
    # any record where the two happen to coincide — which is precisely how
    # defect (2) survived.
    assert result["declared_repairs"] <= len(SCENARIO_CHANGES)
    assert all(isinstance(c.kind, ChangeKind) for c in SCENARIO_CHANGES)


def test_the_declared_repair_count_moves_on_a_repair_and_not_on_anything_else():
    """**The control. Without it the repaired test passes for the old reason.**

    `expected` is derived from the same tuple the producer reads, so on a
    record with zero repairs it reads `0 == 0` — exactly what the struck
    assertion said, and it would keep passing against a producer that had
    stopped counting altogether. This drives the count off zero with
    constructed entries and asserts it moves for a REPAIR and does NOT move
    for the other kind.

    Constructed rather than registered: nothing false is left in
    `SCENARIO_CHANGES`, and the real record is not disturbed to test the
    counter over it.
    """
    from adaptive_apex.scenarios.scenario_changes import (
        ChangeKind, ScenarioChange, symbol_sha)

    def _count(changes):
        return sum(1 for c in changes if c.kind is ChangeKind.REPAIR)

    # A real symbol and its real hash: `ScenarioChange` refuses a symbol with
    # no recorded hash, because one cannot be told pending from landed. The
    # entries are still never registered — only constructed.
    sym = "apex_harness:e2_3"
    shas = ((sym, symbol_sha(sym)),)

    repair = ScenarioChange(
        change_id="control-repair",
        symbols=(sym,),
        sha_before=shas,
        why="control entry, constructed in-test and never registered",
        kind=ChangeKind.REPAIR,
        scenario_id="E2-3",
        case="c",
        verdict_before=(True, None),
        verdict_predicted=(True, None),
        # Required of a REPAIR since 2026-08-18: the ordering check times the
        # prediction artefact, so an entry that names none cannot be ordered.
        # A real path, because construction refuses an empty one.
        prediction="scripts/size_ground_truth_operating_point.py",
    )
    other = ScenarioChange(
        change_id="control-not-a-repair",
        symbols=(sym,),
        sha_before=shas,
        why="control entry, constructed in-test and never registered",
        kind=ChangeKind.HARNESS_CHANGE_OUTSIDE_REPAIR,
    )

    assert _count(()) == 0
    assert _count((repair,)) == 1, "a REPAIR must move the count"
    assert _count((other,)) == 0, (
        "a HARNESS_CHANGE_OUTSIDE_REPAIR must NOT move the count — §8.2's "
        "case 2 is about repairs, and counting anything else would report a "
        "repair nobody performed")
    assert _count((repair, other)) == 1, (
        "the count must discriminate WITHIN a mixed record, which is the "
        "case a record of one kind can never exercise")


# --------------------------------------------------------------- refusals

def test_an_artifact_with_no_run_date_is_refused(tmp_path):
    """Determinism: the date comes from the artifact, never from a clock."""
    p = tmp_path / "bad.json"
    p.write_text(json.dumps({"scenarios": []}), encoding="utf-8")
    with pytest.raises(SystemExit, match="run_date"):
        load_artifact(p)


def test_a_missing_register_is_refused_rather_than_skipped(tmp_path):
    """An emitter that runs without the register silently loses suppression
    and re-raises rows that are already open. That is exactly the vacuous
    pass this programme keeps hitting, so it blocks instead."""
    with pytest.raises(SystemExit, match="Suppression cannot run"):
        register_rows(tmp_path)


def test_the_register_parses_with_the_same_rule_check_claim_uses(tmp_path):
    reg = tmp_path / "05-build"
    reg.mkdir(parents=True)
    (reg / "open-items.md").write_text(
        "| #   | Item | Owner | Blocks | Status |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| 7   | a real row | Eng | x | ☐ Open |\n"
        "not a row at all\n", encoding="utf-8")
    rows = register_rows(tmp_path)
    assert [n for n, _ in rows] == ["7"], "header and prose must not parse as rows"
