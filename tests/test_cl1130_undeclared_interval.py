"""F131 / CL-1130: a strategy row with no declared interval is never stepped as daily on a guess.

Before: `scripts/t1_paper_run.py` read `interval = s.get("interval") or "1d"` (and T0, intake and
re-entry the same), so a row without an interval was stepped on daily bars with nothing recorded.
After: `intake.declared_interval` is the one owner. It reads the row's declaration, then the
pool's spawn record (`instrument_bar_size`), then the date rule (a row dated before 2026-09-01,
when the estate first stepped another bar size, was judged on 1d); otherwise it refuses, and
where the row and the spawn record disagree it refuses (R4 (a)). T0 and T1 hold a refused row by
name and write every resolved-not-declared basis to their snapshot.

PLANTS fail on HEAD 0d140b5d (no `declared_interval`; the stations default silently).
"""
from __future__ import annotations

import json
import pathlib

import pytest

from adaptive_apex.testing import intake
from adaptive_apex.research.trial_registry import Trial, TrialType, register

REPO = pathlib.Path(__file__).resolve().parents[1]
SID = "S-T-1130"


def _pool(tmp_path, bar="AMD.US 1d"):
    p = tmp_path / "pool.jsonl"
    register(p, Trial(trial_id=SID, date="2026-11-01", trial_type=TrialType.EPISODE,
                      strategy_id=SID, family="breakout", instrument_bar_size=bar,
                      basis="spawned from shape breakout for the CL-1130 plant"))
    return p


def _ledger(tmp_path, **extra):
    p = tmp_path / "bg_passes.jsonl"
    row = {"strategy_id": SID, "family": "breakout", "instrument": "AMD.US",
           "final_pass": True, "batch_id": f"BG-{SID}", "run_on": "2026-11-01", **extra}
    p.write_text(json.dumps(row) + "\n", encoding="utf-8")
    return p


# ---------------------------------------------------------------- the owner
def test_plant_an_undeclared_post_cutover_row_with_no_spawn_bar_is_refused():
    """PLANT. Before the fix nothing refused it: every reader substituted 1d."""
    row = {"strategy_id": SID, "verified_on": "2026-11-02"}
    with pytest.raises(intake.UndeclaredInterval, match="CL-1130"):
        intake.declared_interval(row, dated_by="verified_on", spawn_bar=None)


def test_plant_a_row_whose_interval_contradicts_its_spawn_record_is_refused():
    """PLANT, R4 (a): two owners of one bar size disagree; the contradiction is the finding."""
    row = {"strategy_id": SID, "interval": "4h", "verified_on": "2026-11-02"}
    with pytest.raises(intake.UndeclaredInterval, match="spawn record states 1d"):
        intake.declared_interval(row, dated_by="verified_on", spawn_bar="1d")


def test_twin_a_declared_row_is_read_as_declared():
    row = {"strategy_id": SID, "interval": "4h", "verified_on": "2026-11-02"}
    assert intake.declared_interval(row, dated_by="verified_on", spawn_bar="4h") == ("4h", "declared")


def test_twin_an_undeclared_row_takes_its_spawn_records_bar_size_and_says_so():
    iv, basis = intake.declared_interval({"strategy_id": SID, "verified_on": "2026-11-02"},
                                         dated_by="verified_on", spawn_bar="1h")
    assert iv == "1h" and "spawn record" in basis


def test_twin_a_pre_cutover_row_resolves_to_daily_with_its_date_as_the_basis():
    """The three live rows (S-BG-0238, S-BG-0239, BH-ISUS-001, verified 2026-08-30) are this case
    when their spawn record is unreadable."""
    iv, basis = intake.declared_interval({"strategy_id": "S-BG-0238", "verified_on": "2026-08-30"},
                                         dated_by="verified_on", spawn_bar=None)
    assert iv == "1d" and "2026-08-30" in basis and intake.FIRST_NON_DAILY_ON in basis


def test_spawn_bar_sizes_reads_only_intervals_the_estate_serves(tmp_path):
    p = _pool(tmp_path, bar="AMD.US 1d")
    register(p, Trial(trial_id="S-T-BASKET", date="2026-11-01", trial_type=TrialType.EPISODE,
                      strategy_id="S-T-BASKET", family="x", instrument_bar_size="basket (SPY)",
                      basis="a basket spawn with no bar size token"))
    got = intake.spawn_bar_sizes(p)
    assert got.get(SID) == "1d" and "S-T-BASKET" not in got
    assert intake.spawn_bar_sizes(tmp_path / "absent.jsonl") == {}


# ---------------------------------------------------------------- the intake door
def test_plant_intake_refuses_a_feed_row_whose_interval_contradicts_its_spawn(tmp_path):
    led = _ledger(tmp_path, interval="4h")
    feed = {"strategy_id": SID, "family": "breakout", "instrument": "AMD.US",
            "final_pass": True, "batch_id": f"BG-{SID}", "run_on": "2026-11-01", "interval": "4h"}
    with pytest.raises(intake.IntakeHalted, match="spawn record states 1d"):
        intake.verify(feed, pool_path=_pool(tmp_path, "AMD.US 1d"), passes_path=led,
                      verified_on="2026-11-02")


def test_twin_intake_admits_an_undeclared_feed_row_on_its_spawn_bar(tmp_path):
    led = _ledger(tmp_path)
    feed = {"strategy_id": SID, "family": "breakout", "instrument": "AMD.US",
            "final_pass": True, "batch_id": f"BG-{SID}", "run_on": "2026-11-01"}
    v = intake.verify(feed, pool_path=_pool(tmp_path, "AMD.US 4h"), passes_path=led,
                      verified_on="2026-11-02")
    assert v.interval == "4h"


# ---------------------------------------------------------------- the stations
@pytest.mark.parametrize("script", ["scripts/t0_parity_run.py"])  # T1 joins when A10 releases it
def test_plant_the_stations_read_the_bar_size_from_its_owner(script):
    """PLANT. HEAD's stations read `s.get("interval") or "1d"`; each now reads the owner, holds a
    refused row by name, and writes the resolved basis to its snapshot."""
    src = (REPO / script).read_text(encoding="utf-8")
    assert 's.get("interval") or "1d"' not in src
    assert "declared_interval(" in src and "spawn_bar_sizes(" in src
    assert '"interval_basis": interval_basis' in src
    assert "except UndeclaredInterval" in src
