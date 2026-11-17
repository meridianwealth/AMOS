"""F176 / CL-697 part 2: the creation loop READS the re-judge list
(`bg_rejudge.jsonl`, written since 4a1fceec) and admits each listed cell ONCE
as an ordinary on-time judgement (QUARANTINE, RATIFIED by Hussain, "yes",
ledger note 389323d5: "the cell is judged once afresh as an ordinary on-time
row in the next live week").

WHY A SCHEDULER AND NOT ONLY A LINK. The research note's break (R-CL697,
QUARANTINE's "existing module duplicated" item) asked whether the live loop
already re-judges a cell on its own; if it did, a link would suffice. Measured
on the live stores 2026-11-17 (data/loop_state bg_failures + bg_passes, 6,488
judged rows): 1,061 of 3,964 cells were ever judged more than once, and 3,156
were not judged in the 14 days before the newest judgement. A natural
re-judgement is NOT guaranteed, so the list must be read.

RED plants (fail before the build):
  * `open_rejudges` names each listed cell not yet admitted, by its
    (instrument, interval, family);
  * an admitted cell is never admitted again (the once of the ruling);
  * the admission's cell key is its own (`|rejudge-<late batch_id>`), so the
    continuous re-ask gate and the done set of the late look cannot swallow it;
  * the pipeline reads the open list, writes the admission at the moment the
    cell RUNS, and stamps the judged row with `rejudge_of`;
  * `main` loads the open list after the quarantine is written.
GREEN twin: a cell not on the list keeps its ordinary key and is not admitted.
"""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.research import batch_control as bc

LOOP = Path(__file__).resolve().parents[1] / "scripts" / "loop_background.py"


def _listed(bid, inst="AMD.US", iv="1d", fam="breakout"):
    return {"late_batch_id": bid, "judged_week": "2026-W45",
            "strategy_id": f"S-{bid}", "instrument": inst, "interval": iv,
            "family": fam, "requested_on": "2026-11-17",
            "ruling": bc.QUARANTINE_RULING}


def _body(name):
    src = LOOP.read_text(encoding="utf-8")
    i = src.index(f"def {name}(")
    return src[i:src.index("\ndef ", i + 10)]


def test_plant_open_rejudges_names_each_listed_cell():
    got = bc.open_rejudges([_listed("B1"), _listed("B2", inst="LIN.US")])
    assert got == {("AMD.US", "1d", "breakout"): "B1",
                   ("LIN.US", "1d", "breakout"): "B2"}


def test_plant_an_admitted_cell_is_never_admitted_again():
    adm = bc.admitted_row(late_batch_id="B1", cell="AMD.US|x|rejudge-B1",
                          run_on="2026-11-18")
    assert adm["kind"] == bc.ADMITTED
    assert bc.open_rejudges([_listed("B1"), adm]) == {}


def test_plant_two_late_rows_of_one_cell_are_each_admitted_in_turn():
    rows = [_listed("B1"), _listed("B2")]
    assert bc.open_rejudges(rows) == {("AMD.US", "1d", "breakout"): "B1"}
    rows.append(bc.admitted_row(late_batch_id="B1", cell="c", run_on="d"))
    assert bc.open_rejudges(rows) == {("AMD.US", "1d", "breakout"): "B2"}


def test_plant_the_admission_has_its_own_cell_key():
    assert (bc.rejudge_cell_key("AMD.US|breakout|2026-11-14", "B1")
            == "AMD.US|breakout|2026-11-14|rejudge-B1")


def test_plant_the_pipeline_admits_once_and_stamps_the_row():
    pipe = _body("run_cell_pipeline")
    assert "_REJUDGE" in pipe
    assert "rejudge_cell_key(" in pipe
    assert "admitted_row(" in pipe
    assert 'row["rejudge_of"]' in pipe
    # the admission is written where the cell RUNS (after every deferral)
    assert pipe.index("admitted_row(") > pipe.index("cells_run += 1")


def test_plant_main_loads_the_open_list_after_the_quarantine():
    body = _body("main")
    assert "open_rejudges(" in body
    assert body.index("open_rejudges(") > body.index("_due.rejudge")


def test_twin_a_cell_off_the_list_is_not_admitted():
    assert bc.open_rejudges([]) == {}
    assert bc.open_rejudges([_listed("B1")]).get(
        ("COST.US", "1d", "breakout")) is None
