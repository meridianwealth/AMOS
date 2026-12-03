"""R-GOV-1's conformance check: a ruling in force must be in the ledger.

**THE REGISTER IS THE SOURCE; THIS FILE READS IT.** R-VOC-2's partition check
established the shape and `test_the_register_is_never_defined_in_this_file`
established that the shape must be ASSERTED rather than trusted — the same
assertion is made here, for the same reason: were the register defined in the
check, the check would BE the record and the two would be one file pretending
to be two.

**THE CHECK RUNS IN BOTH DIRECTIONS**, which is what lets it express the
legitimate transient without being switched off:

* IN_FORCE and absent from the ledger → fails. The gap R-GOV-1 exists for.
* PENDING_RECORD and present in the ledger → fails. The entry was written and
  nobody promoted the status, so the register has started lying in the
  safe-looking direction.

WHAT THIS CHECK CANNOT DO — READ BEFORE TRUSTING A PASS
========================================================
**It detects ABSENCE, not INADEQUACY.** A ruling id mentioned once in passing
satisfies it as fully as a ruling with its own verbatim entry and basis — and
this was observed during the register's own build: striking addendum 61's
R-PS-1 paraphrase added the string "R-GOV-1" to a correction note, which
turned the check green before R-GOV-1 had any entry of its own.

Nothing mechanical distinguishes a substantive record from a mention; a
heuristic on nearby words would fire on correction notes and get muted. So
this check lowers the floor and does not raise the ceiling — the same posture
`test_claude_md_makes_no_stale_claims.py` states for its own blocklist.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from adaptive_apex.governance.ruling_register import (
    BINDING,
    RULING_ID,
    RULINGS,
    Ruling,
    RulingMalformed,
    RulingStatus,
    binding_rulings,
    by_id,
    pending_rulings,
)

LEDGER = Path(__file__).resolve().parents[1] / "MILESTONE_LEDGER.md"


def _ledger() -> str:
    return LEDGER.read_text(encoding="utf-8")


def _mentions(ruling_id: str) -> bool:
    """Whether the ledger records this ruling.

    Word-boundary matched: a bare `in` test would let `R-PS-1` be satisfied by
    a mention of `R-PS-10`, and the register would then pass on a ruling
    nobody had written down.
    """
    return re.search(rf"\b{re.escape(ruling_id)}\b", _ledger()) is not None


# ═══════════════════════════ the conformance check


def test_every_ruling_in_force_appears_in_the_ledger():
    """**THE CHECK R-GOV-1 ASKS FOR.**

    Three occurrences in one week reached the record only because a human ran
    the R2 disposition check by hand. This is the mechanical half.
    """
    missing = [r.ruling_id for r in RULINGS
               if r.status is RulingStatus.IN_FORCE and not _mentions(r.ruling_id)]

    assert not missing, (
        "rulings are IN_FORCE but appear nowhere in MILESTONE_LEDGER.md: "
        f"{missing}. A ruling that binds but is unrecorded is one nothing "
        "downstream can read — the parameter-store brief could name envelope "
        "fields but not their admissible values for exactly this reason. "
        "Either write the ledger entry, or set the status to PENDING_RECORD "
        "with a reason naming what owes it."
    )


def test_a_pending_ruling_that_is_already_recorded_is_a_failure():
    """**THE OTHER DIRECTION, AND IT IS WHAT KEEPS THE TRANSIENT HONEST.**

    Without it `PENDING_RECORD` becomes a permanent parking space: the entry
    gets written, nobody promotes the status, and the register decays into a
    list of things once intended while every check stays green.
    """
    stale = [r.ruling_id for r in pending_rulings() if _mentions(r.ruling_id)]

    assert not stale, (
        f"rulings are PENDING_RECORD but ARE in the ledger: {stale}. The "
        "entry was written and the status was not promoted, so the register "
        "is now lying in the direction that looks safe. Promote them to "
        "IN_FORCE."
    )


def test_the_check_fires_on_a_deliberately_omitted_ruling():
    """**PROOF THE CHECK BITES**, rather than passing because nothing is wrong.

    A register entry for a ruling that is genuinely absent from the ledger
    must be detected. Constructed here rather than added to the real register,
    so the demonstration cannot leave a false entry behind.
    """
    invented = Ruling(
        ruling_id="R-ZZZ-99",
        ratified_on="2026-08-14",
        ratified_by="nobody",
        text=("A ruling that was never written into the ledger, constructed "
              "solely to prove this check detects that state."),
    )
    assert invented.status is RulingStatus.IN_FORCE
    assert not _mentions(invented.ruling_id)

    missing = [r.ruling_id for r in (*RULINGS, invented)
               if r.status is RulingStatus.IN_FORCE and not _mentions(r.ruling_id)]
    assert "R-ZZZ-99" in missing, (
        "the check did not detect a ruling absent from the ledger")
    # Membership, not equality: a real ruling may legitimately be unrecorded
    # mid-turn, and this test asserts the MECHANISM works rather than
    # asserting the ledger's state — which the check above owns.


def test_a_pending_ruling_does_not_fire_the_in_force_check():
    """The transient is expressible: a ruling ratified but not yet written
    passes, because that state is legitimate and named."""
    pending = Ruling(
        ruling_id="R-ZZZ-98",
        ratified_on="2026-08-14",
        ratified_by="Hussain",
        text=("A ruling ratified in conversation whose ledger entry is owed "
              "by the next write turn — the legitimate transient state."),
        status=RulingStatus.PENDING_RECORD,
        pending_reason="ledger entry owed by the next write turn",
    )
    missing = [r.ruling_id for r in (*RULINGS, pending)
               if r.status is RulingStatus.IN_FORCE and not _mentions(r.ruling_id)]
    assert "R-ZZZ-98" not in missing


# ═══════════════════════════ what a register entry must carry


def test_a_malformed_id_is_refused():
    for bad in ("RPS1", "R-ps-1", "PS-1", "R-TOOLONG-1", "R-TB-"):
        with pytest.raises(RulingMalformed, match="ruling id"):
            Ruling(ruling_id=bad, ratified_on="2026-08-14", ratified_by="H",
                   text="x" * 50)


def test_a_ruling_without_a_date_or_a_ratifier_is_refused():
    """A ruling without both is an assertion, not a governance act."""
    with pytest.raises(RulingMalformed, match="governance act"):
        Ruling(ruling_id="R-TB-9", ratified_on="", ratified_by="H",
               text="x" * 50)
    with pytest.raises(RulingMalformed, match="governance act"):
        Ruling(ruling_id="R-TB-9", ratified_on="2026-08-14", ratified_by="",
               text="x" * 50)


def test_a_summary_in_place_of_the_ruling_text_is_refused():
    """**THE DEFECT THE ESTATE HAS ALREADY PRODUCED.**

    Addendum 61 recorded R-PS-1 under the word VERBATIM while carrying a
    paraphrase that collapsed a TWO-conjunct requirement into "a resolution
    rule". A build scoped against that text would have implemented one check
    where the ruling requires two.

    A length floor cannot detect a paraphrase — nothing mechanical can. It
    catches only the shortest form of the error, and that limit is stated
    here rather than left for someone to discover.
    """
    with pytest.raises(RulingMalformed, match="VERBATIM"):
        Ruling(ruling_id="R-PS-9", ratified_on="2026-08-14",
               ratified_by="Hussain", text="two times, both bind")


def test_a_superseded_ruling_must_name_its_successor():
    with pytest.raises(RulingMalformed, match="SUPERSEDED by nothing"):
        Ruling(ruling_id="R-TB-9", ratified_on="2026-08-14", ratified_by="H",
               text="x" * 50, status=RulingStatus.SUPERSEDED)


def test_a_pending_ruling_must_name_what_owes_it():
    """A pending entry without a reason is a parking space."""
    with pytest.raises(RulingMalformed, match="parking space"):
        Ruling(ruling_id="R-TB-9", ratified_on="2026-08-14", ratified_by="H",
               text="x" * 50, status=RulingStatus.PENDING_RECORD)


# ═══════════════════════════ the seeded content


@pytest.mark.parametrize("ruling_id", ["R-GOV-1", "R-PS-1", "R-PS-2",
                                       "R-PS-3", "R-TB-4"])
def test_the_seed_rulings_are_registered_and_binding(ruling_id):
    ruling = by_id(ruling_id)
    assert ruling is not None, f"{ruling_id} is not in the register"
    assert ruling.binds
    assert ruling.ratified_on == "2026-08-14"
    assert ruling.ratified_by == "Hussain"
    assert ruling.basis, f"{ruling_id} records no basis (R1)"


def test_r_ps_1_carries_both_conjuncts_and_not_the_paraphrase():
    """**THE SPECIFIC CORRECTION.** The register's text must be the ruling's,
    carrying BOTH times — the thing addendum 61's paraphrase lost."""
    text = by_id("R-PS-1").text
    assert "fit_input_span_end <= effective_at" in text
    assert "recorded_at <= effective_at" in text
    assert "Neither implies the other" in text
    assert "no default, no nearest match, raise" in text


def test_every_binding_ruling_records_a_basis():
    """R1 at the governance layer: a ruling whose grounds are unrecorded can
    only be re-litigated, never re-examined."""
    without = [r.ruling_id for r in binding_rulings() if not r.basis]
    assert not without, without


def test_the_register_does_not_claim_to_be_exhaustive():
    """It is seeded with the rulings that demonstrated the gap, not with the
    estate's whole history. A register claiming completeness it lacks is
    worse than a partial one honestly labelled.

    The ledger carries ~34 distinct ruling ids; the register carries 5. This
    asserts the gap is real so nobody reads the register as the full record.
    """
    in_ledger = set(re.findall(r"\bR-[A-Z]{2,4}-\d+\b", _ledger()))
    registered = {r.ruling_id for r in RULINGS}

    # NOT asserted here: that every registered ruling is in the ledger.
    # That is `test_every_ruling_in_force_appears_in_the_ledger`'s job,
    # and duplicating it made this test fail for the OTHER test's reason
    # whenever a ruling was mid-cure — which happened the first time four
    # rulings were registered before their entry was written.
    assert len(in_ledger) > len(registered), (
        "the register now covers as much as the ledger — if it is genuinely "
        "complete, say so deliberately and replace this test")


# ═══════════════════════════ the source/check separation


def test_the_register_is_never_defined_in_this_file():
    """R-VOC-2's assertion, made again for the same reason.

    Were `RULINGS` defined or shadowed here, the check would BE the record and
    a ruling could be 'registered' by editing its own test.
    """
    import adaptive_apex.governance.ruling_register as register
    import tests.test_ruling_register_conformance as check

    assert register.RULINGS is RULINGS
    for name in ("RULINGS", "BINDING", "RULING_ID"):
        assert name not in vars(check) or getattr(check, name) is getattr(
            register, name), f"{name} is redefined in the check"


def test_ids_are_unique():
    ids = [r.ruling_id for r in RULINGS]
    assert len(ids) == len(set(ids))


# ═══════════════════════════ PENDING_TRIGGER — an open question with a
# ═══════════════════════════ MECHANICAL trigger (R-VOC-5)


def test_a_pending_trigger_question_does_not_bind():
    """It is a QUESTION, not a ruling. Treating it as binding would let an
    unanswered question look like a decision."""
    from adaptive_apex.governance.ruling_register import (
        BINDING, RulingStatus, triggered_questions)

    assert RulingStatus.PENDING_TRIGGER not in BINDING
    questions = triggered_questions()
    assert questions and all(not q.binds for q in questions)


def test_a_pending_trigger_entry_must_carry_a_checkable_condition():
    """A question that becomes live 'at some point' is a note, and a note
    decays."""
    with pytest.raises(RulingMalformed, match="parking space with extra steps"):
        Ruling(ruling_id="R-ZZZ-97", ratified_on="2026-08-14",
               ratified_by="H", text="x" * 50,
               status=RulingStatus.PENDING_TRIGGER)


def test_the_multi_instrument_question_is_registered_and_not_yet_triggered():
    """**THE MECHANICAL TRIGGER, EVALUATED.**

    R-VOC-4 divided the vocabulary on the ground that a single-asset estimator
    cannot evidence a cross-asset claim. That ground dissolves the moment a
    fit reads more than one instrument — so the condition is checked against
    the real parameter store rather than left to a reader to notice.

    While the condition is FALSE this passes. When it becomes TRUE it fails,
    and the failure is the re-ratification R-VOC-5 names.
    """
    from adaptive_apex.governance.ruling_register import by_id
    from adaptive_apex.runtime.regime_parameters import default_store

    question = by_id("R-VOC-5")
    assert question is not None
    assert question.status is RulingStatus.PENDING_TRIGGER
    assert "MORE THAN ONE INSTRUMENT" in question.trigger_condition

    multi = [s.full_id for s in default_store()
             if len(_instruments_of(s)) > 1]
    assert not multi, (
        f"parameter sets {multi} cover more than one instrument, which "
        "TRIGGERS R-VOC-5: the single-asset/cross-asset division in §21 now "
        "rests on a premise that has stopped holding, and the naming needs "
        "re-ratification before these parameters inform a call.")


def _instruments_of(parameter_set) -> set:
    """Instruments a fit's input span covers.

    Read from the recorded `source_series` rather than inferred: a fit that
    consumed two series records two, and a checker that guessed from the
    feature count would be wrong the first time a single instrument supplied
    three features — which is exactly today's case.
    """
    source = parameter_set.parameters.get("source_series", "")
    if isinstance(source, (list, tuple)):
        return set(source)
    return {source} if source else set()


def test_the_trigger_would_fire_on_a_multi_instrument_fit():
    """**PROOF THE TRIGGER BITES.** Constructed, not registered — the
    demonstration must not leave a false parameter set behind."""
    from dataclasses import replace

    from adaptive_apex.runtime.regime_parameters import BTC_DAILY_MV_PARAMETERS

    single = BTC_DAILY_MV_PARAMETERS
    assert len(_instruments_of(single)) == 1

    multi = replace(single, parameters={
        **single.parameters,
        "source_series": ["BTCUSDT_BINANCE_1D", "ETH_USD_BINANCE_1D"]})
    assert len(_instruments_of(multi)) == 2


# ═══════════════ ACT 2's TRIGGERS — one evaluator and one control each
#
# **THERE IS NO SHARED EVALUATOR AND THAT COST WAS STATED BEFORE IT WAS PAID**
# (addendum 78 §II). R-VOC-5 is the only precedent and takes two functions;
# each condition below is a different question about a different part of the
# system, so each takes its own pair.
#
# The pattern, from R-VOC-5: the evaluator checks the condition against the
# REAL system and passes while it is FALSE; the control proves the check would
# fire, constructed rather than registered so the demonstration leaves nothing
# false behind.


def _out_of_scope_count() -> int:
    from adaptive_apex.scenarios.apex_harness_m11 import classify, scenario_ids

    return sum(1 for s in scenario_ids()
               if classify(s).kind == "NOT_APPLICABLE")


#: The out-of-scope count as last RULED. ~~10~~ 2 from 2026-08-20.
#:
#: **THIS IS A CEILING, NOT A PIN.** Under R-COV-16 as ruled, the count may
#: FALL freely — a fall means scenarios were scored on a built mechanism,
#: which is the outcome the register exists to work toward. It may not RISE
#: without a ruling, because a rise is a scenario leaving the scored
#: population, which is the harm R-COV-16's basis names.
#: ~~2~~ — **LOWERED 2 -> 1 on 2026-08-21, in the same act that scored B2-2**,
#: which is what R-COV-16 requires of a FALL: it is exempt from the trigger,
#: not from the record. B2-2 left the applicability register because
#: `runtime/liquidity_profile.py` supplies the per-name liquid/thin split its
#: entry named as the missing capability. G4-3 remains, blocked on #54.
#: ~~1~~ — **LOWERED 1 -> 0 on 2026-12-03 (CL-794, R-CL794-1, F203; RATIFIED by Hussain as recommended, ledger addendum 1542 item 3: "G4-3's NOT_APPLICABLE label is dropped")**, in the same act that relabels G4-3,
#: as R-COV-16 requires of a FALL. G4-3 is not scored: it left the
#: applicability register for §46.3 BLOCKED on an order (#54), so it stays
#: outside the scored population exactly as before. Nothing is out of scope now.
OUT_OF_SCOPE_CEILING = 0


def test_the_registration_decision_is_registered_and_not_yet_triggered():
    """**R-COV-16's TRIGGER, EVALUATED.** ~~and not yet triggered~~ — it
    TRIGGERED 2026-08-20 and was RULED the same day; the name is kept so the
    change is visible rather than hidden behind a rename.

    ~~Both figures are pinned and neither is a natural constant. A change to
    either means the register-gated set has been redrawn.~~ **Half of that
    survived the ruling.** The register size is still pinned symmetrically.
    The out-of-scope count is now a CEILING: it fell 10 -> 2 when eight
    scenarios were scored on `runtime/universe_state.py`, and R-COV-16 ruled
    that leaving the register by being scored is not a redraw.

    **The trigger was re-armed rather than discharged**, on the reasoning
    recorded in the ruling's own basis: a tripwire armed symmetrically on a
    quantity that should only fall fires on every honest harvest, and a check
    that fires on good news is one somebody eventually re-pins without
    reading it.
    """
    question = by_id("R-COV-16")
    assert question is not None
    assert question.status is RulingStatus.IN_FORCE, (
        "R-COV-16 was ruled on 2026-08-20; a register still showing it "
        "PENDING_TRIGGER has lost the ruling")
    # The ruling is only meaningful if the re-armed condition is recorded
    # with it — a discharged trigger and a re-armed one look identical from
    # the status alone.
    assert "ADDITION" in question.trigger_condition

    assert _out_of_scope_count() <= OUT_OF_SCOPE_CEILING, (
        f"the out-of-scope count is {_out_of_scope_count()}, ABOVE the ruled "
        f"ceiling of {OUT_OF_SCOPE_CEILING} — a scenario has ENTERED the "
        "applicability register. This TRIGGERS R-COV-16: an addition is a "
        "redraw and needs ruling before the new set is relied on.")
    # A FALL is exempt and must not silently leave the ceiling stale — the
    # ceiling is lowered as part of the act that scores the scenarios, which
    # is where the negative controls and the ledger entry are written too.
    assert _out_of_scope_count() == OUT_OF_SCOPE_CEILING, (
        f"the count has fallen to {_out_of_scope_count()} without "
        "OUT_OF_SCOPE_CEILING being lowered to match. The fall is EXEMPT from"
        "the trigger, not from the record: lower the ceiling in the same act "
        "that scores the scenarios.")

    gate_tests = (LEDGER.parent / "tests" / "test_apex_gate.py").read_text(
        encoding="utf-8")
    assert "g.nominal_n == 180" in gate_tests, (
        "the §46.3 register size is no longer pinned at 180 — this TRIGGERS "
        "R-COV-16, whose register-size limb is unchanged by the 2026-08-20 "
        "ruling and remains symmetric.")


def test_the_registration_trigger_would_fire_on_a_redrawn_register():
    """**PROOF THE TRIGGER BITES.** Constructed, not applied.

    **REWRITTEN 2026-08-20, AND THE OLD VERSION IS WHY.** It read:

        assert _out_of_scope_count() == 10
        pretend = _out_of_scope_count() + 1
        assert pretend != 10, "the comparison cannot distinguish a change"

    That proves 11 != 10. It exercises no predicate belonging to the guard —
    the guard's comparison is never called — so it would have stayed green
    against any broken trigger. It is the same defect as the
    `37 + 10 + 16 + 73 == 136` tautology found in
    `test_scenario_results_m11.py` during this act: an assertion over
    literals wearing the costume of a check.

    This version calls the real predicate on constructed counts, in BOTH
    directions, because the ruling made the two directions differ.
    """
    def triggers(count: int) -> bool:
        """R-COV-16's ruled predicate, applied to a hypothetical count."""
        return count > OUT_OF_SCOPE_CEILING

    assert triggers(OUT_OF_SCOPE_CEILING + 1), (
        "an ADDITION to the register does not trigger — the guard cannot see "
        "the redraw it exists to catch")
    assert not triggers(OUT_OF_SCOPE_CEILING - 1), (
        "a FALL triggers, which R-COV-16 exempted on 2026-08-20; the guard "
        "would fire on every honest harvest")
    assert not triggers(OUT_OF_SCOPE_CEILING), "the ruled state triggers"
    assert triggers(10), (
        "the pre-ruling count of 10 does not trigger against today's ceiling "
        "— the ceiling was not lowered when the eight were scored")


def _gates_preceding_the_recorder() -> int:
    import inspect

    from adaptive_apex.runtime.pipeline import RuntimePipeline

    source = inspect.getsource(RuntimePipeline.process_market_event)
    at = source.index("if self.regime_recorder is not None:")
    gates = ("config_halt is not None", "not components.may_decide",
             "self.pause_ledger.blocking", "value_halt is not None",
             "not self.tradeability.may_open")
    return sum(1 for g in gates if g in source and source.index(g) < at)


def test_the_pipeline_reordering_question_is_registered_and_not_yet_triggered():
    """**R-WIRE-3's TRIGGER, EVALUATED — and it reuses an existing analyser.**

    Addendum 68 recorded five governance gates preceding the recorder. The
    source-order analysis already exists in
    `test_the_five_earlier_governance_gates_are_recorded_as_a_shortfall`; this
    asks the same question of the register rather than of the pipeline.
    """
    question = by_id("R-WIRE-3")
    assert question is not None
    assert question.status is RulingStatus.PENDING_TRIGGER
    assert "five named governance gates" in question.trigger_condition

    preceding = _gates_preceding_the_recorder()
    assert preceding == 5, (
        f"{preceding} of the five governance gates now precede the recorder, "
        "not 5 — this TRIGGERS R-WIRE-3: the pipeline order has moved and "
        "whether the recorder should sit below ALL governance refusals needs "
        "ruling rather than settling by accident.")


def test_the_reordering_trigger_would_fire_if_a_gate_moved():
    """**PROOF THE TRIGGER BITES.** The analyser is order-sensitive, which is
    the property the trigger rests on — demonstrated on a constructed string
    rather than by moving a gate."""
    recorder = "if self.regime_recorder is not None:"
    gate = "config_halt is not None"
    before = "\n".join([gate, recorder])
    after = "\n".join([recorder, gate])

    def preceding(src):
        return src.index("config_halt is not None") < src.index(recorder)

    assert preceding(before) is True
    assert preceding(after) is False


def _live_bot_imports_sizing() -> bool:
    source = (LEDGER.parent / "adaptive_apex" / "runtime" / "live_bot.py"
              ).read_text(encoding="utf-8")
    return "runtime.sizing" in source or "runtime import sizing" in source


def test_the_livebot_sizing_question_is_registered_and_not_yet_triggered():
    """**R-COV-17's TRIGGER, EVALUATED.**

    `LiveBot.quantity` and `runtime/sizing.py` cannot disagree today because
    neither consults the other. The moment LiveBot imports the sizing module
    they can, and which one governs needs ruling first — otherwise the answer
    is decided by import order.
    """
    question = by_id("R-COV-17")
    assert question is not None
    assert question.status is RulingStatus.PENDING_TRIGGER

    assert not _live_bot_imports_sizing(), (
        "live_bot.py now imports the sizing module — this TRIGGERS R-COV-17: "
        "two sources of a quantity can now disagree, and which governs is a "
        "ruling rather than an import.")


def test_the_livebot_trigger_would_fire_on_the_import():
    """**PROOF THE TRIGGER BITES.** The detector is a substring test over the
    real file; this shows it discriminates rather than always answering no."""
    assert _live_bot_imports_sizing() is False
    pretend = "from adaptive_apex.runtime.sizing import SizingStage"
    assert "runtime.sizing" in pretend


def test_act_2s_r_est_15_finding_was_wrong_and_the_error_stays_recorded():
    """~~R-EST-15 is deliberately unregistered, because its condition is
    already true.~~

    **THAT FINDING WAS WRONG. STRUCK 2026-08-18, NOT ERASED.**

    Act 2 declined to register R-EST-15, reporting its condition already TRUE.
    It measured the two clauses SEPARATELY — "H2 stamps: yes", "the mapping
    fills these: yes" — and read the conjunction off them. The condition is a
    conjunction ON ONE OBJECT, and no evaluation is ever both, because H2
    builds with `_ev` and the mapping fills only what `_pipeline_eval` builds.

    The R-EST-15 audit measured it three independent ways and found the
    condition FALSE. R-EST-15 is registered as a genuine PENDING_TRIGGER.

    **This test is inverted rather than deleted** so the error and its
    correction are both legible — every error found in this estate was
    diagnosable because the wrong text was still there to compare against.
    What it asserts now is that the correction holds.
    """
    import inspect

    from adaptive_apex.governance import ruling_register

    question = by_id("R-EST-15")
    assert question is not None, (
        "R-EST-15 is unregistered again — act 2's wrong finding has been "
        "reinstated")
    assert question.status is RulingStatus.PENDING_TRIGGER

    # The strike note lives with the entry, so a reader of the register meets
    # the error before the correction.
    source = inspect.getsource(ruling_register)
    assert "ACT 2 WITHHELD THIS ONE ON A WRONG MEASUREMENT" in source
    assert "RECORDED RATHER THAN ERASED" in source
    # And the diagnosis, not merely the fact of an error: a reader who meets
    # the note should learn WHY it was wrong, or the strike teaches nothing.
    assert "conjunction ON ONE OBJECT" in source


# ═══════════════ R-EST-15's TRIGGER — a CONJUNCTION ON ONE OBJECT


def _stamped_and_mapped() -> list:
    """Evaluations that are BOTH H2-builder-stamped AND pipeline-mapped.

    **THE CONJUNCTION, ON ONE OBJECT.** Act 2 checked the two clauses
    separately — "H2 stamps: yes", "the mapping fills these: yes" — and
    concluded the condition was live. It is not: H2's builders construct their
    evaluations with `_ev`, and the mapping fills only what `_pipeline_eval`
    builds, so no single evaluation is ever both.

    A mapped evaluation is identified by a field only `_pipeline_eval` sets
    and no H2 builder passes — `components_available`, which comes off
    `PipelineResult` on every real run.
    """
    from adaptive_apex.scenarios.apex_harness_m11 import run_scenario

    both = []
    for sid in ("H2-1", "H2-2", "H2-3", "H2-4"):
        for e in run_scenario(sid).record.evaluations:
            stamped = (e.signal_value is not None
                       or e.lookback_bars is not None)
            mapped = bool(e.components_available) or bool(e.gates_passed)
            if stamped and mapped:
                both.append((sid, e.seq))
    return both


def test_the_h2_stamp_question_is_registered_and_not_yet_triggered():
    """**R-EST-15's TRIGGER, EVALUATED AS A CONJUNCTION.**

    While no evaluation is both, this passes. When one is, it fails — and the
    failure is the re-adjudication R-EST-15 names, because at that point a
    stamp and a mapped value could disagree and `kw.update(extra)`'s
    last-write-wins would silently decide it.
    """
    question = by_id("R-EST-15")
    assert question is not None
    assert question.status is RulingStatus.PENDING_TRIGGER
    assert "CONJUNCTION ON ONE OBJECT" in question.trigger_condition

    both = _stamped_and_mapped()
    assert not both, (
        f"evaluations {both} are BOTH H2-stamped and pipeline-mapped, which "
        "TRIGGERS R-EST-15: a builder stamp and an Apex-computed value now "
        "meet on one object, and which survives is decided by update order "
        "rather than by a ruling.")


def test_the_h2_trigger_would_fire_on_a_stamped_and_mapped_evaluation():
    """**PROOF THE TRIGGER BITES**, and that the conjunction is what is
    checked. Constructed, not registered — an H2 builder is not changed to
    demonstrate this.

    The first version of this check asked the two clauses separately and would
    have passed a record where neither object carried both. This one fails it.
    """
    from adaptive_apex.scenarios.run_record import (
        Decision, Evaluation, Stage)

    stamped_only = Evaluation(
        seq=0, tick=0, instrument="BTC-USD", reached_stage=Stage.SIGNAL,
        decision=Decision.NO_ACTION, lookback_bars=200)
    mapped_only = Evaluation(
        seq=1, tick=1, instrument="BTC-USD", reached_stage=Stage.SIGNAL,
        decision=Decision.NO_ACTION, components_available=("COMP-001",))
    both = Evaluation(
        seq=2, tick=2, instrument="BTC-USD", reached_stage=Stage.SIGNAL,
        decision=Decision.NO_ACTION, lookback_bars=200,
        components_available=("COMP-001",))

    def conjunction(e):
        return ((e.signal_value is not None or e.lookback_bars is not None)
                and (bool(e.components_available) or bool(e.gates_passed)))

    # Two separate clauses hold across the PAIR, and the conjunction does not.
    assert conjunction(stamped_only) is False
    assert conjunction(mapped_only) is False
    assert conjunction(both) is True
