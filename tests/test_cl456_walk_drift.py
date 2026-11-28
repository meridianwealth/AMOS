"""CL-456 (F10 LOOP-COST-INPUT): the drift watch over the declared Kraken
walk-charge figures. RULED in ledger addendum 988: "a reading that records and
never blocks".

Since CL-455 the gate reads the kappa store as of a pinned date and
`kappa_estimate.WALK_CHARGE` is declared at `WALK_CHARGE_RUN_ON`, so nothing
read how far the live store had moved from the declared figures. The watch
reads that distance and says when the deliberate re-run under addendum 953 is
DUE: when the floor crosses a registered world. A drift inside one bracket
cannot change R-CL216-3's reading, and the exactness test below pins that
claim on the gate's own rule.

Every store here is SYNTHETIC except the one test that reads the gate's
`KAPPAS` literal, so the file is hermetic. Research note
`research/R-CL456-CL491-drift-and-reach.md`.
"""
import ast
import importlib.util
import os

import pytest

from adaptive_apex.execution import kappa_estimate as ke
from adaptive_apex.execution import venue_fee_measure as vf

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORLDS = (0.5, 0.25, 0.8814, 1.0142, 1.0249)


def _rows(pair, kappa, n, run_on):
    """`n` clean informative runs of one pair at one kappa on one day: the
    bootstrap median of a constant sample is the constant, so the figures are
    exact."""
    return [{"pair": pair, "kappa": float(kappa), "informative": True,
             "first_fill_vs_touch_bps": 0.0, "snapshot_age_s": 0.5,
             "run_on": run_on, "ord_type": "m", "notional_usd": 100.0}
            for _ in range(n)]


def _declared(rows, as_of):
    """A declared table that IS the store as of `as_of` (the healthy twin)."""
    pf = ke.pair_floors(ke.rows_as_of(rows, as_of), seed=ke.WALK_CHARGE_SEED)
    return {k: {"design": "P1", "n": v["n"], "median": v["median"],
                "lower95": v["lower95"], "rule_reads": "P1"}
            for k, v in pf.items() if v["lower95"] is not None}


def _by(entries):
    return {e["instrument"]: e for e in entries}


# ─────────────────────────────────────────────── the worlds come from the gate

def test_the_worlds_are_the_gates_own_kappas_literal():
    """The frozen copy equals the gate's `KAPPAS`, read by `ast` here (CL-506:
    the library may not name the script). A world registered in one and not
    the other fails this test, which is what keeps the copy honest."""
    gate = os.path.join(REPO, "scripts", "mc_cl216_cost_notional_basis.py")
    tree = ast.parse(open(gate, encoding="utf-8").read())
    want = next(ast.literal_eval(n.value) for n in tree.body
                if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "KAPPAS")
    assert ke.registered_break_worlds() == tuple(float(k) for k in want)
    assert ke.registered_break_worlds(gate) == ke.REGISTERED_BREAK_WORLDS


def test_the_library_names_no_script_so_no_gate_enters_a_loop_closure():
    """CL-506: a code string naming a script pulls it into the import closure
    the census walks (`tests/test_git_env_census.py`). Docstrings and comments
    are prose; only a string the code builds is read here."""
    src = open(ke.__file__, encoding="utf-8").read()
    tree = ast.parse(src)
    docs = {id(n.body[0].value) for n in ast.walk(tree)
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
            and n.body and isinstance(n.body[0], ast.Expr)
            and isinstance(n.body[0].value, ast.Constant)}
    named = [n.value for n in ast.walk(tree)
             if isinstance(n, ast.Constant) and isinstance(n.value, str)
             and id(n) not in docs
             and (n.value == "scripts" or n.value.endswith(".py") and "mc_" in n.value)]
    assert named == []


def test_an_unreadable_world_list_raises_never_defaults(tmp_path):
    p = tmp_path / "gate.py"
    p.write_text("SEEDS = (1, 2)\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no KAPPAS literal"):
        ke.registered_break_worlds(str(p))


# ─────────────────────────────────────────────── twin and plants

def test_twin_the_store_at_the_declared_day_reads_unchanged():
    rows = _rows("ETH-USD", 0.70, 40, "2026-10-29")
    dec = _declared(rows, "2026-10-29")
    e = _by(ke.walk_charge_drift(rows, as_of="2026-10-29", worlds=WORLDS,
                                 declared=dec))["ETH-USD"]
    assert e["status"] == ke.UNCHANGED and e["crossed"] == []


def test_plant_a_drift_inside_one_bracket_reads_moved_not_due():
    rows = _rows("ETH-USD", 0.70, 40, "2026-10-29")
    dec = _declared(rows, "2026-10-29")
    rows += _rows("ETH-USD", 0.60, 200, "2026-11-02")      # median falls to 0.60
    e = _by(ke.walk_charge_drift(rows, as_of="2026-11-03", worlds=WORLDS,
                                 declared=dec))["ETH-USD"]
    assert e["now"]["n"] == 240 and round(e["now"]["lower95"], 4) == 0.60
    assert e["status"] == ke.IN_BRACKET


def test_plant_a_floor_crossing_a_registered_world_reads_rerun_due_and_names_it():
    rows = _rows("BTC-USD", 0.70, 40, "2026-10-29")
    dec = _declared(rows, "2026-10-29")
    rows += _rows("BTC-USD", 0.95, 200, "2026-11-02")      # crosses 0.8814 only
    e = _by(ke.walk_charge_drift(rows, as_of="2026-11-03", worlds=WORLDS,
                                 declared=dec))["BTC-USD"]
    assert e["status"] == ke.RERUN_DUE and e["crossed"] == [0.8814]
    assert not e["needs_world"]


def test_plant_a_crossing_of_the_p3_world_alone_is_a_crossing():
    # 1.0 is not a registered BREAK world, but P3's design reads it, so a
    # floor moving across 1.0 changes the rule's inputs.
    rows = _rows("BTC-USD", 0.95, 40, "2026-10-29")
    dec = _declared(rows, "2026-10-29")
    rows += _rows("BTC-USD", 1.005, 400, "2026-11-02")
    e = _by(ke.walk_charge_drift(rows, as_of="2026-11-03", worlds=WORLDS,
                                 declared=dec))["BTC-USD"]
    assert e["status"] == ke.RERUN_DUE and e["crossed"] == [1.0]


def test_plant_a_floor_above_every_world_says_register_a_world_first():
    rows = _rows("BTC-USD", 0.95, 40, "2026-10-29")
    dec = _declared(rows, "2026-10-29")
    rows += _rows("BTC-USD", 1.20, 400, "2026-11-02")
    e = _by(ke.walk_charge_drift(rows, as_of="2026-11-03", worlds=WORLDS,
                                 declared=dec))["BTC-USD"]
    assert e["status"] == ke.RERUN_DUE and e["needs_world"]
    assert "register a world above the bound first" in ke.walk_drift_line([e])


def test_plant_an_undeclared_pair_gaining_its_own_bound_is_due():
    rows = _rows("ETH-USD", 0.70, 40, "2026-10-29")
    dec = _declared(rows, "2026-10-29")
    rows += _rows("ALGO-USD", 0.40, ke.MIN_INFORMATIVE, "2026-11-02")
    e = _by(ke.walk_charge_drift(rows, as_of="2026-11-03", worlds=WORLDS,
                                 declared=dec))["ALGO-USD"]
    assert e["declared"] is None and e["status"] == ke.RERUN_DUE


def test_plant_a_declared_pair_with_no_bound_in_the_store_is_due():
    rows = _rows("ETH-USD", 0.70, 40, "2026-10-29")
    dec = _declared(rows, "2026-10-29")
    dec["SOL-USD"] = {"design": "P1", "n": 152, "median": 0.31,
                      "lower95": 0.0, "rule_reads": "P1"}
    e = _by(ke.walk_charge_drift(rows, as_of="2026-11-03", worlds=WORLDS,
                                 declared=dec))["SOL-USD"]
    assert e["now"]["lower95"] is None and e["status"] == ke.RERUN_DUE


def test_rows_dated_after_the_reading_day_are_not_read():
    rows = _rows("BTC-USD", 0.70, 40, "2026-10-29")
    dec = _declared(rows, "2026-10-29")
    rows += _rows("BTC-USD", 1.10, 400, "2026-11-05")      # after as_of
    rows += [dict(r, run_on=None) for r in _rows("BTC-USD", 1.10, 400, "x")]
    e = _by(ke.walk_charge_drift(rows, as_of="2026-11-03", worlds=WORLDS,
                                 declared=dec))["BTC-USD"]
    assert e["status"] == ke.UNCHANGED


def test_the_live_declaration_has_one_entry_per_declared_pair():
    rows = []
    for inst, d in ke.WALK_CHARGE.items():
        rows += _rows(inst, max(d["lower95"], 0.0), 30, ke.WALK_CHARGE_RUN_ON)
    got = _by(ke.walk_charge_drift(rows, as_of=ke.WALK_CHARGE_RUN_ON,
                                   worlds=WORLDS))
    assert set(got) == set(ke.WALK_CHARGE)


# ─────────────────────────────────────────────── the exactness the status claims

def _gate():
    spec = importlib.util.spec_from_file_location(
        "_mc_cl216_for_cl456", os.path.join(REPO, "scripts",
                                            "mc_cl216_cost_notional_basis.py"))
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    return g


def test_the_rule_reads_the_floor_only_through_its_bracket():
    """MOVED IN BRACKET claims R-CL216-3's reading cannot have changed. Pinned
    on the gate's own `monte_carlo`, cut to 300 cells a world over synthetic
    instruments: two floors in one bracket give the identical result, and two
    floors in different brackets select different worlds. If the rule ever
    reads the floor some other way, this fails and the status is false."""
    g = _gate()
    g.CELLS = 300
    inst = [(150.0, 40.0), (190.0, 80.0), (210.0, 5.0)]
    g._instruments = lambda rows: inst
    seeds = (1, 7)
    a = g.monte_carlo([], seeds, 0.70)
    b = g.monte_carlo([], seeds, 0.85)
    assert ke.rule_bracket(0.70, g.KAPPAS) == ke.rule_bracket(0.85, g.KAPPAS)
    assert a == b
    c = g.monte_carlo([], seeds, 0.95)
    assert ke.rule_bracket(0.95, g.KAPPAS) != ke.rule_bracket(0.85, g.KAPPAS)
    assert c["p2_break_worlds_passed"] != a["p2_break_worlds_passed"]


# ─────────────────────────────────────────────── the nightly line

def test_the_cost_drift_line_is_unchanged_without_a_drift_clause():
    assert vf.one_line([]) == vf._drift_text([]) + "; " + ke.walk_charge_line()


def test_the_cost_drift_line_carries_the_clause_when_given():
    rows = _rows("ETH-USD", 0.70, 40, "2026-10-29")
    clause = ke.walk_drift_line(ke.walk_charge_drift(
        rows, as_of="2026-10-29", worlds=WORLDS, declared=_declared(rows, "2026-10-29")))
    line = vf.one_line([], walk_drift=clause)
    assert line.endswith(clause) and "records only" in clause


def test_the_nightly_passes_the_clause_on_both_branches_and_moves_no_outcome():
    src = open(os.path.join(REPO, "adaptive_apex", "health", "full_assurance.py"),
               encoding="utf-8").read()
    tree = ast.parse(src)
    fn = next(n for n in ast.walk(tree)
              if isinstance(n, ast.FunctionDef) and n.name == "_cost_drift")
    calls = [c for c in ast.walk(fn) if isinstance(c, ast.Call)
             and getattr(c.func, "id", "") == "_drift_line"]
    assert len(calls) == 2
    assert all(any(k.arg == "walk_drift" for k in c.keywords) for c in calls)
    # the outcome is computed from the venue verdicts alone
    body = ast.get_source_segment(src, fn)
    assert 'outcome="AMBER" if bad else "GREEN"' in body
    assert "walk_drift" not in body.split("bad = [")[1].split("]")[0]
