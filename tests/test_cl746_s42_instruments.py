"""F53 / CL-746: the three §42 instruments (S1-1, S1-5, S1-6) are read, each with its ruled negative case.

Research: research/R-F53-cl740-745-746-747.md §C. Plants are RED on 95e33d60 (the readers return
NO_INSTRUMENT whatever the stores hold); twins are the same path, healthy.
"""
from __future__ import annotations

import json
import os
from datetime import date, timedelta

import pytest

from adaptive_apex.health import milestone_score as M
from adaptive_apex.health import s42_instruments as S

V = "value proposition"
R = "user reliance"
C = "continuation economics"


def _dates(n, start="2026-11-17"):
    d0 = date.fromisoformat(start)
    return [(d0 + timedelta(days=i)).isoformat() for i in range(n)]


def _estate(root, *, n=S.WINDOW + 1, start="2026-11-17", book_extra=0.0, sids=("S-A", "S-B"),
            void=(), equity_gbp=None, costs=True):
    """A book of legs each holding its own instrument. The instrument rises 0.1% a period; the leg earns the
    instrument's return plus `book_extra` a period. n points -> n - 1 returns, each with its
    comparator, so n = 64 gives exactly one 63-window after `start`."""
    ds = _dates(n, start)
    os.makedirs(root / "data" / "tester", exist_ok=True)
    os.makedirs(root / "data" / "cache", exist_ok=True)
    reg, state = [], []
    for k, sid in enumerate(sids):
        sym = f"X{k}.US"
        reg.append({"strategy_id": sid, "instrument": sym, "interval": "1d"})
        # The close IS the leg's equity when book_extra is 0 (the same floats), so an identical book's
        # excess is exactly 0, never float noise.
        px, eq, rows = 1.0, 1.0, []
        csv = ["date,value"]
        for i, d in enumerate(ds):
            if i:
                px *= 1.001
                eq = px if not book_extra else eq * (1.001 + book_extra * (1 if i % 2 else 0.5))
            csv.append(f"{d},{px!r}")
            rows.append([d, eq])
        state.append({"strategy_id": sid, "bar_equity": rows, "equity": eq, "last_date": ds[-1]})
        (root / "data" / "cache" / M._cache_name(sym)).write_text("\n".join(csv) + "\n", encoding="utf-8")
    (root / "data" / "tester" / "registry.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in reg), encoding="utf-8")
    (root / "data" / "tester" / "t1_state.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in state), encoding="utf-8")
    if void:
        os.makedirs(root / "config", exist_ok=True)
        (root / "config" / "void_evidence.yaml").write_text(
            "voided:\n  - strategy_ids: [" + ", ".join(void) + "]\n    ruling: test\n    ruled_on: '2026-10-01'\n",
            encoding="utf-8")
    if equity_gbp is not None:
        (root / "data" / "tester" / "t2_status.json").write_text(json.dumps(
            {"as_of": ds[-1], "framework": {"book": {"ibkr": {"reading": {
                "state": "MEASURED", "equity_gbp": equity_gbp}}}}}), encoding="utf-8")
    if costs:
        os.makedirs(root / "config", exist_ok=True)
        (root / "config" / "s42_running_cost.yaml").write_text(
            "costs:\n  - effective: '2026-11-16'\n    gbp_per_month: 100.0\n    hourly_rate_gbp: 0.0\n"
            "    basis: test\n", encoding="utf-8")
    return ds


def _read(fn, root, run_on, key):
    return fn(str(root), run_on, key)


# ------------------------------------------------------------------ S1-1 --

def test_plant_a_book_identical_to_its_baseline_reads_not_met(tmp_path):
    # F53 hand #8 (2026-12-22, A10): R-CL1159-1 RULED (addendum 1845 item 15): S1-1 reads O5h, NOT_MET only at
    # look 12, so the estate is twelve windows long (was one, n = S.WINDOW + 1); the assertion is unchanged.
    ds = _estate(tmp_path, n=S.WINDOW * S.GS_LOOKS + 1, book_extra=0.0)
    r = _read(M.read_value_proposition, tmp_path, ds[-1], V)
    assert (r.state, r.mode) == ("NOT_MET", "PAPER"), r


def test_twin_a_book_that_beats_its_baseline_every_period_reads_met(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002)
    r = _read(M.read_value_proposition, tmp_path, ds[-1], V)
    assert (r.state, r.mode, r.as_of) == ("MET", "PAPER", ds[-1]), r


def test_below_one_window_is_awaiting_its_horizon_and_says_how_far(tmp_path):
    ds = _estate(tmp_path, n=30, book_extra=0.002)
    r = _read(M.read_value_proposition, tmp_path, ds[-1], V)
    assert (r.state, r.reason) == ("UNMEASURED", "AWAITING_HORIZON")
    assert "29 of 63" in r.detail


def test_dates_on_or_before_the_ruling_day_never_enter_a_window(tmp_path):
    # P1: a winning record that ends on the ruling day is not a window.
    ds = _estate(tmp_path, n=S.WINDOW + 1, start="2026-09-01", book_extra=0.002)
    assert ds[-1] < S.WINDOW_START_AFTER
    r = _read(M.read_value_proposition, tmp_path, "2026-11-17", V)
    assert (r.state, r.reason) == ("UNMEASURED", "AWAITING_HORIZON")


def test_rows_dated_after_run_on_are_not_seen(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002)
    r = _read(M.read_value_proposition, tmp_path, ds[-2], V)
    assert r.reason == "AWAITING_HORIZON"


def test_plant_a_void_leg_is_not_in_the_book(tmp_path):
    # A void leg that loses every period would take the book below its baseline; voided, it is not read.
    # F53 hand #8 (2026-12-22, A10): R-CL1159-1 RULED (addendum 1845 item 15): S1-1 reads O5h, NOT_MET only at
    # look 12, so the estate is twelve windows long (was one, n = S.WINDOW + 1); the void leg now loses 1%
    # a period geometrically (was 0.01 a period linearly, which reaches 0 at period 100); the assertions are unchanged.
    ds = _estate(tmp_path, n=S.WINDOW * S.GS_LOOKS + 1, book_extra=0.002, sids=("S-A",))
    st = tmp_path / "data" / "tester" / "t1_state.jsonl"
    rows = [json.loads(x) for x in st.read_text(encoding="utf-8").splitlines()]
    bad = {"strategy_id": "S-VOID", "bar_equity": [[d, 0.99 ** i] for i, d in enumerate(ds)]}
    st.write_text("".join(json.dumps(r) + "\n" for r in rows + [bad]), encoding="utf-8")
    reg = tmp_path / "data" / "tester" / "registry.jsonl"
    reg.write_text(reg.read_text(encoding="utf-8") + json.dumps(
        {"strategy_id": "S-VOID", "instrument": "X0.US"}) + "\n", encoding="utf-8")
    assert _read(M.read_value_proposition, tmp_path, ds[-1], V).state == "NOT_MET"
    (tmp_path / "config" / "void_evidence.yaml").write_text(
        "voided:\n  - strategy_ids: [S-VOID]\n    ruling: test\n    ruled_on: '2026-10-01'\n", encoding="utf-8")
    assert _read(M.read_value_proposition, tmp_path, ds[-1], V).state == "MET"


def test_a_leg_with_no_cached_series_is_left_out_and_named(tmp_path):
    # ~~assert r.state == "MET" and "S-B" in r.detail~~ (struck 2026-12-22, F53 / CL-1337, session A1: the
    # register row names exactly this as the defect, a book judged on its survivors. The leg is still named;
    # the window is no longer read.)
    ds = _estate(tmp_path, book_extra=0.002)
    os.remove(tmp_path / "data" / "cache" / M._cache_name("X1.US"))
    r = _read(M.read_value_proposition, tmp_path, ds[-1], V)
    assert r.state == "UNMEASURED" and "S-B" in r.detail


def test_zero_excess_days_are_kept_not_dropped():
    # A tie is a measurement: 62 zeros and one +1% day is not a 1%-a-day edge.
    ser = [(f"2027-01-{i + 1:02d}", 0.001, 0.001) for i in range(S.WINDOW - 1)] + [("2027-03-05", 0.011, 0.001)]
    w = S.windows(ser)[0]
    assert w.n == S.WINDOW and not w.met


# ------------------------------------------------------------------ S1-5 --

def _decisions(kinds, start="2026-11-20"):
    return [S.Decision(klass=k, item=f"CL-{i}", decided_on=start, kind=kind)
            for i, (k, kind) in enumerate(kinds)]


def _with_window(tmp_path):
    return _estate(tmp_path, book_extra=0.002)


def test_reliance_waits_for_s1_1s_first_window(tmp_path, monkeypatch):
    ds = _estate(tmp_path, n=30, book_extra=0.002)
    monkeypatch.setattr(M, "s42_decisions", lambda root, run_on: _decisions([("rulings", "ACCEPT")]))
    r = _read(M.read_reliance, tmp_path, ds[-1], R)
    assert (r.state, r.reason) == ("UNMEASURED", "AWAITING_HORIZON")


def test_plant_every_recommendation_overridden_reads_not_met(tmp_path, monkeypatch):
    ds = _with_window(tmp_path)
    monkeypatch.setattr(M, "s42_decisions", lambda root, run_on: _decisions(
        [(k, "CHANGE") for k in S.CLASSES]))
    assert _read(M.read_reliance, tmp_path, ds[-1], R).state == "NOT_MET"


def test_twin_accepted_and_decided_inside_two_days_reads_met(tmp_path, monkeypatch):
    ds = _with_window(tmp_path)
    dec = _decisions([(k, "ACCEPT") for k in S.CLASSES])
    monkeypatch.setattr(M, "s42_decisions", lambda root, run_on: dec)
    for d in dec:
        S.record_ask(str(tmp_path), item=d.item, klass=d.klass, asked_on="2026-11-19", recorded_on="2026-11-19", by="test")
    r = _read(M.read_reliance, tmp_path, ds[-1], R)
    assert r.state == "MET", r


def test_unread_answers_never_count_as_accepts_for_met(tmp_path, monkeypatch):
    ds = _with_window(tmp_path)
    dec = _decisions([("rulings", "ACCEPT")] * 3 + [("rulings", "UNREAD")])
    monkeypatch.setattr(M, "s42_decisions", lambda root, run_on: dec)
    for d in dec:
        S.record_ask(str(tmp_path), item=d.item, klass=d.klass, asked_on="2026-11-20", recorded_on="2026-11-20", by="test")
    assert _read(M.read_reliance, tmp_path, ds[-1], R).state == "UNMEASURED"


def test_without_a_dated_ask_the_time_to_decide_is_unmeasured(tmp_path, monkeypatch):
    ds = _with_window(tmp_path)
    monkeypatch.setattr(M, "s42_decisions", lambda root, run_on: _decisions([("rulings", "ACCEPT")]))
    r = _read(M.read_reliance, tmp_path, ds[-1], R)
    assert r.state == "UNMEASURED" and S.ASKS_REL.replace(os.sep, "/") in r.detail.replace(os.sep, "/")


def test_a_slow_median_is_a_measured_fail(tmp_path, monkeypatch):
    ds = _with_window(tmp_path)
    dec = _decisions([("rulings", "ACCEPT")], start="2026-11-30")
    monkeypatch.setattr(M, "s42_decisions", lambda root, run_on: dec)
    S.record_ask(str(tmp_path), item=dec[0].item, klass="rulings", asked_on="2026-11-20", recorded_on="2026-11-20", by="test")
    assert _read(M.read_reliance, tmp_path, ds[-1], R).state == "NOT_MET"


def test_record_ask_refuses_an_unruled_class_and_reads_the_earliest(tmp_path):
    with pytest.raises(ValueError):
        S.record_ask(str(tmp_path), item="CL-1", klass="trading", asked_on="2026-11-20", recorded_on="2026-11-20", by="t")
    S.record_ask(str(tmp_path), item="CL-1", klass="rulings", asked_on="2026-11-22", recorded_on="2026-11-22", by="t")
    S.record_ask(str(tmp_path), item="CL-1", klass="rulings", asked_on="2026-11-20", recorded_on="2026-11-20", by="t")
    assert S.read_asks(str(tmp_path), "2026-11-30") == {"CL-1": "2026-11-20"}
    assert S.read_asks(str(tmp_path), "2026-11-19") == {}


# ------------------------------------------------------------------ S1-6 --

def test_plant_a_zero_edge_book_reads_not_met_at_any_capital(tmp_path):
    ds = _estate(tmp_path, book_extra=0.0, equity_gbp=1e9)
    assert _read(M.read_continuation, tmp_path, ds[-1], C).state == "NOT_MET"


def test_twin_an_edge_on_enough_capital_pays_for_the_running_cost(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002, equity_gbp=1e6)
    r = _read(M.read_continuation, tmp_path, ds[-1], C)
    assert (r.state, r.mode) == ("MET", "PAPER"), r


def test_an_edge_on_pilot_capital_does_not(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002, equity_gbp=25.0)
    assert _read(M.read_continuation, tmp_path, ds[-1], C).state == "NOT_MET"


def test_unmeasured_venue_equity_is_unmeasured_not_zero(tmp_path):
    ds = _estate(tmp_path, book_extra=0.002)
    r = _read(M.read_continuation, tmp_path, ds[-1], C)
    assert (r.state, r.reason) == ("UNMEASURED", "NO_RECORD")


def test_the_cost_is_a_dated_input_and_none_before_its_first_row():
    cs = [S.Cost("2026-11-16", 100.0, 0.0, "b"), S.Cost("2027-02-01", 150.0, 0.0, "b2")]
    assert S.cost_on(cs, "2026-11-15") is None
    assert S.cost_on(cs, "2027-01-31").gbp_per_month == 100.0
    assert S.cost_on(cs, "2027-02-01").gbp_per_month == 150.0


def test_the_shipped_cost_file_carries_the_ruled_figure_and_its_basis():
    from pathlib import Path
    root = str(Path(__file__).resolve().parents[1])
    c = S.cost_on(S.read_costs(root), "2026-11-17")
    assert (c.gbp_per_month, c.hourly_rate_gbp) == (100.0, 0.0) and "513b23c6" in c.basis


# ------------------------------------------------------------------ the scorer --

def test_no_reader_of_the_three_reads_no_instrument_any_more(tmp_path):
    for fn, key in ((M.read_value_proposition, V), (M.read_reliance, R), (M.read_continuation, C)):
        assert fn(str(tmp_path), "2026-11-17", key).reason != "NO_INSTRUMENT"


def test_the_s42_instrument_is_named():
    assert M.S42_INSTRUMENT == "adaptive_apex/health/s42_instruments.py"


def test_a_leg_is_compared_on_the_series_t1_replays_it_on_not_its_registry_key(tmp_path):
    # BH-ISUS-001's registry key is ISUS; T1 replays it on SPY.US (t0_parity.SERIES_SPEC). Read by the
    # registry key, the comparator found no file and left the leg out (measured on the live tree, 2026-11-17).
    ds = _estate(tmp_path, book_extra=0.002, sids=("BH-ISUS-001",))
    reg = tmp_path / "data" / "tester" / "registry.jsonl"
    reg.write_text(json.dumps({"strategy_id": "BH-ISUS-001", "instrument": "ISUS"}) + "\n", encoding="utf-8")
    cache = tmp_path / "data" / "cache"
    # ~~os.replace(cache / M._cache_name("X0.US"), cache / M._cache_name("SPY.US"))~~ (struck 2026-12-22,
    # F53 / CL-1193, session A1: since F57 / CL-813 T1 SCORES the ISUS leg on its trade route ISUS.LSE
    # (t0_parity.scoring_spec), so the comparator stands there; SPY.US alone no longer serves it.)
    os.replace(cache / M._cache_name("X0.US"), cache / M._cache_name("ISUS.LSE"))
    ws, n, left = M.s1_1_windows(str(tmp_path), ds[-1])
    assert (len(ws), left) == (1, [])
