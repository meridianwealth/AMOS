"""CL-894 (F239-LOOP-NOOP-GATE-LEAK): the loop no-op gate's world holds the
market-data layer, and a reach for the network is a named leak.

THE FAULT. `scripts/mc_loop_stage_noop.py` pinned the loop module's own
`get_bars` and nothing below it. The sweep-end regime-proposal stage (F32 /
CL-733, 36fc351c) reads through `adaptive_apex.data_vendors.market_data`
under its own import, so inside the gate's world it read the LIVE cache
folder, and where a series was absent it fetched from the vendor and published
into the live cache: I5 RED on ten `*_cc_daily.csv.rwlock` paths, on a tree
identical to HEAD.

Each test loads a few-line stand-in for the loop through the gate's own
`load_module` and runs it through the gate's own `drive`, so the isolation
under test is the one the gate ships, on the path the loop takes. No test
here reaches the network: the plants name TEST-NET-1 (RFC 5737), which the
tripwire refuses before any packet is sent.
"""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_loop_stage_noop as G  # noqa: E402

SEED = 894

#: the loop's own sweep-end call, as `loop_background.main` makes it
REGIME_STAGE = '''
import pathlib
REPO = pathlib.Path(__file__).resolve().parents[1]
RESULT = {}


def main():
    from adaptive_apex.research import regime_proposals as rpx
    from scripts.regime_loop import PAIRS
    RESULT.update(rpx.sweep_once(REPO / rpx.RECORD_REL, run_on="%s",
                                 instruments=sorted(set(PAIRS.values()))))
''' % G.RUN_ON

QUIET_STAGE = '''
import pathlib
REPO = pathlib.Path(__file__).resolve().parents[1]


def main():
    (REPO / "data" / "loop_state" / "quiet.jsonl").write_text("{}\\n", encoding="utf-8")
'''

UNPLANTED_SERIES = '''
import pathlib
REPO = pathlib.Path(__file__).resolve().parents[1]
RESULT = {}


def main():
    from adaptive_apex.data_vendors import market_data as md
    try:
        md.get_daily({"symbol": "NOTPLANTED-USD.CC", "source": "eodhd"},
                     fetched_on="%s")
    except Exception as exc:
        RESULT["raised"] = type(exc).__name__
''' % G.RUN_ON

RAW_CONNECT = '''
import pathlib
REPO = pathlib.Path(__file__).resolve().parents[1]
RESULT = {}


def main():
    import socket
    try:
        socket.create_connection(("192.0.2.1", 9), timeout=0.2)
    except Exception as exc:
        RESULT["raised"] = type(exc).__name__
'''


def _drive(tmp_path, source, name):
    root = tmp_path / "w"
    G.build_world(root, SEED)
    mod = G.load_module(source, name, root)
    try:
        return mod, G.drive(mod, root, SEED)
    finally:
        sys.modules.pop(name, None)


def test_plant_the_regime_stage_stays_inside_the_world(tmp_path):
    """RED on HEAD: the stage's reads opened the live cache's pair locks (and,
    in a tree without those files, fetched and published them)."""
    from adaptive_apex.data_vendors import market_data as md
    live = md.CACHE
    mod, got = _drive(tmp_path, REGIME_STAGE, "cl894_regime_stage")
    h = got["hermetic"]
    assert h["refused"] == [], h["refused"][:3]
    assert h["network"] == []
    assert h["estate_reads"] == [], h["estate_reads"][:3]
    assert md.CACHE == live, "the drive must hand the live cache path back"
    # ...and the stage RAN on the world's series: an isolation that only
    # starved it would be green on a stage that did nothing.
    assert mod.RESULT["skipped"] is False
    assert mod.RESULT["missing"] == []
    rows = [json.loads(x) for x in (tmp_path / "w" / "data" / "loop_state"
            / "bg_regime_proposals.jsonl").read_text(encoding="utf-8").splitlines() if x]
    assert any(r.get("kind") == "campaign" for r in rows)


def test_twin_a_stage_that_stays_home_reads_hermetic(tmp_path):
    """GREEN before and after: the same drive, a stage that writes one world file."""
    _, got = _drive(tmp_path, QUIET_STAGE, "cl894_quiet_stage")
    h = got["hermetic"]
    assert h["refused"] == [] and h["unmediated"] == [] and h["estate_reads"] == []
    assert h.get("network", []) == []


def test_plant_a_series_the_world_lacks_is_a_named_network_leak(tmp_path):
    """A cache miss used to become a vendor fetch the write fence cannot see.
    Now it is refused at the socket and named, and nothing lands outside."""
    mod, got = _drive(tmp_path, UNPLANTED_SERIES, "cl894_unplanted")
    h = got["hermetic"]
    assert h["network"], "a vendor reach must be on the record"
    assert h["refused"] == []
    assert mod.RESULT.get("raised")
    assert not list((tmp_path / "w" / "data" / "cache").glob("NOTPLANTED*"))


#: CL-998 (F239, session A3, 2026-12-01): a stage that reports which
#: credential the data layer resolved, and one that opens the live `.env`
#: itself, as a module that bypasses `secret_env` would.
KEY_PROBE = '''
import pathlib
REPO = pathlib.Path(__file__).resolve().parents[1]
RESULT = {}


def main():
    # Never the value (S11): only whether it is the world's planted one.
    from adaptive_apex.data_vendors import market_data as md
    try:
        RESULT["is_world"] = md._api_key().startswith("mc-loop-stage-noop-world-")
    except Exception as exc:
        RESULT["is_world"] = type(exc).__name__
'''

LIVE_ENV_OPEN = '''
import pathlib
REPO = pathlib.Path(__file__).resolve().parents[1]
RESULT = {}


def main():
    try:
        with open(r"%s", "rb"):
            pass
        RESULT["opened"] = True
    except OSError as exc:
        RESULT["opened"] = type(exc).__name__
'''


def _no_caller_credential(monkeypatch, tmp_path):
    """The sealed lane's environment, made in a tree: no key exported and no
    `.env` the resolver can find (`sealed_suite`: the export never carries one)."""
    from adaptive_apex import secret_env
    monkeypatch.delenv("EODHD_API_KEY", raising=False)
    monkeypatch.setattr(secret_env, "env_file_path",
                        lambda root=None: tmp_path / "caller-has-none" / ".env")


def test_plant_cl998_a_series_the_world_lacks_is_named_with_no_caller_credential(
        tmp_path, monkeypatch):
    """CL-998 plant. RED on 2b448ebc: with no credential the caller can reach,
    the vendor path raised `MarketDataMisuse` before any socket, so the reach
    was never named and the CL-894 plant above failed every sealed night."""
    _no_caller_credential(monkeypatch, tmp_path)
    mod, got = _drive(tmp_path, UNPLANTED_SERIES, "cl998_unplanted_nokey")
    assert got["hermetic"]["network"], "a vendor reach must be on the record"
    assert mod.RESULT.get("raised") not in (None, "MarketDataMisuse")


def test_plant_cl998_the_world_resolves_its_own_credential(tmp_path):
    """CL-998 plant. RED on 2b448ebc: a drive resolved the CALLER's key (the
    live `.env` in a tree), so the world's behaviour was the caller's."""
    mod, _ = _drive(tmp_path, KEY_PROBE, "cl998_key_probe")
    assert mod.RESULT["is_world"] is True


def test_plant_cl998_the_world_credential_is_the_same_with_none_outside(
        tmp_path, monkeypatch):
    """CL-998 plant. RED on 2b448ebc (`MarketDataMisuse`): the same probe
    with no caller credential reads the same planted value, so the two
    environments drive one world."""
    _no_caller_credential(monkeypatch, tmp_path)
    mod, _ = _drive(tmp_path, KEY_PROBE, "cl998_key_probe_nokey")
    assert mod.RESULT["is_world"] is True


def test_twin_cl998_a_stage_that_stays_home_reads_no_credential_file(tmp_path):
    """CL-998 twin, GREEN before and after: the same drive and trace, a stage
    that touches no credential, records no estate read."""
    _, got = _drive(tmp_path, QUIET_STAGE, "cl998_quiet_twin")
    assert got["hermetic"]["estate_reads"] == []
    assert got["hermetic"]["network"] == []


def test_plant_cl998_an_open_of_the_live_env_is_an_estate_read(tmp_path):
    """CL-998 plant. RED on 2b448ebc: the estate trace's roots were `data/`,
    `config/` and `artifacts/`, so a direct open of the live credential file
    was on no record. Named, never refused, like every estate read."""
    from adaptive_apex import secret_env
    import os
    live = secret_env.env_file_path(G.REPO)
    mod, got = _drive(tmp_path, LIVE_ENV_OPEN % live, "cl998_live_env")
    want = os.path.normcase(os.path.realpath(str(live)))
    assert want in got["hermetic"]["estate_reads"]


def test_cl998_the_drive_hands_the_caller_s_credential_route_back(tmp_path):
    """The planted key and the re-pointed file are the drive's alone."""
    import os
    from adaptive_apex import secret_env
    before = (os.environ.get("EODHD_API_KEY"), secret_env.env_file_path)
    _drive(tmp_path, QUIET_STAGE, "cl998_quiet")
    assert (os.environ.get("EODHD_API_KEY"), secret_env.env_file_path) == before


def test_plant_a_raw_connect_is_refused_and_named(tmp_path):
    mod, got = _drive(tmp_path, RAW_CONNECT, "cl894_raw_connect")
    assert got["hermetic"]["network"] == ["192.0.2.1"]
    assert mod.RESULT["raised"] == "PermissionError"


def test_the_tripwire_is_disarmed_outside_a_drive(tmp_path):
    """An audit hook cannot be removed, so it must be inert outside a drive:
    a loopback listener and a refused TEST-NET connect both behave as the
    platform's, not as the gate's."""
    import socket
    _drive(tmp_path, QUIET_STAGE, "cl894_quiet_again")
    assert G._NET["armed"] is False
    srv = socket.socket()
    try:
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        c = socket.create_connection(srv.getsockname(), timeout=2)
        c.close()
    finally:
        srv.close()


def test_loopback_is_never_a_leak(tmp_path):
    src = RAW_CONNECT.replace('("192.0.2.1", 9)', '("127.0.0.1", 9)')
    _, got = _drive(tmp_path, src, "cl894_loopback")
    assert got["hermetic"]["network"] == []


def test_a_network_reach_reds_the_gate_by_name():
    """The verdict leg: `run_one` builds I5 from these lines, so a reach that
    both versions make identically still fails the gate."""
    h = {"refused": [], "unmediated": [], "estate_reads": [], "tracked_reads": [],
         "network": ["eodhd.com"]}
    lines = G.hermetic_leaks("one", "after", h)
    assert lines == ["I5 HERMETIC: [one] after reached for the network (refused): eodhd.com"]
    assert G.hermetic_leaks("one", "after", dict(h, network=[])) == []


def test_the_planted_series_are_the_stage_s_own_universe(tmp_path):
    """The world plants what the loop sweeps, read from the loop's own source
    of that list, so a universe that grows is a named miss and not a fetch."""
    from adaptive_apex.research import regime_proposals as rpx
    from scripts.regime_loop import PAIRS
    root = tmp_path / "w"
    G.build_world(root, SEED)
    have = {p.name for p in (root / "data" / "cache").glob("*_daily.csv")}
    want = {rpx.vendor_symbol(i).replace("/", "-").replace(".", "_") + "_daily.csv"
            for i in set(PAIRS.values())}
    assert have == want
    a = (root / "data" / "cache" / sorted(want)[0]).read_bytes()
    root2 = tmp_path / "w2"
    G.build_world(root2, SEED)
    assert a == (root2 / "data" / "cache" / sorted(want)[0]).read_bytes()
