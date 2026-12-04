"""The record of executions WITH the quote each one was placed against — the
store E2-4 reads (F72 / CL-798, 2026-11-19).

THE GAP THIS CLOSES
-------------------
E2-4 was filed as accruing with more fills (ledger addendum ~45690: *"E2-4
needs more fills"*), but nothing could reach it:

  * `scenarios/apex_harness.py` `e2_4` built its two executions from a literal
    (`LEGS = (("BUY", 7681.0, True), ("SELL", 7668.0, False))`) and read no
    store;
  * the producer the 2026-08-07 ruling authorised for exactly this purpose,
    the instrumented probe (`runtime/execution_probe.py`, run by
    `scripts/run_execution_probe.py`), measured each execution against its
    quote, PRINTED the result and persisted nothing, so a probe fill would be
    measured once and lost;
  * the venue fill capture (`connectors/fill_capture.py`) holds what the venue
    says was filled and no quote beside it, so its fills cannot be measured as
    an effective spread at all (an execution with no quote is UNMEASURABLE,
    `execution_quality.Execution.measurable`).

So a new fill had no route to the scenario. This module is the route: an
append-only store, one row per execution, carrying the quote the execution
was judged against, written by whoever measured it, and read by E2-4.

WHAT A ROW IS
-------------
    venue, symbol, order_id, side, price, quantity, ts (the fill's own time),
    quote {bid, ask, ts} or null, contemporaneous, source (who measured it:
    "probe" / "history"), recorded_on (the day it was written, threaded in).

The convention is `execution_quality`'s, unchanged: effective spread per
execution against the midpoint of the quote the execution carries, and a
quote taken at another moment is marked `contemporaneous=False`, never used
silently. SEC Rule 605 (17 CFR 242.600, definition of average effective
spread) measures the same quantity against the NBBO midpoint "at the time of
order receipt"; Holden & Jacobsen (JF 69(4), 2014) show that a quote's timing
and withdrawal bias measured spreads, which is why the flag is carried on
every row rather than inferred.

THE HISTORY THAT PREDATES THE STORE
-----------------------------------
`STRATEGY_HISTORY.md` §32's two ISUS fills (2026-08-05) were measured before
this store existed. They are carried here as `HISTORICAL`, verbatim from the
literal E2-4 used, and `read_executions` always returns them first, so the
scenario reads exactly what it read before when the store is empty or absent.
A store row with the same (venue, order_id, side) as a historical one is
dropped on read, never doubled.

WHERE THE STORE IS
------------------
`data/forward/execution_quotes.jsonl` under the tree the CODE runs from, the
same convention `scripts/capture_venue_telemetry.py` uses for the fill store.
In a worktree that path is absent (stores are out of git), so the suite there
reads `HISTORICAL` only; in the live tree or a release it is the live store.

DETERMINISM: nothing here reads a clock; `recorded_on` is threaded in.
Credentials never reach a row: the row is built from the Execution's fields
only.
"""
from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

from adaptive_apex.runtime.execution_quality import Execution, Quote
from adaptive_apex.governance.locked_append import open_append

STORE_RELATIVE = Path("data") / "forward" / "execution_quotes.jsonl"

#: Who measured a row. A row naming none of these is refused on write.
#: "live" (F72 / CL-992, 2026-11-29): the live bot, at each fill it journals,
#: against the quote its order was placed on (`LiveBot._journal_fill`).
SOURCES = ("probe", "history", "live")

#: `STRATEGY_HISTORY.md` §32, ISUS on IBKR, 2026-08-05: pre-trade snapshot bid
#: 7674 x 23, ask 7686 x 365, then two confirmed fills at 7681 and 7668. The
#: sell's only quote is the pre-trade snapshot, so it is NOT contemporaneous.
#: Identical to the literal `e2_4` carried until CL-798.
_S32_QUOTE = Quote(bid=7674.0, ask=7686.0, ts="2026-08-05T14:29:00Z")
HISTORICAL: tuple = tuple(
    Execution(order_id=f"ISUS-{side}", symbol="ISUS", venue="ibkr", side=side,
              price=price, quantity=1.0, ts="2026-08-05T14:30:00Z",
              quote=_S32_QUOTE, contemporaneous=contemporaneous)
    for side, price, contemporaneous in (("BUY", 7681.0, True),
                                         ("SELL", 7668.0, False)))
HISTORICAL_SOURCE = "STRATEGY_HISTORY.md §32 — ISUS 2026-08-05, both legs"


class ExecutionRecordInvalid(ValueError):
    """A row that cannot be written or read as an execution."""


class ExecutionRecordUnreadable(ExecutionRecordInvalid):
    """The store EXISTS and cannot be read: a directory or other non-file at
    its path, a refused stat or read, bytes that are not UTF-8 (F72 / CL-1036,
    2026-12-04). Never read as an empty store: an absent store is the only
    store that reads `[]`. A subclass of `ExecutionRecordInvalid`, so a caller
    that already stops on an invalid row stops on this too."""


def code_root() -> Path:
    """The tree this code runs from (the repository or a release export)."""
    return Path(__file__).resolve().parents[2]


def default_path(root=None) -> Path:
    return (Path(root) if root is not None else code_root()) / STORE_RELATIVE


def _key(venue: str, order_id: str, side: str) -> tuple:
    return (str(venue), str(order_id), str(side).upper())


def to_row(execution: Execution, *, source: str, recorded_on: str) -> dict:
    if source not in SOURCES:
        raise ExecutionRecordInvalid(
            f"source {source!r} is not one of {SOURCES}: a row must say who "
            "measured it")
    if not recorded_on:
        raise ExecutionRecordInvalid("recorded_on is required (threaded in)")
    q = execution.quote
    return {
        "venue": execution.venue, "symbol": execution.symbol,
        "order_id": execution.order_id, "side": str(execution.side).upper(),
        "price": float(execution.price), "quantity": float(execution.quantity),
        "ts": execution.ts,
        "quote": (None if q is None else
                  {"bid": float(q.bid), "ask": float(q.ask), "ts": q.ts}),
        "contemporaneous": bool(execution.contemporaneous),
        "source": source, "recorded_on": str(recorded_on),
    }


def from_row(row: dict) -> Execution:
    try:
        q = row.get("quote")
        quote = None if q is None else Quote(bid=float(q["bid"]),
                                             ask=float(q["ask"]),
                                             ts=str(q.get("ts", "")))
        return Execution(
            order_id=str(row["order_id"]), symbol=str(row["symbol"]),
            venue=str(row["venue"]), side=str(row["side"]).upper(),
            price=float(row["price"]), quantity=float(row["quantity"]),
            ts=str(row.get("ts", "")), quote=quote,
            contemporaneous=bool(row.get("contemporaneous", False)))
    except (KeyError, TypeError, ValueError) as e:
        raise ExecutionRecordInvalid(f"unreadable execution row: {e}") from e


def read_rows(path) -> List[dict]:
    """Every row of the store, in file order; [] when the store is absent.

    A line that is not a JSON object RAISES: a measurement silently skipped is
    a fill that never reaches the scenario, which is the defect this module
    exists to close.

    ABSENT means the path does not exist (`FileNotFoundError` on stat), and
    nothing else does (F72 / CL-1036, 2026-12-04). A store that exists and is
    not a regular file, or whose stat or read is refused, or whose bytes are
    not UTF-8, RAISES `ExecutionRecordUnreadable`. Until then every non-file
    read as `[]` (`if not p.is_file(): return []`), so E2-4 scored §32's two
    legs as if no fill had been recorded, and the live bot's journal named
    the next layer's error instead of this one.
    """
    p = Path(path)
    try:
        st = os.stat(p)
    except FileNotFoundError:
        return []
    except OSError as e:
        raise ExecutionRecordUnreadable(f"{p}: {type(e).__name__}: {e}") from e
    if not stat.S_ISREG(st.st_mode):
        raise ExecutionRecordUnreadable(f"{p}: exists and is not a regular file")
    try:
        text = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise ExecutionRecordUnreadable(f"{p}: {type(e).__name__}: {e}") from e
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError as e:
            raise ExecutionRecordInvalid(f"{p}:{n}: {e}") from e
        if not isinstance(row, dict):
            raise ExecutionRecordInvalid(f"{p}:{n}: not a JSON object")
        out.append(row)
    return out


def read_executions(path=None, *, as_of: Optional[str] = None) -> List[tuple]:
    """`[(Execution, source)]`: `HISTORICAL` first, then the store's rows.

    `as_of` (an ISO day) keeps only rows recorded on or before it, so a gate
    run can be replayed against the record as it stood. A row repeating an
    earlier (venue, order_id, side) is dropped: the first record of an
    execution stands.
    """
    out = [(e, HISTORICAL_SOURCE) for e in HISTORICAL]
    seen = {_key(e.venue, e.order_id, e.side) for e in HISTORICAL}
    for row in read_rows(default_path() if path is None else path):
        if as_of is not None and str(row.get("recorded_on", "")) > as_of:
            continue
        ex = from_row(row)
        k = _key(ex.venue, ex.order_id, ex.side)
        if k in seen:
            continue
        seen.add(k)
        out.append((ex, f"{row.get('source', '?')} recorded "
                        f"{row.get('recorded_on', '?')}"))
    return out


def append_executions(path, executions: Iterable[Execution], *, source: str,
                      recorded_on: str) -> int:
    """Append each execution not already on record; return how many were new.

    Every row is built and validated before the file is opened, so a bad
    execution writes nothing.
    """
    p = Path(path)
    held = {_key(r.get("venue"), r.get("order_id"), r.get("side"))
            for r in read_rows(p)}
    held |= {_key(e.venue, e.order_id, e.side) for e in HISTORICAL}
    rows = []
    for ex in executions:
        k = _key(ex.venue, ex.order_id, ex.side)
        if k in held:
            continue
        held.add(k)
        rows.append(to_row(ex, source=source, recorded_on=recorded_on))
    if not rows:
        return 0
    from adaptive_apex.governance.live_root import stamp_row
    data = "".join(json.dumps(stamp_row(r), ensure_ascii=False) + "\n"
                   for r in rows)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(data)
    return len(rows)


def symbols(pairs: Sequence[tuple]) -> List[str]:
    """The instruments on record, in first-seen order."""
    out: List[str] = []
    for ex, _ in pairs:
        if ex.symbol not in out:
            out.append(ex.symbol)
    return out
