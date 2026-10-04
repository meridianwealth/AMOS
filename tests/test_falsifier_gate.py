"""I38d HC-UNVERIFIED-FIGURES — a published figure with no falsifier renders
the mark; a tested one keeps every digit. Two-way per R-24 (a): the planted
no-falsifier block is marked (and the nightly reads AMBER); the tested twin
is untouched (and the nightly reads GREEN) on the same path.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import unverified_figures as uf  # noqa: E402
from adaptive_apex.reporting import falsifier_gate as fg  # noqa: E402
from adaptive_apex.reporting.metric_gate import DERIVED, MARK as RA1_MARK  # noqa: E402

BLOCK = {"net": "+12.0% since inception (3.1%/yr, 900 bars)", "cagr": "3.10%", "pf": "1.40",
         "retdd": "0.90", "maxdd": "12.0%", "trades": 41, "win": "55.0%", "stab": "0.800",
         "cc": "0.100 vs underlying", "fit": 0.7}


def _ev(n, status="UNSIZED_BELOW_FLOOR"):
    return {"n_informative": n, "status": status, "n": 800}


def test_tested_and_thin_keep_every_digit_thin_states_its_count():
    out, state = fg.gate(BLOCK, _ev(40, "SIZED"))
    assert state == "TESTED" and out == BLOCK
    out, state = fg.gate(BLOCK, _ev(17))
    assert state == "THIN"
    assert all(out[k] == BLOCK[k] for k in DERIVED) and out["trades"] == 41
    assert out["net"].startswith(BLOCK["net"]) and "17 of the ruled 30" in out["net"]


def test_unverified_unfalsifiable_and_uncounted_are_marked_with_their_reason():
    out, state = fg.gate(BLOCK, _ev(0, "NO_EVIDENCE"))
    assert state == "UNVERIFIED" and all(out[k] == fg.MARK_UNVERIFIED for k in DERIVED)
    assert "UNVERIFIED: 0 informative" in out["net"] and out["trades"] == 41   # contract gap, stated
    out, state = fg.gate(BLOCK, None)
    assert state == "UNFALSIFIABLE" and all(out[k] == fg.MARK_UNFALSIFIABLE for k in DERIVED)
    out, state = fg.gate(BLOCK, None, t2_row={"state": "REFUSED", "why": "cost dial ABSENT: no schedule"})
    assert state == "UNCOUNTED" and all(out[k] == fg.MARK_UNCOUNTED for k in DERIVED)
    assert "cost dial ABSENT" in out["net"]


def test_the_series_gate_is_senior_to_this_one():
    marked = dict(BLOCK, **{k: RA1_MARK for k in DERIVED})
    out, state = fg.gate(marked, None)
    assert state == "UNFALSIFIABLE" and all(out[k] == RA1_MARK for k in DERIVED)


def test_a_block_without_a_count_is_unfalsifiable_not_tested():
    assert fg.classify({"status": "SIZED"})[0] == "UNFALSIFIABLE"
    assert fg.classify({"n_informative": "many"})[0] == "UNFALSIFIABLE"


def _stores(tmp_path, t2_rows, sids=("A", "B")):
    (tmp_path / "data" / "tester").mkdir(parents=True)
    (tmp_path / "data" / "tester" / "strategy_metrics.json").write_text(json.dumps(
        {"measured_on": "2026-10-04", "basis": "t", "metrics": {s: dict(BLOCK) for s in sids}}),
        encoding="utf-8")
    if t2_rows is not None:
        (tmp_path / "data" / "tester" / "t2_status.json").write_text(json.dumps(
            {"as_of": "2026-10-04", "status": t2_rows}), encoding="utf-8")
    return str(tmp_path)


def test_nightly_two_way_a_block_with_no_t2_row_is_amber_a_tested_twin_green(tmp_path):
    root = _stores(tmp_path / "fault", {"A": {"budget": {"evidence": _ev(40, "SIZED")}}})
    r = uf.unverified_receipt("2026-10-04", root)
    assert r.outcome == "AMBER" and "B" in r.detail and "NO falsifier" in r.detail
    assert "UNFALSIFIABLE 1" in r.detail and "TESTED 1" in r.detail
    root = _stores(tmp_path / "twin", {"A": {"budget": {"evidence": _ev(40, "SIZED")}},
                                       "B": {"budget": {"evidence": _ev(31, "SIZED")}}})
    r = uf.unverified_receipt("2026-10-04", root)
    assert r.outcome == "GREEN" and "TESTED 2" in r.detail
    assert uf.report_line(root, run_on="2026-10-04").startswith("UNVERIFIED FIGURES (I38d): UNFALSIFIABLE 0")


def test_nightly_counts_uncounted_and_unverified_without_alarming(tmp_path):
    root = _stores(tmp_path, {"A": {"state": "REFUSED", "why": "cost dial ABSENT"},
                              "B": {"budget": {"evidence": _ev(0, "NO_EVIDENCE")}}})
    r = uf.unverified_receipt("2026-10-04", root)
    assert r.outcome == "GREEN" and "UNCOUNTED 1" in r.detail and "UNVERIFIED 1" in r.detail
    assert "T2 refused before counting): A" in r.detail


def test_nightly_unmeasured_without_the_metrics_store(tmp_path):
    r = uf.unverified_receipt("2026-10-04", str(tmp_path))
    assert r.outcome == "SKIPPED" and "UNMEASURED" in r.detail
    root = _stores(tmp_path, None)          # metrics but no T2 store at all
    r = uf.unverified_receipt("2026-10-04", root)
    assert r.outcome == "AMBER" and "is absent, so none has one" in r.detail
