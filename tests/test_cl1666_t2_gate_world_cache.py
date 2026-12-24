"""CL-1666 (F118): `scripts/mc_cl536_t2_unknown_order.py`'s worlds hold their own data cache.

THE FAULT. The gate drives the REAL `t2_live_run._live_order_held`. Since CL-1510 (R-CL1510-1)
that refuses a send with no decision bar, which it reads from the data cache. Since CL-479 it
sizes an IBKR opening-auction order from the cache's OHLCV file. The gate re-pointed neither, so
in a tree with no live cache 367 of 450 worlds had their first send refused before the venue and
tested nothing. U4 then fired on worlds where no order ever existed, and the gate read RED.

The plants run the gate's own `run` and `world_run`, the path the release runs.
"""
from __future__ import annotations

import pathlib
import random
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_cl536_t2_unknown_order as G  # noqa: E402
import t2_live_run as t2  # noqa: E402
from adaptive_apex.data_vendors import market_data as md  # noqa: E402

SEEDS = (536, 1666)


def test_plant_no_healthy_world_is_refused_before_the_venue():
    """RED on HEAD: 367 of 450 first sends never reached the venue, and U4 failed on them."""
    r = G.run(list(SEEDS), n=60)
    assert r["first_send_refused_before_venue"] == 0, r
    assert r["invariants"] == {k: True for k in ("U1", "U2", "U3", "U4", "U5")}, r["failing_worlds"]


def test_plant_a_world_reads_only_its_own_cache(tmp_path):
    """RED on HEAD: inside a world the order path's two cache roots were the tree's."""
    seen = {}
    real = t2._live_order_held

    def spy(*a, **k):
        seen.setdefault("t2", pathlib.Path(t2._cache_dir()))
        seen.setdefault("md", pathlib.Path(md.CACHE))
        return real(*a, **k)
    t2._live_order_held = spy
    try:
        G.world_run(random.Random(7), str(tmp_path), None, "built")
    finally:
        t2._live_order_held = real
    for k in ("t2", "md"):
        assert k in seen, "the world sent nothing"
        assert tmp_path in seen[k].parents or seen[k] == tmp_path, (k, seen[k])


def test_twin_the_world_hands_both_cache_roots_back(tmp_path):
    """GREEN before and after: outside a world, both caches are the tree's as before."""
    before = (t2.CACHE_DIR, md.CACHE)
    G.world_run(random.Random(7), str(tmp_path), None, "built")
    assert (t2.CACHE_DIR, md.CACHE) == before


def test_plant_the_gates_own_plants_are_caught_on_their_own_clause():
    """RED on HEAD: the refused sends starved the gate's own plants too (per-lookup-count read
    U2 0 failing worlds, U4 49). Each planted fault fails the invariant it targets, over the gate's
    own fixed seeds. Two plants are NOT here: resend-unknown (CL-1187's one-pilot rule now stops the
    resend first) and undecidable-empty (caught on U1/U2, not U5). Each is logged as CL-1692: a
    repair of a plant is a change to the check, its own act (R3)."""
    for plant in ("per-lookup-count", "no-book", "unverified-deadline", "ended-adopted"):
        clause = G.TARGET[plant]
        r = G.run(list(G.FIXED_SEEDS), plant=plant)
        assert r["invariants"][clause] is False, (plant, r["failing_worlds"])


def test_twin_the_two_off_target_plants_still_turn_the_gate_red():
    """GREEN after (CL-1692 records why they are off target): neither plant leaves the gate green."""
    for plant in ("resend-unknown", "undecidable-empty"):
        r = G.run(list(G.FIXED_SEEDS), plant=plant)
        assert not all(r["invariants"].values()), (plant, r["failing_worlds"])


def test_plant_the_real_edge_guard_still_refuses_a_wrong_price_world(tmp_path, monkeypatch):
    """The world's bar is the venue's own price, so the band passes HONESTLY: a world whose quote
    is 10x its bar (a wrong unit) is still refused by the real CL-1510 guard, never sent."""
    real = G.plant_world_cache

    def wrong_unit(w, folder):
        real(w, folder)
        for p in pathlib.Path(folder).glob("*_daily.csv"):
            if "FOREX" in p.name:
                continue
            rows = p.read_text(encoding="utf-8").splitlines()
            p.write_text("\n".join([rows[0]] + [f"{r.split(',')[0]},{float(r.split(',')[1]) * 10}"
                                                for r in rows[1:]]) + "\n", encoding="utf-8")
    monkeypatch.setattr(G, "plant_world_cache", wrong_unit)
    r = G.run([536], n=30)
    assert r["first_send_refused_before_venue"] > 0, r
