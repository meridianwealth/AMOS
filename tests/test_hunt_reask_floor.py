"""The information-increment floor (hunt_config.reask_min_new_bars):
break-tests for needs_reask — the floor binds, fresh cells pass, exact
boundaries behave, no-advance never re-asks, and the config carries the
ruled default."""

import importlib.util
import pathlib

import yaml


def _mod():
    spec = importlib.util.spec_from_file_location(
        "loop_background_under_test",
        pathlib.Path("scripts/loop_background.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _dates(n, start=1):
    return [f"2026-01-{d:02d}" for d in range(start, start + n)]


def test_fresh_cell_always_asks():
    m = _mod()
    assert m.needs_reask([], _dates(30), floor=21)


def test_single_bar_advance_is_refused():
    m = _mod()
    series = _dates(30)
    assert not m.needs_reask([series[-2]], series, floor=21)


def test_floor_boundary_exact():
    m = _mod()
    series = _dates(30)
    # asked at bar 9: 21 bars follow -> exactly the floor -> re-ask
    assert m.needs_reask([series[8]], series, floor=21)
    # asked at bar 10: 20 bars follow -> below the floor -> refuse
    assert not m.needs_reask([series[9]], series, floor=21)


def test_no_advance_never_reasks_even_with_floor_one():
    m = _mod()
    series = _dates(30)
    assert not m.needs_reask([series[-1]], series, floor=1)


def test_floor_one_restores_per_bar_reasks():
    m = _mod()
    series = _dates(30)
    assert m.needs_reask([series[-2]], series, floor=1)


def test_latest_prior_ask_governs_not_the_first():
    m = _mod()
    series = _dates(30)
    # an old ask long ago plus a recent one: the RECENT one binds
    assert not m.needs_reask([series[0], series[-2]], series, floor=21)


def test_config_carries_the_ruled_default():
    cfg = yaml.safe_load(open("config/hunt_config.yaml", encoding="utf-8"))
    assert cfg.get("reask_min_new_bars") == 21
