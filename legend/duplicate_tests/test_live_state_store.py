import json

from adaptive_apex.runtime.live_state_store import LiveStateStore


def test_live_state_store_saves_and_loads(tmp_path):
    path = tmp_path / "live_state.json"
    store = LiveStateStore(str(path))

    state = {
        "lifecycle": {
            "symbol": "BTC-USD",
            "state": "FLAT",
        },
        "orders": {},
    }

    store.save(state)
    loaded = store.load()

    assert loaded["status"] == "STATE_LOADED"
    assert loaded["fail_closed"] is False
    assert loaded["state"]["lifecycle"]["state"] == "FLAT"


def test_missing_state_fails_closed(tmp_path):
    path = tmp_path / "missing_live_state.json"
    store = LiveStateStore(str(path))

    loaded = store.load()

    assert loaded["status"] == "MISSING_STATE"
    assert loaded["fail_closed"] is True
    assert loaded["state"] is None


def test_corrupted_state_fails_closed(tmp_path):
    path = tmp_path / "live_state.json"
    path.write_text("{not valid json", encoding="utf-8")

    store = LiveStateStore(str(path))
    loaded = store.load()

    assert loaded["status"] == "CORRUPTED_STATE"
    assert loaded["fail_closed"] is True
    assert loaded["state"] is None


def test_unsupported_version_fails_closed(tmp_path):
    path = tmp_path / "live_state.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": "old_version",
                "saved_ts": 123,
                "state": {"lifecycle": {"state": "FLAT"}},
            }
        ),
        encoding="utf-8",
    )

    store = LiveStateStore(str(path))
    loaded = store.load()

    assert loaded["status"] == "UNSUPPORTED_STATE_VERSION"
    assert loaded["fail_closed"] is True