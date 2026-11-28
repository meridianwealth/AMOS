from __future__ import annotations

import hashlib


class TokenAlreadyUsedError(RuntimeError):
    pass


def canonical_blob(*parts) -> bytes:
    """**THE ONE CANONICALISER. Extracted 2026-08-14 for H1's `inputs_hash`.**

    The convention was already here, inside `compute_execution_token`:
    pipe-joined fields, UTF-8, sha256. H1 needs the same discipline over a
    signal's inputs, and a SECOND canonicaliser over the overlapping
    `(ts, symbol)` tuple would be R-002's shape — two spellings of one rule,
    drifting the first time either was touched.

    So the rule moved here and both callers use it. `compute_execution_token`
    hashes exactly the bytes it hashed before; a test pins that.

    `None` is rendered as an empty field rather than the string "None": a
    missing input and the literal word must not collide.
    """
    rendered = "|".join("" if p is None else str(p) for p in parts)
    return rendered.encode("utf-8")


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
    return hashlib.sha256(
        canonical_blob(symbol, venue, ts, side, quantity)).hexdigest()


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
