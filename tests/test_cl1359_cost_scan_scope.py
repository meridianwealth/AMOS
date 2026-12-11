"""CL-1359 (F310-COST-SCAN-BLIND): ARCH-06 section 39's T1 scan, the closing
test for R-002, could not see a cost rate named with the plain word `cost`,
and read nothing outside `adaptive_apex/`.

Plants (RED on the unchanged scan, each for the fault itself) and twins
(GREEN before and after: what the widened scan must still NOT call a cost
rate). The scanner is the conformance test's own, loaded by path so there is
one copy (the CL-829 test loads it the same way). Where a helper the build
adds is absent, the plant falls back to the unchanged scan's own regex, so a
RED on HEAD is the blind spot itself, never an AttributeError.
"""

from __future__ import annotations

import importlib.util
import json
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[1]


def _conf():
    spec = importlib.util.spec_from_file_location(
        "_cl1359_conf", REPO / "tests" / "test_cost_registry_conformance.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CONF = _conf()


def _hits(line: str, suffix: str = ".py") -> bool:
    fn = getattr(CONF, "_declares_cost_rate", None)
    if fn is not None:
        return fn(line, suffix)
    # The unchanged scan: Python declarations only, whatever the file type.
    return bool(CONF._COST_RATE_DECL.search(line))


def _scan_text(tmp_path, name: str, text: str) -> dict:
    p = tmp_path / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    try:
        return CONF._scan_cost_rates([name], root=tmp_path)
    except TypeError:  # the unchanged scan reads REPO_ROOT only
        found = 0
        for line in text.splitlines():
            if not line.strip().startswith("#") and _hits(line):
                found += 1
        return {name: found} if found else {}


# ------------------------------------------------------------------- plants


def test_plant_a_rate_named_with_the_plain_word_cost_is_seen():
    """The row's plant (1): a per-side cost rate under the most natural name."""
    assert _hits("PLANTED_SIDE_COST_BPS = 80.0")


def test_plant_the_paper_steps_own_parameter_name_is_seen():
    """`cost_side` is the parameter T1's paper step takes; `SIDE_COST` the name
    the paper stage once used (test_asset_class_authority)."""
    assert _hits("    cost_side: float = 0.0040,")
    assert _hits("SIDE_COST = 0.0040")
    assert _hits("COST_PER_SIDE = 0.004")


def test_plant_a_yaml_cost_key_is_seen(tmp_path):
    """The row's plant (3): configuration is in section 39's T1 scope."""
    assert _scan_text(tmp_path, "config/planted.yaml",
                      "economics:\n  planted_cost_bps: 80.0\n") == {
                          "config/planted.yaml": 1}


def test_plant_a_json_cost_key_is_seen(tmp_path):
    assert _scan_text(tmp_path, "config/planted.json",
                      '{\n  "side_cost_bps": 80.0\n}\n') == {
                          "config/planted.json": 1}


def test_plant_a_notebook_code_cell_is_seen(tmp_path):
    nb = {"cells": [
        {"cell_type": "markdown", "source": ["side_cost_bps = 80.0 in prose\n"]},
        {"cell_type": "code", "source": ["SIDE_COST_BPS = 80.0\n", "x = 1\n"]},
    ], "nbformat": 4}
    assert _scan_text(tmp_path, "notebooks/planted.ipynb", json.dumps(nb)) == {
        "notebooks/planted.ipynb": 1}


def test_plant_the_one_real_rate_outside_the_registry_is_counted():
    """family_convention.COST_ROUND_TRIP = 0.0020 (addendum 1075, R1 a priori)
    is executed by the tester and creation loops and was in no inventory."""
    assert CONF._scan_cost_rates(
        ["adaptive_apex/research/family_convention.py"]) == {
            "adaptive_apex/research/family_convention.py": 1}


def test_plant_a_script_rate_breaks_the_scripts_inventory():
    """The row's plant (2): scripts/ was outside T1's scope. A rate added to a
    script the inventory does not list is a breach."""
    breaches = getattr(CONF, "_inventory_breaches", None)
    assert breaches is not None, "no inventory check reads scripts/"
    known = dict(getattr(CONF, "_KNOWN_COST_RATES_IN_SCRIPTS", {}))
    new, grown = breaches({"scripts/t1_paper_run.py": 1}, known)
    assert new == ["scripts/t1_paper_run.py"] and grown == {}


def test_plant_scope_covers_every_tier_section_39_names():
    scope = getattr(CONF, "_t1_scope_files", None)
    assert scope is not None, "T1 has no scope beyond adaptive_apex"
    tiers = scope()
    assert set(tiers) == {"library", "scripts", "config", "fixtures", "notebooks"}
    assert "scripts/t1_paper_run.py" in tiers["scripts"]
    assert "config/system.yaml" in tiers["config"]
    assert CONF._REGISTRY_CONFIG not in tiers["config"]


# -------------------------------------------------------------------- twins


def test_twin_ratios_of_edge_to_cost_are_not_cost_rates():
    """economics.py sits on the decision path and carries ratios whose names
    contain `cost`; a ratio is dimensionless, not a rate."""
    for line in ("    min_edge_to_cost: float = 2.0,",
                 "            edge_to_cost=0.0,",
                 "            realistic_edge_to_cost=0.0,",
                 "    cost_amplification: float = 0.0"):
        assert not _hits(line), line


def test_twin_reads_and_edge_figures_are_not_declarations():
    for line in ('fee = market_event.get("fees_bps", 0.0)',
                 "edge_bps = 40.0",
                 "    expected_net_edge_bps: float = 150.0,",
                 "costs = compute(x)"):
        assert not _hits(line), line


def test_twin_the_decision_path_stays_clean():
    """T1a's strong claim still holds under the widened stem."""
    CONF.test_t1a_no_cost_rate_is_written_anywhere_on_the_decision_path()


def test_twin_cl829s_two_files_still_write_no_cost_rate():
    assert CONF._scan_cost_rates(["adaptive_apex/research/hold_route.py"]) == {}
    assert CONF._scan_cost_rates(["adaptive_apex/research/premium_stage.py"]) == {}
