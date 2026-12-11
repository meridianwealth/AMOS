"""F323 / CL-1417: every targeting-table row carries the ruled provenance
fields 5 to 7 of contract Q1 (C-O2, ruled by Hussain 2026-12-10, "yes to q1",
research/R-FABRIC-CONTRACT-2026-12-10.md section 4.1): (5) which code wrote
it, (6) which data it stood on, (7) a pointer to its `fabric_ledger.jsonl`
decision record.

THE DEFECT (measured 2026-12-11 on the live table, sha256 617d8cfadc8b0fca,
research/R-CL1417-table-row-provenance.md section 6): 0 of 120 rows carry any
of the three; the row type has no field for them.

PLANTS (RED on the shipped code) are the `test_plant_*` functions; their
GREEN twins (same path, healthy) are the `test_twin_*` functions.
"""

from __future__ import annotations

import datetime as _dt
import json

import pytest

from adaptive_apex.prospecting.emission import (
    PatchOrder,
    cache_only_series_provider,
    run_tick,
)
from adaptive_apex.prospecting.fabric_ledger import (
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
from adaptive_apex.prospecting.targeting_table import (
    TargetingRow,
    TargetingTableMisuse,
    load as load_table,
)
from adaptive_apex.prospecting.universe_graph import (
    InstrumentNode,
    UniverseSnapshot,
)
from adaptive_apex.series.fingerprint import fingerprint_rows, fingerprint_text

ON = "2026-09-01"
CODE = {"kind": "tree", "release_id": None, "commit": "a" * 40}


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


def _series(step, n=300):
    end = _dt.date(2026, 9, 1)
    out, price = [], 100.0
    for i in range(n):
        price *= (1.0 + step) if i % 2 else (1.0 - step)
        out.append(((end - _dt.timedelta(days=n - 1 - i)).isoformat(), price))
    return out


NODES = [
    ("AAPL.US", "eodhd", "equity", "equity/US/tech", 0.004),
    ("MSFT.US", "eodhd", "equity", "equity/US/tech", 0.006),
    ("DOGE-USD", "kraken", "crypto", "crypto/global/board-admitted", 0.05),
    ("EURUSD", "eodhd", "forex", "forex/global/majors", 0.002),
]
STEP = {n[0]: n[4] for n in NODES}
INDEX = {"equity/US/tech": 0.90, "forex/global/majors": 0.22,
         "crypto/global/board-admitted": 0.07}


def _snapshot():
    nodes = tuple(InstrumentNode(instrument=i, venue=v, asset_class=c,
                                 market=p.split("/")[1],
                                 segment=p.split("/")[2])
                  for i, v, c, p, _ in NODES)
    return UniverseSnapshot(version="u-plant", taken_on=ON, all_nodes=nodes)


def _allocator(tick):
    """Writes the allocator's own INDEX_VALUE per patch and a FOCUS_DECISION
    for the focus, exactly the two kinds focus_allocator writes, then hands
    the cut its order."""
    def allocator(readings, ledger):
        for p, v in sorted(INDEX.items()):
            ledger.append(FabricEntry(
                entry_id=f"{tick}-idx-{p}", event=FabricEvent.INDEX_VALUE,
                recorded_on=ON, occurred_at=ON, patch_id=p,
                expected_value=v, ev_basis="planted index"))
        ledger.append(FabricEntry(
            entry_id=f"{tick}-focus-equity/US/tech",
            event=FabricEvent.FOCUS_DECISION, recorded_on=ON, occurred_at=ON,
            patch_id="equity/US/tech", expected_value=0.9,
            ev_basis="planted focus"))
        return PatchOrder.from_allocation(AllocationResult(
            focus=("equity/US/tech",), shadow=(), promoted=None,
            displaced=None, frontier=Frontier(as_of=ON), tier_grid={},
            index_values=dict(INDEX)))
    return allocator


def _tick(tmp_path, *, provider=None, allocator=None, tick_id=None,
          pins=(), ledger_name="ledger.jsonl", **kw):
    ledger = FabricLedger(tmp_path / ledger_name)
    for e in pins:
        ledger.append(e)
    table_path = tmp_path / "table.json"
    run_tick(snapshot=_snapshot(), gate=_Gate(), ledger=ledger,
             provider=provider or (lambda node: _series(STEP[node.instrument])),
             on=ON, table_path=table_path, top_n=10, tick_id=tick_id,
             allocator=allocator, **kw)
    return load_table(table_path), ledger


def _ledger_rows(ledger):
    return {e.entry_id: e for e in FabricLedger.read_all(ledger.path)}


# ---- (5) which code wrote it ---------------------------------------------

def test_plant_every_row_names_the_code_that_wrote_it(tmp_path):
    table, _ = _tick(tmp_path, code_ref=CODE)
    assert table.rows
    for r in table.rows:
        assert r.code_ref == CODE, r.instrument


def test_plant_the_default_code_ref_is_this_process_own_code(tmp_path):
    """Without a supplied code_ref the tick names the code it runs: the
    release id in a release, HEAD in a tree (live_root.code_identity)."""
    from adaptive_apex.governance import live_root as LR
    ident = LR.code_identity(LR.root_of(
        __import__("adaptive_apex.prospecting.emission",
                   fromlist=["x"]).__file__))
    table, _ = _tick(tmp_path)
    for r in table.rows:
        assert r.code_ref["kind"] == ident["kind"]
        assert r.code_ref["commit"] == ident["commit"]
        assert r.code_ref["release_id"] == ident["release_id"]


# ---- (6) which data it stood on ------------------------------------------

def test_plant_every_row_carries_the_fingerprint_of_the_series_it_read(tmp_path):
    table, _ = _tick(tmp_path, code_ref=CODE)
    for r in table.rows:
        want = fingerprint_rows(_series(STEP[r.instrument])).compact()
        assert r.data_ref["consumed"] == want, r.instrument


def test_plant_a_cache_read_names_its_file_and_that_file_digest(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    texts = {}
    for inst, *_ in NODES:
        safe = inst.replace("/", "-").replace(".", "_")
        body = "date,value\n" + "".join(
            f"{d},{v!r}\n" for d, v in _series(STEP[inst]))
        (cache / f"{safe}_daily.csv").write_text(body, encoding="utf-8")
        texts[inst] = (f"{safe}_daily.csv", body)
    table, _ = _tick(tmp_path, provider=cache_only_series_provider(cache),
                     code_ref=CODE)
    assert table.rows
    for r in table.rows:
        name, body = texts[r.instrument]
        src = r.data_ref["source"]
        assert src["file"].endswith(name)
        assert src["digest"] == fingerprint_text(body).digest


def test_twin_a_provider_that_names_no_file_says_so(tmp_path):
    """A provider without a source (a test lambda, or any future provider)
    still gives the consumed identity; the source reads 'not named' with a
    reason, never an empty identity (fingerprint.py's own rule)."""
    table, _ = _tick(tmp_path, code_ref=CODE)
    for r in table.rows:
        src = r.data_ref["source"]
        assert src["file"] is None and src["why"].strip()


# ---- (7) a pointer to its fabric_ledger decision record -------------------

def test_plant_every_row_points_at_its_look_in_the_ledger(tmp_path):
    table, ledger = _tick(tmp_path, code_ref=CODE)
    rows = _ledger_rows(ledger)
    for r in table.rows:
        lr = r.ledger_record
        assert lr["ledger"] == str(ledger.path)
        look = rows[lr["look"]]
        assert look.event is FabricEvent.LOOK and look.stage == "sentinel"
        assert f"{r.instrument}@{r.venue}" in look.entry_id
        # no allocator: the a-priori vol order placed it, and the LOOK is
        # the one record that order stood on.
        assert lr["decision"] == lr["look"]


def test_plant_an_allocated_row_points_at_its_focus_and_index_records(tmp_path):
    table, ledger = _tick(tmp_path, code_ref=CODE, allocator=_allocator(ON))
    rows = _ledger_rows(ledger)
    by = {r.instrument: r for r in table.rows}
    tech = by["AAPL.US"].ledger_record
    assert rows[tech["focus"]].event is FabricEvent.FOCUS_DECISION
    assert rows[tech["index"]].patch_id == "equity/US/tech"
    assert tech["decision"] == tech["focus"]
    fx = by["EURUSD"].ledger_record
    assert fx["focus"] is None
    assert rows[fx["index"]].event is FabricEvent.INDEX_VALUE
    assert fx["decision"] == fx["index"]


def test_plant_a_pinned_row_points_at_the_pin_that_governs_it(tmp_path):
    pin = FabricEntry(entry_id="pin-1", event=FabricEvent.PIN,
                      recorded_on=ON, occurred_at=ON,
                      patch_id="forex/global/majors",
                      reason="Hussain: watch the majors")
    table, ledger = _tick(tmp_path, code_ref=CODE, pins=(pin,),
                          allocator=_allocator(ON))
    fx = {r.instrument: r for r in table.rows}["EURUSD"]
    assert fx.pinned
    assert fx.ledger_record["lane"] == "pin-1"
    assert fx.ledger_record["decision"] == "pin-1"


def test_plant_a_rerun_points_at_its_own_tick_not_the_first(tmp_path):
    """A same-day re-run with its own tick id: the pointer resolves to the
    re-run's entries, read from what the tick appended, never rebuilt from
    a naming convention that the first tick also satisfies."""
    _tick(tmp_path, code_ref=CODE, allocator=_allocator(ON))
    table, ledger = _tick(tmp_path, code_ref=CODE, tick_id=f"{ON}-r2",
                          allocator=_allocator(f"{ON}-r2"))
    for r in table.rows:
        lr = r.ledger_record
        for k in ("look", "index", "focus"):
            if lr.get(k):
                assert lr[k].startswith(f"{ON}-r2-"), (r.instrument, k, lr[k])


# ---- the store: the three fields survive, and are shape-checked -----------

def test_plant_the_three_fields_survive_save_and_load(tmp_path):
    table, _ = _tick(tmp_path, code_ref=CODE, allocator=_allocator(ON))
    payload = json.loads((tmp_path / "table.json").read_text(encoding="utf-8"))
    for row in payload["rows"]:
        assert row["code_ref"] and row["data_ref"] and row["ledger_record"]
    assert all(r.code_ref and r.data_ref and r.ledger_record
               for r in table.rows)


def _row(**over):
    kw = dict(instrument="BTC-USD", venue="kraken", patch_id="crypto/majors",
              asset_class="crypto", rank_basis="planted rank 1",
              screen_ref="crypto_screening:BTC-USD:2026-07-30",
              recorded_on=ON)
    kw.update(over)
    return TargetingRow(**kw)


@pytest.mark.parametrize("field,value", [
    ("code_ref", {"kind": "tree", "release_id": None, "commit": None}),
    ("code_ref", {"kind": "laptop", "release_id": None, "commit": "a"}),
    ("data_ref", {"consumed": {"digest": ""}, "source": {"file": "x"}}),
    ("data_ref", {"consumed": {"digest": "abc"},
                  "source": {"file": None}}),
    ("ledger_record", {"ledger": "l.jsonl", "look": "", "decision": ""}),
    ("ledger_record", {"ledger": "l.jsonl", "look": "a", "decision": "z"}),
])
def test_plant_a_blank_or_malformed_provenance_field_is_refused(field, value):
    """R1, never blank: a field that is present must say something checkable
    (a code with neither a release nor a commit names nothing; a decision id
    that is not one of the row's own pointers points nowhere)."""
    with pytest.raises(TargetingTableMisuse):
        _row(**{field: value})


def test_twin_a_row_from_before_the_fields_still_loads(tmp_path):
    """A table written before CL-1417 (rows without the three keys) loads,
    and its rows read None: absent, never fabricated."""
    path = tmp_path / "old.json"
    row = {"instrument": "BTC-USD", "venue": "kraken",
           "patch_id": "crypto/majors", "asset_class": "crypto",
           "rank_basis": "old", "screen_ref": "s", "screen_status": "approved",
           "index_value": None, "pinned": False, "pin_reason": None,
           "recorded_on": ON, "bucket_id": None, "bucket_weight": None,
           "stamps": None}
    path.write_text(json.dumps({
        "store_version": 1, "spec_version": "amos_edge_prospecting_v4",
        "generated_on": ON, "ledger_ref": "l.jsonl", "mode": "shadow",
        "cutover_ref": None, "row_count": 1, "rows": [row]}),
        encoding="utf-8")
    r = load_table(path).rows[0]
    assert r.instrument == "BTC-USD"
    assert getattr(r, "code_ref", None) is None
    assert getattr(r, "data_ref", None) is None
    assert getattr(r, "ledger_record", None) is None
