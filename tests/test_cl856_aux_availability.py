"""F14 / CL-856, R-CL856-1 option R-c, BUILT PROVISIONAL (session A9, 2026-12-02).

PLANT (RED on HEAD): a hash-rate store that, at each decision, held only the value dated 3 days back; a
rule reading `_aux_at` scores the not-yet-held value. Through the owner with K from the sightings, the
read never passes what the store held. TWIN: a SAME_CLOCK series (k = 0) reads at D, as today; the VIX
reads strictly before D, as today. The live act is HELD: `run_specifications.AUX_AVAILABILITY` stays
False until Hussain's yes on R-CL856-1 (and the note's run 2); retire
`test_the_live_act_is_held_until_the_ruling` in the act that flips it.
"""

import datetime as dt
import json

import pytest

from adaptive_apex.series import aux_availability as av


def _sightings(n, k, hour=2):
    """n daily sightings at `hour`, each holding the date k days behind D - 1."""
    out = []
    for i in range(n):
        t = dt.datetime(2026, 11, 1, hour) + dt.timedelta(days=i)
        out.append((t, t.date() - dt.timedelta(days=1 + k)))
    return out


def test_kinds_are_declared_and_an_unknown_name_is_undeclared():
    assert av.kind_of("hash-rate") == av.PUBLISHED
    assert av.kind_of("tvl.Ethereum") == av.PUBLISHED
    assert av.kind_of("vix") == av.PRIOR_CLOSE
    assert av.kind_of("vol.BTC-USD.CC") == av.SAME_CLOCK
    assert av.kind_of("trin") == av.SAME_CLOCK
    assert av.kind_of("something-new") == av.UNDECLARED
    assert av.read_date("something-new", "2026-11-20") is None


def test_plant_measured_k_covers_a_three_day_lag():
    lag = av.declared_lag(_sightings(40, 3))
    assert lag.state == av.MEASURED and lag.k == 3
    ser = {(dt.date(2026, 11, 1) + dt.timedelta(days=i)).isoformat(): float(i) for i in range(30)}
    # at decision D = 2026-11-20 the store held 2026-11-16 at most; read never passes it
    assert av.read_date("hash-rate", "2026-11-20", lag) == "2026-11-17"
    assert av.read_at("hash-rate", "2026-11-20", ser, lag) == ser["2026-11-17"]


def test_below_the_floor_k_is_unmeasured_and_the_maximum_never_zero():
    s = _sightings(10, 1) + _sightings(2, 5)
    lag = av.declared_lag(s)
    assert lag.state == av.UNMEASURED and lag.k == 5


def test_the_near_midnight_subset_can_raise_k():
    # afternoon sightings see a fresher store (k=0); the midnight ones show k=4
    s = _sightings(40, 0, hour=15) + _sightings(40, 4, hour=1)
    lag = av.declared_lag(s)
    assert lag.k_near >= 4 and lag.k == max(lag.k_all, lag.k_near) and lag.k >= 4


def test_no_sightings_reads_nothing_as_known():
    lag = av.declared_lag([])
    assert lag.k is None and lag.state == av.NO_SIGHTINGS
    assert av.read_at("hash-rate", "2026-11-20", {"2026-11-19": 1.0}, lag) is None


def test_twin_same_clock_reads_at_d_and_prior_close_strictly_before():
    ser = {"2026-11-19": 1.0, "2026-11-20": 2.0}
    assert av.read_at("vol.X", "2026-11-20", ser) == 2.0
    assert av.read_at("vix", "2026-11-20", ser) == 1.0


def test_sightings_from_the_store_both_sources(tmp_path):
    v = tmp_path / "vintages.jsonl"
    v.write_text("\n".join([
        json.dumps({"t": "2026-11-20T01:00:00+00:00", "feed": "onchain",
                    "newest_by_series": {"hash-rate": "2026-11-17", "tvl.Ethereum": "2026-11-19"}}),
        json.dumps({"t": "2026-11-21T01:00:00+00:00", "feed": "onchain", "newest": "2026-11-20"}),
        "not json"]) + "\n", encoding="utf-8")
    log = tmp_path / "bg_run.log"
    log.write_text("2026-11-18T02:00:00.000 feeds last hash-rate 2026-11-15\n"
                   "2026-11-18T02:00:00.000 feeds last tvl.Ethereum 2026-11-17\n", encoding="utf-8")
    got = av.sightings_from_store("hash-rate", vintages=v, log=log)
    assert got == [(dt.datetime(2026, 11, 18, 2), dt.date(2026, 11, 15)),
                   (dt.datetime(2026, 11, 20, 1), dt.date(2026, 11, 17))]
    assert av.sightings_from_store("hash-rate", vintages=tmp_path / "absent", log=None) == []


def test_r_b_the_vintage_row_names_each_series_newest(tmp_path):
    from adaptive_apex.data_vendors import aux_feeds as af
    p = tmp_path / "onchain.csv"
    p.write_text("date,hash-rate,tvl.Ethereum\n2026-11-18,1,2\n2026-11-19,,3\n2026-11-20,,\n",
                 encoding="utf-8")
    assert af.newest_by_column(str(p)) == {"hash-rate": "2026-11-18", "tvl.Ethereum": "2026-11-19"}


def test_the_live_act_is_held_until_the_ruling():
    """Retire on Hussain's yes to R-CL856-1, in the same act that flips the flag."""
    import scripts.run_specifications as rs
    assert rs.AUX_AVAILABILITY is False


def test_plant_aux_trend_through_the_owner_never_reads_a_date_not_yet_held(monkeypatch):
    import scripts.run_specifications as rs
    days = [(dt.date(2026, 1, 1) + dt.timedelta(days=i)).isoformat() for i in range(200)]
    # hash-rate jumps only on the last two days, which the store could not yet hold (k = 3)
    hr = {d: (100.0 if i < 198 else 200.0) for i, d in enumerate(days)}
    monkeypatch.setattr(rs, "load_aux", lambda: {"hash-rate": hr})
    s = [(d, 1.0) for d in days]
    p = {"series": "hash-rate", "N": 63}
    assert rs.r_aux_trend(s, 199, p, 0) == 1            # HEAD: reads the unheld jump
    monkeypatch.setattr(rs, "AUX_AVAILABILITY", True, raising=False)
    monkeypatch.setattr(rs, "_aux_lag", lambda name: av.declared_lag(_sightings(40, 3)),
                        raising=False)
    assert rs.r_aux_trend(s, 199, p, 0) == 0            # owner: the jump is not yet knowable


def test_a_sighting_of_the_frozen_artifact_is_not_a_publication_lag(tmp_path):
    log = tmp_path / "bg_run.log"
    log.write_text("2026-10-19T07:00:00.000 feeds last hash-rate 2026-08-24\n"
                   "2026-10-20T02:00:00.000 feeds last hash-rate 2026-10-18\n", encoding="utf-8")
    got = av.sightings_from_store("hash-rate", log=log)
    assert got == [(dt.datetime(2026, 10, 20, 2), dt.date(2026, 10, 18))]
