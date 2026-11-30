"""CL-982 (F91-SESSION-ACCOUNTABILITY): `handoff_check.open_fault_rows` never
drops an OPEN fault row in silence.

A row is OPEN when it has no disposition (`CL_DISPOSITION`), and that is read
from its id, not its cells. The reader kept only rows written `| **CL-` and at
`FAULT_LOG_HEADER`'s width, so a row an editor re-rendered unpadded
(`|**CL-n**|`) or one carrying a bare `|` was absent, and its three consumers
read it as CLOSED: a red it owns could not be excused (`_judge_reds`), a
promotion carry citing it was refused as citing no open fault
(`tools/promote.py`), and the fold gates did not see it. Such a row is now
returned and NAMED (`misshaped_open_rows`), the way CL-788 made
`alerts/rulings.misshaped_fault_rows` name it.

Each plant has a GREEN twin on the same path. research/R-CL1000-close-verifier-five-rows.md.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance.id_registry import FAULT_LOG_HEADER

GOOD = "| **CL-9001** | a fault | `x.py` | today | measured | matters | eng | no | — | OPEN |"
UNPADDED = "|**CL-9002**|a fault|`x.py`|today|measured|matters|eng|no|—|OPEN|"
BARE_PIPE = "| **CL-9003** | a fault with |ρ| in it | `x.py` | today | measured | matters | eng | no | — | OPEN |"


def _vault(tmp_path: Path, *rows: str) -> Path:
    head = "| " + " | ".join(FAULT_LOG_HEADER) + " |"
    sep = "|" + "---|" * len(FAULT_LOG_HEADER)
    p = tmp_path / "05-build" / "open-items.md"
    p.parent.mkdir(parents=True)
    p.write_text("\n".join(["# faults", "", head, sep, *rows, ""]), encoding="utf-8")
    return tmp_path


def test_twin_a_well_shaped_open_row_is_returned(tmp_path):
    rows = HC.open_fault_rows(_vault(tmp_path, GOOD))
    assert list(rows) == ["CL-9001"]


def test_plant_an_unpadded_re_rendered_open_row_is_not_dropped(tmp_path):
    rows = HC.open_fault_rows(_vault(tmp_path, GOOD, UNPADDED))
    assert "CL-9002" in rows


def test_plant_an_open_row_with_a_bare_pipe_is_not_dropped(tmp_path):
    rows = HC.open_fault_rows(_vault(tmp_path, GOOD, BARE_PIPE))
    assert "CL-9003" in rows


def test_plant_a_misshaped_open_row_is_named(tmp_path):
    named = getattr(HC, "misshaped_open_rows", None)
    assert named is not None, "no reader names a mis-shaped open fault row"
    v = _vault(tmp_path, GOOD, UNPADDED, BARE_PIPE)
    out = named(v)
    assert [r[0] for r in out] == ["CL-9003"]
    assert out[0][2] == len(FAULT_LOG_HEADER) + 2      # `|ρ|` adds two pipes


def test_twin_a_disposed_misshaped_row_is_not_open(tmp_path, monkeypatch):
    from adaptive_apex.governance import id_registry
    monkeypatch.setitem(id_registry.CL_DISPOSITION, "9003", "planted")
    rows = HC.open_fault_rows(_vault(tmp_path, GOOD, BARE_PIPE))
    assert list(rows) == ["CL-9001"]
