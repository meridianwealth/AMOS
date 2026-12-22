"""F268 / CL-1117 — every real-order sender built its venue adapter with an EMPTY
config (`build_live_adapter(venue, {})`), which the factory refuses, so no T2 order,
unknown-order lookup, settlement or bar-loop `--live` send could run, and the
failure read as an ordinary REFUSED. `live_factory.build_configured_adapter` builds
from the venue's section of `config/system.yaml`, the source the live bot, the live
loop and the execution probe already use; a missing section refuses by name, with
no value in the message. HELD until CL-1187 and CL-1168 landed (ledger addendum
1653, Ruling 1); they landed at 6c25a946.

Note: research/R-CL1117-adapter-config.md. No network: adapters are constructed,
never connected."""
from __future__ import annotations

import ast
import pathlib

import pytest

from adaptive_apex.execution import live_factory as lf

REPO = pathlib.Path(__file__).resolve().parents[1]
SENDERS = (REPO / "scripts" / "t2_live_run.py", REPO / "scripts" / "loop_bars.py")


def _yaml(tmp_path, body):
    p = tmp_path / "system.yaml"
    p.write_text(body, encoding="utf-8")
    return p


def test_plant_cl1117_a_configured_kraken_section_builds_the_adapter(tmp_path, monkeypatch):
    monkeypatch.setenv("CL1117_K", "k-not-a-real-key")
    monkeypatch.setenv("CL1117_S", "c2VjcmV0")
    p = _yaml(tmp_path, "kraken:\n  api_key_env_var: CL1117_K\n  api_secret_env_var: CL1117_S\n")
    a = lf.build_configured_adapter("kraken", {}, config_path=p)
    assert type(a).__name__ == "LiveKrakenAdapter"


def test_plant_cl1117_a_configured_ibkr_section_builds_the_adapter(tmp_path):
    p = _yaml(tmp_path, "ibkr:\n  gateway_url: https://localhost:5000/v1/api\n  account_id: U0000000\n")
    a = lf.build_configured_adapter("ibkr", {}, config_path=p)
    assert type(a).__name__ == "LiveIBKRAdapter"


def test_plant_cl1117_a_missing_section_refuses_by_name_and_shows_no_value(tmp_path, monkeypatch):
    monkeypatch.setenv("CL1117_S", "c2VjcmV0")
    p = _yaml(tmp_path, "ibkr:\n  gateway_url: https://localhost:5000/v1/api\n")
    with pytest.raises(lf.AdapterUnconfigured) as e:
        lf.build_configured_adapter("kraken", {}, config_path=p)
    assert "CL-1117" in str(e.value) and "kraken" in str(e.value)
    assert "c2VjcmV0" not in str(e.value) and "localhost" not in str(e.value)


def test_twin_cl1117_an_explicit_config_is_used_as_given(tmp_path):
    p = _yaml(tmp_path, "ibkr:\n  gateway_url: https://from-file/v1/api\n")
    a = lf.build_configured_adapter("ibkr", {"gateway_url": "https://given/v1/api"},
                                    config_path=p)
    assert type(a).__name__ == "LiveIBKRAdapter"


def test_twin_cl1117_the_repo_config_names_both_venues():
    import yaml
    cfg = yaml.safe_load((REPO / "config" / "system.yaml").read_text(encoding="utf-8"))
    assert isinstance(cfg.get("kraken"), dict) and isinstance(cfg.get("ibkr"), dict)


def _builder_imports(path):
    """Every `from ...live_factory import NAME [as ALIAS]` in the file."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [(a.name, a.asname) for n in ast.walk(tree)
            if isinstance(n, ast.ImportFrom) and (n.module or "").endswith("live_factory")
            for a in n.names]


@pytest.mark.parametrize("path", SENDERS, ids=lambda p: p.name)
def test_plant_cl1117_every_sender_site_builds_through_the_configured_builder(path):
    imps = _builder_imports(path)
    assert imps, f"{path.name} imports no adapter builder"
    bare = [i for i in imps if i[0] == "build_live_adapter"]
    assert not bare, f"{path.name} still builds with the bare factory: {bare}"
    assert all(i[0] == "build_configured_adapter" for i in imps)
