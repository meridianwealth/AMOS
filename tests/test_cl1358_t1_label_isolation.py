"""F309 / CL-1358: one torn LABEL or LEARNING input must not stop the T1 paper book.

`t1_paper_run.main` read the bucket cut (prospecting's store, a telemetry label)
with a bare `json.loads` and bg_passes (the creation loop's store, creation scores
only) through the strict reader, and built the F25 ledger, outside any guard:
either torn file, or a raise in a learning wire, stopped every leg. Now each is a
`label_read`: the legs step, the label reads absent with why, the snapshot names
it, and the tester carries it onto its progress row as an error-named field that
`alerts.rules.loop_recorded_error` pages. PROTECTIVE inputs (the registry here)
still halt the book.

Plants are RED on f43cee9f9 (the runner raised); twins are the healthy path.
"""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))

from test_cl482_forward_trusted_prefix import (_plant, _registry, _series,  # noqa: E402
                                               _wire)

INST = "BTC-USD.CC"
ON = "2026-11-03"


def _run(tmp_path, monkeypatch, *, cut=None, passes=None, reg_extra=None, patch=None):
    import scripts.t1_paper_run as t1r
    s = _series(300)
    cache = tmp_path / "cache"
    _plant(cache, 300, 299, symbol=INST)
    monkeypatch.setattr(t1r, "REPO", tmp_path)
    reg = _registry(tmp_path, INST, s[280][0])
    if reg_extra is not None:
        with open(reg, "a", encoding="utf-8") as fh:
            fh.write(reg_extra)
    monkeypatch.setattr(t1r, "REG", reg)
    for name, rel in (("STATE", "state.jsonl"), ("TELEMETRY", "tel.jsonl"),
                      ("PASSES", "passes.jsonl"), ("T2_STATUS", "t2.json"),
                      ("LOOP_PROGRESS", "progress.jsonl")):
        monkeypatch.setattr(t1r, name, tmp_path / rel)
    monkeypatch.setattr(t1r, "_CONSUMED_INDEX", None)
    _wire(monkeypatch, t1r, tmp_path, cache, s)
    if cut is not None:
        p = tmp_path / "data" / "prospecting" / "bucket_cut_v1.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(cut, encoding="utf-8")
    if passes is not None:
        (tmp_path / "passes.jsonl").write_text(passes, encoding="utf-8")
    for name, fn in (patch or {}).items():
        monkeypatch.setattr(t1r, name, fn)
    monkeypatch.setattr(sys, "argv", ["t1", "--fetched-on", ON])
    t1r.main()
    state = [json.loads(l) for l in (tmp_path / "state.jsonl").read_text(
        encoding="utf-8").splitlines()]
    tel = [json.loads(l) for l in (tmp_path / "tel.jsonl").read_text(
        encoding="utf-8").splitlines()]
    snap = json.loads((tmp_path / "data" / "tester" / "blocked_snapshot_t1.json"
                       ).read_text(encoding="utf-8"))
    return s, state, tel, snap


def _period(tel):
    return [r for r in tel if "period_end" in r][-1]


_CUT = json.dumps({"version": "v7", "bucket_of": {INST: "ebkt-001"}})
_PASS = json.dumps({"strategy_id": "S-PLANT", "g2_creation_score": 0.4,
                    "run_on": "2026-10-01"}) + "\n"


def _boom(*a, **k):
    raise RuntimeError("planted")


# ------------------------------------------------------------- plants (RED on f43cee9f9)

def test_plant_a_torn_bucket_cut_steps_the_legs_and_names_the_read(tmp_path, monkeypatch):
    s, state, tel, snap = _run(tmp_path, monkeypatch, cut=_CUT[: len(_CUT) // 2],
                               passes=_PASS)
    assert state[-1]["last_date"] == s[298][0]
    assert "JSONDecodeError" in snap["label_errors"]["bucket_cut"]
    bucket = [r for r in tel if r.get("shape") == "bucket_fields"][-1]
    assert bucket["bucket_id"] is None and bucket["membership_version"] == "unread"


def test_plant_a_corrupt_bg_passes_line_steps_the_legs_and_names_the_read(tmp_path, monkeypatch):
    s, state, tel, snap = _run(tmp_path, monkeypatch, cut=_CUT,
                               passes=_PASS + "this is not json\n" + _PASS)
    assert state[-1]["last_date"] == s[298][0]
    assert "UnparsableRow" in snap["label_errors"]["bg_passes"]
    f25 = _period(tel)["learning"]["f25_ledger"]
    assert f25["initialised"] is False          # no creation score read, said so


def test_plant_a_ledger_that_cannot_be_built_steps_the_legs(tmp_path, monkeypatch):
    s, state, tel, snap = _run(tmp_path, monkeypatch, cut=_CUT, passes=_PASS,
                               patch={"RunningScoreLedger": _boom})
    assert state[-1]["last_date"] == s[298][0]
    assert "planted" in snap["label_errors"]["running_score_ledger"]
    assert "planted" in _period(tel)["learning"]["f25_ledger"]["unread"]


@pytest.mark.parametrize("wire,key,field", [
    ("ledger_update", "f25_ledger:S-PLANT", "f25_ledger"),
    ("composition_for", "composition:S-PLANT", "composition"),
])
def test_plant_a_learning_wire_that_raises_leaves_its_field_absent(tmp_path, monkeypatch,
                                                                    wire, key, field):
    s, state, tel, snap = _run(tmp_path, monkeypatch, cut=_CUT, passes=_PASS,
                               patch={wire: _boom})
    assert state[-1]["last_date"] == s[298][0]
    assert "planted" in snap["label_errors"][key]
    period = _period(tel)
    assert "planted" in period["learning"][field]["unread"]
    assert period["running_score"] is not None   # the score itself is untouched


def test_plant_an_exchange_rate_wire_that_raises_leaves_the_rate_absent(tmp_path, monkeypatch):
    s, state, tel, snap = _run(tmp_path, monkeypatch, cut=_CUT, passes=_PASS,
                               patch={"rate_for": _boom})
    assert "planted" in snap["label_errors"]["exchange_rate:S-PLANT"]
    rate = _period(tel)["learning"]["exchange_rate"]
    assert rate["rate"] is None and rate["ruling"] == "unread"


# ------------------------------------------------------------- twins (healthy)

def test_twin_healthy_labels_are_read_and_nothing_is_named(tmp_path, monkeypatch):
    s, state, tel, snap = _run(tmp_path, monkeypatch, cut=_CUT, passes=_PASS)
    assert state[-1]["last_date"] == s[298][0]
    assert snap["label_errors"] == {}
    bucket = [r for r in tel if r.get("shape") == "bucket_fields"][-1]
    assert bucket["bucket_id"] == "ebkt-001" and bucket["membership_version"] == "v7"
    f25 = _period(tel)["learning"]["f25_ledger"]
    assert f25["initialised"] is True


def test_twin_an_absent_cut_is_not_an_error(tmp_path, monkeypatch):
    _, _, tel, snap = _run(tmp_path, monkeypatch, passes=_PASS)
    assert "bucket_cut" not in snap["label_errors"]
    assert [r for r in tel if r.get("shape") == "bucket_fields"][-1][
        "membership_version"] == "none"


def test_twin_a_torn_protective_input_still_halts_the_book(tmp_path, monkeypatch):
    """The T0 pins hold a drifted leg: a protective input, fail-closed, never a
    label read (the row's control: torn t0_frozen.jsonl -> 0 of 43 stepped)."""
    pins = tmp_path / "data" / "tester" / "t0_frozen.jsonl"
    pins.parent.mkdir(parents=True, exist_ok=True)
    pins.write_text("this is not json\n", encoding="utf-8")
    with pytest.raises(ValueError):
        _run(tmp_path, monkeypatch, cut=_CUT, passes=_PASS)
    assert not (tmp_path / "state.jsonl").exists()


# ------------------------------------------------------------- the tester carries it, and it pages

def test_the_tester_carries_todays_label_errors_under_an_error_named_field(tmp_path):
    import scripts.loop_tester as lt
    from adaptive_apex.health.loop_error import error_fields
    p = tmp_path / "snap.json"
    p.write_text(json.dumps({"as_of": ON, "label_errors": {"bucket_cut": "JSONDecodeError: x"}}),
                 encoding="utf-8")
    got = lt.t1_label_errors(ON, p)
    assert got == {"bucket_cut": "JSONDecodeError: x"}
    assert error_fields({"cycle_on": ON, "t1_rc": 0, "t1_label_errors": got}) == (
        "t1_label_errors",)


def test_twin_the_tester_ignores_another_days_snapshot_and_a_clean_one(tmp_path):
    import scripts.loop_tester as lt
    p = tmp_path / "snap.json"
    p.write_text(json.dumps({"as_of": "2026-11-02", "label_errors": {"bucket_cut": "x"}}),
                 encoding="utf-8")
    assert lt.t1_label_errors(ON, p) == {}
    p.write_text(json.dumps({"as_of": ON, "label_errors": {}}), encoding="utf-8")
    assert lt.t1_label_errors(ON, p) == {}
    assert lt.t1_label_errors(ON, tmp_path / "absent.json") == {}


def test_the_tester_records_an_unreadable_snapshot_rather_than_raising(tmp_path):
    import scripts.loop_tester as lt
    p = tmp_path / "snap.json"
    p.write_text('{"as_of": "2026-11', encoding="utf-8")
    assert "unreadable" in lt.t1_label_errors(ON, p)["t1_snapshot"]
