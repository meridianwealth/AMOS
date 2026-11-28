"""The KC verdict must reach the permanent record, not just the console.

**THE DEFECT THIS PINS.** `measurement_runner.run` reads KC results under the
keys `kc1_ratio`, `kc2_ratio`, `kc3_ratio`. `BacktestOutput` writes them out
under `kc1_return_per_maxdd`, `kc2_return_floor`, `kc3_episode_robustness`.
Both runner scripts passed the OUTPUT names in, so every run either script
ever made recorded `return_over_maxdd: null` — while printing the ratio to
the console and writing it into a ledger entry.

The failure is worse than a missing number. The record's own `stated_gaps`
then reads *"no kill_criteria result supplied for this run"*, which is
indistinguishable from a run that never computed KC1 at all. Every kill in
the programme rests on KC1, and the machine-readable record of those kills
said the field was absent.

Found 2026-08-24 while recording S023, by comparing a fresh record against
the 2026-08-10 one that DID carry a figure.
"""
import json
import pathlib

import pytest

from adaptive_apex.research import measurement_runner as mr

REPO = pathlib.Path(__file__).resolve().parent.parent
RUNNERS = (REPO / "scripts" / "library_backtest.py",
           REPO / "scripts" / "backtest_s023_breadth.py")

#: The keys the runner actually reads, taken from its source rather than
#: retyped — a copy here would drift from the runner exactly as the scripts
#: drifted from it.
ACCEPTED = ("kc1_ratio", "kc2_ratio", "kc3_ratio")


def test_the_runner_still_reads_the_keys_this_test_asserts_on():
    """If `measurement_runner` renames its inputs, the checks below stop
    meaning anything — so they are anchored to its source, not to memory."""
    import inspect
    src = inspect.getsource(mr)
    for key in ACCEPTED:
        assert f'"{key}"' in src, f"{key} is no longer read by the runner"


@pytest.mark.parametrize("path", RUNNERS, ids=lambda p: p.name)
def test_a_runner_passes_the_keys_the_runner_reads(path):
    """**THE REGRESSION GUARD.** Passing the output names in is silent: no
    exception, no warning, just a null in the field the kill rests on."""
    src = path.read_text(encoding="utf-8")
    block = src.split("kill_criteria_result=")
    assert len(block) > 1, f"{path.name} records no kill_criteria at all"
    for chunk in block[1:]:
        head = chunk[:1400]
        assert '"kc1_ratio"' in head, (
            f"{path.name} passes a kill_criteria_result with no kc1_ratio. "
            "The runner reads kc1_ratio; kc1_return_per_maxdd is what it "
            "WRITES, and passing it in drops the verdict silently.")


@pytest.mark.parametrize("path", RUNNERS, ids=lambda p: p.name)
def test_no_runner_passes_the_output_names_as_inputs(path):
    """The specific mistake, named, so it cannot return by copy-paste."""
    src = path.read_text(encoding="utf-8")
    for wrong in ('"kc1_return_per_maxdd":', '"kc2_return_floor":',
                  '"kc3_episode_robustness":'):
        assert wrong not in src, (
            f"{path.name} passes {wrong} as an INPUT key. That is the "
            "runner's output name; the input is kc*_ratio.")


def test_a_supplied_kc1_reaches_the_measured_block():
    """End-to-end on the runner itself, so the guard survives a refactor of
    either name. Uses the runner's own output type rather than a fixture, so
    a change to its shape fails here rather than passing on a stale mock."""
    out = mr.BacktestOutput(
        strategy_id="TEST", run_id="test-kc-plumbing",
        returns={0: 0.01, 1: -0.005, 2: 0.002},
        kill_criteria_result={"kc1_ratio": "KC1 FAIL: 0.19x vs 1.25x floor"})
    result = mr.run(out)
    assert result.measured.get("kc1_return_per_maxdd") == \
        "KC1 FAIL: 0.19x vs 1.25x floor"


def test_an_absent_kc1_is_still_reported_as_absent():
    """The firing control. Without it, a guard that reported everything as
    present would pass the check above and be useless."""
    out = mr.BacktestOutput(
        strategy_id="TEST", run_id="test-kc-absent",
        returns={0: 0.01, 1: -0.005, 2: 0.002})
    result = mr.run(out)
    assert result.measured.get("kc1_return_per_maxdd") is None


def test_recorded_s023_runs_carry_their_kc1():
    """The record itself, not the code that writes it.

    Scoped to S023 deliberately: the runs recorded BEFORE this defect was
    found are retained as evidence and legitimately carry nulls. Asserting
    over every strategy would either fail on that history or force it to be
    rewritten, and rewriting the evidence is what the append-only rule
    exists to prevent.
    """
    path = REPO / "data" / "backtests" / "s023" / "post_test.jsonl"
    if not path.exists():
        pytest.skip("no S023 record on disk")
    rows = [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]
    # Keyed on the run id, not the date: the superseded runs share
    # 2026-08-24 with the corrected one, so a date scope would be vacuous
    # today and would quietly stay vacuous.
    fixed = [r for r in rows
             if r.get("run_id", "").startswith("S023-breadth-pit-vs-bh-")]
    assert fixed, ("no corrected S023 run on disk. This test is only "
                   "meaningful against one, and passing vacuously is how "
                   "it would stop being.")
    for row in fixed:
        assert row["measured"]["return_over_maxdd"] is not None, (
            f"{row['run_id']} recorded a null KC1 after the plumbing was "
            "fixed")
