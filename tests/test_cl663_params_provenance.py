"""CL-663 (F125-FORWARD-AUX-REPLAY#2, 2026-11-12): a strategy admitted to forward
paper carries the params it was JUDGED with, and the inputs it consumed are
recorded — R-CL486-1 and R-CL486-2 as RULED by Hussain (note under ledger
addendum 1146, to research/R-PAPER-PARAMS-PROVENANCE.md's recommendation).

Each plant is a row of that note's §5 break-test table, which was reasoned and
not run; these run it. A plant names the pre-fold behaviour it fails on; its
twin is the same path, healthy."""

from __future__ import annotations

import ast
import json
import pathlib

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research.family_scope import RuleInput
from adaptive_apex.research.trial_registry import Trial, TrialType, register
from adaptive_apex.testing import averaged_position as ap
from adaptive_apex.testing import consumed_inputs as ci
from adaptive_apex.testing import intake
from adaptive_apex.testing import t0_parity as t0

REPO = pathlib.Path(__file__).resolve().parents[1]
FAMILY = "breakout"                       # an unscoped point family in the book
SID = "S-T-663"


def _book_candidate():
    return dict(rs.GRIDS[FAMILY][1])


def _v2(effective="2026-11-01"):
    grid = [dict(g) for g in rs.GRIDS[FAMILY][0]]
    cand = dict(grid[-1]) if grid[-1] != _book_candidate() else dict(grid[0])
    return {FAMILY: [{"version": 2, "candidate": cand, "grid": grid,
                      "ruling": "ADD-0", "effective": effective}]}, cand


# ------------------------------------------------------------ the forward read
def test_plant_stored_judged_params_are_what_the_forward_runs():
    """PLANT. Pre-fold, `forward_params` re-derived a point row's params from
    the grid and never read what the judge ran."""
    judged = {**_book_candidate(), "N": 999}
    row = {"strategy_id": SID, "family": FAMILY, "instrument": "AMD.US",
           ap.JUDGED_PARAMS_KEY: judged}
    assert ap.forward_params(row) == judged
    assert ap.params_basis(row) == ap.BASIS_STORED


def test_twin_a_row_admitted_before_the_store_runs_the_named_fallback():
    row = {"strategy_id": SID, "family": FAMILY, "instrument": "AMD.US"}
    assert ap.forward_params(row, versions={}) == _book_candidate()
    assert ap.params_basis(row) == ap.BASIS_DERIVED
    bh = {"strategy_id": "B", "family": "buy_and_hold", "instrument": "X"}
    assert ap.forward_params(bh) == {} and ap.params_basis(bh) == ap.BASIS_NONE


def test_plant_the_fallback_reads_the_ruled_convention_version():
    """PLANT. Pre-fold, the fallback read `GRIDS[family][1]` — version 1 —
    whatever version was ruled."""
    versions, cand = _v2()
    row = {"strategy_id": SID, "family": FAMILY, "instrument": "AMD.US"}
    assert ap.derived_params(row, versions=versions) == cand
    assert ap.forward_params(row, versions=versions) == cand


def test_twin_a_version_effective_after_the_judgement_is_not_read():
    versions, _ = _v2(effective="2026-11-01")
    row = {"strategy_id": SID, "family": FAMILY, "instrument": "AMD.US"}
    assert ap.derived_params(row, versions=versions, on="2026-10-15") == _book_candidate()


# ------------------------------------------------------------------ the hold
def test_plant_a_drift_from_the_t0_pin_holds_the_leg():
    """PLANT. Pre-fold, T0 refused the drift as a ParityDefect and T1 kept
    stepping (research note F9)."""
    row = {"strategy_id": SID, "family": FAMILY, "instrument": "AMD.US",
           "spec_hash": "h"}
    frozen = {"strategy_id": SID, "params": {**_book_candidate(), "N": 1},
              "spec_hash": "h"}
    why = ap.params_hold(row, frozen=frozen, versions={})
    assert why and "T0 pin" in why


def test_twin_params_equal_to_the_pin_are_not_held():
    row = {"strategy_id": SID, "family": FAMILY, "instrument": "AMD.US",
           "spec_hash": "h"}
    frozen = {"strategy_id": SID, "params": _book_candidate(), "spec_hash": "h"}
    assert ap.params_hold(row, frozen=frozen, versions={}) is None
    assert ap.params_hold(row, frozen=None, versions={}) is None


def test_a_spec_hash_drift_from_the_pin_holds_the_leg():
    row = {"strategy_id": SID, "family": FAMILY, "instrument": "AMD.US",
           "spec_hash": "new"}
    frozen = {"strategy_id": SID, "params": _book_candidate(), "spec_hash": "old"}
    assert "spec hash" in ap.params_hold(row, frozen=frozen, versions={})


def test_plant_a_scope_or_convention_edit_after_admission_holds_a_stored_row():
    """PLANT, the §5 table's first row under (b): stored params alone would make
    a later edit invisible. The stored row holds, named, when today's
    derivation as of its judged date no longer agrees."""
    versions, _ = _v2(effective="2026-10-01")
    row = {"strategy_id": SID, "family": FAMILY, "instrument": "AMD.US",
           ap.JUDGED_PARAMS_KEY: _book_candidate(), ap.JUDGED_ON_KEY: "2026-10-20"}
    why = ap.params_hold(row, versions=versions)
    assert why and "derivation moved" in why


def test_twin_a_stored_row_whose_derivation_agrees_is_not_held():
    versions, _ = _v2(effective="2026-11-01")
    row = {"strategy_id": SID, "family": FAMILY, "instrument": "AMD.US",
           ap.JUDGED_PARAMS_KEY: _book_candidate(), ap.JUDGED_ON_KEY: "2026-10-20"}
    assert ap.params_hold(row, versions=versions) is None


# ------------------------------------------------------------------ admission
def _pool(tmp_path):
    p = tmp_path / "pool.jsonl"
    register(p, Trial(
        trial_id=SID, date="2026-11-01", trial_type=TrialType.EPISODE,
        strategy_id=SID, family=FAMILY, instrument_bar_size="AMD.US 1d",
        basis="spawned from shape breakout; convention cutoff 2026-08-25"))
    return p


def _ledger(tmp_path, judged_object):
    p = tmp_path / "bg_passes.jsonl"
    row = {"strategy_id": SID, "family": FAMILY, "instrument": "AMD.US",
           "final_pass": True, "batch_id": f"BG-{SID}", "run_on": "2026-11-01"}
    if judged_object is not None:
        row["judged_object"] = judged_object
    p.write_text(json.dumps(row) + "\n", encoding="utf-8")
    return p


FEED = {"strategy_id": SID, "family": FAMILY, "instrument": "AMD.US",
        "final_pass": True, "batch_id": f"BG-{SID}"}


def test_plant_a_candidate_judged_on_other_params_is_refused_at_admission(tmp_path, monkeypatch):
    """PLANT. Pre-fold, intake dropped a point row's judged params (F7) and T0
    froze whatever the forward derived as the strategy's truth."""
    monkeypatch.setattr(ap, "_convention_versions", lambda: {})
    led = _ledger(tmp_path, {"kind": "candidate",
                             "params": {**_book_candidate(), "N": 999}})
    with pytest.raises(intake.IntakeHalted, match="R-CL486-1"):
        intake.verify(FEED, pool_path=_pool(tmp_path), passes_path=led,
                      verified_on="2026-11-02")


def test_twin_an_agreeing_candidate_is_admitted_and_stored(tmp_path, monkeypatch):
    monkeypatch.setattr(ap, "_convention_versions", lambda: {})
    led = _ledger(tmp_path, {"kind": "candidate", "params": _book_candidate()})
    v = intake.verify(FEED, pool_path=_pool(tmp_path), passes_path=led,
                      verified_on="2026-11-02")
    assert v.judged_params == _book_candidate() and v.judged_on == "2026-11-01"
    reg = tmp_path / "registry.jsonl"
    intake.admit(reg, v)
    row = json.loads(reg.read_text(encoding="utf-8").splitlines()[0])
    assert row[ap.JUDGED_PARAMS_KEY] == _book_candidate()
    assert "judged_object" not in row
    assert ap.forward_params(row) == _book_candidate()


def test_a_pre_f12_pass_row_is_written_as_it_always_was(tmp_path):
    led = _ledger(tmp_path, None)
    v = intake.verify(FEED, pool_path=_pool(tmp_path), passes_path=led,
                      verified_on="2026-11-02")
    reg = tmp_path / "registry.jsonl"
    intake.admit(reg, v)
    row = json.loads(reg.read_text(encoding="utf-8").splitlines()[0])
    for k in ("judged_object", ap.JUDGED_PARAMS_KEY, ap.JUDGED_ON_KEY):
        assert k not in row


# ------------------------------------------------------------- consumed inputs
def _inp(name, rows):
    return RuleInput(name, rows, max(rows) if rows else "", "planted")


def test_plant_a_rewrite_of_a_consumed_input_date_is_named_exactly(tmp_path):
    """PLANT. Pre-fold nothing recorded an input's consumed value, so a
    rewrite reached T0 only as an unattributed data revision."""
    store = tmp_path / "ci.jsonl"
    idx = ci.consumed_index(store)
    first = _inp("lvrank.AAPL.US.60", {"2026-11-03": True, "2026-11-04": False})
    assert ci.record(store, idx, [first], start_after="2026-11-02",
                     last_bar="2026-11-04", consumed_on="2026-11-04") == 2
    later = _inp("lvrank.AAPL.US.60", {"2026-11-03": False, "2026-11-04": False,
                                       "2026-11-05": True})
    found = ci.rewrites(ci.consumed_index(store), [later],
                        start_after="2026-11-02", last_bar="2026-11-05")
    assert found == [{"input": "lvrank.AAPL.US.60", "date": "2026-11-03",
                      "first": True, "now": False}]
    assert "lvrank.AAPL.US.60" in ci.summary(found)


def test_twin_an_unchanged_or_extended_input_names_no_rewrite(tmp_path):
    store = tmp_path / "ci.jsonl"
    idx = ci.consumed_index(store)
    x = _inp("vix", {"2026-11-03": 18.25, "2026-11-04": 19.5})
    ci.record(store, idx, [x], start_after="2026-11-02", last_bar="2026-11-04",
              consumed_on="2026-11-04")
    ext = _inp("vix", {"2026-11-03": 18.25, "2026-11-04": 19.5, "2026-11-05": 20.0})
    assert ci.rewrites(ci.consumed_index(store), [ext], start_after="2026-11-02",
                       last_bar="2026-11-05") == []


def test_first_write_wins_and_the_window_is_admission_to_the_last_bar(tmp_path):
    store = tmp_path / "ci.jsonl"
    idx = ci.consumed_index(store)
    x = _inp("vix", {"2026-11-01": 1.0, "2026-11-03": 2.0, "2026-11-09": 3.0})
    assert ci.record(store, idx, [x], start_after="2026-11-02",
                     last_bar="2026-11-05", consumed_on="2026-11-05") == 1
    y = _inp("vix", {"2026-11-03": 9.0})
    assert ci.record(store, idx, [y], start_after="2026-11-02",
                     last_bar="2026-11-05", consumed_on="2026-11-06") == 0
    assert ci.consumed_index(store)["vix"] == {"2026-11-03": 2.0}


def test_an_absent_input_is_never_read_as_a_rewrite_of_every_date(tmp_path):
    store = tmp_path / "ci.jsonl"
    idx = ci.consumed_index(store)
    ci.record(store, idx, [_inp("vix", {"2026-11-03": 2.0})],
              start_after="2026-11-02", last_bar="2026-11-03", consumed_on="d")
    gone = RuleInput("vix", None, "", "planted", "no rows")
    assert ci.rewrites(idx, [gone], start_after="2026-11-02", last_bar="2026-11-03") == []


def test_a_standing_rewrite_is_recorded_once(tmp_path):
    store = tmp_path / "rw.jsonl"
    known = ci.rewrites_index(store)
    f = [{"input": "vix", "date": "2026-11-03", "first": 2.0, "now": 3.0}]
    assert ci.record_rewrites(store, known, f, seen_on="a") == 1
    assert ci.record_rewrites(store, ci.rewrites_index(store), f, seen_on="b") == 0


def test_t0_carries_the_rewrites_on_its_row_and_changes_no_verdict(tmp_path):
    series = [(f"2025-{m:02d}-{d:02d}", 100.0 + m + d / 10)
              for m in range(1, 13) for d in range(1, 29)]
    kw = dict(strategy_id="L", family="buy_and_hold", instrument="X",
              params={}, spec_hash="h", series=series, run_on="2026-01-01")
    rw = [{"input": "vix", "date": "2025-12-01", "first": 1.0, "now": 2.0}]
    r = t0.run_parity(tmp_path / "p.jsonl", tmp_path / "f.jsonl", input_rewrites=rw, **kw)
    row = json.loads((tmp_path / "p.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert row["input_rewrites"] == rw and r["verdict"] == "PARITY_OK"
    t0.run_parity(tmp_path / "p2.jsonl", tmp_path / "f2.jsonl", **kw)
    row2 = json.loads((tmp_path / "p2.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert "input_rewrites" not in row2


def test_forward_inputs_is_empty_for_a_family_that_reads_none():
    assert t0.forward_inputs(FAMILY, _book_candidate()) == ()


def test_the_new_stores_are_evidence_ledgers_by_the_existing_rule():
    from adaptive_apex.governance.live_stores import classify, E
    assert classify(ci.STORE_CONSUMED) == E
    assert classify(ci.STORE_REWRITES) == E


# ------------------------------------------------------------- the wiring
def _calls(path, fn_name):
    tree = ast.parse((REPO / path).read_text(encoding="utf-8"))
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call)
            and getattr(n.func, "id", getattr(n.func, "attr", None)) == fn_name]


def test_both_runners_read_the_hold_and_t1_records_the_inputs():
    assert _calls("scripts/t1_paper_run.py", "params_hold")
    assert _calls("scripts/t1_paper_run.py", "_record_inputs")
    assert _calls("scripts/t0_parity_run.py", "params_hold")
    assert _calls("scripts/t0_parity_run.py", "forward_inputs")
