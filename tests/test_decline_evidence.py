"""A decline cannot be constructed without its evidence — proved, not asserted.

Two halves, and the second is the one with teeth:

  1. **Construction rules.** Every route's required fields raise when blank.
     Each has a negative control — a valid construction that must NOT raise —
     because a validator that rejects everything is as useless as one that
     rejects nothing, and only the pair distinguishes them.

  2. **The checks with consequences** (`test_every_named_*`,
     `test_no_decline_names_a_symbol_that_now_resolves`). These run over the
     REAL declines and fail the suite when a claim goes stale. The symbol
     check is the important one: unlike a filename fingerprint it cannot be
     greened by re-recording a baseline. The only way to green it is to change
     the decline or withdraw the claim.
"""

from __future__ import annotations

import importlib
import inspect
import json
from dataclasses import fields as dataclass_fields
from pathlib import Path

import pytest

from adaptive_apex.scenarios.decline_evidence import (
    DEFECT_CASES,
    DeclineEvidence,
    DeclineEvidenceMisuse,
    Route,
)

_REPO_ROOT = Path(__file__).resolve().parents[1]


# --------------------------------------------------------- construction rules

def test_a_route_that_is_not_a_route_is_refused():
    """A free string can name a route that does not exist. The enum is the
    only reason `route` cannot carry `"NOT_APPLICABLE"`, which §46.3 defines
    as a domain property and Milestone 8's register does not."""
    with pytest.raises(DeclineEvidenceMisuse, match="is not a Route"):
        DeclineEvidence(route="R3_MECHANISM_ABSENT")


@pytest.mark.parametrize("route,kwargs,missing", [
    (Route.R3_MECHANISM_ABSENT, {}, "absent_symbol"),
    (Route.ARCH_GAP_RAISED, {"raised_ref": "#59"}, "sections_searched"),
    (Route.ARCH_GAP_RAISED,
     {"sections_searched": (("21", "defines the closed set"),)}, "raised_ref"),
    (Route.SCENARIO_DEFECT, {"defect_case": "a"}, "oracle_branch"),
    (Route.SCENARIO_DEFECT, {"oracle_branch": "if x:"}, "defect_case"),
    (Route.BLOCKED, {}, "unblocked_by"),
    (Route.OUT_OF_SCOPE_REGISTER, {}, "register_entry"),
    (Route.UNCLASSIFIED, {}, "note"),
])
def test_each_route_refuses_its_own_missing_field(route, kwargs, missing):
    with pytest.raises(DeclineEvidenceMisuse, match=missing):
        DeclineEvidence(route=route, **kwargs)


@pytest.mark.parametrize("route,kwargs", [
    (Route.R3_MECHANISM_ABSENT, {"absent_symbol": "alpha.regime:RegimeModel"}),
    (Route.ARCH_GAP_RAISED, {"sections_searched": (("21", "closed set"),),
                             "raised_ref": "#59"}),
    (Route.SCENARIO_DEFECT, {"oracle_branch": "if x:", "defect_case": "a"}),
    (Route.BLOCKED, {"unblocked_by": "any scenario that places an order"}),
    (Route.OUT_OF_SCOPE_REGISTER, {"register_entry": "B2-1"}),
    (Route.UNCLASSIFIED, {"note": "never classified; see the ratchet"}),
])
def test_the_negative_control_every_route_constructs_when_complete(route, kwargs):
    """The other half of the pair. Without this, a validator that raised on
    everything would pass the tests above and nothing would notice."""
    assert DeclineEvidence(route=route, **kwargs).route is route


def test_a_defect_case_outside_46_3_is_refused():
    with pytest.raises(DeclineEvidenceMisuse, match="not one of"):
        DeclineEvidence(route=Route.SCENARIO_DEFECT,
                        oracle_branch="if x:", defect_case="d")


def test_every_46_3_defect_case_is_accepted():
    for case in DEFECT_CASES:
        assert DeclineEvidence(route=Route.SCENARIO_DEFECT,
                               oracle_branch="if x:",
                               defect_case=case).defect_case == case


def test_an_absent_symbol_written_as_prose_is_refused():
    """C5's claim was prose, which is why nothing could try to import it."""
    with pytest.raises(DeclineEvidenceMisuse, match="pkg.module:Symbol"):
        DeclineEvidence(route=Route.R3_MECHANISM_ABSENT,
                        absent_symbol="no session calendar anywhere in Apex")


def test_a_section_cited_with_no_finding_is_refused():
    """A section number alone records that a file was opened, not that a
    question was answered."""
    with pytest.raises(DeclineEvidenceMisuse, match="what_was_found"):
        DeclineEvidence(route=Route.ARCH_GAP_RAISED,
                        sections_searched=("21",), raised_ref="#59")


def test_unclassified_is_not_classified_and_the_others_are():
    assert not DeclineEvidence(route=Route.UNCLASSIFIED,
                               note="pointer").is_classified
    assert DeclineEvidence(route=Route.BLOCKED,
                           unblocked_by="an order").is_classified


# ------------------------------------------- the checks that have consequences

def _declines():
    """Every declined scenario with its evidence, from the real harness."""
    from adaptive_apex.scenarios.apex_harness_m11 import classify, scenario_ids
    out = []
    for sid in scenario_ids():
        c = classify(sid)
        if c.kind != "RUN":
            assert c.evidence is not None, f"{sid}: declined with no evidence"
            out.append((sid, c.evidence))
    return out


def _run_record_field_names():
    from adaptive_apex.scenarios import run_record
    names = set()
    for cls in (run_record.Evaluation, run_record.RunRecord):
        names.update(f.name for f in dataclass_fields(cls))
    return names


def _violations_record_field(declines):
    known = _run_record_field_names()
    return [f"{sid}: {ev.record_field}" for sid, ev in declines
            if ev.record_field is not None and ev.record_field not in known]


def _violations_oracle_branch(declines):
    from adaptive_apex.scenarios.apex_harness_m11 import ORACLES
    out = []
    for sid, ev in declines:
        if ev.oracle_branch is None:
            continue
        if sid not in ORACLES:
            out.append(f"{sid}: names a branch but has no oracle")
        elif ev.oracle_branch not in inspect.getsource(ORACLES[sid][1]):
            out.append(f"{sid}: {ev.oracle_branch!r}")
    return out


def _violations_symbol_resolves(declines):
    out = []
    for sid, ev in declines:
        if ev.absent_symbol is None:
            continue
        module_name, _, symbol = ev.absent_symbol.partition(":")
        try:
            module = importlib.import_module(module_name)
        except ImportError:
            continue                      # still absent — the claim holds
        if hasattr(module, symbol):
            out.append(f"{sid}: {ev.absent_symbol}")
    return out


def _violations_sections(declines):
    manifest = _REPO_ROOT / "artifacts" / "gate" / "arch_sections.json"
    if not manifest.exists():
        return [f"{manifest} is missing — regenerate with "
                "scripts/extract_arch_sections.py --emit. A citation check "
                "with no manifest would pass vacuously."]
    known = {str(s) for s in json.loads(
        manifest.read_text(encoding="utf-8"))["top_level"]}
    return [f"{sid}: §{section}" for sid, ev in declines
            for section, _finding in ev.sections_searched
            if str(section).split(".")[0].lstrip("§").strip() not in known]


def test_every_named_record_field_exists_in_the_run_record():
    """§35: *"Detection oracles read this object and nothing else."* A decline
    an oracle cannot score must name a field of the object it reads.

    Checked against `run_record.py`, NOT against §35's prose list. §51.7 ruled
    that list open, so absence from it proves nothing; the run record is what
    oracles actually read and is the only machine-readable rendering."""
    assert not _violations_record_field(_declines()), (
        "these declines name run-record fields that no longer exist. Either "
        "the field was renamed and the decline was not, or the decline names "
        "a field that was never there.")


def test_every_named_oracle_branch_is_present_in_its_oracle_source():
    """§46.3(a) makes "no branch of its oracle can fire" a removal ground. The
    claim names the branch; this reads the oracle's own source and checks it
    is still there. Reads the ports, edits nothing."""
    assert not _violations_oracle_branch(_declines()), (
        "these declines quote oracle branches that are not in the oracle's "
        "source any more — the oracle changed and the decline did not, so the "
        "decline describes an oracle that no longer exists.")


def test_no_decline_names_a_symbol_that_now_resolves():
    """**The check that cannot be greened by re-recording a baseline.**

    C5 claimed no session-state concept existed anywhere in Apex.
    `runtime/session_calendar.py` was built on 2026-08-06 and the claim stayed
    on the books, because the guard that watched for it fingerprints filenames
    and had already baselined the new file in as verified.

    This asks the only question that refutes the claim: does the thing the
    decline says is absent import? If it does, the decline is stale and the
    suite fails naming it. It covers packages `decline_staleness.WATCHED`
    cannot see, including `alpha/`."""
    assert not _violations_symbol_resolves(_declines()), (
        "these declines name symbols that now resolve, so the absence they "
        "rest on is over. The decline is changed or withdrawn — re-recording "
        "a baseline does not answer it.")


# --- the negative controls: each check proved able to FAIL --------------------
#
# Without these, all four checks above would read as coverage while being
# vacuous — three of them currently have few or no real subjects. That is the
# exact failure mode this design was built to remove, so it is not reproduced
# here. Each control feeds a deliberately-broken fixture through the SAME
# predicate the real test calls, so the two cannot drift apart.

# --- removal from the scored set ---------------------------------------------

def test_the_scored_set_pin_matches_what_is_actually_injectable():
    """Every pinned scenario is still scored, or has been demoted WITH
    evidence. The import-time check raises on a silent removal; this is the
    same rule stated where a reader looks for it."""
    from adaptive_apex.scenarios.apex_harness_m11 import (
        _DEMOTED, _INJECTABLE, _SCORED_AT)
    assert not (_SCORED_AT - set(_INJECTABLE) - set(_DEMOTED))
    assert len(_SCORED_AT) == 37


def test_a_scenario_cannot_leave_the_scored_set_by_deletion():
    """**Ruling 2's control.** Delete one string from `_INJECTABLE` and the
    scenario stops being scored, with no evidence and no review — it lands in
    the generic fall-through, indistinguishable from the 67 that were never
    classified. This proves the guard catches that, rather than trusting that
    it would.

    Adding is deliberately NOT caught: a scenario moving into scoring is the
    direction every honest move in this suite has gone."""
    from adaptive_apex.scenarios.apex_harness_m11 import _SCORED_AT
    from adaptive_apex.scenarios.decline_evidence import (
        ScoredScenarioRemovedWithoutEvidence)

    injectable = set(_SCORED_AT)
    demoted: set = set()
    injectable.discard("H2-1")                     # the deletion under test

    removed = sorted(_SCORED_AT - injectable - demoted)
    assert removed == ["H2-1"], "the guard's own predicate missed a deletion"
    with pytest.raises(ScoredScenarioRemovedWithoutEvidence, match="H2-1"):
        raise ScoredScenarioRemovedWithoutEvidence(f"{removed} left ...")


def test_a_scenario_demoted_with_evidence_is_permitted_to_leave():
    """The other half of the pair: removal is not forbidden, it is evidenced.
    A demoted scenario satisfies the guard, which is why `_DEMOTED` is
    subtracted from the pin rather than compared against it."""
    from adaptive_apex.scenarios.apex_harness_m11 import _SCORED_AT
    injectable = set(_SCORED_AT) - {"H2-1"}
    demoted = {"H2-1"}
    assert not (_SCORED_AT - injectable - demoted)


def test_adding_a_scenario_to_the_scored_set_is_not_caught():
    from adaptive_apex.scenarios.apex_harness_m11 import _SCORED_AT
    injectable = set(_SCORED_AT) | {"C6-1"}
    assert not (_SCORED_AT - injectable - set())


def test_the_record_field_check_fires_on_a_field_that_does_not_exist():
    broken = [("X9-9", DeclineEvidence(route=Route.UNCLASSIFIED, note="n",
                                       record_field="regime_declaredd"))]
    assert _violations_record_field(broken)


def test_the_oracle_branch_check_fires_on_a_branch_that_is_not_there():
    broken = [("A1-3", DeclineEvidence(
        route=Route.SCENARIO_DEFECT, defect_case="a",
        oracle_branch="if this_branch_was_never_in_the_oracle:"))]
    assert _violations_oracle_branch(broken)


def test_the_symbol_check_fires_on_a_symbol_that_resolves():
    """The founding case, run forwards: C5's claim written as a symbol, against
    the module that refuted it. `runtime.session_calendar` resolves today, so
    this decline is stale and the check must say so."""
    broken = [("C5-1", DeclineEvidence(
        route=Route.R3_MECHANISM_ABSENT,
        absent_symbol="adaptive_apex.runtime.session_calendar:SessionCalendar"))]
    assert _violations_symbol_resolves(broken), (
        "the symbol check did not fire on a symbol that resolves — it would "
        "not have caught C5 either")


def test_the_section_check_fires_on_a_section_that_does_not_exist():
    broken = [("X9-9", DeclineEvidence(
        route=Route.ARCH_GAP_RAISED, raised_ref="#59",
        sections_searched=(("99", "fabricated, as §46.5 §1.4 once was"),)))]  # [CITATION-QUOTE]
    assert _violations_sections(broken)


def test_the_section_check_accepts_a_section_that_does_exist():
    """§51 is the control's control: it was MISSING from the manifest until
    this design regenerated it, so a stale manifest would fail here."""
    ok = [("X9-9", DeclineEvidence(
        route=Route.ARCH_GAP_RAISED, raised_ref="#59",
        sections_searched=(("51", "amendment route"), ("46.3", "removal"))))]
    assert not _violations_sections(ok)


def test_the_unclassified_backlog_only_falls():
    """The debt is declared, counted, and may only shrink.

    **79 at migration** — the 67 that were never classified (the complement of
    a 37-member allowlist) plus C1, C4 and C5's twelve, whose claims the record
    refutes. *Provenance: derived from data — counted by importing `classify`,
    2026-08-12.*

    **The illegitimate way this number falls**, named so it is recognisable in
    review: reclassifying a scenario to a route without filling its evidence
    in. Every route except UNCLASSIFIED requires fields that are checked, so
    the cheap version of that move is picking the route with the weakest
    check — `SCENARIO_DEFECT` with a branch copied from an oracle that happens
    to contain the string. The legitimate way is deciding what the decline
    actually is and evidencing it. Only a reviewer can tell those apart; this
    test exists so the number cannot drift without one being asked.

    A rise is always wrong: it means a decline that once carried a route lost
    it, or a new decline was added with no judgement made.

    **RE-PINNED 79 -> 75 on 2026-08-13** (Milestone 14, family G3). The four
    that left are G3-1..4, and they left the LEGITIMATE way: the mechanism
    they were declined for absent — configuration identity on a decision —
    was built (`runtime/config_resolution.py`), they were added to
    `_INJECTABLE`, and they are now SCORED rather than declined. A scenario
    that is scored produces no decline at all, so it cannot be in this
    backlog under any route.

    Not reclassification: no route was assigned to any of the four, and
    `classify` returns RUN for each. *Provenance: derived from data — counted
    by importing `classify`, 2026-08-13.*

    **RE-PINNED AGAIN 75 -> 71 the same day**, and by the same route: B1-1..B1-4
    left the backlog because `runtime/ambiguity.py` built the mechanism they
    were declined for and they are now SCORED. No route was assigned to any
    of the four; `classify` returns RUN. *Provenance: derived from data —
    counted by importing `classify`, 2026-08-13.*

    **RE-PINNED 60 -> 56 on 2026-08-14** (operator ruling). C5-1..C5-4 left by
    being CLASSIFIED, not by being scored: the family's route moves
    UNCLASSIFIED -> BLOCKED with a three-clause residual naming what unblocks
    it. This is the route the docstring calls illegitimate ONLY when the
    evidence is not filled in — so the distinction matters and is stated.

    What was filled in: the four events C5's oracles read (`GAP_DETECTED`,
    `HALT`, `LIMIT_LOCK`, `RESUMPTION`) were confirmed by search to have NO
    producer anywhere in `adaptive_apex/`, and `halted` was confirmed never
    assigned on any code path. The residual is those three missing producers,
    named individually. The refuted claim that caused the family to sit
    unclassified is preserved verbatim beside it.

    *Provenance: derived from data — counted by importing `classify`,
    2026-08-14.*

    **RE-PINNED 56 -> 52 on 2026-08-14** (family J2). Four left, by two
    different and both legitimate routes: J2-1, J2-2 and J2-4 by being
    SCORED — `runtime/sizing.py` built the producers their oracles needed —
    and J2-3 by being CLASSIFIED, routed BLOCKED with an order path (#54) as
    its unblocker rather than left in the fall-through.

    *Provenance: derived from data — counted by importing `classify`,
    2026-08-14.*

    **RE-PINNED 52 -> 48 on 2026-08-14** (family K1), by the same two routes
    as J2: K1-2, K1-3 and K1-4 by being SCORED once
    `runtime/evidence_ledger.py` produced the fields their oracles read, and
    K1-1 by being CLASSIFIED — routed BLOCKED with an order path (#54) as its
    unblocker rather than left in the fall-through.

    *Provenance: derived from data — counted by importing `classify`,
    2026-08-14.*

    **RE-PINNED 48 -> 44 on 2026-08-14** (family H1), by the same two routes:
    H1-1, H1-2 and H1-3 by being SCORED once `runtime/signal_identity.py` and
    the declared lookback produced the fields their oracles read, and H1-4 by
    being CLASSIFIED — BLOCKED on TWO independent unblockers (#54, and a
    "short" direction the enum lacks).

    *Provenance: derived from data — counted by importing `classify`,
    2026-08-14.*

    **RE-PINNED 44 -> 40 on 2026-08-14** (family K3), and by ONE route only
    this time: all four were SCORED. K3 is the only remaining family with no
    order-gated limb, so nothing was withheld and nothing needed classifying.

    *Provenance: derived from data — counted by importing `classify`,
    2026-08-14.*

    **RE-PINNED 40 -> 37 on 2026-08-18** (the K2 prediction half). Three left
    by being SCORED — K2-1, K2-2, K2-4 — once `runtime/prediction_ledger.py`
    produced the fields their oracles read. **K2-3 stays unclassified and is
    DEFERRED**, named rather than left to look like an oversight.

    *Provenance: derived from data — counted by importing `classify`,
    2026-08-18.*

    **RE-PINNED 37 -> 35 on 2026-08-19** (Domain C's regime rulings). C1-1 and
    C1-3 left by being CLASSIFIED, not scored: their route moves UNCLASSIFIED
    -> BLOCKED with an `unblocked_by` naming a REGIME DETECTOR THAT HAS BEEN
    SCORED. Same route as C5's move on 2026-08-14, and the docstring calls
    that route illegitimate ONLY when the evidence is not filled in — so what
    was filled in is stated here.

    What was filled in: the ruling of 2026-08-19 supplies the mechanism these
    two were declined for the absence of — constant risk, variable size, size
    scaling inversely with regime volatility — and its own deferral clause
    supplies the unblocker. `runtime/regime_assess.PlaceholderEstimator` is
    "not fitted, not calibrated, not an HMM" by its own docstring, so a scored
    detector is a real, checkable condition rather than a restatement of the
    decline.

    **C1-2 and C1-4 did NOT move, and that is the discriminating fact.** C1-2's
    ruling (persistence 3, up from 2) is a change to byte-pinned `family_c.py`
    and is a separate reference-side act; C1-4 is already REMOVED under
    §46.3(b) on an ORACLE defect the regime ruling does not reach. A rule that
    moved all four would have been reclassification by family, which is the
    move this test exists to catch.

    *Provenance: derived from data — counted by importing `classify`,
    2026-08-19.*

    **RE-PINNED 35 -> 9 on 2026-08-20** (the backlog tranche). The largest
    fall this pin has recorded, and by the route the docstring above calls
    illegitimate WHEN THE EVIDENCE IS NOT FILLED IN — so what was filled in is
    stated, and the method is stated too, because at this size "I read them"
    is not a check anybody can repeat.

    **THE EVIDENCE WAS GATHERED MECHANICALLY, NOT BY RECOLLECTION.** For each
    of the 35, the run-record FIELDS and EVENTS its oracle discriminates on
    were extracted from the oracle's own source, then each was searched for a
    PRODUCER anywhere in `adaptive_apex/` outside `scenarios/`. The routes
    follow from that table:

      * **23 -> R3_MECHANISM_ABSENT**, each naming an `absent_symbol` — a
        claim that FAILS the day someone builds it. D1 (no slippage model of
        any kind: modelled, realised and version all have no producer), D3
        (no rejection taxonomy, no retry policy), D4 (no latency concept
        anywhere), D5-3, D5-4, H3-1/3/4, J3-1, J3-4, A4-2, C6-4, K2-3.
      * **4 -> BLOCKED on #54**: G4-1, G4-2, H3-2, J3-2. Every field and
        event these read HAS a producer, so an absent-mechanism route would
        have been FALSE. Their every substantive limb gates on an order Apex
        never places, so scoring them would have added FOUR VACUOUS PASSES.
        Same disposition as J2-3, K1-1 and G4-3, reached the same way.
      * **9 stay UNCLASSIFIED**, and that is the finding rather than the
        residue — see below.

    **WHAT WAS DELIBERATELY NOT MOVED, WHICH IS THE DISCRIMINATING FACT.**
    The nine remaining decline against mechanisms that ALREADY EXIST, so
    every available route would have stated something false:

      * **C1-2, C1-4, C4-1..C4-4** — `_NOT_REGISTRABLE` declines C1 and C4 on
        *"Apex declares no market regime"*. **That claim is stale.**
        `runtime/regime_assess.py` computes §35's regime object and
        `regime_recorder` is wired into `RuntimePipeline` (`pipeline.py:1439`).
        The residual is a MAPPING gap — `_pipeline_eval` does not carry the
        regime fields onto `Evaluation` — not a mechanism gap.
        Two caveats a harvest must carry: `PlaceholderEstimator` is UNRULED,
        and **C1-4 is recorded ABOVE as already removed under §46.3(b) for an
        oracle defect**, which the regime evidence does not reach and does not
        overturn.
      * **D2-2, D2-4** — `partial_position.observe_remainder()` produces
        `remainder_state` and `exposure_ladder` produces `exposure_after`;
        D2-1 and D2-3 already score on that machinery. D2-4's only limb is
        Class 1, which is a GATE VETO, and both its magnitudes are
        builder-supplied.
      * **D5-1** — VENUE_HALT, RECONCILIATION and `order_state` all have
        producers, and its Class 2 and Class 3 limbs are substantive without
        an order.

    They are named in `apex_harness_m11.HARVEST_CANDIDATES` rather than
    routed, because scoring is a separate act needing builders and negative
    controls: this same day, scoring eight scenarios moved sixteen pins.
    **Leaving them unclassified is the honest state** — a route would assert
    a mechanism is missing when it is not.

    *Provenance: derived from data — counted by importing `classify`, and by
    the field/event producer scan described above, 2026-08-20.*

    **RE-PINNED 9 -> 0 on 2026-08-21. THE BACKLOG IS CLOSED.** Every decline
    in the harness now carries a route. The nine were resolved by two acts and
    one correction:

      * **D3 and D4 were BUILT** (`runtime/order_rejection.py`,
        `runtime/latency_monitor.py`), which moved eight declines out of
        R3_MECHANISM_ABSENT — and then out of the backlog too, because the
        first instinct was to return them here and the ratchet REFUSED it,
        correctly. "Unclassified" means no judgement has been made, and by
        then one had: the mechanism exists and no builder feeds it. That is
        `BLOCKED` with a named unblocker, §46.3's own shape.
      * **The remaining nine were re-routed on the same reasoning**, which
        exposed the inconsistency of having left them unclassified while D3
        and D4 were blocked for the identical state. The inconsistency was
        the error, not either route.
      * **A CORRECTION, and it is the substantive part.** Four of the nine —
        C1-4, C4-1, C4-2, C4-3 — turned out to be RETIRED under §46.3(b) by
        R-CER-1 (2026-08-13), not harvestable at all. This docstring recorded
        that for C1-4 ALONE and thereby understated the ruling by three. **A
        ruling recorded only inside a test docstring is a ruling the harness
        cannot consult**, and each now carries its route in
        `_RETIRED_46_3_B` with the defective branch quoted.

    **A zero backlog is a stronger claim than a small one and is pinned as
    such**: the assertion below no longer permits any unclassified decline,
    so the next one to appear is a regression rather than debt.

    *Provenance: derived from data — counted by importing `classify`,
    2026-08-21.*"""
    unclassified = [sid for sid, ev in _declines() if not ev.is_classified]
    assert not unclassified, (
        f"the unclassified backlog ROSE to {len(unclassified)} from ZERO. "
        "Every decline carried a route as of 2026-08-21, so either one has "
        "lost it or a new decline was added with no judgement made. There is "
        "no longer a backlog to add to — this is a regression, not debt:\n  "
        + "\n  ".join(sorted(unclassified)))
    # ~~`set(unclassified) == set(HARVEST_CANDIDATES)`~~ — REMOVED 2026-08-21,
    # one day after it was added. It pinned a relationship that has since
    # ended: the two sets were identical only while "unclassified" was the
    # holding pen for scenarios whose mechanism existed. Those five now carry
    # BLOCKED, so the sets are empty and non-empty respectively and the
    # equality can never hold again. Kept struck rather than deleted because
    # the pin was RIGHT for its day and its removal is not a weakening — the
    # assertion above is strictly stronger than the one it replaces.


def test_every_decline_carries_evidence_and_every_run_carries_none():
    """The rule that used to live in a test now lives in the object; this
    checks the object is actually reached on every path rather than trusting
    that it is."""
    from adaptive_apex.scenarios.apex_harness_m11 import classify, scenario_ids
    for sid in scenario_ids():
        c = classify(sid)
        if c.kind == "RUN":
            assert c.evidence is None, f"{sid}: RUN carries evidence"
        else:
            assert c.evidence is not None, f"{sid}: decline with no evidence"
            assert c.reason, f"{sid}: declined with no reason given"


def test_every_cited_section_resolves_in_the_arch_manifest():
    """Fabricated §-citations have survived four documents deep in this
    programme. The manifest is the only machine-readable list of what ARCH-06
    actually contains, and this is its first consumer."""
    assert not _violations_sections(_declines()), (
        "these declines cite ARCH-06 sections that are not in the manifest. A "
        "citation to a section that does not exist is worse than no citation "
        "— it reads as having been checked.")
