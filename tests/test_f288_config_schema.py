"""F288 / CL-1233, CL-1325: the decision configuration is validated against its declared shape.

RED plants (written before the pipeline was wired, run on HEAD and seen to fail): a pipeline built on
a config that switches the economics gate off, admits a short direction, carries a typo, a string
"false", or a moved execution_quality value must REFUSE. GREEN twins: the same path on the shipped
config, and on a changed value of a key the code does read, builds.
"""
from __future__ import annotations

import copy
import importlib.util
import math
import pathlib
import re

import pytest
import yaml

from adaptive_apex.config import load_yaml

REPO = pathlib.Path(__file__).resolve().parents[1]


def _schema():
    from adaptive_apex.runtime import config_schema
    return config_schema


def _shipped():
    return copy.deepcopy(load_yaml("config/system.yaml"))


def _set(cfg, dotted, value):
    node = cfg
    parts = dotted.split(".")
    for p in parts[:-1]:
        node = node.setdefault(p, {})
    node[parts[-1]] = value
    return cfg


def _rename(cfg, dotted, new_leaf):
    node = cfg
    parts = dotted.split(".")
    for p in parts[:-1]:
        node = node[p]
    node[new_leaf] = node.pop(parts[-1])
    return cfg


def _pipeline(tmp_path, cfg):
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    p = tmp_path / "system.yaml"
    p.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    return RuntimePipeline(config_path=str(p))


# ── RED plants: the pipeline refuses ─────────────────────────────────────────

@pytest.mark.parametrize("mutate, kind, path", [
    (lambda c: _set(c, "gates.economics.enabled", False), "INERT_VALUE", "gates.economics.enabled"),
    (lambda c: _set(c, "gates.economics.require_long_direction", False), "INERT_VALUE",
     "gates.economics.require_long_direction"),
    (lambda c: _set(c, "gates.economics.use_realistic_edge_gate", "false"), "WRONG_TYPE",
     "gates.economics.use_realistic_edge_gate"),
    (lambda c: _rename(c, "gates.economics.min_net_edge_bps", "min_net_edge_bp"), "UNKNOWN_KEY",
     "gates.economics.min_net_edge_bp"),
    (lambda c: _set(c, "gates.execution_quality.eqs_trade_min", 50), "INERT_VALUE",
     "gates.execution_quality.eqs_trade_min"),
], ids=["gate-off", "short-direction", "string-false", "typo", "eqs-moved"])
def test_plant_the_pipeline_refuses_a_config_that_would_decide_nothing_or_be_misread(
        tmp_path, mutate, kind, path):
    with pytest.raises(ValueError) as exc:
        _pipeline(tmp_path, mutate(_shipped()))
    cs = _schema()
    assert isinstance(exc.value, cs.ConfigInvalid)
    assert (kind, path) in {(v.kind, v.path) for v in exc.value.violations}


# ── GREEN twins: the same path builds ────────────────────────────────────────

def test_twin_the_pipeline_builds_on_the_shipped_config(tmp_path):
    assert _pipeline(tmp_path, _shipped()) is not None


def test_twin_a_changed_value_of_a_key_the_code_reads_builds(tmp_path):
    pipe = _pipeline(tmp_path, _set(_shipped(), "gates.economics.min_net_edge_bps", 99.0))
    assert pipe.economics_engine.min_net_edge_bps == 99.0


# ── the schema against the file and the code ─────────────────────────────────

def test_the_shipped_system_yaml_validates_clean():
    assert _schema().validate(_shipped()) == ()


def test_every_config_keys_spec_is_declared_in_every_block_it_may_resolve_from():
    from adaptive_apex.runtime.config_resolution import CONFIG_KEYS
    declared = {l.path for l in _schema().SYSTEM_SCHEMA}
    missing = [f"{b}.{s.leaf}" for s in CONFIG_KEYS for b in s.blocks
               if f"{b}.{s.leaf}" not in declared]
    assert missing == []


def test_every_read_leaf_names_a_reader_that_carries_its_name():
    bad = []
    for leaf in _schema().SYSTEM_SCHEMA:
        if leaf.status != "READ":
            assert leaf.readers == ()
            continue
        assert leaf.readers, leaf.path
        name = leaf.path.rsplit(".", 1)[-1]
        pat = re.compile(r"[\"'](" + re.escape(name) + "|" + re.escape(leaf.path) + r")[\"']")
        for r in leaf.readers:
            if not pat.search((REPO / r).read_text(encoding="utf-8")):
                bad.append((leaf.path, r))
    assert bad == []


def _code_files():
    spec = importlib.util.spec_from_file_location(
        "measure_f288", REPO / "scripts" / "measure_f288_config_keys.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return list(m.code_files())


def test_no_code_reads_an_inert_or_documentary_leaf():
    """If someone wires one, this fails until the schema says READ and names the reader."""
    files = _code_files()
    found = []
    for leaf in _schema().SYSTEM_SCHEMA:
        if leaf.status == "READ":
            continue
        name = leaf.path.rsplit(".", 1)[-1]
        if name == "enabled":          # also the kill switch and `live.enabled`: checked below
            continue
        pat = re.compile(r"[\"']" + re.escape(name) + r"[\"']")
        found += [(leaf.path, rel) for rel, text in files if pat.search(text)]
    assert found == []
    for rel in ("adaptive_apex/runtime/pipeline.py", "adaptive_apex/runtime/economics.py"):
        text = (REPO / rel).read_text(encoding="utf-8")
        assert not re.search(r"econ_cfg\[[\"']enabled[\"']\]", text), rel


# ── the validator's own contract ─────────────────────────────────────────────

def test_an_absent_key_is_not_a_violation():
    cfg = _shipped()
    del cfg["gates"]["economics"]["min_confidence"]
    del cfg["paper"]
    assert _schema().validate(cfg) == ()


@pytest.mark.parametrize("value", [float("nan"), float("inf"), True, "25"])
def test_a_number_is_a_finite_int_or_float_and_never_a_bool(value):
    v = _schema().validate(_set(_shipped(), "gates.economics.min_net_edge_bps", value))
    assert [(x.kind, x.path) for x in v] == [("WRONG_TYPE", "gates.economics.min_net_edge_bps")]


def test_a_scalar_where_a_block_is_declared_is_refused():
    v = _schema().validate(_set(_shipped(), "gates.economics", "off"))
    assert [(x.kind, x.path) for x in v] == [("NOT_A_BLOCK", "gates.economics")]


def test_a_string_value_is_never_printed():
    cfg = _set(_shipped(), "kraken.api_secret", ["s3cr3t-value"])
    cfg = _set(cfg, "kraken.api_kye", "an0ther-s3cret")
    with pytest.raises(_schema().ConfigInvalid) as exc:
        _schema().require_valid(cfg, "test")
    assert "s3cr3t" not in str(exc.value)


def test_the_null_account_id_is_legal_and_nothing_else_is_nullable():
    cs = _schema()
    assert [l.path for l in cs.SYSTEM_SCHEMA if l.nullable] == ["ibkr.account_id"]
    v = cs.validate(_set(_shipped(), "live.enabled", None))
    assert [(x.kind, x.path) for x in v] == [("WRONG_TYPE", "live.enabled")]


def test_the_switch_census_names_every_on_off_key_and_its_value():
    cs = _schema()
    rows = {p: (s, v) for p, s, v in cs.switches(_shipped())}
    assert set(rows) == {l.path for l in cs.SYSTEM_SCHEMA if l.kind == "bool"}
    assert rows["gates.economics.enabled"] == ("INERT", True)
    assert rows["kraken.verify_tls"][1] == "ABSENT"
    assert all(isinstance(v, bool) or v == "ABSENT" for _, v in rows.values())


# ── CL-1325's second half: code-level switches ───────────────────────────────

def test_plant_the_switch_census_finds_a_switch_planted_in_code(tmp_path):
    from adaptive_apex.governance.switch_census import census
    pkg = tmp_path / "adaptive_apex"
    pkg.mkdir()
    (pkg / "planted.py").write_text(
        "import math\nNEW_GATE_SHADOW = True\nLIMIT_H: float = float('inf')\nOFF = math.inf\n"
        "lower_flag = True\nNAMED = 3\ndef f():\n    INNER = False\n", encoding="utf-8")
    got = {(s.name, s.value) for s in census(str(tmp_path), roots=("adaptive_apex",))}
    assert got == {("NEW_GATE_SHADOW", "True"), ("LIMIT_H", "inf"), ("OFF", "inf")}


def test_twin_the_census_of_the_tree_lists_the_switches_named_in_cl1325():
    from adaptive_apex.governance.switch_census import census
    got = {(s.path, s.name, s.value) for s in census(str(REPO))}
    for want in (("adaptive_apex/health/resource_watch.py", "LEAK_SHADOW", "True"),
                 ("adaptive_apex/runtime/exit_plan.py", "ENABLED_ON_LIVE_BOT", "False"),
                 ("adaptive_apex/testing/forward_judge.py", "CUSUM_H", "inf")):
        assert want in got
    assert len(got) >= 50          # measured 2026-12-24 at f322a558: 49 booleans, 1 infinite threshold
