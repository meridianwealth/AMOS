"""F345 / CL-1609 (the remaining work under settled CL-1438): `tools/assignments.py report` takes `--corrects DIGEST`,
says each record's name when it records it, and `handoffs` lists a session's standing records by name.

CL-1438 (F272, addendum 1746) gave the library `record_handoff(..., corrects=)`: a hand-off record takes back an
earlier one of the same cluster and session only by naming it (`handoff_digest`), and the close's check A reads the
records `uncorrected_handoffs` leaves. Its LEFTOVERS (addendum 1748) left the CLI flag unbuilt ("LIMIT — the report
--corrects flag in tools/assignments.py is not built"), so the assistant, whose act `report` is, could correct a
record only by a hand-written library call: the two corrections in the live store (F320, 2026-12-11) were made so.
The verb also never said a record's name, so the digest a later correction must name was learnt only from a refusal.

PLANTS (fail on the code as it stood at d7a85e57): `report --corrects` records the correction and the close's reader
drops the record it names; a recorded report prints its own digest; `handoffs` lists the standing records by digest
and marks the corrected one. TWINS (pass before and after): a report with no `--corrects` adds to the earlier record
and corrects nothing; a `--corrects` naming no standing record is REFUSED and writes nothing.
Every world is planted in tmp_path: the store folder and the board are replaced at their module seams.
Research: research/R-CL1609-report-corrects-flag.md.
"""
from __future__ import annotations

import importlib.util as _ilu
import json
from pathlib import Path

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import session_binding as SB

ROOT = Path(__file__).resolve().parents[1]
KEY = "F99-PLANTED-CL1609"
FIRST = {"landed": "x", "rulings": "none", "provisionals": "none (the bound is A4's R-CL1183-1, provisional)",
         "still_open": "none", "suite": "5/5"}
SECOND = dict(FIRST, provisionals="none")


def _tool():
    spec = _ilu.spec_from_file_location("_tool_assignments_cl1609", ROOT / "tools" / "assignments.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def asg(monkeypatch, tmp_path):
    mod = _tool()
    store = tmp_path / "store"
    real = AS.store_dir
    monkeypatch.setattr(mod.AS, "store_dir", lambda root=None: real(root if root is not None else store))
    monkeypatch.setattr(mod.AS, "_board_keys", lambda: [KEY])
    monkeypatch.setattr(SB, "actor_refusal", lambda *a, **k: None)
    monkeypatch.setattr(mod, "_ask_readiness", lambda body: None)
    mod.store = store
    return mod


def _report(asg, tmp_path, capsys, body, *extra):
    f = tmp_path / f"report_{len(list(tmp_path.glob('report_*')))}.json"
    f.write_text(json.dumps(body), encoding="utf-8")
    try:
        rc = asg.main(["report", KEY, "--session", "A9", "--by", "amos-assistant", "--file", str(f),
                       "--on", "2026-12-24", *extra])
    except SystemExit as exc:              # the parser's own refusal (an unknown flag before CL-1609)
        rc = exc.code
    cap = capsys.readouterr()
    return rc, cap.out + cap.err


def _records(asg):
    return AS.handoffs(asg.store)


def test_plant_report_corrects_records_the_correction_and_the_close_drops_the_named_record(asg, tmp_path, capsys):
    assert _report(asg, tmp_path, capsys, FIRST)[0] == 0
    first = AS.handoff_digest(_records(asg)[0])
    rc, out = _report(asg, tmp_path, capsys, SECOND, "--corrects", first)
    assert rc == 0, out
    rows = _records(asg)
    assert len(rows) == 2 and rows[1].get("corrects") == first
    standing = AS.uncorrected_handoffs(rows)
    assert [r["sections"]["provisionals"] for r in standing] == ["none"]
    assert first in out


def test_plant_a_recorded_report_prints_its_own_digest(asg, tmp_path, capsys):
    rc, out = _report(asg, tmp_path, capsys, FIRST)
    assert rc == 0
    assert AS.handoff_digest(_records(asg)[0]) in out


def test_plant_handoffs_lists_standing_records_by_digest_and_marks_the_corrected(asg, tmp_path, capsys):
    _report(asg, tmp_path, capsys, FIRST)
    first = AS.handoff_digest(_records(asg)[0])
    _report(asg, tmp_path, capsys, SECOND, "--corrects", first)
    second = AS.handoff_digest(_records(asg)[1])
    rc = asg.main(["handoffs", KEY, "--session", "A9"])
    out = capsys.readouterr().out
    assert rc == 0
    lines = {ln.split()[0]: ln for ln in out.splitlines() if ln.strip() and ln.split()[0] in (first, second)}
    assert "STANDING" in lines[second] and "CORRECTED" in lines[first] and second in lines[first]


def test_twin_a_report_without_corrects_adds_and_corrects_nothing(asg, tmp_path, capsys):
    _report(asg, tmp_path, capsys, FIRST)
    rc, _out = _report(asg, tmp_path, capsys, SECOND)
    rows = _records(asg)
    assert rc == 0 and len(rows) == 2 and not any(r.get("corrects") for r in rows)
    assert len(AS.uncorrected_handoffs(rows)) == 2


def test_twin_corrects_naming_no_standing_record_is_refused_and_writes_nothing(asg, tmp_path, capsys):
    _report(asg, tmp_path, capsys, FIRST)
    rc, _out = _report(asg, tmp_path, capsys, SECOND, "--corrects", "0" * 12)
    assert rc not in (0, None)
    assert len(_records(asg)) == 1
