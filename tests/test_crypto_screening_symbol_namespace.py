"""`G34 CP-SYMBOL-NS`, third site: the §8 crypto screen answers the same
question whichever namespace the caller holds the asset in — and still
refuses everything it refused before.

THE DEFECT
===========
Until 2026-10-04, `assess("ETH-USD")` raised `AssetNotCoveredBySection8`
— *"anything else has no interim treatment and must not be screened until one
is ruled"* — while `assess("ETH")` returned a full Group A assessment. Every
config file in the estate spells the asset `ETH-USD` or `ETH-USD.CC`, so a
caller holding the ordinary spelling was told §8 says nothing about an asset
§8 names in its first ten rows.

That is the same vendor-versus-venue split that made the creation judge reach
38 of 148 published cost blocks (`G34`, ledger addendum 557), in a third
place after the cost blocks and the targeting table.

WHY THE FIX IS A DECLARED SET AND NOT A RULE
=============================================
`KRAKEN_LEGACY_CODES` is an explicit map and the module says why in its own
note: *"A rule would silently rewrite any future asset whose real ticker
begins with X, turning an unknown asset into a known one — which is precisely
the direction that must never happen."* The quote-and-suffix strip obeys the
same doctrine: `SECTION8_QUOTE_CURRENCIES` and `SECTION8_VENDOR_SUFFIXES` are
declared tuples, **measured** across the universe files and the targeting
table (1,314 pair spellings, quote `USD` and no other; 606 carrying `.CC`,
708 carrying none), and the equity suffixes `.US`, `.KO`, `.CO`, `.TO` are
deliberately absent so an equity spelling cannot enter a CRYPTO screen.

THE THREE PROPERTIES THAT KEEP IT SAFE, each pinned below
==========================================================
1. Only the declared quote and suffix are removed; the base ticker arrives at
   the group lookup unchanged and must still be a named asset.
2. A derivative or wrapped form never collapses onto its underlying —
   `WETH-USD` is `WETH`, `ETH3L-USD` is `ETH3L`, both refused. §8's own
   conditions put wrapping and leveraged tokens outside the ring fence, so
   reading them as the underlying is the exact failure to avoid.
3. No collision is possible among the named assets, and that is verified
   rather than argued: all 54 are bare tickers and not one contains a dash, a
   dot or the letters `USD`.

**NOTHING HERE CHANGES A SHARIA DETERMINATION.** Every spelling of one asset
resolves to the same assessment the bare ticker always returned — same group,
same status, same tier, same conditions. The screen's answer is unchanged;
only the set of spellings that reach it has grown. Group B stays Group B and
is never promoted by a spelling.
"""
from __future__ import annotations

import pytest

from adaptive_apex.compliance.crypto_screening import (
    SECTION8_QUOTE_CURRENCIES, SECTION8_VENDOR_SUFFIXES,
    AssetNotCoveredBySection8, GROUP_A_SPOT_ROUTE, GROUP_B_RESEARCH_ONLY,
    RATIFIED_EXTENSION_2026_08_30, Section8Misuse, assess, group_of,
    normalise)

NAMED = (set(GROUP_A_SPOT_ROUTE) | set(RATIFIED_EXTENSION_2026_08_30)
         | set(GROUP_B_RESEARCH_ONLY))


# --------------------------------------------------------------------------
# THE DEFECT, CLOSED
# --------------------------------------------------------------------------

@pytest.mark.parametrize("spelling", [
    "ETH", "ETH-USD", "ETH-USD.CC", "eth-usd.cc", " ETH-USD ",
    "XETH", "XETH-USD", "XETH-USD.CC",
])
def test_every_spelling_of_one_asset_reaches_the_same_assessment(spelling):
    """The whole point: the namespace a caller came from must not change what
    §8 says about an asset."""
    baseline = assess("ETH")
    got = assess(spelling)
    assert got == baseline, f"{spelling!r} assessed differently from 'ETH'"
    assert got.asset == "ETH"


def test_the_pair_spelling_no_longer_raises_which_is_the_row_itself():
    """`X01 GOV-Q6` recorded `ETH-USD` as unscreenable. It was a namespace
    miss, and this is the line that would have caught it."""
    a = assess("ETH-USD")
    assert a.group == "A" and a.asset == "ETH"


@pytest.mark.parametrize("base", sorted(NAMED))
def test_every_named_asset_resolves_from_all_three_spellings(base):
    """Swept over all 54 rather than a sample, so a future asset added to a
    group cannot be reachable by one spelling and not another."""
    want = assess(base)
    for spelling in (base, f"{base}-USD", f"{base}-USD.CC"):
        assert assess(spelling) == want, f"{spelling!r} diverged"


# --------------------------------------------------------------------------
# PROPERTY 1 — the base ticker is unchanged, so unknown stays unknown
# --------------------------------------------------------------------------

@pytest.mark.parametrize("unknown", [
    "PEPE", "PEPE-USD", "PEPE-USD.CC", "SHIB-USD", "LUNA-USD.CC",
    "FOO-USD.CC", "A-USD", "USD", "ETHUSD", "XMONKEY", "XMONKEY-USD",
])
def test_an_unknown_asset_stays_unknown_in_every_spelling(unknown):
    """Stripping may never turn an unknown asset into a known one. The
    original rule covers `XMONKEY`; these extend it to the pair spellings."""
    with pytest.raises((AssetNotCoveredBySection8, Section8Misuse)):
        group_of(unknown)


def test_a_bare_quote_currency_is_not_stripped_to_nothing():
    """`USD` alone must stay `USD` and be refused, not become empty."""
    assert normalise("USD") == "USD"
    with pytest.raises(AssetNotCoveredBySection8):
        group_of("USD")


# --------------------------------------------------------------------------
# PROPERTY 2 — **a derivative never collapses onto its underlying**
# --------------------------------------------------------------------------

@pytest.mark.parametrize("derivative,base", [
    ("WETH-USD", "WETH"), ("WETH-USD.CC", "WETH"),
    ("ETH3L-USD", "ETH3L"), ("ETH3S-USD.CC", "ETH3S"),
    ("WBTC-USD", "WBTC"), ("BTC3L-USD", "BTC3L"),
    ("STETH-USD", "STETH"),
])
def test_a_wrapped_or_leveraged_form_never_reads_as_its_underlying(
        derivative, base):
    """**THE LOAD-BEARING SAFETY PIN.**

    §8's own conditions put wrapping, staking and leveraged tokens OUTSIDE
    the ring fence. If `WETH-USD` normalised to `ETH` the screen would return
    a Group A spot-route assessment for a wrapped token — a false pass on
    exactly the exclusion §8 states. The declared strip removes only the
    quote and the vendor suffix, so the base survives intact and is refused.
    """
    assert normalise(derivative) == base
    with pytest.raises(AssetNotCoveredBySection8):
        group_of(derivative)


def test_a_non_usd_quote_is_not_stripped_so_a_cross_is_refused():
    """`ETH-BTC` is a different market and `BTC` is not a declared quote.
    Conservative by construction: an undeclared quote means no strip, which
    means refusal rather than a guess."""
    assert normalise("ETH-BTC") == "ETH-BTC"
    with pytest.raises(AssetNotCoveredBySection8):
        group_of("ETH-BTC")


@pytest.mark.parametrize("equity", [
    "AMD.US", "CHRW.US", "000270.KO", "NOVO-B.CO", "GIB/A.TO", "ASML.AS",
])
def test_an_equity_spelling_cannot_enter_the_crypto_screen(equity):
    """The equity vendor suffixes are deliberately NOT in the declared set,
    so an equity arrives at the group lookup as itself and is refused."""
    with pytest.raises(AssetNotCoveredBySection8):
        group_of(equity)


# --------------------------------------------------------------------------
# PROPERTY 3 — no collision among the named assets, verified
# --------------------------------------------------------------------------

def test_no_named_asset_carries_a_dash_a_dot_or_the_quote_letters():
    """The structural reason stripping cannot merge two named assets. If a
    future asset is added whose ticker contains one of these, this fails and
    the strip must be re-derived rather than trusted."""
    offenders = sorted(n for n in NAMED
                       if "-" in n or "." in n or "USD" in n)
    assert not offenders, (
        f"{offenders} would be reshaped by the declared strip — the "
        "collision-free property this normaliser relies on no longer holds"
    )


def test_the_named_assets_are_pairwise_distinct_after_normalising():
    """Belt and braces on the same property, stated as the thing that
    actually matters: two assets must never normalise together."""
    seen = {}
    for name in sorted(NAMED):
        got = normalise(name)
        assert got not in seen, f"{name} and {seen[got]} both normalise to {got}"
        seen[got] = name


# --------------------------------------------------------------------------
# THE DECLARED SETS ARE DECLARED, not inferred
# --------------------------------------------------------------------------

def test_the_declared_sets_are_exactly_what_was_measured():
    """Measured across the universe files and the targeting table on
    2026-10-04: quote `USD` and no other (1,314 spellings), vendor suffix
    `.CC` (606) or none (708). Pinned so widening either is a deliberate act
    with its own measurement, not a convenience."""
    assert SECTION8_QUOTE_CURRENCIES == ("USD",)
    assert SECTION8_VENDOR_SUFFIXES == (".CC",)
    for equity_suffix in (".US", ".KO", ".CO", ".TO", ".AS", ".LSE"):
        assert equity_suffix not in SECTION8_VENDOR_SUFFIXES, (
            f"{equity_suffix} would let an equity spelling into the §8 "
            "CRYPTO screen"
        )


def test_group_b_is_not_promoted_by_a_spelling():
    """A research-only asset must stay research-only however it is spelled —
    the one way a namespace change could become a compliance change."""
    for spelling in ("DOGE", "DOGE-USD", "DOGE-USD.CC", "XDG", "XDG-USD"):
        a = assess(spelling)
        assert a.group == "B" and a.shadow_only is True, (
            f"{spelling!r} escaped group B"
        )


def test_the_kraken_legacy_map_still_applies_after_a_strip():
    """Order matters: suffix, then quote, then the legacy map — so Kraken's
    own code survives both strips."""
    assert normalise("XXBT-USD.CC") == "BTC"
    assert normalise("XETH-USD") == "ETH"
    assert normalise("XXRP-USD.CC") == "XRP"
    assert normalise("XDG-USD") == "DOGE"
    # CONTROL: the bare codes still work, so the strip did not replace the map
    assert normalise("XXBT") == "BTC"
