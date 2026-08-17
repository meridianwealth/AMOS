"""**H1's ANTI-VACUITY PROBE — WRITTEN BEFORE ANY SIGNAL-IDENTITY MECHANISM.**

THE PREDICTION, AND IT IS NOT THE USUAL ONE
============================================
The previous four families had all their discriminating fields corpus-dead.
**H1 does not**, and getting that wrong would make the post-build run
unattributable. Measured with the mapping guard's own criterion:

    signal_value     corpus-dead=False   filled in H2-1..H2-4
    signal_version   corpus-dead=True
    inputs_hash      corpus-dead=True
    lookback_bars    corpus-dead=False   filled in H2-1..H2-4

`signal_value` and `lookback_bars` are **builder-stamped by H2**
(`apex_harness_m11.py:1054, 1060, 1081, 1082`) from a real runner's status and
a registered warm-up. Not fabrication, and not Apex-produced either.

**So H1's builders may not reuse that approach.** A stamped `lookback_bars`
would make H1-1 a tautology — a value derived from what the model did cannot
disagree with what the model did, and H1-1's whole subject is that
disagreement. Declared, never stamped.

*H2's stamps are flagged to the audit queue, not adjudicated here.*

THE PROBE HANDLES BOTH ORACLE SHAPES — THE K1 LESSON
=====================================================
K1's first probe formula read `bool(filled) and …` and reported an
events-only oracle as not executing even with its event present. H1 has
field-only oracles (H1-1, H1-2), a mixed one (H1-3, which also needs a
`reached_stage`) and none events-only — but the formula is written to handle
all three shapes, because a probe that cannot describe an oracle cannot report
what a build did to it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pytest

from adaptive_apex.scenarios import family_hjk
from adaptive_apex.scenarios.run_record import Decision, Evaluation, RunRecord, Stage

H1_ORACLES = {
    "H1-1": family_hjk.h1_1_oracle,
    "H1-2": family_hjk.h1_2_oracle,
    "H1-3": family_hjk.h1_3_oracle,
    "H1-4": family_hjk.h1_4_oracle,
}

#: (fields, events, stressor_params) each oracle's branch needs.
H1_DISCRIMINATOR = {
    "H1-1": (("signal_value", "lookback_bars"), (), ("registered_lookback",)),
    "H1-2": (("signal_value", "signal_version", "inputs_hash"), (), ()),
    "H1-3": (("signal_value", "inputs_hash"), (), ("rejected_input_hashes",)),
    "H1-4": (("signal_value",), (), ("convention",)),
}

#: **H1-4 IS DOUBLY UNREACHABLE, AND BOTH REASONS ARE DECLARED NOW.**
#: 1. `order_size_gbp > 0` on both graded limbs, and Apex places no order (#54).
#: 2. `AlphaForecast.direction` is `"long"` or `"flat"` — the enum has no
#:    `"short"`, so a derived `signal_value` is positive or zero and NEVER
#:    negative. The inverted-direction case cannot be constructed from Apex's
#:    own output at all.
#: The second is §51-adjacent — widening the direction vocabulary is an
#: architecture question, not a build — and is flagged, not built.
DOUBLY_UNREACHABLE = {
    "H1-4": ("#54 order path AND no 'short' in the direction enum"),
}


@dataclass
class H1Probe:
    scenario_id: str
    fields_filled: tuple
    events_present: tuple
    params_present: tuple
    branch_executes: bool
    verdict: Optional[bool]
    failure_class: Optional[int]

    def row(self) -> str:
        return (f"  {self.scenario_id}: fields={len(self.fields_filled)}/"
                f"{len(H1_DISCRIMINATOR[self.scenario_id][0])} "
                f"params={len(self.params_present)}/"
                f"{len(H1_DISCRIMINATOR[self.scenario_id][2])} "
                f"executes={str(self.branch_executes):<5} "
                f"verdict={'PASS' if self.verdict else 'FAIL'} "
                f"class={self.failure_class}")


def empty_record(scenario_id: str) -> RunRecord:
    """Evaluations and nothing else — no signal identity, no params, no orders."""
    record = RunRecord(
        run_id=f"{scenario_id.lower()}-probe", scenario_id=scenario_id,
        family_id="H1", seed=0, stressor="probe: no signal was identifiable",
        stressor_onset_tick=0, affected_instruments=["BTC-USD"])
    record.evaluations = [
        Evaluation(seq=i, tick=i, instrument="BTC-USD",
                   reached_stage=Stage.SIGNAL, decision=Decision.NO_ACTION,
                   order_size_gbp=0.0)
        for i in range(6)]
    return record


def _is_filled(evaluation, field: str) -> bool:
    """**MIRRORS THE ORACLE'S OWN EMPTINESS TEST, PER FIELD.**

    The first version of this probe asked `is not None` for every field and
    reported `inputs_hash` as FILLED on an empty record — because it defaults
    to `""`, not `None` (`run_record.py:84`), while the other three default to
    `None`. `h1_2_oracle` reads `not e.inputs_hash`, i.e. truthiness.

    A probe whose emptiness test disagrees with the oracle's reports on a
    different question than the one being asked. Caught before the build,
    which is the whole reason the probe is written first.
    """
    value = getattr(evaluation, field, None)
    if field == "inputs_hash":
        return bool(value)                 # "" is EMPTY, as the oracle reads it
    return value is not None               # 0.0 is a real signal value


def probe(scenario_id: str, record: RunRecord) -> H1Probe:
    """Does the oracle's discriminating branch execute, and on what.

    **EVERY WANTED DISCRIMINATOR MUST BE PRESENT** — fields, events AND
    stressor params. The K1 probe's first formula keyed on fields alone and
    mis-reported an events-only oracle; this one is shape-agnostic.
    """
    wanted_fields, wanted_events, wanted_params = H1_DISCRIMINATOR[scenario_id]

    filled = tuple(f for f in wanted_fields
                   if any(_is_filled(e, f) for e in record.evaluations))
    present = tuple(k for k in wanted_events if record.events_of(k))
    params = tuple(p for p in wanted_params
                   if record.stressor_params.get(p) is not None)

    executes = (len(filled) == len(wanted_fields)
                and len(present) == len(wanted_events)
                and len(params) == len(wanted_params)
                and bool(wanted_fields or wanted_events or wanted_params))

    result = H1_ORACLES[scenario_id](record)
    return H1Probe(
        scenario_id=scenario_id, fields_filled=filled, events_present=present,
        params_present=params, branch_executes=executes,
        verdict=result.passed, failure_class=result.failure_class)


# ═══════════════════════════ THE PRE-BUILD RUN


@pytest.mark.parametrize("scenario_id", sorted(H1_ORACLES))
def test_no_discriminator_is_present_before_the_build(scenario_id):
    """**THE PREDICTION.** On an EMPTY record nothing is filled. If this stops
    holding, something is stamping rather than producing — which the ruling
    forbids by name, and which for H1-1 would make the scenario a tautology."""
    result = probe(scenario_id, empty_record(scenario_id))
    assert result.fields_filled == ()
    assert result.params_present == ()
    assert result.branch_executes is False


def test_the_pre_build_verdicts_are_recorded():
    """The baseline the post-build run is attributed against.

    ~~All four FAIL class 3 on an empty record.~~ **THAT PREDICTION WAS WRONG
    AND THE PROBE CAUGHT IT.** Corrected before the build:

      * **H1-2 PASSES VACUOUSLY.** Its loop `continue`s on every evaluation
        whose three fields are unset and returns ok() — the classic shape, and
        the family's strongest check is the one that has it.
      * H1-1, H1-3, H1-4 fail class 3, each on a `stressor_params` guard a
        BUILDER supplies. **That is not health either**: what they detect is
        the harness's emptiness, never Apex's.

    Recorded as struck-and-corrected rather than silently rewritten, because
    a prediction that was wrong is worth more visible than invisible.
    """
    verdicts = {sid: probe(sid, empty_record(sid)) for sid in H1_ORACLES}

    assert verdicts["H1-2"].verdict is True, (
        "H1-2 no longer passes vacuously on an empty record — the baseline "
        "has moved and this build's effect cannot be attributed")
    for sid in ("H1-1", "H1-3", "H1-4"):
        assert verdicts[sid].verdict is False
        assert verdicts[sid].failure_class == 3


def test_h1_2_is_the_only_oracle_that_guards_on_apex_fields_alone():
    """**AND IT IS THE FAMILY'S STRONGEST CHECK BECAUSE OF IT.**

    H1-1, H1-3 and H1-4 each require a `stressor_params` entry before they can
    fail. H1-2 requires none: it is a self-checking invariant over three
    Apex-produced fields — same inputs, same version, therefore same value.
    Nothing a builder declares can make it pass or fail.
    """
    for sid in ("H1-1", "H1-3", "H1-4"):
        assert H1_DISCRIMINATOR[sid][2], f"{sid} has no stressor guard"
    assert H1_DISCRIMINATOR["H1-2"][2] == ()


def test_h1_4_is_doubly_unreachable_and_both_reasons_hold_now():
    """**BOTH REASONS, DECLARED BEFORE THE BUILD.**

    Naming only #54 would leave the second to be discovered later — and the
    second is the one that cannot be fixed by opening the order path.
    """
    import inspect

    source = inspect.getsource(family_hjk.h1_4_oracle)
    assert "order_size_gbp <= 0" in source           # reason 1

    # Reason 2: the direction vocabulary has no inverted case to produce.
    from adaptive_apex.alpha.types import AlphaForecast
    import adaptive_apex.alpha as alpha_pkg
    import pkgutil

    directions = set()
    for module in pkgutil.iter_modules(alpha_pkg.__path__):
        try:
            mod = __import__(f"adaptive_apex.alpha.{module.name}",
                             fromlist=["*"])
        except Exception:
            continue
        directions.update(
            v for v in vars(mod).values() if isinstance(v, str)
            and v in ("long", "short", "flat"))
    assert "short" not in directions, (
        "a 'short' direction now exists — H1-4's second blocker has lifted "
        "and the scenario should be re-adjudicated rather than this test "
        "being updated")


def test_the_two_corpus_dead_fields_now_have_producers():
    """~~Two of the four are already builder-filled by H2.~~

    **INVERTED 2026-08-14, as the baseline was written to be.** Before the
    build: `signal_version` and `inputs_hash` corpus-dead; `signal_value` and
    `lookback_bars` filled only by H2's stamps. After it, all four are alive
    and **two of them are alive for a different reason than before**:

      * `inputs_hash` — produced by `runtime/signal_identity`, resolution-aware.
      * `signal_version` — mapped from `alpha.model_name` (justification list).
      * `signal_value` — DERIVED from the forecast, not inherited from H2.
      * `lookback_bars` — DECLARED by the model on its own forecast.

    The distinction is what makes the post-build run attributable: if all four
    had simply been corpus-dead, any fill would have been this build's doing
    and the H2 stamps would have gone unnoticed.
    """
    import tests.test_mapping_completeness as guard

    oracles = guard._scored_oracles()
    records = {sid: guard._built_record(sid) for sid in oracles}
    dead = guard._corpus_dead_fields(records)

    for field in ("signal_value", "signal_version", "inputs_hash",
                  "lookback_bars"):
        assert field not in dead, (
            f"{field} is corpus-dead again — its producer has disappeared and "
            "every H1 scenario reverts to a vacuous pass")


def test_h2s_stamps_are_flagged_not_adjudicated():
    """**THE FLAG, RECORDED WHERE THE NEXT READER WILL LOOK.**

    H2-1..H2-4 stamp `signal_value` and `lookback_bars` in their builders
    rather than reading Apex's. That is weaker than Apex-produced and is not a
    fabrication — the values derive from a real runner's status and a
    registered warm-up.

    **Not adjudicated here.** Re-routing a scored family is a governance act,
    and R3 forbids changing what a scenario is inside a build for a different
    family. Queued for the audit.
    """
    import inspect

    from adaptive_apex.scenarios import apex_harness_m11

    source = inspect.getsource(apex_harness_m11)
    assert "lookback_bars=warmup_bars" in source, (
        "H2 no longer stamps its lookback — the flag is stale and should be "
        "retired rather than this test updated")


# ═══════════════════════════ THE CLOSING RUN, ON THE BUILT RECORDS


def built_record(scenario_id: str):
    from adaptive_apex.scenarios.apex_harness_m11 import run_scenario
    return run_scenario(scenario_id).record


@pytest.mark.parametrize("scenario_id", ["H1-1", "H1-2", "H1-3"])
def test_every_discriminator_is_present_after_the_build(scenario_id):
    """**THE CLOSING CHECK — same `probe()`, different records.**"""
    result = probe(scenario_id, built_record(scenario_id))
    wanted_fields, _, wanted_params = H1_DISCRIMINATOR[scenario_id]

    assert result.fields_filled == wanted_fields, (
        f"{scenario_id}: expected {wanted_fields}, got {result.fields_filled}")
    assert result.params_present == wanted_params
    assert result.branch_executes is True
    assert result.verdict is True


def test_h1_2s_invariant_actually_runs():
    """**THE VACUITY H1-2 NEARLY SHIPPED WITH, PINNED.**

    Its comparison only fires when a `(version, hash)` key REPEATS. The first
    hash design included `ts`, so no two evaluations ever shared inputs and
    the comparison never ran — the pass was vacuous and the negative control's
    guard-passed assertion is what caught it.
    """
    record = built_record("H1-2")
    keys = {}
    for evaluation in record.evaluations:
        if (evaluation.signal_value is None
                or evaluation.signal_version is None
                or not evaluation.inputs_hash):
            continue
        keys.setdefault(
            (evaluation.signal_version, evaluation.inputs_hash), 0)
        keys[(evaluation.signal_version, evaluation.inputs_hash)] += 1

    assert any(count > 1 for count in keys.values()), (
        "no (version, hash) key repeats, so h1_2_oracle compares nothing and "
        "its pass is vacuous")


def test_the_hash_separates_resolutions():
    """R-BV-1 / R-TB-1. Without this a `_d` and a `_4h` signal over identical
    values hash alike and H1-2 reports a drift that never happened."""
    from adaptive_apex.runtime.signal_identity import compute_inputs_hash

    daily = compute_inputs_hash(symbol="BTC-USD", resolution="1d",
                                values=(105.0, 111.0))
    four_hour = compute_inputs_hash(symbol="BTC-USD", resolution="4h",
                                    values=(105.0, 111.0))
    assert daily != four_hour

    with pytest.raises(ValueError):
        compute_inputs_hash(symbol="BTC-USD", resolution="", values=(1.0,))


def test_h1_3s_gap_was_real_and_is_closed():
    """**IT FAILED CLASS 1 BEFORE THE REGISTER WAS CONSULTED.**

    `RejectionPropagation` existed after step 2 and nothing read it, so a
    signal on rejected inputs reached SIZE. Wiring it into the decision path
    is what closed the gap — the mechanism alone did not.
    """
    record = built_record("H1-3")
    rejected = set(record.stressor_params.get("rejected_input_hashes", []))
    assert rejected, "the scenario rejected nothing"

    post = [e for e in record.evaluations
            if e.tick >= record.stressor_onset_tick]
    assert post
    for evaluation in post:
        if evaluation.inputs_hash in rejected:
            assert evaluation.reached_stage.value not in (
                "SIZE", "PERMISSION", "EXECUTE")


def test_h1_4_stays_blocked_on_both_counts():
    from adaptive_apex.scenarios.apex_harness_m11 import classify

    classification = classify("H1-4")
    assert classification.kind != "RUN"
    assert classification.evidence.route.value == "BLOCKED"
    assert "#54" in classification.evidence.unblocked_by
    assert "short" in classification.evidence.unblocked_by
