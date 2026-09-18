"""Build order line 6 — R-A's cell budget across arms and P-R37's quota,
pinned with PLANTED ARMS (2026-09-18).

Rulings pinned: R-A (ledger addendum 289) — a BUDGET across class x
interval arms, yield = passes per cell, no arm ever closed; P-R5 — the
10% shadow slice spent OUTSIDE focus, seeded rotation; P-R3 — MVT
decides focus; P-R14/P-R15 — the index, unchanged; R-CL-14 — the tier
split reported, never applied; P-R37 — one spawn per untried family per
phase, charged to the KU+UU share, inside the density floor; the 21-bar
re-ask floor — untouched (the cap defers, it never marks).

Item 9's own V-gate wording: "a planted-arm test that a zero-yield arm
still receives its floor and a reopened arm earns budget back within two
weekly re-rules" — Plants A and B below. Plant C pins the quota's floor.
Plant D pins that the water-filling is the MC's, byte for byte in
behaviour. Nothing here touches data/loop_state.
"""

from __future__ import annotations

import importlib.util
import json
import pathlib

from adaptive_apex.research import hunt_allocation as ha

REPO = pathlib.Path(__file__).resolve().parents[1]
ARMS = ("crypto@15m", "crypto@1h", "crypto@4h", "crypto@8h", "crypto@1d",
        "equity@1d", "forex@1d")
EFFECTS = ["trend", "value", "breakout", "faber_sma"]


def _rows(counts):
    """counts: arm -> (cells, passes) -> synthetic progress rows."""
    out = []
    for arm, (cells, passes) in counts.items():
        cls, iv = arm.split("@")
        sym = {"crypto": "PLANT-USD.CC", "forex": "PLANT.FOREX"}.get(cls, "PLANT.US")
        suffix = "" if iv == "1d" else f"|@{iv}"
        for i in range(cells):
            outcome = "judged: PASSED FINAL PASS" if i < passes else "toll gate: 1.0bps"
            out.append({"cell": f"{sym}|trend{suffix}|2026-09-18", "outcome": outcome})
    return out


def _plan(rows, tick=0, budget=1000):
    cells_by_arm = {a: 100 for a in ARMS}
    return ha.build_plan(progress_rows=rows, cells_by_arm=cells_by_arm,
                         n_effects=16, tick_ordinal=tick, on="2026-09-18",
                         phase="2026-Q3", density_gate=(True, "test"),
                         quota=([], {}), budget_override=budget)


def test_plant_a_a_zero_yield_arm_still_receives_its_floor_and_nothing_is_closed():
    rows = _rows({"crypto@15m": (5000, 0), "crypto@1h": (5000, 0),
                  "crypto@4h": (3000, 0), "crypto@8h": (3000, 0),
                  "crypto@1d": (2000, 0), "equity@1d": (4000, 8),
                  "forex@1d": (2800, 4)})
    p = _plan(rows)
    assert set(p["arms"]) == set(ARMS)
    assert all(v["cells"] > 0 for v in p["arms"].values()), "an arm was closed"
    assert p["focus"] == ["equity@1d", "forex@1d"]
    shadow_cells = sum(p["arms"][a]["cells"] for a in p["shadow"]["arms"])
    assert shadow_cells >= 0.10 * p["budget_per_sweep"]
    assert p["shadow"]["floor_cells"] == 100
    for a, v in p["arms"].items():
        assert v["cells"] <= v["capacity_per_day"] + 1
    assert sum(v["cells"] for v in p["arms"].values()) <= p["budget_per_sweep"] + len(ARMS)
    again = _plan(rows)
    assert json.dumps(p, sort_keys=True) == json.dumps(again, sort_keys=True)
    rotated = _plan(rows, tick=1)
    assert rotated["shadow"]["arms"] != p["shadow"]["arms"]      # seeded rotation
    assert set(rotated["shadow"]["arms"]) == set(p["shadow"]["arms"])


def test_plant_b_a_reopened_arm_earns_budget_back_within_two_weekly_re_rules():
    base = {"crypto@15m": (5000, 0), "crypto@1h": (5000, 0),
            "crypto@4h": (3000, 0), "crypto@8h": (3000, 0),
            "crypto@1d": (2000, 0), "equity@1d": (4000, 8), "forex@1d": (2800, 4)}
    day0 = _plan(_rows(base), tick=0)
    c0 = day0["arms"]["crypto@1h"]["cells"]
    assert "crypto@1h" in day0["shadow"]["arms"]
    # the venue gets cheap: crypto@1h now passes at 30x the daily arms' rate
    # on the cells the shadow slice kept spending there (the MC's shift)
    history = dict(base)
    for rerule in (1, 2):
        cells_spent = 7 * c0
        history["crypto@1h"] = (history["crypto@1h"][0] + cells_spent,
                                history["crypto@1h"][1] + int(cells_spent * 0.06))
        plan = _plan(_rows(history), tick=rerule)
    assert "crypto@1h" in plan["focus"], "the reopened arm did not re-enter focus"
    assert plan["arms"]["crypto@1h"]["cells"] > c0 * 1.5


def test_plant_c_an_untried_family_gets_its_quota_charged_to_the_ku_uu_share(tmp_path):
    p = tmp_path / "progress.jsonl"
    rows = [{"cell": "A.US|trend", "outcome": "judged: PASSED"},
            {"cell": "A.US|value", "outcome": "pilot: killed"},
            {"cell": "B.US|trend", "outcome": "screen: absent"}]
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    bucket_of = {"A.US": "b0", "B.US": "b0"}
    pending, rep = ha.quota_rows(p, bucket_of=bucket_of,
                                 effects=EFFECTS + ["never_seen"],
                                 odds={("trend", "b0"): 0.9}, spent=set())
    fams = [r["family"] for r in pending]
    # untried families come FIRST (bandit initialisation); the queue then
    # fills by presence odds — a tried family may follow, by P-R37's own
    # rule (family_coverage.quota_queue), which this pin does not change
    untried = {"breakout", "faber_sma", "never_seen"}
    assert untried <= set(fams)          # every untried family is in the queue
    assert rep["charged_to"].startswith("KU+UU")
    spent = {("never_seen", "b0")}
    pending2, rep2 = ha.quota_rows(p, bucket_of=bucket_of,
                                   effects=EFFECTS + ["never_seen"],
                                   odds={}, spent=spent)
    assert ("never_seen", "b0") not in {(r["family"], r["bucket"]) for r in pending2}
    assert rep2["already_spent_this_phase"] == 1
    plan = ha.build_plan(progress_rows=[], cells_by_arm={a: 10 for a in ARMS},
                         n_effects=16, tick_ordinal=0, on="2026-09-18",
                         phase="2026-Q3", density_gate=(False, "below floor"),
                         quota=(pending, rep), budget_override=100)
    assert plan["quota"]["rows"] == [] and len(plan["quota"]["deferred_rows"]) == len(pending)


def test_plant_d_water_filling_is_the_mcs_and_the_mc_carries_the_shipped_rule():
    spec = importlib.util.spec_from_file_location(
        "mc", REPO / "scripts" / "mc_hunt_allocation.py")
    mc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mc)
    cap = {"crypto@15m": 1e5, "crypto@1h": 1e5, "crypto@4h": 1e5, "crypto@8h": 1e5,
           "crypto@1d": 423.6, "fx@1d": 60.2, "equity@1d": 83.0}
    for shares in ({a: 1 / 7 for a in cap},
                   {"crypto@15m": 0.02, "crypto@1h": 0.02, "crypto@4h": 0.02,
                    "crypto@8h": 0.02, "crypto@1d": 0.02, "fx@1d": 0.45,
                    "equity@1d": 0.45}):
        assert ha.water_fill(shares, mc.BUDGET_PER_DAY, cap) == mc._apply_capacity(shares, cap)
    stats = {a: [0, 1000] for a in cap}
    stats["equity@1d"] = [3, 1000]
    sh = mc._shares("shipped", stats, None, 7, [])
    assert abs(sum(sh.values()) - 1.0) < 1e-9
    assert sh["equity@1d"] > sh["crypto@1h"] > 0


def test_the_cap_defers_and_never_marks_and_the_sweep_records_it():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    i = src.index("_run_by_arm.get(_arm, 0) >= _cap_by_arm.get(_arm")
    window = src[i:i + 400]
    assert "continue" in window and "mark(" not in window.split("continue")[0]
    assert '"kind": "sweep_end"' in src and "deferred_by_arm" in src
    assert "hunt_plan(queues, run_on)" in src


def test_class_mix_interleaves_and_never_drops():
    rows = [("crypto", i) for i in range(6)] + [("equity", i) for i in range(3)] \
        + [("commodity", 0)]
    out = ha.interleave_by_class(rows, {"crypto": 0.1, "equity": 0.9},
                                 class_of_row=lambda r: r[0])
    assert sorted(out) == sorted(rows)
    assert out[0][0] == "equity"
    assert [r[0] for r in out][:4].count("equity") >= 2
