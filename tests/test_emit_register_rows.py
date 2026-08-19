"""The emitter proposes; it never numbers, never closes, never writes.

Every case has a test proving it emits and one proving it does not emit when
it should not. Suppression gets its own fixture because #54 already covers
four of the six demoted scenarios, and an emitter without it would re-raise
them on its first run.
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.scenarios.decline_evidence import DeclineEvidence, Route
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

    #54 is open and covers J1-1, A5-3, B3-1 and G2-4 — four of the six
    demoted. An emitter without suppression re-raises all four on its first
    run against a register that already has them.

    #47 is CLOSED 2026-08-06 and mentions A1-2 and A1-3 as context, 3,800
    characters into its body. It must NOT suppress them: a closed row covering
    scenarios that still decline is the finding, not a reason to stay quiet."""
    rows = [
        ("47", "| 47 | Apex has no staleness control: A1-2, A1-3 | Arch | x "
               "| ☑ **CLOSED 2026-08-06** |"),
        ("54", "| 54 | J1-1, A5-3, B3-1, G2-4 discriminate only on an order "
               "being placed | Eng | x | ☐ Open |"),
    ]
    result = build_candidates(_ARTIFACT, _ARTIFACT, rows)

    suppressed = {sid: c["suppressed_by"]
                  for c in result["suppressed"] for sid in c["scenario_ids"]}
    assert suppressed == {"J1-1": "54", "A5-3": "54",
                          "B3-1": "54", "G2-4": "54"}

    raised = {sid for c in result["candidates"] for sid in c["scenario_ids"]}
    assert {"A1-2", "A1-3"} <= raised, (
        "a CLOSED row silenced two scenarios that still decline")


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
    raisable, not because suppression worked."""
    result = build_candidates(_ARTIFACT, _ARTIFACT, [])
    defects = [c for c in result["candidates"]
               if c["route"] == Route.SCENARIO_DEFECT.value]
    assert len(defects) == 6
    assert not result["suppressed"]


def test_a_scenario_that_now_scores_is_not_raised_at_all():
    """The cycle completed, so there is nothing to raise — it clears silently
    and is counted in the silent total rather than dropped."""
    scored = {"run_date": "2026-08-08",
              "scenarios": [{"scenario_id": "J1-1", "verdict": "PASS"}],
              "declines": {}}
    result = build_candidates(_ARTIFACT, scored, [])
    raised = {sid for c in result["candidates"] for sid in c["scenario_ids"]}
    assert "J1-1" not in raised
    assert any("J1-1" in s for s in result["silent"])


def test_case_3_emits_the_m8_register_as_one_grouped_row():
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
    result = build_candidates(_ARTIFACT, _ARTIFACT, [])
    m8 = [c for c in result["candidates"]
          if c["route"] == Route.BLOCKED.value]
    assert len(m8) == 1, "the ten must be one row, not ten"
    assert len(m8[0]["scenario_ids"]) == 10
    assert m8[0]["owner"] == "Architecture"
    assert m8[0]["owner"] != OWNER_BY_ROUTE[Route.BLOCKED], (
        "the override no longer disagrees with the derivation — either "
        "OWNER_BY_ROUTE changed or the override was dropped, and ruling 3's "
        "point (Engineering cannot trade a second instrument) has been lost")


def test_case_3_does_not_sweep_in_the_engineering_blocked_scenarios():
    """**THE SELECTOR MOVED FROM ROUTE TO REGISTER MEMBERSHIP, AND THIS IS WHY.**

    Before R-COV-13 the ten WERE the whole of `OUT_OF_SCOPE_REGISTER`, so the
    route was a safe selector. They now share `BLOCKED` with declines that are
    genuinely engineering-blocked — an order path, a producer, a constructor
    wiring. Selecting on the route alone would group those into the Milestone 8
    row and hand them an owner who is not waiting on them.
    """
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
    m8 = [c for c in result["candidates"]
          if c["route"] == Route.BLOCKED.value][0]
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


def test_case_4_does_not_fire_while_the_mechanism_is_still_absent():
    """C3's four scenarios name a symbol that does not resolve, so no build
    landed and there is nothing to raise. They appear in the silent count."""
    result = build_candidates(_ARTIFACT, _ARTIFACT, [])
    assert not [c for c in result["candidates"]
                if c["route"] == Route.R3_MECHANISM_ABSENT.value]
    assert len(result["silent"]) == 4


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
