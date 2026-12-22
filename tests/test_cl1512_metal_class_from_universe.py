r"""F90 / CL-1512 — a spot commodity's class is read from the universe's own
`commodity:` key, not only from a code list.

The row (vault `05-build/open-items.md`, CL-1512): *"The asset class of a spot
metal is read from a code list (`SPOT_METAL_ISO_CODES`), not from the
universe's own `commodity:` key: two owners of one fact"*; *"a commodity the
universe declares outside that list would class as fx"*.

Measured 2026-12-22 (research/R-CL1512-metal-class-from-universe.md): ISO 4217
List One (published 2026-09-17) codes exactly four metals, so the list cannot
see any other spot commodity; the hand universe carries `commodity:` on the
four `.FOREX` metals AND on seven `.US` fund rows, where the key names the
fund's exposure, not its class. Both halves are pinned here: the plant (a
declared spot commodity outside the list) and the twins (a fund row stays
equity; every class the live universe resolves is unchanged).
"""
from __future__ import annotations

import inspect
import pathlib

import pytest
import yaml

from adaptive_apex.testing import asset_access as aa

REPO = pathlib.Path(__file__).resolve().parents[1]


def _uni(*rows, bucket="commodities"):
    return {bucket: [dict(r) for r in rows]}


class _EmptyRegistry:
    schedules = ()


# ───────────────────────────── the plant: a declared commodity off the list

def test_PLANT_a_spot_commodity_the_universe_declares_off_the_iso_list_is_commodity():
    """RED on HEAD: the code list cannot see copper, so the parse said fx and
    paper would charge a currency's side cost to a commodity."""
    uni = _uni({"symbol": "XCUUSD.FOREX", "source": "eodhd", "commodity": "copper"})
    assert aa.class_from_suffix("XCUUSD.FOREX") == "fx", "the suffix alone says fx"
    assert aa.asset_class_of("XCUUSD.FOREX", registry=_EmptyRegistry(),
                             universe=uni) == "commodity"
    assert aa.class_basis("XCUUSD.FOREX", registry=_EmptyRegistry(),
                          universe=uni) == ("commodity", "universe")


def test_PLANT_the_vendor_catalogues_own_off_list_code_classes_commodity_once_declared():
    """`XBRUSD` is in the vendor's cached FOREX catalogue
    (`data/cache/catalogue_forex.json`, eodhd exchange-symbol-list/FOREX,
    fetched 2026-09-09, 942 pairs) and `XBR` is no ISO 4217 code (List One,
    published 2026-09-17). Admitted to the universe as a commodity, it read fx
    before this build. The key's value here is this test's own label."""
    uni = _uni({"symbol": "XBRUSD.FOREX", "source": "eodhd", "commodity": "declared"},
               bucket="research_only")
    assert "XBR" not in aa.SPOT_METAL_ISO_CODES
    assert aa.class_basis("XBRUSD.FOREX", registry=_EmptyRegistry(),
                          universe=uni) == ("commodity", "universe")


def test_PLANT_an_unsuffixed_spot_symbol_the_universe_declares_is_commodity_not_unresolved():
    uni = _uni({"symbol": "XCUUSD", "commodity": "copper"})
    assert aa.class_from_suffix("XCUUSD") is None
    assert aa.asset_class_of("XCUUSD", registry=_EmptyRegistry(),
                             universe=uni) == "commodity"


# ───────────────────────────── the twins: what must NOT move

def test_TWIN_a_fund_row_carrying_commodity_stays_equity():
    """`USO.US commodity: wti_crude` names the fund's exposure. The fund is a
    listed security and pays the equity side cost: the key declares a class
    only on a spot spelling."""
    uni = _uni({"symbol": "USO.US", "commodity": "wti_crude"}, bucket="research_only")
    assert aa.asset_class_of("USO.US", registry=_EmptyRegistry(),
                             universe=uni) == "equity"
    assert aa.class_basis("USO.US", registry=_EmptyRegistry(),
                          universe=uni) == ("equity", "suffix")


def test_TWIN_a_crypto_row_carrying_commodity_stays_crypto():
    uni = _uni({"symbol": "PAXG-USD.CC", "commodity": "gold"}, bucket="crypto")
    assert aa.asset_class_of("PAXG-USD.CC", registry=_EmptyRegistry(),
                             universe=uni) == "crypto"


def test_TWIN_the_four_iso_metals_stay_commodity_with_or_without_the_key():
    for sym in ("XAUUSD.FOREX", "XAGUSD.FOREX", "XPTUSD.FOREX", "XPDUSD.FOREX"):
        assert aa.asset_class_of(sym, registry=_EmptyRegistry(),
                                 universe={}) == "commodity", sym
        assert aa.class_basis(sym, registry=_EmptyRegistry(),
                              universe={}) == ("commodity", "iso4217"), sym


def test_TWIN_a_currency_pair_stays_fx():
    uni = _uni({"symbol": "EURUSD.FOREX", "role": "commodity-currency"}, bucket="forex")
    assert aa.class_basis("EURUSD.FOREX", registry=_EmptyRegistry(),
                          universe=uni) == ("fx", "suffix")


def test_TWIN_a_registered_schedule_still_wins_over_the_universe():
    class _S:
        instrument_id = "XCUUSD.FOREX"
        asset_class = "fx"

    class _R:
        schedules = (_S(),)
    uni = _uni({"symbol": "XCUUSD.FOREX", "commodity": "copper"})
    assert aa.class_basis("XCUUSD.FOREX", registry=_R(), universe=uni) == ("fx", "schedule")


def test_TWIN_an_unclassable_symbol_still_returns_None():
    assert aa.class_basis("NOSUFFIX", registry=_EmptyRegistry(),
                          universe={}) == (None, None)


# ───────────────────────────── the default read: the code root's hand file

def test_the_default_read_is_the_hand_file_and_it_declares_the_four_metals():
    decl, err = aa.universe_commodities()
    assert err is None, err
    assert {k: decl[k] for k in ("XAUUSD.FOREX", "XAGUSD.FOREX",
                                 "XPTUSD.FOREX", "XPDUSD.FOREX")} == {
        "XAUUSD.FOREX": "gold", "XAGUSD.FOREX": "silver",
        "XPTUSD.FOREX": "platinum", "XPDUSD.FOREX": "palladium"}


def test_an_unreadable_hand_file_falls_back_to_the_parse_and_says_so(tmp_path):
    decl, err = aa.universe_commodities(root=tmp_path)
    assert decl == {} and err and "instrument_universe.yaml" in err
    # the class is still the code list's, exactly the answer before CL-1512
    assert aa.class_basis("XAUUSD.FOREX", registry=_EmptyRegistry(),
                          root=tmp_path) == ("commodity", "iso4217")


def test_a_hand_file_edit_is_read_without_a_restart(tmp_path):
    cfg = tmp_path / "config"
    cfg.mkdir()
    hand = cfg / "instrument_universe.yaml"
    hand.write_text(yaml.safe_dump({"forex": [{"symbol": "XCUUSD.FOREX"}]}),
                    encoding="utf-8")
    assert aa.asset_class_of("XCUUSD.FOREX", registry=_EmptyRegistry(),
                             root=tmp_path) == "fx"
    import os
    hand.write_text(yaml.safe_dump({"commodities": [
        {"symbol": "XCUUSD.FOREX", "commodity": "copper"}]}), encoding="utf-8")
    st = hand.stat()
    os.utime(hand, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000))
    assert aa.asset_class_of("XCUUSD.FOREX", registry=_EmptyRegistry(),
                             root=tmp_path) == "commodity"


def test_the_machine_writers_never_emit_a_commodity_key():
    """Why reading the HAND file alone is exact, not an approximation: the
    synced and discovered universes are written from fixed row literals that
    carry no `commodity:` key. If either ever does, this goes red and the
    read must move to `universe_files.load_universe`."""
    from adaptive_apex.prospecting import catalogue_discovery, creation_universe_sync
    assert '"commodity"' not in inspect.getsource(
        creation_universe_sync.build_synced_universe)
    assert "commodity" not in inspect.getsource(catalogue_discovery)


# ───────────────────────────── measured: nothing the live universe holds moves

def _hand_symbols():
    hand = yaml.safe_load((REPO / "config" / "instrument_universe.yaml")
                          .read_text(encoding="utf-8")) or {}
    return sorted({r["symbol"] for rows in hand.values() if isinstance(rows, list)
                   for r in rows if isinstance(r, dict) and r.get("symbol")})


def test_every_hand_universe_class_is_unchanged_by_the_universe_read():
    """The suffix-and-list answer (`universe={}`) against the new one, over
    every symbol the hand file names: 0 differ today. The build adds an
    owner; it moves no live class, so it moves no live fee."""
    moved = {s: (aa.asset_class_of(s, universe={}), aa.asset_class_of(s))
             for s in _hand_symbols()
             if aa.asset_class_of(s, universe={}) != aa.asset_class_of(s)}
    assert moved == {}


def test_the_universe_and_the_iso_list_agree_on_every_spot_metal_row():
    decl, _ = aa.universe_commodities()
    for sym in _hand_symbols():
        if sym.upper().endswith(".FOREX") and sym[:3].upper() in aa.SPOT_METAL_ISO_CODES:
            assert sym in decl, f"{sym}: an ISO metal the universe does not declare"
