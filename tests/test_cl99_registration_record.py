"""F24 / CL-99: ARCH-06 §18's four registration fields are recorded with the batch.

THE GAP. The creation loop registered every held-out batch in the trial pool
before its holdout statistic, and the registration carried none of §18's four
fields. `governance/hypothesis_registry.py`, the instrument for that rule, was
reached by nothing.

What the mechanism does that these checks do not require: it states the
annualised Sharpe the planned window could detect, at one hypothesis and at
the pool's nominal count, so a reader sees how weak a creation batch is
without an effect size having been registered.

Every test plants its own pool directory under `tmp_path`. None reads a live
store.
"""
from __future__ import annotations

import json
import math

import pytest

import scripts.loop_background as lb
from adaptive_apex.governance import hypothesis_registry as hr
from adaptive_apex.research import registration_record as rr
from adaptive_apex.research import sesoi

FOUR = hr.REQUIRED_FIELDS


def _row(**over):
    base = dict(trial_id="BG-S-1", registered_on="2026-11-20",
                pool_date="2026-11-18", family="trend",
                instrument_bar_size="AMD.US 1d", planned_holdout_bars=504,
                bars_per_year=252, pool_trials_before=1000,
                mechanism="time_series", mechanism_version="mech-v8")
    base.update(over)
    return rr.build(**base)


# ---- the record itself ----------------------------------------------------
def test_every_one_of_the_four_fields_is_stated_never_absent():
    row = _row()
    for name in FOUR:
        f = row[name]
        assert f["state"] in ("POPULATED", "UNKNOWABLE")
        if f["state"] == "POPULATED":
            assert f["value"] is not None
        else:
            assert f["null_kind"] and f["reason"].strip()


def test_the_count_and_the_planned_bars_are_populated_from_the_callers_figures():
    row = _row(planned_holdout_bars=300, pool_trials_before=77)
    assert row["effective_n_planned"]["value"] == 300.0
    assert "UPPER BOUND" in row["effective_n_planned"]["basis"]
    assert row["k_eff_at_registration"]["value"] == 77.0
    assert "nominal" in row["k_eff_at_registration"]["basis"]


def test_the_power_null_permits_a_claim():
    """Replaces test_the_two_nulls_are_opposite_kinds (F243 / CL-910): the
    threshold is no longer null since R-CL99-3 was RULED (ledger 5ab8e3db);
    the power's null is unchanged while R-CL99-1 is open."""
    row = _row()
    assert row["detection_power"]["null_kind"] == hr.NullKind.PERMITS_A_CLAIM.value


# ---- F243 / CL-910: R-CL99-3 RULED, "yes for cl99-3" (ledger 5ab8e3db) ------
def test_the_threshold_box_records_the_ruled_level_with_the_count():
    from adaptive_apex.research.hansen_spa import KC4_SIGNIFICANCE_LEVEL
    row = _row(pool_trials_before=7188)
    t = row["deflated_threshold"]
    assert t["state"] == "POPULATED"
    assert t["value"] == KC4_SIGNIFICANCE_LEVEL == 0.05
    assert t["ruled"] is True and t["applied"] is False
    assert t["count_at_registration"] == 7188
    assert "R-KILL-1" in t["basis"] and "RULED, not applied" in t["basis"]
    assert row["version"] == 2


def test_the_count_implied_z_is_fix4s_two_sided_bonferroni_at_the_count():
    from adaptive_apex.research.detectability import two_sided_bonferroni_t
    for k, z in ((7188, 4.50), (237064, 5.19)):     # R-CL910 section 3b's figures
        row = _row(pool_trials_before=k)
        c = row["count_implied_z"]
        assert c["value"] == pytest.approx(two_sided_bonferroni_t(k))
        assert round(c["value"], 2) == z
        assert c["hypotheses"] == k and c["decides"] is False
        assert "deflation that count implies" in c["basis"]


def test_a_larger_count_implies_a_stricter_z_and_the_level_does_not_move():
    small, large = _row(pool_trials_before=10), _row(pool_trials_before=100000)
    assert large["count_implied_z"]["value"] > small["count_implied_z"]["value"]
    assert large["deflated_threshold"]["value"] == small["deflated_threshold"]["value"]


def test_the_first_batch_reads_its_count_as_one_hypothesis_and_says_so():
    row = _row(pool_trials_before=0)
    c = row["count_implied_z"]
    assert c["hypotheses"] == 1
    assert c["value"] == pytest.approx(1.959963984540054)
    assert "read as one hypothesis" in c["basis"]
    assert "read as one hypothesis" not in _row(pool_trials_before=5)["count_implied_z"]["basis"]


def test_no_power_reads_unmeasured_and_never_confirmatory():
    row = _row()
    assert row["label"] == sesoi.UNMEASURED
    assert row["label"] != sesoi.CONFIRMATORY
    assert row["fully_populated"] is False
    assert row["gates"] is False


def test_detectable_effect_is_the_estates_own_power_arithmetic_inverted():
    years = 2.0
    for k in (1, 1001):
        effect = rr.detectable_effect(years, k)
        assert sesoi.power_at(effect, years, k) == pytest.approx(sesoi.POWER_BAR, abs=1e-9)
    row = _row()
    assert row["planned_years"] == 2.0
    assert row["detectable_effect"]["at_one_hypothesis"] == pytest.approx(
        rr.detectable_effect(2.0, 1))
    assert (row["detectable_effect"]["at_nominal_count"]
            > row["detectable_effect"]["at_one_hypothesis"])


def test_a_longer_window_detects_a_smaller_effect():
    assert rr.detectable_effect(4.0, 1) < rr.detectable_effect(1.0, 1)
    assert rr.detectable_effect(0.0, 1) is None


def test_build_is_pure():
    assert _row() == _row()


@pytest.mark.parametrize("over", [
    {"planned_holdout_bars": -1}, {"pool_trials_before": 1.5},
    {"bars_per_year": 0}, {"planned_holdout_bars": True},
    {"trial_id": " "}, {"registered_on": ""}, {"pool_date": ""}])
def test_a_figure_that_cannot_be_a_count_is_refused_not_guessed(over):
    with pytest.raises(rr.RegistrationRecordMisuse):
        _row(**over)


def test_append_and_read_round_trip_and_a_torn_line_is_skipped(tmp_path):
    path = tmp_path / "trials" / rr.DEFAULT_BASENAME
    rr.append(path, _row(trial_id="BG-A"))
    with open(path, "a", encoding="utf-8") as fh:
        fh.write('{"trial_id": "BG-TORN", "version"\n')
    rr.append(path, _row(trial_id="BG-B"))
    assert [r["trial_id"] for r in rr.rows(path)] == ["BG-A", "BG-B"]
    assert rr.summary(path) == {"registrations": 2,
                                "labels": {sesoi.UNMEASURED: 2},
                                "fully_populated": 0}


def test_append_refuses_a_row_it_did_not_build(tmp_path):
    with pytest.raises(rr.RegistrationRecordMisuse):
        rr.append(tmp_path / "x.jsonl", {"trial_id": "BG-A"})
    assert not (tmp_path / "x.jsonl").exists()


def test_the_record_sits_beside_the_pool(tmp_path):
    pool = tmp_path / "trials" / "kc4_pool.jsonl"
    assert rr.beside_pool(pool) == str(tmp_path / "trials" / rr.DEFAULT_BASENAME)


# ---- the loop's seam: the plant and its twin -------------------------------
def _dates(n):
    return [f"d{i:05d}" for i in range(n)]


@pytest.fixture
def planted_pool(tmp_path, monkeypatch):
    pool = tmp_path / "trials" / "kc4_pool.jsonl"
    pool.parent.mkdir(parents=True)
    monkeypatch.setattr(lb, "POOL", pool)
    monkeypatch.setattr(lb, "log", lambda *a, **k: None)
    return pool


def test_the_loop_writes_the_registration_row_for_a_batch(planted_pool):
    """THE PLANT: on the tree before this build the loop has no such seam."""
    dates = _dates(1000)
    row = lb._registration_record("BG-S-9", "2026-11-18", "trend", "AMD.US",
                                  "1d", dates, 252, 4321,
                                  registered_day="2026-11-20")
    cut = lb.boundary_for_dated([(d, 0.0) for d in dates]).index
    on_disk = list(rr.rows(rr.beside_pool(planted_pool)))
    assert on_disk == [row]
    assert row["trial_id"] == "BG-S-9" and row["registered_on"] == "2026-11-20"
    assert row["pool_date"] == "2026-11-18"
    assert row["effective_n_planned"]["value"] == float(1000 - cut)
    assert row["k_eff_at_registration"]["value"] == 4321.0
    assert row["mechanism"]["value"] == "time_series"
    assert row["instrument_bar_size"] == "AMD.US 1d"


def test_an_unruled_family_is_recorded_with_the_refusal_not_a_guess(planted_pool):
    row = lb._registration_record("BG-S-10", "2026-11-20", "no_such_family",
                                  "AMD.US", "1d", _dates(1000), 252, 5)
    assert row["mechanism"]["value"] is None
    assert "no mechanism ruled" in row["mechanism"]["note"]


def test_a_failure_to_record_never_stops_the_batch(planted_pool, monkeypatch):
    """THE TWIN's other half: the seam records, it does not refuse."""
    def _boom(*a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(rr, "append", _boom)
    assert lb._registration_record("BG-S-11", "2026-11-20", "trend", "AMD.US",
                                   "1d", _dates(1000), 252, 5) is None
    assert not list(rr.rows(rr.beside_pool(planted_pool)))


def test_a_window_too_short_to_cut_writes_nothing(planted_pool):
    assert lb._registration_record("BG-S-12", "2026-11-20", "trend", "AMD.US",
                                   "1d", [], 252, 5) is None
    assert not list(rr.rows(rr.beside_pool(planted_pool)))


def test_judge_survivor_calls_the_seam_where_it_registers_the_batch():
    """The row is written WITH the registration, inside the same guard."""
    import inspect
    src = inspect.getsource(lb.judge_survivor)
    reg = src.index("trial_type=TrialType.HELD_OUT_BATCH")
    seam = src.index("_registration_record(batch_id")
    added = src.index("pool_ids.add(batch_id)")
    assert reg < seam < added


def test_the_hypothesis_registry_has_a_reader_that_the_loop_reaches():
    import adaptive_apex.research.registration_record as mod
    assert mod.hr is hr
    assert math.isfinite(rr.detectable_effect(1.0, 1))
    assert json.dumps(_row())          # the row is plain JSON


# ---- the dated correction of 2026-11-20: the seam under an ARMED run record --
# The first build (35a9a676) inserted `_registration_record` between the
# journaling decorator and `judge_survivor`. The decorator then wrapped the
# seam and the judge ran unjournaled. Every test above passed, because an
# unarmed record passes straight through. Found by A15. These plant the armed
# record the standing loop runs with.
@pytest.fixture
def armed_record(planted_pool, tmp_path, monkeypatch):
    from adaptive_apex.research import loop_record as lr
    rec = lr.RunRecord(lambda: tmp_path / "events.jsonl", run_id="r-armed")
    rec.armed = True
    monkeypatch.setattr(lb, "_RECORD", rec)
    assert lb._record() is rec and lb._record().armed
    return tmp_path / "events.jsonl"


def test_the_judge_is_the_function_the_journal_wraps():
    """THE PLANT: on 35a9a676 the judge carries no wrapper and the seam does."""
    assert hasattr(lb.judge_survivor, "__wrapped__")
    assert not hasattr(lb._registration_record, "__wrapped__")


def test_the_seam_writes_its_row_under_an_armed_record(armed_record, planted_pool):
    """THE PLANT, behavioural: on 35a9a676 this raised out of the seam's wrapper."""
    row = lb._registration_record("BG-S-20", "2026-11-20", "trend", "AMD.US",
                                  "1d", _dates(1000), 252, 7)
    assert row is not None and row["trial_id"] == "BG-S-20"
    assert list(rr.rows(rr.beside_pool(planted_pool))) == [row]


def test_the_seam_journals_nothing_of_its_own(armed_record):
    """THE TWIN: the seam is not a judgement, so an armed record gains no row from it."""
    lb._registration_record("BG-S-21", "2026-11-20", "trend", "AMD.US", "1d",
                            _dates(1000), 252, 7)
    assert not armed_record.exists() or armed_record.read_text(encoding="utf-8") == ""


def test_the_decorator_sits_directly_on_the_judge_in_the_source():
    import inspect
    src = inspect.getsource(lb)
    at = src.index("def judge_survivor(")
    before = src[:at].rstrip().splitlines()[-1]
    assert before.startswith("@_lr.journaled_judge(")
    seam = src.index("def _registration_record(")
    assert not src[:seam].rstrip().splitlines()[-1].startswith("@")


def test_the_row_carries_the_runs_day_and_the_pool_rows_date_apart():
    """CL-916: in continuous mode the pool row's date is the data's, not the day."""
    row = _row(registered_on="2026-11-20", pool_date="2026-11-18")
    assert row["registered_on"] == "2026-11-20" and row["pool_date"] == "2026-11-18"
    assert row["registered_on_basis"] == rr.REGISTERED_ON_GIVEN
    assert "not the wall-clock day" in row["pool_date_basis"]


def test_a_caller_with_no_run_day_is_recorded_as_such_never_dated_by_the_data(
        planted_pool):
    row = lb._registration_record("BG-S-30", "2026-11-18", "trend", "AMD.US",
                                  "1d", _dates(1000), 252, 7)
    assert row["registered_on"] is None
    assert row["registered_on_basis"] == rr.REGISTERED_ON_ABSENT
    assert row["pool_date"] == "2026-11-18"


def test_the_loop_hands_the_judge_the_runs_day_not_the_cells_date():
    import inspect
    src = inspect.getsource(lb.run_cell_pipeline)
    call = src[src.index("final, row = judge_survivor("):][:900]
    assert "use_run_on, pool_ids" in call          # the pool row's date, as before
    assert "registered_day=run_on" in call         # the run's own day
    judge = inspect.getsource(lb.judge_survivor)
    assert "registered_day=registered_day" in judge
    assert inspect.signature(lb.judge_survivor).parameters["registered_day"].default is None


def test_the_exempt_parameter_reaches_the_seam_and_nothing_else():
    """The judged-replay manifest declares `registered_day` EXEMPT (CL-916).

    That exemption is true only while no door can read the parameter. Pinned
    here: inside the judge the name appears in the signature, in the docstring
    and in the one call that hands it to the registration seam, and the seam's
    return value is not used by the judge.
    """
    import inspect
    from adaptive_apex.research import judged_replay as jr
    assert "registered_day" in jr.EXEMPT and "registered_day" not in jr.MANIFEST
    src = inspect.getsource(lb.judge_survivor.__wrapped__)
    body = src[src.index('"""', src.index('"""') + 3) + 3:]
    uses = [line.strip() for line in body.splitlines() if "registered_day" in line]
    assert uses == ["registered_day=registered_day)"]
    assert "= _registration_record(" not in body
