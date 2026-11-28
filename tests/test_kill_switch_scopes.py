from pathlib import Path

from adaptive_apex.runtime.kill_switch import KillSwitch


def test_default_scope_preserves_existing_single_scope_path():
    # The pre-Milestone-7 contract: no scope, no explicit path -> the same
    # file every caller already relies on (run_live_loop.py, run_paper_live_loop.py).
    assert str(KillSwitch().path) == str(Path("data/kill_switch.json"))
    assert str(KillSwitch("data/kill_switch.json").path) == str(Path("data/kill_switch.json"))

    # An explicit path always wins, even if a scope is also given.
    scoped_with_explicit_path = KillSwitch(
        "data/kill_switch.json", scope="INSTRUMENT", scope_id="BTC-USD"
    )
    assert str(scoped_with_explicit_path.path) == str(Path("data/kill_switch.json"))


def test_kill_switch_missing_file_defaults_enabled_for_every_scope(tmp_path, monkeypatch):
    # RE-POINTED 2026-10-14 for the GLOBAL scope only (F73 / CL-230, ruled by
    # Hussain, dated note under ledger addendum 665): a missing GLOBAL file
    # now reads STOPPED, like a corrupted one. The three scoped switches keep
    # the missing-file default exactly as this test always pinned it — a
    # scoped file is written only when its stop fires. The name is kept so
    # the test's history stays one node.
    monkeypatch.chdir(tmp_path)

    global_result = KillSwitch().check()
    assert global_result["status"] == "MISSING_FILE_FAIL_CLOSED"
    assert global_result["enabled"] is False
    assert global_result["fail_closed"] is True

    for switch in (
        KillSwitch(scope="INSTRUMENT", scope_id="BTC-USD"),
        KillSwitch(scope="VENUE", scope_id="kraken"),
        KillSwitch(scope="STRATEGY", scope_id="v1"),
    ):
        result = switch.check()
        assert result["status"] == "MISSING_FILE_DEFAULT_ENABLED"
        assert result["enabled"] is True
        assert result["fail_closed"] is False


def test_kill_switch_scopes_do_not_collapse_into_each_other(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "kill_switch_INSTRUMENT_BTC-USD.json").write_text(
        '{"enabled": false}', encoding="utf-8"
    )

    global_switch = KillSwitch()
    btc_switch = KillSwitch(scope="INSTRUMENT", scope_id="BTC-USD")
    eth_switch = KillSwitch(scope="INSTRUMENT", scope_id="ETH-USD")

    assert btc_switch.path.name == "kill_switch_INSTRUMENT_BTC-USD.json"
    assert btc_switch.path != global_switch.path
    assert btc_switch.path != eth_switch.path

    btc_result = btc_switch.check()
    assert btc_result["status"] == "OK"
    assert btc_result["enabled"] is False
    assert btc_result["fail_closed"] is True

    # Neither the global scope nor a different instrument's scope reads the
    # BTC-USD file — each scope's disabled state stays contained to itself.
    # RE-POINTED 2026-10-14 (CL-230): containment is now asserted on the
    # global switch's STATUS, which reads its own missing file
    # (MISSING_FILE_FAIL_CLOSED, stopped by the ruling) and never the BTC-USD
    # file's OK-and-disabled record.
    global_result = global_switch.check()
    assert global_result["status"] == "MISSING_FILE_FAIL_CLOSED"
    assert global_result["path"] == str(global_switch.path)

    eth_result = eth_switch.check()
    assert eth_result["status"] == "MISSING_FILE_DEFAULT_ENABLED"
    assert eth_result["enabled"] is True


def test_kill_switch_scope_key_is_sanitized_for_the_filesystem():
    switch = KillSwitch(scope="VENUE", scope_id="kraken:spot")
    assert ":" not in switch.path.name
    assert switch.path.name == "kill_switch_VENUE_kraken_spot.json"
