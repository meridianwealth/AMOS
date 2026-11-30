"""CL-983 (F91-SESSION-ACCOUNTABILITY): the two script readers of the fault log
split a row the way the register's own parser does.

`scripts/backfill_external_discoveries.py` and `scripts/rescore_fault_log.py`
each carried a `split_row` that kept a pipe inside backticks but split on an
ESCAPED pipe (backslash, pipe), against `id_registry._cells` (an escaped pipe
never splits). Measured on the live fault log 2026-11-30: 12 of 997 rows read
differently - CL-306's Owner / Needs / Register row / Status from shifted
columns, and 11 rows' Fault, Where or What-happens cells - and those cells are
what the backfill writes into the H63 ledger and what the re-score reads its
tokens and Status from. Both now read cells through `_cells`.

Each plant has a GREEN twin on the same path. research/R-CL1000-close-verifier-five-rows.md.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance.id_registry import FAULT_LOG_HEADER, _cells

REPO = Path(__file__).resolve().parents[1]
W = len(FAULT_LOG_HEADER)

# an escaped pipe OUTSIDE backticks (in prose, as CL-306 and CL-788 write it)
ESCAPED = (r"| **CL-9001** | a fault on ' \| ' splits | `x.py` | today | measured | matters | eng "
           r"| **YES** - ask | — | OPEN |")
# the same row with no pipe in its prose
PLAIN = "| **CL-9001** | a fault on ' ' splits | `x.py` | today | measured | matters | eng | **YES** - ask | — | OPEN |"


def _load(name):
    spec = importlib.util.spec_from_file_location(f"_cl983_{name}", REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(REPO))
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module", params=["backfill_external_discoveries", "rescore_fault_log"])
def reader(request):
    return _load(request.param)


def test_plant_an_escaped_pipe_in_prose_does_not_shift_the_trailing_cells(reader):
    cells = reader.split_row(ESCAPED, W)
    assert len(cells) == W
    assert cells[1] == "a fault on ' | ' splits"
    assert cells[7] == "**YES** - ask" and cells[9] == "OPEN"


def test_twin_a_row_with_no_pipe_reads_as_before(reader):
    cells = reader.split_row(PLAIN, W)
    assert cells == [c.strip() for c in _cells(PLAIN)]
    assert cells[7] == "**YES** - ask" and cells[9] == "OPEN"

