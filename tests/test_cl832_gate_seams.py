"""F74 / CL-832: gates that read RED at the head while their invariant held, each because a seam moved
under it (research/R-CL832-nine-gates.md). One test per repaired seam; each was seen RED on e1000271.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _run(script: str, *args: str, timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(REPO / "scripts" / script), *args], cwd=str(REPO),
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout)


def test_spawn_provenance_run_bare_as_the_close_runs_it_runs_every_plant(tmp_path):
    """The close runs a gate BARE (release_gates.signal_of). Bare used to be the clean run alone,
    which exits 1 by construction ("NO PLANT RAN"), so every close read the gate RED."""
    out = tmp_path / "sp.json"
    r = _run("mc_spawn_provenance.py", "--artifact", str(out))
    rec = json.loads(out.read_text(encoding="utf-8"))
    assert r.returncode == 0, r.stdout[-800:]
    assert rec["verdict"].startswith("GREEN with every plant RED (5 of 5)")


def test_spawn_provenance_one_named_plant_still_runs_that_plant_alone(tmp_path):
    """The twin: a named plant is that plant's run alone, as before (no clean run, no other plant)."""
    out = tmp_path / "sp.json"
    _run("mc_spawn_provenance.py", "--plant-new-field", "--artifact", str(out))
    rec = json.loads(out.read_text(encoding="utf-8"))
    assert sorted(rec["runs"]) == ["new-field"]


def _gate(name: str):
    import importlib
    if str(REPO / "scripts") not in sys.path:
        sys.path.insert(0, str(REPO / "scripts"))
    return importlib.import_module(name)


def test_cl313_reads_the_whole_unanchored_section_however_long_the_live_ledger_makes_it():
    """At e1000271 the section was 4,922 characters and the gate cut it at 3,000, so the planted
    items, printed after the live ledger's own, were never seen (L1 RED)."""
    M = _gate("mc_cl313_ruling_anchor")
    board = ("HEAD\n\nRULED, OWNED BY NO ROW - anchor each:\n"
             + "".join(f"  ADD-{n:<5} UNANCHORED: {'x' * 70}\n" for n in range(60))
             + "  ADD-99104 UNANCHORED: planted\n\nASSIGNED - who:\n  ADD-99106 not this section\n")
    sec = M.unanchored_section(board)
    assert "ADD-99104" in sec and len(sec) > 3000
    assert "ADD-99106" not in sec and M.unanchored_section("no such header") == ""


def test_cl400_live_leg_holds_on_any_table_where_ruled_stores_are_left_out_and_nothing_differs():
    """The live leg pinned 7 left out of 10 files; the table moved to 1 of 11 and the leg read RED."""
    M = _gate("mc_cl400_live_store_head")
    store, fixture = "data/loop_state/bg_data_gate.json", "data/plants/series/ZZZZ.csv"
    assert M.live_as_predicted([store, fixture], [], []) is ((not (REPO / store).exists()))
    assert M.live_as_predicted([fixture], [], [])
    assert not M.live_as_predicted([fixture], [], [fixture])          # something differs
    assert not M.live_as_predicted([fixture], [fixture], [])          # a fixture left out is not ruled


def test_f21_survival_leg_clears_every_done_index_cache_between_worlds():
    """CL-698's path-log cache, keyed on "HEAD", carried one world's log into the next: 18 errors."""
    M = _gate("mc_f21_governance_tooling")
    assert M.leg_survival(20261006, 1, False)["new_errors"] == 0
    assert M.leg_survival(20261006, 1, True)["new_errors"] > 0        # the plant still fires


def test_f65_live_leg_reads_the_sweeps_reader_as_it_now_is():
    """CL-733 made series_for(instruments, run_on) return a dict; the leg read FAILED (TypeError)."""
    M = _gate("mc_f65_occasion_size")
    bars = [{"close": 100.0 * (1.001 ** i) * (1.02 if i % 7 == 0 else 1.0)} for i in range(800)]

    class RR:
        @staticmethod
        def universe():
            return ["BTC-USD"]

        @staticmethod
        def series_for(instruments, run_on):
            assert run_on == "2026-11-18"
            return {"series": {i: bars for i in instruments}, "missing": [], "readings": {}}

    got = M.live_memory("2026-11-18", rr=RR)
    assert got["state"] == "RAN" and set(got["d_gph"]) == {"BTC-USD"}
    assert M.live_memory(None, rr=RR)["state"] == "FAILED"            # no date: named, no clock read


def test_cl730_v2_grades_the_writers_act_and_sees_both_writer_plants(tmp_path):
    """R-CL832-1, RULED (a) by Hussain (ledger addendum 1313): v2 gates W1_act, a hand WRITTEN after which its
    session holds more than one busy hand. v1's W1 counted G3, the ruled CL-667 design, and read RED at every
    close. The shipped writer reads 0; the plant and the red-blind writer mutant (which v1's W1_hand cannot see)
    read > 0, on 60 worlds of the gate's fixed seed."""
    M = _gate("mc_cl730_one_hand")

    def total(arm):
        n = 0
        for i in range(60):
            d = tmp_path / f"{arm}{i}"
            d.mkdir()
            n += M._world(730, i, d, arm == "plant", arm if arm == "red_blind" else "")["w1_act"]
        return n
    assert total("shipped") == 0
    assert total("plant") > 0 and total("red_blind") > 0


def test_cl509_register_row_shape_run_bare_as_the_close_runs_it_runs_every_plant(tmp_path):
    """F74 / CL-509: bare was the clean run alone, which exits 1 by construction ("NO PLANT RAN")."""
    out = tmp_path / "rrs.json"
    r = _run("mc_register_row_shape.py", "--artifact", str(out))
    rec = json.loads(out.read_text(encoding="utf-8"))
    assert r.returncode == 0, r.stdout[-800:]
    assert rec["verdict"].startswith("GREEN with every plant RED (6 of 6)")


def test_cl508_cl199_run_bare_as_the_close_runs_it_is_the_determinism_verdict(monkeypatch):
    """F74 / CL-508: bare printed usage and exited 2 (NEEDS_ARGS at every close). Bare is now --determinism."""
    M = _gate("mc_cl199_forward_stopout")
    monkeypatch.setattr(M, "determinism", lambda: True)
    assert M.main([]) == 0
    monkeypatch.setattr(M, "determinism", lambda: False)
    assert M.main([]) == 1


def test_cl508_cl199_criterion_hash_reads_crlf_as_lf(tmp_path, monkeypatch):
    """F74 / CL-508: a worktree's autocrlf checkout refused the unchanged criterion ("changed after registration")."""
    M = _gate("mc_cl199_forward_stopout")
    lf = (REPO / "artifacts" / "cl199_forward_stopout_2026-10-09" / "criterion.md").read_bytes().replace(b"\r\n", b"\n")
    p = tmp_path / "criterion.md"
    p.write_bytes(lf.replace(b"\n", b"\r\n"))
    monkeypatch.setattr(M, "CRITERION", p)
    assert M.check_criterion() == M.CRITERION_SHA1
    p.write_bytes(lf + b"x")
    import pytest
    with pytest.raises(SystemExit):
        M.check_criterion()


def _ruled_events(root):
    from adaptive_apex.governance import assignments as A
    return [e for e in A._rows(A.ledger_path(root)) if e.get("event") == "ruled"]


def test_cl510_a_second_session_on_a_held_cluster_is_a_ruling_refusal_and_writes_nothing(tmp_path):
    """F74 / CL-510: assign wrote its `ruled` event BEFORE the owner check, so a second session's assign was
    refused by the assignments layer's duplicate check (AssignmentRefused, which tools/record_ruling.py does not
    catch) and the RulingRefused the ruling layer promises never came. Now the owner is checked first."""
    import pytest
    from adaptive_apex.governance import ruling_record as RR
    root = tmp_path / "assign"
    RR.assign("CL-9001", addendum=901, by="t", on="2026-11-18", session="s-one", root=root, cluster="F9-X")
    before = _ruled_events(root)
    with pytest.raises(RR.RulingRefused, match="OPEN to s-one"):
        RR.assign("CL-9001", addendum=901, by="t", on="2026-11-18", session="s-two", root=root, cluster="F9-X")
    assert _ruled_events(root) == before                      # nothing written


def test_cl510_an_assignments_refusal_reaches_the_caller_as_a_ruling_refusal(tmp_path):
    """The twin: the same session recording the same ruling twice is refused by the assignments layer; the caller
    (tools/record_ruling.py catches RulingRefused only) receives a RulingRefused that names it."""
    import pytest
    from adaptive_apex.governance import ruling_record as RR
    root = tmp_path / "assign"
    RR.assign("CL-9002", addendum=902, by="t", on="2026-11-18", session=None, root=root, cluster="F9-Y")
    with pytest.raises(RR.RulingRefused, match="already recorded"):
        RR.assign("CL-9002", addendum=902, by="t", on="2026-11-18", session=None, root=root, cluster="F9-Y")
