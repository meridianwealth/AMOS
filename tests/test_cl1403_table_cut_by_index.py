"""F322 / CL-1403: the targeting table's cut orders patches by the fabric's
attention index, never by raw daily volatility across patches.

THE DEFECT (measured 2026-12-10, research/R-FABRIC-CONTRACT-2026-12-10.md
section 5.2 a): the allocator handed the cut a rank for the 8 focused
patches only, so every other patch tied at 10**6 and raw daily volatility
decided which of them filled the remaining slots (73 crypto rows; forex
0.2192 and spot metals 0.1142 out-indexed the crypto patches that took 66
of them). Every row also carried its volatility as `index_value` and claimed
"allocator focus order" as its basis.

PLANTS (RED on the shipped code) and their GREEN twins (same path, healthy).
The plants are the `test_plant_*` functions; research/R-CL1403-table-cut-by-index.md
section 12 names them.
"""

from __future__ import annotations

import datetime as _dt
import math

import pytest

from adaptive_apex.prospecting.emission import PatchOrder, run_tick
from adaptive_apex.prospecting.fabric_ledger import FabricLedger
from adaptive_apex.prospecting.focus_allocator import AllocationResult
from adaptive_apex.prospecting.frontier import Frontier
from adaptive_apex.prospecting.screening_gate import (
    ScreeningBuckets,
    ScreenOnTouchGate,
)
from adaptive_apex.prospecting.targeting_table import load as load_table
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
    """Every node approved: the plants are about the cut, not the screen."""

    def __init__(self):
        super().__init__(ScreeningBuckets(), {})

    def route(self, instrument, venue, asset_class, *, on):  # noqa: D401
        return _Verdict()


def _series(step):
    """300 daily closes alternating by +-step: daily vol rises with step."""
    end = _dt.date(2026, 9, 1)
    out, price = [], 100.0
    for i in range(300):
        price *= (1.0 + step) if i % 2 else (1.0 - step)
        out.append(((end - _dt.timedelta(days=299 - i)).isoformat(), price))
    return out


# Three patches. CRYPTO is the most volatile and the LOWEST index; FOREX is
# the quietest and the HIGHEST unfocused index; EQUITY is focused.
NODES = [
    ("AAPL.US", "eodhd", "equity", "equity/US/tech", 0.004),
    ("MSFT.US", "eodhd", "equity", "equity/US/tech", 0.006),
    ("DOGE-USD", "kraken", "crypto", "crypto/global/board-admitted", 0.05),
    ("SHIB-USD", "kraken", "crypto", "crypto/global/board-admitted", 0.06),
    ("EURUSD", "eodhd", "forex", "forex/global/majors", 0.002),
    ("GBPUSD", "eodhd", "forex", "forex/global/majors", 0.003),
]
INDEX = {"equity/US/tech": 0.90, "forex/global/majors": 0.22,
         "crypto/global/board-admitted": 0.07}
STEP = {n[0]: n[4] for n in NODES}


def _snapshot():
    nodes = tuple(InstrumentNode(instrument=i, venue=v, asset_class=c,
                                 market=p.split("/")[1],
                                 segment=p.split("/")[2])
                  for i, v, c, p, _ in NODES)
    return UniverseSnapshot(version="u-plant", taken_on=ON, all_nodes=nodes)


def _result(focus=("equity/US/tech",)):
    return AllocationResult(
        focus=tuple(focus), shadow=(), promoted=None, displaced=None,
        frontier=Frontier(as_of=ON), tier_grid={},
        index_values=dict(INDEX))


def _tick(tmp_path, allocator, top_n=4):
    table_path = tmp_path / "table.json"
    run_tick(snapshot=_snapshot(), gate=_Gate(),
             ledger=FabricLedger(tmp_path / "ledger.jsonl"),
             provider=lambda node: _series(STEP[node.instrument]),
             on=ON, table_path=table_path, top_n=top_n,
             allocator=allocator)
    return load_table(table_path).rows


def _order_allocator(focus=("equity/US/tech",)):
    def allocator(readings, ledger):
        return PatchOrder.from_allocation(_result(focus))
    return allocator


# ---- the allocator's side: every patch carries its index -----------------

def test_plant_the_cut_order_ranks_unfocused_patches_by_their_index():
    """RED on HEAD: the allocation exposed a rank for focused patches only."""
    order = _result().cut_order()
    assert order == ("equity/US/tech", "forex/global/majors",
                     "crypto/global/board-admitted")


def test_twin_focus_order_leads_the_cut_order_even_against_a_higher_index():
    """GREEN twin: a focused patch (a shadow promotion can focus a lower
    index) keeps its focus slot ahead of every unfocused patch."""
    r = AllocationResult(
        focus=("forex/global/majors",), shadow=(), promoted=None,
        displaced=None, frontier=Frontier(as_of=ON), tier_grid={},
        index_values=dict(INDEX))
    assert r.cut_order() == ("forex/global/majors", "equity/US/tech",
                             "crypto/global/board-admitted")


def test_twin_equal_indexes_break_by_patch_id_never_by_dict_order():
    r = AllocationResult(
        focus=(), shadow=(), promoted=None, displaced=None,
        frontier=Frontier(as_of=ON), tier_grid={},
        index_values={"b/x": 0.5, "a/x": 0.5, "c/x": 0.9})
    assert r.cut_order() == ("c/x", "a/x", "b/x")


# ---- the cut itself ---------------------------------------------------------

def test_plant_a_higher_index_quieter_patch_beats_a_volatile_lower_index_one(
        tmp_path):
    """RED on HEAD: two slots past the focused patch went to the most
    volatile crypto, though forex's index is three times crypto's."""
    rows = _tick(tmp_path, _order_allocator())
    assert [r.patch_id for r in rows] == [
        "equity/US/tech", "equity/US/tech",
        "forex/global/majors", "forex/global/majors"]


def test_plant_index_value_is_the_patch_index_not_the_daily_vol(tmp_path):
    """RED on HEAD: `index_value=reading.daily_vol`."""
    rows = _tick(tmp_path, _order_allocator(), top_n=6)
    for r in rows:
        assert r.index_value == pytest.approx(INDEX[r.patch_id])


def test_plant_rank_basis_names_the_order_that_was_applied(tmp_path):
    """RED on HEAD: every row claimed 'allocator focus order' while an
    unfocused row was placed by volatility. Each row now says whether it is
    focused or ordered by its patch index, and gives the index."""
    rows = _tick(tmp_path, _order_allocator(), top_n=6)
    by = {r.instrument: r.rank_basis for r in rows}
    assert "focused patch, allocator focus rank 1" in by["AAPL.US"]
    assert "allocator focus" not in by["EURUSD"]
    assert "unfocused patch, placed by its" in by["EURUSD"]
    assert "attention index 0.2200" in by["EURUSD"]
    assert "unfocused" in by["DOGE-USD"]
    assert "attention index 0.0700" in by["DOGE-USD"]


def test_twin_volatility_still_orders_rows_inside_one_patch(tmp_path):
    """GREEN twin: inside a patch the tie-break is daily vol, as shipped."""
    rows = _tick(tmp_path, _order_allocator(), top_n=6)
    inst = [r.instrument for r in rows]
    assert inst.index("MSFT.US") < inst.index("AAPL.US")
    assert inst.index("GBPUSD") < inst.index("EURUSD")
    assert inst.index("SHIB-USD") < inst.index("DOGE-USD")


def test_twin_focused_rows_fill_the_head_of_the_table(tmp_path):
    rows = _tick(tmp_path, _order_allocator(), top_n=6)
    assert [r.patch_id for r in rows][:2] == ["equity/US/tech"] * 2
    assert [r.patch_id for r in rows][-2:] == \
        ["crypto/global/board-admitted"] * 2


def test_twin_a_patch_the_allocator_never_indexed_sorts_last_and_says_so(
        tmp_path):
    """A patch with no index this tick has no merit to rank on: it follows
    every indexed patch, by vol, and its row carries index_value None."""
    def allocator(readings, ledger):
        r = _result()
        idx = dict(INDEX)
        del idx["forex/global/majors"]
        return PatchOrder.from_allocation(AllocationResult(
            focus=r.focus, shadow=(), promoted=None, displaced=None,
            frontier=r.frontier, tier_grid={}, index_values=idx))
    rows = _tick(tmp_path, allocator, top_n=6)
    assert [r.patch_id for r in rows][-2:] == ["forex/global/majors"] * 2
    fx = [r for r in rows if r.patch_id == "forex/global/majors"]
    assert all(r.index_value is None for r in fx)
    assert all("no attention index this tick" in r.rank_basis for r in fx)


def test_twin_the_a_priori_path_says_vol_and_claims_no_index(tmp_path):
    """No allocator: the v1 a-priori vol order stands, and index_value is
    None because no index exists (it was the vol before)."""
    rows = _tick(tmp_path, None, top_n=6)
    vols = [r.rank_basis for r in rows]
    assert all("a-priori vol ordering" in b for b in vols)
    assert all(r.index_value is None for r in rows)
    assert rows[0].instrument == "SHIB-USD"


def test_plant_the_detection_prober_reads_a_row_with_no_index(tmp_path):
    """RED on HEAD: `stage_probers` formatted index_value with :.3f, so a
    row carrying None (no index for its patch) raised instead of probing."""
    import json
    from adaptive_apex.health.opportunity_replay import (
        Opportunity, trace_opportunity)
    from adaptive_apex.health.stage_probers import EstateStageProber
    pros = tmp_path / "data" / "prospecting"
    pros.mkdir(parents=True)
    (tmp_path / "data" / "trials").mkdir()
    (tmp_path / "data" / "tester").mkdir()
    (pros / "universe_u-2026-09-08.json").write_text(json.dumps({"nodes": [
        {"instrument": "AKE-USD", "status": "listed",
         "catalogue": {"research_symbol": "AKE-USD.CC",
                       "bar_sizes": ["1d"]}}]}), encoding="utf-8")
    (pros / "targeting_table.json").write_text(json.dumps({"rows": [
        {"instrument": "AKE-USD", "index_value": None,
         "screen_status": "approved"}]}), encoding="utf-8")
    (tmp_path / "data" / "trials" / "kc4_pool.jsonl").write_text(
        "", encoding="utf-8")
    (tmp_path / "data" / "tester" / "registry.jsonl").write_text(
        "", encoding="utf-8")
    t = trace_opportunity(
        Opportunity(opportunity_id="OPP-T", date="2026-09-02",
                    asset="AKE-USD", move_type="daily_top_gainer",
                    size_bps=8840.0, duration_days=1.0),
        EstateStageProber(root=str(tmp_path)))
    det = next(s for s in t.states if s.stage == "detection")
    assert "index=none" in det.quantity


def test_plant_cl1426_the_freeze_branch_skips_with_none_not_a_number():
    """CL-1426, RED on HEAD: the allocator closure's freeze branch returned
    0, which run_tick reads as a rank map. Every return inside the closure
    is None or an order, never a bare constant."""
    import ast
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[1] / "scripts"
           / "run_prospecting.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.walk(ast.parse(src))
              if isinstance(n, ast.FunctionDef) and n.name == "allocator")
    consts = [r.value.value for r in ast.walk(fn)
              if isinstance(r, ast.Return) and isinstance(r.value, ast.Constant)]
    assert consts and all(c is None for c in consts), consts


def test_twin_cl1426_an_allocator_returning_none_still_writes_the_table(
        tmp_path):
    rows = _tick(tmp_path, lambda readings, ledger: None, top_n=6)
    assert len(rows) == 6
    assert all("a-priori vol ordering" in r.rank_basis for r in rows)


def test_twin_cl1426_a_non_order_return_is_named_not_an_attribute_error(
        tmp_path):
    with pytest.raises(TypeError, match="return None to skip"):
        _tick(tmp_path, lambda readings, ledger: 0, top_n=6)


def test_twin_a_legacy_rank_mapping_still_cuts_and_claims_no_index(tmp_path):
    """An allocator returning the old focus-rank mapping still works; its
    unranked patches are ordered by vol and their rows say so."""
    rows = _tick(tmp_path, lambda readings, ledger: {"equity/US/tech": 0},
                 top_n=6)
    assert [r.patch_id for r in rows][:2] == ["equity/US/tech"] * 2
    assert all(r.index_value is None for r in rows)
    doge = next(r for r in rows if r.instrument == "DOGE-USD")
    assert "daily vol" in doge.rank_basis
    assert "no attention index this tick" in doge.rank_basis
