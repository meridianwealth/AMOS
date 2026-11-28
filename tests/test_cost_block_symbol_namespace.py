"""`G34 CP-SYMBOL-NS` — a cost block resolved across TWO namespaces, by
reading the operator's declared trade route and never by guessing a suffix.

THE DEFECT
===========
The creation loop hunts the DATA-VENDOR spelling and every published cost
block keys on the VENUE's own symbol. Both are canonical in their own domain
and that is checked in code, not assumed:
`adaptive_apex/data_vendors/market_data.py` documents `BTC-USD.CC` and
`EURUSD.FOREX` as the vendor namespace, and
`adaptive_apex/data_vendors/routing.py` keys vendor routing on `.CC`; the
targeting table and the cost registry key on the venue's symbol.

So `cost_blocks_for(run_on).get(sym)` found **38 of the 148 published blocks
and missed 110**, and every missed cell was judged at a per-class constant.
This was invisible until ledger addendum 553 fixed the `as_of` crash that was
discarding all 148 blocks before any of them could be looked up.

WHY NO SUFFIX IS STRIPPED
==========================
`strip('.CC')` is the narrowest thing that would turn the measurement green,
and it would cross two namespaces silently — the *"a name match is not a
reference"* defect `scripts/mc_part_coverage.py` exists to catch. **The
translation is READ, not inferred:** `config/instrument_universe.yaml` carries
`trade_via: "BTC-USD @ kraken"` on every tradeable crypto row under the
operator contract in ledger addendum 132, and
`adaptive_apex/prospecting/creation_universe_sync.py` writes it for synced
rows. It names the venue as well as the instrument, so the route can be
VERIFIED against the block's own venue rather than trusted.

THE MEASUREMENT THAT SAYS IT IS A TRANSLATION AND NOT A HEURISTIC
==================================================================
Over the 1,276-entry merged universe the loop actually walks (hand file, then
the crypto sync, then catalogue discovery — the loop's own precedence):

      38   resolve by their own symbol
     110   resolve ONLY via the declared trade route
     ---
     148   which is EXACTLY the number of published blocks

The route spans the whole published set and leaves nothing over. A heuristic
would over- or under-reach; this lands on the number from both directions.
Pinned below so a drift in either file shows up here.
"""
from __future__ import annotations

import pathlib

import pytest
import yaml

from adaptive_apex.prospecting.cost_coverage import (
    TRADE_VIA_SEPARATOR, resolve_block_for_symbol)

REPO = pathlib.Path(__file__).resolve().parents[1]

#: A minimal block map in the shape `publish_cost_blocks` flattens to.
BLOCKS = {
    "ACA-USD": {"instrument": "ACA-USD", "venue": "kraken",
                "round_trip": 1.28, "source": "venue_measurement"},
    "ACA-USD.CC": {"instrument": "ACA-USD.CC", "venue": "kraken",
                   "round_trip": 0.99, "source": "published_under_vendor"},
    "USDCAD.FOREX": {"instrument": "USDCAD.FOREX", "venue": "ibkr",
                     "round_trip": 0.0042, "source": "venue_measurement"},
    "__error__": {"reason": "the loader died"},
}


# --------------------------------------------------------------------------
# THE TWO ROUTES, AND THEIR PRECEDENCE
# --------------------------------------------------------------------------

def test_the_entrys_own_symbol_wins_over_its_declared_trade_route():
    """A block published under the vendor spelling is a block somebody
    published under THAT identity; a trade route must not override an exact
    match. `ACA-USD.CC` and `ACA-USD` both have blocks here, deliberately."""
    r = resolve_block_for_symbol(BLOCKS, symbol="ACA-USD.CC",
                                 trade_via="ACA-USD @ kraken")
    assert r.found and r.route == "vendor_symbol"
    assert r.block["source"] == "published_under_vendor"


def test_the_trade_route_resolves_a_vendor_spelling_with_no_block_of_its_own():
    """The 110 — the whole point of the row."""
    r = resolve_block_for_symbol(BLOCKS, symbol="XYZ-USD.CC",
                                 trade_via="ACA-USD @ kraken")
    assert r.found and r.route == "trade_via"
    assert r.block["instrument"] == "ACA-USD"
    assert "declared trade route" in r.reason


def test_a_symbol_whose_suffix_is_already_the_venues_resolves_directly():
    """`.FOREX` is shared by both namespaces, which is why the fx rows worked
    before this build and the crypto ones did not."""
    r = resolve_block_for_symbol(BLOCKS, symbol="USDCAD.FOREX")
    assert r.found and r.route == "vendor_symbol"


# --------------------------------------------------------------------------
# **NO SUFFIX IS STRIPPED** — the pin that separates this from a heuristic
# --------------------------------------------------------------------------

def test_a_bare_form_with_a_block_does_NOT_resolve_without_a_declared_route():
    """**THE LOAD-BEARING PIN.**

    `ACA-USD` has a block. An entry spelled `ACA-USD.CC` with NO `trade_via`
    must still resolve NOTHING — because the only thing that may connect the
    two spellings is the operator's declaration, never this code's guess.

    If a future edit adds a suffix strip "to be helpful", this test is what
    fails, and it fails for the right reason: the strip would have been
    correct here and wrong wherever two namespaces disagree.
    """
    r = resolve_block_for_symbol(BLOCKS, symbol="ACA-USD.CC")
    # ACA-USD.CC has its own block in this fixture, so use one that does not:
    r2 = resolve_block_for_symbol(
        {k: v for k, v in BLOCKS.items() if k != "ACA-USD.CC"},
        symbol="ACA-USD.CC")
    assert not r2.found, (
        "a bare-form block was resolved for a vendor spelling with no "
        "declared trade route — a suffix is being stripped somewhere"
    )
    assert r2.route == "none"
    assert "declares no trade route" in r2.reason
    assert r.found  # the fixture's own block, unaffected


# --------------------------------------------------------------------------
# THE REFUSAL THIS FUNCTION EXISTS FOR
# --------------------------------------------------------------------------

def test_a_venue_disagreement_is_REFUSED_and_both_venues_are_named():
    """The instrument agreed and the venue did not, so the block prices a
    different market than the one this entry would be traded at.

    `cost_coverage`'s own collision rule: *"a cost silently taken from the
    wrong venue is worse than no cost, because no cost is declared."*
    """
    r = resolve_block_for_symbol(BLOCKS, symbol="BAR-USD.CC",
                                 trade_via="ACA-USD @ binance")
    assert not r.found and r.route == "none"
    assert "REFUSED" in r.reason
    assert "binance" in r.reason and "kraken" in r.reason, (
        "the refusal must name BOTH venues — a refusal that does not say "
        "what disagreed cannot be acted on"
    )


def test_a_matching_venue_in_any_case_is_accepted():
    """Venue names come from two hand-edited files; case is not a
    disagreement."""
    for spelling in ("kraken", "Kraken", "KRAKEN", " kraken "):
        r = resolve_block_for_symbol(BLOCKS, symbol="XYZ-USD.CC",
                                     trade_via=f"ACA-USD @ {spelling}")
        assert r.found, f"venue spelled {spelling!r} was refused"


# --------------------------------------------------------------------------
# EVERY ABSENCE IS NAMED — the reason becomes a cost basis
# --------------------------------------------------------------------------

@pytest.mark.parametrize("symbol,trade_via,needle", [
    ("ZZZ-USD.CC", None, "declares no trade route"),
    ("ZZZ-USD.CC", "ACA-USD", "names no venue"),
    ("ZZZ-USD.CC", f"{TRADE_VIA_SEPARATOR} kraken", "names no instrument"),
    ("ZZZ-USD.CC", "NOPE-USD @ kraken", "or for its trade route"),
    ("", None, "no symbol to resolve"),
])
def test_every_absence_says_what_was_tried(symbol, trade_via, needle):
    """These sentences are written into the cost basis of a judged cell, so
    an absence that cannot say what it looked for is a silent fallback."""
    r = resolve_block_for_symbol(BLOCKS, symbol=symbol, trade_via=trade_via)
    assert not r.found
    assert needle in r.reason, f"{r.reason!r} does not say {needle!r}"


def test_the_loader_sentinel_is_resolvable_from_neither_side():
    """`__error__` is not a symbol any venue lists. It cannot arrive as a
    `symbol`, but `trade_via` comes from a config file, so both are guarded."""
    assert not resolve_block_for_symbol(BLOCKS, symbol="__error__").found
    r = resolve_block_for_symbol(BLOCKS, symbol="X.CC",
                                 trade_via="__error__ @ kraken")
    assert not r.found and "sentinel" in r.reason


# --------------------------------------------------------------------------
# THE LIVE MEASUREMENT
# --------------------------------------------------------------------------

def _merged_universe():
    """Exactly the loop's own precedence: hand file, then the crypto sync,
    then catalogue discovery, each merging UNDER the last."""
    from adaptive_apex.prospecting.creation_universe_sync import merge_universes
    from adaptive_apex.prospecting.universe_files import machine_path   # R-CL244-5: under data/
    cfg = REPO / "config"
    uni = yaml.safe_load((cfg / "instrument_universe.yaml").read_text(
        encoding="utf-8"))
    for name in ("instrument_universe_synced.yaml",
                 "instrument_universe_discovered.yaml"):
        p = machine_path(name, REPO)
        if p.exists():
            extra = yaml.safe_load(p.read_text(encoding="utf-8"))
            if extra:
                uni = merge_universes(uni, extra)
    return [e for ents in uni.values() if isinstance(ents, list)
            for e in ents if isinstance(e, dict) and e.get("symbol")]


def test_the_two_routes_together_span_the_whole_published_block_set():
    """**The measurement that says translation rather than heuristic.**

    Routes found must equal the number of published blocks: every block is
    reachable by some entry, and no entry reaches a block that is not there.
    A heuristic would over- or under-reach; this lands on the number from
    both directions.

    Asserted as a RELATIONSHIP, not a literal — the universe and the
    targeting table both grow, and a hard-coded 148 would go stale and be
    struck rather than read.
    """
    import scripts.loop_background as lb
    blocks = lb.cost_blocks_for("2026-10-03 04:00")
    # ~~assert len(real) > 50, "the loader is failing; this measures nothing"~~
    # R-F74-4 (F74 / CL-317, 2026-10-19). The literal floor guarded the
    # swallowed NameError that published 0 of 120 blocks; it fired on a WORKING
    # loader once the weekly-ruled table held 20 rows (48 blocks), and it could
    # never see a PARTIAL load. What it stood for is now asserted directly: the
    # loader's own failure sentinels, and the row-by-row reconciliation of what
    # it published against what it was given.
    assert lb.cost_blocks_error("2026-10-03 04:00") is None, lb.cost_blocks_error("2026-10-03 04:00")
    for sentinel in ("__error__", "__fx_error__", "__missing__"):
        assert sentinel not in blocks, (sentinel, blocks.get(sentinel))
    real = {k: v for k, v in blocks.items() if not k.startswith("__")}
    assert real, "the loader published no block; this measures nothing"
    # INDEPENDENT of the loader's own reconciliation, so a broken mechanism
    # cannot pass by omitting its sentinel: every instrument the loader was
    # GIVEN (the targeting table plus the fx universe) is published or a
    # DECLARED clash drop.
    import json as _json
    _raw = _json.loads((REPO / "data" / "prospecting" / "targeting_table.json").read_text(encoding="utf-8"))
    _rows = list(_raw if isinstance(_raw, list) else _raw.get("rows", _raw.get("table", [])))
    _rows += lb._fx_targeting_rows()
    _given = {str(r.get("instrument")) for r in _rows if r.get("instrument")}
    _declared = set((blocks.get("__clash_dropped__") or {}).get("instruments") or ())
    _lost = sorted(_given - set(real) - _declared)
    assert not _lost, (f"{len(_lost)} targeted instrument(s) the loader was given published no "
                       f"block and are not a declared clash: {_lost[:8]}")

    routes = {"vendor_symbol": 0, "trade_via": 0, "none": 0}
    reached = set()
    for e in _merged_universe():
        r = resolve_block_for_symbol(blocks, symbol=e["symbol"],
                                     trade_via=e.get("trade_via"))
        routes[r.route] += 1
        if r.found:
            reached.add(r.block["instrument"])

    found = routes["vendor_symbol"] + routes["trade_via"]
    # ~~assert routes["trade_via"] > routes["vendor_symbol"]~~ — a PROPORTION of
    # a set whose make-up moved (28 fx and 8 ibkr rows keyed by their own
    # vendor symbol against 12 kraken crypto); R-F74-4. What the row exists for
    # is the MISMATCH itself: an entry that trades through another symbol must
    # resolve by that route, never by its own vendor symbol.
    assert routes["trade_via"] > 0, f"no entry resolved through its trade route — {routes}"
    mismatch_gone = []
    for e in _merged_universe():
        if e.get("trade_via"):
            r = resolve_block_for_symbol(blocks, symbol=e["symbol"], trade_via=e.get("trade_via"))
            if r.found and r.route == "vendor_symbol":
                mismatch_gone.append(e["symbol"])
    assert not mismatch_gone, (
        f"{mismatch_gone[:5]} carry a trade route and resolved by their own vendor "
        "symbol: the namespace mismatch this row exists for has gone away for them")
    assert found == len(real), (
        f"{found} entries resolved a block but {len(real)} are published; "
        f"the route no longer spans the published set exactly, so it has "
        f"become a heuristic. Unreached: "
        f"{sorted(set(real) - reached)[:8]}"
    )


def test_the_loop_resolves_the_block_through_this_function_and_not_by_get():
    """Pinned on the source: the branch runs only inside a live sweep.

    The old line was `_blk = cost_blocks_for(run_on).get(sym)`, which is the
    single-namespace lookup. Its absence is what this asserts.
    """
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert "resolve_block_for_symbol(" in src
    assert 'trade_via=spec.get("trade_via")' in src
    assert "cost_blocks_for(run_on).get(sym)" not in src, (
        "the single-namespace lookup is back; 110 of 148 blocks are being "
        "missed again"
    )
    assert "_why = _route.reason" in src, (
        "the fallback no longer carries the route's own reason, so a refused "
        "block and a missing one read the same in the cost basis"
    )
