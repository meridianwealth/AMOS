"""Build order line 10 — item 14 stages 3-5 (2026-09-18).

Pins, built to REFUTE:
  * path literals: `/`-chains and os.path.join resolve a DUPLICATE
    basename to its directory; a bare duplicate with no chain is reported
    ambiguous, never guessed;
  * ownership is the directory convention; a store under no loop's
    directory is shared; reads by reporting/health modules are observer
    reads and never count as learning;
  * eligibility: the run-length rule files only when a quiet run is
    beyond chance on the store's OWN fill share; below MIN_INTERVALS it
    says nothing; an event-gated store's silence never files;
  * the grader on a planted two-loop world across four nights: first
    night SKIPPED (nothing to compare), a loop that did not run SKIPPED
    (nothing could have come in), a filling loop GREEN, a stalled
    expected-to-fill store AMBER, a provenance-carrying store consumed
    GREEN on stage 4 and frozen AMBER, cross-reads GREEN / AMBER / RED;
  * a same-day rerun compares to the previous DAY's snapshot;
  * a planted root with no entry script says so and grades nothing; one
    missing entry among present ones raises;
  * live smoke: three loops derive, the creation loop owns its prediction
    record, every loop reads learning stores of both others;
  * the nightly prints the item-14 line; the MC grades both rules and the
    grader calls the run rule.
"""

from __future__ import annotations

import json
import os
import pathlib

import pytest

from adaptive_apex.health import loop_stages as ls

REPO = pathlib.Path(__file__).resolve().parents[1]


# ------------------------------------------------------------ derivation

def test_path_literals_resolve_chains_joins_and_bare_names(tmp_path):
    p = tmp_path / "m.py"
    p.write_text(
        'import os\n'
        'REPO = None\n'
        'A = REPO / "data" / "tester" / "telemetry.jsonl"\n'
        'B = os.path.join("data", "forward", "lessons.jsonl")\n'
        'C = "bg_progress.jsonl"\n'
        'D = "data/prospecting/frontier.json"\n', encoding="utf-8")
    chains, bare = ls.path_literals(str(p))
    assert "data/tester/telemetry.jsonl" in chains
    assert "data/forward/lessons.jsonl" in chains
    assert "data/prospecting/frontier.json" in chains
    assert bare == {"bg_progress.jsonl"}


def test_duplicate_basenames_resolve_by_directory_or_are_reported_ambiguous(tmp_path):
    stores = {"telemetry.jsonl": ["data/forward/telemetry.jsonl", "data/tester/telemetry.jsonl"],
              "only.jsonl": ["data/x/only.jsonl"]}
    f1 = tmp_path / "chain.py"
    f1.write_text('P = R / "data" / "tester" / "telemetry.jsonl"\n', encoding="utf-8")
    f2 = tmp_path / "bare.py"
    f2.write_text('N = "telemetry.jsonl"\nM = "only.jsonl"\n', encoding="utf-8")
    named, ambiguous = ls.stores_named_by([str(f1), str(f2)], str(tmp_path), stores)
    assert set(named) == {"data/tester/telemetry.jsonl", "data/x/only.jsonl"}
    assert "data/forward/telemetry.jsonl" not in named
    assert len(ambiguous) == 1 and "bare.py" in ambiguous[0]


def test_ownership_is_the_directory_convention():
    assert ls.owner_of("data/loop_state/bg_progress.jsonl") == "creation"
    assert ls.owner_of("data/trials/kc4_pool.jsonl") == "creation"
    assert ls.owner_of("data/forward/lessons.jsonl") == "tester"
    assert ls.owner_of("data/prospecting/frontier.json") == "fabric"
    assert ls.owner_of("data/health/lineage.jsonl") is None


def test_provenance_convention_reads_basis_family_keys():
    assert ls.carries_provenance({"basis": "x"})
    assert ls.carries_provenance({"fitted_from": {"progress_rows": 1}})
    assert ls.carries_provenance({"kind": "plan", "budget_basis": "measured"})
    assert ls.carries_provenance({"arms": {"index_basis": "..."}})
    assert not ls.carries_provenance({"cell": "x", "outcome": "y"})
    assert not ls.carries_provenance(None)


# ------------------------------------------------------------ eligibility

def test_expected_to_fill_and_the_run_rule():
    assert ls.expected_to_fill([True]) is None                  # below MIN_INTERVALS
    assert ls.expected_to_fill([True, False, True]) is True
    assert ls.expected_to_fill([False, False, True]) is False
    assert ls.quiet_run_files([True] * 10, 0) is None
    # ten-of-ten: smoothed p = 11/12; one quiet night (0.083) does not
    # file, two (0.007) do — certainty is never reached from a sample
    assert ls.quiet_run_files([True] * 10, 1) is False
    assert ls.quiet_run_files([True] * 10, 2) is True
    assert ls.quiet_run_files([True, True], 2) is False           # 0.25^2 = 0.0625
    assert ls.quiet_run_files([True, True], 3) is True            # 0.25^3 = 0.0156
    # p = 0.5: one quiet night (0.5) does not file, five (0.031) do
    h = [True, False] * 5
    assert ls.quiet_run_files(h, 1) is False
    assert ls.quiet_run_files(h, 5) is True
    # an event-gated store (smoothed p = 1/6) needs a 17-night quiet run
    h = [True] + [False] * 9
    assert ls.quiet_run_files(h, 10) is False
    assert ls.quiet_run_files(h, 17) is True
    assert ls.quiet_run_files([False] * 5, 5) is False           # (6/7)^5 = 0.46


# ----------------------------------------------------------- planted world

def _world(tmp_path, monkeypatch):
    """Two loops. alpha's script names its own two stores (a provenance
    store and a plain one) and beta's ledger; beta names only its own."""
    (tmp_path / "scripts").mkdir()
    (tmp_path / "data" / "alpha").mkdir(parents=True)
    (tmp_path / "data" / "beta").mkdir(parents=True)
    (tmp_path / "adaptive_apex" / "reporting").mkdir(parents=True)
    (tmp_path / "scripts" / "loop_alpha.py").write_text(
        'R = None\n'
        'P = R / "data" / "alpha" / "progress.jsonl"\n'
        'S = R / "data" / "alpha" / "plan.jsonl"\n'
        'T = R / "data" / "alpha" / "passes.jsonl"\n'
        'B = R / "data" / "beta" / "ledger.jsonl"\n', encoding="utf-8")
    (tmp_path / "scripts" / "loop_beta.py").write_text(
        'R = None\n'
        'P = R / "data" / "beta" / "progress.jsonl"\n'
        'L = R / "data" / "beta" / "ledger.jsonl"\n', encoding="utf-8")
    for rel in ("data/alpha/progress.jsonl", "data/alpha/plan.jsonl",
                "data/alpha/passes.jsonl", "data/beta/progress.jsonl",
                "data/beta/ledger.jsonl"):
        (tmp_path / rel).write_text("", encoding="utf-8")
    monkeypatch.setattr(ls, "LOOPS", {
        "alpha": {"entries": ("scripts/loop_alpha.py",), "owns": ("data/alpha",),
                  "progress": "data/alpha/progress.jsonl", "component": (32, "A")},
        "beta": {"entries": ("scripts/loop_beta.py",), "owns": ("data/beta",),
                 "progress": "data/beta/progress.jsonl", "component": (38, "B")},
    })
    return tmp_path


def _append(root, rel, row):
    with open(root / rel, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")


def _night(root, run_on):
    rs, meta = ls.grade(str(root), run_on,
                        snapshot_path=str(root / "snap.jsonl"),
                        report_path=str(root / "rep.json"))
    return {r.question_id: r for r in rs}, meta


def test_grader_on_a_planted_world_across_nights(tmp_path, monkeypatch):
    root = _world(tmp_path, monkeypatch)
    # night 1: first snapshot — nothing to compare
    n1, m1 = _night(root, "2026-09-10")
    assert n1["H32.alpha.stage3_filling"].outcome == "SKIPPED"
    assert n1["H32.alpha.stage4_self"].outcome == "SKIPPED"
    assert n1["H32.alpha.stage5_cross"].outcome == "SKIPPED"   # beta's ledger empty
    assert n1["H32.beta.stage5_cross"].outcome == "RED"        # beta reads nothing of alpha
    assert m1["previous"] is None
    # nights 2..7: alpha runs and fills plan (with a basis) every night;
    # passes never; beta never runs but its ledger gains a row once
    for day in ("2026-09-11", "2026-09-12", "2026-09-13",
                "2026-09-14", "2026-09-15", "2026-09-16"):
        _append(root, "data/alpha/progress.jsonl", {"cell": day})
        _append(root, "data/alpha/plan.jsonl", {"kind": "plan", "budget_basis": "measured"})
        if day == "2026-09-11":
            _append(root, "data/beta/ledger.jsonl", {"x": 1})
        n, m = _night(root, day)
        assert n["H32.alpha.stage3_filling"].outcome == "GREEN", n["H32.alpha.stage3_filling"].detail
        assert n["H32.alpha.stage4_self"].outcome == "GREEN"
        assert n["H32.alpha.stage5_cross"].outcome == "GREEN"     # beta's ledger has rows now
        assert n["H32.beta.stage3_filling"].outcome == "SKIPPED"  # beta did not run
        assert "did not run" in n["H32.beta.stage3_filling"].detail
    # night 8: alpha runs but plan is quiet — six-of-six filled reads a
    # smoothed 7/8, so ONE quiet night (0.125) is within chance: GREEN,
    # the quiet run recorded; stage 4 is frozen in practice at once
    _append(root, "data/alpha/progress.jsonl", {"cell": "2026-09-17"})
    n5, m5 = _night(root, "2026-09-17")
    assert n5["H32.alpha.stage3_filling"].outcome == "GREEN"
    assert n5["H32.alpha.stage4_self"].outcome == "AMBER"                 # frozen in practice
    st = m5["loops"]["alpha"]["stores"]
    assert st["data/alpha/plan.jsonl"]["quiet_run"] == 1 and st["data/alpha/plan.jsonl"]["files"] is False
    assert st["data/alpha/passes.jsonl"]["expected_to_fill"] is False
    # night 9: a second quiet night — history six-of-seven, p = 7/9,
    # (2/9)^2 = 0.049 — is beyond chance: AMBER
    _append(root, "data/alpha/progress.jsonl", {"cell": "2026-09-18"})
    n6a, m6a = _night(root, "2026-09-18")
    assert n6a["H32.alpha.stage3_filling"].outcome == "AMBER", n6a["H32.alpha.stage3_filling"].detail
    assert "plan.jsonl" in n6a["H32.alpha.stage3_filling"].detail
    assert "passes.jsonl" not in n6a["H32.alpha.stage3_filling"].detail   # event-gated: silent, correct
    assert m6a["loops"]["alpha"]["stores"]["data/alpha/plan.jsonl"]["quiet_run"] == 2
    # a same-day rerun compares to the previous DAY, not to itself, and
    # writes no second snapshot for the day
    n5b, m5b = _night(root, "2026-09-18")
    assert m5b["previous"] == "2026-09-17"
    assert n5b["H32.alpha.stage3_filling"].outcome == "AMBER"
    assert m5b["snapshot_written"] is False and m6a["snapshot_written"] is True
    assert sum(1 for s in ls._jsonl(str(root / "snap.jsonl")) if s["run_on"] == "2026-09-18") == 1
    # beta finally runs: cross RED stands (it names nothing of alpha)
    _append(root, "data/beta/progress.jsonl", {"t": 1})
    _append(root, "data/beta/ledger.jsonl", {"x": 2})
    n6, _ = _night(root, "2026-09-19")
    assert n6["H32.beta.stage3_filling"].outcome == "GREEN"
    assert n6["H32.beta.stage4_self"].outcome == "AMBER"        # no provenance-carrying store
    assert n6["H32.beta.stage5_cross"].outcome == "RED"


def test_observer_reads_do_not_count_as_learning(tmp_path, monkeypatch):
    root = _world(tmp_path, monkeypatch)
    # beta's closure gains a reporting module that reads alpha's plan
    (root / "adaptive_apex" / "__init__.py").write_text("", encoding="utf-8")
    (root / "adaptive_apex" / "reporting" / "__init__.py").write_text("", encoding="utf-8")
    (root / "adaptive_apex" / "reporting" / "page.py").write_text(
        'R = None\nX = R / "data" / "alpha" / "plan.jsonl"\n', encoding="utf-8")
    (root / "scripts" / "loop_beta.py").write_text(
        'from adaptive_apex.reporting import page\n'
        'R = None\n'
        'P = R / "data" / "beta" / "progress.jsonl"\n'
        'L = R / "data" / "beta" / "ledger.jsonl"\n', encoding="utf-8")
    d = ls.derive(str(root))
    assert d["beta"]["reads_learning"] == {}
    assert "data/alpha/plan.jsonl" in d["beta"]["reads_observer"]["alpha"]


def test_a_root_without_entries_says_so_and_one_missing_entry_raises(tmp_path, monkeypatch):
    rs, meta = ls.grade(str(tmp_path), "2026-09-18",
                        snapshot_path=str(tmp_path / "s.jsonl"))
    assert rs == [] and "nothing derived" in meta["line"]
    root = _world(tmp_path, monkeypatch)
    (root / "scripts" / "loop_beta.py").unlink()
    with pytest.raises(RuntimeError):
        ls.grade(str(root), "2026-09-18", snapshot_path=str(root / "s.jsonl"))


def test_a_loop_naming_no_store_is_a_derivation_defect(tmp_path, monkeypatch):
    root = _world(tmp_path, monkeypatch)
    (root / "scripts" / "loop_beta.py").write_text("x = 1\n", encoding="utf-8")
    with pytest.raises(RuntimeError):
        ls.derive(str(root))


# ------------------------------------------------------------------- live

def test_live_the_three_loops_derive_and_read_each_other():
    d = ls.derive(str(REPO))
    assert set(d) == {"creation", "tester", "fabric"}
    assert "data/loop_state/bg_predictions.jsonl" in d["creation"]["own"]
    assert "data/loop_state/bg_progress.jsonl" in d["creation"]["own"]
    for loop, v in d.items():
        others = {o for o in d if o != loop}
        assert set(v["reads_learning"]) == others, (loop, v["reads_learning"].keys())
        assert v["ambiguous"] == []
    # the tester's page reads are observer reads, listed apart
    assert "data/loop_state/bg_progress.jsonl" in d["tester"]["reads_observer"]["creation"]


def test_the_nightly_prints_the_item14_line_and_the_mc_grades_both_rules():
    src = (REPO / "adaptive_apex" / "health" / "full_assurance.py").read_text(encoding="utf-8")
    assert "LOOP LEARNING STAGES (item 14 S3-S5)" in src
    assert src.index("_loop_stages") < src.index("_mechanical_findings")
    assert "snapshot_path=os.path.join(health_root, _LS_SNAP)" in src   # never the repo root
    assert "SILENT lenses filed" in src
    mc = (REPO / "scripts" / "mc_loop_stages.py").read_text(encoding="utf-8")
    assert "quiet_run_files" in mc and "expected_to_fill" in mc
    grader = (REPO / "adaptive_apex" / "health" / "loop_stages.py").read_text(encoding="utf-8")
    assert "files = quiet_run_files(hist, quiet)" in grader
