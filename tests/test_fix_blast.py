"""I41 HC-FIX-BLAST (R-24 (b)) — a fix's blast is read, not believed: the
questions a change moved beyond noise are listed, the noise and the
state-coupled ones are set aside, and the commit's addendum names each
moved question.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import fix_blast as fb  # noqa: E402


def test_a_moved_question_is_listed_and_noise_and_state_are_set_aside():
    before = {"Q1": "GREEN", "Q2": "AMBER", "Q3": "GREEN", "HC.daemon_code": "AMBER", "Q5": "GREEN"}
    after = {"Q1": "RED", "Q2": "AMBER", "Q3": "AMBER", "HC.daemon_code": "GREEN", "Q6": "GREEN"}
    after2 = {"Q1": "RED", "Q2": "AMBER", "Q3": "GREEN", "HC.daemon_code": "GREEN", "Q6": "GREEN"}
    b = fb.blast(before, after, after2)
    assert b["moved"] == {"Q1": {"before": "GREEN", "after": "RED"}}        # the RED side: listed
    assert "Q3" in b["noise"] and "Q3" not in b["moved"]                   # flaps: set aside
    assert b["set_aside"]["HC.daemon_code"]["why"].startswith("coupled to live state")
    assert b["appeared"] == ["Q6"] and b["vanished"] == ["Q5"]
    # the GREEN side: identical runs move nothing
    same = fb.blast(before, dict(before), dict(before))
    assert same["moved"] == {} and same["appeared"] == [] and same["vanished"] == []


def test_without_a_noise_pair_nothing_is_subtracted():
    b = fb.blast({"Q1": "GREEN"}, {"Q1": "AMBER"})
    assert b["moved"] == {"Q1": {"before": "GREEN", "after": "AMBER"}} and b["noise"] == []


def test_the_code_dirs_exclude_config_and_data_by_default():
    assert "config" not in fb.CODE_DIRS and "data" not in fb.CODE_DIRS
    assert set(fb.CODE_DIRS) == {"adaptive_apex", "scripts", "tools", "tests"}


#: F74 / CL-1628: records run on or after this day are read per record. The
#: records before it are history: `cl1073_2026-12-04.json` moved
#: `ARCH.evidence_export`, which the one section citing it does not name
#: (measured 2026-12-23, addendum recording CL-1628), and the pre-CL-1068
#: records carry no `reading` and 110 `ARCH.append_only` rows from failed
#: nightlies. Chosen a priori: the day the per-record reading landed.
CUTOVER = "2026-12-23"


def _ledger(*sections: str) -> str:
    return "# Ledger\n" + "".join(f"\n## Addendum {n}\n\n{body}\n"
                                  for n, body in enumerate(sections, start=1))


def test_planted_a_peers_later_addendum_does_not_unname_a_cited_blast():
    """RED plant (the fault): session X names its blast in its own addendum;
    session Y appends a later addendum that knows nothing of it. The old
    reading (newest record by file name vs the NEWEST addendum) went red on
    Y's close; read per record, X's citation still names the rows. And a row
    named nowhere still fails, so the check did not go quiet."""
    rec = {"moved": {"Q.cost.fx": {"before": "GREEN", "after": "RED"}},
           "appeared": ["Q.new"], "vanished": []}
    ledger = _ledger("X: blast f236_402a4214_2026-12-23.json moved Q.cost.fx and Q.new.",
                     "Y: an unrelated build.")
    assert fb.unnamed_in_ledger(ledger, "f236_402a4214_2026-12-23.json", rec) == []
    newest = ledger[ledger.rindex("\n## Addendum "):]
    assert [q for q in ("Q.cost.fx", "Q.new") if q not in newest] == ["Q.cost.fx", "Q.new"]
    ledger_gap = _ledger("X: blast f236_402a4214_2026-12-23.json moved Q.cost.fx.", "Y.")
    assert fb.unnamed_in_ledger(ledger_gap, "f236_402a4214_2026-12-23.json", rec) == ["Q.new"]
    assert fb.unnamed_in_ledger(_ledger("Y."), "f236_402a4214_2026-12-23.json", rec) is None


def test_planted_board_rows_are_set_aside_and_a_real_row_is_not():
    """RED plant: the assignment board's rows appear and vanish with the
    board, not the commit; they go to `set_aside` and need no naming. GREEN
    twin, same path: a code question that appears is still listed and still
    owed a name."""
    before = {"HC.governance.assignments.STALL.F123-X": "SKIPPED", "Q1": "GREEN"}
    after = {"HC.governance.assignments.SECOND_LOOK.F123-X": "SKIPPED", "Q1": "GREEN",
             "Q.code.new": "AMBER"}
    b = fb.blast(before, after, dict(after))
    assert b["appeared"] == ["Q.code.new"] and b["vanished"] == [] and b["moved"] == {}
    assert set(b["set_aside"]) == {"HC.governance.assignments.STALL.F123-X",
                                   "HC.governance.assignments.SECOND_LOOK.F123-X"}
    assert b["set_aside"]["HC.governance.assignments.STALL.F123-X"]["after"] == "ABSENT"
    old = {"appeared": ["HC.governance.assignments.SECOND_LOOK.F1"], "vanished": [], "moved": {}}
    assert fb.unnamed_in_ledger(_ledger("Y."), "r.json", old) == []
    assert fb.unnamed_in_ledger(_ledger("Y."), "r.json", b) is None


def test_every_blast_reading_since_the_cutover_is_named_where_its_record_is_cited():
    """R-24 (b): a fix that moved an unclaimed question has broken something.
    Each blast READING run since CUTOVER has every moved, appeared and
    vanished question that is not state-coupled named in a ledger section
    that cites the record's file name, as intended or as a finding. An empty
    blast is the quiet case and needs no words (F74 / CL-1628)."""
    folder = REPO / "artifacts" / "fix_blast"
    if not folder.exists():
        return
    text = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8", errors="replace")
    bad = {}
    for art in sorted(folder.glob("*.json")):
        res = json.loads(art.read_text(encoding="utf-8"))
        if str(res.get("run_on", "")) < CUTOVER or res.get("reading") != "READING":
            continue
        unnamed = fb.unnamed_in_ledger(text, art.name, res)
        if unnamed is None:
            bad[art.name] = "moved questions and no ledger section cites the record"
        elif unnamed:
            bad[art.name] = unnamed
    assert bad == {}, f"blast rows not named where the record is cited: {bad}"
