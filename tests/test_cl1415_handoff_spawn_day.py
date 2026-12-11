"""F335 / CL-1415 — a hand_off row is dated by the day the strategy was BORN,
never by the bar date its trial is about.

PLANTS (RED on bcfe8c44, before the build): the pool row records its
registration day (`registered_on`), `spawn` takes it, the creation loop
passes its pass day, the hand-off reads it, a row that never recorded one
says its date is only the trial date (a lower bound), and the latency fold
reads a pre-rule hand_off row by the day the fabric recorded it.
TWINS (GREEN before and after): a row whose trial date IS its birth day
hands off on that day; every non-hand_off stage keeps its occurred_at.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.prospecting import handoff as ho
from adaptive_apex.prospecting.fabric_ledger import (
    FabricEntry, FabricEvent, FabricLedger, LOOK_COST)
from adaptive_apex.prospecting.ledger_folds import pipeline_latency
from adaptive_apex.research import trial_registry as tr

BASIS = "CL-1415 plant world, chosen a priori"
NL = chr(10)
REPO = Path(__file__).resolve().parents[1]
TABLE = [{"instrument": "ALPHA-USD.CC"}]
NODES = [{"instrument": "ALPHA-USD.CC", "patch_id": "crypto/global/board-admitted"}]


def _pool(tmp_path, row: dict) -> Path:
    p = tmp_path / "pool.jsonl"
    p.write_text(json.dumps(row) + NL, encoding="utf-8")
    return p


def _episode(date: str, **extra) -> dict:
    row = tr.Trial(trial_id="S-BG-6093", date=date,
                   trial_type=tr.TrialType.EPISODE, basis=BASIS,
                   strategy_id="S-BG-6093",
                   instrument_bar_size="ALPHA-USD.CC 4h"
                   ).as_row(tr.TrialEvent.REGISTERED)
    row.pop("registered_on", None)       # a row as written before V4
    row.update(extra)
    return row


def _handoff(tmp_path, row: dict, on: str = "2026-12-11"):
    led = FabricLedger(tmp_path / "led.jsonl")
    ho.sync(ledger=led, on=on, tick="t1", pool_path=_pool(tmp_path, row),
            table_rows=TABLE, snapshot_nodes=NODES)
    (e,) = [x for x in FabricLedger.read_all(led.path) if x.stage == "hand_off"]
    return e


# --- the record ------------------------------------------------------------

def test_plant_trial_row_records_the_day_it_was_registered(tmp_path):
    t = tr.Trial(trial_id="S1", date="2025-07-04 00:00",
                 trial_type=tr.TrialType.EPISODE, basis=BASIS,
                 strategy_id="S1", registered_on="2026-12-11")
    row = t.as_row(tr.TrialEvent.REGISTERED)
    assert row["registered_on"] == "2026-12-11"
    assert row["date"] == "2025-07-04 00:00"
    p = tmp_path / "pool.jsonl"
    p.write_text(json.dumps(row) + NL, encoding="utf-8")
    (back,) = tr.read(p)
    assert back.registered_on == "2026-12-11"
    assert "registered_on" in tr.RECORD_FIELDS_V4


def test_plant_registered_day_never_falls_back_to_the_trial_date():
    assert tr.registered_day({"date": "2022-02-16 03:00"}) is None
    assert tr.registered_day({"date": "2022-02-16 03:00",
                              "registered_on": "2026-12-11"}) == "2026-12-11"


def test_plant_spawn_takes_registered_on_and_writes_it(tmp_path):
    from adaptive_apex.research import spawn as sp
    import inspect
    assert "registered_on" in inspect.signature(sp.spawn).parameters


def test_plant_creation_loop_passes_its_pass_day_to_spawn_and_respawn():
    """Read off the source: every spawn/respawn call in run_cell_pipeline
    passes `registered_on=run_on` (the pass day), never the cell's bar date."""
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body
              if isinstance(n, ast.FunctionDef) and n.name == "run_cell_pipeline")
    calls = [c for c in ast.walk(fn) if isinstance(c, ast.Call)
             and getattr(c.func, "id", None) in ("spawn", "respawn")]
    assert len(calls) >= 2
    for c in calls:
        kw = {k.arg: k.value for k in c.keywords}
        assert "registered_on" in kw, ast.unparse(c)[:80]
        assert ast.unparse(kw["registered_on"]) == "run_on"


# --- the hand-off ----------------------------------------------------------

def test_plant_handoff_is_dated_by_the_birth_day_not_the_bar_date(tmp_path):
    e = _handoff(tmp_path, _episode("2025-07-04 00:00",
                                    registered_on="2026-11-30"))
    assert e.occurred_at == "2026-11-30"
    assert ho.SPAWN_DAY_MARK + ho.SPAWN_RECORDED + ho.SPAWN_DAY_END in e.findings
    assert "2025-07-04 00:00" in e.findings     # kept, as what it is


def test_plant_unrecorded_birth_day_says_its_date_is_only_the_trial_date(tmp_path):
    e = _handoff(tmp_path, _episode("2022-02-16 03:00"))
    assert e.occurred_at == "2022-02-16 03:00"      # unchanged: a lower bound
    assert ho.SPAWN_DAY_MARK + ho.SPAWN_TRIAL_DATE + ho.SPAWN_DAY_END in e.findings
    # and the fold does not read it as a birth day
    marks, status = pipeline_latency([e])
    assert marks["crypto/global/board-admitted"]["hand_off"] == "2026-12-11"
    assert "1 of them record no spawn day" in status


def test_twin_birth_day_equal_to_trial_date_hands_off_that_day(tmp_path):
    e = _handoff(tmp_path, _episode("2026-11-30", registered_on="2026-11-30"))
    assert e.occurred_at == "2026-11-30"
    assert e.recorded_on == "2026-12-11"


# --- the fold --------------------------------------------------------------

def _look(eid, stage, occurred_at, recorded_on, findings=None):
    return FabricEntry(entry_id=eid, event=FabricEvent.LOOK,
                       recorded_on=recorded_on, occurred_at=occurred_at,
                       patch_id="crypto/global/board-admitted", stage=stage,
                       cost_vector=dict(LOOK_COST), strategy_id="S-1",
                       findings=findings)


def test_plant_fold_reads_a_pre_rule_handoff_by_its_recorded_day():
    """The live shape: hand_off '2022-02-16 03:00' recorded 2026-09-18 on a
    patch whose first sentinel is 2026-09-08."""
    marks, status = pipeline_latency([
        _look("s", "sentinel", "2026-09-08", "2026-09-08"),
        _look("h", "hand_off", "2022-02-16 03:00", "2026-09-18",
              findings="ALPHA-USD.CC 4h: spawned 2022-02-16 03:00 by the "
                       "creation loop from a table row; gate: ready"),
    ])
    m = marks["crypto/global/board-admitted"]
    assert m["hand_off"] == "2026-09-18"
    assert m["hand_off"] >= m["sentinel"]
    assert "1 of them record no spawn day" in status


def test_plant_fold_reads_a_marked_handoff_by_its_spawn_day():
    marks, status = pipeline_latency([
        _look("h", "hand_off", "2026-11-30", "2026-12-11",
              findings=f"x {ho.SPAWN_DAY_MARK}{ho.SPAWN_RECORDED}"
                       f"{ho.SPAWN_DAY_END}; gate: ready")])
    assert marks["crypto/global/board-admitted"]["hand_off"] == "2026-11-30"
    assert "record no spawn day" not in status


def test_twin_other_stages_keep_their_occurred_at():
    marks, _ = pipeline_latency([
        _look("s", "sentinel", "2026-09-01T00:00", "2026-09-02"),
        _look("l", "L1", "2026-09-02T00:00", "2026-09-03")])
    m = marks["crypto/global/board-admitted"]
    assert m == {"sentinel": "2026-09-01T00:00", "L1": "2026-09-02T00:00"}
