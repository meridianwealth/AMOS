from __future__ import annotations

import hashlib


class TokenAlreadyUsedError(RuntimeError):
    pass


def compute_execution_token(
    symbol: str,
    venue: str,
    ts: str,
    side: str,
    quantity: float,
) -> str:
    # Deterministic, not random (§30 restart discipline, and the repo's own
    # determinism rule): the same decision inputs always yield the same
    # token, so a duplicate/replayed market event after a restart collides
    # with the token already consumed for it rather than minting a fresh one.
    blob = f"{symbol}|{venue}|{ts}|{side}|{quantity}".encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


class ExecutionTokenRegistry:
    def __init__(self, consumed: list[str] | set[str] | None = None):
        self._consumed: set[str] = set(consumed) if consumed else set()

    @property
    def consumed(self) -> set[str]:
        return set(self._consumed)

    def consume(self, token: str) -> None:
        if token in self._consumed:
            raise TokenAlreadyUsedError(f"execution token already used: {token}")
        self._consumed.add(token)

    def snapshot(self) -> dict:
        return {"consumed_tokens": sorted(self._consumed)}

    @classmethod
    def restore(cls, state: dict) -> "ExecutionTokenRegistry":
        return cls(state.get("consumed_tokens", []))
