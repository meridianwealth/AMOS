"""F231 / CL-1560: the break-test lens record is read through `jsonl_rows.lines`, the estate's NUL-tail reader.

CL-881's build (f1f527a8) put `breaktest_record._read` on a standing loop's reach (the nightly's
HC.governance.lens_record) with a per-line `json.loads` inside a `try` but not over `jsonl_rows.lines`, so the
CL-544 census read it as a finding, and a row a restarted writer appended straight onto a hard stop's NUL run
was dropped with the residue (CL-672). Found by A15 through the fault door's break-test question (CL-1557).

PLANT: that row is lost by the old reader (RED on the code before the fix). TWIN: an undamaged store, and a
garbage line with no NUL, read exactly as before.
"""
from __future__ import annotations

import json

from adaptive_apex.research import breaktest_record as BR

ROW1 = {"kind": "prescribed", "test_id": "F1-X#1", "items": ["a"], "seq": 1}
ROW2 = {"kind": "performed", "test_id": "F1-X#1", "items": ["a"], "seq": 2}


def _write(tmp_path, body: bytes):
    p = tmp_path / "break_tests.jsonl"
    p.write_bytes(body)
    return p


def test_plant_a_row_appended_onto_a_nul_run_is_read_not_dropped(tmp_path):
    body = (json.dumps(ROW1) + "\n").encode() + b"\x00" * 64 + (json.dumps(ROW2) + "\n").encode()
    assert BR._read(_write(tmp_path, body)) == [ROW1, ROW2]


def test_twin_an_undamaged_store_and_a_non_nul_garbage_line_read_as_before(tmp_path):
    body = (json.dumps(ROW1) + "\n" + "not json\n" + "\n" + json.dumps(ROW2) + "\n").encode()
    assert BR._read(_write(tmp_path, body)) == [ROW1, ROW2]
    assert BR._read(tmp_path / "absent.jsonl") == []
