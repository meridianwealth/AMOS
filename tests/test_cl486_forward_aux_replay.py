"""CL-486 (F125-FORWARD-AUX-REPLAY, 2026-11-11): the forward replay of a scoped,
aux-fed rule reads the params and the series the creation judge gave it.

Each world is planted in a temporary root: an instrument's daily closes and its
OHLCV volume, a leader's closes, a VIX path and a peer set, all seeded. The
JUDGE path is the creation loop's own (`ScopeContext`, `register_sweep_series`,
the gate's per-cell volume, `apply_grid`); the FORWARD path is the tester's
(`averaged_position.forward_params`, `t0_parity._rule_signals`,
`station_positions`). The plants are the pre-fold forward, which these tests
were written to fail on (`research/R-CL486-forward-aux-replay.md` §7)."""

from __future__ import annotations

import csv
import math
import os
import random

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import family_scope as fs
from adaptive_apex.research import station_doors as sd
from adaptive_apex.testing import averaged_position as ap
from adaptive_apex.testing import t0_parity as t0

N_BARS = 700


def _dates(n, start=(2020, 1, 1)):
    from datetime import date, timedelta
    d0 = date(*start)
    out, d = [], d0
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _walk(rng, dates, vol=0.01, p0=100.0):
    out, p = [], p0
    for d in dates:
        p *= math.exp(rng.gauss(0.0003, vol))
        out.append((d, p))
    return out


def _write_daily(root, sym, rows):
    path = os.path.join(root, "data", "cache", f"{fs._stem(sym)}_daily.csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "close"])
        for d, v in rows:
            w.writerow([d, f"{v:.6f}"])


def _write_volume(root, sym, rows):
    path = os.path.join(root, "data", "cache", f"{fs._stem(sym)}_ohlcv.csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "volume"])
        for d, v in rows.items():
            w.writerow([d, f"{v:.1f}"])


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A seeded world in a temporary root, with the rules' store isolated:
    a non-empty dict that was never read from files is returned as it is by
    `load_aux`, so no live aux file is read."""
    rng = random.Random(486)
    root = str(tmp_path)
    dates = _dates(N_BARS)
    sym, crypto, leader = "PLANT.US", "PLANTCOIN-USD.CC", fs.LEADER
    px = _walk(rng, dates, vol=0.003)   # among the least volatile peers
    _write_daily(root, sym, px)
    vol = {d: 1e6 * (4.0 if rng.random() < 0.05 else 1.0) * (0.8 + 0.4 * rng.random())
           for d in dates}
    _write_volume(root, sym, vol)
    lead = _walk(rng, dates, vol=0.03, p0=30000.0)
    _write_daily(root, leader, lead)
    coin = _walk(rng, dates, vol=0.04, p0=1.0)
    _write_daily(root, crypto, coin)
    peers = []
    for k in range(12):
        p = f"PEER{k:02d}.US"
        _write_daily(root, p, _walk(rng, dates, vol=0.005 + 0.002 * k))
        peers.append(p)
    peers.append(sym)              # the ranked instrument is a PASS peer itself
    vix = {d: 15.0 + 10.0 * abs(math.sin(i / 40.0)) for i, d in enumerate(dates)}
    # the store as the files would leave it: SPY's volume and a frozen leader
    # column under the LIBRARY's names, which the pre-fold forward read
    spy = {d: 1e8 for d in dates}
    store = {"_planted": {}, "vol.SPY": spy, "px.BTC-USD": dict(lead)}
    monkeypatch.setattr(rs, "_AUX", store)
    monkeypatch.setattr(rs, "_AUX_STAMP", ())
    rs._VRP_CACHE.clear()
    monkeypatch.setattr(t0, "AUX_ROOT", root, raising=False)
    monkeypatch.setattr(fs, "live_vix", lambda r=None: dict(vix))
    monkeypatch.setattr(fs, "forward_peers", lambda r: tuple(peers), raising=False)
    for fam in list(fs._PRISTINE):
        fs.apply_grid(rs, fam, None)
    yield {"root": root, "sym": sym, "crypto": crypto, "px": px, "coin": coin,
           "peers": tuple(peers), "vix": vix, "store": dict(store), "dates": dates}
    for fam in list(fs._PRISTINE):
        fs.apply_grid(rs, fam, None)
    rs._VRP_CACHE.clear()


def _reset_store(w):
    rs._AUX.clear()
    rs._AUX.update({k: dict(v) for k, v in w["store"].items()})
    rs._VRP_CACHE.clear()


def _judge(w, family, sym, series):
    """The creation loop's path for one cell: the sweep's registration, the
    gate's per-cell volume and scope, the scoped candidate."""
    _reset_store(w)
    ctx = fs.ScopeContext(root=w["root"], pass_equities=w["peers"],
                          aux=rs.load_aux(), vix=fs.live_vix(w["root"]))
    fs.register_sweep_series(rs, ctx)
    if family == "volume_spike":
        rs.register_aux(f"vol.{sym}", ctx.volume(sym))
    scope = ctx.decide(family, sym, "1d", series[-1][0])
    assert scope.applies, scope.reason
    fs.apply_grid(rs, family, scope.params)
    cand = dict(rs.GRIDS[family][1])
    sig = t0._rule_signals(family, cand, series)
    grid = list(rs.GRIDS[family][0])
    built = sd.build(series, rs.SINGLE[family], grid, cost=0.0,
                     labels={d: "x" for d, _ in series}, warmup=rs.WARMUP)
    station = dict(zip([series[i][0] for i in range(rs.WARMUP, len(series))],
                       built.station.positions))
    fs.apply_grid(rs, family, None)
    return scope, sig, built.station.record(), station


def _forward_point(w, family, sym):
    _reset_store(w)
    params = ap.forward_params({"family": family, "instrument": sym,
                                "interval": "1d"})
    return params


CELLS = [("volume_spike", "sym", "px"), ("vrp_timing", "sym", "px"),
         ("low_vol_rank", "sym", "px"), ("lead_lag", "crypto", "coin")]


@pytest.fixture
def vrp_index(world, monkeypatch):
    monkeypatch.setattr(fs, "VRP_INDEX", fs.VRP_INDEX + (world["sym"],))
    return world


@pytest.mark.parametrize("family,symkey,serieskey", CELLS)
def test_the_forward_point_reproduces_the_judges_positions(vrp_index, family,
                                                           symkey, serieskey):
    """RED on the pre-fold forward: it ran the library's unscoped candidate
    with nothing registered, so `volume_spike` read SPY's volume and
    `vrp_timing` and `low_vol_rank` held flat."""
    w = vrp_index
    sym, series = w[symkey], w[serieskey]
    _scope, judged, _obj, _st = _judge(w, family, sym, series)
    params = _forward_point(w, family, sym)
    fwd = t0._rule_signals(family, params, series)
    assert sum(judged.values()) > 0, "the planted world must trade"
    assert fwd == judged


@pytest.mark.parametrize("family,symkey,serieskey", CELLS)
def test_the_forward_station_reproduces_the_judges_station(vrp_index, family,
                                                           symkey, serieskey):
    """RED on the pre-fold forward: `station_spec` re-derived the members from
    the UNSCOPED grid, so a station keyed ticker=PLANT.US was refused, and the
    unregistered members of `vrp_timing` held flat."""
    w = vrp_index
    sym, series = w[symkey], w[serieskey]
    _scope, _sig, obj, judged = _judge(w, family, sym, series)
    _reset_store(w)
    spec = ap.forward_params({"family": family, "instrument": sym,
                              "interval": "1d", "judged_object": obj})
    fwd = ap.station_positions(family, spec, series)
    assert any(v > 0 for v in judged.values())
    assert set(fwd) == set(judged)
    assert all(abs(fwd[d] - judged[d]) < 1e-12 for d in judged)


def test_the_gate_and_the_forward_read_one_injection(world):
    """`ScopeContext.decide` and `forward_params` both read `cell_params`."""
    w = world
    ctx = fs.ScopeContext(root=w["root"], pass_equities=w["peers"],
                          aux=rs.load_aux(), vix=fs.live_vix(w["root"]))
    scope = ctx.decide("volume_spike", w["sym"], "1d", w["px"][-1][0])
    assert scope.applies and dict(scope.params) == fs.cell_params(
        "volume_spike", w["sym"], "1d") == {"ticker": w["sym"]}
    assert ctx.decide("lead_lag", w["crypto"], "1d", w["coin"][-1][0]).params \
        == fs.cell_params("lead_lag", w["crypto"], "1d") == {"leader": fs.LEADER}
    for fam in ("opex_week", "nr7_close", "abnormal_drop"):
        assert fs.cell_params(fam, "X.US", "1d") == {"symbol": "X.US", "interval": "1d"}
    assert fs.cell_params("intraday_momentum", "EURUSD.FOREX", "15m") == {
        "symbol": "EURUSD.FOREX", "interval": "15m"}
    assert fs.cell_params("ma_cross", "X.US", "1d") is None
    assert fs.cell_params("rsi2_trend", "X.US", "1d") is None


@pytest.mark.parametrize("family", ["opex_week", "nr7_close", "abnormal_drop",
                                    "intraday_momentum"])
def test_a_scoped_non_aux_station_is_reproduced_not_refused(family):
    """RED on the pre-fold forward: every member of a symbol-scoped station is
    keyed with its symbol and interval, which the unscoped grid never carries."""
    sym, iv = ("EURUSD.FOREX", "15m") if family == "intraday_momentum" else ("X.US", "1d")
    grid = fs.scoped_grid(rs, family, {"symbol": sym, "interval": iv})
    keys = [sd.member_key(g) for g in grid]
    obj = {"kind": "station", "members": keys, "bets": [[k] for k in keys],
           "weighting": __import__("adaptive_apex.research.spec_ensemble",
                                   fromlist=["x"]).WEIGHTINGS[0], "omitted": []}
    spec = ap.forward_params({"family": family, "instrument": sym,
                              "interval": iv, "judged_object": obj})
    got = spec[ap.STATION_KEY]["member_params"]
    assert all(p["symbol"] == sym and p["interval"] == iv for p in got)
    point = ap.forward_params({"family": family, "instrument": sym, "interval": iv})
    assert point["symbol"] == sym and point["interval"] == iv


def test_an_unscoped_family_runs_exactly_what_it_always_ran(world):
    """GREEN twin, on the pre-fold forward as well: a family the scope does not
    parameterise, and buy-and-hold, are untouched, and no block is read."""
    for fam in ("ma_cross", "stretch_reversion", "breakout", "rsi2_trend"):
        # ~~`== rs.GRIDS[fam][1]`~~ *(dated note, 2026-12-23, F67 / R-CL1131-1 RULED in ledger
        # addendum 1926, session A1:)* an intake question (no strategy_id) reads the NEWEST
        # convention version (CL-663, kept by `averaged_position.admitted_on`); breakout now has a
        # ruled version 2, so the unscoped answer is the convention, not the book. The scope still
        # adds nothing: the answer is the convention's own candidate.
        assert ap.forward_params({"family": fam, "instrument": "X.US",
                                  "interval": "1d"}) == ap.convention_as_of(fam).candidate
        assert t0.forward_input_block(fam, rs.GRIDS[fam][1], world["px"]) is None
    assert ap.forward_params({"family": "buy_and_hold", "instrument": "X.US"}) == {}


def test_a_stale_or_absent_input_blocks_the_leg_by_name(vrp_index, monkeypatch):
    """R-CL486-3: an input older than STALE_DAYS against the series' newest
    bar, or absent, is a BLOCKED leg naming it — never a flat replay. Fresh,
    nothing is blocked."""
    w = vrp_index
    sym, px = w["sym"], w["px"]
    vrp = ap.forward_params({"family": "vrp_timing", "instrument": sym})
    assert t0.forward_input_block("vrp_timing", vrp, px) is None
    cut = {d: v for d, v in w["vix"].items() if d <= px[-30][0]}
    monkeypatch.setattr(fs, "live_vix", lambda r=None: cut)
    why = t0.forward_input_block("vrp_timing", vrp, px)
    assert why and "vix stale" in why and "cross_asset_loop" in why
    monkeypatch.setattr(fs, "live_vix", lambda r=None: {})
    assert "vix absent" in t0.forward_input_block("vrp_timing", vrp, px)
    vs = ap.forward_params({"family": "volume_spike", "instrument": "NOVOL.US"})
    assert "vol.NOVOL.US absent" in t0.forward_input_block("volume_spike", vs, px)
    monkeypatch.setattr(fs, "forward_peers", lambda r: w["peers"][:5])
    lv = ap.forward_params({"family": "low_vol_rank", "instrument": sym})
    assert "PASS peers < " in t0.forward_input_block("low_vol_rank", lv, px)


def test_a_file_fed_column_is_checked_for_freshness_too(world):
    """`aux_trend` and `aux_extreme` read columns of the aux files: a column
    that stops is blocked by the same rule, and nothing is registered for it."""
    w = world
    rs._AUX["trin"] = {d: 1.0 for d in w["dates"][:-40]}
    p = ap.forward_params({"family": "aux_extreme", "instrument": w["sym"]})
    assert "trin stale" in t0.forward_input_block("aux_extreme", p, w["px"])
    rs._AUX["trin"] = {d: 1.0 for d in w["dates"]}
    assert t0.forward_input_block("aux_extreme", p, w["px"]) is None
    assert fs.register_rule_inputs(rs, fs.rule_inputs(
        "aux_extreme", p, root=w["root"], aux=rs.load_aux())) == {}


def test_a_store_renewed_under_the_rule_is_recomputed_then_refused(world, monkeypatch):
    """`load_aux` renews the store when an aux file changes; a registered
    series dropped while the rule ran is re-registered and recomputed once,
    and a second drop refuses rather than records."""
    w = world
    p = ap.forward_params({"family": "volume_spike", "instrument": w["sym"]})
    _reset_store(w)
    good = t0._rule_signals("volume_spike", p, w["px"])
    real = rs.load_aux
    drops = {"left": 1}

    def renewing():
        aux = real()
        if drops["left"] and f"vol.{w['sym']}" in aux and calls["n"] > 2:
            drops["left"] -= 1
            aux.pop(f"vol.{w['sym']}")
        calls["n"] += 1
        return aux

    calls = {"n": 0}
    monkeypatch.setattr(rs, "load_aux", renewing)
    _reset_store(w)
    assert t0._rule_signals("volume_spike", p, w["px"]) == good
    drops["left"], calls["n"] = 10 ** 9, 0
    _reset_store(w)
    with pytest.raises(t0.ParityDefect, match="dropped"):
        t0._rule_signals("volume_spike", p, w["px"])


def test_the_low_vol_inputs_are_causal(world):
    """The membership a date reads is built from returns up to that date: the
    forward on a prefix of the peers' history decides each date as it does on
    the whole history."""
    w = world
    sym = w["peers"][0]
    full = fs.read_closes(os.path.join(w["root"], "data", "cache",
                                       f"{fs._stem(sym)}_daily.csv"))
    p = ap.forward_params({"family": "low_vol_rank", "instrument": sym})
    _reset_store(w)
    a = t0._rule_signals("low_vol_rank", p, full)
    cut = full[:500]
    for peer in w["peers"]:
        rows = fs.read_closes(os.path.join(w["root"], "data", "cache",
                                           f"{fs._stem(peer)}_daily.csv"))
        _write_daily(w["root"], peer, rows[:500])
    _reset_store(w)
    b = t0._rule_signals("low_vol_rank", p, cut)
    assert sum(a.values()) > 0
    assert all(a[d] == b[d] for d in b)
