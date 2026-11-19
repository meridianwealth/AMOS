"""F207 / CL-806 (G40 CP-UNIVERSE-TWO-SOURCES): the traded universe, the order
edges and the eligibility records are reconciled by a check that fails when
they disagree. Every planted world below is PLANTED (sets passed in), never
read from the live estate, except the two tests named for the real tree.
Research: research/R-CL806-traded-universe-one-source.md."""
from __future__ import annotations

import pytest

from adaptive_apex.compliance import traded_universe_check as T

#: The world measured 2026-11-19 (research note section 8), planted here.
DECLARED = {"BTC-USD", "XRP-USD"}
EDGES = (T.Edge("kraken", frozenset({"BTC-USD", "BTC-GBP"}), True, "plant"),
         T.Edge("ibkr", frozenset({"ISUS", "SGLN", "CHFZAR"}), False, "plant"))
RECORDS = {("BTC-USD", "kraken"), ("ISUS", "ibkr"), ("SPUS", "ibkr"),
           ("XRP-USD", "kraken")}


def _edges(kraken=None, ibkr=None, ibkr_bounded=False):
    return (T.Edge("kraken", frozenset(kraken if kraken is not None
                                       else {"BTC-USD", "BTC-GBP"}), True, "plant"),
            T.Edge("ibkr", frozenset(ibkr if ibkr is not None
                                     else {"ISUS", "SGLN", "CHFZAR"}),
                   ibkr_bounded, "plant"))


def test_green_twin_the_measured_world_is_fully_carried():
    r = T.reconcile(declared=DECLARED, edges=EDGES, records=RECORDS)
    assert r.ok, "\n".join(r.lines())
    assert {f.key for f in r.findings} == set(T.KNOWN)


def test_red_plant_a_new_routable_instrument_nobody_declared_fails():
    """THE PLANT: an instrument added to the Kraken edge and to nothing else.
    G1 would never ask about it; the check must refuse it by name."""
    r = T.reconcile(declared=DECLARED,
                    edges=_edges(kraken={"BTC-USD", "BTC-GBP", "ETH-USD"}),
                    records=RECORDS)
    assert not r.ok
    assert {f.key for f in r.unknown} == {
        (T.ROUTABLE_UNDECLARED, "ETH-USD", "kraken"),
        (T.ROUTABLE_UNRECORDED, "ETH-USD", "kraken")}
    with pytest.raises(T.UniverseDisagrees, match="ETH-USD"):
        T.check(declared=DECLARED,
                edges=_edges(kraken={"BTC-USD", "BTC-GBP", "ETH-USD"}),
                records=RECORDS)


def test_red_plant_a_declared_instrument_no_edge_can_send_fails():
    r = T.reconcile(declared=DECLARED | {"SOL-USD"}, edges=EDGES, records=RECORDS)
    assert {f.key for f in r.unknown} == {
        (T.DECLARED_UNROUTABLE, "SOL-USD", "*"),
        (T.DECLARED_UNRECORDED, "SOL-USD", "*")}


def test_a_carried_disagreement_that_stops_being_true_fails_as_stale():
    """The other direction: BTC-GBP leaves the edge, KNOWN still carries it.
    A list of exceptions nobody strikes is a second stale source."""
    r = T.reconcile(declared=DECLARED, edges=_edges(kraken={"BTC-USD"}),
                    records=RECORDS)
    assert not r.ok and not r.unknown
    assert set(r.stale_known) == {
        (T.ROUTABLE_UNDECLARED, "BTC-GBP", "kraken"),
        (T.ROUTABLE_UNRECORDED, "BTC-GBP", "kraken")}


def test_an_unbounded_edge_is_named_and_a_bounded_one_is_not():
    open_ = T.find(DECLARED, _edges(ibkr_bounded=False), RECORDS)
    shut = T.find(DECLARED, _edges(ibkr_bounded=True), RECORDS)
    assert (T.EDGE_UNBOUNDED, "*", "ibkr") in {f.key for f in open_}
    assert (T.EDGE_UNBOUNDED, "*", "ibkr") not in {f.key for f in shut}


def test_agreeing_lists_have_no_findings_at_all():
    edges = (T.Edge("kraken", frozenset({"BTC-USD"}), True, "plant"),)
    assert T.find({"BTC-USD"}, edges, {("BTC-USD", "kraken")}) == ()


def test_the_cache_alias_is_the_only_normalisation():
    edges = (T.Edge("kraken", frozenset({"BTC-USD"}), True, "plant"),)
    assert T.find({"BTC-USD.CC"}, edges, {("BTC-USD", "kraken")}) == ()
    keys = {f.key for f in T.find({"BTCUSD"}, edges, {("BTC-USD", "kraken")})}
    assert (T.DECLARED_UNROUTABLE, "BTCUSD", "*") in keys


def test_every_carried_entry_states_a_basis():
    for k, basis in T.KNOWN.items():
        assert k[0] in T.KINDS, k
        assert len(basis.strip()) > 20, k


# ── the real tree ────────────────────────────────────────────────────────

def test_the_real_tree_reconciles():
    """The config, the adapters and the registry as committed. Fails the day
    any of the three moves without the others or without KNOWN."""
    r = T.check()
    assert r.declared == frozenset(DECLARED)


def test_the_kraken_edge_is_read_from_the_adapter_not_a_copy(monkeypatch):
    from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
    monkeypatch.setattr(LiveKrakenAdapter, "_ALLOWED_SYMBOLS",
                        set(LiveKrakenAdapter._ALLOWED_SYMBOLS) | {"ETH-USD"})
    with pytest.raises(T.UniverseDisagrees, match="ETH-USD"):
        T.check()
