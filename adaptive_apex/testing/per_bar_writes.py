"""R-CL521-1 clause (viii), per-bar writes: T1 appends a row only when it says
something the strategy's last row did not.

The tester steps every strategy once a cycle and most cycles see no new bar, so
the forward stores were filling with copies: on 2026-11-06, 24,433 of 24,856 state
rows carried no bar, and each (strategy, period_end) held 34 period rows on
average. Every reader that takes a store whole pays for them, and the scheduler
of R-CL521-1 would multiply them.

**What this is not:** a rule that drops a row because no bar arrived. prod-8a's
warning stands (F132, and CL-545): a period can change its WORD with no bar, from
WAITING to STALE, and dropping zero-step rows would hide exactly that. So a row is
compared whole and a word change writes. Only the fields below are left out,
because each is the row's own stamp or a counter of this one step, and is zero or
empty on a row nothing happened on.

A row with a bar, a trade or a dropped order is always written. So is the first
row of a strategy, and any row that cannot be compared: an unreadable last row, or
a value JSON cannot round-trip. **The failure direction is one extra row, never a
lost one.**

Rows from before this act stay as written, so a period's history before it is
still per-cycle, and a reader still has to reduce it. `cycle_words` on
`forward_exposure.one_per_period` counts WRITTEN rows from here on, not cycles;
nothing outside that module reads it.

`PER_BAR_WRITES` reverts all of it in one word. The measurement behind it is
`scripts/measure_cl521_per_bar_writes.py`; the gate is
`scripts/mc_cl521_per_bar_writes.py`.
"""
from __future__ import annotations

import json
from typing import Dict, Mapping, Optional, Tuple
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

CHANGE_ONLY = "change_only"
EVERY_CYCLE = "every_cycle"
PER_BAR_WRITES = CHANGE_ONLY

STATE = "state"
PERIOD = "period"
BUCKET = "bucket_fields"

#: Per shape, what a comparison leaves out. Chosen a priori by what the field is:
#: the code stamp, the step's own counters and their by-products, and on a bucket
#: row the date it was restated on. Nothing here can change without a bar or a
#: trade except `release` and `as_of`, which say nothing about the strategy.
IGNORED = {
    #: F16 / CL-1116: `stepped_on` and `stepped_at` are the row's own stamp (when the step ran),
    #: so a new instant alone writes no row; the tail reading beside them IS compared.
    STATE: frozenset({"release", "bars_this_step", "trades_this_step",
                      "bar_equity", "pending_expired", "stepped_on", "stepped_at"}),
    PERIOD: frozenset({"release"}),
    BUCKET: frozenset({"release", "as_of"}),
}


def _core(row: Mapping, shape: str) -> dict:
    skip = IGNORED[shape]
    # the round trip is what the store would hand back: a tuple reads as a list
    return json.loads(json.dumps({k: v for k, v in row.items() if k not in skip},
                                 sort_keys=True))


def repeats_last(prior: Optional[Mapping], row: Mapping, shape: str) -> bool:
    """True when `row` adds nothing to `prior`, so it is not written."""
    if PER_BAR_WRITES != CHANGE_ONLY or not isinstance(prior, Mapping):
        return False
    if (row.get("bars_this_step") or row.get("trades_this_step")
            or row.get("pending_expired")):
        return False
    try:
        return _core(prior, shape) == _core(row, shape)
    except (TypeError, ValueError):
        return False


def last_written(path) -> Dict[Tuple[str, str], dict]:
    """The last row per (shape, strategy_id) in a telemetry store, read once a run.
    A line that does not parse is skipped, and a store that cannot be read gives
    nothing: both leave a row with no comparison, which writes it."""
    from adaptive_apex.runtime.durable_replace import read_shared_text

    out: Dict[Tuple[str, str], dict] = {}
    try:
        text = read_shared_text(path)
    except OSError:
        return out
    for line in _jsonl_rows.lines(text.splitlines()):
        if '"shape"' not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("strategy_id"):
            out[(str(r.get("shape")), str(r["strategy_id"]))] = r
    return out
