"""Regression tests for the IBKR session keepalive (added 2026-08-05).

The defect these lock against, observed live three times: the iserver
session lapses when idle, `connect()` tickled exactly once and nothing
tickled thereafter, and `POST /iserver/reauthenticate` could not revive a
lapsed session. During the authorized buy -> confirm fill -> sell sequence
a lapse between legs would strand a real open position, so the keepalive is
a precondition for that trade rather than a nicety.

The clock is injected throughout — these tests never sleep, and the
interval logic is exercised deterministically."""

import pytest

from adaptive_apex.connectors.ibkr_adapter import IBKRAdapter, IBKRConfig
from adaptive_apex.connectors.ibkr_state_provider import IBKRStateConfig
from adaptive_apex.execution.live_ibkr_adapter import LiveIBKRAdapter


class _FakeResponse:
    def __init__(self, status_code=200, json_data=None):
        self.status_code = status_code
        self._json_data = json_data if json_data is not None else {}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self._json_data


class _Clock:
    """Manually advanced clock — no sleeping, fully deterministic."""

    def __init__(self, now: float = 1000.0):
        self.now = now

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def _adapter(clock, interval_s: float = 60.0):
    cfg = IBKRConfig(gateway_url="https://localhost:5000",
                     keepalive_interval_s=interval_s)
    adapter = IBKRAdapter(cfg, clock=clock)
    calls = []

    def fake_get(url, *a, **k):
        calls.append(url)
        return _FakeResponse(json_data={"authenticated": True, "session": "x"})

    adapter.s.get = fake_get           # type: ignore[method-assign]
    return adapter, calls


def _tickles(calls) -> int:
    return sum(1 for u in calls if u.endswith("/v1/api/tickle"))


def test_first_keepalive_always_tickles():
    """Never-tickled is distinct from tickled-long-ago; the first call must
    fire rather than compare against a fabricated zero timestamp."""
    clock = _Clock()
    adapter, calls = _adapter(clock)
    assert adapter.seconds_since_tickle() is None
    assert adapter.keepalive() is True
    assert _tickles(calls) == 1


def test_keepalive_does_not_tickle_again_within_the_interval():
    clock = _Clock()
    adapter, calls = _adapter(clock, interval_s=60.0)
    adapter.keepalive()
    assert _tickles(calls) == 1

    clock.advance(59.0)
    assert adapter.keepalive() is False
    assert _tickles(calls) == 1, "tickled early — would hammer the gateway"


def test_keepalive_tickles_once_the_interval_has_elapsed():
    clock = _Clock()
    adapter, calls = _adapter(clock, interval_s=60.0)
    adapter.keepalive()

    clock.advance(60.0)
    assert adapter.keepalive() is True
    assert _tickles(calls) == 2


def test_repeated_calls_in_a_tight_poll_loop_cost_one_tickle():
    """The realistic call pattern: keepalive() invoked every poll iteration.
    It must be cheap when it decides not to fire — no network call at all."""
    clock = _Clock()
    adapter, calls = _adapter(clock, interval_s=60.0)
    for _ in range(50):
        adapter.keepalive()
        clock.advance(1.0)          # 50 seconds of polling total
    assert _tickles(calls) == 1


def test_a_long_poll_loop_keeps_tickling_across_intervals():
    """The case that matters: waiting minutes for a fill must not let the
    session lapse."""
    clock = _Clock()
    adapter, calls = _adapter(clock, interval_s=60.0)
    for _ in range(60):
        adapter.keepalive()
        clock.advance(5.0)          # 300 seconds of polling
    # Tickles land at t=0, 60, 120, 180, 240 -> 5. The loop's final
    # keepalive() runs at t=295 and only THEN advances to 300, so t=300 is
    # never passed in. (Written as 6 first; the test caught the off-by-one
    # in the expectation, not in the adapter.)
    assert _tickles(calls) == 5
    # The invariant that actually matters: polling never lets the session go
    # idle past the interval — the moment it reaches it, the next call
    # fires. (Asserting `seconds_since_tickle() < 60` here would be wrong:
    # this reads AFTER the loop's final advance, with no keepalive call
    # following it, so it is exactly 60.0 by construction.)
    assert adapter.seconds_since_tickle() == 60.0
    assert adapter.keepalive() is True
    assert _tickles(calls) == 6


def test_force_tickles_regardless_of_the_interval():
    clock = _Clock()
    adapter, calls = _adapter(clock, interval_s=60.0)
    adapter.keepalive()
    assert adapter.keepalive(force=True) is True
    assert _tickles(calls) == 2


def test_tickle_updates_the_timestamp_so_keepalive_respects_it():
    """An explicit tickle() (e.g. connect()'s) must count as a keepalive,
    not leave the adapter thinking it has never tickled."""
    clock = _Clock()
    adapter, calls = _adapter(clock, interval_s=60.0)
    adapter.tickle()
    assert adapter.seconds_since_tickle() == 0.0
    assert adapter.keepalive() is False
    assert _tickles(calls) == 1


def test_keepalive_failure_is_not_swallowed():
    """A failing keepalive means the session is in trouble. During a live
    order sequence that is exactly when to stop, not to keep polling
    against a dead session."""
    clock = _Clock()
    cfg = IBKRConfig(gateway_url="https://localhost:5000")
    adapter = IBKRAdapter(cfg, clock=clock)
    adapter.s.get = lambda *a, **k: _FakeResponse(status_code=401)  # type: ignore[method-assign]
    with pytest.raises(RuntimeError):
        adapter.keepalive()


def test_live_adapter_exposes_keepalive_and_delegates():
    clock = _Clock()
    market_cfg = IBKRConfig(gateway_url="https://localhost:5000")
    state_cfg = IBKRStateConfig(gateway_url="https://localhost:5000", account_id="U1")
    live = LiveIBKRAdapter(market_cfg, state_cfg, {"ISUS": "59731455"})
    live.market._clock = clock
    calls = []
    live.market.s.get = lambda url, *a, **k: (  # type: ignore[method-assign]
        calls.append(url), _FakeResponse(json_data={"authenticated": True})
    )[1]

    assert live.keepalive() is True
    assert _tickles(calls) == 1
    clock.advance(10.0)
    assert live.keepalive() is False
    assert _tickles(calls) == 1


def test_is_session_live_distinguishes_dead_from_merely_idle():
    """keepalive() keeps a live session alive; it cannot resurrect a dead
    one. The two must be separately observable — that distinction is what
    the three failed live attempts turned on."""
    market_cfg = IBKRConfig(gateway_url="https://localhost:5000")
    state_cfg = IBKRStateConfig(gateway_url="https://localhost:5000", account_id="U1")
    live = LiveIBKRAdapter(market_cfg, state_cfg, {})

    live.market.s.get = lambda *a, **k: _FakeResponse(  # type: ignore[method-assign]
        json_data={"authenticated": False})
    assert live.is_session_live() is False

    live.market.s.get = lambda *a, **k: _FakeResponse(  # type: ignore[method-assign]
        json_data={"authenticated": True})
    assert live.is_session_live() is True
