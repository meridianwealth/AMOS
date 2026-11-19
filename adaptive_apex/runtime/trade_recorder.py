from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any
from adaptive_apex.governance.locked_append import open_append


class TradeRecorder:
    def __init__(self, output_dir: str = "artifacts/paper"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.entries_path = self.output_dir / "entries.jsonl"
        self.exits_path = self.output_dir / "exits.jsonl"
        self.realized_path = self.output_dir / "realized_trades.jsonl"
        self.decisions_path = self.output_dir / "decisions.jsonl"

    def build_trade_id(self, symbol: str, entry_ts: str, bar_index: int,
                       mode: str) -> str:
        """Identify a trade by symbol, timestamp, bar and mode.

        Open item #30. This was ``f"{symbol}:{entry_ts}"``, which is a symbol
        plus a timestamp and nothing else — two trades on the same symbol at
        the same bar collide by construction, and every record written so far
        carries the single value ``BTC-USD:2026-06-10T00:00:00Z``. The bar index
        and mode come from `strategy_testing/t1_strategy_tester.py`'s existing
        `f"{symbol}:{ts}:{bar_index}:{self.mode}"`; the safe pattern already
        existed in the repo, the paper path just did not use it.
        """
        return f"{symbol}:{entry_ts}:{bar_index}:{mode}"

    def _to_jsonable(self, value: Any) -> Any:
        if value is None:
            return None

        if isinstance(value, (str, int, float, bool)):
            return value

        if is_dataclass(value):
            return self._to_jsonable(asdict(value))

        if isinstance(value, dict):
            return {str(k): self._to_jsonable(v) for k, v in value.items()}

        if isinstance(value, (list, tuple, set)):
            return [self._to_jsonable(v) for v in value]

        if hasattr(value, "__dict__"):
            return self._to_jsonable(vars(value))

        return str(value)

    def _append(self, path: Path, payload: dict) -> None:
        safe_payload = self._to_jsonable(payload)
        with open_append(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(safe_payload, ensure_ascii=False) + "\n")

    def record_decision(self, payload: dict) -> None:
        self._append(self.decisions_path, payload)

    def record_entry(self, payload: dict) -> None:
        self._append(self.entries_path, payload)

    def record_exit(self, payload: dict) -> None:
        self._append(self.exits_path, payload)

    def record_realized_trade(self, payload: dict) -> None:
        self._append(self.realized_path, payload)