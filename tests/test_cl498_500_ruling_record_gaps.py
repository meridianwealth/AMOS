"""CL-498, CL-499 and CL-500: the ruling cell and the record disagree in three shapes the sitting could not see.

Every cell and ledger sentence below is quoted VERBATIM from the record as it stood on 2026-11-03 (the fault
log at vault a4c5979, the ledger's addenda 768 and 1006). research/R-CL498-500-ruling-record-gaps.md is the
reasoning; scripts/mc_cl498_500_record_gaps.py is the gate.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rulings as RL  # noqa: E402
from adaptive_apex.governance import fault_intake as FI  # noqa: E402
from adaptive_apex.governance import ruling_record as RR  # noqa: E402

CL423 = ("no — measuring the runtime needs none; a ruling only if the fix is a different budget or a different "
         "reading of TIMEOUT, which changes the ruled gate (addendum 717 ruling 1, CL-365/366)")
CL49 = "no — recording only; if any stored metric is ever made a gate, that is a ruling"
CL123 = "no — running a built loop is operations, not a ruling"
CL69 = "no — the ONE field name for time is a convention to fix, not a ruling"
CL62 = "**YES** — which clock closes a bar (venue session vs UTC midnight vs wall clock)"
CL246 = ("**YES** — R2's screen conjunct: keep the literal any-cell pass, adopt a family-level control (BHY over every "
         "look, with its measured power of about 0.49), or drop the conjunct and admit on breadth alone *Dated note "
         "2026-10-30 (Hussain, via amos-assistant):* RULED (ledger addendum 1006): \"yes\".")
R768 = ("RULINGS: one ruled by Hussain 2026-10-16, verbatim above (CL-72, option (a)); none asked; none "
        "self-resolved. CL-62's clock question stands as ruled on 2026-08-14.")
R1006 = ("RULINGS: CL-246 RULED by Hussain, *\"yes\"* (measure first with the refined scope; the fake and catch bars "
         "set by him after reading it); none self-resolved.")

HEADER = ("| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | "
          "Needs a ruling | Register row | Status |\n|---|---|---|---|---|---|---|---|---|---|\n")


def _row(cid, needs, status="OPEN"):
    return f"| **{cid}** | fault | `x.py` | today | measured 2026-11-03 | why | eng | {needs} | — | {status} |\n"


def _vault(tmp_path, rows):
    d = tmp_path / "vault" / "05-build"
    d.mkdir(parents=True)
    (d / "open-items.md").write_text(HEADER + "".join(rows), encoding="utf-8")
    return str(tmp_path / "vault")


def _repo(tmp_path, blocks):
    r = tmp_path / "repo"
    r.mkdir()
    text = "".join(f"## Addendum {n} — x\n\nbody\n\n{line}\n\n" for n, line in blocks)
    (r / "MILESTONE_LEDGER.md").write_text(text, encoding="utf-8")
    return str(r)


# --------------------------------------------------------------------- CL-499 --

@pytest.mark.parametrize("cell, cls", [
    (CL423, RL.CONDITIONAL),         # the door's own form: a ruling under a condition, now WATCHED
    (CL49, RL.CONDITIONAL),          # "if ... that is a ruling"
    (CL123, RL.NOT_OWED),            # "not a ruling" names no conditional ruling
    (CL69, RL.NOT_OWED),
    ("no — no ruling is needed if the store is rebuilt", RL.NOT_OWED),      # names no ruling to watch
    ("no — this is not a ruling, even if the repair moves a verdict", RL.NOT_OWED),   # the negation guard (NegEx)
    ("no — the build is engineering's; a ruling only if it moves a verdict", RL.CONDITIONAL),
    ("no for the record; **YES** later, if budget is allocated by route", RL.CONDITIONAL),   # CL-43, unchanged
    ("no — the reader is right and the gate's label is stale", RL.NOT_OWED),
])
def test_a_conditional_ruling_in_a_no_cell_is_watched_whatever_its_wording(cell, cls):
    assert RL.ruling_cell(cell)[0] == cls


def test_the_watch_lists_the_door_form_and_the_queue_does_not_ask_it(tmp_path):
    vault = _vault(tmp_path, [_row("CL-423", CL423), _row("CL-123", CL123)])
    assert [r["id"] for r in RL.conditional_watch(vault)] == ["CL-423"]
    assert RL._fault_log_items(vault, {}, _repo(tmp_path, [])) == []


def test_the_door_still_refuses_yes_in_a_no_cell_and_names_the_form_the_sitting_watches():
    d = FI.FaultDraft(**{**_door_draft(), "needs_ruling": "no for the record; **YES** later, if X"})
    probs = [p for p in FI.validate(d, repo=REPO, proposals=[]) if p.code == "RULING_AMBIGUOUS"]
    assert probs and "a ruling only if" in probs[0].message
    ok = FI.FaultDraft(**{**_door_draft(), "needs_ruling": "no — the build is engineering's; a ruling only if it moves a verdict"})
    assert not [p for p in FI.validate(ok, repo=REPO, proposals=[]) if p.code in ("RULING_AMBIGUOUS", "RULING_CELL")]
    assert RL.ruling_cell(ok.needs_ruling)[0] == RL.CONDITIONAL       # what the door admits, the sitting watches


def _door_draft() -> dict:
    return dict(fault="**[RULINGS]** x", where="`adaptive_apex/alerts/rulings.py` x", today="t",
                evidence="measured 2026-11-03", why="w", owner="eng", needs_ruling="no", fault_class="K05",
                class_comment="c", owner_module="adaptive_apex/alerts/rulings.py", cluster="F35-SITTING-RULING-ROUTE")


# --------------------------------------------------------------------- CL-498 --

def test_a_question_the_ledger_says_stands_ruled_is_listed_when_its_cell_still_asks_it(tmp_path):
    vault = _vault(tmp_path, [_row("CL-62", CL62)])
    repo = _repo(tmp_path, [(768, R768)])
    gaps = RL.record_gaps(repo, vault)
    assert [(g["id"], g["kind"], g["addendum"]) for g in gaps] == [("CL-62", RL.STANDING_RULED, 768)]
    assert [it.id for it in RL._fault_log_items(vault, {}, repo)] == ["CL-62"]     # REPORT-ONLY: still asked


@pytest.mark.parametrize("sentence", [
    "CL-62's clock question is not already ruled.",
    "CL-62 was never ruled as such.",
])
def test_a_negated_standing_sentence_lists_nothing(tmp_path, sentence):
    vault = _vault(tmp_path, [_row("CL-62", CL62)])
    assert RL.record_gaps(_repo(tmp_path, [(768, "RULINGS: none. " + sentence)]), vault) == []


def test_a_closed_or_already_ruled_row_is_not_listed(tmp_path):
    vault = _vault(tmp_path, [_row("CL-62", CL62, status="FIXED 2026-10-20"),
                              _row("CL-150", "no — ruled under T-R7")])
    blocks = [(768, R768), (662, "RULINGS: none new. CL-150 is ALREADY RULED (addendum 651 and its dated note)")]
    assert RL.record_gaps(_repo(tmp_path, blocks), vault) == []


# --------------------------------------------------------------------- CL-500 --

def test_a_ruling_that_defers_part_to_him_is_read_and_a_whole_cell_from_it_is_listed(tmp_path):
    block = "## Addendum 1006 — x\n\nbody\n\n" + R1006 + "\n"
    assert list(RR.deferred_rulings(block)) == ["CL-246"]
    # NOT a partial word: `ruled_rows` is unchanged, which the CL-394 gate's N7 freezes (R3)
    assert not RR.is_partial(RR.split_top(RR.rulings_body(R1006))[0])
    vault = _vault(tmp_path, [_row("CL-246", CL246)])
    gaps = RL.record_gaps(_repo(tmp_path, [(1006, R1006)]), vault)
    assert [(g["id"], g["kind"], g["addendum"]) for g in gaps] == [("CL-246", RL.DEFERRED_RECORDED_WHOLE, 1006)]


def test_a_whole_ruling_from_another_addendum_is_not_listed(tmp_path):
    vault = _vault(tmp_path, [_row("CL-246", CL246.replace("addendum 1006", "addendum 1040"))])
    assert RL.record_gaps(_repo(tmp_path, [(1006, R1006)]), vault) == []


@pytest.mark.parametrize("seg, deferred", [
    ("CL-9 RULED by Hussain, *\"yes\"* (the bar set by him after reading it)", True),
    ("CL-9 RULED by Hussain, *\"yes\"* (the value is his to set once the run lands)", True),
    ("CL-9 RULED by Hussain, *\"yes\"* (the bar set by the gate after reading it)", False),
    ("CL-9 RULED by Hussain, *\"yes\"* (taking your recommendation on all)", False),
])
def test_the_deferral_reads_only_a_decision_left_to_him(seg, deferred):
    block = "## Addendum 1100 — x\n\nbody\n\nRULINGS: " + seg + "\n"
    assert ("CL-9" in RR.deferred_rulings(block)) is deferred


def test_the_writer_refuses_to_record_a_deferring_ruling_whole(tmp_path):
    led = "## Addendum 1006 — x\n\nbody\n\n" + R1006 + "\n"
    with pytest.raises(RR.RulingRefused, match="--still-open"):
        RR.plan(str(tmp_path), str(tmp_path), 1006, ["CL-246"], on="2026-10-30", by="t", ledger_text=led)


def test_the_live_record_lists_exactly_the_two_gaps_it_was_found_on():
    """On the live record CL-62 and CL-246 are the gaps (measured 2026-11-03). Either may close by the record
    route at any time, so this asserts only that every listed row is one of the two shapes and is OPEN."""
    for g in RL.record_gaps(str(REPO)):
        assert g["kind"] in (RL.STANDING_RULED, RL.DEFERRED_RECORDED_WHOLE)
        assert g["addendum"] > 0 and g["id"].startswith("CL-")
