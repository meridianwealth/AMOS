"""Envelope Q1 executed (ruled 2026-09-02, ratified 2026-09-07): the
governed acquisition fetch — cache first; EODHD metered against the
PER-DAY line; refusals and failures ledgered, never silent; entries
queued thread-safe and drained in node order."""

import json

import pytest

from adaptive_apex.prospecting.budget_governor import BudgetGovernor, Envelope
from adaptive_apex.prospecting.emission import governed_series_provider
from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES, FabricEntry, FabricEvent, FabricLedger)
from adaptive_apex.prospecting.universe_graph import InstrumentNode


def _envelope(tmp_path, daily_ceiling=100000.0):
    budgets = {k: {"ceiling": None, "unit": "u",
                   "basis": "test: no ceiling"} for k in BUDGET_TYPES}
    budgets["data_fetch_cost"] = {
        "ceiling": daily_ceiling, "unit": "eodhd_api_calls_per_day",
        "basis": "ratified 2026-09-07: eodhd 100,000 api calls per day; "
                 "crypto (binance-public) uncapped"}
    p = tmp_path / "envelope.json"
    p.write_text(json.dumps({"envelope_version": 1, "phase": "t",
                             "logged_on": "2026-09-07",
                             "budgets": budgets}), encoding="utf-8")
    return p


def _node(sym="NEWCOIN-USD"):
    return InstrumentNode(
        instrument=sym, venue="kraken", asset_class="crypto",
        market="global", segment="spot-route",
        catalogue={"research_symbol": f"{sym}.CC", "bar_sizes": ["1d"],
                   "source": "eodhd/binance-public"})


def _provider(tmp_path, fetch_fn, on="2026-09-07", ceiling=100000.0):
    ledger = FabricLedger(tmp_path / "ledger.jsonl")
    gov = BudgetGovernor(Envelope.load(_envelope(tmp_path, ceiling)))
    prov = governed_series_provider(
        tmp_path / "cache", governor=gov, ledger=ledger, on=on,
        fetch_fn=fetch_fn)
    return prov, ledger


def _seed_spend(ledger, on, amount):
    ledger.append(FabricEntry(
        entry_id=f"{on}-seed", event=FabricEvent.ACQUISITION_FETCH,
        recorded_on=on, occurred_at=on, patch_id="p",
        cost_vector={**{k: 0.0 for k in BUDGET_TYPES},
                     "data_fetch_cost": amount},
        findings="seeded spend"))


def test_miss_fetches_meters_and_queues_the_entry(tmp_path):
    calls = []
    prov, ledger = _provider(tmp_path,
                             lambda n: calls.append(n) or
                             [("2026-09-01", 1.0), ("2026-09-02", 1.1)])
    node = _node()
    series = prov(node)
    assert len(series) == 2 and len(calls) == 1
    entries = prov.drain_pending(node)
    assert len(entries) == 1
    assert entries[0].cost_vector["data_fetch_cost"] == 1.0
    assert "ratified 2026-09-07" in entries[0].findings
    assert prov.drain_pending(node) == []      # drained once


def test_ceiling_refusal_is_ledgerable_and_named(tmp_path):
    prov, ledger = _provider(tmp_path, lambda n: [("d", 1.0)])
    _seed_spend(ledger, "2026-09-07", 100000.0)   # today's quota gone
    node = _node()
    assert prov(node) is None
    entries = prov.drain_pending(node)
    assert len(entries) == 1 and "REFUSED" in entries[0].findings
    assert entries[0].cost_vector["data_fetch_cost"] == 0.0


def test_per_day_semantics_yesterdays_spend_does_not_count(tmp_path):
    prov, ledger = _provider(tmp_path, lambda n: [("d", 1.0)])
    _seed_spend(ledger, "2026-09-06", 100000.0)   # YESTERDAY's spend
    node = _node()
    assert prov(node) is not None                 # today starts fresh


def test_fetch_failure_is_ledgered_not_silent(tmp_path):
    def boom(n):
        raise RuntimeError("vendor 500")
    prov, _ = _provider(tmp_path, boom)
    node = _node()
    assert prov(node) is None
    entries = prov.drain_pending(node)
    assert len(entries) == 1 and "FAILED" in entries[0].findings
    assert "not an envelope refusal" in entries[0].findings


def test_cache_hit_never_fetches_or_queues(tmp_path):
    (tmp_path / "cache").mkdir()
    (tmp_path / "cache" / "HIT-USD_CC_daily.csv").write_text(
        "date,value\n2026-09-01,1.0\n", encoding="utf-8")
    calls = []
    prov, _ = _provider(tmp_path, lambda n: calls.append(n) or [("d", 1.0)])
    node = _node("HIT-USD")
    assert prov(node) == [("2026-09-01", 1.0)]
    assert calls == [] and prov.drain_pending(node) == []


def test_metering_accumulates_within_the_run(tmp_path):
    prov, ledger = _provider(tmp_path, lambda n: [("d", 1.0)], ceiling=2.0)
    a, b, c = _node("A-USD"), _node("B-USD"), _node("C-USD")
    assert prov(a) is not None
    assert prov(b) is not None
    assert prov(c) is None                # third call crosses ceiling 2
    assert any("REFUSED" in e.findings for e in prov.drain_pending(c))
