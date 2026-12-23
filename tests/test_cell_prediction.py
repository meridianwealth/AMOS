"""Build order line 8 (item 5) — a prediction per cell (2026-09-18).

Pins, built to REFUTE:
  * every cell-level outcome form the live loop writes parses into the
    closed stage vocabulary; instrument-level and seeded marks parse to
    None (a loose pattern would predict on a gate mark);
  * the KC4 band is anchored to the RULED alpha at its boundary and the
    a-priori split is labelled UNRULED on the basis string;
  * the shrinkage is the allocator's form (w = n / (n + K), the same K)
    and the pool's Dirichlet(1) keeps every class strictly positive, so
    no prediction is ever a claim of impossibility (finite log score);
  * the §25 class table: AS_EXPECTED / BETTER / WORSE by each head's
    ordinal, CANNOT_EVALUATE unordered, an unreached head INCONCLUSIVE, an
    unreadable outcome INVALID_EVIDENCE;
  * the record's order: a `fitted` row first, `registered` ON DISK before
    `resolved`, seq strictly increasing, every resolution citing its
    registration; the pool baseline lives once per sweep, not per cell;
  * the snapshot rule: a predictor fitted at N is unmoved by rows after N,
    and a plant INSIDE the fit set moves it — the bound is what protects;
  * double registration refused by the ledger; resolving an unregistered
    cell returns None and writes nothing;
  * skill from the record alone; summary and report shapes;
  * the wire: loop_background.mark resolves an open registration and
    carries the judged row; the nightly prints the item-5 line and emits
    SKIPPED, not GREEN, where no record exists;
  * the MC script grades the SHIPPED rule (imports the module's Predictor)
    and its shuffle null is one-sided (harness defect 1).
"""

from __future__ import annotations

import importlib.util
import json
import math
import pathlib

import pytest

from adaptive_apex.prospecting.attention_index import SHRINKAGE_K
from adaptive_apex.research import cell_prediction as cp
from adaptive_apex.research.hansen_spa import KC4_SIGNIFICANCE_LEVEL
from adaptive_apex.runtime.prediction_ledger import PredictionLedgerMisuse

REPO = pathlib.Path(__file__).resolve().parents[1]


def _script(name):
    p = REPO / "scripts" / name
    spec = importlib.util.spec_from_file_location(name[:-3], p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _jsonl(p):
    return [json.loads(l) for l in pathlib.Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


# ------------------------------------------------------------ vocabulary

@pytest.mark.parametrize("outcome,stage", [
    ("infeasible window ex ante", "infeasible"),
    ("hunt-config: 400 trips/yr over the 250 cap", "hunt_config"),
    ("toll gate: 12.3bps/trip < 1.0x cost 160bps", "toll"),
    ("screen: absent", "screen_absent"),
    ("pilot: refused", "pilot_refused"),
    ("pilot: killed", "pilot_killed"),
    ("judged: FAILED", "judged"),
    ("judged: PASSED FINAL PASS", "judged"),
    ("judged: CANNOT_EVALUATE", "judged"),
    ("seeded: legacy cell credited at this data date, not re-asked", None),
    ("gate: stale series — last bar 2025-01-01", None),
    ("no data: KeyError", None),
    ("vendor-blocked: 429", None),
    ("", None),
])
def test_every_live_outcome_form_parses_and_non_runs_parse_to_none(outcome, stage):
    assert cp.stage_of_outcome(outcome) == stage


@pytest.mark.parametrize("cell,parsed", [
    ("BTC-USD.CC|macd", ("BTC-USD.CC", "macd", "1d", None)),
    ("BTC-USD.CC|macd|@4h", ("BTC-USD.CC", "macd", "4h", None)),
    ("ADSK.US|seasonality|2026-09-17", ("ADSK.US", "seasonality", "1d", "2026-09-17")),
    ("EURUSD.FOREX|trend|@1h|2026-09-10", ("EURUSD.FOREX", "trend", "1h", "2026-09-10")),
    ("ADSK.US", None), ("ADSK.US@4h", None), ("ADSK.US|*", None), ("", None),
])
def test_cell_keys_parse_and_instrument_keys_do_not(cell, parsed):
    assert cp.parse_cell_key(cell) == parsed


def test_kc4_band_is_anchored_to_the_ruled_alpha_and_the_split_is_labelled_unruled():
    a = KC4_SIGNIFICANCE_LEVEL
    assert cp.kc4_band(a) == "PASS" and cp.kc4_band(a + 1e-9) == "NEAR"
    assert cp.kc4_band(cp.KC4_NEAR_UPPER) == "NEAR"
    assert cp.kc4_band(cp.KC4_NEAR_UPPER + 1e-9) == "FAR"
    assert cp.kc4_band(None) is None and cp.kc4_band(True) is None
    assert "RULED" in cp.KC4_BAND_BASIS and "UNRULED" in cp.KC4_BAND_BASIS
    assert cp.judged_actuals({"g1_state": "PASSED", "kc4_spa_p": 0.0459}) == ("PASSED", "PASS", 0.0459)
    assert cp.judged_actuals({"g1_state": "weird", "kc4_spa_p": "x"}) == (None, None, None)


# ------------------------------------------------------------- predictor

def _rows(n_toll, n_judged, effect="macd", sym="A.CC", iv="1d"):
    key = f"{sym}|{effect}" + ("" if iv == "1d" else f"|@{iv}")
    return ([{"cell": key, "outcome": "toll gate: x"}] * n_toll
            + [{"cell": key, "outcome": "judged: FAILED"}] * n_judged)


def test_shrinkage_is_the_allocators_form_and_nothing_is_ever_zero():
    rows = _rows(12, 4)                      # key n=16, family n=16, pool n=16
    p = cp.Predictor.fit(rows, [])
    pr = p.predict(effect="macd", family="macd", sym="A.CC", iv="1d")
    w = 16 / (16 + SHRINKAGE_K)
    pool = p.stage.pool_probs()              # add-one over 7 classes
    fam = {c: w * (12 / 16 if c == "toll" else 4 / 16 if c == "judged" else 0) + (1 - w) * pool[c]
           for c in cp.STAGES}
    expect_toll = w * (12 / 16) + (1 - w) * fam["toll"]
    assert math.isclose(pr.stage.probs["toll"], expect_toll)
    assert all(v > 0 for v in pr.stage.probs.values())
    assert math.isclose(sum(pr.stage.probs.values()), 1.0)
    assert pr.stage.point == "toll"
    assert f"K={SHRINKAGE_K}" in pr.stage.basis and "Dirichlet(1)" in pr.stage.basis
    assert pr.stage.evidence == {"key": 16, "family": 16, "pool": 16}
    # an unseen key falls to the family, an unseen family to the pool
    other = p.predict(effect="macd", family="macd", sym="B.US", iv="4h")
    assert other.stage.evidence["key"] == 0 and other.stage.evidence["family"] == 16
    alien = p.predict(effect="zzz", family="zzz", sym="B.US", iv="4h")
    assert alien.stage.probs == pool


def test_empty_evidence_predicts_the_uniform_prior_and_says_so():
    p = cp.Predictor.fit([], [])
    pr = p.predict(effect="x", family="x", sym="X.CC", iv="1d")
    assert all(math.isclose(v, 1 / len(cp.STAGES)) for v in pr.stage.probs.values())
    # DEFECT 3: a tie is the PESSIMISTIC point on every head, never PASSED
    assert (pr.stage.point, pr.g1.point, pr.kc4.point) == ("infeasible", "FAILED", "FAR")
    assert p.fitted_from == {"progress_rows": 0, "judged_rows": 0, "progress_cells_read": 0}
    assert "n=0" in pr.stage.basis


def test_judged_heads_key_on_family_and_pre_interval_rows_read_as_daily():
    judged = [{"family": "breakout", "instrument": "A.US", "interval": None,
               "g1_state": "FAILED", "kc4_spa_p": 0.5}] * 5 + \
             [{"family": "breakout", "instrument": "A.US", "interval": "1d",
               "g1_state": "PASSED", "kc4_spa_p": 0.01}]
    p = cp.Predictor.fit([], judged)
    assert p.g1.key_counts[("breakout", "equity", "1d")] == {"FAILED": 5, "PASSED": 1}
    assert p.kc4.key_counts[("breakout", "equity", "1d")] == {"FAR": 5, "PASS": 1}
    pr = p.predict(effect="e", family="breakout", sym="A.US", iv="1d")
    assert pr.g1.point == "FAILED" and pr.kc4.point == "FAR"
    assert pr.g1.probs["CANNOT_EVALUATE"] > 0        # never impossible


# --------------------------------------------------------------- scoring

def test_brier_and_log_score_and_skill():
    probs = {"a": 0.7, "b": 0.2, "c": 0.1}
    assert math.isclose(cp.brier(probs, "a", ("a", "b", "c")), 0.09 + 0.04 + 0.01)
    assert math.isclose(cp.log_score(probs, "b"), -math.log(0.2))
    assert cp.log_score({"a": 0.0}, "a") < 30                      # floored, finite
    rows = [{"scores": {"stage": {"brier": 0.1, "pool_brier": 0.4}}},
            {"scores": {"stage": {"brier": 0.3, "pool_brier": 0.4}}},
            {"scores": {"stage": None}}]
    assert math.isclose(cp.skill(rows, "stage"), 1 - 0.2 / 0.4)
    assert cp.skill(rows, "g1") is None


@pytest.mark.parametrize("point,actual,order,cls", [
    ("toll", "toll", cp.STAGES, cp.AS_EXPECTED),
    ("toll", "judged", cp.STAGES, cp.BETTER),
    ("judged", "infeasible", cp.STAGES, cp.WORSE),
    ("FAILED", "PASSED", cp.G1_STATES, cp.BETTER),
    ("PASSED", "FAILED", cp.G1_STATES, cp.WORSE),
    ("FAILED", "CANNOT_EVALUATE", cp.G1_STATES, cp.INCONCLUSIVE),
    ("FAR", "PASS", cp.KC4_BANDS, cp.BETTER),
    ("PASS", "NEAR", cp.KC4_BANDS, cp.WORSE),
    ("toll", None, cp.STAGES, cp.INCONCLUSIVE),
    ("toll", "nonsense", cp.STAGES, cp.INVALID),
])
def test_section_25_classes_follow_each_heads_ordinal(point, actual, order, cls):
    assert cp.classify(point, actual, order)[0] == cls


# -------------------------------------------------------------- the record

def _seam(tmp_path, rows=None, judged=None, run_on="2026-09-18"):
    pred = cp.Predictor.fit(rows if rows is not None else _rows(30, 10), judged or [])
    return cp.CellPredictionSeam(tmp_path / "bg_predictions.jsonl", pred,
                                 run_on=run_on, tick_ordinal=3)


def test_record_order_fitted_then_registered_on_disk_before_resolved(tmp_path):
    seam = _seam(tmp_path)
    rec = tmp_path / "bg_predictions.jsonl"
    rows = _jsonl(rec)
    assert [r["kind"] for r in rows] == ["fitted"]
    assert rows[0]["pool_probs"]["stage"] and rows[0]["tick_ordinal"] == 3
    assert "UNRULED" in rows[0]["kc4_band_basis"] and "no counterparty" in rows[0]["counterparty"]
    reg = seam.register(cell="A.CC|macd", effect="macd", family="macd", sym="A.CC",
                        iv="1d", tier="known_known", run_on="2026-09-18")
    rows = _jsonl(rec)                       # on disk BEFORE any resolution
    assert rows[-1]["kind"] == "registered" and rows[-1]["seq"] == reg["seq"]
    assert rows[-1]["fit_seq"] == rows[0]["seq"]
    assert "pool_probs" not in rows[-1]["prediction"]["stage"]   # once per sweep, not per cell
    assert seam.is_open("A.CC|macd") and seam.open_cells() == ["A.CC|macd"]
    res = seam.resolve(cell="A.CC|macd", outcome="judged: FAILED", run_on="2026-09-18",
                       judged_row={"g1_state": "FAILED", "kc4_spa_p": 0.3})
    rows = _jsonl(rec)
    assert [r["kind"] for r in rows] == ["fitted", "registered", "resolved"]
    seqs = [r["seq"] for r in rows]
    assert seqs == sorted(seqs) and len(set(seqs)) == 3
    assert res["ref_seq"] == reg["seq"] and res["registered_before_run"] is True
    assert res["stage_actual"] == "judged" and res["g1_actual"] == "FAILED" and res["kc4_actual"] == "FAR"
    assert res["classes"]["stage"]["class"] == cp.BETTER          # point was toll
    assert res["classes"]["g1"]["class"] == cp.AS_EXPECTED
    assert res["scores"]["stage"]["pool_brier"] > 0 and res["scores"]["kc4"]["brier"] >= 0
    assert not seam.is_open("A.CC|macd")
    # a second seam on the same record continues the sequence
    seam2 = cp.CellPredictionSeam(rec, seam.predictor, run_on="2026-09-19")
    assert _jsonl(rec)[-1]["seq"] > res["seq"] and seam2.fit_seq > res["seq"]


def test_a_cell_that_never_reached_the_judge_is_inconclusive_on_g1_and_kc4_not_wrong(tmp_path):
    seam = _seam(tmp_path)
    seam.register(cell="A.CC|macd", effect="macd", family="macd", sym="A.CC",
                  iv="1d", tier=None, run_on="2026-09-18")
    res = seam.resolve(cell="A.CC|macd", outcome="toll gate: 1bps", run_on="2026-09-18")
    assert res["scores"]["g1"] is None and res["scores"]["kc4"] is None
    assert res["classes"]["g1"]["class"] == cp.INCONCLUSIVE
    assert "stopped at toll" in res["classes"]["kc4"]["reason"]
    assert res["classes"]["stage"]["class"] == cp.AS_EXPECTED
    unread = seam.register(cell="A.CC|trend", effect="trend", family="trend", sym="A.CC",
                           iv="1d", tier=None, run_on="2026-09-18")
    res2 = seam.resolve(cell="A.CC|trend", outcome="something new", run_on="2026-09-18")
    assert res2["scored"] is False and res2["classes"]["stage"]["class"] == cp.INVALID
    assert res2["ref_seq"] == unread["seq"]


def test_double_registration_is_refused_and_an_unregistered_resolve_writes_nothing(tmp_path):
    seam = _seam(tmp_path)
    seam.register(cell="A.CC|macd", effect="macd", family="macd", sym="A.CC",
                  iv="1d", tier=None, run_on="2026-09-18")
    with pytest.raises(PredictionLedgerMisuse):
        seam.register(cell="A.CC|macd", effect="macd", family="macd", sym="A.CC",
                      iv="1d", tier=None, run_on="2026-09-18")
    n = len(_jsonl(tmp_path / "bg_predictions.jsonl"))
    assert seam.resolve(cell="A.CC", outcome="gate: stale", run_on="2026-09-18") is None
    assert len(_jsonl(tmp_path / "bg_predictions.jsonl")) == n


def test_snapshot_rule_rows_after_the_fit_cannot_move_a_prediction_but_rows_inside_do():
    base = _rows(30, 10)
    before = cp.Predictor.fit(base, []).predict(effect="macd", family="macd", sym="A.CC", iv="1d")
    again = cp.Predictor.fit(base, []).predict(effect="macd", family="macd", sym="A.CC", iv="1d")
    assert before.stage.probs == again.stage.probs
    planted = base + [{"cell": "A.CC|macd", "outcome": "judged: PASSED FINAL PASS"}] * 40
    inside = cp.Predictor.fit(planted, []).predict(effect="macd", family="macd", sym="A.CC", iv="1d")
    assert inside.stage.probs["judged"] > before.stage.probs["judged"]


def test_sweep_summary_and_record_report_carry_open_cells_and_skill(tmp_path):
    seam = _seam(tmp_path)
    for i in range(3):
        seam.register(cell=f"A{i}.CC|macd", effect="macd", family="macd", sym=f"A{i}.CC",
                      iv="1d", tier=None, run_on="2026-09-18")
    seam.resolve(cell="A0.CC|macd", outcome="toll gate: x", run_on="2026-09-18")
    seam.resolve(cell="A1.CC|macd", outcome="judged: FAILED", run_on="2026-09-18",
                 judged_row={"g1_state": "FAILED", "kc4_spa_p": 0.9})
    camp = seam.sweep_summary(run_on="2026-09-18", tick_ordinal=3)
    assert camp["resolved"] == 2 and camp["open"] == 1 and camp["open_cells"] == ["A2.CC|macd"]
    assert camp["skill"]["stage"] is not None and camp["skill"]["g1"] is not None
    assert camp["classes"]["stage"] == {cp.AS_EXPECTED: 1, cp.BETTER: 1}
    rep = cp.record_report(tmp_path / "bg_predictions.jsonl")
    assert rep["registered"] == 3 and rep["resolved"] == 2 and rep["open"] == 1
    assert rep["open_by_run_on"] == {"2026-09-18": 1}
    assert rep["campaigns"] == 1 and rep["sweeps_fitted"] == 1
    assert rep["n_scored"] == {"stage": 2, "g1": 1, "kc4": 1}


def test_fit_from_repo_reads_the_three_stores_and_refuses_a_non_empty_unreadable_progress(tmp_path):
    st = tmp_path / "data" / "loop_state"
    st.mkdir(parents=True)
    (st / "bg_progress.jsonl").write_text("\n".join(json.dumps(r) for r in _rows(3, 1)) + "\n",
                                          encoding="utf-8")
    (st / "bg_failures.jsonl").write_text(json.dumps(
        {"family": "macd", "instrument": "A.CC", "interval": "1d",
         "g1_state": "FAILED", "kc4_spa_p": 0.4}) + "\n", encoding="utf-8")
    p = cp.fit_from_repo(tmp_path)
    assert p.fitted_from == {"progress_rows": 4, "judged_rows": 1, "progress_cells_read": 4}
    (st / "bg_progress.jsonl").write_text("not json\n{broken\n", encoding="utf-8")
    with pytest.raises(RuntimeError):
        cp.fit_from_repo(tmp_path)
    assert cp.fit_from_repo(tmp_path / "nowhere").fitted_from["progress_rows"] == 0


# ---------------------------------------------------------------- the wire

def test_mark_resolves_an_open_registration_and_carries_the_judged_row(tmp_path, monkeypatch):
    bg = _script("loop_background.py")
    monkeypatch.setattr(bg, "STATE", tmp_path)
    monkeypatch.setattr(bg, "PROGRESS", tmp_path / "bg_progress.jsonl")
    seam = _seam(tmp_path)
    monkeypatch.setattr(bg, "_PRED_SEAM", seam)
    seam.register(cell="X.CC|macd", effect="macd", family="macd", sym="X.CC",
                  iv="1d", tier="known_known", run_on="2026-09-18")
    bg.mark("X.CC|macd", "judged: PASSED FINAL PASS", tier="known_known", family="macd",
            judged={"g1_state": "PASSED", "kc4_spa_p": 0.01})
    bg.mark("X.CC", "gate: stale")                       # no registration: nothing
    rec = _jsonl(tmp_path / "bg_predictions.jsonl")
    assert [r["kind"] for r in rec] == ["fitted", "registered", "resolved"]
    assert rec[-1]["g1_actual"] == "PASSED" and rec[-1]["kc4_actual"] == "PASS"
    assert rec[-1]["classes"]["g1"]["class"] == cp.BETTER
    prog = _jsonl(tmp_path / "bg_progress.jsonl")
    assert len(prog) == 2 and "judged" not in prog[0]      # the progress row is unchanged
    # with no seam, mark is what it was
    monkeypatch.setattr(bg, "_PRED_SEAM", None)
    bg.mark("Y.CC|macd", "toll gate: x", judged=None)
    assert len(_jsonl(tmp_path / "bg_progress.jsonl")) == 3


def test_the_loop_registers_after_the_budget_check_and_before_the_first_computation():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    i_run = src.index("cells_run += 1")
    i_reg = src.index("_PRED_SEAM.register(")
    # dated 2026-11-04 (F17 / CL-50, addendum 1078): the cell's candidate is now read
    # through the convention record. The anchor's spelling followed it; the order this
    # test holds did not move and is asserted unchanged below.
    # dated 2026-11-13 (F17 / CL-671): the candidate is read with the cell's scope
    # (`fs.cell_convention`). The anchor's spelling followed it again; the order did not move.
    # dated 2026-12-23 (F17 / CL-1624): the candidate is the version in force on the run day.
    # The anchor's spelling followed it once more; the order did not move.
    i_cand = src.index("candidate = fs.cell_convention(rs, family, sym, hunt_iv, _conventions(run_on), on=run_on).candidate")
    assert i_run < i_reg < i_cand
    assert src.index("_PRED_SEAM = cp.CellPredictionSeam(") < i_run
    assert "judged=row)" in src and "_PRED_SEAM.sweep_summary(" in src
    assert "UNPREDICTED, as before line 8" in src


def test_no_empty_box_at_the_new_call_sites():
    audit = _script("mc_learning_wire_audit.py")
    files = [REPO / "scripts" / "loop_background.py",
             REPO / "adaptive_apex" / "research" / "cell_prediction.py"]
    assert audit.stub_calls(files) == []


def test_the_nightly_prints_the_item5_line_and_skips_without_a_record():
    src =(REPO / "adaptive_apex" / "health" / "full_assurance.py").read_text(encoding="utf-8")
    assert "CELL PREDICTIONS (item 5)" in src
    assert 'outcome="SKIPPED"' in src.split("_cell_predictions")[1]


def test_the_mc_script_grades_the_shipped_rule_with_a_one_sided_null():
    src = (REPO / "scripts" / "mc_cell_prediction.py").read_text(encoding="utf-8")
    assert "from adaptive_apex.research import cell_prediction as cp" in src
    assert '"hier"' in src and "cp.Predictor.fit" in src
    assert 'null["skill_q975"] > 0.0' in src
    assert "HARNESS DEFECT 1" in src
