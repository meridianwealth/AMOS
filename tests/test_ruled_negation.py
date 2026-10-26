"""CL-394 (F35): the ruled-by reader refuses a verb its own clause negates.

`adaptive_apex/governance/ruling_record.py` read "None ruled by Hussain" mid-segment (addenda 644, 793) and
the first half of a strike cut at its `;` (799) as rulings. Research, the pre-registered simulation and its
held-out set: `research/R-CL394-ruled-negation.md`; gate `scripts/mc_cl394_ruled_negation.py`.
"""
from __future__ import annotations

import re
from pathlib import Path

from adaptive_apex.governance import ruling_record as RR

REPO = Path(__file__).resolve().parents[1]
QUOTE_BLOCK = '## Addendum 9001 — t\n\nHe answered *"yes"*.\n\n'


def _segs(line: str):
    return RR.ruled_segments(QUOTE_BLOCK + line + "\nFILES: none.\n")


def test_a_mid_segment_none_is_not_a_ruling():
    # 644's and 793's shapes: the negation is the verb's own subject, after a sentence end
    assert _segs('RULINGS: CL-9001 "agrees" means inside the band. None ruled by Hussain') == []
    assert _segs("RULINGS: R-F86-1 (the key is declared). None ruled by Hussain in this act.") == []


def test_negated_and_hypothetical_auxiliaries_are_not_rulings():
    for s in ("CL-9001 was not ruled by Hussain", "CL-9001 has never been ratified by Hussain",
              "CL-9001 is not yet ratified by Hussain", "the build stands. Neither ruled by Hussain",
              "CL-9001 to be ratified by Hussain at the next sitting", "CL-9001 stands until ratified by Hussain"):
        assert _segs("RULINGS: " + s) == [], s


def test_a_negation_in_the_ruled_content_behind_a_dash_is_still_a_ruling():
    # 633's and 642's shapes: the ruling's CONTENT is a negation; the verb's clause is not
    for s in ("CL-9001: the census is NOT widened to `artifacts/` — ruled by Hussain in session",
              'CL-9001: re-reads are not added to the count — RULED by Hussain, *"yes"*'):
        assert len(_segs("RULINGS: " + s)) == 1, s


def test_a_negation_in_an_earlier_sentence_does_not_reach_the_verb():
    # 776's shape
    seg = _segs("RULINGS: no open ticket (none). R-F21-1 RATIFIED by Hussain 2026-10-17 (addendum 775)")
    assert len(seg) == 1 and "R-F21-1" in seg[0]


def test_pseudo_triggers_and_code_spans_do_not_negate():
    assert len(_segs("RULINGS: CL-9001, no longer provisional, RATIFIED by Hussain")) == 1
    assert len(_segs('RULINGS: CL-9001 (`no_default` stays) RULED by Hussain, *"yes"*')) == 1


def test_a_strike_cut_at_its_semicolon_is_withdrawn_and_the_restatement_reads():
    # 799's shape
    line = 'RULINGS: ~~CL-9001 RATIFIED by Hussain, "yes"; CL-9002 note~~ CL-9003 RULED by Hussain, "yes"'
    segs = _segs(line)
    assert len(segs) == 1 and "CL-9003" in segs[0] and "CL-9001" not in segs[0]


def test_a_leading_none_stays_excluded_as_before():
    # unchanged and deliberately conservative: 843's back-reference reads refused, as it did
    assert _segs("RULINGS: none asked — CL-9001 RULED by Hussain in addendum 814") == []


def test_ruled_rows_never_retires_a_row_named_in_a_negated_segment():
    led = QUOTE_BLOCK + "RULINGS: CL-9001 built as proposed. None ruled by Hussain in this act.\nFILES: none.\n"
    assert "CL-9001" not in RR.ruled_rows(led)
    assert RR.ledger_rules(led, "CL-9001") == []


def test_anchors_do_not_emit_a_negated_segment():
    led = QUOTE_BLOCK.replace("9001", "901") + "RULINGS: R-F42-3 means the band. None ruled by Hussain\nFILES: none.\n"
    assert [a for a in RR.anchors(led, cluster_numbers={42: "F42-X"}, since=0) if a.source.startswith("RULINGS")] == []


def test_a_note_head_that_negates_its_ruled_word_is_not_a_ruling():
    head = 'Dated note 2026-10-26 (prod-8a) — CL-9001 NOT RULED by Hussain'
    seg = "*" + head + '*: he said *"later"*.\n'
    assert RR.note_clause_failed(seg, head) == "head negates the ruled word"
    assert RR.note_rulings("## Addendum 9001 — t\n\n" + seg, 9001) == []


def test_the_comma_residual_is_refused_and_named():
    # LIMIT, chosen fail-closed (research note section 6): a content negation within six words and
    # joined only by a comma is read as negating the verb; none on the record
    assert _segs("RULINGS: CL-9001: the loop does not restart onto uncommitted code, as ruled by Hussain") == []


# ------------------------------------------------------------------ the real record
_LEDGER = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
_OLD_RULED = re.compile(r"\b(ruled|ratified)\s+by\s+Hussain\b", re.I)
_ID = re.compile(r"\bCL-\d+\b|\bR-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-\d+\b")


def test_the_real_negated_segments_no_longer_read_as_rulings():
    for n in (644, 793):
        block = RR.addendum_block(_LEDGER, n)
        assert block and not any("None ruled by Hussain" in s for s in RR.ruled_segments(block)), n
    assert any("R-F21-1 RATIFIED" in s for s in RR.ruled_segments(RR.addendum_block(_LEDGER, 776)))
    segs_799 = RR.ruled_segments(RR.addendum_block(_LEDGER, 799))
    assert not any("~~" in s for s in segs_799) and any("R-CC-1" in s for s in segs_799)


def test_the_fix_only_removes_acceptances_on_the_whole_ledger():
    """Per addendum, the ids the new reader accepts are a SUBSET of what the old reader accepted."""
    for m in RR._ADDENDUM.finditer(_LEDGER):
        block = m.group(0)
        old = set()
        for line in block.split("\n"):
            if line.startswith("RULINGS"):
                body = line.split(":", 1)[1] if ":" in line else ""
                for s in RR.split_top(body):
                    if _OLD_RULED.search(s) and not RR._NONE_LEAD.match(s):
                        old |= set(_ID.findall(s))
        new = {i for s in RR.ruled_segments(block) for i in _ID.findall(s)}
        assert new <= old, (m.group(1), sorted(new - old))
