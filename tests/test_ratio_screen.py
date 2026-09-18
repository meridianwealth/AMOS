"""The ratio screens computed in-house (item 8 legs 2-3, addendum 307).

Pins: the three ratios compute from a REAL vendor snapshot (AMD.US,
fetched 2026-09-18, trimmed) with numerator, denominator, threshold and
headroom on every line; an absent input is UNMEASURED never a pass; the
methodology is named and provisional on every report and an unknown one is
refused; the averaged market cap states its own basis; GICS exclusion
applies the screen's list and treats an absent code as UNMEASURED; the
report gates nothing.
"""

from __future__ import annotations

import json
import pathlib

import pytest

from adaptive_apex.compliance.ratio_screen import (
    DEFAULT_METHODOLOGY,
    METHODOLOGIES,
    RatioMisuse,
    averaged_market_cap,
    gic_exclusion,
    month_end_closes,
    ratio_report,
)

FIX = json.loads((pathlib.Path(__file__).parent / "fixtures" /
                  "fundamentals_AMD_US_trimmed.json").read_text(encoding="utf-8"))


def test_the_three_ratios_compute_from_a_real_snapshot_with_headroom():
    r = ratio_report("AMD.US", FIX)
    assert r.methodology == DEFAULT_METHODOLOGY and r.provisional is True
    assert r.as_of_balance_sheet == "2026-06-30"
    by = {l.name: l for l in r.lines}
    debt = by["debt_to_mcap"]
    assert debt.numerator == pytest.approx(4.276e9)
    assert debt.denominator == pytest.approx(889845841920)   # current mcap: no closes given
    assert debt.value_pct == pytest.approx(100 * 4.276e9 / 889845841920)
    assert debt.threshold_pct == 33.0 and debt.within is True
    assert debt.headroom_pct == pytest.approx(33.0 - debt.value_pct)
    assert by["cash_interest_to_mcap"].numerator == pytest.approx(13.111e9)
    assert by["receivables_to_mcap"].threshold_pct == 49.0
    assert r.all_within is True
    assert "INTERIM" in r.mcap_basis                       # honest about the stand-in
    assert "not_applicable" in r.impure_income
    assert any("gates NOTHING" in n for n in r.notes)


def test_absent_input_is_unmeasured_never_a_pass():
    f = json.loads(json.dumps(FIX))
    q = f["Financials"]["Balance_Sheet"]["quarterly"]
    last = sorted(q)[-1]
    for k in ("shortLongTermDebtTotal", "shortTermDebt", "longTermDebt"):
        q[last][k] = None
    r = ratio_report("AMD.US", f)
    debt = {l.name: l for l in r.lines}["debt_to_mcap"]
    assert debt.within is None and "UNMEASURED" in debt.basis
    assert r.all_within is None


def test_methodologies_are_named_sourced_and_an_unknown_one_is_refused():
    for k, m in METHODOLOGIES.items():
        assert m["label"] and "cited from knowledge" in m["basis"], k
    a = ratio_report("AMD.US", FIX, methodology="aaoifi_21")
    assert {l.name: l for l in a.lines}["debt_to_mcap"].threshold_pct == 30.0
    assert {l.name: l for l in a.lines}["receivables_to_mcap"].threshold_pct is None
    with pytest.raises(RatioMisuse, match="unknown methodology"):
        ratio_report("AMD.US", FIX, methodology="made_up")


def test_averaged_market_cap_states_its_basis_and_its_approximation():
    closes = [(f"2024-{m:02d}-28", 100.0) for m in range(1, 13)] + \
             [(f"2025-{m:02d}-28", 200.0) for m in range(1, 13)] + \
             [(f"2026-{m:02d}-28", 300.0) for m in range(1, 13)]
    v, basis = averaged_market_cap(closes, 10.0, 36, current_mcap=1.0)
    assert v == pytest.approx(200.0 * 10.0) and "36 month-ends" in basis
    assert "buybacks" in basis                              # the approximation, stated
    v2, b2 = averaged_market_cap(closes[-6:], 10.0, 36, current_mcap=1.0)
    assert "6 of 36" in b2 and v2 == pytest.approx(3000.0)
    v3, b3 = averaged_market_cap([], None, 36, current_mcap=42.0)
    assert v3 == 42.0 and "INTERIM" in b3
    v4, b4 = averaged_market_cap([], None, None, current_mcap=42.0)
    assert v4 == 42.0 and "current" in b4
    assert month_end_closes([("2026-01-02", 1.0), ("2026-01-30", 2.0),
                             ("2026-02-03", 3.0)]) == [("2026-01-30", 2.0),
                                                        ("2026-02-03", 3.0)]


def test_gic_exclusion_applies_the_list_and_absent_code_is_unmeasured():
    assert gic_exclusion(FIX["General"])["excluded"] is False
    bank = gic_exclusion({"GicSector": "Financials", "GicIndustry": "Banks",
                          "GicSubIndustry": "Diversified Banks"})
    assert bank["excluded"] is True and bank["category"] == "conventional banking"
    assert gic_exclusion({"GicIndustry": "Tobacco"})["category"] == "tobacco"
    none = gic_exclusion({})
    assert none["excluded"] is None and "fail-closed" in none["basis"]


def test_the_report_dict_carries_every_line_and_the_provisional_flag():
    d = ratio_report("AMD.US", FIX).as_dict()
    assert d["provisional"] is True and len(d["lines"]) == 3
    assert {l["name"] for l in d["lines"]} == {
        "debt_to_mcap", "cash_interest_to_mcap", "receivables_to_mcap"}
    assert "DR02" in " ".join(d["notes"])



def test_a_currency_mismatch_makes_every_ratio_unmeasured_never_converted():
    """The ADR trap the first live run fell into: a JPY balance sheet over a
    USD market cap printed -19,425 pp headroom for TM.US."""
    f = json.loads(json.dumps(FIX))
    f["Financials"]["Balance_Sheet"]["currency_symbol"] = "JPY"
    f["General"]["CurrencyCode"] = "USD"
    r = ratio_report("TM.US", f)
    assert all(l.within is None for l in r.lines if l.threshold_pct is not None)
    assert r.all_within is None and "CURRENCY MISMATCH" in r.mcap_basis
    assert any("currency mismatch" in n for n in r.notes)
