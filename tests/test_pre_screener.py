"""P-R36 background pre-screener — stage 7 of the outstanding build.

Pins: untouched-only queueing in patch-index order with catalogue order
inside a patch (the ratified F4 resolution), the immediate yield when any
dual price is positive (sub-reserve only, never competing with looks), the
per-tick cap, one shared bucket store (a pre-screened verdict satisfies a
later touch with no re-screen), and every verdict ledgered.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from adaptive_apex.prospecting.budget_governor import BudgetGovernor, Envelope
from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES,
    FabricEvent,
    FabricLedger,
)
from adaptive_apex.prospecting.pre_screener import (
    pre_screen_tick,
    untouched_queue,
)
from adaptive_apex.prospecting.screening_gate import (
    ScreeningBuckets,
    ScreenOnTouchGate,
    crypto_screener_v1,
    equity_screener_v1,
)
from adaptive_apex.prospecting.universe_graph import (
    InstrumentNode,
    UniverseSnapshot,
)

REPO = Path(__file__).resolve().parents[1]
ZERO = {k: 0.0 for k in BUDGET_TYPES}


def _snapshot():
    return UniverseSnapshot(version="u1", taken_on="2026-09-02", all_nodes=(
        InstrumentNode(instrument="AAPL.US", venue="ibkr",
                       asset_class="equity", market="US", segment="tech"),
        InstrumentNode(instrument="MSFT.US", venue="ibkr",
                       asset_class="equity", market="US", segment="tech"),
        InstrumentNode(instrument="BTC-USD", venue="kraken",
                       asset_class="crypto", market="global",
                       segment="spot-route"),
        InstrumentNode(instrument="JPM.US", venue="ibkr",
                       asset_class="equity", market="US",
                       segment="financials"),
    ))


def _gate():
    return ScreenOnTouchGate(ScreeningBuckets(), {
        "equity": equity_screener_v1(pass_valid_until="2026-12-31"),
        "crypto": crypto_screener_v1(pass_valid_until="2026-12-31"),
    })


def _gov():
    return BudgetGovernor(Envelope.load(
        REPO / "data" / "prospecting" / "envelope_phase1.json"))


def _tick(tmp_path, gate, gov, **over):
    kwargs = dict(snapshot=_snapshot(), gate=gate, governor=gov,
                  spend_so_far=dict(ZERO),
                  ledger=FabricLedger(tmp_path / "fabric.jsonl"),
                  on="2026-09-02", tick_id="t1",
                  patch_rank={"crypto/global/spot-route": 0,
                              "equity/US/tech": 1})
    kwargs.update(over)
    return pre_screen_tick(**kwargs)


def test_queue_holds_only_untouched_in_patch_index_order():
    gate = _gate()
    gate.route("AAPL.US", "ibkr", "equity", on="2026-09-01")  # touched
    queue = untouched_queue(_snapshot(), gate,
                            patch_rank={"crypto/global/spot-route": 0,
                                        "equity/US/tech": 1})
    ids = [n.instrument for n in queue]
    assert "AAPL.US" not in ids                      # already verdicted
    assert ids[0] == "BTC-USD"                       # rank-0 patch first
    assert ids[1] == "MSFT.US"                       # then rank-1 patch
    assert ids[-1] == "JPM.US"                       # unranked patch last


def test_a_full_tick_screens_ahead_and_touch_finds_the_cache(tmp_path):
    gate, gov = _gate(), _gov()
    summary = _tick(tmp_path, gate, gov)
    assert summary["screened"] == 4 and summary["stopped_because"] == "queue drained"
    assert summary["by_bucket"]["approved"] == 3          # AAPL MSFT BTC
    assert summary["by_bucket"]["rejected_permanent"] == 1  # JPM

    calls = []
    def counting(instrument, venue, on):  # would be called on a re-screen
        calls.append(instrument)
        raise AssertionError("cached verdict should satisfy the touch")
    gate.screeners["equity"] = counting
    v = gate.route("MSFT.US", "ibkr", "equity", on="2026-09-15")
    assert v.bucket == "approved" and calls == []  # one store, no re-screen


def test_positive_dual_price_yields_immediately(tmp_path):
    gate, gov = _gate(), _gov()
    gov.dual_prices["data_fetch_cost"] = 0.3  # budget binds somewhere
    summary = _tick(tmp_path, gate, gov)
    assert summary["screened"] == 0
    assert "sub-reserve pool is empty" in summary["stopped_because"]


def test_the_per_tick_cap_bounds_the_pass(tmp_path):
    summary = _tick(tmp_path, _gate(), _gov(), max_screens=2)
    assert summary["screened"] == 2
    assert summary["stopped_because"] == "per-tick cap"


def test_every_prescreen_verdict_is_ledgered(tmp_path):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    _tick(tmp_path, _gate(), _gov(), ledger=ledger)
    rows = [e for e in FabricLedger.read_all(ledger.path)
            if e.event is FabricEvent.SCREEN_VERDICT]
    assert len(rows) == 4
    assert all("P-R36" in (e.findings or "") for e in rows)
