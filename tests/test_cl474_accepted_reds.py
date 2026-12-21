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
GF85 = "scripts/mc_f85_four_steps.py"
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
    addendum 1542 item 16, each on exactly the clauses its recorded results run read RED; dated 2026-12-03,
    session A4: fifteen, F59's gate LEFT under R-CL516-1, RATIFIED in addendum 1542 item 8, re-registered
    GREEN at 4abfcd5d; dated 2026-12-14, session A13: two more by hand, F149 / CL-1153, the superseded
    R-CL616-7 trackers under R-CL616-7 of addendum 1630, v1 on K5 and v2 on K1, K4 and K5, PROVISIONAL R-CL1153-1;
    dated 2026-12-21, session A14: one more by hand, F85 / CL-797, mc_f85_four_steps under R-CL797-1 of addendum
    1612 on Q-GREEN alone, the Part Q result the ruled recommendation stands on, curing F219's close red;
    dated 2026-12-21, session A4: five more class entries, F118 / CL-1094, R-CL958-1 of addendum 1542 item 16, each on
    exactly the clauses its recorded results run read RED: cl1006, cl910 x2, cl955 and cl973_1)"""
    assert {g: (e.ruling, e.addendum, sorted(e.clauses)) for g, e in AR.ACCEPTED.items()} == {
        G245: ("R-CL245-1", 981, ["I3"]),
        G410: ("R-CL410-1", 952, ["I4b"]),
        GSBE: ("R-CL466-1", 1008, ["A", "B(ii)", "B(iii)"]),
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
        "scripts/mc_r_cl995_1_misshape_excusal.py": ("R-CL958-1", 1542, ["G1"]),          # CL-1151 (F35)
        "scripts/mc_r_cl1082_1_answered_later.py": ("R-CL958-1", 1542, ["P3"]),           # CL-1152 (F35)
        "scripts/mc_r_cl1007_1_cue_and_dispositions.py": ("R-CL958-1", 1542, ["C4"]),     # CL-1451 (F35)
        "scripts/mc_rcl616_7_tracker.py": ("R-CL616-7", 1630, ["K5"]),                    # CL-1153 (F149)
        "scripts/mc_rcl616_7_tracker_v2.py": ("R-CL616-7", 1630, ["K1", "K4", "K5"]),     # CL-1153 (F149)
        GF85: ("R-CL797-1", 1612, ["Q-GREEN"]),                                         # CL-797 (F85)
        # F118 / CL-1094 (session A4, 2026-12-21): five never-GREEN step-4 result gates on settled rows
        "scripts/mc_cl1006_calibration_bytes.py": ("R-CL958-1", 1542, [
            "I2_CS_fail_on_every_rule_move", "I6_revision_moves_figure_by_observed_order"]),
        "scripts/mc_cl910_fresh_step4.py": ("R-CL958-1", 1542, ["J3_c6_label_carries_information"]),
        "scripts/mc_cl910_registration_options.py": ("R-CL958-1", 1542, [
            "I1_5b_kN_closes_the_book", "I7_bonferroni_z_rejects_true_edges"]),
        "scripts/mc_cl955_turnover_basis.py": ("R-CL958-1", 1542, ["C1", "C2"]),
        "scripts/mc_cl973_1_extent.py": ("R-CL958-1", 1542, ["J2"]),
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
# (2026-12-03, F130 / CL-516, session A4: R-CL516-1 RATIFIED, addendum 1542 item 8 - the entry, its reader
# _f59_print and this section's fixtures moved out; the six reader tests were removed with the reader they
# tested, each named in this build's ledger addendum, and the plant and twin below pin the move)
def test_plant_f59_gate_has_left_the_list_on_r_cl516_1_and_a_red_run_now_fails():
    """RED plant (F130 / CL-516, session A4, 2026-12-03): R-CL516-1 RATIFIED in ledger addendum 1542
    item 8 re-registered F59's gate (build 4abfcd5d, GREEN) and ruled that its accepted-reds entry,
    `_f59_print` and these fixtures move with it. The entry was R-CL203-2's (addendum 1058), which said
    every check leaves the list only by CL-516's build. With it gone, a RED F59 run FAILS the close and
    the release gate as any unlisted gate does, and the gate's reader goes with its only caller."""
    assert GF59 not in AR.ACCEPTED
    assert "f59_print" not in AR.READERS and not hasattr(AR, "_f59_print")
    assert AR.red_clauses(GF59, "F59 REGIME-THRESHOLD PROPOSALS — RED\n") is None
    assert AR.judge(GF59, {"verdict": "RED", "red_clauses": ["twin"]}) == (False, "no accepted-RED entry")
    assert GF59 not in HC.ACCEPTED_REDS


def test_twin_f59_gate_is_green_on_its_registration_so_the_entry_excused_nothing():
    """GREEN twin (F130 / CL-516): the gate the entry excused reads GREEN on its committed record,
    with its registration matching the live code, so removing the entry removes no excuse in use."""
    import importlib.util
    import sys
    rec = json.loads((REPO / "artifacts" / "mc_f59_regime_proposals.json").read_text(encoding="utf-8"))
    assert rec["verdict"] == "GREEN" and rec["stale_registration"] == []
    sys.path.insert(0, str(REPO / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location("mc_f59_twin", REPO / "scripts" / GF59.split("/")[-1])
        g = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(g)
    finally:
        sys.path.remove(str(REPO / "scripts"))
    assert g.registration_mismatches(g.REGISTERED, g.live_registration()) == []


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


# ------------------------------------------------------------ F85 / CL-797: mc_f85_four_steps (R-CL797-1, addendum 1612)
# (2026-12-21, session A14: curing F219's close red F219-20261120T140358Z-330, the gate's honest Part Q result)
F85_RECORD = REPO / "artifacts" / "mc_f85_four_steps" / "run_85_2026120300.json"


def out_f85(mutate=None):
    rep = json.loads(F85_RECORD.read_text(encoding="utf-8"))
    if mutate:
        mutate(rep)
    return json.dumps(rep, indent=1, sort_keys=True) + "\n"


def _set(part, key, val, seed=None):
    def m(rep):
        for s, run in rep["runs"].items():
            if seed is None or s == seed:
                run[part]["criteria"][key] = val
    return m


def test_twin_f85_the_recorded_run_reads_red_on_q_green_alone_and_is_accepted_under_r_cl797_1():
    out = out_f85()
    assert AR.red_clauses(GF85, out) == ["Q-GREEN"]
    ok, why = AR.judge(GF85, _res(GF85, out))
    assert ok and "R-CL797-1" in why and "1612" in why


def test_f85_reading_criteria_never_become_clauses():
    def m(rep):
        _set("Q", "Q-C2 (reading)", False)(rep)
        _set("P", "P-C3 (reading)", False)(rep)
    assert AR.red_clauses(GF85, out_f85(m)) == ["Q-GREEN"]


def test_plant_f85_a_part_p_clause_or_another_q_exit_clause_red_fails_naming_it():
    for part, key in (("P", "P-C1"), ("P", "P-C2"), ("P", "P-RED"), ("P", "P-GREEN"),
                      ("Q", "Q-C1"), ("Q", "Q-C3"), ("Q", "Q-RED")):
        out = out_f85(_set(part, key, False, seed="85"))
        assert AR.red_clauses(GF85, out) == sorted(["Q-GREEN", key])
        ok, why = AR.judge(GF85, _res(GF85, out))
        assert not ok and key in why


def test_plant_f85_a_failed_reproduction_is_its_own_clause_and_fails():
    def m(rep):
        rep["reproduces"] = False
    out = out_f85(m)
    assert "reproduction" in AR.red_clauses(GF85, out)
    assert not AR.judge(GF85, _res(GF85, out))[0]


def test_plant_f85_unreadable_prints_are_a_clause_no_entry_accepts():
    def exit0(rep):
        rep["exit"] = 0
    def no_key(rep):
        del rep["runs"]["85"]["Q"]["criteria"]["Q-RED"]
    def no_runs(rep):
        rep["runs"] = {}
    def not_bool(rep):
        rep["runs"]["85"]["P"]["criteria"]["P-C1"] = "true"
    for m in (exit0, no_key, no_runs, not_bool):
        assert AR.red_clauses(GF85, out_f85(m)) == [AR.UNREADABLE], m.__name__
    assert AR.red_clauses(GF85, "Traceback (most recent call last):\n") == [AR.UNREADABLE]
    assert not AR.judge(GF85, _res(GF85, out_f85(exit0)))[0]


def test_twin_f85_a_green_run_reads_no_clause_and_a_timeout_is_never_accepted():
    def green(rep):
        _set("Q", "Q-GREEN", True)(rep)
        rep["exit"] = 0
    assert AR.red_clauses(GF85, out_f85(green)) == []
    assert not AR.judge(GF85, {"verdict": "TIMEOUT"})[0]
