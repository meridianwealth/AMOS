"""F15 PREMIUM-AND-BUCKET-ROUTE (CL-46, CL-74, CL-75): the bucket verdict, the
hold route, the quota member, and the loop's premium stage.

Every store is a temporary path; nothing here reads or writes a live store."""
from __future__ import annotations

import json
import math
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest

from adaptive_apex.prospecting import presence as pr
from adaptive_apex.research import bucket_verdict as bv
from adaptive_apex.research import creation_route as cr
from adaptive_apex.research import hold_route as hr
from adaptive_apex.research.premium_stage import PremiumStage
from adaptive_apex.research.trial_registry import read

REPO = Path(__file__).resolve().parents[1]


def _bucket(cls, *, N=6, n=1500, sr=1.6, rho=0.3, seed=1):
    rng = np.random.default_rng(seed)
    F = rng.standard_normal(n)
    E = rng.standard_normal((N, n))
    R = math.sqrt(rho) * F + math.sqrt(1 - rho) * E
    drift = np.zeros(N)
    vf = math.sqrt(rho + (1 - rho) / N)
    s0 = sr * vf
    if cls == "WIDE":
        drift[:] = s0
    elif cls == "ONE":
        drift[2] = s0 * N
    elif cls == "HALF":
        drift[: N // 2] = s0 * N / (N // 2)
    return R + (drift / math.sqrt(252))[:, None]


NAMES6 = [f"M{i}" for i in range(6)]


# ------------------------------------------------------------ bucket verdict
def test_a_bucket_wide_premium_reads_bucket_wide_and_nominates_the_basket():
    r = bv.read(_bucket("WIDE"), NAMES6, seed=3)
    assert r.verdict == bv.BUCKET_WIDE
    assert r.nomination.kind == bv.NOMINATE_BASKET
    assert r.nomination.route == cr.BUCKET_VERDICT
    assert r.nomination.members == tuple(NAMES6)


def test_a_one_name_bucket_reads_single_name_and_nominates_that_member():
    r = bv.read(_bucket("ONE"), NAMES6, seed=3)
    assert r.verdict == bv.SINGLE_NAME
    assert r.loo_member == "M2" and r.nomination.members == ("M2",)
    assert r.loo_ratio < bv.LOO_BAR


def test_a_half_bucket_reads_mixed_and_nominates_nothing():
    r = bv.read(_bucket("HALF", sr=2.0), NAMES6, seed=3)
    assert r.verdict == bv.MIXED and r.nomination is None


def test_a_null_bucket_has_no_edge_and_nominates_nothing():
    r = bv.read(_bucket("NULL"), NAMES6, seed=3)
    assert r.verdict == bv.NO_EDGE and r.nomination is None


def test_below_the_declared_domain_every_verdict_is_unmeasured():
    r = bv.read(_bucket("ONE", n=bv.MIN_BARS - 1), NAMES6, seed=3)
    assert r.verdict == bv.UNMEASURED and r.nomination is None
    assert str(bv.MIN_BARS) in r.reason


def test_the_verdict_refuses_a_matrix_it_cannot_read():
    with pytest.raises(bv.BucketVerdictMisuse):
        bv.read(np.zeros((1, 900)), ["only"], seed=1)
    with pytest.raises(bv.BucketVerdictMisuse):
        bv.read(_bucket("WIDE"), NAMES6[:5], seed=1)


def test_the_loo_ratio_leaves_out_the_top_mean_member_not_a_random_one():
    R = _bucket("ONE")
    assert bv.loo_ratio(R)[1] == int(np.argmax(R.mean(1))) == 2


def test_hotelling_is_undefined_below_its_degrees_of_freedom_and_dispersion_is_not():
    R = _bucket("WIDE", N=40, n=60)
    assert bv.hotelling_p(R) is None
    p = bv.dispersion_p(R, seed=11)
    assert p is not None and 0 < p <= 1
    assert bv.dispersion_p(R, seed=11) == p        # seeded, deterministic
    name, p2 = bv.equal_means_p(R, seed=11, test=bv.HOTELLING)
    assert name == bv.DISPERSION and p2 == p        # the fallback is named


def test_the_enb_reading_is_between_one_and_n():
    e = bv.enb(_bucket("WIDE"))
    assert 1.0 <= e <= 6.0


def test_the_module_carries_the_pre_registered_decisions():
    # MC-1 / MC-2 / MC-3 rules R-A, R-B, R-D, R-F (scripts/mc_f15_premium_bucket_route.py)
    assert bv.EQUAL_MEANS_TEST == bv.HOTELLING
    assert bv.LOO_BAR == 0.5 and bv.MIN_BARS == 750
    assert hr.NOMINATOR in hr.NOMINATORS
    assert pr.QUOTA_POLICY == "FEWEST"


# ------------------------------------------------------------ hold route
def test_the_hold_nominator_reads_only_the_window_it_is_given():
    rng = np.random.default_rng(5)
    strong = rng.standard_normal(1500) * 0.01 + 0.01 * 1.5 / math.sqrt(252)
    null = rng.standard_normal(1500) * 0.01
    assert hr.nominate_hold(strong, nominator=hr.N1)[0]
    assert not hr.nominate_hold(null - 0.0005, nominator=hr.N1)[0]
    with pytest.raises(hr.HoldRouteMisuse):
        hr.nominate_hold(strong, nominator=hr.N2)
    assert hr.nominate_hold(strong, nominator=hr.N2, timing_dev_sharpe=-1.0)[0]
    with pytest.raises(hr.HoldRouteMisuse):
        hr.nominate_hold(strong, nominator="holdout")


def test_spot_fx_is_refused_by_name_and_equity_and_crypto_are_admitted():
    assert hr.admissible_class(hr.EQUITY)[0] and hr.admissible_class(hr.CRYPTO)[0]
    ok, why = hr.admissible_class(hr.FX)
    assert not ok and "carry" in why and "533 R1" in why


def test_hold_returns_charge_one_round_trip_half_at_each_end():
    series = [("2026-01-01", 100.0), ("2026-01-02", 101.0), ("2026-01-03", 102.0)]
    out = hr.hold_returns(series, round_trip_cost=0.002)
    assert out[0][1] == pytest.approx(math.log(1.01) - 0.001)
    assert out[-1][1] == pytest.approx(math.log(102 / 101) - 0.001)


def test_a_nomination_is_one_trial_by_its_route_and_never_twice(tmp_path):
    pool = tmp_path / "pool.jsonl"
    n = hr.register_nomination(pool, instrument="AAPL.US", bar_size="1d",
                               on="2026-10-26", route=cr.HOLD_PREMIUM,
                               dev_psr=0.97, basis="test")
    assert n.trial_id == "HOLD-AAPL.US-1d"
    row = [t for t in read(pool) if t.trial_id == n.trial_id][0]
    assert row.route == cr.HOLD_PREMIUM and row.family == hr.FAMILY
    assert hr.register_nomination(pool, instrument="AAPL.US", bar_size="1d",
                                  on="2026-10-27", route=cr.BUCKET_VERDICT,
                                  dev_psr=0.99, basis="again") is None
    with pytest.raises(cr.RouteRefused):
        hr.register_nomination(pool, instrument="X", bar_size="1d", on="2026-10-26",
                               route=cr.RE_ENTRY, dev_psr=1.0, basis="shut")
    assert cr.fold_pool(pool)                       # folds by the route FIELD


def test_the_hold_judge_records_vacuous_doors_with_their_reasons():
    rng = np.random.default_rng(9)
    x = rng.standard_normal(2000) * 0.01 + 0.01 * 1.5 / math.sqrt(252)
    out = hr.judge_hold(x[:1500], x[1500:], effective_trials=10,
                        trial_sr_variance=0.0004, seed=1, round_trip_cost=0.002)
    assert out["family"] == hr.FAMILY and isinstance(out["final_pass"], bool)
    reasons = " ".join(out["g1_door_reasons"].values())
    assert "vacuous" in reasons and "2026-08-28" in reasons


# ------------------------------------------------------------ CL-46 quota member
def test_quota_state_reads_p_r33s_decisive_bars():
    assert pr.quota_state(0, 0) == pr.UNDECIDED
    assert pr.quota_state(3, 3) == pr.STATE_PRESENT     # (1+3)/(2+3) = 0.8
    assert pr.quota_state(0, 3) == pr.STATE_ABSENT      # 1/5 = 0.2
    assert pr.quota_state(1, 2) == pr.UNDECIDED


def test_the_quota_look_goes_to_the_least_looked_undecided_member():
    cands = [("A", 3, 3), ("B", 1, 3), ("C", 0, 1), ("D", 0, 1)]
    assert pr.choose_quota_member(cands, policy="FEWEST") == "C"   # A settled; C before D
    assert pr.choose_quota_member([("A", 3, 3), ("Z", 0, 3)]) is None
    with pytest.raises(pr.PresenceMisuse):
        pr.choose_quota_member(cands, policy="SWEEP")


def test_member_presence_reads_a_never_looked_member_as_undecided():
    rec = pr.PresenceRecord(family="trend", instrument="A", present=True, n_hits=3,
                            n_attempts=3, first_attempt_on="2026-10-01",
                            last_attempt_on="2026-10-02", data_snapshot_hash="h",
                            tier="recut", statistic_basis="screen-station recut")
    rows = pr.member_presence([rec], family="trend", members=["A", "B"])
    assert rows == [("A", 3, 3, pr.STATE_PRESENT), ("B", 0, 0, pr.UNDECIDED)]


# ------------------------------------------------------------ the stage
def _series(seed, n=1600, sr=1.8, start=date(2019, 1, 1)):
    rng = np.random.default_rng(seed)
    r = rng.standard_normal(n) * 0.02 + 0.02 * sr / math.sqrt(252)
    px = 100 * np.exp(np.cumsum(r))
    days = [(start + timedelta(days=i)).isoformat() for i in range(n)]
    return list(zip(days, px.tolist()))


def _stage(tmp_path, bucket_of=None, classes=None):
    classes = classes or {}
    return PremiumStage(pool_path=tmp_path / "pool.jsonl",
                        passes_path=tmp_path / "passes.jsonl",
                        failures_path=tmp_path / "failures.jsonl",
                        bucket_record=tmp_path / "buckets.jsonl",
                        run_on="2026-10-26", seed=7, bucket_of=bucket_of or {},
                        cut_version="ebkt-test", log=lambda s: None,
                        asset_class_of=lambda s: classes.get(s, hr.CRYPTO))


def test_the_stage_screens_once_registers_before_looking_and_writes_a_tester_row(tmp_path):
    from adaptive_apex.testing.intake import verify
    s = _series(1)
    labels = {d: "calm" for d, _ in s}
    st = _stage(tmp_path)
    st.observe(sym="AAA-USD.CC", interval="1d", series=s, labels=labels, cost=0.002)
    ids = {t.trial_id: t for t in read(tmp_path / "pool.jsonl")}
    scr = ids["HOLD-SCREEN-AAA-USD.CC-1d"]
    # the planted premium (annual Sharpe 1.8 over 1,600 bars) is nominated and
    # passes: measured, not assumed (dev PSR 0.98, judge PASSED)
    assert scr.is_resolved and "nominate=True" in scr.result_summary
    nom = ids["HOLD-AAA-USD.CC-1d"]
    assert nom.route == cr.HOLD_PREMIUM and nom.is_resolved
    row = json.loads((tmp_path / "passes.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert row["route"] == cr.HOLD_PREMIUM and row["family"] == "buy_and_hold"
    assert row["final_pass"] is True and row["nominator"] == hr.NOMINATOR
    v = verify(row, pool_path=tmp_path / "pool.jsonl",
               passes_path=tmp_path / "passes.jsonl", verified_on="2026-10-26")
    assert v.family == "buy_and_hold" and v.instrument == "AAA-USD.CC"
    st2 = _stage(tmp_path)
    st2.observe(sym="AAA-USD.CC", interval="1d", series=s, labels=labels, cost=0.002)
    assert st2.counts["already_screened"] == 1 and st2.counts["screened"] == 0


def test_the_stage_refuses_fx_and_ignores_intraday(tmp_path):
    s = _series(2)
    labels = {d: "calm" for d, _ in s}
    st = _stage(tmp_path, classes={"EURUSD.FOREX": hr.FX})
    assert "carry" in st.observe(sym="EURUSD.FOREX", interval="1d", series=s,
                                 labels=labels, cost=0.0)["refused"]
    assert st.observe(sym="AAA-USD.CC", interval="1h", series=s, labels=labels,
                      cost=0.0) is None
    assert not (tmp_path / "pool.jsonl").exists()


def test_sweep_end_reads_a_bucket_per_asset_class_and_never_feeds_a_basket_to_the_tester(tmp_path):
    members = ["A-USD.CC", "B-USD.CC", "C-USD.CC", "D.US"]
    st = _stage(tmp_path, bucket_of={m: "ebkt-001" for m in members},
                classes={"D.US": hr.EQUITY})
    for i, m in enumerate(members):
        s = _series(10 + i, sr=1.2)
        st.observe(sym=m, interval="1d", series=s, labels={d: "x" for d, _ in s},
                   cost=0.001)
    assert set(st.groups()) == {("ebkt-001", hr.CRYPTO)}   # 1 equity < 3 members
    rows = st.sweep_end()
    assert len(rows) == 1 and rows[0]["asset_class"] == hr.CRYPTO
    assert rows[0]["verdict"] in bv.VERDICTS and rows[0]["n_members"] == 3
    rec = [json.loads(x) for x in (tmp_path / "buckets.jsonl").read_text(
        encoding="utf-8").splitlines()]
    assert rec[0]["kind"] == "verdict" and rec[0]["trial_id"].startswith("BUCKET-SCREEN-")
    ids = {t.trial_id for t in read(tmp_path / "pool.jsonl")}
    assert "BUCKET-SCREEN-EBKT-001-CRYPTO-EBKT-TEST-1D" in ids
    # ~~a BASKET: row never reaches the pass ledger~~ — struck 2026-12-03 by F115 / CL-401
    # (R-CL401-1, RULED, addendum 1588): a basket's final pass enters it, with its members as
    # `instruments`, which is how the tester's intake sees it as a basket and not one name.
    if (tmp_path / "passes.jsonl").exists():
        for line in (tmp_path / "passes.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["instrument"].startswith("BASKET:"):
                assert len(row["instruments"]) >= 3 and row["final_pass"]
    assert st.sweep_end() == []                             # one look per cut version


def test_the_loop_calls_the_stage_and_the_quota_member():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert "_PREMIUM.observe(" in src and "_PREMIUM.sweep_end()" in src
    assert "_QUOTA_MEMBER.get(_qkey, sym) == sym" in src
    assert "choose_quota_member" in src


# ------------------------------------------------------------ CL-744
def _bucket_sweep(tmp_path, n):
    """One sweep of three crypto members of n bars each over the SAME pool."""
    members = ["A-USD.CC", "B-USD.CC", "C-USD.CC"]
    st = _stage(tmp_path, bucket_of={m: "ebkt-001" for m in members})
    for i, m in enumerate(members):
        s = _series(10 + i, n=n, sr=1.2)
        st.observe(sym=m, interval="1d", series=s, labels={d: "x" for d, _ in s},
                   cost=0.001)
    return st, st.sweep_end()


def test_cl744_plant_a_bucket_below_the_domain_is_read_once_it_enters_it(tmp_path):
    """RED on HEAD: a sweep below the 750-bar domain spent the bucket's one
    screen for the cut, so the later in-domain sweep read nothing."""
    _, first = _bucket_sweep(tmp_path, n=900)                 # dev ~674 bars
    assert all(r["verdict"] == bv.UNMEASURED for r in first)
    _, second = _bucket_sweep(tmp_path, n=1200)               # dev ~899 bars
    verdicts = [r for r in second if r["kind"] == "verdict"]
    assert len(verdicts) == 1 and verdicts[0]["verdict"] != bv.UNMEASURED
    assert verdicts[0]["dev_bars"] >= bv.MIN_BARS


def test_cl744_twin_an_in_domain_bucket_is_still_read_once_per_cut(tmp_path):
    """GREEN on HEAD and after: a look IN the domain stays once per cut."""
    _, first = _bucket_sweep(tmp_path, n=1200)
    assert [r["verdict"] != bv.UNMEASURED for r in first if r["kind"] == "verdict"] == [True]
    _, second = _bucket_sweep(tmp_path, n=1600)
    assert [r for r in second if r["kind"] == "verdict"] == []


def test_cl744_a_below_domain_sweep_registers_no_trial_and_records_the_wait(tmp_path):
    _, rows = _bucket_sweep(tmp_path, n=900)
    assert [r["kind"] for r in rows] == ["domain_wait"]
    assert rows[0]["trial_id"] is None and rows[0]["dev_bars"] < bv.MIN_BARS
    pool = tmp_path / "pool.jsonl"
    ids = {t.trial_id for t in read(pool)} if pool.exists() else set()
    assert not any(i.startswith("BUCKET-SCREEN-") for i in ids)


def test_cl744_a_legacy_below_domain_spend_gets_one_successor_look(tmp_path):
    """The live pool's shape of 2026-10-29: the screen id registered and
    resolved UNMEASURED below the domain. The in-domain look takes the
    successor id once; the legacy trial stays counted."""
    from adaptive_apex.research.trial_registry import Trial, TrialType, register, resolve
    sid = "BUCKET-SCREEN-EBKT-001-CRYPTO-EBKT-TEST-1D"
    pool = tmp_path / "pool.jsonl"
    register(pool, Trial(trial_id=sid, date="2026-10-29", trial_type=TrialType.EPISODE,
                         instrument_bar_size="ebkt-001:crypto 1d",
                         basis="the live pool shape of 2026-10-29, a screen spent below the domain"))
    resolve(pool, sid, date="2026-10-29", result_summary=(
        "bucket verdict UNMEASURED; 674 bars is below the verdict's domain of "
        "750: a single-name bucket is not told apart there"))
    _, rows = _bucket_sweep(tmp_path, n=1200)
    v = [r for r in rows if r["kind"] == "verdict"]
    assert len(v) == 1 and v[0]["trial_id"] == sid + "-INDOMAIN"
    assert {t.trial_id for t in read(pool)} >= {sid, sid + "-INDOMAIN"}
    _, again = _bucket_sweep(tmp_path, n=1600)
    assert [r for r in again if r["kind"] == "verdict"] == []


def test_cl744_an_in_domain_unmeasured_reading_is_a_spent_look(tmp_path):
    """Only a reading BELOW the domain is not a look; any other resolved
    screen keeps the id spent."""
    from adaptive_apex.research.trial_registry import Trial, TrialType, register, resolve
    sid = "BUCKET-SCREEN-EBKT-001-CRYPTO-EBKT-TEST-1D"
    pool = tmp_path / "pool.jsonl"
    register(pool, Trial(trial_id=sid, date="2026-10-29", trial_type=TrialType.EPISODE,
                         instrument_bar_size="ebkt-001:crypto 1d",
                         basis="the live pool shape of 2026-10-29, a screen spent below the domain"))
    resolve(pool, sid, date="2026-10-29", result_summary="bucket verdict NO_EDGE; x")
    _, rows = _bucket_sweep(tmp_path, n=1200)
    assert [r for r in rows if r["kind"] == "verdict"] == []
