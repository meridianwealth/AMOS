"""CL-770: a register row whose Status cell reads OPEN is never counted folded.

`tools/fold_clusters.py` `open_rows` took openness from `CL_DISPOSITION` alone,
so twenty rows filed into old CR-/HC-/GOV- summary rows that were later
REOPENED (ledger addendum 665) read folded, belonged to no cluster, and
`fold_clusters.py --check` said OK. The fix reads the Status cell too.

The plant reads the vault AS COMMITTED at bd905f26 (the commit that logged
CL-770), so its verdict is a function of the repo commit alone (CL-335): on
the old reader all twenty are missing from `open_rows` and the plant is RED.
The twin is the same path on a healthy row: a row with a disposition whose
Status cell reads FIXED stays out of `open_rows`.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance.id_registry import (
    CL_DISPOSITION, DEFAULT_VAULT, vault_present,
)

pytestmark = pytest.mark.skipif(not vault_present(),
                                reason="vault absent (granted by --add-dir)")

#: the vault commit that logged CL-770 (amos-assistant, 2026-11-17)
CL770_VAULT = "bd905f26a7f952be036192e6ac2667d928a7934a"

#: the twenty rows CL-770 names: OPEN in the register, folded by disposition
TWENTY = ("22", "36", "37", "38", "57", "58", "59", "61", "62", "76", "79",
          "80", "81", "83", "96", "100", "105", "106", "107", "114")


def _fc():
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "fold_clusters_cl770", root / "tools" / "fold_clusters.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def pinned():
    from adaptive_apex.governance.id_registry import build_index_at
    return build_index_at(DEFAULT_VAULT, CL770_VAULT)


def test_plant_the_twenty_rows_reading_open_count_as_open(pinned):
    """RED on the disposition-only reader: all twenty were absent."""
    fc = _fc()
    live = fc.open_rows(pinned)
    assert all(r in CL_DISPOSITION for r in TWENTY)  # the plant's premise
    missing = [r for r in TWENTY if r not in live]
    assert not missing, f"rows reading OPEN counted folded: {missing}"


def test_twin_a_disposed_row_reading_fixed_stays_folded(pinned):
    """GREEN both before and after: CL-750 is disposed and reads FIXED."""
    fc = _fc()
    row = next(i for i in pinned.issuances
               if i.prefix == "CL" and i.local == "750")
    assert "750" in CL_DISPOSITION
    assert not fc.status_reads_open(row)
    assert "750" not in fc.open_rows(pinned)


def test_struck_open_does_not_read_open():
    fc = _fc()

    class Row:
        def __init__(self, s):
            self.s = s

        def cell(self, name):
            assert name == "Status"
            return self.s

    assert not fc.status_reads_open(Row("~~OPEN~~ FIXED 2026-11-17"))
    assert fc.status_reads_open(Row("OPEN — mechanism BUILT, wiring not"))
    assert fc.status_reads_open(Row("**OPEN — opened 2026-10-06**"))
    assert not fc.status_reads_open(Row("FOLDED 2026-10-08 as `CR-X`"))


def test_an_unreadable_status_reads_open():
    """Fail-closed: a row nobody can read is not proven finished."""
    fc = _fc()

    class Bad:
        def cell(self, name):
            raise ValueError("row shape unknown")

    assert fc.status_reads_open(Bad())
