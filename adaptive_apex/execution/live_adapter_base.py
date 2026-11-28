from __future__ import annotations

from abc import ABC, abstractmethod


class LiveAdapterBase(ABC):
    @abstractmethod
    def connect(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_latest_market_event(self, symbol: str) -> dict:
        raise NotImplementedError

    @abstractmethod
    def get_account_snapshot(self) -> dict:
        raise NotImplementedError

    @abstractmethod
    def get_open_positions(self) -> list[dict]:
        raise NotImplementedError

    @abstractmethod
    def submit_order(self, order_request: dict) -> dict:
        raise NotImplementedError

    @abstractmethod
    def get_order_status(self, order_id: str) -> dict:
        raise NotImplementedError

    @abstractmethod
    def cancel_order(self, order_id: str) -> dict:
        raise NotImplementedError

    @abstractmethod
    def list_open_orders(self, symbol: str | None = None) -> list[dict]:
        raise NotImplementedError

    @abstractmethod
    def get_ohlc_bars(self, symbol: str, interval_minutes: int) -> list:
        raise NotImplementedError