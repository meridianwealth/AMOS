"""F33 / CL-130 — one cross-asset panel, produced, contract-checked, fit pinned.

Each test names the property it pins. The module is
`adaptive_apex/runtime/cross_asset_panel.py`; the loop is
`scripts/cross_asset_loop.py`; the record is the F33 ledger addendum and
`research/R-F33-cross-asset-panel.md`.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import pathlib
import random
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.runtime import cross_asset_panel as P  # noqa: E402


def _loop():
    import cross_asset_loop as L  # noqa: PLC0415
    return L


# ------------------------------------------------------------ a small world

def _days(n, start="2024-01-01"):
    d, out = dt.date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _world(n_names=80, n_days=330, seed=7):
    rng = random.Random(seed)
    days = _days(n_days)
    prices = {}
    for k in range(n_names):
        px, s = 100.0, {}
        for d in days:
            px *= 1.0 + rng.gauss(0.0003, 0.012)
            s[d] = px
        prices[f"N{k:03d}"] = s
    vix = {d: 15.0 + 5.0 * rng.random() for d in days}
    vxv = {d: vix[d] * (1.02 + 0.1 * rng.random()) for d in days}
    names = sorted(prices)
    return days, prices, (lambda d: names), vix, vxv


def _history(days, prices, members, vix, vxv, through_idx):
    return P.compute_rows(prices, members, days[:through_idx + 1],
                          vix=vix, vxv=vxv, curve={})


# ------------------------------------------------------- the frozen history

def test_the_frozen_history_conforms_and_the_split_is_the_sixty_percent_rule():
    """The pinned dates are DERIVED: the loop's 60% rule applied once to the
    frozen history. If the frozen file ever changes, this fails first."""
    h = P.frozen_history()
    ds = sorted(h)
    assert (len(ds), ds[0], ds[-1]) == (3926, "2011-01-04", P.HISTORY_THROUGH)
    cut = int(len(ds) * 0.6)
    assert (ds[cut - 1], ds[cut]) == (P.FIT_SPAN_END, P.EFFECTIVE_FROM)


def test_the_retired_proxy_csv_is_refused_on_identity_and_on_units():
    """The CSV carries no identity; wrapped in the right one it still breaks
    the units — a VIX of 0.13 is a realised-vol decimal, a negative rho is
    negated dispersion."""
    rows = {r["ts"]: {k: float(v) for k, v in r.items() if k != "ts"}
            for r in csv.DictReader(P.RETIRED_PROXY_CSV.open(encoding="utf-8"))}
    with pytest.raises(P.PanelContractBroken, match="no definition"):
        P.validate(rows)
    with pytest.raises(P.PanelContractBroken) as exc:
        P.validate(P.document(rows, built_through=max(rows)))
    msg = str(exc.value)
    assert "vix=" in msg and "rho_proxy=" in msg


def test_another_definition_is_refused():
    doc = P.document({"2024-01-02": {"vix": 15.0, "term_ratio": 0.9,
                                     "participation": 0.3, "rho_proxy": 0.2}},
                     built_through="2024-01-02")
    doc["definition"] = "PANEL-I0"
    with pytest.raises(P.PanelContractBroken, match="is not"):
        P.validate(doc)


# ------------------------------------------------------------- the measure

def test_compute_rows_by_hand():
    """Two names, one up 10% and one down 10%: index return ~0, so rho ~0;
    the faller is below its MA, so participation is 1/2."""
    days = _days(202)
    a = {d: 100.0 for d in days}
    b = {d: 100.0 for d in days}
    a[days[-1]], b[days[-1]] = 110.0, 90.0
    rows = P.compute_rows({"A": a, "B": b}, lambda d: ["A", "B"], days[-2:],
                          vix={days[-1]: 20.0}, vxv={days[-1]: 25.0}, curve={},
                          min_names=2)
    r = rows[days[-1]]
    assert r["participation"] == 0.5
    assert r["rho_proxy"] == pytest.approx(
        ((0.0953102 - 0.1053605) / 2) ** 2 / ((0.0953102 ** 2 + 0.1053605 ** 2) / 2),
        rel=1e-4)
    assert r["term_ratio"] == pytest.approx(0.8)


# ----------------------------------------------------------- the extension

def test_an_extension_on_the_same_series_passes_the_seam_and_adds_days():
    days, prices, members, vix, vxv = _world()
    hist = _history(days, prices, members, vix, vxv, 299)
    res = P.extend(hist, prices=prices, members_on=members, vix=vix, vxv=vxv,
                   curve={}, fetched_on=days[-1])
    assert res["refused"] is None and res["seam"]["ok"]
    assert res["added"] == 29                    # days[300..328]
    assert res["built_through"] == days[-2]


def test_the_fetch_day_itself_is_never_emitted():
    """Strictly before `fetched_on`: a bar dated the fetch day may be forming."""
    days, prices, members, vix, vxv = _world()
    hist = _history(days, prices, members, vix, vxv, 299)
    res = P.extend(hist, prices=prices, members_on=members, vix=vix, vxv=vxv,
                   curve={}, fetched_on=days[310])
    assert res["built_through"] == days[309]


def test_series_that_do_not_reproduce_the_history_are_refused_not_spliced():
    days, prices, members, vix, vxv = _world()
    hist = _history(days, prices, members, vix, vxv, 299)
    rng = random.Random(11)
    other = {t: {d: v * (1 + rng.gauss(0, 0.02)) for d, v in s.items()}
             for t, s in prices.items()}
    res = P.extend(hist, prices=other, members_on=members, vix=vix, vxv=vxv,
                   curve={}, fetched_on=days[-1])
    assert res["refused"] and "reproduce" in res["refused"]
    assert res["added"] == 0 and res["rows"] == hist


def test_a_thin_cross_section_stops_the_panel_the_day_before():
    days, prices, members, vix, vxv = _world()
    hist = _history(days, prices, members, vix, vxv, 299)
    thin = {t: (dict(s) if i < 40 else {d: v for d, v in s.items() if d < days[305]})
            for i, (t, s) in enumerate(sorted(prices.items()))}
    res = P.extend(hist, prices=thin, members_on=members, vix=vix, vxv=vxv,
                   curve={}, fetched_on=days[-1])
    assert res["refused"] is None and res.get("stopped")
    assert res["built_through"] == days[304]


def test_a_day_fred_did_not_publish_is_skipped_and_recorded():
    days, prices, members, vix, vxv = _world()
    hist = _history(days, prices, members, vix, vxv, 299)
    vix2 = {d: v for d, v in vix.items() if d != days[305]}
    res = P.extend(hist, prices=prices, members_on=members, vix=vix2, vxv=vxv,
                   curve={}, fetched_on=days[-1])
    assert res["skipped_no_fred"] == [days[305]]
    assert days[305] not in res["rows"] and days[306] in res["rows"]


# ------------------------------------------------------------- the producer

class _M:
    def __init__(self, names):
        self.names = names

    def members_on(self, d):
        return self.names


def _refresh(tmp_path, *, prices, vix, vxv, hist, fetched_on):
    names = sorted(prices)
    return P.refresh(fetched_on=fetched_on, live=tmp_path / "panel.json",
                     fred=lambda sid, start: {"VIXCLS": vix, "VXVCLS": vxv}.get(sid, {}),
                     get_daily=lambda sym: sorted(prices[sym[:-3]].items()),
                     membership=_M(names), history=hist, log=lambda s: None)


def test_refresh_writes_a_conforming_document_and_is_idempotent(tmp_path):
    days, prices, members, vix, vxv = _world()
    hist = _history(days, prices, members, vix, vxv, 299)
    first = _refresh(tmp_path, prices=prices, vix=vix, vxv=vxv, hist=hist,
                     fetched_on=days[-1])
    assert first["written"] and first["refused"] is None
    rows = P.load(tmp_path / "panel.json")
    assert rows[-1]["ts"] == days[-2]
    again = _refresh(tmp_path, prices=prices, vix=vix, vxv=vxv, hist=hist,
                     fetched_on=days[-1])
    assert again.get("unchanged") and not again["written"]


def test_a_refused_refresh_never_shrinks_a_valid_live_panel(tmp_path):
    days, prices, members, vix, vxv = _world()
    hist = _history(days, prices, members, vix, vxv, 299)
    _refresh(tmp_path, prices=prices, vix=vix, vxv=vxv, hist=hist,
             fetched_on=days[320])
    before = (tmp_path / "panel.json").read_bytes()
    rng = random.Random(11)
    other = {t: {d: v * (1 + rng.gauss(0, 0.02)) for d, v in s.items()}
             for t, s in prices.items()}
    res = _refresh(tmp_path, prices=other, vix=vix, vxv=vxv, hist=hist,
                   fetched_on=days[-1])
    assert res["refused"] and not res["written"]
    assert (tmp_path / "panel.json").read_bytes() == before


def test_the_live_panel_lives_under_data_and_is_json():
    """CL-131 (addendum 633): no live store under `artifacts/`; the census's
    suffixes include .json and not .csv."""
    rel = P.LIVE.relative_to(REPO).as_posix()
    assert rel.startswith("data/") and rel.endswith(".json")


# ----------------------------------------------------------------- the loop

def test_the_loop_reads_the_produced_panel_not_the_retired_csv(tmp_path):
    L = _loop()
    # F49 / CL-149 (2026-10-08): the loop reads PANEL-I2, derived from the
    # produced I1 beside it — still never the retired CSV — and refuses I1
    # itself, because its fit and its record are keyed on what it read.
    assert L.PANEL == P.LIVE_I2 != P.RETIRED_PROXY_CSV
    assert L.DEFINITION == P.DEFINITION_I2
    i1 = tmp_path / "i1.json"
    hist = P.frozen_history()
    P.write_document(P.document(hist, built_through=max(hist)), i1)
    with pytest.raises(P.PanelContractBroken, match="PANEL-I1"):
        L.load_panel(i1)
    out = tmp_path / "csv_as_json.json"
    rows = {r["ts"]: {k: float(v) for k, v in r.items() if k != "ts"}
            for r in csv.DictReader(P.RETIRED_PROXY_CSV.open(encoding="utf-8"))}
    out.write_text(json.dumps(rows), encoding="utf-8")
    with pytest.raises(P.PanelContractBroken):
        L.load_panel(out)
    # ...and the frozen history file, which carries no identity either.
    with pytest.raises(P.PanelContractBroken, match="no definition"):
        L.load_panel(P.FROZEN_HISTORY)


def test_the_restart_guard_keys_on_the_definition(tmp_path):
    """Keyed on the bar alone, every bar the retired CSV called would read as
    already recorded and the produced panel's sweep would write nothing."""
    L = _loop()
    log = tmp_path / "calls.jsonl"
    log.write_text("\n".join(json.dumps(r) for r in [
        {"as_of_bar": "2024-01-02", "declared_regime": "RISK_ON_TREND",
         "fragility": {"p_exit_within_5": 0.1}},
        {"as_of_bar": "2024-01-03", "declared_regime": "RISK_ON_TREND",
         "panel_definition": L.DEFINITION},
    ]) + "\n", encoding="utf-8")
    assert L.recorded_bars(log) == {"2024-01-02", "2024-01-03"}
    assert L.recorded_bars(log, definition=L.DEFINITION) == {"2024-01-03"}
    assert L.recorded_bars(log, requiring=("fragility",),
                           definition=L.DEFINITION) == set()


def test_the_scorer_never_pools_two_definitions():
    L = _loop()
    legacy = [{"as_of_bar": f"2024-01-{d:02d}", "declared_regime": "RISK_ON_TREND",
               "fragility": {"p_exit_within_5": 0.2, "basis": "MODEL"},
               "forecast_5": {"candidate": {"RISK_ON_TREND": 1.0},
                              "climatology": {"RISK_ON_TREND": 1.0}}}
              for d in range(1, 21)]
    assert L.score_recorded_calls(legacy, definition=L.DEFINITION)["n_scored"] == 0
    assert L.score_recorded_calls(legacy, definition=L.LEGACY_DEFINITION)["n_scored"] == 15


def test_the_fragility_fit_is_pinned_when_the_sweep_grows():
    """The share is taken over calls through `fit_through` only, so adding
    calls after it leaves the fit — and its effective date — where it was."""
    L = _loop()
    states = ["RISK_ON_TREND", "RISK_OFF_TREND", "HIGH_VOLATILITY_DISLOCATION"]
    rng = random.Random(7)
    days = _days(1400, "2019-01-01")
    calls, st = [], states[0]
    for d in days:
        if rng.random() < 0.1:
            st = rng.choice(states)
        calls.append({"as_of_bar": d, "declared_regime": st,
                      "margin": round(rng.random(), 3)})
    panel = {d: {"vix": 15 + rng.random(), "term_ratio": 0.9, "participation": 0.4,
                 "rho_proxy": 0.2} for d in days}
    through = days[1000]
    a, _ = L.fragility_models(calls[:1100], panel, fit_through=through)
    b, _ = L.fragility_models(calls, panel, fit_through=through)
    assert a and b and a["effective_from"] == b["effective_from"]
    assert a["fit_end"] == b["fit_end"]
    c, _ = L.fragility_models(calls[:1100], panel)
    d_, _ = L.fragility_models(calls, panel)
    assert c["effective_from"] != d_["effective_from"], (
        "the unpinned twin must move, or this test pins nothing")


def test_a_refusal_and_a_stall_are_not_calls():
    L = _loop()
    row = L.panel_stall_row(newest_bar="2026-10-06", recorded_at="t",
                            panel_rows=10, note="x")
    assert "as_of_bar" not in row and row["note"] == "x"
    assert L.refresh_outcome(None).startswith("the refresh raised")
    assert "REFUSED" in L.refresh_outcome(
        {"built_through": "d", "added": 0, "refused": "why"})


def test_run_refresh_never_raises():
    L = _loop()

    def boom(**_):
        raise TimeoutError("vendor")
    assert L.run_refresh("2026-10-08", refresh=boom) is None
