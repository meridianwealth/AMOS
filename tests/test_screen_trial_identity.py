"""CL-113 — a screen's trial id names the RULE it measured, not only the shape.

Before 2026-10-07 the id was ``SCREEN-{instrument}-{shape}-{date}-01``, spelled
once by `edge_screen.open_screen` and again by the live loop's reuse probe. The
loop's 16 effects collapse onto 6 shapes, so 10 of 16 effects found the first
effect's id in the pool and spawned or died on a verdict computed on a
different rule's positions, registering no trial of their own (measured,
`scripts/measure_screen_core.py` M6).

These tests pin the repair in both places it had to land: the ONE spelling
(`screen_trial_id`), and the loop's use of it for every record it builds.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from adaptive_apex.research.edge_screen import (
    ScreenMisuse, ScreenRecord, open_screen, screen_trial_id)
from adaptive_apex.research.trial_registry import read

REPO = Path(__file__).resolve().parents[1]
LOOP = REPO / "scripts" / "loop_background.py"


def _ku(rule, **kw):
    base = dict(instrument="BTC-USD.CC 1D", position="hold while above",
                window_bars=50, direction="positive", shape="ma_cross",
                tier="known_unknown",
                hypothesis="trend-followers chase a crossing for weeks after",
                rule=rule)
    base.update(kw)
    return ScreenRecord(**base)


def test_two_rules_of_one_shape_get_two_ids_and_two_trials(tmp_path):
    pool = tmp_path / "pool.jsonl"
    a = open_screen(pool, _ku("faber_sma"), date="2026-10-07")
    b = open_screen(pool, _ku("macd"), date="2026-10-07")
    assert a.trial_id != b.trial_id
    assert a.trial_id == "SCREEN-BTC-USD.CC 1D-MA_CROSS-FABER_SMA-2026-10-07-01"
    assert len(read(pool)) == 2, "each rule spends its OWN trial"


def test_the_same_rule_on_the_same_date_is_still_idempotent(tmp_path):
    """The probe's legitimate job survives: same rule, same positions."""
    rec = _ku("macd")
    pool = tmp_path / "pool.jsonl"
    t = open_screen(pool, rec, date="2026-10-07")
    assert screen_trial_id(rec, date="2026-10-07") == t.trial_id


def test_a_record_without_a_rule_keeps_the_shape_keyed_id():
    """Six other runners probe the shape-keyed spelling; they must not move."""
    rec = _ku(None)
    assert (screen_trial_id(rec, date="2026-08-28")
            == "SCREEN-BTC-USD.CC 1D-MA_CROSS-2026-08-28-01")


def test_a_blank_rule_is_refused():
    with pytest.raises(ScreenMisuse):
        _ku("   ")


def test_the_basis_names_the_rule(tmp_path):
    t = open_screen(tmp_path / "p.jsonl", _ku("hull_ma"), date="2026-10-07")
    assert "Rule hull_ma." in t.basis


def _pipeline():
    tree = ast.parse(LOOP.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "run_cell_pipeline":
            return node
    raise AssertionError("run_cell_pipeline is gone")


def test_every_screen_record_the_loop_builds_names_its_rule():
    calls = [n for n in ast.walk(_pipeline())
             if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "ScreenRecord"]
    assert len(calls) == 3, f"expected the three tier branches, found {len(calls)}"
    for c in calls:
        kws = {k.arg: k.value for k in c.keywords}
        assert "rule" in kws, "a ScreenRecord without its rule re-opens CL-113"
        assert getattr(kws["rule"], "id", None) == "eff_name"


def test_the_probe_is_spelled_by_the_one_function_and_nowhere_else():
    fn = _pipeline()
    src = ast.get_source_segment(LOOP.read_text(encoding="utf-8"), fn)
    assert "screen_trial_id(srec" in src
    joined = [n for n in ast.walk(fn) if isinstance(n, ast.JoinedStr)]
    for j in joined:
        lits = "".join(v.value for v in j.values
                       if isinstance(v, ast.Constant) and isinstance(v.value, str))
        assert not lits.startswith("SCREEN-"), (
            "the loop spells a SCREEN- id by hand again — two spellings of one "
            "key is how the rule fell out of it")
