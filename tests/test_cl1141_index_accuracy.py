"""F20 / CL-1141: index accuracy against matured truth, on its control chart.

Plants (RED on HEAD, where nothing reads the join): a hunt index that ranked arms WITH their realised depth
for 24 plans and then ranks them AGAINST it reads AMBER; a find-level count below 100 is UNMEASURED, never
GREEN; an index made of exploration alone is named so; the nightly asks the question and keeps the dated
presence truth. Twin on the same path: the same history with a newest plan in line is not AMBER.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _arms():
    from adaptive_apex.research.hunt_allocation import arm_of_cell_key
    out = {}
    for head in ("AAA-USD.CC", "BBB.US"):
        for iv in ("15m", "1h", "4h", "1d"):
            key = f"{head}|fam|@{iv}"
            arm = arm_of_cell_key(key)
            if arm and arm not in out:
                out[arm] = key
    assert len(out) >= 4
    return out


OUTCOME = {0: "screen: absent", 1: "toll gate: x", 2: "pilot: killed", 3: "holdout discipline: x",
           4: "judged: FAILED"}


def _stores(root: Path, n_plans: int, last_inverted: bool, bonus_only: bool = False):
    arms = _arms()
    names = sorted(arms)
    plans, prog = [], []
    for i in range(n_plans):
        order = list(range(len(names)))
        idx = {a: 0.01 * (k + 1) for k, a in enumerate(names)}
        plan = {"kind": "plan", "run_on": f"2026-11-{(i % 28) + 1:02d}", "tick_ordinal": i,
                "progress_rows_at_start": len(prog), "arms": {}}
        for a in names:
            bonus = idx[a] if bonus_only else idx[a] / 2
            plan["arms"][a] = {"index": idx[a], "index_basis": f"shrunk ... + exploration {bonus:.3f} (c=0.5)"}
        plans.append(plan)
        invert = last_inverted and i == n_plans - 1
        for k, a in enumerate(names):
            d = (len(names) - 1 - k) if invert else k
            d = min(4, d)
            # a little noise between plans so the chart has a spread
            for j in range(6):
                prog.append({"cell": arms[a] + f"|2026-11-01 0{j}:00",
                             "outcome": OUTCOME[min(4, d + (1 if (i + j) % 7 == 0 and d < 4 else 0))]})
        del order
    ls = root / "data" / "loop_state"
    ls.mkdir(parents=True)
    (ls / "bg_hunt_allocation.jsonl").write_text("".join(json.dumps(p) + "\n" for p in plans), encoding="utf-8")
    (ls / "bg_progress.jsonl").write_text("".join(json.dumps(r) + "\n" for r in prog), encoding="utf-8")
    return root


def test_plant_an_index_turning_against_its_outcomes_reads_amber(tmp_path):
    from adaptive_apex.health.index_accuracy import index_accuracy_receipt
    r = index_accuracy_receipt("2026-12-11", str(_stores(tmp_path, 25, last_inverted=True)))
    assert r.outcome == "AMBER" and "BELOW" in r.detail


def test_twin_the_same_history_in_line_is_not_amber_and_never_green_without_finds(tmp_path):
    from adaptive_apex.health.index_accuracy import index_accuracy_receipt
    r = index_accuracy_receipt("2026-12-11", str(_stores(tmp_path, 25, last_inverted=False)))
    assert r.outcome == "SKIPPED" and "UNMEASURED at the index's own target" in r.detail
    assert "0 finds" in r.detail


def test_plant_an_index_of_exploration_alone_is_named(tmp_path):
    from adaptive_apex.health.index_accuracy import index_accuracy_receipt
    r = index_accuracy_receipt("2026-12-11", str(_stores(tmp_path, 25, last_inverted=False, bonus_only=True)))
    assert "predicts nothing about finds" in r.detail


def test_plant_the_shadow_caps_the_alarm(tmp_path):
    from adaptive_apex.health.index_accuracy import index_accuracy_receipt
    r = index_accuracy_receipt("2026-12-11", str(_stores(tmp_path, 25, last_inverted=True)), shadow=True)
    assert r.outcome == "SKIPPED" and r.detail.startswith("SHADOW")


def test_plant_presence_truth_is_kept_dated_and_only_what_moved(tmp_path):
    from adaptive_apex.health import index_accuracy as ia
    pres = tmp_path / "data" / "prospecting"
    pres.mkdir(parents=True)

    def write(passes):
        (pres / "presence_records.json").write_text(json.dumps({"records": [
            {"instrument": "X.US", "family": "f", "n_attempts": 10, "n_hits": 4, "n_passes": passes},
            {"instrument": "Y.US", "family": "f", "n_attempts": 3, "n_hits": 1, "n_passes": 0}]}),
            encoding="utf-8")
    write(0)
    assert ia.record_presence_deltas("2026-12-11", str(tmp_path)) == 2
    assert ia.record_presence_deltas("2026-12-12", str(tmp_path)) == 0      # nothing moved, nothing written
    write(1)
    assert ia.record_presence_deltas("2026-12-13", str(tmp_path)) == 1
    rows = (tmp_path / "data" / "health" / ia.DELTAS_BASENAME).read_text(encoding="utf-8").splitlines()
    assert len(rows) == 2 and json.loads(rows[1])["changed"] == {"X.US|f": [10, 4, 1]}


def test_plant_the_nightly_asks_and_keeps_the_truth():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    assert "index_accuracy_receipt(" in src and "record_presence_deltas(run_on" in src
