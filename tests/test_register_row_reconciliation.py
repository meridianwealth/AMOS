"""A closed row must not leave its decline standing. C5, one level up.

**The two halves, and only one is self-enforcing.**

The R3 half needs nothing from here: a row closed because the build landed
means `absent_symbol` now resolves, which fires
`test_no_decline_names_a_symbol_that_now_resolves`. The decline cannot outlive
its row and the check cannot be greened by re-recording anything.

The architecture half cannot work that way, because a ruling leaves no trace
in the code. §51.3's authority rules in the ledger and the register; nothing
under `adaptive_apex/` changes when it does. So this reads the register.

**It BLOCKS when the vault is absent — it does not skip** *(ruled
2026-08-12)*. The design originally proposed the skip-when-absent idiom. A
check that passes because a path is not set reports coverage it does not have,
which this programme has hit three times, and unlike the step 6 checks this one
is not self-enforcing — nothing else would notice its absence. Blocking makes
the missing vault a visible failure rather than a silent one.

Set `AMOS_VAULT` to point at the vault, or have it at its default
location (F100 / CL-342 retired `AMOS_VAULT_PATH` - one setting,
`adaptive_apex/governance/vault_path.py`, which REFUSES the old name). The vault is granted to a session via `--add-dir`.

**Its real limitation, stated rather than counted as a control**: the
reconciliation arm below is only as good as the sidecars that exist. Where
none has been produced, the logic is still proved by the fixture-driven
control, but nothing real has been reconciled. Say that in the ledger rather
than reading a green here as evidence the register and the declines agree.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
GATE_DIR = REPO_ROOT / "artifacts" / "gate"

#: A row in one of these states is settled. Its declines should not be.
#: Matched as WORDS with markdown emphasis stripped: the register writes
#: `☑ **CLOSED 2026-08-06**`, so a literal `"☑ CLOSED"` matches nothing and
#: every closed row silently reads as open. `DEFERRED` is not here — a
#: deferred row is still live.
CLOSED_WORDS = ("CLOSED", "RESOLVED", "WITHDRAWN")


def _vault() -> Path:
    """The vault, or a hard failure naming what to set.

    Deliberately NOT `pytest.skip`. See the module docstring.
    """
    from adaptive_apex.governance.vault_path import vault_root
    candidates = [vault_root()]
    for path in candidates:
        if (path / "05-build" / "open-items.md").is_file():
            return path
    pytest.fail(
        "the vault is not available, so register reconciliation cannot run. "
        "Set AMOS_VAULT to the vault root, or grant it to the session "
        "with --add-dir.\n"
        "This BLOCKS rather than skips deliberately: a reconciliation check "
        "that passes because a path is unset reports coverage it does not "
        "have, and nothing else in the suite would notice it had stopped "
        "running.\n"
        f"tried: {[str(c) for c in candidates]}")


def _rows_by_number(vault: Path) -> dict:
    out = {}
    text = (vault / "05-build" / "open-items.md").read_text(
        encoding="utf-8", errors="replace")
    for line in text.split("\n"):
        if not line.startswith("| "):
            continue
        cells = line.split("|")
        if len(cells) > 5 and cells[1].strip().isdigit():
            out[cells[1].strip()] = line
    return out


def _sidecars() -> list:
    return sorted(GATE_DIR.glob("register_rows_*.json"))


def _is_closed(row_text: str) -> bool:
    cells = row_text.split("|")
    status = (cells[5] if len(cells) > 5 else row_text).replace("*", "").upper()
    return any(word in status for word in CLOSED_WORDS)


def _unreconciled(sidecar: dict, rows: dict, scored: set) -> list:
    """Rows that are closed while the declines they closed still stand."""
    problems = []
    for row in sidecar.get("rows", []) + sidecar.get("suppressed", []):
        number = row.get("suppressed_by") or row.get("number")
        if not number or number not in rows:
            continue
        if not _is_closed(rows[number]):
            continue
        standing = [sid for sid in row["scenario_ids"] if sid not in scored]
        if standing:
            problems.append(
                f"#{number} is closed but {standing} still decline with "
                f"evidence key {row['key']}")
    return problems


def test_the_vault_is_available_so_this_check_is_not_vacuous():
    """Runs first and on its own, so the failure message names the real cause
    rather than surfacing as a confusing error inside another test."""
    assert (_vault() / "05-build" / "open-items.md").is_file()


def test_no_closed_row_leaves_its_decline_standing():
    """A row closed because a gap was ruled on, whose scenarios still decline
    on the same evidence, is a decline that outlived its own resolution."""
    from adaptive_apex.scenarios.apex_harness_m11 import classify, scenario_ids

    rows = _rows_by_number(_vault())
    scored = {sid for sid in scenario_ids() if classify(sid).kind == "RUN"}

    problems = []
    for path in _sidecars():
        sidecar = json.loads(path.read_text(encoding="utf-8"))
        problems += [f"{path.name}: {p}"
                     for p in _unreconciled(sidecar, rows, scored)]

    assert not problems, (
        "these register rows are closed while the declines they cover still "
        "stand:\n  " + "\n  ".join(problems))


def test_the_reconciliation_fires_when_a_closed_row_leaves_a_decline():
    """**The control.** The arm above is only as strong as the sidecars on
    disk; this proves the logic itself can fail, independent of them."""
    rows = {"54": "| 54  | four scenarios | Eng | x | ☑ CLOSED 2026-08-12 |"}
    sidecar = {"rows": [{"key": "K", "number": "54",
                         "scenario_ids": ["J1-1", "A5-3"]}]}
    problems = _unreconciled(sidecar, rows, scored=set())
    assert problems and "#54 is closed" in problems[0]


def test_an_open_row_with_a_standing_decline_is_not_a_failure():
    """The negative control. An open row SHOULD have standing declines — that
    is what open means, and failing on it would make the check unusable."""
    rows = {"54": "| 54  | four scenarios | Eng | x | ☐ Open |"}
    sidecar = {"rows": [{"key": "K", "number": "54",
                         "scenario_ids": ["J1-1"]}]}
    assert not _unreconciled(sidecar, rows, scored=set())


def test_a_closed_row_whose_scenarios_now_score_is_not_a_failure():
    """The other legitimate resolution: the row closed and the scenarios came
    back into scoring, which is exactly what closing it should mean."""
    rows = {"54": "| 54  | four scenarios | Eng | x | ☑ CLOSED 2026-08-12 |"}
    sidecar = {"rows": [{"key": "K", "number": "54",
                         "scenario_ids": ["J1-1"]}]}
    assert not _unreconciled(sidecar, rows, scored={"J1-1"})


def test_every_closed_marker_the_register_actually_uses_is_recognised():
    """A marker the register uses and this does not would make every row in
    that state invisible to the check.

    The bolded form is the one the register actually writes — `☑ **CLOSED
    2026-08-06**` — and matching the undecorated literal against it fails,
    which made every closed row read as open."""
    assert _is_closed("| 1 | x | y | z | ☑ **CLOSED 2026-08-06** |")
    assert _is_closed("| 1 | x | y | z | ☑ CLOSED 2026-08-06 |")
    assert _is_closed("| 1 | x | y | z | ☑ Resolved |")
    assert _is_closed("| 1 | x | y | z | ☒ WITHDRAWN |")
    assert not _is_closed("| 1 | x | y | z | ☐ Open |")
    assert not _is_closed("| 1 | x | y | z | ▶ DEFERRED |")


def test_a_closed_marker_in_the_body_does_not_make_the_row_closed():
    """Only the STATUS cell decides. #47's body is 3,800 characters and cites
    dates and other rows; reading the whole line would let prose close a row
    that is open."""
    assert not _is_closed(
        "| 1 | this row explains why #9 was CLOSED last week | y | z | ☐ Open |")
