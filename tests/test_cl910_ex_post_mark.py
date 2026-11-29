"""F243 / CL-910: section 18's registration record, as R-CL99-1, -2 and -3 were ruled.

THE GAP (research/R-CL910-section18-registration.md, research/R-CL910-fresh-step4.md
section 7). The registration row had no effect size, so its power was unknowable
on every row. No mechanism carried a ruling date as data, and nothing marked a
family whose mechanism was ruled after its first trial. The row was dated by
the cell's data date, not by a clock.

What the mechanism does that these checks do not require: every family the
estate rules gets a dating mark with its evidence and its stated limit (a
self-recorded clock), and an absent family is named CANNOT_BE_DATED with the
reason instead of being guessed. The SESOI block states how many years the
window falls short, which plans the evidence and decides nothing.

Rulings: R-CL99-1 983df431, R-CL99-2 7ac0670a, R-CL99-3 5ab8e3db (ledger
notes under addenda 1422 to 1424). No test reads a live store.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
from collections import Counter

import pytest

import scripts.loop_background as lb
from adaptive_apex.governance import hypothesis_registry as hr
from adaptive_apex.research import family_mechanism as fm
from adaptive_apex.research import registration_record as rr
from adaptive_apex.research import sesoi

REPO = pathlib.Path(__file__).resolve().parents[1]
FM_PATH = "adaptive_apex/research/family_mechanism.py"
#: R-ECON-1's shape, a priori for the tests (4x cost, or cost + 50 bps).
RULE = {"haircut": 0.5, "min_edge_to_cost": 2.0, "min_net_edge_bps": 25.0}
INPUTS = {"c_all_in_bps": 40.0, "deployed_gbp": 2000.0, "sigma_bar": 0.02,
          "rule": RULE}


def _row(**over):
    base = dict(trial_id="BG-S-1", registered_on="2026-11-29",
                pool_date="2026-11-28", family="breakout",
                instrument_bar_size="AMD.US 1d", planned_holdout_bars=504,
                bars_per_year=252, pool_trials_before=7188,
                mechanism="time_series", mechanism_version="mech-v9")
    base.update(over)
    return rr.build(**base)


# ---- R-CL99-2, 2d: the ruling dates are data, and git is their check ---------
def _git(*args):
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def test_every_ruling_date_is_the_first_commit_holding_its_key():
    """Re-derives RULED_ON from git, so a date typed by hand cannot drift."""
    first = {}
    for line in _git("log", "--reverse", "--format=%h %cI", "--", FM_PATH).splitlines():
        h, when = line.split()
        src = _git("show", f"{h}:{FM_PATH}")
        body = src.split("FAMILY_MECHANISM = {", 1)[-1].split("\n}", 1)[0]
        for k in fm.FAMILY_MECHANISM:
            if k not in first and re.search(r'"%s"\s*:' % re.escape(k), body):
                first[k] = (h[:8], when)
    assert set(fm.RULED_ON) == set(fm.FAMILY_MECHANISM)
    for k, (commit, when) in fm.RULED_ON.items():
        assert first[k][0].startswith(commit[:7]) or commit.startswith(first[k][0][:7]), k
        assert first[k][1] == when, k


# ---- R-CL99-2, 2e and 2g: the past, marked once, from the record --------------
def test_the_dating_table_is_the_measured_record_and_its_counts():
    marks = Counter(m for m, _ in fm.DATING_TABLE.values())
    assert marks == {fm.RECORDED_FIRST: 11, fm.RECORDED_AFTER: 8,
                     fm.CANNOT_BE_DATED: 16}
    art = json.loads((REPO / "artifacts/cl910_options/step1_run1.json")
                     .read_text(encoding="utf-8"))["A_dating"]["per_family"]
    expect = {"ruled before first trial (wall clock)": fm.RECORDED_FIRST,
              "no trial on any store": fm.RECORDED_FIRST}
    for fam, rec in art.items():
        v = rec["verdict"]
        want = (expect.get(v) or (fm.RECORDED_AFTER if v.startswith("ruled AFTER")
                                  else fm.CANNOT_BE_DATED))
        assert fm.DATING_TABLE[fam][0] == want, fam


def test_cannot_be_dated_is_its_own_mark_read_as_not_recorded_first():
    m = fm.ex_post_mark("buy_and_hold")
    assert m["mark"] == fm.CANNOT_BE_DATED
    assert m["read_as_recorded_first"] is False and m["gates"] is False
    assert fm.ex_post_mark("abnormal_drop")["read_as_recorded_first"] is True
    assert fm.ex_post_mark("lead_lag")["mark"] == fm.RECORDED_AFTER
    assert "no third party" in m["clock_basis"]


def test_a_family_outside_the_table_is_named_never_guessed():
    """THE PLANT: a family ruled after the table (mech-v9) must not read first."""
    m = fm.ex_post_mark("abnormal_rise_fx")
    assert m["mark"] == fm.CANNOT_BE_DATED and m["ruled_commit"] == "016c6e5f"
    assert "re-measured" in m["why"]
    u = fm.ex_post_mark("no_such_family")
    assert u["mark"] == fm.CANNOT_BE_DATED and u["why"] == "no mechanism ruled"


def test_the_row_carries_its_familys_mark():
    assert _row(family="vcp")["ex_post_mark"]["mark"] == fm.RECORDED_AFTER
    assert _row(family="opex_week")["ex_post_mark"]["mark"] == fm.RECORDED_FIRST


# ---- R-CL99-2, 2c: the run's own stamp ---------------------------------------
def test_the_row_carries_the_runs_stamp_when_given():
    st = {"t": "2026-11-29T18:00:00.000Z", "run_id": "r-1", "seq": 7}
    row = _row(stamp=st)
    assert row["stamp"] == st and "run's own clock" in row["stamp_basis"]


def test_no_stamp_is_said_never_filled_from_the_data():
    row = _row()
    assert row["stamp"] is None and row["stamp_basis"].startswith("NOT GIVEN")


@pytest.mark.parametrize("bad", [{}, {"t": "x"}, "2026-11-29", {"run_id": "r"}])
def test_a_stamp_that_is_not_a_run_stamp_is_refused(bad):
    with pytest.raises(rr.RegistrationRecordMisuse):
        _row(stamp=bad)


@pytest.fixture
def armed_pool(tmp_path, monkeypatch):
    from adaptive_apex.research import loop_record as lr
    pool = tmp_path / "trials" / "kc4_pool.jsonl"
    pool.parent.mkdir(parents=True)
    monkeypatch.setattr(lb, "POOL", pool)
    monkeypatch.setattr(lb, "log", lambda *a, **k: None)
    rec = lr.RunRecord(lambda: tmp_path / "events.jsonl", run_id="r-910")
    rec.armed = True
    monkeypatch.setattr(lb, "_RECORD", rec)
    return pool, tmp_path / "events.jsonl"


def test_the_seam_stamps_the_row_from_the_armed_run_record(armed_pool):
    """THE PLANT for 2c: on HEAD the seam's row has no stamp at all."""
    pool, events = armed_pool
    row = lb._registration_record("BG-S-910", "2026-11-28", "breakout", "AMD.US",
                                  "1d", [f"d{i:05d}" for i in range(1000)], 252, 7,
                                  registered_day="2026-11-29")
    assert row["stamp"]["run_id"] == "r-910" and row["stamp"]["t"]
    assert row["ex_post_mark"]["mark"] == fm.CANNOT_BE_DATED
    assert not events.exists() or events.read_text(encoding="utf-8") == ""


def test_the_seam_unarmed_says_no_clock(armed_pool, monkeypatch):
    """THE TWIN: the same path with no armed record writes a row without a stamp."""
    monkeypatch.setattr(lb, "_RECORD", None)
    row = lb._registration_record("BG-S-911", "2026-11-28", "breakout", "AMD.US",
                                  "1d", [f"d{i:05d}" for i in range(1000)], 252, 7)
    assert row is not None and row["stamp"] is None


# ---- R-CL99-1: the SESOI, the power of a one-hypothesis bar, the ratio --------
def test_with_its_inputs_the_power_is_at_one_hypothesis_and_named_so():
    row = _row(sesoi_inputs=INPUTS)
    s = row["sesoi"]
    assert s["state"] == "MEASURED"
    years = 504 / 252
    want = sesoi.power_at(s["sesoi_annual_sharpe"], years, 1)
    dp = row["detection_power"]
    assert dp["state"] == "POPULATED" and dp["value"] == pytest.approx(want, abs=1e-4)
    assert dp["hypotheses"] == 1 and dp["name"] == rr.POWER_NAME
    assert "NOT power after deflation" in dp["basis"]
    assert row["fully_populated"] is True


def test_the_power_is_never_read_at_the_programme_count():
    """THE PLANT: a power computed at the count 7,188 would be far smaller."""
    row = _row(sesoi_inputs=INPUTS, pool_trials_before=7188)
    s = row["sesoi"]["sesoi_annual_sharpe"]
    at_count = sesoi.power_at(s, 2.0, 7188)
    assert row["detection_power"]["value"] != pytest.approx(at_count, abs=1e-3)
    assert row["detection_power"]["value"] == pytest.approx(
        _row(sesoi_inputs=INPUTS, pool_trials_before=1)["detection_power"]["value"])


def test_the_ratio_and_the_shortfall_are_the_windows_reading_against_the_sesoi():
    row = _row(sesoi_inputs=INPUTS)
    s = row["sesoi"]
    assert s["detectable_over_sesoi"] == pytest.approx(
        rr.detectable_effect(2.0, 1) / s["sesoi_annual_sharpe"], abs=1e-4)
    assert s["years_short"] == pytest.approx(
        max(0.0, s["years_for_80pct_power"] - 2.0), abs=0.01)
    assert row["label_basis"] == rr.LABEL_BASIS_ONE


def test_without_inputs_every_missing_one_is_named_and_power_stays_unknowable():
    """THE TWIN: the creation seam supplies none, and says why."""
    row = _row()
    dp = row["detection_power"]
    assert dp["state"] == "UNKNOWABLE"
    assert dp["null_kind"] == hr.NullKind.PERMITS_A_CLAIM.value
    for need in ("an all-in cost", "a deployed size", "bar volatility",
                 "belongs to no book"):
        assert need in row["sesoi"]["why"], need
    assert row["label"] == sesoi.UNMEASURED and row["fully_populated"] is False


def test_a_family_with_no_trade_profile_names_that_input():
    row = _row(family="lead_lag", sesoi_inputs=INPUTS)
    assert row["sesoi"]["state"] == "UNMEASURED"
    assert "trade profile for family 'lead_lag'" in row["sesoi"]["why"]
