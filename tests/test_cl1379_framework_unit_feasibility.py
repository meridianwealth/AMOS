"""F317 / CL-1379: the capital framework never sizes a leg the venue cannot hold.

RED plants (the fault) and GREEN twins (the same path, healthy), on a synthetic cache in a temp dir,
so no live store is read. research/R-CL1379-framework-unit-feasibility.md carries the design.
"""
from __future__ import annotations

import math
import random

import pytest

from adaptive_apex.testing import capital_framework as CF
from adaptive_apex.testing import framework_deployment as FD

ON = "2026-12-24"

#: Listing-currency closes the synthetic world prices at (chosen a priori, near the 2026-12 reads:
#: 1308.HK HK$41.5, AAPL ~USD 270, MSFT ~USD 480, CHFSGD ~1.62, PME.AU ~A$ 260).
PRICE = {"1308.HK": 41.5, "AAPL.US": 270.0, "MSFT.US": 480.0, "CHFSGD.FOREX": 1.62,
         "PME.AU": 260.0, "BHP.AU": 45.0}


def _days(n):
    from datetime import date, timedelta
    d, out = date(2026, 12, 24), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d -= timedelta(days=1)
    return out[::-1]


def _write(cache, stem, last, seed, vol=0.012):
    rnd = random.Random(seed)
    days = _days(600)
    px = [last]
    for _ in days[1:]:
        px.append(px[-1] / math.exp(rnd.gauss(0, vol)))
    px = px[::-1]
    (cache / f"{stem}_daily.csv").write_text(
        "date,close\n" + "".join(f"{d},{p:.6f}\n" for d, p in zip(days, px)), encoding="utf-8")


@pytest.fixture()
def world(tmp_path, monkeypatch):
    cache = tmp_path / "cache"
    cache.mkdir()
    for i, (inst, p) in enumerate(PRICE.items()):
        _write(cache, inst.replace(".", "_"), p, seed=1379 + i)
    _write(cache, "GBPUSD_FOREX", 1.30, seed=7, vol=0.004)      # USD/GBP for the US legs and the peg
    _write(cache, "AUDUSD_FOREX", 0.66, seed=8, vol=0.005)
    monkeypatch.setattr(CF, "CACHE", cache)
    return cache


def _deploy(insts):
    strategies = [{"strategy_id": f"S-{i}", "instrument": i} for i in insts]
    return FD.deploy(strategies, as_of=ON, venue_of=lambda s: "ibkr",
                     instrument_of=lambda s: s["instrument"], f28_of=lambda sid: None,
                     price_of=lambda inst, on: PRICE.get(inst), gbp_usd=1.0)


def _sized_total(out):
    return sum(r["deployed_gbp"] for r in out["strategies"].values() if r.get("state") == "SIZED")


# ------------------------------------------------------------------ the route half

def test_red_a_routeless_leg_takes_no_share_of_the_book(world):
    out = _deploy(["CHFSGD.FOREX", "AAPL.US", "MSFT.US"])
    rec = out["strategies"]["S-CHFSGD.FOREX"]
    assert rec["state"] == "NOT_ROUTABLE", rec
    assert "deployed_gbp" not in rec
    # the routed legs are sized exactly as in a book without it
    without = _deploy(["AAPL.US", "MSFT.US"])
    for sid in ("S-AAPL.US", "S-MSFT.US"):
        assert out["strategies"][sid]["deployed_gbp"] == pytest.approx(
            without["strategies"][sid]["deployed_gbp"], abs=0.02)


def test_green_twin_routed_legs_are_sized(world):
    out = _deploy(["AAPL.US", "MSFT.US"])
    for sid in ("S-AAPL.US", "S-MSFT.US"):
        assert out["strategies"][sid]["state"] == "SIZED"
        assert out["strategies"][sid]["deployed_gbp"] > 0


# ------------------------------------------------------------------- the unit half

def test_red_a_leg_below_one_board_lot_is_not_fundable_and_the_rest_are_resolved(world):
    out = _deploy(["1308.HK", "AAPL.US", "MSFT.US"])
    rec = out["strategies"]["S-1308.HK"]
    assert rec["state"] == "NOT_FUNDABLE_AT_FRAMEWORK_SIZE", rec
    uc = rec["unit_check"]
    assert uc["min_open_unit"] == 1000.0 and uc["units_of_one"] < 1.0
    # HKD has no cached rate in this world: the HKMA band's weak side priced it, and says so
    assert "weak side 7.85" in uc["rate_basis"]
    assert _sized_total(out) == pytest.approx(_sized_total(_deploy(["AAPL.US", "MSFT.US"])), abs=0.05)


def test_green_twin_a_whole_share_leg_above_one_unit_stays_sized_with_its_quantity(world):
    out = _deploy(["PME.AU", "AAPL.US", "MSFT.US"])
    rec = out["strategies"]["S-PME.AU"]
    assert rec["state"] == "SIZED"
    vq = rec.get("venue_quantity") or {}
    assert vq["state"] == "MEASURED" and vq["units_of_one"] >= 1.0
    assert vq["quantity_held"] == math.floor(vq["quantity_unrounded"])
    assert vq["held_gbp"] <= rec["deployed_gbp"] + 0.01


def test_an_undeclared_unit_is_named_never_read_as_a_pass_or_a_block(world):
    out = _deploy(["AAPL.US", "MSFT.US"])
    vq = out["strategies"]["S-AAPL.US"].get("venue_quantity") or {}
    assert out["strategies"]["S-AAPL.US"]["state"] == "SIZED"
    assert vq["state"] == "UNDECLARED" and "round lot" in vq["why"]


def test_sizeincrement_is_not_read_as_the_unit():
    from adaptive_apex.execution import venue_units as VU
    # the read's AAPL sizeIncrement is 40 (a SEC round-lot tier); no unit is declared for it
    assert VU.min_open_unit("AAPL.US", "ibkr")[0] is None
    assert VU.min_open_unit("1308.HK", "ibkr")[0] == 1000.0
    assert VU.held_units(999.0, 1000.0) == 0.0 and VU.held_units(2500.0, 1000.0) == 2000.0
    assert VU.units_of(100.0, 50.0, 0.5) == pytest.approx(4.0)
