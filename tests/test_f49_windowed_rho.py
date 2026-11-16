"""F49 / CL-149: the cross-asset co-movement input is a WINDOW (`PANEL-I2`).

What these pin: the derivation (a trailing mean of the same-day ratio, warm-up
dropped, point-in-time), the contract that now sees it, the producer keeping
I2 in step with I1 without ever writing outside a redirected folder, the loop
reading I2 and keying its record on it, and — on the real panel — the
measured direction of the change. The selection evidence is
`research/R-F49-windowed-rho.md`; the gate is `scripts/mc_f49_windowed_rho.py`.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import pathlib
import random
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.runtime import cross_asset_panel as P  # noqa: E402
from adaptive_apex.runtime import cross_asset_regime as C  # noqa: E402


def _loop():
    import cross_asset_loop as L  # noqa: PLC0415
    return L


def _rows(ratios, start="2024-01-01"):
    d, out = dt.date.fromisoformat(start), {}
    for r in ratios:
        while d.weekday() >= 5:
            d += dt.timedelta(days=1)
        out[d.isoformat()] = {"rho_proxy": r, "vix": 18.0, "term_ratio": 0.9,
                              "participation": 0.4}
        d += dt.timedelta(days=1)
    return out


# --------------------------------------------------------------- derivation

def test_the_window_is_five_rows_and_the_column_set_carries_both_ratios():
    assert P.RHO_WINDOW == 5
    assert P.DEFINITION == "PANEL-I1" and P.DEFINITION_I2 == "PANEL-I2"
    assert set(P.COLUMNS_I2) == set(P.COLUMNS) | {"rho_day"}
    assert P.COLUMNS_I2["vix"] == P.COLUMNS["vix"]


def test_derive_i2_is_the_trailing_mean_by_hand_and_drops_the_warm_up():
    rows = _rows([0.1, 0.2, 0.3, 0.4, 0.5, 0.9, 0.0])
    days = sorted(rows)
    i2 = P.derive_i2(rows)
    assert sorted(i2) == days[4:]                       # four warm-up days dropped
    assert i2[days[4]]["rho_proxy"] == pytest.approx(0.3)   # (0.1..0.5)/5
    assert i2[days[5]]["rho_proxy"] == pytest.approx(0.46)  # (0.2..0.5, 0.9)/5
    assert i2[days[6]]["rho_proxy"] == pytest.approx(0.42)  # (0.3..0.9, 0.0)/5
    assert [i2[d]["rho_day"] for d in days[4:]] == [0.5, 0.9, 0.0]
    assert i2[days[6]]["vix"] == 18.0                    # every other column untouched


def test_derive_i2_is_point_in_time_and_today_is_emittable():
    rng = random.Random(49)
    rows = _rows([rng.random() for _ in range(60)])
    days = sorted(rows)
    for cut in (10, 33, 59):
        early = P.derive_i2({d: rows[d] for d in days[:cut + 1]})
        assert days[cut] in early                       # a reader can emit today
        full = P.derive_i2(rows)
        assert all(early[d]["rho_proxy"] == full[d]["rho_proxy"] for d in early)


def test_a_mean_of_ratios_caps_one_large_day_where_a_ratio_of_sums_does_not():
    """The form was MEASURED (the gate's I2), not assumed; this is the arithmetic
    of why: one day whose variance is 50x its neighbours' dominates a ratio of
    sums, and contributes one fifth to a mean of ratios."""
    f2 = [0.01, 0.01, 0.01, 0.01, 4.0]
    msq = [0.10, 0.10, 0.10, 0.10, 5.0]
    ros = sum(f2) / sum(msq)
    i2 = P.derive_i2(_rows([a / b for a, b in zip(f2, msq)]))
    mor = list(i2.values())[0]["rho_proxy"]
    # 4.04 / 5.4 = 0.748: the window reads almost exactly the big day's 0.8,
    # where the mean of ratios gives that day one fifth: (4 x 0.1 + 0.8) / 5.
    assert abs(ros - 0.8) < 0.06 and mor == pytest.approx(0.24)


# ----------------------------------------------------------------- contract

def _i2_doc(rows):
    i2 = P.derive_i2(rows)
    return P.document(i2, built_through=max(i2), definition=P.DEFINITION_I2)


def test_an_i2_document_validates_and_each_identity_refuses_the_other():
    rows = _rows([0.1 * (k % 7) for k in range(30)])
    doc = _i2_doc(rows)
    assert len(P.validate(doc, P.DEFINITION_I2)) == 26
    with pytest.raises(P.PanelContractBroken, match="PANEL-I2"):
        P.validate(doc)                                  # an I1 reader
    i1 = P.document(rows, built_through=max(rows))
    with pytest.raises(P.PanelContractBroken, match="PANEL-I1"):
        P.validate(i1, P.DEFINITION_I2)                  # an I2 reader
    with pytest.raises(P.PanelContractBroken, match="no reader"):
        P.validate(doc, "PANEL-X9")


def test_a_rho_proxy_redefined_inside_its_range_is_refused_by_the_derivation():
    """F33's stated limit — a column redefined inside its range under the same
    identity passes — no longer holds for `rho_proxy` under I2."""
    rows = _rows([0.1 * (k % 7) for k in range(30)])
    doc = json.loads(json.dumps(_i2_doc(rows)))
    day = sorted(doc["rows"])[10]
    doc["rows"][day]["rho_proxy"] = doc["rows"][day]["rho_day"]   # same-day, in range
    with pytest.raises(P.PanelContractBroken, match="trailing 5 rho_day"):
        P.validate(doc, P.DEFINITION_I2)


def test_an_i2_row_missing_rho_day_is_refused():
    rows = _rows([0.2] * 10)
    doc = json.loads(json.dumps(_i2_doc(rows)))
    del doc["rows"][sorted(doc["rows"])[3]]["rho_day"]
    with pytest.raises(P.PanelContractBroken, match="rho_day absent"):
        P.validate(doc, P.DEFINITION_I2)


# ----------------------------------------------------------------- producer

def test_the_i2_path_is_derived_from_the_i1_path_never_the_module_default(tmp_path):
    live = tmp_path / "x" / "panel.json"
    assert P.i2_path_for(live) == tmp_path / "x" / "panel_i2.json"
    assert P.i2_path_for(P.LIVE) == P.LIVE_I2
    rel = P.LIVE_I2.relative_to(REPO).as_posix()
    assert rel.startswith("data/") and rel.endswith(".json")      # CL-131


def test_sync_i2_writes_once_then_reports_unchanged_and_rebuilds_a_broken_one(tmp_path):
    rows = _rows([0.05 * (k % 9) for k in range(40)])
    target = tmp_path / "panel_i2.json"
    said = []
    assert P.sync_i2(rows, built_through=max(rows), live_i2=target, log=said.append)
    assert not P.sync_i2(rows, built_through=max(rows), live_i2=target, log=said.append)
    doc = json.loads(target.read_text(encoding="utf-8"))
    doc["rows"][sorted(doc["rows"])[-1]]["rho_proxy"] = 0.999
    target.write_text(json.dumps(doc), encoding="utf-8")
    assert P.sync_i2(rows, built_through=max(rows), live_i2=target, log=said.append)
    assert any("PANEL-I2 panel refused" in s for s in said)
    assert len(P.load(target, P.DEFINITION_I2)) == 36


def _world(n_names=80, n_days=330, seed=7):
    rng = random.Random(seed)
    d, days = dt.date(2024, 1, 1), []
    while len(days) < n_days:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += dt.timedelta(days=1)
    prices = {}
    for k in range(n_names):
        px, s = 100.0, {}
        for day in days:
            px *= 1.0 + rng.gauss(0.0003, 0.012)
            s[day] = px
        prices[f"N{k:03d}"] = s
    vix = {day: 15.0 + 5.0 * rng.random() for day in days}
    vxv = {day: vix[day] * (1.02 + 0.1 * rng.random()) for day in days}
    return days, prices, vix, vxv


class _M:
    def __init__(self, names):
        self.names = names

    def members_on(self, d):
        return self.names


def _refresh(tmp_path, *, prices, vix, vxv, hist, fetched_on):
    return P.refresh(fetched_on=fetched_on, live=tmp_path / "panel.json",
                     fred=lambda sid, start: {"VIXCLS": vix, "VXVCLS": vxv}.get(sid, {}),
                     get_daily=lambda sym: sorted(prices[sym[:-3]].items()),
                     membership=_M(sorted(prices)), history=hist, log=lambda s: None)


def test_refresh_writes_i2_beside_i1_and_it_is_exactly_the_derivation(tmp_path):
    days, prices, vix, vxv = _world()
    names = sorted(prices)
    hist = P.compute_rows(prices, lambda d: names, days[:300], vix=vix, vxv=vxv, curve={})
    res = _refresh(tmp_path, prices=prices, vix=vix, vxv=vxv, hist=hist,
                   fetched_on=days[-1])
    assert res["written"] and res["written_i2"] and res["refused"] is None
    i1 = {r["ts"]: {k: v for k, v in r.items() if k != "ts"}
          for r in P.load(tmp_path / "panel.json")}
    i2 = {r["ts"]: {k: v for k, v in r.items() if k != "ts"}
          for r in P.load(tmp_path / "panel_i2.json", P.DEFINITION_I2)}
    assert i2 == P.derive_i2(i1) and max(i2) == max(i1)
    again = _refresh(tmp_path, prices=prices, vix=vix, vxv=vxv, hist=hist,
                     fetched_on=days[-1])
    assert again.get("unchanged") and not again["written_i2"]


def test_a_refused_refresh_leaves_i2_on_the_panel_i1_still_holds(tmp_path):
    days, prices, vix, vxv = _world()
    names = sorted(prices)
    hist = P.compute_rows(prices, lambda d: names, days[:300], vix=vix, vxv=vxv, curve={})
    _refresh(tmp_path, prices=prices, vix=vix, vxv=vxv, hist=hist, fetched_on=days[320])
    before = (tmp_path / "panel_i2.json").read_bytes()
    rng = random.Random(11)
    other = {t: {d: v * (1 + rng.gauss(0, 0.02)) for d, v in s.items()}
             for t, s in prices.items()}
    res = _refresh(tmp_path, prices=other, vix=vix, vxv=vxv, hist=hist,
                   fetched_on=days[-1])
    assert res["refused"] and not res["written"] and not res["written_i2"]
    assert (tmp_path / "panel_i2.json").read_bytes() == before


def test_sync_i2_from_derives_i2_from_the_i1_on_disk_with_no_network(tmp_path):
    rows = _rows([0.03 * (k % 11) for k in range(50)])
    live = tmp_path / "panel.json"
    P.write_document(P.document(rows, built_through=max(rows)), live)
    assert P.sync_i2_from(live, log=lambda s: None)
    assert len(P.load(tmp_path / "panel_i2.json", P.DEFINITION_I2)) == 46


# --------------------------------------------------------------------- loop

def test_the_loop_reads_i2_refuses_i1_and_its_guard_does_not_skip_i1_bars(tmp_path):
    L = _loop()
    assert L.PANEL == P.LIVE_I2 and L.DEFINITION == P.DEFINITION_I2
    rows = _rows([0.1] * 20)
    i1 = tmp_path / "i1.json"
    P.write_document(P.document(rows, built_through=max(rows)), i1)
    with pytest.raises(P.PanelContractBroken):
        L.load_panel(i1)
    log = tmp_path / "log.jsonl"
    log.write_text("".join(json.dumps({"as_of_bar": d, "declared_regime": "RISK_ON_TREND",
                                       "panel_definition": P.DEFINITION,
                                       "estimator_version": C.MODEL_VERSION}) + "\n"
                           for d in sorted(rows)), encoding="utf-8")
    assert L.recorded_bars(log, definition=L.DEFINITION, version=C.MODEL_VERSION) == set()
    assert len(L.recorded_bars(log, definition=P.DEFINITION, version=C.MODEL_VERSION)) == 20


# --------------------------------------------------- the real panel, measured

def test_on_the_frozen_history_the_window_turns_noise_into_persistence():
    """CL-149 as measured: the same-day input has almost no day-to-day memory;
    its five-row mean has the persistence of the other inputs. Read on the
    frozen history's held-out span, so the figure cannot move with the live
    extension."""
    hist = P.frozen_history()
    i2 = P.derive_i2(hist)
    held = [d for d in sorted(i2) if d >= P.EFFECTIVE_FROM]

    def ac1(xs):
        m = sum(xs) / len(xs)
        v = math.fsum((x - m) ** 2 for x in xs)
        return math.fsum((xs[i] - m) * (xs[i - 1] - m) for i in range(1, len(xs))) / v

    assert ac1([i2[d]["rho_day"] for d in held]) < 0.2
    assert ac1([i2[d]["rho_proxy"] for d in held]) > 0.8


def test_on_the_frozen_history_the_tariff_and_volmageddon_flicker_is_gone():
    hist = P.frozen_history()
    i2 = P.derive_i2(hist)
    ps = {}
    for name, panel in (("i1", hist), ("i2", i2)):
        ps[name] = C.fit(panel, fit_input_span_end=P.FIT_SPAN_END,
                         recorded_at=P.FIT_SPAN_END, effective_from=P.EFFECTIVE_FROM,
                         decided_by="test", decision_basis="F49 pin").parameters
    days = ["2018-02-05", "2018-02-06", "2018-02-07", "2018-02-08"]
    mass = {n: [C._distribute((hist if n == "i1" else i2)[d], ps[n])[0]
                ["HIGH_VOLATILITY_DISLOCATION"] for d in days] for n in ps}
    assert min(mass["i1"]) < 0.1 < 0.9 < max(mass["i1"])      # flickers on I1
    assert min(mass["i2"]) > 0.9                               # held on I2


def test_the_gate_artifact_is_green_with_every_plant_red():
    art = REPO / "artifacts" / "mc_f49_windowed_rho.json"
    if not art.exists():
        pytest.skip("gate not run on this machine")
    doc = json.loads(art.read_text(encoding="utf-8"))
    assert doc["verdict"] == "GREEN" and doc["plants_run"] == doc["plants_red"] > 0
    assert not doc["green_failures"] and not doc["plants_not_red"]


# ------------------------------------------------ CL-582: I1 graded per seed

def _seed_counts(day: str, make_name: str) -> list:
    import mc_f49_windowed_rho as G  # noqa: PLC0415
    make = {"ship": G.derive_shipped, "day": G.derive_same_day, "stale": G.derive_stale}[make_name]
    s = G._seed_of(day)
    out = []
    for k, variant in enumerate(G.VARIANTS):
        w = G.world(s * 1000 + k, **G.VARIANTS[variant])
        out.append(G.discrimination_counts(w, G.i1_rows(w), make))
    return out


def test_i1_is_green_pooled_on_the_run_day_a_single_world_read_red():
    """CL-582's PLANT, the fault itself: 2026-11-06's fresh seed has one world
    (2084593852001, `idio_const`) where the windowed input ties the same-day
    ratio, which the per-world I1 read as RED on a healthy input. Graded as
    the gate now grades it — pooled over the seed's eight worlds — it is GREEN,
    and the tie is still on the record as `worlds_behind`."""
    import mc_f49_windowed_rho as G  # noqa: PLC0415
    counts = _seed_counts("2026-11-06", "ship")
    idio = counts[list(G.VARIANTS).index("idio_const")]
    assert idio["hits"] <= idio["same_day_hits"]          # the world that read red
    i1 = G.inv_discrimination(counts)
    assert i1["ok"] and i1["worlds_behind"] >= 1
    assert i1["hits"] > i1["same_day_hits"]


def test_i1_pooled_still_reads_the_same_day_ratio_and_a_stale_input_red():
    """CL-582's GREEN twin on the same path and seed: pooling must not make
    I1 blind. The same-day ratio (P1, red by identity) and the shipped
    statistic read STALE_ROWS rows late (P8, a statistic that cannot see the
    current state) both fail the pooled invariant."""
    import mc_f49_windowed_rho as G  # noqa: PLC0415
    assert not G.inv_discrimination(_seed_counts("2026-11-06", "day"))["ok"]
    assert not G.inv_discrimination(_seed_counts("2026-11-06", "stale"))["ok"]
