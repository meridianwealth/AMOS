"""F118 / CL-1148 (session A4, 2026-12-24; research/R-CL1094-never-green-gates.md sections 9, 9.1 and 9.2).

`mc_cl245_weekly_cadence` reached every cap it was given until 2026-12-24, when it ran ALONE and serially through
gate_copy.run at fcbad6b2 with a 14,400 s cap: RED in 3,823.0 s (research/cl1094/solo_2026-12-24.out.jsonl), and,
run directly with its whole output kept (research/cl1094/cl245_full_2026-12-24.txt), RED on I3 alone: R-CL245-1's
accepted set (addendum 981). Its only fault in a release batch is the 900 s default's TIMEOUT.

Addendum 984's rule (one solo run, a budget of three times it) applies to a gate whose solo RED is an ACCEPTED one,
on the record's own precedent: `mc_cl410_series_clock` was budgeted on 2026-10-28 "so the gate reaches the RED that
R-CL410-1 (addendum 952) accepts", on a solo run RED on I4b alone, and ruling 984 re-scaled that entry with the
other thirteen (addendum 989). CL-1093's twin "not green alone gets no budget from this record" kept out runs that
were capped or broken, not accepted REDs.

PLANTS fail on 8bbf0398c (no cl245 budget); TWINS hold on both."""
import json
import math
import os

from adaptive_apex.governance import accepted_reds as AR
from adaptive_apex.governance import release_gates as G

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOLO = os.path.join(ROOT, "research", "cl1094", "solo_2026-12-24.out.jsonl")
FULL = os.path.join(ROOT, "research", "cl1094", "cl245_full_2026-12-24.txt")
CL245 = "scripts/mc_cl245_weekly_cadence.py"


def _solo():
    """One JSON object per gate line; any other line is the measure harness's own progress."""
    with open(SOLO, encoding="utf-8") as fh:
        return {r["gate"]: r for r in (json.loads(x) for x in fh if x.lstrip().startswith("{"))}


def _full():
    with open(FULL, encoding="utf-8") as fh:
        return fh.read()


def test_plant_cl245_takes_its_984_budget_from_its_solo_run():
    r = _solo()[CL245]
    assert r["verdict"] == "RED" and r["seconds"] == 3823.0
    assert G.GATE_BUDGETS_S.get(CL245) == math.ceil(G.BUDGET_MULTIPLE * r["seconds"]) == 11469


def test_plant_cl245s_budget_rests_on_an_accepted_red_read_whole():
    """The budget is given BECAUSE the RED is accepted: the whole output's clauses are exactly the entry's."""
    assert CL245 in G.GATE_BUDGETS_S
    entry = AR.ACCEPTED[CL245]
    assert (entry.ruling, entry.addendum) == ("R-CL245-1", 981)
    clauses = AR.red_clauses(CL245, _full())
    assert clauses == ["I3"] and set(clauses) <= set(entry.clauses)


def test_twin_the_solo_tail_alone_cannot_show_the_clauses():
    """The measurer keeps the last 6,000 characters; cl245's twin tally is not in them, so the budget could not have
    been read off the solo record alone: the whole-output run is what carries it."""
    assert AR.red_clauses(CL245, _solo()[CL245]["tail"]) != ["I3"]


def test_twin_the_precedent_cl410_is_an_accepted_red_with_a_984_budget():
    g = "scripts/mc_cl410_series_clock.py"
    assert g in AR.ACCEPTED and G.GATE_BUDGETS_S[g] == math.ceil(G.BUDGET_MULTIPLE * 4374)


def test_twin_meta_plants_fire_reached_the_cap_and_gets_no_budget_from_this_record():
    r = _solo()["scripts/mc_meta_plants_fire.py"]
    assert r["verdict"] == "TIMEOUT"
    assert "scripts/mc_meta_plants_fire.py" not in G.GATE_BUDGETS_S


def test_twin_cl409_green_inside_its_budget_keeps_it():
    r = _solo()["scripts/mc_cl409_g4_intraday.py"]
    assert r["verdict"] == "GREEN" and r["seconds"] < G.GATE_BUDGETS_S["scripts/mc_cl409_g4_intraday.py"] == 9403
