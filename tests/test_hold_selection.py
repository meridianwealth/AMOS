"""F15 / CL-481 — a hold verdict chosen with hindsight stands as a record and
does not nominate (`adaptive_apex/research/hold_selection.py`, R-CL481-1).
The gate is `scripts/mc_cl481_hold_selection.py`; the measurement that decided
the ruling is `research/R-CL481-hold-selection.md` section 3."""
from __future__ import annotations

import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import hold_selection as hs  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh_cache():
    hs._ADMISSIONS.clear()
    yield
    hs._ADMISSIONS.clear()


def _snap(root: Path, on: str, nodes):
    d = root / "data" / "prospecting"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"universe_u-{on}.json").write_text(
        json.dumps({"taken_on": on, "nodes": nodes}), encoding="utf-8")


def _hold(inst, holdout_first, **kw):
    return dict({"strategy_id": f"HOLD-{inst}-1d", "family": "buy_and_hold",
                 "instrument": inst, "holdout_first": holdout_first}, **kw)


# ------------------------------------------------------------ the reading
def test_a_selection_after_the_holdout_began_is_hindsight_and_on_or_before_is_point_in_time():
    late = hs.classify("A", "2017-11-13", admitted_on="2026-09-01")
    same = hs.classify("A", "2026-09-01", admitted_on="2026-09-01")
    early = hs.classify("A", "2027-01-04", admitted_on="2026-09-01")
    assert late.basis == hs.HINDSIGHT and "after its holdout began" in late.reason
    assert same.basis == hs.POINT_IN_TIME and early.basis == hs.POINT_IN_TIME


def test_an_undated_selection_or_an_undated_holdout_is_hindsight_never_point_in_time():
    assert hs.classify("A", "2017-11-13", admitted_on=None).basis == hs.HINDSIGHT
    assert hs.classify("A", None, admitted_on="2026-09-01").basis == hs.HINDSIGHT
    with pytest.raises(hs.HoldSelectionMisuse):
        hs.classify("", "2017-11-13", admitted_on="2026-09-01")


def test_admission_is_the_first_record_under_either_the_venue_or_the_research_symbol(tmp_path):
    _snap(tmp_path, "2026-09-05", [{"instrument": "BTC-USD",
                                    "catalogue": {"research_symbol": "BTC-USD.CC"}}])
    _snap(tmp_path, "2026-09-01", [{"instrument": "AAPL.US"}])
    _snap(tmp_path, "2026-09-02", [{"instrument": "AAPL.US"}, {"instrument": "BTC-USD"}])
    (tmp_path / "data" / "prospecting" / "universe_u-2026-09-03.json").write_text(
        "{torn", encoding="utf-8")
    adm = hs.admission_dates(str(tmp_path))
    assert adm["AAPL.US"] == "2026-09-01"
    assert adm["BTC-USD"] == "2026-09-02" and adm["BTC-USD.CC"] == "2026-09-05"
    assert "ZZZ.US" not in adm


# ------------------------------------------------------------ the hold
def test_a_hindsight_single_name_hold_is_held_and_its_point_in_time_twin_is_not(tmp_path):
    _snap(tmp_path, "2026-09-01", [{"instrument": "AAPL.US"}])
    late = hs.nomination_hold(_hold("AAPL.US", "2017-11-13"), root=str(tmp_path))
    twin = hs.nomination_hold(_hold("AAPL.US", "2027-01-04"), root=str(tmp_path))
    assert late and late.startswith(hs.HOLD_WAIT)
    assert twin is None


def test_only_single_name_holds_are_read_timing_families_and_baskets_are_never_held(tmp_path):
    assert hs.nomination_hold({"family": "ma_crossover", "instrument": "AAPL.US",
                               "holdout_first": "2017-11-13"}, root=str(tmp_path)) is None
    basket = _hold("BASKET:b:equity", "2017-11-13", members=["A.US", "B.US"])
    assert hs.nomination_hold(basket, root=str(tmp_path)) is None


def test_a_recorded_basis_is_read_as_written_and_an_unrecorded_row_is_derived(tmp_path):
    _snap(tmp_path, "2026-09-01", [{"instrument": "AAPL.US"}])
    recorded = _hold("AAPL.US", "2017-11-13", hold_selection=hs.POINT_IN_TIME)
    assert hs.nomination_hold(recorded, root=str(tmp_path)) is None
    assert hs.row_reading(_hold("AAPL.US", "2017-11-13"), root=str(tmp_path)).basis == hs.HINDSIGHT


def test_reverting_the_ruling_is_one_constant(tmp_path, monkeypatch):
    monkeypatch.setattr(hs, "HINDSIGHT_NOMINATES", True)
    assert hs.nomination_hold(_hold("NEVER.US", "2017-11-13"), root=str(tmp_path)) is None


def test_a_basket_is_point_in_time_only_if_every_member_is(tmp_path):
    _snap(tmp_path, "2015-01-02", [{"instrument": "A.US"}])
    _snap(tmp_path, "2026-09-01", [{"instrument": "A.US"}, {"instrument": "B.US"}])
    assert hs.read_basket(["A.US"], "2017-01-03", root=str(tmp_path)).basis == hs.POINT_IN_TIME
    mixed = hs.read_basket(["A.US", "B.US"], "2017-01-03", root=str(tmp_path))
    assert mixed.basis == hs.HINDSIGHT and "1 of 2" in mixed.reason


# ------------------------------------------------------------ the wiring
def test_the_forward_stage_intake_holds_a_hindsight_hold_before_asking_screening(tmp_path, monkeypatch):
    from adaptive_apex.testing import forward_holds as fh
    _snap(tmp_path, "2026-09-01", [{"instrument": "AAPL.US"}])
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "void_evidence.yaml").write_text("voided: []\n", encoding="utf-8")
    asked = []

    class _Pass:
        testing_held, testing_allowed, status, source = False, True, "PASS", "planted"

    monkeypatch.setattr(fh, "screening_of", lambda inst, root=".": asked.append(inst) or _Pass())
    late = fh.hold_reason(_hold("AAPL.US", "2017-11-13"), root=str(tmp_path))
    assert late and hs.HOLD_WAIT in late and asked == []
    assert fh.hold_reason(_hold("AAPL.US", "2027-01-04"), root=str(tmp_path)) is None
    assert asked == ["AAPL.US"]


def _series(seed, n=1600, sr=1.8, start=date(2019, 1, 1)):
    rng = np.random.default_rng(seed)
    r = rng.standard_normal(n) * 0.02 + 0.02 * sr / math.sqrt(252)
    px = 100 * np.exp(np.cumsum(r))
    days = [(start + timedelta(days=i)).isoformat() for i in range(n)]
    return list(zip(days, px.tolist()))


def test_the_premium_stage_records_the_selection_on_every_judged_hold_row(tmp_path):
    from adaptive_apex.research import hold_route as hr
    from adaptive_apex.research.premium_stage import PremiumStage
    st = PremiumStage(pool_path=tmp_path / "pool.jsonl", passes_path=tmp_path / "passes.jsonl",
                      failures_path=tmp_path / "failures.jsonl",
                      bucket_record=tmp_path / "buckets.jsonl", run_on="2026-11-02", seed=7,
                      bucket_of={}, cut_version="t", log=lambda s: None,
                      asset_class_of=lambda s: hr.CRYPTO)
    s = _series(1)
    st.observe(sym="NEVERLISTED-USD.CC", interval="1d", series=s,
               labels={d: "calm" for d, _ in s}, cost=0.002)
    rows = [json.loads(l) for p in ("passes.jsonl", "failures.jsonl")
            if (tmp_path / p).exists()
            for l in (tmp_path / p).read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(rows) == 1
    row = rows[0]
    # never in any universe record: undated, so HINDSIGHT, named (fail-closed)
    assert row["hold_selection"] == hs.HINDSIGHT
    assert row["hold_admitted_on"] is None and row["hold_selection_version"] == hs.VERSION
    assert "no dated universe record" in row["hold_selection_reason"]
    assert row["final_pass"] is True        # the verdict stands as written


def test_the_live_pass_ledger_holds_every_hold_pass_written_before_this_fold():
    """Measured 2026-11-02: the 34 hold-premium passes of 2026-10-29 were all
    admitted after their holdouts began. They carry no recorded basis and are
    read from their own instrument and holdout start, never assumed clean."""
    path = REPO / "data" / "loop_state" / "bg_passes.jsonl"
    if not path.exists():
        pytest.skip("no live pass ledger in this tree")
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    holds = [r for r in rows if r.get("family") == "buy_and_hold" and not r.get("members")]
    held = [r for r in holds if hs.nomination_hold(r)]
    timing = [r for r in rows if r.get("family") != "buy_and_hold" and hs.nomination_hold(r)]
    assert timing == []
    assert len(held) == sum(1 for r in holds
                            if hs.row_reading(r).basis == hs.HINDSIGHT)
