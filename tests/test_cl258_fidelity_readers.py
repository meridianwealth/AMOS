"""CL-258 — T2's cost-fidelity reading has readers: the digest, the nightly
receipt's grade, and the alert rule; only a VENUE reading proving the
registry wrong may page (R-CL258-1, provisional). Every reading here is
planted through the shipped `fidelity_block`, never read from the estate.
research/R-CL258-fidelity-readers.md carries the evidence."""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.alerts import rules
from adaptive_apex.testing import containment as ct

REPO = Path(__file__).resolve().parents[1]


def _block(source, mean, *, d_fill=10.0, flat=0.0, n=60):
    xs = [mean + (0.3 if i % 2 else -0.3) for i in range(n)]
    return ct.fidelity_block(xs, d_fill=d_fill, flat_per_fill_bps=flat, sample_source=source)


def _row(paper=None, venue=None, state="HOLDING_AT_T1"):
    r = {"state": state, "why": "planted", "pool": {"own": {}}, "cost": {}}
    if paper is not None:
        r["pool"]["own"]["fidelity"] = paper
    if venue is not None:
        r["cost"]["fidelity_venue"] = venue
    return r


def _alerts(monkeypatch, status):
    monkeypatch.setattr(rules, "_read_json", lambda p: {"as_of": "x", "status": status})
    return rules.cost_fidelity("root")


def test_planted_readings_are_the_states_the_tests_assume():
    assert _block("venue", 30.0)["all_in"]["state"] == ct.UNDERSTATED
    assert _block("venue", 3.0)["all_in"]["state"] == ct.OVERSTATED
    assert _block("venue", 10.0)["all_in"]["state"] == ct.CONSISTENT


def test_a_decisive_venue_reading_pages_once_per_strategy_and_level(monkeypatch):
    status = {"S-1": _row(venue=_block("venue", 30.0)),
              "S-2": _row(venue=_block("venue", 30.0))}
    cands, diags = _alerts(monkeypatch, status)
    assert not diags
    keys = sorted(c.key for c in cands)
    assert keys == ["fidelity:S-1:all_in:UNDERSTATED", "fidelity:S-1:uncertain:UNDERSTATED",
                    "fidelity:S-2:all_in:UNDERSTATED", "fidelity:S-2:uncertain:UNDERSTATED"]
    assert all(c.tier == rules.P1 and c.component_no == 45 for c in cands)


def test_a_decisive_paper_reading_never_pages(monkeypatch):
    status = {"S-1": _row(paper=_block("paper", 30.0)),
              "S-2": _row(paper=_block("paper", 3.0))}
    cands, _ = _alerts(monkeypatch, status)
    assert cands == []
    dig = ct.fidelity_digest(status)
    assert len(dig["decisive"]["paper"]) == 4
    assert "model vs model" in dig["line"] and "G10" in dig["line"]
    assert ct.fidelity_outcome(dig) == "GREEN"


def test_non_decisive_venue_readings_are_quiet(monkeypatch):
    status = {"S-1": _row(venue=_block("venue", 10.0)),
              "S-2": _row(venue=ct.venue_fidelity_absent("no venue fill (planted)"))}
    cands, _ = _alerts(monkeypatch, status)
    assert cands == []
    assert ct.fidelity_outcome(ct.fidelity_digest(status)) == "GREEN"


def test_an_undeclared_source_never_pages(monkeypatch):
    blk = _block(None, 30.0)
    assert blk["sample_source"] == "undeclared"
    cands, _ = _alerts(monkeypatch, {"S-1": _row(venue=blk)})
    assert cands == []
    assert ct.fidelity_digest({"S-1": _row(venue=blk)})["decisive"]["undeclared"]


def test_the_source_is_read_from_the_block_not_its_place(monkeypatch):
    # a venue block in the pool slot still pages; a paper block in the cost slot never does
    cands, _ = _alerts(monkeypatch, {"S-1": _row(paper=_block("venue", 30.0)),
                                     "S-2": _row(venue=_block("paper", 30.0))})
    assert {c.source_id for c in cands} == {"S-1"}


def test_the_outcome_ambers_only_on_venue_and_skips_an_empty_record():
    assert ct.fidelity_outcome(ct.fidelity_digest(
        {"S-1": _row(venue=_block("venue", 3.0))})) == "AMBER"
    empty = {"S-1": {"state": "REFUSED", "why": "cost dial ABSENT"}}
    assert ct.fidelity_outcome(ct.fidelity_digest(empty)) == "SKIPPED"
    assert ct.fidelity_outcome(ct.fidelity_digest({})) == "SKIPPED"


def test_rows_without_a_reading_are_counted_with_their_reason():
    status = {"S-1": {"state": "REFUSED", "why": "cost dial ABSENT: planted"},
              "S-2": _row(paper=_block("paper", 10.0))}
    dig = ct.fidelity_digest(status)
    assert dig["without"] == [("S-1", "cost dial ABSENT: planted")]
    assert "1 row(s) without a reading" in dig["line"]


def test_the_declared_venue_absence_has_the_block_shape():
    b = ct.venue_fidelity_absent("why it is absent")
    assert b["decides"] is False and b["sample_source"] == "venue"
    for level in ("all_in", "uncertain"):
        assert b[level]["state"] == ct.UNMEASURED and b[level]["n"] == 0
        assert b[level]["reason"] == "why it is absent"


def test_an_unreadable_status_is_a_diagnostic_never_silence(monkeypatch):
    monkeypatch.setattr(rules, "_read_json", lambda p: None)
    cands, diags = rules.cost_fidelity("root")
    assert cands == [] and diags and "T2 status absent" in diags[0]


def test_the_rule_is_wired_into_evaluate():
    src = (REPO / "adaptive_apex" / "alerts" / "rules.py").read_text(encoding="utf-8")
    body = src.split("def evaluate(", 1)[1].split("\ndef ", 1)[0]
    assert "cost_fidelity(root)" in body


def test_the_nightly_carries_the_line_and_the_receipt():
    src = (REPO / "adaptive_apex" / "health" / "full_assurance.py").read_text(encoding="utf-8")
    assert 'question_id="cost.fidelity"' in src
    assert "COST FIDELITY (T2 (c) record):" in src
    assert "fidelity_outcome(dig)" in src


def test_every_priced_t2_row_declares_its_venue_reading_and_names_cl276():
    # CL-276 (2026-10-15) replaced the declared absence with the reading itself:
    # every priced row carries `fidelity_venue`, read from the live costs or
    # absent with the count of live rows that carry none (tests/test_cl276_...)
    src = (REPO / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")
    assert '"fidelity_venue": _venue_fidelity(' in src
    assert "CL-276" in src.split('"fidelity_venue": _venue_fidelity(', 1)[0][-600:]
