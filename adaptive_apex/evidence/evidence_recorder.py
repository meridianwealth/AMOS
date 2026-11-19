from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal
from adaptive_apex.governance.locked_append import open_append


EvidenceType = Literal[
    "CANDIDATE_DECISION",
    "TRADE_OPENED",
    "TRADE_CLOSED",
]


@dataclass(frozen=True)
class EvidenceRow:
    evidence_type: EvidenceType
    ts: str
    symbol: str
    venue: str
    mode: str
    strategy: str
    payload: dict[str, Any] = field(default_factory=dict)


class EvidenceRecorder:
    """
    Soldier-side evidence recorder.

    Responsibility:
    - write factual JSONL evidence
    - no learning
    - no strategy decisions
    - no gate changes
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, row: EvidenceRow) -> None:
        with open_append(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(row), sort_keys=True, default=str) + "\n")

    def record_candidate_decision(
        self,
        *,
        ts: str,
        symbol: str,
        venue: str,
        mode: str,
        strategy: str,
        decision: dict[str, Any],
        alpha: Any,
        cost: Any,
        economics: Any,
        alpha_diagnostics: dict[str, Any] | None,
    ) -> None:
        self.record(
            EvidenceRow(
                evidence_type="CANDIDATE_DECISION",
                ts=ts,
                symbol=symbol,
                venue=venue,
                mode=mode,
                strategy=strategy,
                payload={
                    "decision": decision or {},
                    "alpha": _to_dict(alpha),
                    "cost": _to_dict(cost),
                    "economics": _to_dict(economics),
                    "alpha_diagnostics": alpha_diagnostics or {},
                },
            )
        )

    def record_trade_opened(
        self,
        *,
        ts: str,
        symbol: str,
        venue: str,
        mode: str,
        strategy: str,
        position: Any,
    ) -> None:
        self.record(
            EvidenceRow(
                evidence_type="TRADE_OPENED",
                ts=ts,
                symbol=symbol,
                venue=venue,
                mode=mode,
                strategy=strategy,
                payload={
                    "position": _to_dict(position),
                },
            )
        )

    def record_trade_closed(
        self,
        *,
        ts: str,
        symbol: str,
        venue: str,
        mode: str,
        strategy: str,
        trade: Any,
    ) -> None:
        self.record(
            EvidenceRow(
                evidence_type="TRADE_CLOSED",
                ts=ts,
                symbol=symbol,
                venue=venue,
                mode=mode,
                strategy=strategy,
                payload={
                    "trade": _to_dict(trade),
                },
            )
        )


def _to_dict(obj: Any) -> dict[str, Any]:
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "__dataclass_fields__"):
        return asdict(obj)
    if hasattr(obj, "__dict__"):
        return dict(obj.__dict__)
    return {"value": str(obj)}