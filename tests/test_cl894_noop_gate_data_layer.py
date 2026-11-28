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
