"""F27 / CL-1228 (the door's shared-locus screen) and CL-1262 (external findings intake, PROVISIONAL
R-CL1262-1). Research note `research/R-CL1262-external-intake-four-steps.md`; gate `scripts/mc_cl1262_intake.py`.

Each PLANT is the fault, written before the fix and red on the HEAD before it (the door had no `rows`,
`related` or `sources`; no intake reader existed); each TWIN runs the same path healthy.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import external_intake as EI
from adaptive_apex.governance import fault_intake as FI
from adaptive_apex.governance import row_relations as RR
from adaptive_apex.governance.id_registry import _cells

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from tests.test_fault_intake import estate, healthy  # noqa: E402,F401  (the planted door estate)


def _row(n: int, fault: str, where: str = "`scripts/x.py`", today: str = "t", evidence: str = "2026-12-10",
         status: str = "OPEN") -> str:
    return f"| **CL-{n}** | {fault} | {where} | {today} | {evidence} | w | eng | no | — | {status} |"


# the CL-1228 pair as the register writes them: one cites `x.py:207`, the other a range after a parenthetical
REG = "\n".join([
    _row(1180, "exit sized by the decision `scripts/loop_bars.py:207`"),
    _row(1188, "holding whatever happened", where="`scripts/loop_bars.py` (`order_step`, lines 205-211)"),
    _row(1200, "a quote", today="`qty = notional_gbp / price` with no conversion"),
    _row(1201, "closed one `scripts/loop_bars.py:207`", status="~~OPEN~~ FIXED 2026-12-01"),
    _row(1202, "a sourced row", evidence="2026-12-10. External finding(s): `R01-EXT-2026-11-30:K10`."),
])
ROWS = RR.parse_rows(REG)


# ------------------------------------------------------------------ the screen (CL-1228)

def test_plant_the_cl1228_pair_is_flagged_across_its_two_citation_forms():
    rate, fired = RR.leave_one_out(ROWS)
    assert "CL-1188" in fired["CL-1180"] and "CL-1180" in fired["CL-1188"]
    assert "CL-1201" not in fired["CL-1180"]          # a closed row is never asked about


def test_plant_a_draft_on_an_open_rows_line_with_no_relation_is_refused_naming_it():
    d = FI.FaultDraft(**healthy(where="`adaptive_apex/governance/fault_intake.py` and `scripts/loop_bars.py` line 207"))
    probs = FI.validate(d, cluster_keys=["F27-FAULT-INTAKE"], proposals=[], rows=ROWS)
    hit = [p for p in probs if p.code == "SHARED_LOCUS_UNREASONED"]
    assert hit and "CL-1180" in hit[0].message and "CL-1188" in hit[0].message and hit[0].fatal


def test_twin_the_same_draft_with_relations_passes_and_the_relations_land_in_the_row():
    rel = {"CL-1180": "this is the fill-state read, not the exit sizing",
           "CL-1188": "this row is the reader; CL-1188 is the writer"}
    d = FI.FaultDraft(**healthy(where="`adaptive_apex/governance/fault_intake.py` and `scripts/loop_bars.py` line 207",
                                related=rel))
    probs = FI.validate(d, cluster_keys=["F27-FAULT-INTAKE"], proposals=[], rows=ROWS)
    assert not [p for p in probs if p.fatal]
    row = FI.compose_row(7, d, hits=RR.shared(FI.draft_text(d), ROWS))
    today = _cells(row)[3]
    assert "Related OPEN rows at the door: CL-1180" in today
    assert rel["CL-1188"] in today and "loop_bars.py:207-207" in today


def test_twin_a_draft_on_no_shared_site_is_silent():
    d = FI.FaultDraft(**healthy(where="`adaptive_apex/governance/fault_intake.py` and `scripts/loop_bars.py` line 400"))
    assert not [p for p in FI.validate(d, cluster_keys=["F27-FAULT-INTAKE"], proposals=[], rows=ROWS)
                if p.code == "SHARED_LOCUS_UNREASONED"]


def test_plant_a_shared_code_quote_needs_a_relation_and_a_short_one_is_not_one():
    d = FI.FaultDraft(**healthy(today="the bar loop computes `qty = notional_gbp / price` too",
                                related={"CL-1200": "same"}))
    hit = [p for p in FI.validate(d, cluster_keys=["F27-FAULT-INTAKE"], proposals=[], rows=ROWS)
           if p.code == "SHARED_LOCUS_UNREASONED"]
    assert hit and "CL-1200" in hit[0].message


def test_a_wide_range_names_a_region_not_a_site():
    assert RR.loci("`x.py` lines 10-900") == set()
    assert RR.loci("`x.py` lines 10-40") == {("line", "x.py:10-40")}


# ------------------------------------------------------------------ the intake reader (CL-1262)

LIST = {"report": "R01-EXT-2026-11-30", "title": "t", "received": "2026-11-30", "carried_by": "amos-assistant",
        "source": "s", "findings": [
            {"id": "K10", "text": "", "disposition": "ROW CL-1202"},
            {"id": "L02", "text": "", "disposition": "COVERED CL-9999"},
            {"id": "B02", "text": "", "disposition": "COVERED CL-1048"},
            {"id": "I09", "text": "", "disposition": "PENDING"},
            {"id": "H02", "text": "", "disposition": "REJECTED: no"},
            {"id": "L01", "text": "", "disposition": "DEFERRED 2026-12-01: after the gateway is back"},
            {"id": "I04", "text": "", "disposition": "DEFERRED 2027-01-05: after the gateway is back"}]}


def _status(rows=ROWS):
    return {r["id"].split(":")[1]: r for r in EI.intake_status([LIST], rows, on="2026-12-10")}


def test_plant_dispositions_naming_an_absent_or_withdrawn_row_read_wrong():
    st = _status()
    assert st["L02"]["state"] == "WRONG" and "CL-9999" in st["L02"]["why"]
    assert st["B02"]["state"] == "WRONG" and "withdrawn" in st["B02"]["why"]
    assert st["H02"]["state"] == "WRONG"                   # a rejection carries its reason (GAO 9.52)


def test_plant_a_bare_id_is_never_coverage():
    rows = dict(ROWS)
    rows[1300] = _cells(_row(1300, "register row I09 is about something else (see I09)"))
    st = _status(rows)
    assert st["I09"]["state"] == "PENDING" and not st["I09"]["cited"] and st["I09"]["bare"] == ["CL-1300"]


def test_twin_a_qualified_citation_reads_ok_and_cited_and_deferral_is_dated_by_the_parameter():
    st = _status()
    assert st["K10"]["state"] == "OK" and st["K10"]["citing"] == ["CL-1202"]
    assert st["L01"]["state"] == "DUE" and st["I04"]["state"] == "OK"


def test_the_live_lists_read_and_none_reads_wrong():
    lists = EI.load_lists(REPO)
    assert lists, "the R01 list seeded 2026-12-10 is the first"
    for lst in lists:
        assert EI.list_problems(lst) == []


def test_mark_row_flips_only_a_pending_finding():
    text = EI.dump(LIST, "\r\n")
    out = EI.mark_row(text, "I09", "CL-1400")
    assert json.loads(out)["findings"][3]["disposition"] == "ROW CL-1400"
    diff = [a for a, b in zip(text.split("\r\n"), out.split("\r\n")) if a != b]
    assert len(diff) == 1
    assert EI.mark_row(text, "K10", "CL-1400") == text      # a disposed finding is never overwritten


# ------------------------------------------------------------------ the door's part (CL-1262)

def _lists_root(tmp_path):
    root = tmp_path / "lists_repo"
    d = EI.lists_dir(root)
    d.mkdir(parents=True)
    (d / "R01-EXT-2026-11-30.json").write_bytes(EI.dump(LIST, "\r\n").encode("utf-8"))
    return root


def _door(estate, draft, root, write=True):
    import log_fault
    p = estate["dir"] / "draft_src.json"
    p.write_text(json.dumps(draft), encoding="utf-8")
    return log_fault.run(p, write, vault=estate["vault"], benchmark=estate["benchmark"],
                         clusters=estate["clusters"], lock=estate["lock"], quiet=True, on="2026-12-10",
                         assign_root=estate["assign"], lists_root=root)


def test_plant_a_source_no_list_holds_is_refused_and_nothing_is_written(estate, tmp_path):
    root = _lists_root(tmp_path)
    before = estate["vault"].read_bytes()
    assert _door(estate, healthy(sources=["R01-EXT-2026-11-30:Z99"]), root) == 1
    assert estate["vault"].read_bytes() == before


def test_twin_a_known_source_lands_in_the_row_and_marks_its_pending_finding(estate, tmp_path):
    root = _lists_root(tmp_path)
    n = FI.next_id(estate["vault"].read_text(encoding="utf-8"))
    assert _door(estate, healthy(sources=["R01-EXT-2026-11-30:I09"]), root) == 0
    row = next(l for l in estate["vault"].read_text(encoding="utf-8").splitlines()
               if l.startswith(f"| **CL-{n}** |"))
    assert "`R01-EXT-2026-11-30:I09`" in _cells(row)[4]
    lst = json.loads((EI.lists_dir(root) / "R01-EXT-2026-11-30.json").read_text(encoding="utf-8"))
    assert [f["disposition"] for f in lst["findings"] if f["id"] == "I09"] == [f"ROW CL-{n}"]
