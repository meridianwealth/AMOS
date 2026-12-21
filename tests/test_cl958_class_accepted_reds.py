"""F74 / CL-958, R-CL958-1 (e+), PROVISIONAL (session A6, 2026-12-02; Hussain's standing rule, ledger
0766b79b): the seven step-4 result gates whose rows are settled enter `accepted_reds` as CLASS entries,
each with exactly the clauses its RECORDED results run reads RED and a fail-closed reader of its own
print. None is in force until R-CL958-1 is RULED (`CLASS_RULING_ADDENDUM` None), so the release and
the close read as before. Research: research/R-CL958-1-step4-gates-as-release-gates-four-steps.md.

The fixtures under tests/fixtures/cl958_gate_outputs are each gate's real output, run once on
2026-12-02 at 347b573d through `release_gates._default_runner` with the argv the release builds.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from adaptive_apex.governance import accepted_reds as AR
from adaptive_apex.governance import release_gates as RG

REPO = Path(AR.__file__).resolve().parents[2]
FIX = Path(__file__).resolve().parent / "fixtures" / "cl958_gate_outputs"
GATES = sorted(AR.CLASS_ENTRIES)
IN_FORCE = AR.class_entries(ruling_addendum=99999)       # as they would read once ruled


def real(gate: str) -> str:
    return (FIX / (Path(gate).stem + ".txt")).read_text(encoding="utf-8")


def _res(gate, out, verdict="RED"):
    r = {"verdict": verdict}
    if verdict == "RED":
        r["red_clauses"] = AR.red_clauses(gate, out, IN_FORCE)
    return r


# ------------------------------------------------------------ nothing in force before the ruling
def test_no_class_entry_is_in_force_until_r_cl958_1_is_ruled():
    # 2026-12-03 (F120, session A6): R-CL958-1 RATIFIED in addendum 1542. The literal is set to it, and
    # the held-off reading is kept as the twin: without a ruling addendum, nothing would be in force.
    # The in-force proof is tests/test_cl958_ratified_in_force.py.
    assert AR.CLASS_RULING_ADDENDUM == 1542
    assert AR.class_entries(ruling_addendum=None) == AR.class_entries()       # the default is the literal


def test_twin_once_ruled_every_class_entry_carries_the_class_ruling_and_its_clauses():
    # + CL-1151, CL-1152, CL-1451 (F35); + five of CL-1094's never-GREEN gates (F118, session A4, 2026-12-21)
    assert set(IN_FORCE) == set(AR.CLASS_ENTRIES) and len(IN_FORCE) == 15
    for g, e in IN_FORCE.items():
        assert (e.ruling, e.addendum, e.clauses, e.reader) == \
            ("R-CL958-1", 99999, AR.CLASS_ENTRIES[g].clauses, AR.CLASS_ENTRIES[g].reader)
        assert e.reader in AR.READERS


# ------------------------------------------------------------ eligibility, from the record
def test_each_class_entry_stands_on_a_settled_row_whose_addendum_names_it():
    text = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    for g, e in AR.CLASS_ENTRIES.items():
        assert e.settled in AR.CLASS_SETTLED, g
        head = re.search(rf"^## Addendum {e.row_addendum}\b.*$", text, re.M)
        assert head is not None and e.row in head.group(0), (g, e.row_addendum)
        assert (REPO / g).is_file() and (REPO / e.record).is_file(), g


def test_plant_a_class_entry_on_an_open_row_is_never_in_force(monkeypatch):
    g = "scripts/mc_cl767.py"
    monkeypatch.setitem(AR.CLASS_ENTRIES, g, AR.ClassEntry(
        "CL-767", "OPEN", 1315, "x", frozenset({"H1b", "H2"}), "cl767_print"))
    assert g not in AR.class_entries(ruling_addendum=1)


def _recorded(gate: str, e: AR.ClassEntry) -> set:
    """The clauses the RECORDED results run reads RED, read from the record in its own form."""
    p = REPO / e.record
    if p.suffix in (".log", ".txt"):                   # .txt: F35's printed runs (CL-1151/1152/1451)
        return AR.READERS[e.reader](p.read_text(encoding="utf-8"))
    r = json.loads(p.read_text(encoding="utf-8"))
    if gate.endswith("mc_cl742_disk_watch_redo.py"):
        red = {f"O4 {c}" for c in AR._CL742_BREAK if r["results"]["O4"][c]["fail"]}
        return red | ({"worse than O2"} if r["worse_on_original"] else set())
    if gate.endswith("mc_cl762_delay_sweep.py"):
        return {k for run in r["runs"] for k in ("I1", "I2", "I3") if not run[k]}
    if gate.endswith("mc_cl743_final_read.py"):
        return AR.READERS[e.reader](r["verdict"] + "\n")
    if "mc_cl917_reused_symbols" in gate:
        return {k for run in r["runs"] for k, v in run.items()
                if v is False and k not in ("GATE_SOUND", "PASS")}
    if gate.endswith("mc_cl697_fold_refit.py"):
        return {k.split("_", 1)[0] for k, v in r.items() if re.match(r"G\d+_", k) and v is not True}
    # F118 / CL-1094 (session A4, 2026-12-21): the five records, each in its own form
    if gate.endswith("mc_cl1006_calibration_bytes.py"):
        return {k for k, v in r["invariants"].items() if v is not True}
    if "mc_cl910_" in gate:
        return {k for run in r["runs"] for k, v in run["invariants"].items() if v is not True}
    if gate.endswith("mc_cl955_turnover_basis.py"):
        return {k for k, v in r["criteria"].items() if v is not True} | \
            {f"plant {i}" for i, p in enumerate(r["plants_fired"], 1) if p is not True}
    if gate.endswith("mc_cl973_1_extent.py"):
        return {j for j in ("J1", "J2", "J3") if r[j]["holds"] is not True} | \
            {f"plant {k}" for k, p in r["plants"].items() if p.get("fails_as_required") is not True}
    raise AssertionError(gate)


def test_each_class_entry_carries_exactly_the_clauses_its_recorded_run_reads_red():
    for g, e in AR.CLASS_ENTRIES.items():
        assert _recorded(g, e) == set(e.clauses), g


# ------------------------------------------------------------ the readers on the gates' real output
@pytest.mark.parametrize("gate", GATES)
def test_twin_each_gates_real_output_reads_inside_its_set_except_cl762(gate):
    got = set(AR.red_clauses(gate, real(gate), IN_FORCE))
    if gate.endswith("mc_cl762_delay_sweep.py"):
        assert got == {"I1", "I2"}                 # I1 by 3cb57456's curve-only rule: outside the set
    elif gate.endswith("mc_cl697_fold_refit.py"):
        assert got == {"G2"}                       # G1 back in band since its record: a subset
    else:
        assert got == set(AR.CLASS_ENTRIES[gate].clauses)


@pytest.mark.parametrize("gate", GATES)
def test_release_reading_accepts_each_real_red_inside_its_set_and_fails_cl762_naming_i1(gate, monkeypatch):
    monkeypatch.setattr(AR, "ACCEPTED", {**AR.ACCEPTED, **IN_FORCE})
    sel = {"gates": {gate: ["test"], "scripts/mc_green.py": ["test"]}, "changed_modules": ["adaptive_apex/x.py"],
           "ungated": [], "gated": [], "harness_changed": False}
    r = RG.reading(sel, {gate: _res(gate, real(gate)), "scripts/mc_green.py": {"verdict": "GREEN"}})
    if gate.endswith("mc_cl762_delay_sweep.py"):
        assert r["status"] == RG.FAIL and r["failing"] == [gate]
        assert "I1" in r["accepted_refused"][gate]
    else:
        assert r["status"] == RG.PASS and r["failing"] == []
        assert r["accepted"][0]["ruling"] == "R-CL958-1"


@pytest.mark.parametrize("gate", GATES)
def test_plant_before_the_ruling_each_real_red_still_fails(gate):
    sel = {"gates": {gate: ["test"]}, "changed_modules": ["adaptive_apex/x.py"], "ungated": [],
           "gated": [], "harness_changed": False}
    r = RG.reading(sel, {gate: {"verdict": "RED", "red_clauses": ["x"]}})
    assert r["status"] == RG.FAIL and r["failing"] == [gate]


@pytest.mark.parametrize("gate", GATES)
def test_plant_a_timeout_a_green_or_no_clauses_is_never_accepted(gate):
    for res in ({"verdict": "TIMEOUT"}, {"verdict": "GREEN"}, {"verdict": "RED"},
                {"verdict": "RED", "red_clauses": []}):
        ok, _ = AR.judge(gate, res, IN_FORCE)
        assert not ok, (gate, res)


@pytest.mark.parametrize("gate", GATES)
def test_plant_an_unreadable_output_is_a_clause_no_entry_accepts(gate):
    for out in ("Traceback (most recent call last):\n  KeyError: 'x'\n", "", real(gate)[:40]):
        got = AR.red_clauses(gate, out, IN_FORCE)
        assert got and got[0].startswith(AR.UNREADABLE), (gate, out[:20])
        ok, _ = AR.judge(gate, {"verdict": "RED", "red_clauses": got}, IN_FORCE)
        assert not ok


# ------------------------------------------------------------ a planted extra clause, per print shape
PLANTS = {
    "scripts/mc_cl767.py": (lambda o: o.replace("H1 True  H1b False", "H1 False  H1b False", 1), "H1"),
    "scripts/mc_cl742_disk_watch_redo.py": (
        lambda o: re.sub(r"^(O4 .*?)I8=0/", r"\1I8=3/", o, count=1, flags=re.M), "O4 I8"),
    "scripts/mc_cl743_final_read.py": (
        lambda o: o.rstrip("\n") + "; rule 2: reproduction fails on seed 743\n", "rule 2"),
    "scripts/mc_cl762_delay_sweep.py": (lambda o: o.replace("| I3 GREEN", "| I3 RED", 1), "I3"),
    "scripts/mc_cl917_reused_symbols.py": (lambda o: o.replace('"S1": true', '"S1": false', 1), "S1"),
    "scripts/mc_cl917_reused_symbols_v2.py": (lambda o: o.replace('"S3": true', '"S3": false', 1), "S3"),
    "scripts/mc_r_cl995_1_misshape_excusal.py": (lambda o: o.replace("G3 True", "G3 False", 1), "G3"),
    "scripts/mc_r_cl1082_1_answered_later.py": (lambda o: o.replace(
        "P1: items ['ADD-9001'] reported True (want True)", "P1: items ['ADD-9001'] reported False (want True)", 1), "P1"),
    "scripts/mc_r_cl1007_1_cue_and_dispositions.py": (lambda o: o.replace("C1 True", "C1 False", 1), "C1"),
    "scripts/mc_cl697_fold_refit.py": (lambda o: o.replace('"G1_wfr_in_band": true',
                                                           '"G1_wfr_in_band": true,\n  "G3_new_in_band": false', 1),
                                       "G3"),
    # F118 / CL-1094 (session A4, 2026-12-21)
    "scripts/mc_cl1006_calibration_bytes.py": (lambda o: o.replace(
        "  OK   I1_CS_state_on_every_revision", "  FAIL I1_CS_state_on_every_revision").replace(
        "4 of 6 invariants hold", "3 of 6 invariants hold"), "I1_CS_state_on_every_revision"),
    "scripts/mc_cl910_fresh_step4.py": (lambda o: o.replace(
        '"J2_pooled_level_holds": true', '"J2_pooled_level_holds": false', 1), "J2_pooled_level_holds"),
    "scripts/mc_cl910_registration_options.py": (lambda o: o.replace(
        '"I3_recommended_beats_refusing": true', '"I3_recommended_beats_refusing": false', 1),
        "I3_recommended_beats_refusing"),
    "scripts/mc_cl955_turnover_basis.py": (lambda o: o.replace("'D1': True}", "'D1': False}", 1), "D1"),
    "scripts/mc_cl973_1_extent.py": (lambda o: re.sub(r'("J1": \{\n  "holds": )true', r"\1false", o, count=1), "J1"),
}


@pytest.mark.parametrize("gate", GATES)
def test_plant_a_real_output_with_one_clause_added_fails_naming_it(gate):
    plant, clause = PLANTS[gate]
    out = plant(real(gate))
    assert out != real(gate)
    got = AR.red_clauses(gate, out, IN_FORCE)
    assert clause in got, (gate, got)
    ok, why = AR.judge(gate, {"verdict": "RED", "red_clauses": got}, IN_FORCE)
    assert not ok and clause in why


def test_plant_a_verdict_that_contradicts_its_own_clauses_reads_unreadable():
    g = "scripts/mc_cl767.py"
    assert AR.red_clauses(g, real(g).replace("NOT CONFIRMED: read the hypotheses above", "CONFIRM O1"),
                          IN_FORCE) == [AR.UNREADABLE]
    g = "scripts/mc_cl742_disk_watch_redo.py"
    assert AR.red_clauses(g, real(g).replace("break invariants False", "break invariants True"),
                          IN_FORCE) == [AR.UNREADABLE]
    g = "scripts/mc_cl917_reused_symbols.py"
    assert AR.red_clauses(g, real(g).replace('"GATE_SOUND": false', '"GATE_SOUND": true', 1),
                          IN_FORCE) == [AR.UNREADABLE]
    g = "scripts/mc_cl697_fold_refit.py"
    assert AR.red_clauses(g, real(g).replace('"verdict": "RED"', '"verdict": "GREEN"'),
                          IN_FORCE) == [AR.UNREADABLE]
