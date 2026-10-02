"""I20 HC-TWO-OWNER — relations between stores are learned from the stores
and named when they break. Planted both ways on a temporary root.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.health import store_invariants as si

REPO = Path(__file__).resolve().parents[1]
SIDS = [f"S-{i}" for i in range(8)]


def _jsonl(root: Path, rel: str, rows):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _estate(root: Path, *, frozen_family=None, drop_processed=0, orphan=False,
            held_without_price=False, row_count=None):
    reg = [{"strategy_id": s, "family": "ma" if i % 2 else "bo", "spec_hash": str(i)}
           for i, s in enumerate(SIDS)]
    frozen = [dict(r) for r in reg]
    if frozen_family:
        frozen[3]["family"] = frozen_family
    _jsonl(root, "data/tester/registry.jsonl", reg)
    _jsonl(root, "data/tester/frozen.jsonl", frozen)
    tel = [{"telemetry_id": f"T|{s}|{d}", "strategy_id": s}
           for d in range(6) for s in SIDS]
    proc = [{"telemetry_id": t["telemetry_id"], "outcome": "ok"} for t in tel]
    if drop_processed:
        proc = proc[:-drop_processed]
    if orphan:
        proc[0]["telemetry_id"] += "|x"
    _jsonl(root, "data/forward/telemetry.jsonl", tel)
    _jsonl(root, "data/forward/processed.jsonl", proc)
    state = [{"strategy_id": s, "held": bool((i + d) % 2),
              "hold_px": (10.0 + i) if (i + d) % 2 else None}
             for d in range(10) for i, s in enumerate(SIDS)]
    if held_without_price:
        state[-1].update(held=True, hold_px=None)
    _jsonl(root, "data/tester/state.jsonl", state)
    p = root / "data/prospecting/table.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"row_count": 3 if row_count is None else row_count,
                             "rows": [1, 2, 3], "note": "x"}), encoding="utf-8")


def _kinds(root):
    return sorted((r["kind"], r.get("field") or r.get("then"))
                  for r in si.relations_that_hold(str(root)))


def _establish_all(root: Path) -> Path:
    health = root / "health_state"
    si.establish("2026-09-17", si.relations_that_hold(str(root)), "test",
                 str(health))
    return health


def _ask(root: Path, health: Path, day="2026-10-02", **kw):
    return si.store_relations_receipt(day, str(root), str(health), **kw)


def test_the_four_forms_are_learned_from_the_stores(tmp_path):
    _estate(tmp_path)
    got = _kinds(tmp_path)
    assert ("agree", "family") in got and ("agree", "spec_hash") in got
    assert ("implies", "hold_px") in got and ("count", "row_count") in got
    subs = {(r["a"], r["b"]) for r in si.relations_that_hold(str(tmp_path))
            if r["kind"] == "subset" and r["field"] == "telemetry_id"}
    assert subs == {("data/forward/processed.jsonl", "data/forward/telemetry.jsonl"),
                    ("data/forward/telemetry.jsonl", "data/forward/processed.jsonl")}


def test_a_relation_is_a_candidate_until_it_has_held_six_nights_running(tmp_path):
    _estate(tmp_path)
    health = tmp_path / "health_state"
    for night in range(1, 6):
        r, _ = _ask(tmp_path, health, day=f"2026-10-0{night}")
        assert r.outcome == "SKIPPED" and "UNMEASURED" in r.detail
    _ask(tmp_path, health, day="2026-10-05")           # the same day again
    assert json.loads((health / si.STATE_BASENAME).read_text())["established"] == {}
    _ask(tmp_path, health, day="2026-10-06")
    r, breaks = _ask(tmp_path, health, day="2026-10-07")
    assert r.outcome == "GREEN" and breaks == []
    assert "established relations between stores hold" in r.detail


def test_a_candidate_that_breaks_starts_again_and_raises_nothing(tmp_path):
    health = tmp_path / "health_state"
    _estate(tmp_path)
    for night in range(1, 4):
        _ask(tmp_path, health, day=f"2026-10-0{night}")
    _estate(tmp_path, row_count=9)
    r, breaks = _ask(tmp_path, health, day="2026-10-04")
    assert breaks == [] and r.outcome == "SKIPPED"
    cands = json.loads((health / si.STATE_BASENAME).read_text())["candidates"]
    assert not any('"count"' in k for k in cands)


def test_two_stores_that_stop_agreeing_are_named_with_the_field_and_the_key(tmp_path):
    _estate(tmp_path)
    health = _establish_all(tmp_path)
    assert _ask(tmp_path, health)[0].outcome == "GREEN"
    _estate(tmp_path, frozen_family="xx")
    r, breaks = _ask(tmp_path, health)
    assert r.outcome == "AMBER" and len(breaks) == 1
    assert ("data/tester/frozen.jsonl and data/tester/registry.jsonl no longer "
            "agree on `family` for 1 strategy_id(s) (e.g. S-3)") in r.detail


def test_an_id_that_matches_nothing_in_the_store_it_joins_to_is_named(tmp_path):
    _estate(tmp_path)
    health = _establish_all(tmp_path)
    _estate(tmp_path, orphan=True)
    r, breaks = _ask(tmp_path, health)
    assert r.outcome == "AMBER"
    assert any("data/forward/processed.jsonl: 1 `telemetry_id` value(s) are not "
               "in data/forward/telemetry.jsonl" in b for b in breaks)


def test_units_that_entered_and_never_came_out_are_named(tmp_path):
    _estate(tmp_path)
    health = _establish_all(tmp_path)
    _estate(tmp_path, drop_processed=5)
    r, breaks = _ask(tmp_path, health)
    assert r.outcome == "AMBER"
    assert any("data/forward/telemetry.jsonl: 5 `telemetry_id` value(s) are not "
               "in data/forward/processed.jsonl" in b for b in breaks)


def test_a_true_flag_beside_an_empty_field_and_a_count_off_its_list_are_named(tmp_path):
    _estate(tmp_path)
    health = _establish_all(tmp_path)
    _estate(tmp_path, held_without_price=True, row_count=7)
    r, breaks = _ask(tmp_path, health)
    assert any("data/tester/state.jsonl: 1 row(s) have `held` true and no "
               "`hold_px`" in b for b in breaks)
    assert any("data/prospecting/table.json: `row_count` is 7 and `rows` holds 3"
               in b for b in breaks)


def test_a_breach_never_removes_a_relation_from_the_record(tmp_path):
    _estate(tmp_path)
    health = _establish_all(tmp_path)
    before = (health / si.STATE_BASENAME).read_text()
    _estate(tmp_path, frozen_family="xx")
    assert _ask(tmp_path, health)[0].outcome == "AMBER"
    assert _ask(tmp_path, health, day="2026-10-03")[0].outcome == "AMBER"
    after = json.loads((health / si.STATE_BASENAME).read_text())
    assert after["established"] == json.loads(before)["established"]


def test_the_floors_keep_thin_relations_out(tmp_path):
    _jsonl(tmp_path, "data/a/x.jsonl", [{"k_id": i} for i in range(29)])
    _jsonl(tmp_path, "data/a/y.jsonl", [{"k_id": i} for i in range(40)])
    rels = si.relations_that_hold(str(tmp_path))
    # 29 values in x is under the floor; y's 40 are not all in x
    assert [r for r in rels if r["kind"] == "subset"] == []
    # a field filled on every row is not "implied" by anything
    _jsonl(tmp_path, "data/a/z.jsonl",
           [{"flag": bool(i % 2), "always": 1} for i in range(80)])
    assert [r for r in si.relations_that_hold(str(tmp_path))
            if r["kind"] == "implies"] == []


def test_a_store_that_disappears_breaks_what_named_it(tmp_path):
    _estate(tmp_path)
    health = _establish_all(tmp_path)
    (tmp_path / "data/tester/frozen.jsonl").unlink()
    r, breaks = _ask(tmp_path, health)
    assert r.outcome == "AMBER" and any("is gone" in b for b in breaks)


def test_read_only_records_nothing_and_no_store_is_unmeasured(tmp_path):
    r, _ = _ask(tmp_path, tmp_path / "h", read_only=True)
    assert r.outcome == "SKIPPED" and not (tmp_path / "h").exists()
    _estate(tmp_path)
    _ask(tmp_path, tmp_path / "h", read_only=True)
    assert not (tmp_path / "h").exists()


def test_the_module_names_no_store_and_no_field():
    src = (REPO / "adaptive_apex" / "health" / "store_invariants.py").read_text(
        encoding="utf-8")
    code = "\n".join(
        ast.get_source_segment(src, n) or "" for n in ast.parse(src).body
        if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)))
    for word in ("registry", "t0_frozen", "telemetry_id", "hold_px",
                 "row_count", "strategy_id", "processed"):
        assert word not in code, f"{word} is named in the code, not learned"


def test_the_nightly_asks_the_question():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and getattr(n.func, "id", "") == "store_relations_receipt"]
    assert len(calls) == 1


def _judged(root: Path, p_true, p_false, rel="data/loop_state/judged.jsonl"):
    rows = ([{"kc4_pass": True, "kc4_spa_p": p} for p in p_true]
            + [{"kc4_pass": False, "kc4_spa_p": p} for p in p_false])
    _jsonl(root, rel, rows)


def test_a_flag_one_boundary_divides_is_learned_and_a_row_beyond_the_far_side_breaks_it(tmp_path):
    """The fifth form, and the holdout lesson: a row INSIDE the sample's gap
    is not a break; a row beyond the other side's extreme is."""
    _judged(tmp_path, [0.001 * i for i in range(1, 41)],       # true: up to 0.040
            [0.06 + 0.001 * i for i in range(40)])             # false: from 0.060
    rels = [r for r in si.relations_that_hold(str(tmp_path)) if r["kind"] == "divides"]
    assert rels == [{"kind": "divides", "a": "data/loop_state/judged.jsonl",
                     "flag": "kc4_pass", "number": "kc4_spa_p", "true_is": "low",
                     "edge_true": 0.04, "edge_false": 0.06}]
    health = _establish_all(tmp_path)
    # a true row at 0.05 sits in the gap: the rule may simply be p < 0.055
    _judged(tmp_path, [0.001 * i for i in range(1, 41)] + [0.05],
            [0.06 + 0.001 * i for i in range(40)])
    assert _ask(tmp_path, health)[0].outcome == "GREEN"
    # a true row at 0.66 is where false rows live: that is the fault
    _judged(tmp_path, [0.001 * i for i in range(1, 41)] + [0.66],
            [0.06 + 0.001 * i for i in range(40)])
    r, breaks = _ask(tmp_path, health)
    assert r.outcome == "AMBER"
    assert "`kc4_pass` no longer follows `kc4_spa_p`" in breaks[0]
    assert "data/loop_state/judged.jsonl: 1 row(s)" in breaks[0]


def test_the_boundary_learned_in_one_store_is_checked_in_every_store_with_the_pair(tmp_path):
    _judged(tmp_path, [0.001 * i for i in range(1, 41)], [0.06 + 0.001 * i for i in range(40)])
    health = _establish_all(tmp_path)
    _jsonl(tmp_path, "data/loop_state/passed.jsonl",
           [{"kc4_pass": True, "kc4_spa_p": 0.6588}] * 3)
    r, breaks = _ask(tmp_path, health)
    assert r.outcome == "AMBER" and "data/loop_state/passed.jsonl: 3 row(s)" in breaks[0]
