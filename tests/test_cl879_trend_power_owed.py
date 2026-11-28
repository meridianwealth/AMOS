"""F20 / CL-879 (session A8, 2026-11-20): the weekly plant power line counted every family's TREND cell as owed a
pass, so a reversion family correctly refusing a trend plant read as power lost beyond the significance door.
The plant's own author says TREND is "the edge the trend families are FOR; reversal families should not own
it" (`scripts/plant_strategies.py`). Measured on the live store (seed 20261108): TREND 1/24 over four families,
1/12 over the two the class is owed to.

The fix (`adaptive_apex/health/plant_weekly.py` `tally`): an OWED class is counted only over the families the
RATIFIED shape map (`research/shape_family_map.py` `bias_of`, map version 2) gives the class's bias; a family the
map positively places elsewhere is REPORTED beside the figure as a correct-refusal count, never dropped; a family
the map does not know is counted as before and named.

Plants are RED on the base (they need the split), twins GREEN before and after. Every state is PLANTED in a
temporary plants dir; nothing reads the live store.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from adaptive_apex.health.plant_weekly import power_receipt, receipts_from_tally, tally

FAMILIES = ("ts_momentum", "breakout", "stretch_reversion", "rsi_reversion")


def _plants(root: Path, seed: int, rows, truth):
    root.mkdir(parents=True, exist_ok=True)
    tj = json.dumps(truth, indent=2, sort_keys=True)
    (root / f"truth_{seed}.json").write_text(tj, encoding="utf-8")
    (root / f"manifest_{seed}.json").write_text(json.dumps(
        {"seed": seed, "symbols": [v["symbol"] for v in truth.values()],
         "truth_sha256": hashlib.sha256(tj.encode("utf-8")).hexdigest()}), encoding="utf-8")
    with open(root / f"verdicts_{seed}.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _row(sym, fam, final=False, trap="none"):
    return {"symbol": sym, "family": fam, "trap": trap, "final": final, "g2": 0.5,
            "g1_doors": {"regime_lag": "PASSED" if final else "FAILED"}}


def _estate(tmp_path, passes):
    """Six TREND symbols x the harness's four families, as the live store has them; `passes` is the set of
    (symbol index, family) cells that pass. Two NULL symbols so the NULL band is read too."""
    truth = {f"T{i}": {"class": "TREND", "params": {"persistence": 120}, "symbol": f"P-T{i}"} for i in range(6)}
    truth.update({f"N{i}": {"class": "NULL", "params": {}, "symbol": f"P-N{i}"} for i in range(2)})
    rows = [_row(f"P-T{i}", f, final=(i, f) in passes) for i in range(6) for f in FAMILIES]
    rows += [_row(f"P-N{i}", f) for i in range(2) for f in FAMILIES]
    _plants(tmp_path, 7, rows, truth)
    return tally(7, str(tmp_path))


def test_plant_the_live_shape_counts_trend_over_the_trend_families_only(tmp_path):
    """The live seed's shape: one breakout pass of 24 cells. Owed: 1 of 12, never 1 of 24."""
    t = _estate(tmp_path, {(0, "breakout")})
    assert t["power"]["TREND"] == (1, 12)
    assert t["power_not_owed"]["TREND"] == (0, 12)


def test_plant_a_reversion_familys_refusal_is_reported_never_dropped(tmp_path):
    t = _estate(tmp_path, {(0, "breakout"), (1, "stretch_reversion")})
    assert t["power"]["TREND"] == (1, 12) and t["power_not_owed"]["TREND"] == (1, 12)
    d = power_receipt("2026-11-20", t, "seed 7").detail
    assert "TREND 1/12" in d and "1/24" not in d
    assert "reversion" in d and "1/12 cells of families TREND is not owed to" in d and "not counted" in d


def test_plant_the_power_line_reads_its_owed_figure_against_the_ceiling(tmp_path):
    """Six of twelve trend cells pass: 0.50 against the 0.57 ceiling is inside the 2-sigma floor (GREEN); the
    same passes over 24 cells read 0.25, far below it (AMBER) — the shortfall the old denominator invented."""
    passes = {(i, f) for i in range(3) for f in ("ts_momentum", "breakout")}
    t = _estate(tmp_path, passes)
    r = {x.question_id: x for x in receipts_from_tally("2026-11-20", t)}["HC.plants.power"]
    assert t["power"]["TREND"] == (6, 12) and r.outcome == "GREEN", r.detail


def test_twin_a_family_the_shape_map_does_not_know_is_counted_as_before_and_named(tmp_path):
    truth = {"C": {"class": "TREND", "params": {}, "symbol": "P-C"}}
    _plants(tmp_path, 3, [_row("P-C", "f"), _row("P-C", "breakout", final=True)], truth)
    t = tally(3, str(tmp_path))
    assert t["power"]["TREND"] == (1, 2) and "TREND" not in t.get("power_not_owed", {})
    assert t["power_unmapped"]["TREND"] == ["f"]
    assert "f" in power_receipt("2026-11-20", t, "seed 3").detail


def test_twin_classes_no_family_owns_are_counted_over_every_family(tmp_path):
    t = _estate(tmp_path, set())
    assert t["power"]["NULL"] == (0, 8)
    assert "NULL" not in t["power_not_owed"]
