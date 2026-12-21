"""F67 / CL-1131, CL-1132, CL-1133, CL-1295 (R-CL1131-1, PROVISIONAL): rule forms behind a ruled
convention version, the dated pin that keeps every admitted leg on the version it was judged on,
and the mechanism check written from each family's stated hypothesis.

Research note: research/R-CL1131-library-rule-fidelity.md (sections 3.6, 3a, 3b, 5). Plants are
RED on the base ba8c79d2; twins hold there and here.
"""
from __future__ import annotations

import json

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import rule_mechanism as rm
from adaptive_apex.testing import averaged_position as ap

#: The five live tester legs of the three families, read from data/tester/registry.jsonl on
#: 2026-12-21 (every one BASIS_DERIVED: no judged params stored), carried as literals so this
#: test checks CODE, not live state.
LIVE_LEGS = (
    {"strategy_id": "S-BG-0238", "family": "breakout", "instrument": "AMD.US", "interval": "1d",
     "verified_on": "2026-08-30"},
    {"strategy_id": "S-BG-7903", "family": "stoch_rsi", "instrument": "MXNZAR.FOREX", "interval": "1d",
     "verified_on": "2026-09-11"},
    {"strategy_id": "S-BG-10385", "family": "breakout", "instrument": "009150.KO", "interval": "1d",
     "verified_on": "2026-09-18"},
    {"strategy_id": "S-BG-10924", "family": "macd", "instrument": "ATEYY.US", "interval": "1d",
     "verified_on": "2026-09-18"},
    {"strategy_id": "S-BG-14325", "family": "stoch_rsi", "instrument": "MCK.US", "interval": "1d",
     "verified_on": "2026-09-23"},
)
EFFECTIVE = "2026-12-22"


def _v2(family, key, form):
    grid, cand = rs.GRIDS[family]
    return {"version": 2, "candidate": {**cand, key: form},
            "grid": [{**g, key: form} for g in grid], "ruling": "ADD-99999", "effective": EFFECTIVE}


#: A planted ruled version for each changed family: what R-CL1131-1's ruling would write.
PLANTED = {"stoch_rsi": [_v2("stoch_rsi", "entry", "cross_up")],
           "breakout": [_v2("breakout", "tie", "strict")]}


def _path(fn, s, p):
    return rm.run_rule(fn, s, p, rs.WARMUP)


# ── the forms ────────────────────────────────────────────────────────────────

def test_plant_the_cross_up_form_enters_only_on_a_cross_up():
    p = {**rs.GRIDS["stoch_rsi"][1], "entry": "cross_up"}
    for seed in (20261221, 20261224):
        s = rm.walk(seed, 800)
        bad, n = rm.prop_stoch_rsi(s, _path(rs.SINGLE["stoch_rsi"], s, p), p, rs.WARMUP)
        assert n >= rm.VACUITY_FLOOR and bad == 0, (seed, bad, n)


def test_plant_the_strict_form_refuses_a_tie_and_the_legacy_form_takes_it():
    s = [(f"d{i}", v) for i, v in enumerate([1.0, 2.0, 3.0, 4.0, 5.0, 5.0])]
    p = {"N": 5, "M": 3}
    assert rs.r_breakout(s, 5, p, 0) == 1                       # legacy: the tie enters
    assert rs.r_breakout(s, 5, {**p, "tie": "enter"}, 0) == 1
    assert rs.r_breakout(s, 5, {**p, "tie": "strict"}, 0) == 0  # the stated rule: it does not


@pytest.mark.parametrize("family,bad", [("stoch_rsi", {"entry": "crossup"}),
                                        ("breakout", {"tie": "strickt"})])
def test_plant_an_unknown_form_is_refused_never_read_as_legacy(family, bad):
    s = rm.walk(20261221, 400)
    with pytest.raises(ValueError):
        _path(rs.SINGLE[family], s, {**rs.GRIDS[family][1], **bad})


@pytest.mark.parametrize("family,key,legacy", [("stoch_rsi", "entry", "level"),
                                               ("breakout", "tie", "enter")])
def test_twin_no_key_is_the_legacy_form_bar_for_bar(family, key, legacy):
    cand = rs.GRIDS[family][1]
    for seed in (20261221, 20261230):
        s = rm.walk(seed, 900)
        assert _path(rs.SINGLE[family], s, cand) == _path(rs.SINGLE[family], s, {**cand, key: legacy})


def test_twin_the_book_carries_no_form_key():
    """The candidate and grid are version 1, the book: unchanged. A form reaches a spawn only by a
    ruled entry in config/family_conventions.yaml (addendum 1075 (iv); research note 3b)."""
    assert "entry" not in rs.GRIDS["stoch_rsi"][1] and "tie" not in rs.GRIDS["breakout"][1]
    assert not any("entry" in g for g in rs.GRIDS["stoch_rsi"][0])
    assert not any("tie" in g for g in rs.GRIDS["breakout"][0])


# ── the dated pin ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("leg", [r for r in LIVE_LEGS if r["family"] in PLANTED],
                         ids=lambda r: r["strategy_id"])
def test_plant_a_ruled_version_does_not_move_a_leg_admitted_before_it(leg):
    """Before the pin, forward_params read the NEWEST version: a ruled form would have switched
    every one of these five live legs on its next bar (research note 1a)."""
    before = ap.forward_params(dict(leg), versions={})
    after = ap.forward_params(dict(leg), versions=PLANTED)
    assert after == before
    assert "entry" not in after and "tie" not in after


def test_twin_a_row_admitted_on_or_after_the_effective_day_reads_the_ruled_form():
    row = {"strategy_id": "S-PLANT-2", "family": "stoch_rsi", "instrument": "MCK.US",
           "interval": "1d", "verified_on": EFFECTIVE}
    assert ap.forward_params(row, versions=PLANTED)["entry"] == "cross_up"


def test_twin_an_intake_question_reads_the_newest_version():
    q = {"family": "breakout", "instrument": "AMD.US", "interval": "1d"}
    assert ap.forward_params(q, versions=PLANTED)["tie"] == "strict"


def test_twin_an_undated_admitted_row_reads_the_newest_version_as_before():
    """CL-663's own plant pins this (tests/test_cl663_params_provenance.py); the gate's
    pre-registered refusal (I5) is not built, research note 3b."""
    row = {"strategy_id": "S-PLANT-3", "family": "stoch_rsi", "instrument": "MCK.US", "interval": "1d"}
    assert ap.forward_params(row, versions=PLANTED)["entry"] == "cross_up"


def test_twin_an_undated_row_of_a_book_only_family_reads_the_book_as_before():
    """Also the macd leg's case: macd is not versioned by this build, so nothing it reads moves."""
    row = {"strategy_id": "S-PLANT-4", "family": "macd", "instrument": "ATEYY.US", "interval": "1d"}
    assert ap.forward_params(row, versions=PLANTED) == rs.GRIDS["macd"][1]


def test_plant_the_pin_reads_the_judged_date_first():
    row = {"strategy_id": "S-PLANT-5", "family": "stoch_rsi", "instrument": "MCK.US", "interval": "1d",
           ap.JUDGED_ON_KEY: "2026-12-01", "verified_on": EFFECTIVE, "run_on": EFFECTIVE}
    assert ap.admitted_on(row) == "2026-12-01"
    assert "entry" not in ap.forward_params(row, versions=PLANTED)


# ── the mechanism check ──────────────────────────────────────────────────────

def _reset():
    rs._ema.__defaults__[0].clear()


@pytest.mark.parametrize("family", sorted(rm.PROPERTIES))
def test_plant_each_property_catches_its_planted_mutant(family):
    prop = rm.PROPERTIES[family]
    params = {**rs.GRIDS[family][1]}
    r = rm.check_seed(prop, rs.SINGLE, params, 20261221, warmup=rs.WARMUP, reset=_reset)
    assert any(r[c]["plant_violations"] > 0 for c in prop.copies), r
    assert r["status"] != rm.VACUOUS


@pytest.mark.parametrize("family,form", [("stoch_rsi", {"entry": "cross_up"}),
                                         ("breakout", {"tie": "strict"}),
                                         ("rsi_reversion", {}), ("ma_cross", {}), ("ma_crossover", {})])
def test_plant_the_stated_form_passes_its_property(family, form):
    params = {**rs.GRIDS[family][1], **form}
    row = rm.check_family(family, rs.SINGLE, params, warmup=rs.WARMUP, seeds=(20261221, 20261222),
                          reset=_reset)
    assert row["status"] == rm.PASS, row["counts"]


@pytest.mark.parametrize("family", ["stoch_rsi", "breakout"])
def test_plant_the_book_form_of_a_drifted_rule_is_recorded_as_fail(family):
    """The drift stays visible until it is ruled: the check runs what runs."""
    row = rm.check_family(family, rs.SINGLE, rs.GRIDS[family][1], warmup=rs.WARMUP,
                          seeds=(20261221,), reset=_reset)
    assert row["status"] == rm.FAIL


@pytest.mark.parametrize("family", ["macd", "bollinger_squeeze"])
def test_twin_a_family_not_covered_says_why(family):
    row = rm.check_family(family, rs.SINGLE, rs.GRIDS[family][1], warmup=rs.WARMUP)
    assert row["status"] == rm.NOT_COVERED_STATUS and row["why"]


def test_twin_the_runner_records_one_row_per_family_with_its_date(tmp_path):
    from scripts import run_rule_mechanism as runner
    out = tmp_path / "rule_mechanism.jsonl"
    assert runner.main(["--run-on", "2026-12-21", "--seed", "20261221", "--bars", "700",
                        "--family", "stoch_rsi", "--family", "macd", "--out", str(out)]) == 0
    rows = [json.loads(ln) for ln in out.read_text(encoding="utf-8").splitlines()]
    assert [r["family"] for r in rows] == ["stoch_rsi", "macd"]
    assert all(r["run_on"] == "2026-12-21" and r["convention_version"] == 1 for r in rows)
    assert rows[0]["status"] == rm.FAIL and rows[1]["status"] == rm.NOT_COVERED_STATUS


def test_plant_a_short_series_reads_unexercised_never_vacuous():
    """Break test F67#1 (vary the world size): at 400 bars a breakout seed read VACUOUS for want
    of entries; too little to judge is UNEXERCISED."""
    from dataclasses import replace
    prop = rm.PROPERTIES["breakout"]
    r = rm.check_seed(prop, rs.SINGLE, {**rs.GRIDS["breakout"][1], "tie": "strict"}, 20261221,
                      warmup=rs.WARMUP, bars=400, reset=_reset)
    assert r["status"] in (rm.UNEXERCISED, rm.PASS), r
    silent = replace(rm.PROPERTIES["rsi_reversion"], plant=lambda single: single["rsi_reversion"])
    r = rm.check_seed(silent, rs.SINGLE, rs.GRIDS["rsi_reversion"][1], 20261221,
                      warmup=rs.WARMUP, bars=260, reset=_reset)
    assert r["status"] == rm.UNEXERCISED, r


def test_twin_a_property_that_passes_its_own_plant_reads_vacuous():
    from dataclasses import replace
    silent = replace(rm.PROPERTIES["rsi_reversion"], plant=lambda single: single["rsi_reversion"])
    r = rm.check_seed(silent, rs.SINGLE, rs.GRIDS["rsi_reversion"][1], 20261221,
                      warmup=rs.WARMUP, reset=_reset)
    assert r["status"] == rm.VACUOUS, r
