from datetime import datetime, timezone

from adaptive_apex.runtime.reconcile import (
    ExpectedState,
    ReconcileConfig,
    reconcile,
    utc_now_iso,
)


class _FakeProvider:
    def __init__(self, broker_state: dict):
        self._broker_state = broker_state

    def get_broker_state(self) -> dict:
        return self._broker_state

    def cancel_order(self, order_id: str) -> dict:
        return {"order_id": order_id, "status": "CANCELED"}

    def cancel_all_orders_for_symbol(self, symbol: str) -> dict:
        return {"symbol": symbol, "status": "CANCELED"}


def test_utc_now_iso_formats_injected_timestamp():
    fixed = datetime(2026, 7, 28, 12, 0, 0, tzinfo=timezone.utc)

    assert utc_now_iso(fixed) == "2026-07-28T12:00:00Z"


def test_reconcile_with_injected_now_is_deterministic(tmp_path):
    broker_ts = "2026-07-28T12:00:00Z"
    fixed_now = datetime(2026, 7, 28, 12, 0, 2, tzinfo=timezone.utc)

    provider = _FakeProvider(
        {"ts": broker_ts, "positions": [], "orders": [], "fills": []}
    )
    expected = ExpectedState(ts=broker_ts)
    cfg = ReconcileConfig(artifacts_dir=str(tmp_path))

    result_a = reconcile(provider, expected, cfg, now=fixed_now)
    result_b = reconcile(provider, expected, cfg, now=fixed_now)

    assert result_a.ts == result_b.ts == "2026-07-28T12:00:02Z"
    assert result_a.stale is False
    assert result_b.stale is False


def test_reconcile_with_injected_now_detects_staleness_deterministically(tmp_path):
    broker_ts = "2026-07-28T12:00:00Z"
    fixed_now = datetime(2026, 7, 28, 12, 0, 30, tzinfo=timezone.utc)  # 30s later

    provider = _FakeProvider(
        {"ts": broker_ts, "positions": [], "orders": [], "fills": []}
    )
    expected = ExpectedState(ts=broker_ts)
    cfg = ReconcileConfig(artifacts_dir=str(tmp_path), stale_seconds_max=5)

    result = reconcile(provider, expected, cfg, now=fixed_now)

    assert result.stale is True
    assert result.ok_to_trade is False


def test_reconcile_without_injected_now_still_works(tmp_path):
    # Backward-compatible default path: omitting `now` still reads the wall
    # clock (legacy callers keep working), it just can no longer be forced
    # to do so from inside the function.
    provider = _FakeProvider(
        {"ts": utc_now_iso(), "positions": [], "orders": [], "fills": []}
    )
    expected = ExpectedState(ts="unused")
    cfg = ReconcileConfig(artifacts_dir=str(tmp_path))

    result = reconcile(provider, expected, cfg)

    assert result.ts.endswith("Z")
    assert result.stale is False
