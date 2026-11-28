"""F165 / CL-386: the M11 harness's paper drive records into a folder of its
own, never into the working directory's `artifacts/paper_test/` (which in the
live tree is the append-only paper log: about 4.4 GB of planted scenario rows
by 2026-11-12, research/R-CL386-harness-recorder.md).

The harness is run by the suite AND by `scripts/m14_gate_score.py`,
`scripts/emit_register_rows.py` and `adaptive_apex/reporting/l_emitter.py`, so
the fix is the harness's, not the tests'."""
from __future__ import annotations

from adaptive_apex.scenarios import apex_harness_m11 as H

#: The harness's own H2 calendar (the eligibility registry covers it).
DATES = H._D[:7]


def test_the_paper_drive_writes_nothing_into_the_working_directory(tmp_path, monkeypatch):
    """PLANT: the drive run from a fresh working directory must leave it empty.
    Before the fix it created `artifacts/paper_test/` there and appended rows."""
    monkeypatch.chdir(tmp_path)
    H._h2_drive(3, DATES)
    assert not (tmp_path / "artifacts").exists(), sorted(p.name for p in tmp_path.rglob("*"))


def test_the_paper_drive_still_returns_the_same_rows_from_any_working_directory(tmp_path, monkeypatch):
    """TWIN: where the drive records is not part of what it observes; the rows
    are identical whichever directory it runs from."""
    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir()
    b.mkdir()
    monkeypatch.chdir(a)
    rows_a, _ = H._h2_drive(3, DATES)
    monkeypatch.chdir(b)
    rows_b, _ = H._h2_drive(3, DATES)
    assert rows_a == rows_b and len(rows_a) == len(DATES)
