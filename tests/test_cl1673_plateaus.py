"""F01 / CL-1673 — McLean-Pontiff's three plateaus formed on a judged row where a paper's
SAMPLE is on record, and a stated absence everywhere else.

Plants are RED on the tree before the build (no citation carries a sample period, and
`plateau_reading` takes no dated returns); twins hold the absences that must not move.
Basis: research/R-CL1673-decay-plateaus.md.
"""
from __future__ import annotations

import datetime as _dt


def _days(start: str, n: int, ret):
    d0 = _dt.date.fromisoformat(start)
    return [((d0 + _dt.timedelta(days=i)).isoformat(), ret(i)) for i in range(n)]


def _crypto_dev():
    # 2016-06-01 .. 2024-12-31: pre-sample, in-sample (2017-03-01..2022-03-01),
    # out-of-sample (2022-03-02..2022-09-30) and post-publication (2022-10-01..).
    rows = _days("2016-06-01", 3136, lambda i: 0.0)
    out = []
    for d, _ in rows:
        if d < "2017-03-01":
            r = 0.05
        elif d <= "2022-03-01":
            r = 0.004
        elif d <= "2022-09-30":
            r = 0.002
        else:
            r = 0.001
        out.append((d, r))
    return out


# ------------------------------------------------------------------ the store

def test_plant_the_crypto_volume_citation_carries_its_read_sample():
    from adaptive_apex.research import uu_finder as uu
    b = [c for c in uu.PUBLISHED_EFFECTS["VOLUME"].citations if c.authors.startswith("Bianchi")]
    assert len(b) == 1
    c = b[0]
    assert (c.sample_start, c.sample_end, c.sample_market) == ("2017-03-01", "2022-03-01", "crypto")
    assert c.sample_end < c.published_on


def test_twin_unread_papers_carry_no_sample():
    """Lo & MacKinlay, Hou and Llorente et al. were NOT read in full (sources note): no sample."""
    from adaptive_apex.research import uu_finder as uu
    for eff in uu.PUBLISHED_EFFECTS.values():
        for c in eff.citations:
            if not c.authors.startswith("Bianchi"):
                assert (c.sample_start, c.sample_end, c.sample_market) == ("", "", "")


# ------------------------------------------------------------------ the reading

def test_plant_plateaus_form_on_a_crypto_volume_spike_row():
    from adaptive_apex.research import validation_shadow as vs
    p = vs.plateau_reading("volume_spike", "DOGE-USD.CC", _crypto_dev())
    assert p["formed"] is True
    assert p["citation"].startswith("Bianchi, Babiak & Dickerson (2022)")
    assert p["boundaries"] == {"sample_start": "2017-03-01", "sample_end": "2022-03-01",
                               "published_on": "2022-09-30"}
    assert abs(p["in_sample_mean"] - 0.004) < 1e-12
    assert abs(p["out_of_sample_mean"] - 0.002) < 1e-12
    assert abs(p["post_publication_mean"] - 0.001) < 1e-12
    assert abs(p["fitting_illusion"] - 0.5) < 1e-9
    assert abs(p["competed_away"] - 0.5) < 1e-9
    n = p["counts"]
    assert n["pre_sample_excluded"] == 273          # 2016-06-01 .. 2017-02-28
    assert n["in_sample"] == 1827 and n["out_of_sample"] == 213
    assert n["pre_sample_excluded"] + n["in_sample"] + n["out_of_sample"] + n["post_publication"] == 3136
    assert "holdout" in p["window"]


def test_plant_the_block_carries_formed_plateaus_from_dated_dev_returns():
    from adaptive_apex.research import validation_shadow as vs
    dev = _crypto_dev()
    blk = vs.block(family="volume_spike", inst_key="DOGE-USD.CC",
                   dev_returns=[r for _, r in dev], dev_dated=dev)
    assert blk["gates"] is False
    assert blk["plateaus"]["formed"] is True
    assert blk["durability"]["formed"] is False


def test_twin_an_equity_volume_spike_row_stays_absent_naming_the_market():
    """Bianchi sampled crypto; its dates bound no equity's in-sample (chosen a priori)."""
    from adaptive_apex.research import validation_shadow as vs
    p = vs.plateau_reading("volume_spike", "NVDA.US", _crypto_dev())
    assert p["formed"] is False and "crypto" in p["reason"]


def test_twin_lead_lag_stays_absent_naming_the_sample_end_seam():
    from adaptive_apex.research import validation_shadow as vs
    p = vs.plateau_reading("lead_lag", "DOGE-USD.CC", _crypto_dev())
    assert p["formed"] is False and "SAMPLE END" in p["reason"]


def test_twin_a_family_no_paper_names_stays_absent():
    from adaptive_apex.research import validation_shadow as vs
    p = vs.plateau_reading("ma_cross", "BTC-USD.CC", _crypto_dev())
    assert p["formed"] is False and "no published effect" in p["reason"]


def test_twin_a_dev_window_that_misses_a_plateau_is_absent_with_counts():
    from adaptive_apex.research import validation_shadow as vs
    late = [(d, r) for d, r in _crypto_dev() if d > "2022-09-30"]
    p = vs.plateau_reading("volume_spike", "DOGE-USD.CC", late)
    assert p["formed"] is False and p["counts"]["in_sample"] == 0


def test_twin_no_dated_returns_is_absent():
    from adaptive_apex.research import validation_shadow as vs
    p = vs.plateau_reading("volume_spike", "DOGE-USD.CC")
    assert p["formed"] is False


def test_twin_the_reading_is_deterministic():
    from adaptive_apex.research import validation_shadow as vs
    a = vs.plateau_reading("volume_spike", "DOGE-USD.CC", _crypto_dev())
    assert a == vs.plateau_reading("volume_spike", "DOGE-USD.CC", _crypto_dev())
