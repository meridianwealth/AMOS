"""F73 — CL-267 and CL-268 as Hussain ruled them on 2026-10-15 (ledger
addendum 724, verbatim "accept").

CL-267: the reader decodes a UTF-8 BOM before parsing; every other rule is
unchanged. CL-268: a CORRUPTED or MISSING reading is re-read once, after about
0.3 s, before the live loop halts; a written `false` halts at once.

The plants failed on HEAD before the build. The twins marked (HEAD) passed on
HEAD and still pass; those exercising `check_settled` are twins of the new
mechanism (it did not exist on HEAD) and pass after.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.runtime.kill_switch import KillSwitch

BOM = b"\xef\xbb\xbf"
REPO = Path(__file__).resolve().parents[1]


def _halts(r):
    return (not r["enabled"]) or r["fail_closed"]


class _Script:
    """A switch file whose content changes on the injected sleep: the first
    read sees `first`, every read after the sleep sees `then`."""

    def __init__(self, path, first, then):
        self.path, self.then, self.slept = path, then, []
        self._put(first)

    def _put(self, body):
        if body is None:
            self.path.unlink(missing_ok=True)
        else:
            self.path.write_bytes(body)

    def sleep(self, s):
        self.slept.append(s)
        self._put(self.then)


# ---------------------------------------------------------------- plants ---

@pytest.mark.parametrize("body", [b'{"enabled": true}', b'{\r\n  "enabled": true\r\n}'])
def test_plant_a_bom_prefixed_rearm_reads_go(tmp_path, body):
    p = tmp_path / "kill_switch.json"
    p.write_bytes(BOM + body)
    r = KillSwitch(str(p)).check()
    assert (r["status"], r["enabled"], r["fail_closed"]) == ("OK", True, False)


@pytest.mark.parametrize("first", [None, b"", b'{"enab'])
def test_plant_one_transient_bad_read_does_not_halt_the_live_loop(tmp_path, first):
    s = _Script(tmp_path / "kill_switch.json", first, b'{"enabled": true}')
    r = KillSwitch(str(s.path)).check_settled(sleep=s.sleep)
    assert not _halts(r) and r["reread"] is True
    assert s.slept == [pytest.approx(0.3)]


def test_plant_the_live_loop_reads_the_settled_switch():
    src = (REPO / "adaptive_apex" / "run_live_loop.py").read_text(encoding="utf-8")
    assert "kill_switch.check_settled()" in src
    assert "ks = kill_switch.check()" not in src


# ----------------------------------------------------------------- twins ---

@pytest.mark.parametrize("body", [b'{"enabled": false}', b'{"enabled": "true"}',
                                  b'[true]', b'{}'])
def test_twin_a_bom_never_turns_a_stop_into_a_go(tmp_path, body):
    # (HEAD) every one of these halted on HEAD and still halts.
    p = tmp_path / "kill_switch.json"
    p.write_bytes(BOM + body)
    assert _halts(KillSwitch(str(p)).check())


def test_twin_a_utf16_file_still_reads_corrupted(tmp_path):
    # (HEAD) only a UTF-8 BOM is decoded; nothing else is loosened.
    p = tmp_path / "kill_switch.json"
    p.write_bytes('{"enabled": true}'.encode("utf-16"))
    assert KillSwitch(str(p)).check()["status"] == "CORRUPTED_FILE"


def test_twin_a_written_false_halts_at_once_with_no_reread(tmp_path):
    s = _Script(tmp_path / "kill_switch.json", b'{"enabled": false}', b'{"enabled": true}')
    r = KillSwitch(str(s.path)).check_settled(sleep=s.sleep)
    assert _halts(r) and s.slept == [] and "reread" not in r


@pytest.mark.parametrize("first, then", [(None, None), (b"", b""), (b"[]", b"[]"),
                                         (None, b'{"enabled": false}')])
def test_twin_a_switch_still_bad_on_the_reread_halts(tmp_path, first, then):
    s = _Script(tmp_path / "kill_switch.json", first, then)
    r = KillSwitch(str(s.path)).check_settled(sleep=s.sleep)
    assert _halts(r) and r["reread"] is True and len(s.slept) == 1


def test_twin_a_healthy_switch_is_read_once(tmp_path):
    s = _Script(tmp_path / "kill_switch.json", b'{"enabled": true}', None)
    r = KillSwitch(str(s.path)).check_settled(sleep=s.sleep)
    assert not _halts(r) and s.slept == []


def test_twin_a_missing_scoped_file_is_never_reread(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    slept = []
    r = KillSwitch(scope="INSTRUMENT", scope_id="BTC-USD").check_settled(sleep=slept.append)
    assert r["status"] == "MISSING_FILE_DEFAULT_ENABLED" and slept == []


def test_the_gate_holds_on_a_small_run():
    import scripts.mc_cl267_cl268_bom_and_reread as gate
    res = gate.run([20261015], n_fuzz=120, race_trials=20)
    assert all(res[k]["ok"] for k in ("B1", "B2", "B3")), res
