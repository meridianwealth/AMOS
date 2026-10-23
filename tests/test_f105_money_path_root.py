"""F105 MONEY-PATH-ROOT-ANCHOR — CL-369, CL-373, CL-374, CL-375.

The money path's singletons resolve under the code's own live root, never the
cwd; only code anchored at the machine's REGISTERED live root sends an order;
paper is its own mode with no credential and no order method; an estate copy
never inherits an arm. `scripts/mc_f105_money_path_root.py` is the gate (real
processes, a design simulation and the pre-fold source); these pin the parts.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.runtime import money_path as MP  # noqa: E402
from adaptive_apex.runtime import account_lock as AL  # noqa: E402


def _git_root(tmp: Path) -> Path:
    (tmp / ".git").mkdir(parents=True)
    return tmp


# ------------------------------------------------------------ the anchor
def test_the_anchor_is_the_codes_own_root_whatever_the_cwd(tmp_path, monkeypatch):
    here = MP.anchor_root()
    monkeypatch.chdir(tmp_path)
    assert MP.anchor_root() == here
    p = MP.paths("live")
    assert p.kill_switch.is_absolute() and str(p.kill_switch).startswith(str(here))
    assert not str(p.lock_dir).startswith(str(tmp_path))


def test_live_and_paper_share_no_switch_lock_folder_or_state(tmp_path):
    live, paper = MP.paths("live", tmp_path), MP.paths("paper", tmp_path)
    assert live.kill_switch != paper.kill_switch
    assert live.lock_dir != paper.lock_dir
    assert live.state != paper.state
    assert live.journal is not None and paper.journal is None
    assert live.kill_switch.name == "kill_switch.json"
    with pytest.raises(ValueError):
        MP.paths("sandbox", tmp_path)


def test_a_held_paper_lock_is_not_a_live_order_runner_to_the_alert_probe(tmp_path):
    live, paper = MP.paths("live", tmp_path), MP.paths("paper", tmp_path)
    lk = AL.AccountLock("kraken", account=MP.paper_account(None), lock_dir=str(paper.lock_dir))
    lk.acquire(started="T")
    try:
        assert AL.holders_elsewhere(str(live.lock_dir)) == []
        assert AL.holders_elsewhere(str(paper.lock_dir)) == ["kraken-paper"]
    finally:
        lk.release()


# ------------------------------------------------------------ the registry
def test_with_no_registry_an_order_runner_refuses_naming_the_way_to_register(tmp_path):
    v = MP.live_root_verdict(registry=tmp_path / "absent.json")
    assert not v["ok"] and "no live root is registered" in v["reason"]
    assert "tools/money_path.py register" in v["reason"]
    with pytest.raises(MP.NotLiveRoot):
        MP.require_live_root("test", registry=tmp_path / "absent.json")


def test_the_registered_root_is_allowed_and_any_other_root_is_refused(tmp_path):
    live = _git_root(tmp_path / "live")
    copy = _git_root(tmp_path / "copy")
    reg = tmp_path / "reg.json"
    MP.register_live_root(live, by="T", on="2026-10-23", registry=reg)
    assert MP.live_root_verdict(root=live, registry=reg)["ok"]
    v = MP.live_root_verdict(root=copy, registry=reg)
    assert not v["ok"] and "never sends an order" in v["reason"]


def test_an_unreadable_or_empty_registry_refuses(tmp_path):
    reg = tmp_path / "reg.json"
    for body in ("not json", "[1]", json.dumps({"live_root": ""})):
        reg.write_text(body, encoding="utf-8")
        assert not MP.live_root_verdict(root=tmp_path, registry=reg)["ok"]


def test_registration_refuses_a_release_a_non_tree_and_a_silent_replacement(tmp_path):
    reg = tmp_path / "reg.json"
    rel = tmp_path / "rel"
    rel.mkdir()
    (rel / "RELEASE.json").write_text(json.dumps({"live_root": str(tmp_path)}), encoding="utf-8")
    with pytest.raises(ValueError, match="release"):
        MP.register_live_root(rel, by="T", on="2026-10-23", registry=reg)
    plain = tmp_path / "plain"
    plain.mkdir()
    with pytest.raises(ValueError, match="git working tree"):
        MP.register_live_root(plain, by="T", on="2026-10-23", registry=reg)
    a, b = _git_root(tmp_path / "a"), _git_root(tmp_path / "b")
    MP.register_live_root(a, by="T", on="2026-10-23", registry=reg)
    with pytest.raises(ValueError, match="replace"):
        MP.register_live_root(b, by="T", on="2026-10-23", registry=reg)
    rec = MP.register_live_root(b, by="T", on="2026-10-23", registry=reg, replace=True, why="moved")
    assert rec["replaces"] == str(a)
    # one live root per machine: the replaced root is refused from now on
    assert not MP.live_root_verdict(root=a, registry=reg)["ok"]
    assert MP.live_root_verdict(root=b, registry=reg)["ok"]


# ------------------------------------------------------------ the scrub
def _planted_live(root: Path) -> Path:
    (root / "data" / "governance").mkdir(parents=True)
    (root / "data" / "live" / "locks").mkdir(parents=True)
    (root / "data" / "kill_switch.json").write_text('{"enabled": true}', encoding="utf-8")
    (root / "data" / "governance" / "probe_authorisation.json").write_text('{"armed": true}', encoding="utf-8")
    (root / "data" / "live" / "locks" / "live-kraken.holder.json").write_text('{"pid": 1}', encoding="utf-8")
    (root / ".env").write_text("K=v\n", encoding="utf-8")
    return root


def test_the_scrub_drops_arms_env_and_holder_records_and_keeps_the_switch(tmp_path):
    c = _planted_live(tmp_path / "c")
    removed = MP.scrub_copy(c)
    assert set(removed) == {"data/governance/probe_authorisation.json", ".env",
                            "data/live/locks/live-kraken.holder.json"}
    assert (c / "data" / "kill_switch.json").is_file()
    assert MP.scrub_copy(c) == []


def test_the_benchmarks_estate_copy_carries_no_arm(tmp_path):
    from adaptive_apex.health import benchmark as HB
    live = _planted_live(tmp_path / "live")
    dest = tmp_path / "copy"
    HB.make_estate_copy(str(live), str(dest))
    assert not (dest / "data" / "governance" / "probe_authorisation.json").exists()
    assert not (dest / "data" / "live" / "locks" / "live-kraken.holder.json").exists()
    assert (dest / "data" / "kill_switch.json").is_file()


def test_fix_blast_before_copy_calls_the_scrub():
    src = (REPO / "scripts" / "fix_blast.py").read_text(encoding="utf-8")
    body = src[src.index("def make_before("):src.index("def changed_files(")]
    assert "scrub_copy(dest)" in body


# ------------------------------------------------------------ paper
def test_the_paper_feed_has_no_order_method_and_no_credential():
    from adaptive_apex.execution.market_data_only import build_market_data_adapter, MarketDataOnly
    feed = build_market_data_adapter("kraken", {"api_key": "SHOULD-NOT-TRAVEL"})
    assert isinstance(feed, MarketDataOnly)
    for m in ("submit_order", "cancel_order", "cancel_all_orders_after", "verify_credentials",
              "get_account_snapshot", "list_open_orders", "_private_request"):
        assert not hasattr(feed, m), m
    inner = object.__getattribute__(feed, "_inner")
    assert inner.api_key == "" and inner.api_secret == ""
    assert callable(feed.get_latest_market_event) and callable(feed.get_ohlc_bars)
    with pytest.raises(AttributeError):
        feed.call_counter = 1


def test_the_paper_runner_reads_its_own_switch_and_builds_no_live_adapter():
    src = (REPO / "adaptive_apex" / "run_paper_live_loop.py").read_text(encoding="utf-8")
    assert "build_live_adapter(" not in src
    assert 'KillSwitch("data/kill_switch.json")' not in src
    assert "scope=money_path.PAPER_SCOPE" in src and "build_market_data_adapter(" in src
    assert "AccountLock(" in src and "money_path.paper_account(" in src


# ------------------------------------------------------------ the order senders
def test_every_order_sender_is_gated_and_holds_an_anchored_lock():
    sys.path.insert(0, str(REPO / "scripts"))
    import mc_f105_money_path_root as g
    found = g.sender_census(g._read_now)
    assert set(g.SENDERS) <= set(found), found
    assert all(v["gated"] and v["anchored_lock"] for v in found.values()), found


def test_the_live_loop_names_no_relative_money_path_literal():
    src = (REPO / "adaptive_apex" / "run_live_loop.py").read_text(encoding="utf-8")
    for lit in ('"data/kill_switch.json"', '"data/live_state.json"', "order_event_log.DEFAULT_PATH"):
        assert lit not in src, lit
    assert src.index("require_live_root(") < src.index("AccountLock(")


def test_the_probes_live_leg_is_gated_before_the_adapter_and_the_validate_run_is_not():
    src = (REPO / "scripts" / "crypto_probe_run.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    live_if = next(n for n in ast.walk(main) if isinstance(n, ast.If)
                   and ast.unparse(n.test) == "args.live")
    inside = ast.unparse(live_if)
    assert "require_live_root" in inside and "AccountLock(" in inside
    assert "LiveKrakenAdapter" not in ast.unparse(main)       # the adapter is built in _probe
    assert '"kill_switch.json"' not in src and "KillSwitch(" in src


def test_a_t2_order_is_refused_off_the_registered_root(monkeypatch):
    spec = importlib.util.spec_from_file_location("t2_live_run_f105", REPO / "scripts" / "t2_live_run.py")
    t2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t2)
    monkeypatch.setattr(MP, "live_root_verdict",
                        lambda *a, **k: {"ok": False, "reason": "planted copy"})
    cls = next(iter(t2.VENUE_BY_CLASS))
    out = t2._live_order("BTC-USD", cls, 10.0, "s1", "2026-10-23")
    assert out["state"] == "REFUSED" and "F105" in out["why"] and "planted copy" in out["why"]


def test_the_gate_conforms_to_r24():
    from tools import r24_conformance as r
    decl = r.read_r24(os.path.join(REPO, "scripts", "mc_f105_money_path_root.py"))
    assert r.conforms(decl) == []
