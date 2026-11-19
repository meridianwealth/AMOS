"""F197 / CL-769: a ruling ask's research is read for the four steps, in order, from its own commits.

Each RED plant is the shape of a send-back the fault row records (CL-758 broke its options after
the run, CL-697 landed steps together, CL-743's results did not cite the pre-registration, R-CL79-1's
gate landed with its results, CL-762's pre-registration carried its code). The GREEN twin is the
same path run in order. Research note: research/R-CL769-ask-readiness.md.
"""
from __future__ import annotations

import pytest

from adaptive_apex.governance import ask_readiness as AR

S1 = "## Step 1 — break every option alone\nO1 breaks at X; O2 breaks at Y.\n"
S2 = ('## Step 2 — sources, graded\n| A | Claesen 2021 (full text) | *"Vague preregistration plans allow '
      'for too much wiggle room"* |\n')
S3 = "## Step 3 — refine\nThe recommendation is O2, because O1 breaks at X.\n"
P = "## Step 4 — PRE-REGISTRATION\nGate: `scripts/mc_demo.py`. Seeds 1, 2.\n"
GATE = "scripts/mc_demo.py"


def _r(cites: str) -> str:
    return f"## Step 4 — RESULTS (pre-registration {cites}; gate `scripts/mc_demo.py`)\nGREEN.\n"


def _world(steps, gate_at, gate_changed=(GATE,)):
    """steps: list of (sha, text-to-append); the gate is committed at `gate_at` (a sha in order)."""
    commits, text, order = [], "# R-DEMO\n", []
    for sha, add in steps:
        text += add
        order.append(sha)
        commits.append(AR.Commit(sha=sha, message=f"commit {sha}", text=text))
    if gate_at not in order:
        order.append(gate_at)
    order.sort(key=lambda s: int(s[:1], 16))       # shas are written in commit order: 1..., 2..., ...
    pos = {s: i for i, s in enumerate(order)}

    def gates(path):
        return AR.GateCommit(path=path, commits=((gate_at, tuple(gate_changed)),) if path == GATE else ())

    return commits, gates, (lambda a, b: a in pos and b in pos and pos[a] < pos[b])


def _judge(steps, gate_at, **kw):
    commits, gates, before = _world(steps, gate_at, **kw)
    return AR.judge("research/R-DEMO.md", commits, gates, before)


PSHA = "5000000a"


def _healthy():
    return [("1000000a", S1), ("2000000a", S2), ("3000000a", S3), (PSHA, P), ("7000000a", _r(PSHA))]


def test_green_twin_in_order_is_ready():
    v = _judge(_healthy(), gate_at="6000000a")
    assert v.ready, v.findings
    assert v.facts["prereg"] == PSHA[:8] and v.facts["gates"] == GATE


def test_red_break_after_the_run_cl758():
    steps = _healthy() + [("8000000a", "## Step 1 — each pooled option broken alone\nlate.\n"),
                          ("9000000a", _r(PSHA).replace("RESULTS", "RESULTS again"))]
    v = _judge(steps, gate_at="6000000a")
    assert not v.ready
    assert any(f.startswith("O4:") for f in v.findings), v.findings


def test_red_steps_in_one_commit_cl697():
    steps = [("1000000a", S1 + S2 + S3), (PSHA, P), ("7000000a", _r(PSHA))]
    v = _judge(steps, gate_at="6000000a")
    assert any(f.startswith("O3:") and "share one commit" in f for f in v.findings), v.findings


def test_red_results_do_not_cite_the_prereg_cl743():
    steps = _healthy()[:-1] + [("7000000a", _r("(see above)"))]
    v = _judge(steps, gate_at="6000000a")
    assert any(f.startswith("C1:") for f in v.findings), v.findings


def test_red_gate_in_the_prereg_commit_cl762():
    v = _judge(_healthy(), gate_at=PSHA, gate_changed=(GATE, "research/R-DEMO.md"))
    assert any(f.startswith("G1:") and "not committed after" in f for f in v.findings), v.findings


def test_red_gate_landed_with_results_r_cl79_1():
    v = _judge(_healthy(), gate_at="7000000a", gate_changed=(GATE, "research/R-DEMO.md", "artifacts/x.json"))
    assert any(f.startswith("G1:") and "landed in the results commit" in f for f in v.findings), v.findings


def test_red_gate_not_alone():
    v = _judge(_healthy(), gate_at="6000000a", gate_changed=(GATE, "artifacts/run.json"))
    assert any("committed alone" in f for f in v.findings), v.findings


def test_red_abstract_only_source_unmarked_and_green_when_marked_not_used():
    bad = S2 + "| A | Nosek 2018 (ABSTRACT ONLY) | *\"define the analysis plan before observing\"* |\n"
    steps = [("1000000a", S1), ("2000000a", bad), ("3000000a", S3), (PSHA, P), ("7000000a", _r(PSHA))]
    assert any(f.startswith("Q1:") for f in _judge(steps, gate_at="6000000a").findings)
    ok = bad.replace("(ABSTRACT ONLY)", "(ABSTRACT ONLY, NOT USED)")
    steps[1] = ("2000000a", ok)
    assert _judge(steps, gate_at="6000000a").ready


def test_red_step3_states_no_recommendation():
    steps = _healthy()
    steps[2] = ("3000000a", "## Step 3 — refine\nO2 is refined to O2'.\n")
    assert any(f.startswith("Q2:") for f in _judge(steps, gate_at="6000000a").findings)


def test_red_late_option_broken_after_the_recommendation():
    steps = _healthy()[:3] + [("4000000a", "## Step 1 for O3, the option step 3 added\nbreaks.\n"),
                             (PSHA, P), ("7000000a", _r(PSHA))]
    v = _judge(steps, gate_at="6000000a")
    assert any(f.startswith("O2:") for f in v.findings), v.findings


def test_red_unreadable_steps_fail_closed():
    steps = [("1000000a", "## Break-test\nx\n"), ("2000000a", "## Sources\nx\n"), ("3000000a", "## Refine\nx\n"),
             (PSHA, P), ("7000000a", _r(PSHA))]
    v = _judge(steps, gate_at="6000000a")
    assert not v.ready and any("UNREADABLE" in f for f in v.findings)


@pytest.mark.parametrize("heading,level,cls", [
    ("Step 1 — break every option", 2, AR.S1),
    ("13. STEP 1, run late: a break test", 2, AR.S1),
    ("What the full texts change against step 1", 3, None),
    ("Step 4 — RESULTS (against the pre-registration at 7dc858f4)", 2, AR.RESULTS),
    ("Step 4a — FRESH pre-registration", 2, AR.PREREG),
    ("Results (measured 2026-11-18)", 3, None),
])
def test_headings_are_classed_by_their_leading_words(heading, level, cls):
    assert AR.classify(heading, level) == cls


def test_cited_notes_reads_report_sections():
    assert AR.cited_notes("R-X-1 per research/R-X.md; again research/R-X.md", "research/R-Y-z.md") == [
        "research/R-X.md", "research/R-Y-z.md"]


def test_report_prints_readiness_and_refuses_nothing(monkeypatch, capsys):
    import importlib
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    T = importlib.import_module("assignments")
    monkeypatch.setattr(AR, "check", lambda root, n, rev="HEAD": AR.Verdict(note=n, ready=False, findings=["C1: x"]))
    bad = T._ask_readiness({"rulings": "R-Z-1, research/R-Z.md", "provisionals": "none"})
    out = capsys.readouterr().out
    assert bad == 1 and "NOT READY  research/R-Z.md" in out and "C1: x" in out
    assert T._ask_readiness({"rulings": "none", "provisionals": "none"}) == 0
