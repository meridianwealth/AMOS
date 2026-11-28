"""The judgement audit (`adaptive_apex/health/fix_judgement.py`, addendum 587)
— each mechanism two-way on the same path (R-24 (a)): the planted wrong
judgement is refused or flagged, its sound twin admitted or quiet."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))

from adaptive_apex.health import fix_judgement as fj  # noqa: E402
from adaptive_apex.health import fix_loop as fl  # noqa: E402
from test_fix_loop import NOTE_TEXT, _night, _root, _state  # noqa: E402

ROW = "FX-CAP-x"
DIAG = dict(klass="K06", locus="data/x.jsonl",
            gap="the verdict is stored beside a value that no longer reproduces it",
            alternatives=["a stale input feeding the verdict"])


def _open(tmp_path, day="2026-10-01"):
    h = _root(tmp_path)
    _night(h, day, "AMBER")
    fl.checker_step(day, str(h))
    return h


def _note(tmp_path, drop=None):
    text = NOTE_TEXT if drop is None else NOTE_TEXT.replace(f"## {drop}", "## Something else")
    p = tmp_path / f"R-note-{drop or 'full'}.md"
    p.write_text(text, encoding="utf-8")
    return str(p)


def _read(h, reader, perspective, klass="K06", locus="data/x.jsonl", on="2026-10-01"):
    return fj.reader_event(str(h), row=ROW, on=on, klass=klass, locus=locus,
                           gap="an independent reading of the evidence pack", perspective=perspective,
                           reader_id=reader)


# ------------------------------------------------------------------ the differential

def test_a_diagnosis_without_an_alternative_is_refused_with_one_admitted(tmp_path):
    h = _open(tmp_path)
    with pytest.raises(ValueError, match="ALTERNATIVE"):
        fl.agent_event(str(h), row=ROW, verb="diagnosed", on="2026-10-01", **dict(DIAG, alternatives=[]))
    with pytest.raises(ValueError, match="benchmark class"):
        fl.agent_event(str(h), row=ROW, verb="diagnosed", on="2026-10-01", **dict(DIAG, klass="bug"))
    with pytest.raises(ValueError, match=">= 40"):
        fl.agent_event(str(h), row=ROW, verb="diagnosed", on="2026-10-01", **dict(DIAG, gap="short"))
    fl.agent_event(str(h), row=ROW, verb="diagnosed", on="2026-10-01", **DIAG)
    assert 1 in _state(h)["diagnosed"]


def test_the_note_needs_its_six_judgement_sections_and_its_legs(tmp_path):
    assert fj.drill_note_gaps(_note(tmp_path)) == []
    gaps = fj.drill_note_gaps(_note(tmp_path, drop="Pre-mortem"))
    assert gaps == ["no 'Pre-mortem' section"]
    assert fj.drill_note_gaps(str(tmp_path / "absent.md"))[0].endswith("does not exist")
    legless = tmp_path / "legless.md"
    legless.write_text("\n".join(f"## {s}" for s in fj.NOTE_SECTIONS), encoding="utf-8")
    assert any("graded" in g for g in fj.drill_note_gaps(str(legless)))


# ------------------------------------------------------------------ the contract

def test_a_contract_needs_a_diagnosis_a_must_not_move_set_and_a_date(tmp_path):
    h = _open(tmp_path)
    with pytest.raises(ValueError, match="diagnosed` first"):
        fl.agent_event(str(h), row=ROW, verb="contracted", on="2026-10-01", quiet=["Q9.C1"],
                       unmoved=["Q8.x"], by="2026-10-30")
    fl.agent_event(str(h), row=ROW, verb="diagnosed", on="2026-10-01", **DIAG)
    with pytest.raises(ValueError, match="must NOT move"):
        fl.agent_event(str(h), row=ROW, verb="contracted", on="2026-10-01", quiet=["Q9.C1"],
                       unmoved=[], by="2026-10-30")
    with pytest.raises(ValueError, match="date by which"):
        fl.agent_event(str(h), row=ROW, verb="contracted", on="2026-10-05", quiet=["Q9.C1"],
                       unmoved=["Q8.x"], by="2026-10-01")
    fl.agent_event(str(h), row=ROW, verb="contracted", on="2026-10-01", quiet=["Q9.C1"],
                   unmoved=["Q8.x"], by="2026-10-30")


def _proved_row(tmp_path, unmoved_fires: bool):
    h = _open(tmp_path)
    fl.agent_event(str(h), row=ROW, verb="diagnosed", on="2026-10-01", **DIAG)
    fl.agent_event(str(h), row=ROW, verb="contracted", on="2026-10-01", quiet=["Q9.C1"],
                   unmoved=["Q8.C1"], by="2026-10-30")
    _read(h, "reader-1", "store")
    fl.agent_event(str(h), row=ROW, verb="proved", on="2026-10-01", plant="a", twin="b",
                   note=_note(tmp_path))
    for d in ("2026-10-02", "2026-10-03", "2026-10-04"):
        _night(h, d, "GREEN")
        if unmoved_fires and d == "2026-10-03":
            from test_fix_loop import _w
            _w(h / "harness_ledger.jsonl", [{"run_on": d, "question_id": "Q8.C1", "outcome": "AMBER",
                                             "detail": "something the fix moved"}])
        rs = {r.question_id: r for r in fl.checker_step(d, str(h))[0]}
    return h, rs


def test_a_contract_is_scored_at_closure_broken_when_a_must_not_move_receipt_fires(tmp_path):
    h, rs = _proved_row(tmp_path / "broken", unmoved_fires=True)
    assert _state(h)["state"] == "CLOSED"                       # the alarm went quiet...
    c = rs["HC.fixloop.contract"]
    assert c.outcome == "AMBER" and "Q8.C1 MOVED" in c.detail    # ...and the judgement was still wrong
    h2, rs2 = _proved_row(tmp_path / "kept", unmoved_fires=False)
    c2 = rs2["HC.fixloop.contract"]
    assert c2.outcome == "GREEN" and "contracts kept 1, broken 0" in c2.detail


# ------------------------------------------------------------------ the blind read

def test_the_proof_waits_for_the_blind_read_and_a_double_disagreement_goes_to_the_sitting(tmp_path):
    h = _open(tmp_path)
    fl.agent_event(str(h), row=ROW, verb="diagnosed", on="2026-10-01", **DIAG)
    fl.agent_event(str(h), row=ROW, verb="contracted", on="2026-10-01", quiet=["Q9.C1"],
                   unmoved=["Q8.x"], by="2026-10-30")
    note = _note(tmp_path)
    with pytest.raises(ValueError, match="AWAITING_READ"):          # one row is the top quarter
        fl.agent_event(str(h), row=ROW, verb="proved", on="2026-10-01", plant="a", twin="b", note=note)
    _read(h, "reader-1", "store", klass="K04", locus="data/other.jsonl")     # disagrees
    with pytest.raises(ValueError, match="AWAITING_THIRD"):
        fl.agent_event(str(h), row=ROW, verb="proved", on="2026-10-01", plant="a", twin="b", note=note)
    _read(h, "reader-2", "ruling", klass="K04", locus="data/other.jsonl")    # disagrees again
    with pytest.raises(ValueError, match="sitting"):
        fl.agent_event(str(h), row=ROW, verb="proved", on="2026-10-01", plant="a", twin="b", note=note)
    rs = {r.question_id: r for r in fl.checker_step("2026-10-01", str(h))[0]}
    # ROW is the legacy id; the receipt names the canonical row (I58 / CL-108)
    assert rs["HC.fixloop.blind"].outcome == "AMBER" and fl.canon_row(ROW) in rs["HC.fixloop.blind"].detail
    # the twin: the second reader agrees, and the proof is admitted
    h2 = _open(tmp_path / "twin")
    fl.agent_event(str(h2), row=ROW, verb="diagnosed", on="2026-10-01", **DIAG)
    fl.agent_event(str(h2), row=ROW, verb="contracted", on="2026-10-01", quiet=["Q9.C1"],
                   unmoved=["Q8.x"], by="2026-10-30")
    _read(h2, "reader-1", "store", klass="K04", locus="data/other.jsonl")
    _read(h2, "reader-2", "ruling")                                           # agrees
    (tmp_path / "twin2").mkdir()
    fl.agent_event(str(h2), row=ROW, verb="proved", on="2026-10-01", plant="a", twin="b",
                   note=_note(tmp_path / "twin2"))
    assert _state(h2)["state"] == "PROVED_AWAITING_CHECKER"


def test_readers_must_be_distinct_in_identity_and_perspective_and_never_the_builder(tmp_path):
    h = _open(tmp_path)
    _read(h, "reader-1", "store")
    with pytest.raises(ValueError, match="already read"):
        _read(h, "reader-1", "ruling")
    with pytest.raises(ValueError, match="perspective has already"):
        _read(h, "reader-2", "store")
    with pytest.raises(ValueError, match="not the agent"):
        _read(h, "agent", "consumer")
    with pytest.raises(ValueError, match="perspective must be"):
        _read(h, "reader-3", "vibes")


def test_the_blind_read_is_required_on_the_top_quarter_and_on_every_row_in_drift():
    q = [{"row": f"r{i}", "role": "engineering"} for i in range(8)] + [{"row": "op", "role": "operator"}]
    assert [fj.blind_required(f"r{i}", q, False) for i in range(8)] == [True, True] + [False] * 6
    assert all(fj.blind_required(f"r{i}", q, True) for i in range(8))


# ------------------------------------------------------------------ drift from real rows

def _drift_root(tmp_path, n_agree, n_disagree):
    h = tmp_path / "health"
    ev_c, ev_a, ev_r = [], [], []
    for i in range(n_agree + n_disagree):
        row = f"FX-r{i:03d}"
        day = f"2026-{9 + i // 28:02d}-{1 + i % 28:02d}"
        ev_c.append({"row": row, "who": "checker", "verb": "opened", "inst": 1, "on": day,
                     "role": "engineering", "question_ids": ["Q1.x"]})
        ev_a.append({"row": row, "who": "agent", "verb": "diagnosed", "inst": 1, "on": day,
                     "klass": "K06", "locus": "a.jsonl"})
        ev_r.append({"row": row, "who": "reader", "verb": "read", "inst": 1, "on": day,
                     # CL-618 (RULED 2026-11-10): agreement is on the file, so a
                     # disagreeing read names another file (was: another class)
                     "klass": "K06", "locus": "a.jsonl" if i < n_agree else "b.jsonl",
                     "perspective": "store", "reader_id": "r"})
    from test_fix_loop import _w
    _w(h / "fix_loop" / "checker_events.jsonl", ev_c)
    _w(h / "fix_loop" / "agent_events.jsonl", ev_a)
    _w(h / "fix_loop" / "reader_events.jsonl", ev_r)
    return h


def test_drift_is_unmeasured_below_the_baseline_then_amber_on_a_rise_green_when_steady(tmp_path):
    h = _drift_root(tmp_path / "few", 10, 0)
    on, why = fj.drift_state(fl.load(str(h)), str(h), lambda q: {})
    assert on is None and "UNMEASURED" in why
    h = _drift_root(tmp_path / "rise", 40, 20)                 # 40 agree, then 20 disagree
    on, why = fj.drift_state(fl.load(str(h)), str(h), lambda q: {})
    assert on is True and "observed error rate 1.00" in why
    h = _drift_root(tmp_path / "steady", 60, 0)
    on, _ = fj.drift_state(fl.load(str(h)), str(h), lambda q: {})
    assert on is False


# ------------------------------------------------------------------ the drill audit

def test_the_drill_audit_reads_the_record_not_the_agents_account(tmp_path):
    h = _open(tmp_path)
    # a `recorded` with no diagnosis, contract or proof — written straight to the agent log
    from test_fix_loop import _w
    _w(h / "fix_loop" / "agent_events.jsonl", [{"row": ROW, "who": "agent", "verb": "recorded",
                                                 "inst": 1, "on": "2026-10-01", "commit": "abc"}])
    rs = {r.question_id: r for r in fl.checker_step("2026-10-01", str(h))[0]}
    assert rs["HC.fixloop.drill"].outcome == "AMBER" and "diagnosed, contracted, proved" in rs["HC.fixloop.drill"].detail
    # the twin: a row that went through the whole drill, then recorded while live
    h2 = _open(tmp_path / "full")
    fl.agent_event(str(h2), row=ROW, verb="diagnosed", on="2026-10-01", **DIAG)
    fl.agent_event(str(h2), row=ROW, verb="contracted", on="2026-10-01", quiet=["Q9.C1"],
                   unmoved=["Q8.x"], by="2026-10-30")
    _read(h2, "reader-1", "store")
    fl.agent_event(str(h2), row=ROW, verb="proved", on="2026-10-01", plant="a", twin="b",
                   note=_note(tmp_path))
    fl.agent_event(str(h2), row=ROW, verb="recorded", on="2026-10-01", commit="abc123")
    rs2 = {r.question_id: r for r in fl.checker_step("2026-10-01", str(h2))[0]}
    assert rs2["HC.fixloop.drill"].outcome == "GREEN", rs2["HC.fixloop.drill"].detail


def test_cl618_plant_a_read_with_the_right_file_and_another_class_agrees():
    """CL-618 RULED (b): the file decides agreement; the class is recorded beside it."""
    d = {"klass": "K00:design", "locus": "adaptive_apex/x.py"}
    r = {"klass": "K00:measured", "locus": "./adaptive_apex/X.py"}
    assert fj.agree(d, r) and not fj.class_agrees(d, r)


def test_cl618_twin_a_read_naming_another_file_disagrees_whatever_its_class():
    d = {"klass": "K05", "locus": "adaptive_apex/x.py"}
    assert not fj.agree(d, {"klass": "K05", "locus": "adaptive_apex/y.py"})
    assert not fj.agree(d, {"klass": "K05", "locus": ""})
