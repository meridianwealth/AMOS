"""F07-HUNT-ALLOCATOR-LEARNER — CL-82, CL-53, CL-48 link 1 (R-CL48-1), CL-24.

Each defect has a RED plant (the fault, as it stood at HEAD before the fold)
and a GREEN twin (the same path, healthy). Research note:
`research/R-F07-hunt-allocator-learner.md`; gate `scripts/mc_f07_hunt_allocator.py`.
Nothing here touches data/loop_state.
"""

from __future__ import annotations

import importlib.util
import pathlib

import pytest

from adaptive_apex.research import hunt_allocation as ha
from adaptive_apex.research import tier_budget as tb

REPO = pathlib.Path(__file__).resolve().parents[1]
TIERS = ("known_known", "known_unknown", "unknown_unknown")


def _mc_cl48():
    spec = importlib.util.spec_from_file_location(
        "mc_cl48_tier_rerule", REPO / "scripts" / "mc_cl48_tier_rerule.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ CL-82

def test_plant_cl82_a_vendor_suffixed_key_is_its_real_arm_never_a_phantom():
    # RED at HEAD: 'XAUUSD.FOREX@8h@eodhd' folded to the arm 'forex@8h@eodhd'
    assert ha.arm_of_cell_key("XAUUSD.FOREX@8h@eodhd") == "forex@8h"
    assert ha.arm_of_cell_key("MULTI-USD.CC@15m@binance") == "crypto@15m"
    assert ha.arm_of_cell_key("TWD.US@1d@eodhd") == "equity@1d"
    assert ha.arm_of_cell_key("X.US@7m") is None          # no such interval
    assert ha.arm_of_cell_key("X.US@@eodhd") is None


def test_twin_cl82_every_existing_key_shape_keeps_its_arm():
    assert ha.arm_of_cell_key("AMD.US|trend") == "equity@1d"
    assert ha.arm_of_cell_key("AMD.US|trend|@4h") == "equity@4h"
    assert ha.arm_of_cell_key("AMD.US|trend|@4h|2026-10-01") == "equity@4h"
    assert ha.arm_of_cell_key("BTC-USD.CC@1h") == "crypto@1h"
    assert ha.arm_of_cell_key("EURUSD.FOREX") == "forex@1d"
    assert ha.arm_of_cell_key("") is None


def _rows():
    return [
        {"cell": "AMD.US|trend|2026-10-01", "outcome": "toll gate: 3.1bps"},
        {"cell": "AMD.US|value|2026-10-01", "outcome": "judged: FINAL PASS"},
        {"cell": "AMD.US|breakout|2026-10-01",
         "outcome": "seeded: legacy cell credited at this data date, not re-asked"},
        {"cell": "TWD.US@1d@eodhd", "outcome": "gate: stale series - last bar"},
        {"cell": "TWD.US", "outcome": "no data: HTTPError"},
        {"cell": "TWD.US@8h@eodhd", "outcome": "gate: 28 bars < 504"},
    ]


def test_plant_cl82_a_data_refusal_is_availability_never_a_look():
    # R-A: "cost is cells scored"; sleeping bandits: an unavailable arm records
    # nothing. RED at HEAD: every row was a look, and @eodhd made new arms.
    fold = ha.fold_arms(_rows())
    assert set(fold) == {"equity@1d", "equity@8h"}
    assert fold["equity@1d"]["looks"] == 2 and fold["equity@1d"]["finds"] == 1
    assert fold["equity@1d"]["refused"] == 2
    assert fold["equity@8h"]["looks"] == 0 and fold["equity@8h"]["refused"] == 1


def test_twin_cl82_a_plan_from_refusals_alone_carries_no_phantom_arm():
    p = ha.build_plan(progress_rows=_rows(), cells_by_arm={"equity@1d": 10},
                      n_effects=16, tick_ordinal=0, on="2026-10-02",
                      phase="2026-Q4", density_gate=(True, "t"), quota=([], {}),
                      budget_override=20)
    assert all(a.split("@", 1)[1] in ha.BARS_PER_DAY for a in p["arms"])
    assert p["arms"]["equity@1d"]["refused"] == 2
    assert p["unparsed_rows"] == 0


# ------------------------------------------------------------------ CL-53

def test_plant_cl53_the_split_is_a_cap_that_sums_to_the_arms_cells():
    caps = ha.tier_caps(86, tb.opening_split())
    assert caps == {"known_known": 43, "known_unknown": 30, "unknown_unknown": 13}
    assert sum(caps.values()) == 86
    assert ha.tier_caps(0, tb.opening_split()) == {t: 0 for t in TIERS}


def _spend(caps, supply, *, uu_lane):
    """Run a stream of tiers through the admission rule; return what ran."""
    st = ha.new_tier_state()
    ran = {t: 0 for t in TIERS}
    for t in supply:
        ok, _why = ha.tier_admit(st, "equity@1d", t, caps, uu_lane=uu_lane)
        if ok:
            ran[t] += 1
    return ran, st


def test_plant_cl53_kk_and_ku_are_held_to_their_shares():
    # the live mix: 5 KK and 12 KU effects per instrument, repeating
    caps = ha.tier_caps(100, tb.opening_split())
    supply = (["known_known"] * 5 + ["known_unknown"] * 12) * 40
    ran, st = _spend(caps, supply, uu_lane=True)
    assert ran["known_known"] == 50 and ran["known_unknown"] == 35
    assert ran["unknown_unknown"] == 0              # held for a UU lane


def test_twin_cl53_without_a_uu_lane_the_reserve_is_released_never_taken_from_kk():
    # R-F07-1: no UU lane -> the 15% is released first-come to KK/KU, and KK's
    # own 50% is never consumed by KU. Total spend equals the arm's cells, so
    # applying the split cannot shrink the measured throughput the budget reads.
    caps = ha.tier_caps(100, tb.opening_split())
    supply = (["known_known"] * 5 + ["known_unknown"] * 12) * 40
    ran, st = _spend(caps, supply, uu_lane=False)
    assert sum(ran.values()) == 100
    assert ran["known_known"] >= 50 and ran["known_unknown"] <= 50
    assert st["equity@1d"]["reserve"] == 15


def test_plant_cl53_the_loop_consults_the_tier_cap():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert "ha.tier_admit(" in src
    p = ha.build_plan(progress_rows=[], cells_by_arm={"equity@1d": 10},
                      n_effects=16, tick_ordinal=0, on="2026-10-02",
                      phase="2026-Q4", density_gate=(True, "t"), quota=([], {}),
                      budget_override=20)
    arm = p["arms"]["equity@1d"]
    assert p["tier_caps_applied"] is True and arm["cells"] > 0
    assert arm["tier_cells"] == ha.tier_caps(arm["cells"], tb.opening_split())
    assert p["tier_split"] == {"KK": 0.5, "KU": 0.35, "UU": 0.15}   # the plan's old form
    assert p["tier_reserve"]["uu_lane"] is ha.UU_LANE_IN_LOOP


def test_the_uu_lane_constant_matches_what_the_loop_imports():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    runs_finder = "uu_finder" in src
    assert ha.UU_LANE_IN_LOOP is runs_finder


# ---------------------------------------------------- CL-48 link 1 (R-CL48-1)

@pytest.mark.parametrize("k,n", [((5, 6, 0), (2210, 3450, 30)),
                                 ((0, 0, 0), (30, 30, 30)),
                                 ((40, 1, 1), (40, 40, 40)),
                                 ((3, 1, 2), (900, 800, 120))])
def test_the_exact_test_is_the_ruled_gates_line_for_line(k, n):
    mc = _mc_cl48()
    assert abs(tb.homogeneity_p(k, n) - mc.homogeneity_p(k, n)) < 1e-12
    assert tb.material(k, n, tb.MATERIALITY) == bool(mc.material(k, n, mc.MATERIALITY))
    assert tb.LOOK_ALPHA == mc.LOOK_ALPHA and tb.MATERIALITY == mc.MATERIALITY
    assert tb.COOLDOWN_PHASES == mc.COOLDOWN


def _counts(kk, ku, uu):
    return ({"known_known": kk[1], "known_unknown": ku[1], "unknown_unknown": uu[1]},
            {"known_known": kk[0], "known_unknown": ku[0], "unknown_unknown": uu[0]})


def test_plant_r_cl48_1_refuses_below_the_floor_and_holds_the_opening_split():
    spawned, survived = _counts((5, 2210), (6, 3450), (0, 0))   # the live record
    d = tb.decide(spawned=spawned, survived=survived, phase="2026-Q4", history=[])
    assert d["action"] == "REFUSED" and "floor" in d["reason"]
    assert d["split"] == tb.opening_split()


def test_plant_r_cl48_1_applies_on_an_exact_material_rejection():
    spawned, survived = _counts((40, 400), (4, 400), (4, 400))
    d = tb.decide(spawned=spawned, survived=survived, phase="2026-Q4", history=[])
    assert d["action"] == "APPLY"
    assert d["split"]["known_known"] > 0.5 and abs(sum(d["split"].values()) - 1) < 1e-9
    assert d["p"] < tb.LOOK_ALPHA and d["ratio"] >= tb.MATERIALITY


def test_twin_r_cl48_1_holds_when_not_material_and_in_cooldown():
    spawned, survived = _counts((4, 400), (4, 400), (4, 400))
    assert tb.decide(spawned=spawned, survived=survived, phase="2026-Q4",
                     history=[])["action"] == "HOLD"
    spawned, survived = _counts((40, 400), (4, 400), (4, 400))
    hist = [{"phase": "2026-Q3", "action": "APPLY", "split": {"known_known": 0.6,
             "known_unknown": 0.25, "unknown_unknown": 0.15}, "look": 1}]
    d = tb.decide(spawned=spawned, survived=survived, phase="2026-Q4", history=hist)
    assert d["action"] == "HOLD" and "cooldown" in d["reason"]
    assert d["split"] == hist[0]["split"]


def test_r_cl48_1_alpha_is_spent_over_the_horizons_looks():
    spawned, survived = _counts((4, 400), (4, 400), (4, 400))
    hist = [{"phase": f"2024-Q{i % 4 + 1}", "action": "HOLD", "look": i + 1,
             "split": tb.opening_split()} for i in range(tb.HORIZON_LOOKS)]
    d = tb.decide(spawned=spawned, survived=survived, phase="2026-Q4", history=hist)
    assert d["action"] == "HOLD" and "spent" in d["reason"]


def test_the_switchback_runs_half_the_sweeps_at_the_opening_split_seeded():
    arms = [tb.switchback_baseline(seed=20261016, phase="2026-Q4", sweep=i)
            for i in range(200)]
    assert sum(arms) == 100
    assert all(arms[2 * j] != arms[2 * j + 1] for j in range(100))
    again = [tb.switchback_baseline(seed=20261016, phase="2026-Q4", sweep=i)
             for i in range(200)]
    assert arms == again
    other = [tb.switchback_baseline(seed=20261016, phase="2027-Q1", sweep=i)
             for i in range(200)]
    assert other != arms


def test_the_switchback_reads_works_harms_inconclusive_and_harms_reverts():
    big = 200_000
    works = tb.assess(applied={"tries": big, "survived": 400},
                      baseline={"tries": big, "survived": 200})
    harms = tb.assess(applied={"tries": big, "survived": 200},
                      baseline={"tries": big, "survived": 400})
    tiny = tb.assess(applied={"tries": 900, "survived": 1},
                     baseline={"tries": 900, "survived": 0})
    assert works["reading"] == "WORKS" and harms["reading"] == "HARMS"
    assert tiny["reading"] == "INCONCLUSIVE"
    assert harms["keep"] is False and works["keep"] is True and tiny["keep"] is True
    assert works["lower"] > 0 > harms["upper"]


# ------------------------------------------------------------------ CL-24

def test_plant_cl24_a_family_prior_orders_families_inside_a_cell_and_drops_none():
    # RED at HEAD: no family dimension existed (the stamp label is bar
    # suitability and never reads the family it is handed).
    from adaptive_apex.research import spawn_priors as sp
    effects = [("trend", "ts_momentum"), ("faber_sma", "trend_filter"),
               ("value", "stretch_reversion")]
    out = sp.order_effects(effects, {"faber_sma": 0.01, "trend": 0.001})
    assert out[0][0] == "faber_sma" and out[1][0] == "trend"
    assert sorted(out) == sorted(effects)
    assert sp.order_effects(effects, {}) == effects        # twin: no prior, no move


def test_cl24_the_pooled_family_prior_is_shadow_until_its_registered_reading():
    from adaptive_apex.research import spawn_priors as sp
    rows = ([{"cell": f"A{i}.US|faber_sma|2026-10-01", "outcome": "toll gate: x"}
             for i in range(500)]
            + [{"cell": "Z.US|faber_sma|2026-10-01", "outcome": "judged: FINAL PASS"}]
            + [{"cell": f"B{i}.US|trend|2026-10-01", "outcome": "toll gate: x"}
               for i in range(500)])
    pr = sp.pooled_family_prior(rows)
    fam = pr["priors"]["equity@1d"]
    assert fam["faber_sma"] > fam["trend"] > 0          # shrunk, never zero
    reading = sp.family_prior_reading(rows, registered_after_row=0)
    assert reading["state"] == "SHADOW" and reading["acts"] is False
