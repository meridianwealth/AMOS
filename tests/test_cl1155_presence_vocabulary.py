"""F10 / CL-1155: a new creation outcome kind stopped the fabric's presence
refresh for the third time (CL-459, CL-839, CL-1155). Plants first: the F198
outcome on a cell row raised on HEAD; the twin is the same path with a kind
the pre-registration already named. Then the two mechanisms: the WRITER
contract (every cell outcome `mark()` can write classifies, so the build that
adds a kind fails here) and the fabric receipt (a failed refresh is RED on the
nightly instead of a field no monitor reads)."""

import json
from pathlib import Path

import pytest

from adaptive_apex.prospecting import presence_seeding as ps
from adaptive_apex.prospecting.presence_seeding import (
    SeedingMisuse, classify, recut_from_bg_progress, writer_outcome_prefixes)
from adaptive_apex.health.learning_health import (
    analyze_fabric_learning, presence_refresh_receipt)

REPO = Path(__file__).resolve().parents[1]
WRITER = REPO / "scripts" / "loop_background.py"
F198 = ("no completed round trip in the development span: no pilot window "
        "can count one (F198)")


def _ledger(tmp_path, rows):
    p = tmp_path / "bg_progress.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return p


def _counts(records):
    return {(r.family, r.instrument): (r.n_attempts, r.n_hits, r.present)
            for r in records}


BASE = [
    {"cell": "MU.US|dead_cat|@15m", "outcome": "screen: absent"},
    {"cell": "MU.US|dead_cat|@15m", "outcome": "judged: FAILED"},
    {"cell": "SGDCAD.FOREX|trend", "outcome": "pilot: killed"},
]


def test_plant_the_f198_outcome_on_a_cell_row_changes_no_count(tmp_path):
    """RED on HEAD (SeedingMisuse): the live store's row 533,328 shape."""
    planted = BASE + [{"cell": "MU.US|dead_cat|@15m", "outcome": F198},
                      {"cell": "AIQUY.US|divergence", "outcome": F198}]
    clean = recut_from_bg_progress(_ledger(tmp_path, BASE), recut_on="2026-12-10")
    (tmp_path / "p").mkdir()
    dirty = recut_from_bg_progress(_ledger(tmp_path / "p", planted),
                                   recut_on="2026-12-10")
    assert _counts(dirty) == _counts(clean)
    assert ("divergence", "AIQUY.US") not in _counts(dirty)


def test_twin_a_named_ex_ante_kind_on_the_same_path_changes_no_count(tmp_path):
    planted = BASE + [{"cell": "MU.US|dead_cat|@15m",
                       "outcome": "infeasible window ex ante"}]
    clean = recut_from_bg_progress(_ledger(tmp_path, BASE), recut_on="2026-12-10")
    (tmp_path / "p").mkdir()
    dirty = recut_from_bg_progress(_ledger(tmp_path / "p", planted),
                                   recut_on="2026-12-10")
    assert _counts(dirty) == _counts(clean)


def test_an_unnamed_kind_is_still_refused_never_guessed(tmp_path):
    for outcome in ("no round trip", "Screen refused: x", "frozen judge"):
        p = _ledger(tmp_path, [{"cell": "X|trend", "outcome": outcome}])
        assert classify(outcome) is None
        with pytest.raises(SeedingMisuse, match="re-registration"):
            recut_from_bg_progress(p, recut_on="2026-12-10")


def test_every_cell_outcome_the_writer_can_write_classifies():
    """THE CONTRACT. A `mark(cell, ...)` whose outcome the recut cannot
    classify fails HERE, in the build that adds it, not on the fabric's next
    pass. A cell outcome with no literal prefix is refused too: it cannot be
    classified before it is written."""
    calls = writer_outcome_prefixes(WRITER.read_text(encoding="utf-8"))
    assert len(calls) >= 19, calls          # 19 call sites on 2026-12-10
    keys = {k for _, k, _ in calls}
    assert keys <= set(ps.CELL_KEY_NAMES + ps.INSTRUMENT_KEY_NAMES), (
        f"mark() called with an undeclared key {keys}: declare it in "
        "presence_seeding.CELL_KEY_NAMES or INSTRUMENT_KEY_NAMES")
    bad = [(line, prefix) for line, key, prefix in calls
           if key in ps.CELL_KEY_NAMES
           and (prefix is None or classify(prefix) is None)]
    assert not bad, (
        f"cell outcomes no dated section of the pre-registration names: {bad}"
        " — classify them (a phase re-ruling, data/prospecting/"
        "presence_preregistration.md) in the same act that adds them")


def test_the_instrument_keys_carry_no_cell_separator():
    """The recut skips a key without "|"; `iv_key` is refusal_key's
    "sym@iv@vendor" or "sym@iv@UNROUTED", so its rows never classify."""
    from adaptive_apex.data_vendors.routing import refusal_key
    assert "|" not in refusal_key("MU.US", "15m", "eodhd")
    src = WRITER.read_text(encoding="utf-8")
    assert 'iv_key = f"{sym}@{hunt_iv}@UNROUTED"' in src


def test_the_contract_catches_a_planted_new_kind():
    """The check's own plant: a writer that adds a kind fails the contract."""
    src = ('def f(cell, iv_key):\n'
           '    mark(cell, "screen: absent")\n'
           '    mark(cell, f"brand new kind: {x}"[:300])\n'
           '    mark(iv_key, _f03.refusal)\n')
    calls = writer_outcome_prefixes(src)
    unclassified = [p for _, k, p in calls
                    if k == "cell" and classify(p or "") is None]
    assert unclassified == ["brand new kind: "]


def _fabric(tmp_path, rows):
    p = tmp_path / "data" / "prospecting" / "loop_progress.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


ERR = {"cycle_on": "2026-12-08", "full_tick": False,
       "presence_refresh_error": "SeedingMisuse: unrecognised outcome 'x'"}
OK = {"cycle_on": "2026-12-08", "full_tick": True, "presence_records": 7535}


def test_plant_a_failed_refresh_reads_red_with_its_run(tmp_path):
    _fabric(tmp_path, [OK, OK, ERR, {**ERR, "cycle_on": "2026-12-09"},
                       {"cycle_on": "2026-12-09", "full_tick": False}])
    rec = presence_refresh_receipt("2026-12-10", str(tmp_path))
    assert rec.outcome == "RED"
    assert "last 2 cycle(s)" in rec.detail and "2026-12-08" in rec.detail
    assert rec.question_id == "H32.fabric.presence_fresh"
    receipts, _ = analyze_fabric_learning("2026-12-10", root=str(tmp_path))
    assert [r.outcome for r in receipts
            if r.question_id == "H32.fabric.presence_fresh"] == ["RED"]


def test_twin_a_refresh_that_wrote_after_failures_is_green(tmp_path):
    _fabric(tmp_path, [ERR, ERR, OK])
    assert presence_refresh_receipt("2026-12-10", str(tmp_path)).outcome == "GREEN"


def test_no_refresh_tried_is_named_unmeasured(tmp_path):
    rec = presence_refresh_receipt("2026-12-10", str(tmp_path))
    assert rec.outcome == "SKIPPED" and "waiting on" in rec.detail
