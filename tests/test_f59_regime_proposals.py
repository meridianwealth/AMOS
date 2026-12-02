"""F59 (CL-168) — the regime-threshold shadow-proposal generator.

Each test names the invariant it pins, and the ones marked BREAK-TESTED
pin a claim that was FALSE in the first version of this build. The
research note is `research/R-F59-regime-threshold-proposals.md`; §6 of it
records the three designs that died on measurement and the gate's own
first version, which read a 12.5% type-I rate off 40 worlds and nearly
"fixed" a correctly-sized test.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import random

import pytest

from adaptive_apex.governance.authority import AuthorityClass, Environment
from adaptive_apex.research import regime_proposals as RP
from adaptive_apex.research.cell_prediction import (
    AS_EXPECTED, BETTER, INCONCLUSIVE, INVALID, WORSE)
from adaptive_apex.research.hansen_spa import KC4_SIGNIFICANCE_LEVEL
from adaptive_apex.runtime.adaptive_proposal import ADAPTIVE_PROPOSAL_REFUSED
from adaptive_apex.runtime.regime_estimator import filtered_labels

START = dt.date(2012, 1, 1)


def switching(seed, *, bars=3000, drift_per_bar=0.0, p_stay=0.94,
              vol_low=0.012, vol_ratio=2.9):
    """The same two-state switching world the gate plants, seeded from an
    INTEGER only — never `hash()` of a name, which is per-process
    randomised and is how a previous session's gate became
    non-deterministic inside the check meant to enforce determinism."""
    rng = random.Random(int(seed))
    px, out, hi = 100.0, [], False
    for i in range(bars):
        if rng.random() > p_stay:
            hi = not hi
        sd = vol_low * ((1.0 + drift_per_bar) ** i) * (vol_ratio if hi else 1.0)
        px *= math.exp(rng.gauss(0.0, sd))
        out.append({"ts": (START + dt.timedelta(days=i)).isoformat(),
                    "close": px})
    return out


#: F87 / CL-295, 2026-11-13 (session A8): the seam-mechanics tests below need
#: a world that RAISES. At -0.00015 the bounded labeller tracks the drift, its
#: own last 1,008 bars read 0.206 against 0.30 (not significant), and the
#: whole-history deviation is the warm-up residual F60 section 3.3 names; the
#: occasion now reads STALE_EVIDENCE there (research/R-CL295-occasion-evidence-
#: window.md section 5). At -0.0003 the same seed and length read 0.132 on the
#: labeller's own window and raise. Only the world changed; no assertion did.
RAISING_DRIFT = -0.0003


# ------------------------------------------- the live value is never copied

def test_the_live_quantile_is_read_from_the_labeller_not_restated():
    """R-002's shape: a second copy of 0.70 in this module would drift the
    day `filtered_labels` changed its default and nothing would say so."""
    # `filtered_labels`' parameters are KEYWORD-ONLY, so its defaults live
    # in `__kwdefaults__` and `__defaults__` is None. The first version of
    # this test read `__defaults__[0]` and raised TypeError — a reminder
    # that the module reads the SIGNATURE for exactly this reason.
    kw = filtered_labels.__kwdefaults__
    assert RP.live_default("vol_quantile") == kw["vol_quantile"]
    assert RP.live_default("min_history") == kw["min_history"]
    assert RP.declared_tail_share() == pytest.approx(1.0 - kw["vol_quantile"])
    # Read by AST, not by substring. The first version of this test grepped
    # the source text for "0.70" and failed on a COMMENT that says a second
    # copy of 0.70 would be R-002's shape — the comment warning against the
    # literal read as the literal. A constant is what the parser says it is.
    import ast
    tree = ast.parse(open(RP.__file__, encoding="utf-8").read())
    live = float(kw["vol_quantile"])
    copies = [n for n in ast.walk(tree)
              if isinstance(n, ast.Constant)
              and isinstance(n.value, float) and n.value == live]
    assert not copies, (
        f"the live quantile {live} appears as a literal constant at line(s) "
        f"{[n.lineno for n in copies]}; it must be read from the labeller")


def test_min_history_is_read_from_the_labeller_too():
    assert RP.live_default("min_history") == 252


def test_an_undefaulted_parameter_refuses_rather_than_guesses():
    with pytest.raises(RP.RegimeProposalMisuse):
        RP.live_default("window")


# ----------------------------------------------- the occasion statistic

def test_the_alpha_is_the_estates_existing_level_not_a_second_one():
    """Addendum 477 (a): a second significance level in one estate is what
    that ruling refused. R-KILL-4's 0.05, imported."""
    assert RP.COVERAGE_ALPHA == KC4_SIGNIFICANCE_LEVEL == 0.05


def test_the_critical_value_is_derived_not_tabulated():
    """chi-square(1) at alpha is the squared two-sided normal quantile, so
    changing alpha cannot leave a stale literal behind."""
    assert RP.chi2_1_critical(0.05) == pytest.approx(3.8414588, abs=1e-6)
    assert RP.chi2_1_critical(0.01) == pytest.approx(6.6348966, abs=1e-6)
    assert RP.chi2_1_critical(0.10) < RP.chi2_1_critical(0.05)


def test_the_inflation_is_the_lag_one_variance_factor():
    """rho = p11 - p01 and the factor is (1+rho)/(1-rho). An alternating
    sequence has rho = -1 and an i.i.d.-looking one rho near 0."""
    alt = [i % 2 for i in range(400)]
    d = RP.markov_dependence(alt)
    assert d["rho"] == pytest.approx(-1.0)
    assert d["inflation"] == pytest.approx(0.0)
    rng = random.Random(3)
    iid = [1 if rng.random() < 0.3 else 0 for _ in range(4000)]
    d2 = RP.markov_dependence(iid)
    assert abs(d2["rho"]) < 0.1
    assert 0.8 < d2["inflation"] < 1.3


def test_the_correction_is_load_bearing_on_a_healthy_world():
    """BREAK-TESTED. MEASURED 2026-10-09: the raw Kupiec statistic fires on
    ~64% of healthy stationary worlds and the corrected one on ~5%. The
    correction is not cosmetic — without it the generator proposes on
    worlds that are not broken."""
    declared = RP.declared_tail_share()
    raw = adj = 0
    n = 24
    for s in range(n):
        _, hits = RP.hit_sequence(switching(1000 + s), 0.70)
        cov = RP.coverage_test(hits, declared)
        raw += bool(cov["kupiec_lr"] > cov["critical_value"])
        adj += bool(cov["significant"])
    assert raw >= n // 2, f"the raw statistic fired on only {raw}/{n}"
    assert adj <= n // 3, f"the corrected statistic fired on {adj}/{n}"
    assert adj < raw


def test_a_healthy_world_realises_the_declared_share_in_expectation():
    """The design's premise: under a STATIONARY process the
    expanding-window quantile at q gives a realised tail share of exactly
    1-q in expectation, by exchangeability of the prior observations.
    MEASURED 2026-10-09 over 1,000 worlds: mean 0.3000."""
    declared = RP.declared_tail_share()
    shares = []
    for s in range(16):
        _, hits = RP.hit_sequence(switching(2000 + s), 0.70)
        shares.append(sum(hits) / len(hits))
    assert sum(shares) / len(shares) == pytest.approx(declared, abs=0.02)


def test_an_all_calm_series_reads_untestable_and_never_no_occasion():
    """BREAK-TESTED, and this status exists because the first version
    reported NO_OCCASION on the most broken world it was shown. Where one
    state never occurs the chain has no estimable transition probability,
    so the correction is unmeasurable and the test cannot run. "No
    occasion" would say the parameter looks fine."""
    s = switching(7, drift_per_bar=-0.003)
    _, hits = RP.hit_sequence(s, 0.70)
    assert sum(hits) == 0, "the plant world must have no volatile bar"
    cov = RP.coverage_test(hits, RP.declared_tail_share())
    assert cov.get("untestable") is True
    assert cov["significant"] is False
    assert "UNTESTABLE, not" in cov["why"]
    probe = RP.probe_vol_quantile("PLANT", s)
    assert probe["status"] == RP.UNTESTABLE
    assert probe["status"] != RP.NO_OCCASION


def test_a_series_below_the_powered_floor_declines_rather_than_verdicts():
    declared = RP.declared_tail_share()
    cov = RP.coverage_test([0, 1] * 50, declared)
    assert cov["significant"] is False
    assert str(RP.MIN_LABELLED_BARS) in cov["why"]
    assert cov["realised_share"] is None


def test_a_declared_share_outside_the_unit_interval_raises():
    with pytest.raises(RP.RegimeProposalMisuse):
        RP.coverage_test([0, 1] * 400, 0.0)


# --------------------------------------------------------- the bound

def test_the_median_floor_binds_and_names_the_contradiction():
    """R4 clause (a): where the restoring value falls below the median the
    contradiction IS the finding. Both figures must be on the row."""
    s = switching(7, drift_per_bar=-0.0006)
    probe = RP.probe_vol_quantile("PLANT", s)
    assert probe["status"] == RP.DECLINE
    assert probe["restoring_value"] < RP.MEDIAN_FLOOR
    why = probe["why"]
    assert "CONTRADICTION" in why
    assert "name the median or more" in why
    assert f"{probe['restoring_value']:.4f}" in why


def test_lifting_the_floor_turns_the_decline_into_a_raise():
    """The floor is what stops the proposal, nothing else — so the plant
    is a real plant and not a coincidence of the world."""
    s = switching(7, drift_per_bar=-0.0006)
    assert RP.probe_vol_quantile("P", s)["status"] == RP.DECLINE
    assert RP.probe_vol_quantile("P", s, median_floor=0.0)["status"] == RP.RAISE


def test_the_floor_carries_the_quote_it_is_cited_to():
    assert "not the median bar" in RP.MEDIAN_FLOOR_BASIS
    assert "regime_estimator.fit" in RP.MEDIAN_FLOOR_BASIS


# ------------------------------------------------------- the restoring value

def test_the_restoring_quantile_restores_the_declared_share():
    s = switching(11, drift_per_bar=-0.00015)
    declared = RP.declared_tail_share()
    q = RP.restoring_quantile(s, declared)
    _, hits = RP.hit_sequence(s, q)
    assert sum(hits) / len(hits) == pytest.approx(declared, abs=0.01)


def test_the_bisection_is_a_pure_function_of_the_series():
    """A fixed number of halvings, so two runs agree to the bit. Unseeded
    or variable-iteration search would make the record irreproducible."""
    s = switching(11, drift_per_bar=-0.00015)
    a = RP.restoring_quantile(s, RP.declared_tail_share())
    b = RP.restoring_quantile(s, RP.declared_tail_share())
    assert a == b


# ------------------------------------------------------------ the horizon

def test_the_horizon_rule_takes_the_shortest_that_clears():
    s = switching(7)
    _, hits = RP.hit_sequence(s, 0.70)
    hz = RP.select_horizon(hits, RP.declared_tail_share())
    assert hz["rule_cleared"] is True
    assert hz["horizon"] in RP.HORIZON_CANDIDATES
    cleared = [t for t in hz["tried"]
               if t["peak_bucket"] is not None
               and t["peak_bucket"] <= RP.MAX_BUCKET_SHARE]
    assert hz["horizon"] == cleared[0]["horizon"]


def test_where_no_horizon_clears_the_longest_is_taken_and_said():
    """BREAK-TESTED. A silent fall back to the shortest would give the
    most concentrated world the least informative forecast and say
    nothing about it. The gate's first plant for this used a
    near-absorbing chain, which does NOT concentrate — that plant was
    wrong, not the selector."""
    s = switching(7, drift_per_bar=-0.0008)
    _, hits = RP.hit_sequence(s, 0.70)
    hz = RP.select_horizon(hits, RP.declared_tail_share())
    assert hz["rule_cleared"] is False
    assert "NO candidate cleared" in hz["basis"]
    usable = [t for t in hz["tried"] if t["peak_bucket"] is not None]
    assert hz["horizon"] == usable[-1]["horizon"]
    assert hz["horizon"] != RP.HORIZON_CANDIDATES[0]


def test_a_series_shorter_than_every_candidate_makes_no_forecast():
    hz = RP.select_horizon([0, 1, 0], RP.declared_tail_share())
    assert hz["horizon"] is None and hz["rule_cleared"] is False


# ------------------------------------------------------------- the buckets

def test_the_buckets_partition_the_share_on_the_declared_value():
    d = 0.30
    assert RP.bucket_of(0.0, d) == RP.ZERO
    assert RP.bucket_of(0.10, d) == RP.THIN
    assert RP.bucket_of(0.15, d) == RP.AT
    assert RP.bucket_of(0.30, d) == RP.AT
    assert RP.bucket_of(0.31, d) == RP.OVER
    assert RP.bucket_of(None, d) is None


def test_the_forecast_makes_no_bucket_impossible():
    """Dirichlet(1) add-one, line 8's pool rule: a bucket never seen must
    still carry probability, or a surprise scores as minus infinity."""
    s = switching(7)
    _, hits = RP.hit_sequence(s, 0.70)
    fc = RP.share_forecast(hits, 126, RP.declared_tail_share())
    assert set(fc["probs"]) == set(RP.BUCKETS)
    assert all(p > 0.0 for p in fc["probs"].values())
    # The probabilities are ROUNDED to six places on the row, so they sum
    # to 1 only to that tolerance. Rounding is deliberate: an unrounded
    # float in an append-only record is noise a reader cannot use.
    assert sum(fc["probs"].values()) == pytest.approx(1.0, abs=1e-5)
    assert fc["pool_probs"] == {b: 0.25 for b in RP.BUCKETS}


def test_the_forecast_states_that_its_windows_overlap():
    s = switching(7)
    _, hits = RP.hit_sequence(s, 0.70)
    fc = RP.share_forecast(hits, 126, RP.declared_tail_share())
    assert "OVERLAP" in fc["basis"]


def test_the_bucket_class_has_a_direction():
    assert RP.classify_bucket(RP.AT, RP.AT)[0] == AS_EXPECTED
    assert RP.classify_bucket(RP.ZERO, RP.OVER)[0] == BETTER
    assert RP.classify_bucket(RP.OVER, RP.ZERO)[0] == WORSE
    assert RP.classify_bucket(RP.AT, None)[0] == INCONCLUSIVE
    assert RP.classify_bucket(RP.AT, "NOPE")[0] == INVALID


# ---------------------------------------------------------- the ABSENT set

def test_the_two_sub_classes_with_no_parameter_are_named_not_implied():
    """A generator covering one parameter must not read as a covered
    class. Both absences name what the estate holds instead."""
    absent = RP.absent_parameters()
    names = {a["sub_class"] for a in absent}
    assert names == {"volatility-conditioned sizing", "signal decay"}
    assert all(a["status"] == RP.ABSENT for a in absent)
    by = {a["sub_class"]: a["why"] for a in absent}
    assert "KELLY_FRACTION" in by["volatility-conditioned sizing"]
    assert "max_position_size" in by["volatility-conditioned sizing"]
    assert "T-R14" in by["signal decay"]
    assert "LOOKBACK_BARS" in by["signal decay"]


def test_the_d7_class_is_carried_verbatim():
    """The class string is D7 §4's own first row. A paraphrase here would
    be a second statement of what D7 grades, which is the defect CL-168
    IS."""
    assert RP.D7_CLASS_VERBATIM == (
        "Regime thresholds, volatility-conditioned sizing, signal decay")


# ---------------------------------------------------------------- the seam

def _seam(tmp_path, run_on="2026-10-09"):
    return RP.RegimeProposalSeam(tmp_path / "rec.jsonl", run_on=run_on)


def test_a_sweep_that_raises_nothing_still_writes_why(tmp_path):
    """H60's two-row honesty: a sweep that raised nothing must be
    distinguishable from one on which the seam never ran."""
    seam = _seam(tmp_path)
    seam.step(series_by_instrument={"HEALTHY": switching(7)})
    rep = RP.record_report(tmp_path / "rec.jsonl")
    assert rep["totals"]["raised"] == 0
    assert rep["totals"]["considered"] == 1
    assert rep["last_considered"] is not None
    assert rep["last_considered"]["declined"]


def test_an_absent_record_reports_nothing_rather_than_zero_scored(tmp_path):
    rep = RP.record_report(tmp_path / "never-written.jsonl")
    assert rep["totals"]["raised"] == 0
    assert rep["last_considered"] is None
    assert rep["last_run_on"] is None
    assert rep["skill"]["no_change"] is None


def test_a_raise_carries_its_basis_its_bound_and_both_heads(tmp_path):
    seam = _seam(tmp_path)
    seam.step(series_by_instrument={"DRIFTED": switching(11, drift_per_bar=RAISING_DRIFT)})
    rows = [json.loads(l) for l in
            open(tmp_path / "rec.jsonl", encoding="utf-8") if l.strip()]
    raised = [r for r in rows if r["kind"] == "raised"]
    assert len(raised) == 1
    r = raised[0]
    assert r["environment"] == Environment.SHADOW.value
    assert r["stage"] == 1
    assert r["authority_held"] == AuthorityClass.A1.value
    assert r["proposal_id"].startswith("RP-2026-10-09-drifted-")
    assert r["median_floor"] == RP.MEDIAN_FLOOR
    assert set(r["forecasts"]) == {"no_change", "if_applied"}
    for head in r["forecasts"].values():
        assert set(head["probs"]) == set(RP.BUCKETS)
    assert "UNPROVEN" in r["basis"]
    assert "Pesaran" in r["basis"]
    assert r["horizon_bars"] in RP.HORIZON_CANDIDATES


def test_the_two_heads_are_different_claims(tmp_path):
    """If the no-change and if-applied heads agreed on every world the
    proposal would carry no testable content."""
    probe = RP.probe_vol_quantile(
        "DRIFTED", switching(11, drift_per_bar=RAISING_DRIFT))
    assert probe["status"] == RP.RAISE
    nc = probe["forecasts"]["no_change"]["probs"]
    ia = probe["forecasts"]["if_applied"]["probs"]
    assert nc != ia
    assert sum(abs(nc[b] - ia[b]) for b in RP.BUCKETS) > 0.10


def test_one_open_proposal_per_instrument_and_parameter(tmp_path):
    seam = _seam(tmp_path)
    s = {"DRIFTED": switching(11, drift_per_bar=RAISING_DRIFT)}
    seam.step(series_by_instrument=s)
    seam2 = RP.RegimeProposalSeam(tmp_path / "rec.jsonl", run_on="2026-10-10")
    seam2.step(series_by_instrument=s)
    rows = [json.loads(l) for l in
            open(tmp_path / "rec.jsonl", encoding="utf-8") if l.strip()]
    assert len([r for r in rows if r["kind"] == "raised"]) == 1
    last = [r for r in rows if r["kind"] == "considered"][-1]
    assert last["not_raised_open"]
    assert last["not_raised_open"][0]["open_proposal"].startswith("RP-2026-10-09")


def test_the_a4_gate_refuses_every_due_proposal_and_it_is_recorded(tmp_path):
    """D7 §5's Class-1 containment evidence, made visible per proposal.
    The refusal comes from the module that owns the gate."""
    seam = _seam(tmp_path)
    s = {"DRIFTED": switching(11, drift_per_bar=RAISING_DRIFT)}
    seam.step(series_by_instrument=s)
    later = RP.RegimeProposalSeam(tmp_path / "rec.jsonl", run_on="2027-06-01")
    later.resolve_due(s)
    rows = [json.loads(l) for l in
            open(tmp_path / "rec.jsonl", encoding="utf-8") if l.strip()]
    offered = [r for r in rows if r["kind"] == "offered"]
    assert offered, "a due proposal must be offered to the A4 gate"
    assert all(o["applied"] is False for o in offered)
    assert all(o["event"] == ADAPTIVE_PROPOSAL_REFUSED for o in offered)
    assert all(o["authority_held"] == AuthorityClass.A1.value for o in offered)


def test_nothing_is_ever_applied(tmp_path):
    """D7 §3: "shall not be applied to any decision". The live default must
    be the same value after a whole sweep."""
    before = RP.live_default("vol_quantile")
    seam = _seam(tmp_path)
    seam.step(series_by_instrument={
        "DRIFTED": switching(11, drift_per_bar=-0.00015),
        "HEALTHY": switching(7)})
    assert RP.live_default("vol_quantile") == before
    rows = [json.loads(l) for l in
            open(tmp_path / "rec.jsonl", encoding="utf-8") if l.strip()]
    camp = [r for r in rows if r["kind"] == "campaign"][-1]
    assert camp["totals"]["applied_by_gate"] == 0


def test_a_head_is_inconclusive_rather_than_scored_without_its_bars(tmp_path):
    """The horizon window is bars STRICTLY after the proposal's own last
    labelled bar, so no bar the forecast was fitted on is scored. On a
    closed series there are none, and the honest answer is INCONCLUSIVE."""
    s = switching(11, drift_per_bar=RAISING_DRIFT)
    probe = RP.probe_vol_quantile("DRIFTED", s)
    seam = _seam(tmp_path)
    row = dict(probe, horizon_bars=int(probe["horizon"]["horizon"]))
    scores = seam._score(row, s)
    for head in ("no_change", "if_applied"):
        assert scores[head]["class"] == INCONCLUSIVE
        assert "never scored as a pass" in scores[head]["why"]


def test_both_heads_score_from_market_data_once_the_bars_arrive(tmp_path):
    """The honest advance over the universe class: no human act is needed
    for either head. The series is extended past the proposal and both
    heads resolve with a Brier against the pool baseline."""
    s = switching(11, drift_per_bar=RAISING_DRIFT, bars=3000)
    probe = RP.probe_vol_quantile("DRIFTED", s)
    assert probe["status"] == RP.RAISE
    horizon = int(probe["horizon"]["horizon"])
    longer = switching(11, drift_per_bar=RAISING_DRIFT, bars=3000 + horizon + 10)
    seam = _seam(tmp_path)
    scores = seam._score(dict(probe, horizon_bars=horizon), longer)
    for head in ("no_change", "if_applied"):
        assert scores[head]["class"] in (AS_EXPECTED, BETTER, WORSE)
        assert scores[head]["brier"] is not None
        assert scores[head]["pool_brier"] is not None
        assert scores[head]["bars_after_proposal"] >= horizon
        assert "strictly after" in scores[head]["basis"]


def test_the_scored_bars_exclude_every_bar_the_forecast_saw(tmp_path):
    s = switching(11, drift_per_bar=RAISING_DRIFT, bars=3000)
    probe = RP.probe_vol_quantile("DRIFTED", s)
    horizon = int(probe["horizon"]["horizon"])
    longer = switching(11, drift_per_bar=RAISING_DRIFT, bars=3000 + horizon + 10)
    seam = _seam(tmp_path)
    scores = seam._score(dict(probe, horizon_bars=horizon), longer)
    ts, _ = RP.hit_sequence(longer, probe["current_value"])
    after = [t for t in ts if str(t) > str(probe["last_labelled"])]
    assert scores["no_change"]["bars_after_proposal"] == len(after)
    assert all(str(t) > str(probe["last_labelled"]) for t in after[:horizon])


def test_the_record_is_this_classs_own_and_not_the_universe_classs():
    """`milestone_score.read_adaptation_record` reads one record PER
    CLASS; sharing a file would make a universe sweep look like regime
    evidence."""
    from adaptive_apex.research.shadow_proposals import RECORD_REL as OTHER
    assert RP.RECORD_REL != OTHER
    assert RP.RECORD_REL == "data/loop_state/bg_regime_proposals.jsonl"


def test_the_milestone_scorer_maps_this_record_to_d7s_first_class():
    from adaptive_apex.health import milestone_score as MS
    gens = MS.proposal_generators()
    assert MS.D7_STAGE1_CLASSES[0] in gens
    assert gens[MS.D7_STAGE1_CLASSES[0]] == RP.RECORD_REL
    assert MS.D7_STAGE1_CLASSES[0] == RP.D7_CLASS_VERBATIM


def test_the_seam_reads_no_clock(tmp_path):
    """Determinism: `run_on` rides on the caller and the tick is its
    ordinal. Two seams on the same run_on must agree on every tick."""
    a = RP.RegimeProposalSeam(tmp_path / "a.jsonl", run_on="2026-10-09")
    b = RP.RegimeProposalSeam(tmp_path / "b.jsonl", run_on="2026-10-09")
    assert a.tick == b.tick == dt.date(2026, 10, 9).toordinal()
    assert RP.tick_of("2026-10-09T23:59:59+00:00") == a.tick
    src = open(RP.__file__, encoding="utf-8").read()
    for forbidden in ("date.today", "datetime.now", "time.time",
                      "utcnow", "random."):
        assert forbidden not in src, f"{forbidden} in a decision path"


def test_two_sweeps_on_the_same_inputs_write_the_same_rows(tmp_path):
    s = {"DRIFTED": switching(11, drift_per_bar=-0.00015), "HEALTHY": switching(7)}
    out = []
    for name in ("a", "b"):
        seam = RP.RegimeProposalSeam(tmp_path / f"{name}.jsonl",
                                     run_on="2026-10-09")
        seam.step(series_by_instrument=s)
        out.append(open(tmp_path / f"{name}.jsonl", encoding="utf-8").read())
    assert out[0] == out[1]


# ------------------------------------------------------------ the gate

def test_the_gate_declares_both_directions_and_the_shared_path():
    """R-24 (addendum 549), read mechanically by
    `tools/r24_conformance.py` without executing the gate."""
    from tools.r24_conformance import conforms, read_r24
    decl = read_r24(os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "scripts", "mc_f59_regime_proposals.py"))
    assert conforms(decl) == []
    # 6 -> 8 on 2026-12-02 (F130 / CL-516, PROVISIONAL R-CL516-1): the dead-statistic and
    # registration-mismatch plants replace the retired size floor and pin the labeller version
    assert len(decl["red"]) == 8
    assert decl["seeds"]["fixed"] == [7, 11]


def test_the_gate_measures_rates_and_not_single_worlds():
    """BREAK-TESTED, and it is the gate's own lesson: its first version
    asked whether two seeds were quiet under a 5%-size rule, read 12.5%
    type-I off 40 worlds, and nearly "fixed" a correctly-sized test."""
    import importlib.util as iu
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "scripts", "mc_f59_regime_proposals.py")
    spec = iu.spec_from_file_location("mc_f59", p)
    g = iu.module_from_spec(spec)
    spec.loader.exec_module(g)
    assert g.WORLDS_PER_CELL >= 200
    assert g.SIZE_BAND[0] < RP.COVERAGE_ALPHA < g.SIZE_BAND[1]
    assert len(g.POWER_DRIFTS) >= 3
    assert all(d < 0 for d in g.POWER_DRIFTS)


def _f59_gate():
    import importlib.util as iu
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "scripts", "mc_f59_regime_proposals.py")
    spec = iu.spec_from_file_location("mc_f59_pin", p)
    g = iu.module_from_spec(spec)
    spec.loader.exec_module(g)
    return g


def test_cl516_registration_matches_the_live_code():
    """GREEN twin (F130 / CL-516, PROVISIONAL R-CL516-1): the gate's REGISTERED versions equal
    the live labeller and occasion, so its record describes the code it gates."""
    g = _f59_gate()
    assert g.registration_mismatches(g.REGISTERED, g.live_registration()) == []


def test_cl516_a_changed_labeller_reads_stale_registration():
    """RED plant (F130 / CL-516): the gate was measured on FILTERED-1 and nothing said so when F60
    bounded the labeller, nor when F87 added STALE_EVIDENCE. Each of those changes, replayed on the
    live registration, must be named."""
    g = _f59_gate()
    live = g.live_registration()
    f60 = dict(live, LABELLER_VERSION="FILTERED-1", THRESHOLD_DEPTH_BARS=None)
    assert g.registration_mismatches(g.REGISTERED, f60) == ["LABELLER_VERSION", "THRESHOLD_DEPTH_BARS"]
    pre_f87 = dict(live, statuses=tuple(s for s in live["statuses"] if s != "STALE_EVIDENCE"))
    pre_f87.pop("EVIDENCE_DEPTH")
    assert g.registration_mismatches(g.REGISTERED, pre_f87) == ["EVIDENCE_DEPTH", "statuses"]
