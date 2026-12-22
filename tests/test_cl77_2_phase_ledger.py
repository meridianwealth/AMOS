"""F08 / CL-77, R-CL77-2 W1b (PROVISIONAL; research/R-CL77-2-hunt-wiring-four-steps.md section 7):
the sweep SNAPSHOTS a look whose 999-draw p is at or below 0.010, a nightly job of its own CONTINUES
the snapshot, and at the calendar-quarter boundary, keyed by the look's RUN date, the phase-end BHY is
written beside the per-look 5% passes and the judge's weekly promotions. Record-only.

PLANTS (RED on HEAD 36b6809d: no `adaptive_apex/research/phase_ledger.py`, and
`fold_refit.calibrated_screen` takes no `phase_cap`):
  * a look resumed from its saved snapshot must equal the same stream run straight to the cap;
  * a phase closed over the look index must equal `look_ledger.phase_end_control` over those looks,
    with every still-capped look topped up to `draws_needed(m)`;
  * looks are phased by RUN date: a look run on 2026-12-31 and one run on 2027-01-01 are two phases.
GREEN TWINS: the pool line and the verdict are unchanged when the sweep asks for the snapshot; a look
above 0.010 is not snapshotted; a lost snapshot enters at its capped p, never lower.
"""
from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.research import fold_refit as fr  # noqa: E402
from adaptive_apex.research import look_ledger as LL  # noqa: E402
from adaptive_apex.research import screen_core as SC  # noqa: E402

WARMUP, N = 5, 400


def _world(seed: int, edge_bps: float):
    rng = np.random.default_rng(seed)
    on = (rng.random(N) < 0.5)
    runs = np.repeat(on[::10], 10)[:N]
    r = rng.normal(0.0, 0.01, N)
    r[1:] += np.where(runs[:-1], edge_bps * 1e-4, 0.0)
    closes = 100.0 * np.exp(np.cumsum(r))
    dates = [f"2020-{1 + i // 28:03d}-{1 + i % 28:02d}" for i in range(N)]
    series = [(d, float(c)) for d, c in zip(dates, closes)]
    posmap = {i: (1 if runs[i] else 0) for i in range(N)}
    iidx = {d: i for i, d in enumerate(dates)}
    return series, posmap, iidx, dates


def _read(seed, edge_bps, *, phase_cap=None, trial="SCREEN-X-STRETCH-1"):
    series, posmap, iidx, dates = _world(seed, edge_bps)
    cal = fr.Calibration(shape="stretch", instrument="X", trial_id=trial,
                         total_bars=len(dates) + 100, phase_cap=phase_cap)
    return fr.screen(series, posmap, iidx, dates, warmup=WARMUP, calibrate=cal)


def _strong(trial="SCREEN-X-STRETCH-1", seed=7):
    """A look whose 999-draw p sits at the floor: it caps, so it is snapshot."""
    reading = _read(seed, 60.0, phase_cap=SC.CALIBRATION_DRAWS, trial=trial)
    assert reading.phase is not None and reading.phase.capped, reading.line
    return reading


# --------------------------------------------------------------------------- plants

def test_plant_a_resumed_snapshot_equals_the_stream_run_straight(tmp_path):
    from adaptive_apex.research import phase_ledger as PL
    reading = _strong()
    PL.record_look(tmp_path, trial_id="SCREEN-X-STRETCH-1", run_on="2026-12-20",
                   phase=reading.phase, p999=SC_p(reading), shape="stretch", instrument="X")
    loaded = PL.load_snapshot(tmp_path, "2026-Q4", "SCREEN-X-STRETCH-1")
    assert loaded.capped and loaded.state == reading.phase.state
    assert np.array_equal(loaded.returns, reading.phase.returns)
    to = 3000
    resumed = SC.top_up(loaded, to_cap=to)
    stat_of = SC.statistic_callable(reading.phase.statistic, reading.phase.positions)
    _, straight = SC.continued_p(stat_of, reading.phase.returns, seed=reading.phase.seed, cap=to,
                                 statistic=reading.phase.statistic,
                                 positions=reading.phase.positions)
    assert (resumed.p_value, resumed.draws, resumed.exceedances) == \
        (straight.p_value, straight.draws, straight.exceedances)


def SC_p(reading):
    return LL.p_from_summary(reading.line)


def _three_looks(tmp_path, run_on="2026-12-20"):
    from adaptive_apex.research import phase_ledger as PL
    looks = {}
    for k, (seed, edge) in enumerate([(7, 60.0), (8, 0.0), (9, 0.0)]):
        tid = f"SCREEN-X-STRETCH-{k}"
        rd = _read(seed, edge, phase_cap=SC.CALIBRATION_DRAWS, trial=tid)
        PL.record_look(tmp_path, trial_id=tid, run_on=run_on, phase=rd.phase,
                       p999=SC_p(rd), shape="stretch", instrument="X")
        looks[tid] = rd
    PL.record_look(tmp_path, trial_id="SCREEN-X-STRETCH-refused", run_on=run_on, phase=None,
                   p999=None, shape="stretch", instrument="X")
    return looks


def test_plant_a_closed_phase_is_bhy_over_the_index_with_capped_looks_topped_up(tmp_path):
    from adaptive_apex.research import phase_ledger as PL
    looks = _three_looks(tmp_path)
    rec = PL.close_phase(tmp_path, "2026-Q4", closed_on="2027-01-02")
    m = 4
    assert rec["m"] == m and rec["m_unscored"] == 1
    need = LL.draws_needed(m)
    expect = []
    for tid, rd in looks.items():
        ph = SC.top_up(rd.phase, to_cap=need) if rd.phase.capped else rd.phase
        expect.append(LL.Look(trial_id=tid, p_value=ph.p_value))
    expect.append(LL.Look(trial_id="SCREEN-X-STRETCH-refused", p_value=None))
    ctl = LL.phase_end_control(expect, phase="2026-Q4")
    assert rec["discoveries"] == list(ctl.discoveries)
    assert rec["p_threshold"] == ctl.threshold
    assert rec["phase_p"] == {lk.trial_id: lk.p_value for lk in expect}
    # one close per phase: the record is append-only and a second close is refused
    with pytest.raises(PL.PhaseLedgerMisuse):
        PL.close_phase(tmp_path, "2026-Q4", closed_on="2027-01-03")


def test_plant_looks_are_phased_by_their_run_date(tmp_path):
    from adaptive_apex.research import phase_ledger as PL
    rd = _read(8, 0.0, phase_cap=SC.CALIBRATION_DRAWS, trial="SCREEN-A")
    PL.record_look(tmp_path, trial_id="SCREEN-A", run_on="2026-12-31", phase=rd.phase,
                   p999=SC_p(rd), shape="stretch", instrument="X")
    rd2 = _read(9, 0.0, phase_cap=SC.CALIBRATION_DRAWS, trial="SCREEN-B")
    PL.record_look(tmp_path, trial_id="SCREEN-B", run_on="2027-01-01", phase=rd2.phase,
                   p999=SC_p(rd2), shape="stretch", instrument="X")
    assert [r["trial_id"] for r in PL.looks_of(tmp_path, "2026-Q4")] == ["SCREEN-A"]
    assert [r["trial_id"] for r in PL.looks_of(tmp_path, "2027-Q1")] == ["SCREEN-B"]
    assert PL.open_phases(tmp_path, before="2027-01-01") == ["2026-Q4"]


# --------------------------------------------------------------------------- twins

def test_twin_the_pool_line_and_verdict_are_unchanged_by_the_snapshot():
    for seed, edge in [(7, 60.0), (8, 0.0), (11, 15.0)]:
        plain = _read(seed, edge)
        snap = _read(seed, edge, phase_cap=SC.CALIBRATION_DRAWS)
        assert plain.line == snap.line and plain.present == snap.present
        assert plain.phase is None and snap.phase is not None
        assert "phase_p" not in snap.line


def test_twin_a_look_above_one_percent_is_not_snapshotted(tmp_path):
    from adaptive_apex.research import phase_ledger as PL
    rd = _read(8, 0.0, phase_cap=SC.CALIBRATION_DRAWS, trial="SCREEN-N")
    assert LL.p_from_summary(rd.line) > 0.010 and not rd.phase.capped
    row = PL.record_look(tmp_path, trial_id="SCREEN-N", run_on="2026-12-20", phase=rd.phase,
                         p999=SC_p(rd), shape="stretch", instrument="X")
    assert row["snapshotted"] is False and row["phase_p"] == rd.phase.p_value
    assert not (tmp_path / PL.SNAPSHOT_DIR).exists()


def test_twin_a_lost_snapshot_enters_at_its_capped_p_never_lower(tmp_path):
    from adaptive_apex.research import phase_ledger as PL
    looks = _three_looks(tmp_path)
    for f in (tmp_path / PL.SNAPSHOT_DIR).rglob("*.npz"):
        f.unlink()
    rec = PL.close_phase(tmp_path, "2026-Q4", closed_on="2027-01-02")
    strong = looks["SCREEN-X-STRETCH-0"].phase
    assert rec["phase_p"]["SCREEN-X-STRETCH-0"] == strong.p_value == 1.0 / 1000
    assert rec["lost_snapshots"] == ["SCREEN-X-STRETCH-0"] and rec["topped_up"] == []
    # the control reads exactly the capped p: a lost look is never given a finer p
    ctl = LL.phase_end_control([LL.Look(trial_id=t, p_value=p) for t, p in rec["phase_p"].items()],
                               phase="2026-Q4")
    assert rec["discoveries"] == list(ctl.discoveries)
    # at the real m the capped 1/1000 sits far above the lone-discovery bar: never a discovery
    assert strong.p_value > LL.bhy_power_floor(13_324)


def test_twin_the_nightly_continuation_spends_a_deterministic_budget(tmp_path):
    from adaptive_apex.research import phase_ledger as PL
    _three_looks(tmp_path)
    rep = PL.continue_pending(tmp_path, "2026-Q4", cap=1500, budget_draws=200)
    assert rep["draws_spent"] == 200 and rep["still_capped"] == ["SCREEN-X-STRETCH-0"]
    assert PL.load_snapshot(tmp_path, "2026-Q4", "SCREEN-X-STRETCH-0").draws == 1199
    PL.continue_pending(tmp_path, "2026-Q4", cap=1500, budget_draws=10_000)
    ph = PL.load_snapshot(tmp_path, "2026-Q4", "SCREEN-X-STRETCH-0")
    # the stepwise continuation (999 -> 1199 -> 1500) is the straight one (999 -> 1500)
    straight = SC.top_up(_strong().phase, to_cap=1500)
    assert (ph.p_value, ph.draws, ph.exceedances, ph.capped) == \
        (straight.p_value, straight.draws, straight.exceedances, straight.capped)


def test_twin_the_close_record_carries_the_per_look_passes_and_judge_promotions(tmp_path):
    from adaptive_apex.research import phase_ledger as PL
    _three_looks(tmp_path)
    (tmp_path / "bg_batch_control.jsonl").write_text(
        json.dumps({"week": "2026-W51", "closed_on": "2026-12-21", "promoted": ["BG-S-1"]}) + "\n"
        + json.dumps({"kind": "quarantine", "closed_on": "2026-12-21", "quarantined": ["BG-S-2"]}) + "\n"
        + json.dumps({"week": "2026-W39", "closed_on": "2026-09-28", "promoted": ["BG-S-0"]}) + "\n",
        encoding="utf-8")
    rec = PL.close_phase(tmp_path, "2026-Q4", closed_on="2027-01-02")
    assert rec["per_look_passes"] == ["SCREEN-X-STRETCH-0"]
    assert rec["judge_promotions"] == ["BG-S-1"]
    assert rec["record_only"] is True


# --------------------------------------------------------------------------- wiring

def test_the_sweeps_own_look_asks_for_the_snapshot_and_indexes_by_run_date():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    body = src[src.index("def run_cell_pipeline("):]
    body = body[:body.index("\ndef ", 10)]
    assert "phase_cap=_SC.CALIBRATION_DRAWS" in body
    # the RUN date, never `use_run_on` (the cell's DATA date in continuous mode)
    call = body[body.index("_pl.record_look("):]
    call = call[:call.index(")") + 1]
    assert "run_on=run_on" in call and "use_run_on" not in call, call
    # the folds re-ask `_screen_cal`, which must not carry the cap
    assert "_screen_cal = _dc.replace(_screen_cal, trial_id=trial.trial_id)" in body
    i_call = body.index("calibrate=_screen_cal)", body.index("phase_cap=_SC.CALIBRATION_DRAWS"))
    i_off = body.index("_screen_cal = _dc.replace(_screen_cal, phase_cap=None)")
    assert i_call < i_off < body.index("def _fold_select(")


def test_the_nightly_job_closes_the_ended_phase_and_continues_the_current_one(tmp_path):
    from adaptive_apex.research import phase_ledger as PL
    sys.path.insert(0, str(REPO / "scripts"))
    import run_phase_ledger as job
    _three_looks(tmp_path, run_on="2026-12-20")
    rd = _strong(trial="SCREEN-NEW")
    PL.record_look(tmp_path, trial_id="SCREEN-NEW", run_on="2027-01-01", phase=rd.phase,
                   p999=SC_p(rd), shape="stretch", instrument="X")
    assert job.main(["--on", "2027-01-02", "--state", str(tmp_path), "--budget-draws", "300"]) == 0
    assert list(PL.closed_phases(tmp_path)) == ["2026-Q4"]
    rows = [json.loads(x) for x in (tmp_path / PL.CONTINUATION_BASENAME).read_text().splitlines()]
    assert rows[-1]["phase"] == "2027-Q1" and rows[-1]["draws_spent"] == 300
    assert rows[-1]["last_phase_m"] == 4
    # a second night closes nothing again
    assert job.main(["--on", "2027-01-03", "--state", str(tmp_path), "--budget-draws", "0"]) == 0
    assert len(PL.closed_phases(tmp_path)) == 1
