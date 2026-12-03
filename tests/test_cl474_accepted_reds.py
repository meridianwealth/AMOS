"""F118 / CL-474 (RULED by Hussain, "yes", option (1), R-CL474-1, ledger addendum 1010; built by
session prod-07): ONE accepted list, read by the hand-off close and the release gate; a selected
gate reads ACCEPTED only when its RED clauses are a subset of its entry's; a gate with no entry
FAILS; the stamp names every ACCEPTED gate with its ruling; the promotion gate refuses an
accepted (carried) set that grew without a new entry.
"""
from __future__ import annotations

import json
from pathlib import Path

from adaptive_apex.governance import accepted_reds as AR
from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import promotion as P
from adaptive_apex.governance import release_gates as RG

G410 = "scripts/mc_cl410_series_clock.py"
G245 = "scripts/mc_cl245_weekly_cadence.py"
GSBE = "scripts/mc_size_by_evidence.py"
GF59 = "scripts/mc_f59_regime_proposals.py"
GF183 = "scripts/mc_f183_shadow_comparator.py"
OTHER = "scripts/mc_unlisted_gate.py"
REPO = Path(RG.__file__).resolve().parents[2]


# ------------------------------------------------------------ the outputs, in each gate's own print form
def out_410(invariants=None, plants=None, twin=True, live="RAN", verdict="RED"):
    inv = {f"I{i}": True for i in range(1, 12)} | {"I4b": True}
    inv.update(invariants or {})
    pl = {"argmax": True, "nomonths": True}
    pl.update(plants or {})
    lines = []
    for s in (20261027, 7):
        lines += [f"seed {s}: invariants {inv!r}", f"   plants RED {pl!r} twin {twin}", "   detail {}"]
    lines += ['live leg: {"state": "' + live + '"}',
              f"VERDICT {verdict}: 2 seed(s), 200 worlds per scenario; 4 plants RAN, 4 RED; "
              f"live leg {live}; prereg sha1 13f9ad13"]
    return "\n".join(lines) + "\n"


def out_245(tally=None, unfireable=(), verdict="RED"):
    t = {"worlds": 242}
    t.update(tally or {})
    lines = [f"twin (the build): {t!r}"]
    lines += [f"plant {p}: {'GREEN (unfireable?)' if p in unfireable else 'RED'} {{'worlds': 12}}"
              for p in ("no_dry_record", "kill_counts")]
    lines += [f"VERDICT: {verdict}"]
    return "\n".join(lines) + "\n"


def out_sbe(a=False, be=None, c=True, d=True, e=True):
    be_flags = {"ok_over_2x_every_cell": True, "ok_null_capital": False, "ok_low_t2_growth": False,
                "ok_bound_E": True}
    be_flags.update(be or {})
    rep = {"seed": 1, "A": {"ok": a}, "BE": {"ok": all(be_flags.values()), **be_flags},
           "C": {"ok": c}, "D": {"ok": d}, "E_construction": {"ok": e}}
    rep["verdict"] = "GREEN" if all(v["ok"] for k, v in rep.items() if isinstance(v, dict)) else "RED"
    return json.dumps(rep, indent=1) + "\n"


def _sel(*gates):
    return {"gates": {g: ["test"] for g in gates}, "changed_modules": ["adaptive_apex/x.py"],
            "ungated": [], "gated": [], "harness_changed": False}


def _res(gate, out, verdict="RED"):
    r = {"verdict": verdict}
    if verdict == "RED":
        r["red_clauses"] = AR.red_clauses(gate, out)
    return r


# ------------------------------------------------------------ the list itself
def test_the_three_entries_are_restated_with_the_clauses_their_rulings_accept():
    """(dated 2026-11-03, session prod-8a: four entries since F65 / CL-203, R-CL203-1 of addendum
    1046 — the name stays so a deleted test cannot hide behind a renamed one; the F59 entry carries
    R-CL203-2 of addendum 1058, which extends 1046 to the hindsight plant and names all four checks;
    dated 2026-11-18, session A8: five since F87 / CL-295, R-F87-5 of addendum 1320, mc_f183 RED on
    "d aligned" alone; dated 2026-11-19, session A6: six since F74 / CL-855, R-L02-1 of addendum 1222,
    mc_cl721 RED on G1 alone, a self-resolved PROVISIONAL under addendum 718; dated 2026-12-02, session
    A2: seven since F123 / CL-467, R-CL467-1 of addendum 1011, mc_size_verdict RED on arm 3 at n=200 alone;
    dated 2026-12-02, session A5: eight since F233 / CL-1015, R-CL1015-1 of addendum 1527, mc_rcl1015_1 RED
    on D2 and on D3 at q = 0 only; dated 2026-12-03, session A2: nine since F203 / CL-790, R-CL790-1 of
    addendum 1542 item 2, mc_f203_arch_readings RED on E1 alone, the gap the ruled build closed; dated
    2026-12-03, session A6: sixteen since F120, the seven class entries of R-CL958-1 (e+), RATIFIED in
    addendum 1542 item 16, each on exactly the clauses its recorded results run read RED)"""
    assert {g: (e.ruling, e.addendum, sorted(e.clauses)) for g, e in AR.ACCEPTED.items()} == {
        G245: ("R-CL245-1", 981, ["I3"]),
        G410: ("R-CL410-1", 952, ["I4b"]),
        GSBE: ("R-CL466-1", 1008, ["A", "B(ii)", "B(iii)"]),
        GF59: ("R-CL203-2", 1058, ["discrimination", "plant hindsight", "plant uncorrected", "twin"]),
        GF183: ("R-F87-5", 1320, ["d aligned"]),
        "scripts/mc_cl721_replay_gate.py": ("R-L02-1", 1222, ["G1"]),
        GSV: ("R-CL467-1", 1011, ["arm3 n=200 within-one-step"]),
        "scripts/mc_rcl1015_1_record_check.py": ("R-CL1015-1", 1527, ["D2", "D3 at q=0"]),
        "scripts/mc_f203_arch_readings.py": ("R-CL790-1", 1542, ["E1"]),
        "scripts/mc_cl742_disk_watch_redo.py": ("R-CL958-1", 1542, ["O4 I5"]),
        "scripts/mc_cl762_delay_sweep.py": ("R-CL958-1", 1542, ["I2"]),
        "scripts/mc_cl767.py": ("R-CL958-1", 1542, ["H1b", "H2"]),
        "scripts/mc_cl743_final_read.py": ("R-CL958-1", 1542, sorted(f"rule 1 {p}" for p in (
            "build_method P-O3", "build_method P-O4", "build_method P-RB", "handoff_check P-RB",
            "log_fault P-O3", "log_fault P-O4", "log_fault P-RB", "record_ruling P-RB"))),
        "scripts/mc_cl917_reused_symbols.py": ("R-CL958-1", 1542, ["S5_plant_red"]),
        "scripts/mc_cl917_reused_symbols_v2.py": ("R-CL958-1", 1542, ["S5_plant_red"]),
        "scripts/mc_cl697_fold_refit.py": ("R-CL958-1", 1542, ["G1", "G2"]),
    }
    assert all(e.reader in AR.READERS for e in AR.ACCEPTED.values())


def test_the_close_and_the_release_gate_read_one_list():
    assert HC.ACCEPTED_REDS == {g: (e.ruling, e.declared) for g, e in AR.ACCEPTED.items()}
    assert RG.AR is AR and HC.AR is AR


def test_each_entrys_ruling_resolves_to_its_own_addendum_on_the_committed_ledger():
    text = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    got = HC.accepted_reds(text)
    assert {g: add for g, (_, add) in got.items()} == {g: e.addendum for g, e in AR.ACCEPTED.items()}


# ------------------------------------------------------------ the readers, each fail-closed
def test_each_reader_reads_its_gate_red_on_exactly_the_ruled_clauses():
    assert AR.red_clauses(G410, out_410({"I4b": False})) == ["I4b"]
    assert AR.red_clauses(G245, out_245({"I3": 2})) == ["I3"]
    assert AR.red_clauses(GSBE, out_sbe()) == ["A", "B(ii)", "B(iii)"]


def test_each_reader_names_every_other_clause_it_reads_red():
    assert AR.red_clauses(G410, out_410({"I4b": False, "I2": False}, {"argmax": False}, twin=False,
                                        live="ABSENT")) == ["I2", "I4b", "live", "plant argmax", "twin"]
    assert AR.red_clauses(G245, out_245({"I3": 2, "I1": 1}, unfireable=("kill_counts",))) == \
        ["I1", "I3", "plant kill_counts"]
    assert AR.red_clauses(GSBE, out_sbe(be={"ok_over_2x_every_cell": False}, c=False)) == \
        ["A", "B(i)", "B(ii)", "B(iii)", "C"]


def test_an_output_a_reader_cannot_read_is_a_clause_no_entry_accepts():
    for g in (G410, G245, GSBE):
        assert AR.red_clauses(g, "Traceback (most recent call last):\n  KeyError: 'x'\n") == [AR.UNREADABLE]
    # RED with every printed clause true: something the print does not show broke
    assert AR.red_clauses(G245, out_245(verdict="RED")) == [AR.UNREADABLE]


# ------------------------------------------------------------ the release gate's reading
def test_twin_an_accepted_gate_red_on_its_ruled_clause_reads_accepted_with_its_ruling():
    sel = _sel(G410, "scripts/mc_green.py")
    res = {G410: _res(G410, out_410({"I4b": False})), "scripts/mc_green.py": {"verdict": "GREEN"}}
    r = RG.reading(sel, res)
    assert r["status"] == RG.PASS and r["failing"] == []
    assert r["accepted"] == [{"gate": G410, "ruling": "R-CL410-1", "addendum": 952, "clauses": ["I4b"]}]
    assert r["accepted_entries"][G410] == {"ruling": "R-CL410-1", "addendum": 952, "clauses": ["I4b"]}


def test_plant_an_accepted_gate_red_on_a_clause_outside_its_set_fails_naming_the_clause():
    sel = _sel(G410, "scripts/mc_green.py")
    res = {G410: _res(G410, out_410({"I4b": False, "I9": False})), "scripts/mc_green.py": {"verdict": "GREEN"}}
    r = RG.reading(sel, res)
    assert r["status"] == RG.FAIL and r["failing"] == [G410] and r["accepted"] == []
    assert "I9" in r["accepted_refused"][G410] and "I4b" not in r["accepted_refused"][G410].split("RED on ")[1].split(",")[0]


def test_plant_a_gate_with_no_entry_fails_and_twin_green_does_not():
    sel = _sel(OTHER)
    r = RG.reading(sel, {OTHER: {"verdict": "RED", "red_clauses": ["I4b"]}})
    assert r["status"] == RG.FAIL and r["failing"] == [OTHER] and r["accepted"] == []
    r = RG.reading(sel, {OTHER: {"verdict": "GREEN"}})
    assert r["status"] == RG.PASS and r["failing"] == []


def test_plant_an_accepted_gate_that_timed_out_or_kept_no_clauses_fails():
    sel = _sel(GSBE, "scripts/mc_green.py")
    for res in ({"verdict": "TIMEOUT"}, {"verdict": "RED"}, {"verdict": "RED", "red_clauses": []}):
        r = RG.reading(sel, {GSBE: res, "scripts/mc_green.py": {"verdict": "GREEN"}})
        assert r["status"] == RG.FAIL and r["failing"] == [GSBE], res


def test_run_gates_reads_an_accepted_gates_clauses_from_its_whole_output_and_keeps_none_of_it(tmp_path):
    gate_src = "import sys\n\n\ndef main():\n    return 1\n\n\nif __name__ == '__main__':\n    sys.exit(main())\n"
    for g in (GSBE, OTHER):
        (tmp_path / g).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / g).write_text(gate_src, encoding="utf-8")
    text = ("x" * 5000) + out_sbe()           # the clauses sit far above the kept tail

    def runner(argv, cwd, timeout):
        return {"rc": 1, "tail": text[-600:], "seconds": 0.1, "out": text}
    out = RG.run_gates(tmp_path, _sel(GSBE, OTHER), python="py", on="2026-10-30", runner=runner)
    assert out[GSBE]["red_clauses"] == ["A", "B(ii)", "B(iii)"]
    assert "red_clauses" not in out[OTHER]
    assert all("out" not in r for r in out.values())

    def tail_only(argv, cwd, timeout):
        return {"rc": 1, "tail": text[-600:], "seconds": 0.1}
    out = RG.run_gates(tmp_path, _sel(GSBE), python="py", on="2026-10-30", runner=tail_only)
    assert out[GSBE]["red_clauses"] is None
    assert RG.reading(_sel(GSBE), out)["failing"] == [GSBE]


# ------------------------------------------------------------ the close
def test_the_close_accepts_a_listed_gate_only_on_its_ruled_clauses():
    acc = {G245: ("R-CL245-1", 981)}
    base = {G245: {"verdict": "GREEN"}}
    ok, _, d = HC.read_fold_gates([G245], {G245: _res(G245, out_245({"I3": 2}))}, base, {}, acc)
    assert ok and len(d["accepted"]) == 1 and d["clause_refused"] == []
    ok, why, d = HC.read_fold_gates([G245], {G245: _res(G245, out_245({"I3": 2, "I2": 1}))}, base, {}, acc)
    assert not ok and d["accepted"] == [] and "I2" in d["clause_refused"][0] and "NOT accepted by clause" in why


# ------------------------------------------------------------ the promotion gate
def _rec(accepted, entries):
    return {"mc": {"accepted": [{"gate": g, "ruling": entries.get(g)} for g in accepted],
                   "accepted_entries": dict(entries)}}


E = {G245: "R-CL245-1", G410: "R-CL410-1"}


def test_plant_a_carried_set_grown_without_a_new_entry_is_refused():
    reasons, grown = P.accepted_problems(_rec([G245, G410], E), _rec([G245], E))
    assert grown == [G410] and any("without a new entry" in r for r in reasons)


def test_twin_a_carried_set_grown_by_a_new_entry_or_unchanged_or_shrunk_passes():
    assert P.accepted_problems(_rec([G245, G410], E), _rec([G245], {G245: "R-CL245-1"})) == ([], [])
    assert P.accepted_problems(_rec([G245], E), _rec([G245], E)) == ([], [])
    assert P.accepted_problems(_rec([], E), _rec([G245, G410], E)) == ([], [])
    assert P.accepted_problems(_rec([G245], E), None) == ([], [])


def test_plant_an_accepted_gate_naming_another_ruling_than_its_entry_is_refused():
    rec = {"mc": {"accepted": [{"gate": G245, "ruling": "R-ZZ-9"}], "accepted_entries": E}}
    reasons, _ = P.accepted_problems(rec, None)
    assert reasons and "R-ZZ-9" in reasons[0]


def test_the_gate_record_carries_the_accepted_gates_and_the_list_and_the_verdict_refuses_growth():
    mc = {"status": "PASS", "failing": [], "missing": [], "green": ["g"], "ungated": [], "selected": 2,
          "accepted": [{"gate": G410, "ruling": "R-CL410-1", "addendum": 952, "clauses": ["I4b"]}],
          "accepted_entries": AR.entries_view()}
    rec = P.gate_record(commit="c" * 40, tree="t" * 40, base=None, sealed={}, mc=mc,
                        replay={"status": "NONE"}, carried=[])
    assert rec["mc"]["accepted"] == [{"gate": G410, "ruling": "R-CL410-1"}]
    assert rec["mc"]["accepted_entries"][G410] == "R-CL410-1"
    prev = json.loads(json.dumps(rec))
    prev["mc"]["accepted"] = []
    v = P.verdict(rec, commit="c" * 40, tree="t" * 40, previous_record=prev)
    assert "gate:" + G410 in v.grown and any("without a new entry" in r for r in v.reasons)
    v = P.verdict(rec, commit="c" * 40, tree="t" * 40, previous_record=rec)
    assert not any("accepted" in r for r in v.reasons)


# ------------------------------------------------------------ F65 / CL-203: F59's gate (R-CL203-1, addendum 1046)
#: the gate's own print at HEAD 1b5c2d2a (2026-11-03, session prod-8a), verbatim but for the artifact path
F59_RED_AT_HEAD = """F59 REGIME-THRESHOLD PROPOSALS — RED
  live regime_estimator.filtered_labels.vol_quantile = 0.7, declared share 0.3000, alpha 0.05, chi2(1) crit 3.8415, median floor 0.5
  plants: 9 RED of 12 RUN over fixed seeds [7, 11]; 200 worlds per RATE cell
    uncorrected                0/2 RED  — raw=42.5% corrected=0.0% outside (0.01, 0.1)
    bound-removed              2/2 RED  — RED: lifting the floor turns a recorded contradiction into a proposal
    hindsight                  1/2 RED  — no proposal to score (NO_OCCASION)
    degenerate-horizon         2/2 RED  — RED: the rule does not clear, the LONGEST usable horizon is taken and the basis says so
    silence-as-a-pass          2/2 RED  — RED: the two records are distinguishable — a sweep that ran carries its reason and a stripped on
    untestable-as-no-occasion  2/2 RED  — RED: an all-calm world reads UNTESTABLE and says the correction is unmeasurable, never NO_OCCASI
  green twin inside the size band on 0/2 fixed seeds — rate=0.0% share=0.303753665 band=(0.01, 0.1)
  discrimination (power AT a controlled size): size 0.0% inside (0.01, 0.1); power 10% / 76% / 100% — rising in drift
  two runs byte-identical: True
  artifact: artifacts/mc_f59_regime_proposals.json
"""


def _f59(**sub):
    out = F59_RED_AT_HEAD
    for old, new in sub.values():
        assert out.count(old) == 1, old
        out = out.replace(old, new)
    return out


def test_f59_reader_reads_the_heads_print_red_on_the_ruled_checks_and_the_hindsight_plant():
    assert AR.red_clauses(GF59, F59_RED_AT_HEAD) == ["discrimination", "plant hindsight", "plant uncorrected",
                                                    "twin"]


def test_twin_f59_red_on_only_its_ruled_checks_reads_accepted_with_its_ruling():
    """(dated 2026-11-03: the gate's own print at HEAD, all four RED checks, reads ACCEPTED under
    R-CL203-2 of addendum 1058; before that ruling it read the hindsight plant outside the set)"""
    assert AR.red_clauses(GF59, F59_RED_AT_HEAD) == ["discrimination", "plant hindsight", "plant uncorrected",
                                                    "twin"]
    ok, why = AR.judge(GF59, {"verdict": "RED", "red_clauses": AR.red_clauses(GF59, F59_RED_AT_HEAD)})
    assert ok and "R-CL203-2" in why and "1058" in why
    out = _f59(h=("hindsight                  1/2 RED", "hindsight                  2/2 RED"))
    assert AR.red_clauses(GF59, out) == ["discrimination", "plant uncorrected", "twin"]
    assert AR.judge(GF59, {"verdict": "RED", "red_clauses": AR.red_clauses(GF59, out)})[0]


def test_plant_f59_red_on_the_unruled_hindsight_plant_fails_naming_it():
    """(dated 2026-11-03: the hindsight plant is RULED in by R-CL203-2, addendum 1058, so the plant
    is now a check OUTSIDE the four: the untestable plant, which no ruling accepts)"""
    out = _f59(un=("untestable-as-no-occasion  2/2 RED", "untestable-as-no-occasion  1/2 RED"))
    ok, why = AR.judge(GF59, {"verdict": "RED", "red_clauses": AR.red_clauses(GF59, out)})
    assert not ok and "plant untestable-as-no-occasion" in why and "R-CL203-2" in why


def test_plant_f59_red_on_any_other_plant_or_a_broken_determinism_fails_naming_each():
    out = _f59(h=("hindsight                  1/2 RED", "hindsight                  2/2 RED"),
               b=("bound-removed              2/2 RED", "bound-removed              1/2 RED"),
               i=("byte-identical: True", "byte-identical: False"))
    red = AR.red_clauses(GF59, out)
    assert {"plant bound-removed", "identical"} <= set(red)
    assert not AR.judge(GF59, {"verdict": "RED", "red_clauses": red})[0]


def test_f59_discrimination_reads_red_on_each_of_its_three_conditions_and_green_inside_them():
    good = _f59(d=("size 0.0% inside", "size 5.0% inside"))
    assert "discrimination" not in AR.red_clauses(GF59, good)
    for old, new in (("size 5.0% inside", "size 12.0% inside"),       # over the band
                     ("power 10% / 76% / 100%", "power 10% / 76% / 80%"),
                     ("— rising in drift", "— NOT monotone in drift")):
        assert good.count(old) == 1, old
        assert "discrimination" in AR.red_clauses(GF59, good.replace(old, new)), old


def test_f59_an_unreadable_print_or_red_with_every_check_true_is_a_clause_no_entry_accepts():
    assert AR.red_clauses(GF59, "Traceback (most recent call last):\n  KeyError: 'x'\n") == [AR.UNREADABLE]
    assert AR.red_clauses(GF59, F59_RED_AT_HEAD.replace("discrimination (power", "discrim (power")) == \
        [AR.UNREADABLE]
    all_true = _f59(u=("uncorrected                0/2 RED", "uncorrected                2/2 RED"),
                    h=("hindsight                  1/2 RED", "hindsight                  2/2 RED"),
                    t=("on 0/2 fixed seeds", "on 2/2 fixed seeds"),
                    d=("size 0.0% inside", "size 5.0% inside"))
    assert AR.red_clauses(GF59, all_true) == [AR.UNREADABLE]
    assert AR.red_clauses(GF59, all_true.replace("PROPOSALS — RED", "PROPOSALS — GREEN")) == []


# --- F87 / F183: the reader of scripts/mc_f183_shadow_comparator.py (re-pointed 2cb9c7fc) ----------------
def _f183(mism=0, ticks=1620, plant=True, d=None, verdict="RED", qualifying="[]"):
    dd = {"measured_gain": 0.6038, "depleting_gain": 0.6166, "aligned_loss": 0.1456}
    dd.update(d or {})
    dd["passes_rule"] = (dd["measured_gain"] >= 0.05 and dd["depleting_gain"] >= 0.05
                         and dd["aligned_loss"] <= 0.02)
    rows = []
    for seed in (7, 11, 739938):
        row = {"plant_a_red": plant,
               "c": {"measured_gain": 0.5, "depleting_gain": 0.5, "aligned_loss": 0.2, "passes_rule": False},
               "d": dd}
        rows.append(f"{seed} {row!r}")
    return "\n".join([f"shipped-path ticks {ticks}, mismatches {mism}",
                      "measured|7|a {'worlds': 60}", *rows,
                      f"qualifying: {qualifying}", f"RESULT {verdict} -> x.json"]) + "\n"


def _read183(out):
    return sorted(AR.READERS["f183_print"](out))


def test_f183_reader_reads_the_heads_print_red_on_the_aligned_twin_alone():
    assert _read183(_f183()) == ["d aligned"]


def test_plant_f183_a_shipped_allocator_that_disagrees_with_the_ruled_d_is_its_own_clause():
    assert _read183(_f183(mism=514)) == ["d aligned", "shipped mismatch"]
    assert _read183(_f183(ticks=0)) == ["d aligned", "shipped mismatch"]


def test_plant_f183_a_plant_that_stops_firing_or_a_lost_gain_is_named_each():
    assert _read183(_f183(plant=False)) == ["d aligned", "plant a"]
    assert _read183(_f183(d={"measured_gain": 0.01})) == ["d aligned", "d measured"]
    assert _read183(_f183(d={"depleting_gain": 0.0})) == ["d aligned", "d depleting"]


def test_twin_f183_green_with_d_qualifying_reads_no_clause():
    assert _read183(_f183(d={"aligned_loss": 0.01}, verdict="GREEN", qualifying="['d']")) == []


def test_f183_an_unreadable_print_or_a_rule_restated_wrong_is_a_clause_no_entry_accepts():
    assert _read183("") == [AR.UNREADABLE]
    assert _read183(_f183().replace("qualifying:", "q:")) == [AR.UNREADABLE]
    lying = _f183().replace("'passes_rule': False}}", "'passes_rule': True}}")
    assert _read183(lying) == [AR.UNREADABLE]
    assert _read183(_f183(d={"aligned_loss": 0.01}, verdict="RED")) == [AR.UNREADABLE]


# --- F87 / CL-295, R-F87-5 (addendum 1320): the entry accepts the head's RED and nothing wider ------------
def test_f183_entry_accepts_the_heads_red_on_d_aligned_alone():
    """GREEN twin: the gate's print as it stands at the fold's head (d aligned, alone) is ACCEPTED."""
    ok, why = AR.judge(GF183, {"verdict": "RED", "red_clauses": AR.red_clauses(GF183, _f183())})
    assert ok, why


def test_plant_f183_entry_still_fails_any_other_clause_a_timeout_or_an_unreadable_print():
    """RED plants: each clause outside R-F87-5's set, and every non-RED verdict, still FAILS the close."""
    for out in (_f183(mism=514), _f183(ticks=0), _f183(plant=False),
                _f183(d={"measured_gain": 0.01}), _f183(d={"depleting_gain": 0.0}), "no print"):
        assert not AR.judge(GF183, {"verdict": "RED", "red_clauses": AR.red_clauses(GF183, out)})[0]
    assert not AR.judge(GF183, {"verdict": "TIMEOUT", "red_clauses": ["d aligned"]})[0]


# ------------------------------------------------------------ F74 / CL-855: mc_cl721 (R-L02-1, addendum 1222)
G721 = "scripts/mc_cl721_replay_gate.py"


def test_cl721_reader_reads_the_counted_run_red_on_g1_alone_and_accepts_it():
    """The counted run's last line (fd59b078; the same at d1a92fb1): RED on G1 alone, accepted under R-L02-1."""
    out = ("SEED 7212: ...\n  FAIL: G1 refused 0.462 (se 0.062, n 65) of BELOW judge passes\n"
           "  PLANT (replay reads the backtest's figure): G1 RED (as it must)\n"
           "FAIL: seed 7212: G1 refused 0.462 (se 0.062, n 65) of BELOW judge passes\n")
    assert AR.red_clauses(G721, out) == ["G1"]
    ok, why = AR.judge(G721, {"verdict": "RED", "red_clauses": ["G1"]})
    assert ok and "R-L02-1" in why


def test_plant_cl721_red_on_g2_or_a_dead_plant_or_an_unreadable_line_fails():
    two = "FAIL: seed 7211: G2 kept 0.700 (se 0.04, n 80) of ABOVE judge passes | seed 7212: plant did not read RED\n"
    assert AR.red_clauses(G721, two) == ["G2", "plant"]
    assert not AR.judge(G721, {"verdict": "RED", "red_clauses": ["G1", "G2"]})[0]
    assert AR.red_clauses(G721, "FAIL: seed 7212: something new\n") == [AR.UNREADABLE]
    assert AR.red_clauses(G721, "Traceback (most recent call last):\n") == [AR.UNREADABLE]
    assert AR.red_clauses(G721, "  PASS\nPASS\n") == []


# ------------------------------------------------------------ F123 / CL-467: mc_size_verdict (R-CL467-1, addendum 1011)
GSV = "scripts/mc_size_verdict.py"


def _sv_out(*why, green=False):
    if green:
        return "{}\n\nMC GREEN — seed 20260916, 4,000 worlds: arms 1, 3 and 6 hold and arm 2 shows the stated shape\n"
    return ("{}\n\n" + f"MC RED — seed 20260916, 4,000 worlds, {len(why)} arm(s):\n"
            + "".join(f"  - {w}\n" for w in why))


ARM3 = "arm3 n=200 window_within_one_step 0.881 < 0.95 (pre-registered)"


def test_size_verdict_reader_reads_the_gates_own_print_red_on_arm3_alone():
    """The gate as it stands after 0df636be, run now: one WHY line, arm 3 at n=200."""
    import subprocess
    import sys
    p = subprocess.run([sys.executable, str(REPO / GSV)], cwd=REPO, capture_output=True, text=True,
                       encoding="utf-8", timeout=600)
    assert AR.red_clauses(GSV, p.stdout) == ["arm3 n=200 within-one-step"]


def test_twin_size_verdict_red_on_arm3_alone_reads_accepted_with_its_ruling():
    ok, why = AR.judge(GSV, _res(GSV, _sv_out(ARM3)))
    assert ok and "R-CL467-1" in why and "1011" in why


def test_plant_size_verdict_red_on_any_other_arm_fails_naming_it():
    for line, clause in (("arm2 200: the farthest bin [4,1e9) disagrees 150 of 19,986, upper 95% limit "
                          "0.008 >= 0.005 (R-CL467-1, addendum 1011)", "arm2"),
                         ("arm1 B'=A: the size-aware verdict does not reproduce", "arm1"),
                         ("arm6 speed limit: the A and B' windows disagree", "arm6"),
                         ("arm3 n=30 window_inside_truth 0.90000 < 0.95 (pre-registered)", "arm3 n=30 inside-truth")):
        ok, why = AR.judge(GSV, _res(GSV, _sv_out(ARM3, line)))
        assert not ok and clause in why, why


def test_size_verdict_unreadable_or_miscounted_print_is_a_clause_no_entry_accepts():
    assert AR.red_clauses(GSV, "Traceback (most recent call last):\n") == [AR.UNREADABLE]
    assert AR.red_clauses(GSV, _sv_out(ARM3).replace("1 arm(s)", "2 arm(s)")) == [AR.UNREADABLE]
    assert AR.red_clauses(GSV, _sv_out("arm9 something new")) == [AR.UNREADABLE]
    assert AR.red_clauses(GSV, _sv_out(green=True)) == []
    assert not AR.judge(GSV, {"verdict": "GREEN"})[0]


# ------------------------------------------------------------ mc_rcl1015_1 (F233 / CL-1015, R-CL1015-1, addendum 1527)
G1015 = "scripts/mc_rcl1015_1_record_check.py"


def out_1015(d=("PASS", "FAIL", "FAIL", "PASS"), d3=("q=0.0",), seeds=(1015, 10151), verdict="RED"):
    lines = []
    for s in seeds:
        lines.append(f"seed {s}: " + ", ".join(f"D{i + 1} {v}" for i, v in enumerate(d)))
        if d[2] == "FAIL":
            lines += [f"    D3 n=200 flake=0.1 {q} fg=0.02 W1_WRONG" for q in d3]
        if d[1] == "FAIL":
            lines.append("    D2b n=200 flake=0.0 q=0.016 fg=0.0")
    lines.append(f"VERDICT: {verdict}")
    return "\n".join(lines) + "\n"


def test_rcl1015_reader_reads_the_heads_print_red_on_D2_and_D3_at_q0():
    assert AR.red_clauses(G1015, out_1015()) == ["D2", "D3 at q=0"]


def test_plant_rcl1015_a_D3_reason_at_q_above_0_is_plain_D3_and_not_accepted():
    assert AR.red_clauses(G1015, out_1015(d3=("q=0.0", "q=0.05"))) == ["D2", "D3"]
    assert AR.judge(G1015, {"verdict": "RED", "red_clauses": ["D2", "D3"]})[0] is False


def test_plant_rcl1015_a_D3_fail_with_no_reason_printed_is_plain_D3():
    assert AR.red_clauses(G1015, out_1015(d3=())) == ["D2", "D3"]


def test_plant_rcl1015_D1_or_D4_red_is_named_and_not_accepted():
    assert AR.red_clauses(G1015, out_1015(d=("FAIL", "FAIL", "PASS", "FAIL"))) == ["D1", "D2", "D4"]


def test_rcl1015_an_unreadable_print_or_red_with_nothing_failing_is_unreadable():
    assert AR.red_clauses(G1015, "Traceback (most recent call last):\n  KeyError: 'x'\n") == [AR.UNREADABLE]
    assert AR.red_clauses(G1015, out_1015(d=("PASS", "PASS", "PASS", "PASS"))) == [AR.UNREADABLE]


def test_twin_rcl1015_the_heads_red_reads_accepted_under_its_ruling():
    ok, _why = AR.judge(G1015, {"verdict": "RED", "red_clauses": AR.red_clauses(G1015, out_1015())})
    assert ok
