"""Universe graph v1 and the screen-on-touch gate — stage 1 of the
prospecting build.

Pins P-R19 (delisted retained), P-R8 (patch structure), P-R6's lookup order
(fail shelves first, pass inside its window, screen-now for neither, both
verdicts cached), the anti-refetch rule, the never-revisit rule on
rejected_permanent, and Q5's fail-closed pending posture for equities
outside the certified table and §8 Group B / uncovered crypto.
"""

from __future__ import annotations

import pytest

from adaptive_apex.prospecting.screening_gate import (
    APPROVED,
    PENDING,
    REJECTED_PERMANENT,
    ScreeningBuckets,
    ScreeningGateMisuse,
    ScreenOnTouchGate,
    ScreenVerdict,
    crypto_screener_v1,
    equity_screener_v1,
)
from adaptive_apex.prospecting.universe_graph import (
    InstrumentNode,
    UniverseGraphMisuse,
    UniverseSnapshot,
    load as load_universe,
    save as save_universe,
)


def _node(**over):
    kwargs = dict(instrument="BTC-USD", venue="kraken", asset_class="crypto",
                  market="global", segment="majors")
    kwargs.update(over)
    return InstrumentNode(**kwargs)


def _gate(**screeners):
    defaults = {
        "equity": equity_screener_v1(pass_valid_until="2026-12-31"),
        "crypto": crypto_screener_v1(pass_valid_until="2026-12-31"),
    }
    defaults.update(screeners)
    return ScreenOnTouchGate(ScreeningBuckets(), defaults)


# --- universe graph -------------------------------------------------------

def test_delisted_nodes_are_retained_and_listed_is_only_a_view():
    dead = _node(instrument="FTT-USD", status="delisted")
    snap = UniverseSnapshot(version="u1", taken_on="2026-09-01",
                            all_nodes=(_node(), dead))
    assert dead in snap.all_nodes
    assert dead not in snap.listed()
    assert not hasattr(snap, "remove")  # no removal method exists (P-R19)


def test_patches_group_by_the_hierarchy():
    snap = UniverseSnapshot(version="u1", taken_on="2026-09-01", all_nodes=(
        _node(),
        _node(instrument="ETH-USD"),
        _node(instrument="AAPL.US", venue="ibkr", asset_class="equity",
              market="US", segment="tech"),
    ))
    patches = snap.patches()
    assert set(patches) == {"crypto/global/majors", "equity/US/tech"}
    assert len(patches["crypto/global/majors"]) == 2


def test_snapshot_round_trip_and_census(tmp_path):
    snap = UniverseSnapshot(version="u1", taken_on="2026-09-01",
                            all_nodes=(_node(),))
    path = tmp_path / "universe.json"
    assert save_universe(snap, path) == 1
    assert load_universe(path).all_nodes[0].patch_id == "crypto/global/majors"
    with pytest.raises(UniverseGraphMisuse):
        UniverseSnapshot(version=" ", taken_on="2026-09-01")


# --- screen-on-touch gate -------------------------------------------------

def test_group_a_crypto_is_approved_and_group_b_is_pending_not_failed():
    gate = _gate()
    assert gate.route("BTC-USD", "kraken", "crypto", on="2026-09-01").bucket == APPROVED
    doge = gate.route("DOGE-USD", "kraken", "crypto", on="2026-09-01")
    assert doge.bucket == PENDING
    assert "research-only" in doge.basis


def test_uncovered_crypto_routes_to_the_screening_board_2026_09_04():
    """Rewritten under the 2026-09-04 governance amendment (was: PEPE ->
    pending 'not covered by §8'): assets §8 does not name now go to the
    screening board — PEPE is a MEME and FAILS permanently; a name known
    to neither §8 nor the board stays pending, fail-closed."""
    pepe = _gate().route("PEPE-USD", "kraken", "crypto", on="2026-09-04")
    assert pepe.bucket == "rejected_permanent" and "MEME" in pepe.basis
    unknown = _gate().route("ZZZCOIN-USD", "kraken", "crypto",
                            on="2026-09-04")
    assert unknown.bucket == PENDING
    assert "neither §8 nor the screening board" in unknown.basis
    # Board PASS auto-admits — approval not awaited (the amendment).
    imx = _gate().route("IMX-USD", "kraken", "crypto", on="2026-09-04")
    assert imx.bucket == "approved"
    assert "auto-admitted" in imx.basis and "review queued" in imx.basis


def test_certified_equity_passes_and_core_haram_is_permanent():
    gate = _gate()
    assert gate.route("AAPL.US", "ibkr", "equity", on="2026-09-01").bucket == APPROVED
    jpm = gate.route("JPM.US", "ibkr", "equity", on="2026-09-01")
    assert jpm.bucket == REJECTED_PERMANENT and "riba" in jpm.basis


def test_an_equity_outside_the_table_is_pending_with_the_ratio_gap_named():
    v = _gate().route("ZZTOP.US", "ibkr", "equity", on="2026-09-01")
    assert v.bucket == PENDING
    assert "ratio screens" in v.basis  # RATIO_GAP rides on the verdict (R1)


def test_anti_refetch_a_cached_verdict_is_never_rescreened_inside_its_window():
    calls = []

    def counting(instrument, venue, on):
        calls.append(instrument)
        return ScreenVerdict(instrument=instrument, venue=venue,
                             bucket=APPROVED, basis="test screener",
                             screened_on=on, valid_until="2026-12-31")

    gate = _gate(crypto=counting)
    for _ in range(3):
        gate.route("BTC-USD", "kraken", "crypto", on="2026-09-01")
    assert calls == ["BTC-USD"]  # screened once, cached twice


def test_an_expired_pass_rescreens_on_touch():
    calls = []

    def counting(instrument, venue, on):
        calls.append(on)
        return ScreenVerdict(instrument=instrument, venue=venue,
                             bucket=APPROVED, basis="test screener",
                             screened_on=on, valid_until="2026-09-30")

    gate = _gate(crypto=counting)
    gate.route("BTC-USD", "kraken", "crypto", on="2026-09-01")
    gate.route("BTC-USD", "kraken", "crypto", on="2026-10-01")  # window lapsed
    assert calls == ["2026-09-01", "2026-10-01"]


def test_rejected_permanent_is_never_revisited_or_overwritten():
    gate = _gate()
    gate.route("MO.US", "ibkr", "equity", on="2026-09-01")
    # Routing again returns the shelf without calling any screener…
    v = gate.route("MO.US", "ibkr", "equity", on="2030-01-01")
    assert v.bucket == REJECTED_PERMANENT
    # …and the store refuses a direct overwrite.
    with pytest.raises(ScreeningGateMisuse, match="never"):
        gate.buckets.put(ScreenVerdict(
            instrument="MO.US", venue="ibkr", bucket=APPROVED,
            basis="attempted rectification of an activity rejection",
            screened_on="2030-01-01", valid_until="2031-01-01"))


def test_an_approved_verdict_without_a_validity_window_is_refused():
    with pytest.raises(ScreeningGateMisuse, match="validity"):
        ScreenVerdict(instrument="X", venue="v", bucket=APPROVED,
                      basis="b", screened_on="2026-09-01")


def test_bucket_store_round_trip(tmp_path):
    gate = _gate()
    for inst, cls in (("BTC-USD", "crypto"), ("JPM.US", "equity"),
                      ("ZZTOP.US", "equity")):
        gate.route(inst, "v", cls, on="2026-09-01")
    path = tmp_path / "buckets.json"
    assert gate.buckets.save(path) == 3
    loaded = ScreeningBuckets.load(path)
    assert loaded.get("JPM.US", "v").bucket == REJECTED_PERMANENT
    assert loaded.get("ZZTOP.US", "v").bucket == PENDING
