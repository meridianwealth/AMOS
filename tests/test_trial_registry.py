"""The trial registry: every refusal, because the refusals ARE the mechanism.

A registry that only records was measured in the clinical literature and found
to leak — 28.3% selective outcome reporting even under mandatory prospective
registration. So the tests that matter here are the ones asserting what the
registry REFUSES, not what it stores.
"""

from __future__ import annotations

import pytest

from adaptive_apex.research.trial_registry import (
    MIN_BASIS_LENGTH, RECORD_FIELDS, Trial, TrialRegistryMisuse, TrialType,
    count, read, register, resolve, unresolved)

BASIS = "pre-registered from the family convention, E15a breakout 20/10"


def _trial(tid="T1", **kw):
    kw.setdefault("date", "2026-08-27")
    kw.setdefault("trial_type", TrialType.EPISODE)
    kw.setdefault("basis", BASIS)
    return Trial(trial_id=tid, **kw)


@pytest.fixture
def log(tmp_path):
    return tmp_path / "trials.jsonl"


# ------------------------------------------------- registration comes first

def test_a_registration_carrying_its_own_result_is_refused(log):
    """**THE CENTRAL REFUSAL.** A trial arriving with its answer already
    attached is indistinguishable from a result being announced after the
    fact, which is the reporting bias the deflation exists to price."""
    with pytest.raises(TrialRegistryMisuse, match="BEFORE its answer is known"):
        register(log, _trial(result_summary="SR 1.4, passed"))


def test_a_resolution_naming_an_unregistered_trial_is_refused(log):
    """There must be no path that creates a trial and fills its answer in one
    act, because that path is how an unregistered result enters the pool."""
    with pytest.raises(TrialRegistryMisuse, match="never registered"):
        resolve(log, "T-GHOST", result_summary="SR 1.4", date="2026-08-27")


def test_a_trial_cannot_be_resolved_twice(log):
    register(log, _trial())
    resolve(log, "T1", result_summary="no measurable edge", date="2026-08-27")
    with pytest.raises(TrialRegistryMisuse, match="already resolved"):
        resolve(log, "T1", result_summary="actually it passed", date="2026-08-28")


def test_an_id_cannot_be_registered_twice(log):
    register(log, _trial())
    with pytest.raises(TrialRegistryMisuse, match="already registered"):
        register(log, _trial(basis="a different reason entirely, stated at length"))


def test_an_empty_result_is_not_a_resolution(log):
    """'No measurable edge' is an answer. A blank is a missing row, and the
    difference is whether the trial counts."""
    register(log, _trial())
    with pytest.raises(TrialRegistryMisuse, match="not a resolution"):
        resolve(log, "T1", result_summary="   ", date="2026-08-27")


# ----------------------------------------------------- uninformative fields

@pytest.mark.parametrize("basis", ["", "   ", "test", "n/a", "see notes"])
def test_an_uninformative_basis_is_refused(log, basis):
    """The ICMJE's own failure mode is not only a missing field but one
    'containing uninformative information'. A floor on effort, not on truth."""
    with pytest.raises(TrialRegistryMisuse, match="basis is shorter"):
        register(log, _trial(basis=basis))


def test_a_trial_without_an_id_or_a_date_is_refused(log):
    with pytest.raises(TrialRegistryMisuse, match="without an id"):
        register(log, _trial(tid="  "))
    with pytest.raises(TrialRegistryMisuse, match="without a date"):
        register(log, _trial(date=""))


def test_a_free_text_trial_type_is_refused(log):
    """The hurdle is computed from the closed list, so a free-text kind would
    be a trial nothing counts."""
    with pytest.raises(TrialRegistryMisuse, match="must be a TrialType"):
        register(log, _trial(trial_type="a new kind of thing"))


# ------------------------------------------------------- the append-only log

def test_resolution_appends_and_never_mutates_the_registration(log):
    register(log, _trial())
    resolve(log, "T1", result_summary="SR 0.2, killed at KC4", date="2026-08-28")

    lines = log.read_text(encoding="utf-8").strip().split("\n")
    assert len(lines) == 2, "resolution must APPEND; the registration row stays"
    assert '"REGISTERED"' in lines[0]
    assert '"RESOLVED"' in lines[1]
    assert '"result_summary": null' in lines[0], (
        "the registration row must still show it was registered without an "
        "answer — that is the evidence the ordering was honoured")


def test_every_row_carries_every_field(log):
    """Every row written on this code carries every field of the record's
    CURRENT version — `RECORD_FIELDS_V2`, version 1 plus `route` (F05 /
    CL-43, 2026-10-17). Version 1's set is a strict subset, so a reader of a
    version 1 row still finds every question it asked; `route` absent means
    "written before version 2", read by key presence and never as None."""
    register(log, _trial())
    import json
    from adaptive_apex.research.trial_registry import (RECORD_FIELDS_V2,
                                                       RECORD_FIELDS_V3)
    row = json.loads(log.read_text(encoding="utf-8").splitlines()[0])
    # ~~assert set(row) == set(RECORD_FIELDS_V2)~~ *(struck 2026-11-17, F12 /
    # CL-783: the CURRENT version is now V3, V2 plus `w_form`, added exactly as
    # `route` was; V2's checks below stand unchanged)*
    assert set(row) == set(RECORD_FIELDS_V3), (
        "a field absent from a row is a question never asked, and must be "
        "distinguishable from an answer of None")
    assert set(RECORD_FIELDS) < set(RECORD_FIELDS_V2) < set(RECORD_FIELDS_V3)
    assert RECORD_FIELDS_V2[-1] == "route" and len(RECORD_FIELDS_V2) == len(RECORD_FIELDS) + 1
    assert RECORD_FIELDS_V3 == RECORD_FIELDS_V2 + ("w_form",)


def test_a_row_missing_a_field_is_refused_on_read(log):
    log.write_text('{"trial_id": "T1", "date": "2026-08-27"}\n', encoding="utf-8")
    with pytest.raises(TrialRegistryMisuse, match="is missing"):
        read(log)


def test_reading_a_missing_file_is_an_empty_pool_not_an_error(tmp_path):
    assert read(tmp_path / "nothing.jsonl") == ()
    assert count(tmp_path / "nothing.jsonl") == 0


# ------------------------------------------------------- retrospective rows

def test_a_retrospective_registration_is_branded_and_cannot_pass_as_prospective(log):
    """**THE HONEST ROUTE FOR EVIDENCE THAT PREDATES THE REGISTRY.** The 136
    measurements consumed looks at the data whether or not anything recorded
    them, so excluding them understates the pool — but folding them in as
    prospective would claim an ordering that did not happen."""
    from adaptive_apex.research.trial_registry import register_retrospectively

    t = register_retrospectively(
        log, _trial("OLD1", result_summary="SR 0.03, killed at KC4"))
    assert t.retrospective is True

    (folded,) = read(log)
    assert folded.retrospective is True
    assert '"REGISTERED_RETROSPECTIVELY"' in log.read_text(encoding="utf-8")


def test_a_retrospective_registration_without_a_result_is_refused(log):
    """This path exists for evidence that already exists. A retrospective row
    with no answer is just an unregistered trial with a late row."""
    from adaptive_apex.research.trial_registry import register_retrospectively

    with pytest.raises(TrialRegistryMisuse, match="no result"):
        register_retrospectively(log, _trial("OLD1"))


def test_retrospective_rows_count_toward_the_pool(log):
    """They consumed looks at the data. Excluding them is the selective
    reporting the registry exists to prevent, one level up."""
    from adaptive_apex.research.trial_registry import register_retrospectively

    register(log, _trial("NEW1"))
    register_retrospectively(log, _trial("OLD1", result_summary="killed"))
    assert count(log) == 2


def test_the_prospective_fraction_says_how_much_the_registry_is_buying(log):
    """A pool that is entirely retrospective has the fields without the
    guarantee: honest about COUNT, silent about SELECTION."""
    from adaptive_apex.research.trial_registry import (
        prospective_fraction, register_retrospectively)

    assert prospective_fraction(log) is None, "empty pool is not a measured zero"

    register_retrospectively(log, _trial("OLD1", result_summary="killed"))
    assert prospective_fraction(log) == 0.0

    register(log, _trial("NEW1"))
    assert prospective_fraction(log) == pytest.approx(0.5)


# ------------------------------------------------------------- what it counts

def test_the_count_includes_unresolved_trials(log):
    """**A trial that produced nothing still consumed a look at the data.**
    Excluding it is precisely the selective reporting this exists to prevent."""
    register(log, _trial("T1"))
    register(log, _trial("T2"))
    resolve(log, "T1", result_summary="killed at KC4", date="2026-08-28")

    assert count(log) == 2, "the unresolved trial must still count"
    assert len(unresolved(log)) == 1


def test_the_count_can_be_taken_per_type(log):
    register(log, _trial("T1", trial_type=TrialType.EPISODE))
    register(log, _trial("T2", trial_type=TrialType.SWEEP_VARIANT))
    register(log, _trial("T3", trial_type=TrialType.SWEEP_VARIANT))

    assert count(log, trial_type=TrialType.SWEEP_VARIANT) == 2
    assert count(log, trial_type=TrialType.PHASE_RE_RULING) == 0


def test_all_six_ratified_types_are_present_and_no_more():
    """A seventh member would silently change every score the estate has
    produced, because the deflation hurdle is computed from this list."""
    assert {t.value for t in TrialType} == {
        "episode", "sweep variant", "pilot adjustment",
        "estimator config", "phase re-ruling", "held-out batch"}


def test_the_four_non_backtest_types_are_countable(log):
    """R-CL-17 counts re-rulings, R-CL-19 counts estimator configs, R-CL-18
    counts held-out batches. A registry that counted only backtests would let
    the system tune its own thresholds for free."""
    for i, kind in enumerate((TrialType.PILOT_ADJUSTMENT,
                              TrialType.ESTIMATOR_CONFIG,
                              TrialType.PHASE_RE_RULING,
                              TrialType.HELD_OUT_BATCH)):
        register(log, _trial(f"T{i}", trial_type=kind))
    assert count(log) == 4


def test_the_registry_is_deterministic_and_reads_back_what_was_written(log):
    """*Dated note 2026-10-09 (F06, CL-55):* the fixture's label was the bare
    state ``"VOLATILE_ADVANCE"``, which `register` now refuses — a label must
    be the canonical FILTERED-<n> composition, naming its labeller, so a
    hindsight label cannot enter the slot. The claim tested here (what is written reads back, twice
    identically) is unchanged; only the fixture takes the enforced form."""
    label = "FILTERED-1 30 bars: VOLATILE_ADVANCE 30"
    register(log, _trial("T1", strategy_id="S023", family="breakout",
                         instrument_bar_size="SPY 1d",
                         regime_label=label))
    resolve(log, "T1", result_summary="SR 0.31", date="2026-08-28")

    (t,) = read(log)
    assert t.strategy_id == "S023"
    assert t.family == "breakout"
    assert t.instrument_bar_size == "SPY 1d"
    assert t.regime_label == label
    assert t.result_summary == "SR 0.31"
    assert t.is_resolved
    assert read(log) == read(log)
