"""F28 / CL-1109: one nonce sequence per Kraken API key across processes.

PLANTS (red on HEAD 62616e1b, before the build): each of the three signers
takes the key's turn when it issues its own nonce, so a nonce already issued
for the key by ANOTHER process (state ahead of the clock) is never undercut;
two processes on one key never issue the same or a decreasing nonce; the turn
is held across the send, so a second process cannot sign while the first's
request is in flight; a refused turn reaches the bot as a certain not-placed.
TWINS (green on both): an injected nonce is used as given and touches no
state; the key never appears on disk.
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import textwrap
import time

import pytest

from adaptive_apex.execution import key_turn as kt

SECRET = base64.b64encode(b"secret").decode()
FAR_AHEAD = 9_000_000_000_000  # a nonce far above any clock_ms this century


def _turn(tmp_path, key="KEY", **kw):
    return kt.KeyTurn(key, lock_dir=str(tmp_path), **kw)


def _seed(turn, last):
    os.makedirs(turn.lock_dir, exist_ok=True)
    with open(turn.state_path, "w", encoding="utf-8") as fh:
        json.dump({"last": last}, fh)


# ---------------------------------------------------------------- plants

def test_plant_capture_never_undercuts_the_keys_last_nonce(tmp_path):
    from adaptive_apex.connectors.venue_telemetry import fetch_kraken_fills
    turn = _turn(tmp_path)
    _seed(turn, FAR_AHEAD)          # another process's counter ran ahead
    seen = []

    def post(payload):
        seen.append(int(payload["nonce"]))
        return {"error": [], "result": {"trades": {}, "count": 0}}

    fetch_kraken_fills(api_key="KEY", api_secret=SECRET, post=post, turn=turn)
    assert seen and min(seen) > FAR_AHEAD
    assert turn.last() == max(seen)


def test_plant_fee_measure_never_undercuts_the_keys_last_nonce(tmp_path):
    from adaptive_apex.execution import venue_fee_measure as vf
    turn = _turn(tmp_path)
    _seed(turn, FAR_AHEAD)
    seen = {}

    def post(url, data, headers):
        seen["nonce"] = int(data["nonce"])
        return {"error": [], "result": {"fees": {}}}

    vf.kraken_trade_volume(api_key="KEY", api_secret=SECRET, instruments=["BTC-USD"],
                           run_on="2026-12-22", post=post, turn=turn)
    assert seen["nonce"] == FAR_AHEAD + 1 and turn.last() == FAR_AHEAD + 1


def test_plant_live_adapter_never_undercuts_the_keys_last_nonce(tmp_path):
    from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
    a = LiveKrakenAdapter({"api_key": "KEY", "api_secret": SECRET})
    a._key_turn = _turn(tmp_path)
    _seed(a._key_turn, FAR_AHEAD)
    seen = {}

    def send(method, url, operation, **kw):
        seen["nonce"] = int(kw["data"]["nonce"])
        return {"error": [], "result": {}}

    a._send = send
    a._private_request("Balance")
    assert seen["nonce"] == FAR_AHEAD + 1


_CHILD = textwrap.dedent("""
    import json, sys, time
    sys.path.insert(0, sys.argv[1])
    from adaptive_apex.execution.key_turn import KeyTurn
    lock_dir, n, offset_ms, hold = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
    t = KeyTurn("KEY", lock_dir=lock_dir, clock=lambda: time.time() + offset_ms / 1000.0)
    out = []
    for _ in range(n):
        with t.turn() as nonce:
            start = time.perf_counter_ns()
            time.sleep(hold)          # the 'send', held inside the turn
            out.append([nonce, time.time_ns(), start])
    print(json.dumps(out))
""")


def _children(tmp_path, specs):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    script = tmp_path / "child.py"
    script.write_text(_CHILD, encoding="utf-8")
    procs = [subprocess.Popen([sys.executable, str(script), root, str(tmp_path / "turns"),
                               str(n), str(off), str(hold)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
             for n, off, hold in specs]
    outs = []
    for p in procs:
        o, e = p.communicate(timeout=120)
        assert p.returncode == 0, e
        outs.append(json.loads(o))
    return outs


def test_plant_two_processes_on_one_key_issue_strictly_increasing_nonces(tmp_path):
    """One process's clock runs 60 s ahead (the counter-ahead case the row
    names); the other's does not. Read in the order the turns were held, the
    nonces must rise strictly, with no duplicate."""
    a, b = _children(tmp_path, [(60, 60_000, 0.002), (60, 0, 0.002)])
    rows = sorted(a + b, key=lambda r: r[1])           # by time the send ended
    nonces = [r[0] for r in rows]
    assert len(set(nonces)) == len(nonces) == 120
    assert nonces == sorted(nonces), "a later send carried a lower nonce"


def test_plant_the_turn_is_held_across_the_send(tmp_path):
    """While one process holds the turn through a slow send, another cannot
    take it: its sends end at least one hold apart."""
    a, b = _children(tmp_path, [(3, 0, 0.3), (3, 0, 0.3)])
    ends = sorted(r[1] for r in a + b)
    gaps = [(y - x) / 1e9 for x, y in zip(ends, ends[1:])]
    assert min(gaps) >= 0.25, f"two sends overlapped inside one key's turn: {gaps}"


def test_plant_a_refused_turn_is_a_certain_not_placed(tmp_path, monkeypatch):
    from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
    from adaptive_apex.execution.venue_errors import VenueError
    from adaptive_apex.runtime.order_rejection import RejectionClass
    a = LiveKrakenAdapter({"api_key": "KEY", "api_secret": SECRET})
    a._key_turn = _turn(tmp_path, timeout=0.2)
    sent = []
    a._send = lambda *x, **k: sent.append(1) or {"error": [], "result": {}}
    import threading
    err = {}

    def other():
        try:
            a._private_request("AddOrder", {"pair": "XBTUSD"})
        except Exception as exc:  # noqa: BLE001
            err["e"] = exc

    with _turn(tmp_path).turn():              # another caller holds the key
        th = threading.Thread(target=other)
        th.start()
        th.join(5)
    e = err.get("e")
    assert isinstance(e, VenueError), e
    assert e.codes == (kt.KEY_TURN_BUSY,)
    assert e.rejection_class == RejectionClass.TRANSIENT
    assert not e.order_may_exist and not sent


# ----------------------------------------------------------------- twins

def test_twin_an_injected_nonce_is_used_as_given_and_touches_no_state(tmp_path, monkeypatch):
    from adaptive_apex.connectors.venue_telemetry import fetch_kraken_fills
    from adaptive_apex.execution import venue_fee_measure as vf
    monkeypatch.setenv("AMOS_KEY_TURN_DIR", str(tmp_path / "turns"))
    seen = []
    fetch_kraken_fills(api_key="KEY", api_secret=SECRET, nonce=7,
                       post=lambda p: seen.append(p["nonce"]) or
                       {"error": [], "result": {"trades": {}, "count": 0}})
    vf.kraken_trade_volume(api_key="KEY", api_secret=SECRET, instruments=["BTC-USD"],
                           run_on="2026-12-22", nonce=9,
                           post=lambda u, d, h: seen.append(d["nonce"]) or
                           {"error": [], "result": {"fees": {}}})
    assert seen == ["7", "9"]
    assert not os.path.exists(tmp_path / "turns")


def test_twin_the_key_never_appears_on_disk(tmp_path):
    key = "THE-ACTUAL-KEY-VALUE"
    t = _turn(tmp_path, key=key)
    with t.turn():
        pass
    for name in os.listdir(tmp_path):
        assert key not in name
        assert key not in (tmp_path / name).read_text(encoding="utf-8", errors="ignore")


def test_twin_two_keys_have_two_sequences(tmp_path):
    a, b = _turn(tmp_path, key="K1"), _turn(tmp_path, key="K2")
    assert a.lock_path != b.lock_path
    _seed(a, FAR_AHEAD)
    with b.turn() as n:
        assert n < FAR_AHEAD
