"""F118 / CL-1093 (session A4, 2026-12-14; research/R-CL1093-solo-budgets.md).

23 unbudgeted gates read TIMEOUT at the 900 s default in the promotion. Addendum 984's route (one SOLO
measurement, a budget of three times it, rounded up) was never taken for them. A7 measured each alone and
serially through gate_copy.run at 0ba5bb7e (research/measure_cl1093_solo_2026-12-07.out.jsonl, c516476e).

PLANTS fail on 2f628f39 (no budget); TWINS hold on both."""
import json
import math
import os

from adaptive_apex.governance import release_gates as G

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOLO = os.path.join(ROOT, "research", "measure_cl1093_solo_2026-12-07.out.jsonl")
UNCAPPED = os.path.join(ROOT, "research", "measure_cl1093_solo_2026-12-18_uncapped.out.jsonl")
CL730 = os.path.join(ROOT, "research", "measure_cl1093_solo_2026-12-18_cl730.out.jsonl")


def _solo(path=SOLO):
    """The measure harness writes its estate-copy progress to stdout beside its rows: one JSON object per gate
    line, read as a row; any other line is the harness talking."""
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.lstrip().startswith("{")]


def _eligible():
    """GREEN alone, and three times the solo run is above the default (a budget below it would SHRINK the
    gate's time; `mc_s28f_tree_binding`, 184.4 s, is the one such)."""
    return [r for r in _solo() if r["verdict"] == "GREEN" and math.ceil(3 * r["seconds"]) > G.TIMEOUT_S]


def test_plant_each_gate_green_alone_has_its_984_budget():
    rows = _eligible()
    assert len(rows) == 19
    missing = [r["gate"] for r in rows if G.GATE_BUDGETS_S.get(r["gate"]) != math.ceil(3 * r["seconds"])]
    assert not missing, f"no 984 budget (3 x solo, rounded up) for {missing}"


def test_twin_a_gate_whose_three_times_solo_is_under_the_default_keeps_the_default():
    r = {x["gate"]: x for x in _solo()}["scripts/mc_s28f_tree_binding.py"]
    assert r["verdict"] == "GREEN" and math.ceil(3 * r["seconds"]) <= G.TIMEOUT_S
    assert "scripts/mc_s28f_tree_binding.py" not in G.GATE_BUDGETS_S


def test_twin_gates_not_green_alone_get_no_budget_from_this_record():
    """cl226 and cl404 reached the 3,600 s cap (no length measured); cl730 read RED alone (a stale mutant, not
    time). None is budgeted from THIS record.

    *(Dated note, 2026-12-18, session A4: ~~cl404 keeps its 2026-10-29 budget until a solo run measures it~~ -
    struck: the uncapped solo run measured cl226 and cl404 (the plant below budgets both from it), so this twin
    now asserts only that the capped record set none of them. Same day: ~~cl730 has no budget~~ - struck: its
    mutants repaired, it read GREEN alone and is budgeted from that run, not from this record.)*"""
    by = {x["gate"]: x for x in _solo()}
    assert by["scripts/mc_cl226_inflight_poll.py"]["verdict"] == "TIMEOUT"
    for g in ("scripts/mc_cl226_inflight_poll.py", "scripts/mc_cl404_receipt_chain_anchor.py"):
        r = by.get(g)
        assert r is None or r["verdict"] != "GREEN" or G.GATE_BUDGETS_S.get(g) != math.ceil(3 * r["seconds"])
    assert by["scripts/mc_cl730_one_hand.py"]["verdict"] != "GREEN"


def test_plant_the_two_capped_gates_take_their_uncapped_solo_984_budget():
    """F118 / CL-1093, 2026-12-18: cl226 and cl404 measured alone with a 14,400 s cap on 2f628f39 (GREEN,
    4100.0 s and 5059.4 s). Each budget is three times its solo run, rounded up, as 984 rules; cl404's
    2026-10-29 figure (3,032 s on a RED 1,010.5 s run) is replaced, not kept beside it."""
    rows = {x["gate"]: x for x in _solo(UNCAPPED)}
    assert set(rows) == {"scripts/mc_cl226_inflight_poll.py", "scripts/mc_cl404_receipt_chain_anchor.py"}
    for g, r in rows.items():
        assert r["verdict"] == "GREEN"
        assert G.GATE_BUDGETS_S.get(g) == math.ceil(3 * r["seconds"]), g


def test_plant_cl730_repaired_takes_its_solo_984_budget():
    """F118 / CL-1093, 2026-12-18: with its F2/F3 mutants repaired, mc_cl730 ran alone to its end, GREEN in
    589.1 s; three times it (1,768 s) is above the default, so 984 budgets it."""
    (r,) = _solo(CL730)
    assert r["gate"] == "scripts/mc_cl730_one_hand.py" and r["verdict"] == "GREEN"
    assert math.ceil(3 * r["seconds"]) > G.TIMEOUT_S
    assert G.GATE_BUDGETS_S.get(r["gate"]) == math.ceil(3 * r["seconds"])


def test_plant_cl730_mutants_take_the_dispatchers_open_of():
    """mc_cl730's F2 mutant wrapped `dispatcher.hand_busy` with three arguments; CL-1046 (3946cd1f) gave it
    `open_of`, so the gate died RED on a TypeError alone. Each mutant must accept what the real one does."""
    import importlib.util
    import inspect
    from adaptive_apex.governance import dispatcher as D
    spec = importlib.util.spec_from_file_location("_mc_cl730", os.path.join(ROOT, "scripts", "mc_cl730_one_hand.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for arm, name in (("F2", "hand_busy"), ("F3", "busy_hands")):
        real = inspect.signature(getattr(D, name))
        undo = mod._mutate(arm)
        try:
            got = inspect.signature(getattr(D, name))
            assert set(real.parameters) <= set(got.parameters), (arm, str(got), str(real))
        finally:
            undo()
