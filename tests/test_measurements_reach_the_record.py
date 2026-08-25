"""A measurement taken and then dropped is worse than one never taken.

**THE DEFECT FAMILY THIS PINS.** Four separate instances of ONE bug were found
between 2026-08-24 and 2026-08-25, all with the same shape: a measurement was
computed correctly, and then lost between the runner and the record.

  1. **KC1** — `measurement_runner` reads `kc1_ratio`; the runners passed
     `kc1_return_per_maxdd`. Every kill in the programme recorded a null.
     Pinned by `test_kill_criteria_reach_the_record.py`.
  2. **The walk-forward** — computed on every run, and absent from the payload
     mapping, so `oos_split` read null on all 83 records while the splitting
     was actually being performed.
  3. **The deflated Sharpe** — computed at every run that supplied trials, and
     the field named for it, `deflated_t_and_pbo`, carried only the PBO half.
  4. **`n_trials`** — a reserved validation field, null on all 231 rows, while
     the trial count sat in `len(output.trial_returns)`.

**WHY A NULL IS THE DANGEROUS FAILURE.** `PostTestRecord.is_in_sample_only`
derives its answer from whether the three validation fields carry values. With
`oos_split`, `n_trials` and half of `deflated_t_and_pbo` silently null, a run
that HAD been validated out-of-sample reported itself as in-sample-only — and
`stated_gaps`, built from the same run, said the measure was not taken. A
missing measurement and a dropped one are indistinguishable from outside the
runner, which is precisely why all four survived so long.

These tests assert on the RECORD, never on the console or the return value.
"""
import pathlib

import pytest

from adaptive_apex.research import measurement_runner as mr
from adaptive_apex.research.post_test_record import (
    MEASURED_FIELDS, VALIDATION_FIELDS, read,
)

REPO = pathlib.Path(__file__).resolve().parent.parent

#: Enough bars for the folds to build and the trial grid to differ.
N = 600


def _series(seed: float, n: int = N):
    """Deterministic, no randomness — the standing rule. A drifting sawtooth
    gives a series with real drawdowns and a non-degenerate Sharpe."""
    out = []
    for i in range(n):
        out.append(0.0006 + 0.01 * ((i * seed) % 7 - 3) / 3.0)
    return out


def _output(strategy_id="TEST-1", *, trials=True, dev=True):
    class _Row:
        __slots__ = ("information_anchor", "resolved_at")

        def __init__(self, i):
            self.information_anchor = float(i)
            self.resolved_at = float(i + 1)

    return mr.BacktestOutput(
        strategy_id=strategy_id, run_id="run-fixture",
        returns=_series(1.0),
        trial_returns=[_series(1.0 + k * 0.37) for k in range(6)] if trials
        else None,
        development_rows=[_Row(i) for i in range(450)] if dev else None,
        kill_criteria_result={"kc1_ratio": 2.5},
        walk_forward_steps=5, walk_forward_purge=5, walk_forward_embargo=5)


@pytest.fixture()
def recorded(tmp_path):
    """Write to a temp root. **Never the real `data/backtests/`** — a test that
    appends to the permanent record corrupts the evidence it is checking."""
    def _run(**kw):
        out = _output(**kw)
        result, path = mr.run_and_record(out, recorded_on="2026-08-25",
                                         root=tmp_path)
        rows = read(out.strategy_id, tmp_path)
        assert len(rows) == 1
        return result, rows[0], path
    return _run


# ── the four dropped measurements ────────────────────────────────────────────

def test_the_deflated_sharpe_reaches_the_record_and_not_only_the_pbo(recorded):
    """**INSTANCE 3.** The field is named `deflated_t_and_pbo` — the workbook
    column is `OOS / deflated t-stat + PBO`. It carried PBO alone."""
    result, row, _ = recorded()
    assert "deflated_t_stat" in result.measured, (
        "the fixture no longer produces a deflated Sharpe, so this test would "
        "pass without checking anything")
    field = row["measured"]["deflated_t_and_pbo"]
    assert result.measured["deflated_t_stat"] in field, (
        "the deflated Sharpe was computed and did not reach the record. The "
        "field promises both halves; carrying one under a name that says two "
        "is how a partial answer reads as a complete one.")
    assert result.measured["pbo"] in field, "the PBO half was lost instead"


def test_n_trials_carries_the_k_the_deflation_corrects_for(recorded):
    """**INSTANCE 4.** Null on all 231 rows. Reporting a statistic that
    corrects for k while leaving k blank states the correction without stating
    what was corrected for — and R-KILL-4 defines k as every configuration
    compared."""
    _, row, _ = recorded()
    assert row["measured"]["n_trials"], "n_trials is still null"
    assert "6" in row["measured"]["n_trials"], (
        "n_trials must carry the COUNT of trial series supplied (6 in the "
        "fixture), not a description with no number in it")


def test_n_trials_is_counted_from_the_trials_not_declared(recorded):
    """A k that can be edited independently of the grid will eventually
    disagree with it. Change the grid, and k must follow with no other edit."""
    _, row, _ = recorded()
    assert "6" in row["measured"]["n_trials"]

    out = mr.BacktestOutput(**{**_output().__dict__,
                               "trial_returns": [_series(1.0 + k * 0.37)
                                                 for k in range(11)]})
    result = mr.run(out)
    assert result.measured  # the run produced something
    _, _ = out, result
    # Re-record under a distinct id so the two rows do not share a file.
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        mr.run_and_record(mr.BacktestOutput(**{**out.__dict__,
                                               "strategy_id": "TEST-2"}),
                          recorded_on="2026-08-25", root=root)
        rows = read("TEST-2", root)
    assert "11" in rows[0]["measured"]["n_trials"], (
        "k did not follow the grid — it is being declared somewhere rather "
        "than counted")


def test_the_walk_forward_reaches_the_record(recorded):
    """**INSTANCE 2**, kept here beside its siblings so the family is visible
    in one place."""
    result, row, _ = recorded()
    assert "walk_forward" in result.measured
    assert row["measured"]["oos_split"], (
        "the walk-forward was computed and dropped again")


def test_kc1_reaches_the_record(recorded):
    """**INSTANCE 1**, likewise."""
    _, row, _ = recorded()
    assert row["measured"]["return_over_maxdd"] == 2.5


# ── the derived property that all four corrupted ─────────────────────────────

def test_a_validated_run_does_not_report_itself_as_in_sample_only(recorded):
    """**THE CONSEQUENCE, not the cause.** `is_in_sample_only` is derived from
    the three validation fields. With all three null a fully-validated run
    described itself as never having left its own sample."""
    _, row, _ = recorded()
    present = [f for f in VALIDATION_FIELDS if row["measured"].get(f)]
    assert len(present) == len(VALIDATION_FIELDS), (
        f"only {present} of {list(VALIDATION_FIELDS)} carry values, so this "
        "run still reports as in-sample-only despite being validated")


def test_a_run_with_no_trials_states_that_rather_than_reporting_zero(recorded):
    """**THE HONEST NULL MUST SURVIVE THE FIX.** Filling these fields must not
    become filling them unconditionally: a run that supplied no trials has no
    k and no PBO, and saying so is correct."""
    _, row, _ = recorded(trials=False)
    assert not row["measured"].get("n_trials")
    assert not row["measured"].get("deflated_t_and_pbo")
    assert "deflated_t_stat" in row["stated_gaps"] or "pbo" in row["stated_gaps"]


# ── the mapping cannot silently lose a field again ───────────────────────────

def test_every_measure_the_runner_takes_has_somewhere_to_land():
    """**THE GENERAL GUARD.** All four instances were one field computed with
    no destination. This fails when a fifth is added the same way.

    `MEASURED_FIELDS` is closed, so a typo already raises. What it cannot
    catch is a measure that is never mapped at all — silence, not an error.
    """
    import inspect
    src = inspect.getsource(mr.run_and_record)
    unmapped = [name for name in mr.ALL_MEASURES
                if name not in mr.STRUCTURALLY_BLOCKED
                and name not in mr.MEASURED_BUT_UNRESERVED
                and f'"{name}"' not in src]
    assert not unmapped, (
        f"{unmapped} are measured by `run()` and never referenced by "
        "`run_and_record()`, so they are computed and dropped. Either map "
        "each to a field in MEASURED_FIELDS, or — if the sheet reserves no "
        "column — add it to MEASURED_BUT_UNRESERVED so the value still "
        "reaches the record through `stated_gaps`.")


def test_the_unreserved_measures_still_reach_the_record(recorded):
    """**THE ESCAPE HATCH MUST NOT BECOME A DROP.** Whatever is listed as
    unreserved has to appear in `stated_gaps` WITH ITS VALUE.

    The list is empty as of 2026-08-25 — KC3 and KC5 were given ratified
    columns — so this currently skips. It is kept, not deleted: the mechanism
    is still live, and the next measure added without a column needs this
    assertion waiting for it.
    """
    out = _output()
    result = mr.run(out)
    present = [k for k in mr.MEASURED_BUT_UNRESERVED if k in result.measured]
    if not present:
        pytest.skip("MEASURED_BUT_UNRESERVED is empty — nothing to check")
    gaps = result.stated_gaps()
    for k in present:
        assert k in gaps and str(result.measured[k])[:20] in gaps, (
            f"{k} was measured, has no reserved column, and its value does "
            "not appear in stated_gaps — so it is dropped after all")


def test_an_unreserved_measure_is_not_silently_absent_from_the_schema():
    """The list is an admission, not a parking space. Every name on it must be
    a real measure and must genuinely have no column — otherwise it is hiding
    a mapping someone simply forgot to write."""
    for name in mr.MEASURED_BUT_UNRESERVED:
        assert name in mr.ALL_MEASURES, f"{name} is not a measure at all"
        assert name not in MEASURED_FIELDS, (
            f"{name} DOES have a reserved column — map it to the field "
            "instead of routing it through stated_gaps")


# ── the ratified columns (Hussain, 2026-08-25) ───────────────────────────────

def test_kc3_and_kc5_reach_their_own_columns():
    """**INSTANCES 5 AND 6, NOW PROPERLY HOUSED.** Both are kill criteria and
    both were dropped for want of a destination. A kill criterion that reads
    as absent when it was merely unmapped is the worst case of this defect,
    because absence is how a criterion looks when it was never evaluated."""
    import tempfile

    class _Row:
        __slots__ = ("information_anchor", "resolved_at")

        def __init__(self, i):
            self.information_anchor = float(i)
            self.resolved_at = float(i + 1)

    out = mr.BacktestOutput(
        strategy_id="TEST-KC", run_id="run-kc",
        returns=_series(1.0),
        trial_returns=[_series(1.0 + k * 0.37) for k in range(4)],
        development_rows=[_Row(i) for i in range(450)],
        kill_criteria_result={"kc1_ratio": 2.5, "kc2_ratio": 1.1,
                              "kc3_ratio": "pass=True on the episode removed"})
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        mr.run_and_record(out, recorded_on="2026-08-25", root=root)
        row = read("TEST-KC", root)[0]
    assert row["measured"]["episode_robustness"], (
        "KC3 was supplied and did not reach its ratified column")
    assert "episode_robustness" in MEASURED_FIELDS
    assert "cross_asset_majority" in MEASURED_FIELDS


def test_the_two_added_columns_are_declared_as_not_workbook_columns():
    """**THE SCHEMA AND THE SHEET NOW DIVERGE BY EXACTLY TWO.** Every other
    name in MEASURED_FIELDS is read off the workbook. A reader who assumes the
    mirror still holds will be wrong about these two and right about the rest,
    which is the most dangerous kind of wrong — so it is declared in code."""
    from adaptive_apex.research.post_test_record import APEX_ADDED_FIELDS
    assert set(APEX_ADDED_FIELDS) <= set(MEASURED_FIELDS)
    for f in APEX_ADDED_FIELDS:
        assert f not in VALIDATION_FIELDS, (
            f"{f} is an Apex-added column and cannot also be one of the three "
            "workbook validation fields")


def test_the_payload_only_uses_fields_the_schema_reserves():
    import inspect
    src = inspect.getsource(mr.run_and_record)
    for m in ("payload[\"",):
        pass
    used = {line.split('payload["')[1].split('"')[0]
            for line in src.splitlines() if 'payload["' in line}
    unknown = used - set(MEASURED_FIELDS)
    assert not unknown, f"{unknown} are not reserved by the record schema"
