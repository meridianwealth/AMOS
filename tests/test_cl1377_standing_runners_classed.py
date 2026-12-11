"""CL-1377 (F168): every standing runner the estate starts carries an EXPLICIT pipeline class in
`trading_constraint.STAGE_PATHS`, so the R-CL683-1 classifier never reads an order sender or a cost
measurement as estate merely because its script was not listed.

THE GAP (R3): `stages_of` returns () (estate) for any path no entry matches, so `scripts/loop_bars.py` (the bar
loop, the daemon that sends sub-day live orders) and the cost runners voted ESTATE while the library each
drives voted pipeline, and nothing could tell an unlisted runner from a deliberate estate one (depth
challenge R09 group 6, item 6.3).

THE PLANTS (`test_plant_*`, RED on 52c98704): the six runners the row names class with the library they
drive; every runner in `scripts/daemon_manager.py` LOOPS and every scheduled `scripts/*.cmd` script is
classed explicitly (`unlisted_runners` is empty). THE TWINS (`test_twin_*`): a deliberate estate runner stays
estate; an unlisted script still votes estate (the default is unchanged); a runner added to LOOPS without an
entry is NAMED by `unlisted_runners`.
"""
from __future__ import annotations

import pathlib
import shutil

import pytest

from adaptive_apex.governance import trading_constraint as TC

REPO = pathlib.Path(__file__).resolve().parents[1]

NAMED = {
    "scripts/loop_bars.py": "adaptive_apex/runtime/bar_orders.py",
    "scripts/venue_fee_measure.py": "adaptive_apex/execution/cost_registry.py",
    "scripts/measure_per_instrument_cost.py": "adaptive_apex/execution/per_instrument_cost.py",
    "scripts/measure_kraken_kappa.py": "adaptive_apex/execution/kappa_estimate.py",
    "scripts/cost_sensitivity_weekly.py": "adaptive_apex/research/cost_sensitivity.py",
    "scripts/loop_fabric.py": "adaptive_apex/prospecting/presence.py",
}


@pytest.mark.parametrize("runner,library", sorted(NAMED.items()))
def test_plant_each_named_runner_classes_with_the_library_it_drives(runner, library):
    assert TC.stages_of(library), library
    assert TC.stages_of(runner) == TC.stages_of(library), runner


def test_plant_every_standing_and_scheduled_runner_is_classed_explicitly():
    assert TC.unlisted_runners(str(REPO)) == {}


def test_twin_a_deliberate_estate_runner_stays_estate():
    for p in ("scripts/loop_alerts.py", "scripts/loop_shared_watch.py", "scripts/run_backup.py",
              "scripts/run_health_checker.py", "scripts/run_health_watcher.py", "scripts/weekly_probe.py"):
        assert TC.stages_of(p) == (), p
        assert TC.classed_explicitly(p), p


def test_twin_an_unlisted_script_still_votes_estate_and_is_not_explicit():
    assert TC.stages_of("scripts/some_new_tool.py") == ()
    assert not TC.classed_explicitly("scripts/some_new_tool.py")


def test_twin_a_runner_added_to_the_daemon_without_an_entry_is_named(tmp_path):
    (tmp_path / "scripts").mkdir()
    src = (REPO / "scripts" / "daemon_manager.py").read_text(encoding="utf-8")
    src = src.replace('LOOPS = {\n', 'LOOPS = {\n    "planted": (["scripts/loop_planted.py"], "x.log"),\n', 1)
    (tmp_path / "scripts" / "daemon_manager.py").write_text(src, encoding="utf-8")
    assert TC.unlisted_runners(str(tmp_path)) == {"planted": "scripts/loop_planted.py"}
