"""F326 / CL-1406: an unmetered cost is never a measured zero, and every
acquisition proposal is costed.

THE DEFECT (measured 2026-12-10 by A6, research/R-FABRIC-CONTRACT-2026-12-10.md
section 5; re-measured 2026-12-11 by A3, research/data/R-CL1406/): every LOOK's
`cost_vector` read compute 0.0 although no writer meters compute (the sentinel
rows' own findings: "compute UNMETERED this phase ... not a measured zero");
`BudgetGovernor.spend_from_ledger` summed those zeros as spend, so the
envelope's compute line read 0 for ever; and 24,874 of 24,874
ACQUISITION_PROPOSAL rows carried `cost_vector: null`, though contract Q9
(ruled) says "Each proposal is costed; the spend is Hussain's call", and
"high value" means the patch would rank inside the daily cut.

PLANTS (RED on the shipped code) are the `test_plant_*` functions; their GREEN
twins (`test_twin_*`) run the same path and must hold before and after.
research/R-CL1406-unmetered-cost.md names them.
"""
from __future__ import annotations

import datetime as _dt

import pytest

from adaptive_apex.prospecting.budget_governor import (
    BudgetGovernor,
    BudgetLine,
    Envelope,
    EnvelopeBreach,
)
from adaptive_apex.prospecting.emission import (
    PatchOrder,
    governed_series_provider,
    run_tick,
)
from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES,
    FabricEntry,
    FabricEvent,
    FabricLedger,
)
from adaptive_apex.prospecting.focus_allocator import AllocationResult
from adaptive_apex.prospecting.frontier import Frontier
from adaptive_apex.prospecting.screening_gate import (
    ScreeningBuckets,
    ScreenOnTouchGate,
)
from adaptive_apex.prospecting.universe_graph import (
    InstrumentNode,
    UniverseSnapshot,
)

ON = "2026-09-01"


class _Verdict:
    def __init__(self):
        self.bucket = "approved"
        self.basis = "planted"
        self.screened_on = ON


class _Gate(ScreenOnTouchGate):
    def __init__(self):
        super().__init__(ScreeningBuckets(), {})

    def route(self, instrument, venue, asset_class, *, on):  # noqa: D401
        return _Verdict()


def _series(step):
    end = _dt.date(2026, 9, 1)
    out, price = [], 100.0
    for i in range(300):
        price *= (1.0 + step) if i % 2 else (1.0 - step)
        out.append(((end - _dt.timedelta(days=299 - i)).isoformat(), price))
    return out


# equity is focused and holds a node with NO data (IBM.US); crypto has the
# lowest index and also holds a node with no data (PEPE-USD).
NODES = [
    ("AAPL.US", "eodhd", "equity", "equity/US/tech", 0.004),
    ("MSFT.US", "eodhd", "equity", "equity/US/tech", 0.006),
    ("IBM.US", "eodhd", "equity", "equity/US/tech", None),
    ("EURUSD", "eodhd", "forex", "forex/global/majors", 0.002),
    ("GBPUSD", "eodhd", "forex", "forex/global/majors", 0.003),
    ("DOGE-USD", "kraken", "crypto", "crypto/global/board-admitted", 0.05),
    ("PEPE-USD", "kraken", "crypto", "crypto/global/board-admitted", None),
]
INDEX = {"equity/US/tech": 0.90, "forex/global/majors": 0.22,
         "crypto/global/board-admitted": 0.07}
STEP = {n[0]: n[4] for n in NODES}


def _snapshot():
    nodes = tuple(InstrumentNode(instrument=i, venue=v, asset_class=c,
                                 market=p.split("/")[1], segment=p.split("/")[2])
                  for i, v, c, p, _ in NODES)
    return UniverseSnapshot(version="u-plant", taken_on=ON, all_nodes=nodes)


def _allocator(readings, ledger):
    return PatchOrder.from_allocation(AllocationResult(
        focus=("equity/US/tech",), shadow=(), promoted=None, displaced=None,
        frontier=Frontier(as_of=ON), tier_grid={}, index_values=dict(INDEX)))


def _envelope(**ceilings):
    lines = {}
    for k in BUDGET_TYPES:
        unit = {"data_fetch_cost": "eodhd_api_calls_per_day",
                "compute": "unmetered_units"}.get(k, "units")
        lines[k] = BudgetLine(ceiling=ceilings.get(k), unit=unit,
                              basis="planted")
    return Envelope(phase="phase-1", logged_on=ON, lines=lines)


def _governed(tmp_path, ledger, gov=None):
    gov = gov or BudgetGovernor(_envelope(data_fetch_cost=100000.0))

    def fetch(node):
        raise RuntimeError("planted: vendor has no series")

    return governed_series_provider(tmp_path / "cache", governor=gov,
                                    ledger=ledger, on=ON, fetch_fn=fetch)


def _tick(tmp_path, *, provider=None, top_n=4):
    ledger = FabricLedger(tmp_path / "ledger.jsonl")
    if provider is None:
        def provider(node):
            s = STEP[node.instrument]
            return None if s is None else _series(s)
    elif provider == "governed":
        cached = {i for i, *_rest in NODES if STEP[i] is not None}
        gov_provider = _governed(tmp_path, ledger)

        def provider(node, _g=gov_provider):
            if node.instrument in cached:
                return _series(STEP[node.instrument])
            return _g(node)
        provider.drain_pending = gov_provider.drain_pending
        if hasattr(gov_provider, "fetch_cost"):
            provider.fetch_cost = gov_provider.fetch_cost
    run_tick(snapshot=_snapshot(), gate=_Gate(), ledger=ledger,
             provider=provider, on=ON, table_path=tmp_path / "table.json",
             top_n=top_n, allocator=_allocator)
    return FabricLedger.read_all(ledger.path)


def _by(entries, event, stage=None):
    return [e for e in entries if e.event is event
            and (stage is None or e.stage == stage)]


# ---- 1. a LOOK says UNMETERED, never 0.0, for what no writer meters ---------

def test_plant_a_sentinel_look_writes_compute_unmetered_not_zero(tmp_path):
    """RED on HEAD: the sentinel row wrote compute 0.0 beside the words
    'compute UNMETERED this phase ... not a measured zero'."""
    looks = _by(_tick(tmp_path), FabricEvent.LOOK, "sentinel")
    assert looks
    assert all(e.cost_vector["compute"] is None for e in looks)


def test_twin_a_sentinel_look_keeps_its_true_zeros_numeric(tmp_path):
    """GREEN twin: the six types a statistics look truly does not spend
    (no model call, no KC4 trial, no capital, no attention, no fetch on a
    cache read) stay measured zeros; only compute is unmetered."""
    looks = _by(_tick(tmp_path), FabricEvent.LOOK, "sentinel")
    for e in looks:
        for k in BUDGET_TYPES:
            if k != "compute":
                assert e.cost_vector[k] == 0.0, k


# ---- 2. the spend fold reads UNMEASURED, never a sum of declared gaps --------

def _look(i, compute, recorded_on=ON):
    cv = {k: 0.0 for k in BUDGET_TYPES}
    cv["compute"] = compute
    return FabricEntry(entry_id=f"look-{i}", event=FabricEvent.LOOK,
                       recorded_on=recorded_on, occurred_at=recorded_on,
                       patch_id="equity/US/tech", stage="sentinel",
                       cost_vector=cv)


def _fetch_row(i, calls):
    cv = {k: 0.0 for k in BUDGET_TYPES}
    cv["data_fetch_cost"] = calls
    return FabricEntry(entry_id=f"fetch-{i}",
                       event=FabricEvent.ACQUISITION_FETCH, recorded_on=ON,
                       occurred_at=ON, patch_id="equity/US/tech",
                       cost_vector=cv)


def test_plant_the_spend_fold_reads_compute_unmeasured_over_legacy_zeros(
        tmp_path):
    """RED on HEAD: 104,491 legacy LOOK rows carry compute 0.0 that no
    writer ever metered; the fold read them as 'nothing spent'."""
    led = FabricLedger(tmp_path / "l.jsonl")
    led.append(_look(1, 0.0))            # a legacy row, as written to date
    led.append(_fetch_row(1, 1.0))
    spend = BudgetGovernor.spend_from_ledger(led.path)
    assert spend["compute"] is None
    by_period = BudgetGovernor.spend_by_period(
        _envelope(data_fetch_cost=100000.0), led.path, ON)
    assert by_period["compute"] is None


def test_twin_the_spend_fold_still_sums_what_is_metered(tmp_path):
    """GREEN twin: the metered fetch line sums exactly as before."""
    led = FabricLedger(tmp_path / "l.jsonl")
    led.append(_fetch_row(1, 1.0))
    led.append(_fetch_row(2, 1.0))
    led.append(_look(1, 0.0))
    assert BudgetGovernor.spend_from_ledger(led.path)["data_fetch_cost"] == 2.0
    assert BudgetGovernor.spend_by_period(
        _envelope(data_fetch_cost=100000.0), led.path, ON
    )["data_fetch_cost"] == 2.0


# ---- 3. the governor cannot check a ceiling against an unmetered cost -------

def test_plant_an_unmetered_cost_against_a_ceiling_fails_closed():
    """RED on HEAD: a ceilinged line asked an unmetered cost cannot know its
    room, so it refuses (R4 clause c, fail-closed P-R4)."""
    gov = BudgetGovernor(_envelope(compute=10.0))
    cv = {k: 0.0 for k in BUDGET_TYPES}
    cv["compute"] = None
    with pytest.raises(EnvelopeBreach, match="UNMETERED"):
        gov.authorise_look(cost_vector=cv, expected_gain=1.0,
                           spend_so_far={"compute": 0.0})


def test_plant_an_unmetered_cost_on_an_unbound_line_is_authorised():
    """RED on HEAD (None could not be compared); the live envelope's compute line has no ceiling; an
    unmetered compute cost there decides nothing and passes."""
    gov = BudgetGovernor(_envelope(data_fetch_cost=100000.0))
    cv = {k: 0.0 for k in BUDGET_TYPES}
    cv["compute"] = None
    cv["data_fetch_cost"] = 1.0
    ok, why = gov.authorise_look(cost_vector=cv, expected_gain=1.0,
                                 spend_so_far={"data_fetch_cost": 0.0,
                                               "compute": None})
    assert ok, why


# ---- 4. every proposal is costed, and says where its patch sits -------------

def test_plant_every_acquisition_proposal_carries_the_fetch_cost(tmp_path):
    """RED on HEAD: 24,874 of 24,874 proposals carried cost_vector null."""
    props = _by(_tick(tmp_path, provider="governed"),
                FabricEvent.ACQUISITION_PROPOSAL)
    assert {e.entry_id.split("-acq-")[1] for e in props} == {
        "IBM.US@eodhd", "PEPE-USD@kraken"}
    for e in props:
        assert e.cost_vector is not None
        assert set(e.cost_vector) == set(BUDGET_TYPES)
        assert e.cost_vector["data_fetch_cost"] == 1.0
        assert e.cost_vector["compute"] is None


def test_plant_a_proposal_inside_the_cut_is_proposed_below_it_recorded(
        tmp_path):
    """RED on HEAD: a proposal was the same row whether its patch would
    rank inside the daily cut or not (Q9: below the cut the shortfall is
    recorded, not proposed). top_n=4: the focused equity patch and forex
    fill the table; crypto is below the cut."""
    props = {e.entry_id.split("-acq-")[1]: e
             for e in _by(_tick(tmp_path, provider="governed", top_n=4),
                          FabricEvent.ACQUISITION_PROPOSAL)}
    assert "inside the daily cut" in props["IBM.US@eodhd"].reason
    assert "below the daily cut" in props["PEPE-USD@kraken"].reason
    assert "not proposed" in props["PEPE-USD@kraken"].reason


def test_plant_with_room_on_the_table_every_proposal_is_inside(tmp_path):
    """RED on HEAD (no reason named the cut): a table with room has no cut to fall below."""
    props = _by(_tick(tmp_path, provider="governed", top_n=50),
                FabricEvent.ACQUISITION_PROPOSAL)
    assert len(props) == 2
    assert all("inside the daily cut" in e.reason for e in props)


def test_plant_a_provider_without_a_fetch_route_says_the_cost_is_unmetered(
        tmp_path):
    """RED on HEAD (cost null): a cache-only provider has no costed fetch; its proposal
    says the fetch cost is UNMETERED rather than inventing a figure."""
    props = _by(_tick(tmp_path), FabricEvent.ACQUISITION_PROPOSAL)
    assert len(props) == 2
    for e in props:
        assert e.cost_vector is not None
        assert e.cost_vector["data_fetch_cost"] is None


def test_twin_the_proposal_count_and_the_ready_rate_fold_are_unchanged(
        tmp_path):
    """GREEN twin: one proposal row per unfetched node, exactly as before, so
    `ledger_folds.gate_feedback` counts the same not-ready rows."""
    from adaptive_apex.prospecting.ledger_folds import gate_feedback
    entries = _tick(tmp_path, provider="governed", top_n=4)
    rates, _why = gate_feedback(entries)
    assert rates == {"crypto/global/board-admitted": 0.0,
                     "equity/US/tech": 0.0}
