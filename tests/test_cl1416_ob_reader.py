"""F336 / CL-1416, the O-B reader (R-CL1416-1 Q1 RULED B, addendum 1757;
built PROVISIONAL under research/R-CL1416-creation-sole-source.md).

The gap: the targeting table carries `mode` and `cutover_ref` (Q3,
addendum 163), but creation's one reader, `load_targeting_rows`, drops
both, and the fabric's emitter wrote `mode="shadow"` on every tick. A
ruled cutover could not reach creation, and a flip written by hand was
overwritten on the next tick.

RED plants (fail on the base commit) and GREEN twins (same path, healthy).
"""

import json

import pytest

from adaptive_apex.prospecting import creation_universe_sync as cus


def _table(tmp_path, mode="shadow", cutover_ref=None, rows=None):
    rows = rows if rows is not None else [
        {"instrument": "BTC-USD", "venue": "kraken", "index_value": 2.0},
        {"instrument": "SONY.US", "venue": "ibkr", "index_value": 1.0},
    ]
    p = tmp_path / "targeting_table.json"
    p.write_text(json.dumps({"mode": mode, "cutover_ref": cutover_ref,
                             "row_count": len(rows), "rows": rows}),
                 encoding="utf-8")
    return str(p)


CELLS = [{"symbol": "BTC-USD.CC"}, {"symbol": "ETH-USD.CC"},
         {"symbol": "SONY.US"}, {"symbol": "EURUSD.FOREX"}]


# --- the reader carries mode and cutover_ref ---------------------------

def test_plant_reader_carries_mode_and_ref(tmp_path):
    """RED on base: no reader returns the table's mode."""
    v = cus.load_targeting_view(_table(tmp_path, "sole_source", "pre-reg#1"))
    assert v["present"] and v["mode"] == "sole_source"
    assert v["cutover_ref"] == "pre-reg#1" and len(v["rows"]) == 2


def test_twin_absent_table_is_not_an_empty_table(tmp_path):
    v = cus.load_targeting_view(str(tmp_path / "none.json"))
    assert v["present"] is False and v["rows"] == []
    bind, why = cus.source_binding(v)
    assert bind is False and "no targeting table" in why


# --- binding only on a referenced sole_source ---------------------------

def test_plant_sole_source_with_ref_binds_creation(tmp_path):
    """RED on base: a referenced sole_source table filters creation's cells."""
    v = cus.load_targeting_view(_table(tmp_path, "sole_source", "pre-reg#1"))
    bind, why = cus.source_binding(v)
    assert bind is True and "pre-reg#1" in why
    kept, dropped = cus.bind_to_table(CELLS, v["rows"])
    assert [c["symbol"] for c in kept] == ["BTC-USD.CC", "SONY.US"]
    assert dropped == 2


def test_twin_shadow_filters_nothing(tmp_path):
    """Q1 = B: until the cutover the table reorders and filters nothing."""
    v = cus.load_targeting_view(_table(tmp_path, "shadow"))
    bind, why = cus.source_binding(v)
    assert bind is False and "shadow" in why


@pytest.mark.parametrize("ref", [None, "", "   "])
def test_twin_sole_source_without_ref_is_refused(tmp_path, ref):
    """Q3: sole_source without its comparison record binds nothing."""
    v = cus.load_targeting_view(_table(tmp_path, "sole_source", ref))
    bind, why = cus.source_binding(v)
    assert bind is False and "REFUSED" in why and "cutover_ref" in why


def test_twin_sole_source_naming_nothing_is_refused(tmp_path):
    """A sole source with no rows is a fabric fault, never 'hunt nothing'."""
    v = cus.load_targeting_view(_table(tmp_path, "sole_source", "r", rows=[]))
    bind, why = cus.source_binding(v)
    assert bind is False and "REFUSED" in why and "names nothing" in why


def test_twin_sole_source_whose_rows_name_nothing_is_refused(tmp_path):
    """Found by break test #3: rows with no instrument bound creation to nothing."""
    v = cus.load_targeting_view(
        _table(tmp_path, "sole_source", "r", rows=[{"venue": "kraken"}]))
    bind, why = cus.source_binding(v)
    assert bind is False and "REFUSED" in why


def test_twin_unknown_mode_is_refused(tmp_path):
    v = cus.load_targeting_view(_table(tmp_path, "sole-source", "r"))
    bind, why = cus.source_binding(v)
    assert bind is False and "REFUSED" in why


def test_twin_bind_is_exact_never_a_base(tmp_path):
    """CL-1431's spelling rule holds in the filter: ASML.US keeps only ASML.US."""
    rows = [{"instrument": "ASML.US", "venue": "ibkr", "index_value": 1.0}]
    kept, dropped = cus.bind_to_table(
        [{"symbol": "ASML.US"}, {"symbol": "ASML.AS"}], rows)
    assert [c["symbol"] for c in kept] == ["ASML.US"] and dropped == 1


# --- the emitter carries a flip forward ----------------------------------

def test_plant_emitter_carries_a_flip_forward(tmp_path):
    """RED on base: the emitter wrote mode='shadow' every tick, so a flip
    never survived the next tick."""
    from adaptive_apex.prospecting.emission import carried_mode
    p = _table(tmp_path, "sole_source", "pre-reg#1")
    assert carried_mode(p) == ("sole_source", "pre-reg#1", "carried")


def test_twin_emitter_defaults_to_shadow(tmp_path):
    from adaptive_apex.prospecting.emission import carried_mode
    assert carried_mode(str(tmp_path / "none.json"))[:2] == ("shadow", None)
    assert carried_mode(_table(tmp_path, "shadow"))[:2] == ("shadow", None)


def test_twin_emitter_never_carries_an_unreferenced_flip(tmp_path):
    """A hand-written sole_source with no ref would crash TargetingTable's
    constructor; it is carried as shadow, with the reason, never as a crash."""
    from adaptive_apex.prospecting.emission import carried_mode
    mode, ref, why = carried_mode(_table(tmp_path, "sole_source", ""))
    assert (mode, ref) == ("shadow", None) and "REFUSED" in why


# --- the sweep wires the binding ----------------------------------------

def test_plant_sweep_reads_the_binding():
    """RED on base: the creation sweep reads the view and binds through it."""
    import inspect
    import scripts.loop_background as lb
    src = inspect.getsource(lb.main)
    assert "load_targeting_view" in src and "source_binding" in src
    assert "bind_to_table" in src
    assert src.index("bind_to_table") < src.index("attention_order(queues[c]")
