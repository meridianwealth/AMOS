"""Where a gate's report goes — never over a committed record.
CL-204 (F22 `HARNESS-HYGIENE`, 2026-10-09).

**THE GAP, NAMED BEFORE THE BUILD (R3).** `scripts/mc_loop_stage_noop.py`
wrote its report to `artifacts/mc_loop_stage_noop.json` on EVERY run — the
file addendum 618 cites as the evidence for L13's no-op claim. On 2026-10-09
one plain run against a tree carrying F06's hub change rewrote it with a RED
verdict about F06's change, not L13's extraction (31 insertions, 60
deletions), and on the same evening the file was again modified in the
working tree. `artifacts/` is append-only by CLAUDE.md's standing rule, and
a harness that replaces the record it is cited by is CL-85's mechanism —
the measurement contaminating the store that records it. Measured the same
day: 109 of 206 gates under `scripts/` name `artifacts/` and carry no write
flag at all, and the nightly append-only monitor watches five ledgers and no
file under `artifacts/` — the class is logged as its own fault; this module
is what a gate uses to stop being an instance of it.

**WHAT THIS DOES.** `write_report(report, name)` writes the run's report to
a SCRATCH path outside the repo and returns it — every run, overwriting only
its own previous scratch. `write_report(report, name, record=PATH)` writes a
RECORD: `PATH` must lie under `artifacts/` and must NOT exist; it is created
with exclusive-create (`open(..., "x")`), so an existing record — the one a
ledger addendum cites — can never be replaced, by a race or by a mistake.
A new record takes a new name (a date, a seed); the old one stays.

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** It is shared: any gate can
use it, and the record path is refused when it falls outside `artifacts/`.

Determinism: no clock; the scratch path is derived from the name alone.
"""

from __future__ import annotations

import json
import os
import pathlib
import tempfile
from typing import Any, Optional, Union

REPO = pathlib.Path(__file__).resolve().parents[2]
ARTIFACTS = REPO / "artifacts"


class RecordExists(FileExistsError):
    """The record path is taken: a committed record is never replaced."""


def scratch_path(name: str) -> pathlib.Path:
    """The per-name scratch file a run writes when it records nothing."""
    return pathlib.Path(tempfile.gettempdir()) / "amos_gate_runs" / name


def write_report(report: Any, name: str,
                 record: Optional[Union[str, os.PathLike]] = None
                 ) -> pathlib.Path:
    """Write `report` as JSON. Without `record`, to `scratch_path(name)`;
    with it, to `record`, which must be a NEW file under `artifacts/`.
    Returns the path written."""
    text = json.dumps(report, indent=1, sort_keys=True, default=str)
    if record is None:
        out = scratch_path(name)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        return out
    out = pathlib.Path(record)
    if not out.is_absolute():
        out = REPO / out
    try:
        out.resolve().relative_to(ARTIFACTS.resolve())
    except ValueError:
        raise ValueError(f"a record goes under artifacts/, not {record}") from None
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(out, "x", encoding="utf-8") as fh:
            fh.write(text)
    except FileExistsError:
        raise RecordExists(f"{out} exists and is a record: a new run takes a "
                           "new name (CL-204)") from None
    return out
