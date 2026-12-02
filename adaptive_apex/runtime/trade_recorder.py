"""The paper and live recorders' stores, and the decision store's key (CL-785).

CL-785 (register row D10, `HC-DQ-DECISION-KEY`), the gap named before the
build: decision rows were appended with symbol, venue, status, stage, decision,
intent and edge fields and NO key and NO time, so no reader could key,
deduplicate or date a decision; the paper path still wrote them that way, the
recorder accepted any payload, and nothing declared the 1.54 million old rows.
Measured 2026-12-02 on the live tree: every row of the three stores below lacks
both `decision_id` and `ts_origin`; none carries any clock at all, so they
cannot be back-filled from their own content.

What this module now does, beyond what the D10 check needs:
* the WRITER refuses an unkeyed decision (`record_decision`), so the defect
  cannot be re-created by a new caller;
* the READER (`read_decisions`, `count_decisions`) keys and de-duplicates, and
  REFUSES a count while any row in the counted span lacks the key;
* the old rows are DECLARED UNKEYABLE BY NAME (`UNKEYABLE_DECLARED`): each
  store's measured rows and byte boundary. Rows past a boundary are held to the
  key. A store shorter than its boundary was rewritten, and is refused (S6).

Provenance (R1): the key convention is the estate's own (`pipeline.py`
`_open_decision`: `f"{symbol}@{ts}"`); the declared figures are DERIVED FROM
DATA, the live tree's three stores measured 2026-12-02 (rows by line count,
bytes by size); the schema version starts at 1, chosen a priori. Research:
`research/R-CL785-decision-key.md`.
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path
from typing import Any, Dict, List, Union
from adaptive_apex.governance.locked_append import open_append

#: The decision row's schema version, from the first keyed row (chosen a
#: priori; Overeem, Spoor & Jansen 2021 on event schema evolution).
DECISION_SCHEMA_VERSION = 1


class DecisionKeyAbsent(ValueError):
    """A decision row has no key, or a count was asked over rows without one."""


def decision_key(symbol: Any, ts_origin: Any) -> str:
    """`symbol@ts_origin`: the estate's one decision-id convention."""
    return f"{symbol}@{ts_origin}"


@dataclass(frozen=True)
class Unkeyable:
    """A store's id-less prefix, declared by name: `rows` lines in its first
    `bytes` bytes, measured on `measured_on`."""
    rows: int
    bytes: int
    measured_on: str
    why: str


_WHY = ("written before CL-785 with no decision_id, no ts_origin and no clock "
        "field of any kind, so no key or data time can be back-filled from the "
        "row's own content; kept whole (S6), never rewritten")

#: DERIVED FROM DATA: the live tree's stores, measured 2026-12-02 by session
#: A4 (rows = line count, bytes = file size; every row lacked both fields).
UNKEYABLE_DECLARED: Dict[str, Unkeyable] = {
    "artifacts/live/decisions.jsonl":
        Unkeyable(rows=12_513, bytes=11_704_868, measured_on="2026-12-02", why=_WHY),
    "artifacts/paper/decisions.jsonl":
        Unkeyable(rows=129, bytes=131_145, measured_on="2026-12-02", why=_WHY),
    "artifacts/paper_test/decisions.jsonl":
        Unkeyable(rows=1_529_463, bytes=4_405_447_413, measured_on="2026-12-02",
                  why=_WHY + "; 48 of its lines do not parse as JSON (F177's planted residue)"),
}


@dataclass
class DecisionRead:
    """What a decision store holds, keyed."""
    path: str
    rows: List[dict]                 # distinct keyed rows, first occurrence kept
    duplicates: int = 0              # keyed rows repeating an earlier key
    unkeyed: int = 0                 # rows past any declared boundary with no key
    unreadable: int = 0              # lines past the boundary that are not JSON objects
    declared_unkeyable: int = 0      # rows inside the declared prefix, reported not read
    declaration: Union[Unkeyable, None] = None


def _declared_for(path: Union[str, Path]) -> Union[Unkeyable, None]:
    norm = os.path.abspath(str(path)).replace("\\", "/")
    for rel, decl in UNKEYABLE_DECLARED.items():
        if norm.endswith("/" + rel):
            return decl
    return None


def read_decisions(path: Union[str, Path]) -> DecisionRead:
    """Read a decision store keyed. The declared prefix is skipped by its byte
    boundary and reported; every row after it is held to the key."""
    decl = _declared_for(path)
    out = DecisionRead(path=str(path), rows=[], declaration=decl)
    if not os.path.exists(path):
        return out
    size = os.path.getsize(path)
    start = 0
    if decl is not None:
        if size < decl.bytes:
            raise DecisionKeyAbsent(
                f"{path} is {size} bytes, shorter than its declared unkeyable "
                f"prefix of {decl.bytes} bytes ({decl.rows} rows, measured "
                f"{decl.measured_on}): the store was rewritten (S6). Refused.")
        start = decl.bytes
        out.declared_unkeyable = decl.rows
    seen = set()
    with open(path, "rb") as f:
        f.seek(start)
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            try:
                row = json.loads(line.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                out.unreadable += 1
                continue
            if not isinstance(row, dict):
                out.unreadable += 1
                continue
            key = row.get("decision_id")
            if not key or row.get("ts_origin") in (None, ""):
                out.unkeyed += 1
                continue
            if key in seen:
                out.duplicates += 1
                continue
            seen.add(key)
            out.rows.append(row)
    return out


def count_decisions(path: Union[str, Path]) -> int:
    """The number of distinct keyed decisions, or REFUSED while any row past
    the declared prefix has no key or cannot be read (D10's done-when)."""
    read = read_decisions(path)
    bad = read.unkeyed + read.unreadable
    if bad:
        total = bad + len(read.rows) + read.duplicates
        raise DecisionKeyAbsent(
            f"{path}: {bad} of {total} rows past the declared prefix carry no "
            f"key ({read.unkeyed} unkeyed, {read.unreadable} unreadable); a "
            f"count over them is refused, not returned (CL-785, D10).")
    return len(read.rows)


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
        """Append one decision row, KEYED (CL-785, register row D10).

        The row must carry `ts_origin`, the market event's own time (never the
        wall clock, S8), and its key is `symbol@ts_origin`, the one decision-id
        convention this estate already uses (`pipeline._open_decision`,
        `LiveBot`'s CL-70 row). A row without a data time is REFUSED here,
        before it is written, rather than appended unkeyable; a supplied key
        that disagrees with the row's own fields is refused too. A repeat of
        the same key is a re-decision of the same event, and the reader
        (`read_decisions`) counts it once and reports it.
        """
        row = dict(payload)
        ts = row.get("ts_origin")
        symbol = row.get("symbol")
        if ts in (None, "", "None") or symbol in (None, ""):
            raise DecisionKeyAbsent(
                f"a decision row needs its symbol and ts_origin (the market "
                f"event's own time) to be keyed; got symbol={symbol!r}, "
                f"ts_origin={ts!r}. Refused, not written (CL-785).")
        key = decision_key(symbol, ts)
        if row.get("decision_id") not in (None, key):
            raise DecisionKeyAbsent(
                f"decision_id {row['decision_id']!r} disagrees with the row's "
                f"own symbol@ts_origin {key!r}. Refused (CL-785).")
        row["decision_id"] = key
        row["v"] = DECISION_SCHEMA_VERSION
        self._append(self.decisions_path, row)

    def record_entry(self, payload: dict) -> None:
        self._append(self.entries_path, payload)

    def record_exit(self, payload: dict) -> None:
        self._append(self.exits_path, payload)

    def record_realized_trade(self, payload: dict) -> None:
        self._append(self.realized_path, payload)