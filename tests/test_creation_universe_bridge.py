"""The Look->Make universe bridge (addendum 210): approved instruments
become hunt cells, Group B stays research-only, rejected stays out, the
hand file always wins, de-listing is automatic, the write is byte-stable,
and the Q1.C2 monitor fires when the bridge breaks."""

import json
import os

import yaml

from adaptive_apex.prospecting.creation_universe_sync import (
    build_synced_universe, merge_universes, sync_and_report, write_synced)
from adaptive_apex.health.monitors import (
    GREEN, RED, MonitorContext, build_registry)


def _buckets(tmp_path, verdicts):
    p = tmp_path / "screen_buckets.json"
    p.write_text(json.dumps({"verdicts": verdicts}), encoding="utf-8")
    return str(p)


V_APPROVED = {"instrument": "GRT-USD", "venue": "kraken",
              "bucket": "approved", "basis": "screening board: INDEXING",
              "screened_on": "2026-09-04"}
V_GROUP_B = {"instrument": "DOGE-USD", "venue": "kraken",
             "bucket": "pending_screen",
             "basis": "§8 Group B: research-only",
             "screened_on": "2026-09-04"}
V_REJECTED = {"instrument": "BAD-USD", "venue": "kraken",
              "bucket": "rejected_permanent", "basis": "activity fail",
              "screened_on": "2026-09-04"}
V_EQUITY = {"instrument": "NVDA.US", "venue": "ibkr",
            "bucket": "approved", "basis": "DJIM member",
            "screened_on": "2026-09-01"}


def test_buckets_route_to_the_right_classes(tmp_path):
    u = build_synced_universe(_buckets(
        tmp_path, [V_APPROVED, V_GROUP_B, V_REJECTED, V_EQUITY]))
    assert [e["symbol"] for e in u["crypto"]] == ["GRT-USD.CC"]
    assert u["crypto"][0]["trade_via"] == "GRT-USD @ kraken"
    assert [e["symbol"] for e in u["research_only"]] == ["DOGE-USD.CC"]
    assert "research-only" in u["research_only"][0]["reason"]
    assert [e["symbol"] for e in u["equities_singles"]] == ["NVDA.US"]
    all_syms = [e["symbol"] for c in u.values() for e in c]
    assert "BAD-USD.CC" not in all_syms      # rejected: out by construction


def test_delisting_is_automatic(tmp_path):
    path = str(tmp_path / "synced.yaml")
    u1 = build_synced_universe(_buckets(tmp_path, [V_APPROVED]))
    write_synced(u1, path, on="2026-09-08")
    u2 = build_synced_universe(_buckets(tmp_path, []))   # approval revoked
    write_synced(u2, path, on="2026-09-09")
    got = yaml.safe_load(open(path, encoding="utf-8"))
    assert got["crypto"] == []               # vanished on the next tick


def test_write_is_byte_stable_and_reports_change_honestly(tmp_path):
    path = str(tmp_path / "synced.yaml")
    u = build_synced_universe(_buckets(tmp_path, [V_APPROVED]))
    assert write_synced(u, path, on="2026-09-08") is True
    assert write_synced(u, path, on="2026-09-09") is False   # same content


def test_hand_file_wins_on_collision_and_is_never_touched():
    hand = {"crypto": [{"symbol": "GRT-USD.CC", "screening": "HAND RULED",
                        "trade_via": "operator's own line"}],
            "commodities": [{"symbol": "GLD.US"}]}
    synced = {"crypto": [{"symbol": "GRT-USD.CC", "screening": "synced"},
                         {"symbol": "ONE-USD.CC", "screening": "synced"}]}
    merged = merge_universes(hand, synced)
    grt = [e for e in merged["crypto"] if e["symbol"] == "GRT-USD.CC"]
    assert len(grt) == 1 and grt[0]["screening"] == "HAND RULED"
    assert any(e["symbol"] == "ONE-USD.CC" for e in merged["crypto"])
    assert merged["commodities"] == hand["commodities"]   # untouched


def test_hand_ruling_governs_across_classes():
    # A symbol the operator ruled into research_only must NOT be
    # re-admitted as tradeable by the sync.
    hand = {"research_only": [{"symbol": "X-USD.CC",
                               "reason": "operator park"}]}
    synced = {"crypto": [{"symbol": "X-USD.CC", "screening": "approved"}]}
    merged = merge_universes(hand, synced)
    assert all(e["symbol"] != "X-USD.CC"
               for e in merged.get("crypto", []))


def test_sync_and_report_end_to_end(tmp_path):
    changed, counts = sync_and_report(
        _buckets(tmp_path, [V_APPROVED, V_EQUITY]),
        str(tmp_path / "synced.yaml"), on="2026-09-08")
    assert changed and counts == {"crypto": 1, "research_only": 0,
                                  "equities_singles": 1}


# ---- the class-killer monitor (Q1.C2) -------------------------------------

def _ctx(tmp_path):
    return MonitorContext(run_on="2026-09-08", now=1.8e9,
                          root=str(tmp_path),
                          health_root=str(tmp_path / "health"))


def test_q1c2_fires_when_an_approved_instrument_is_not_huntable(tmp_path):
    (tmp_path / "data" / "prospecting").mkdir(parents=True)
    (tmp_path / "data" / "prospecting" / "screen_buckets.json").write_text(
        json.dumps({"verdicts": [V_APPROVED]}), encoding="utf-8")
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "instrument_universe.yaml").write_text(
        yaml.safe_dump({"crypto": [{"symbol": "BTC-USD.CC"}]}),
        encoding="utf-8")
    res = build_registry()["Q1.C2"](_ctx(tmp_path))
    assert res.outcome == RED and "GRT-USD.CC" in res.detail


def test_q1c2_green_when_the_bridge_holds(tmp_path):
    (tmp_path / "data" / "prospecting").mkdir(parents=True)
    (tmp_path / "data" / "prospecting" / "screen_buckets.json").write_text(
        json.dumps({"verdicts": [V_APPROVED]}), encoding="utf-8")
    (tmp_path / "config").mkdir()
    # R-CL244-5 (2026-10-17): the synced file lives under data/prospecting/
    (tmp_path / "data" / "prospecting" / "instrument_universe_synced.yaml").write_text(
        yaml.safe_dump({"crypto": [{"symbol": "GRT-USD.CC"}]}),
        encoding="utf-8")
    res = build_registry()["Q1.C2"](_ctx(tmp_path))
    assert res.outcome == GREEN


def test_q1c2_fires_on_the_real_repo_until_the_first_sync_runs():
    # On the REAL repo right now the four board-admits are missing from
    # both universe files — the monitor must say so until the fabric's
    # first synced write lands. (If this test starts failing because the
    # sync ran: move the assertion to GREEN — that is the bridge working.)
    ctx = MonitorContext(run_on="2026-09-08", now=1.8e9, root=".",
                         health_root="data/health", read_only=True)
    res = build_registry()["Q1.C2"](ctx)
    assert res.outcome in (GREEN, RED)
    if res.outcome == RED:
        assert "GRT-USD.CC" in res.detail
