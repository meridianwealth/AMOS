"""F249 / CL-922, CL-923, CL-938: the ask-readiness reader reads the step headings builders actually
write, a rename has a cure at any time, and the reading reaches the builder at the first commit.

Each RED plant is the shape a fault row measured: R-F85's "CL-741, step 1 of the four steps" (CL-922),
R-CL910's "Sources for ... result" read as results at 871ab5ee (CL-923), R-CL803-2's "# STEP 2 —" at
level 1 skipped without a word (CL-938). Each GREEN twin is the same path where the old reading was
right. Research note: research/R-CL922-ask-readiness-cure.md.
"""
from __future__ import annotations

from adaptive_apex.governance import ask_readiness as AR

GATE = "scripts/mc_demo.py"
PSHA, RSHA, GSHA = "5000000a", "7000000a", "6000000a"
QUOTE = '| A | Claesen 2021 (full text) | *"Vague preregistration plans allow for too much wiggle room"* |\n'


def _judge(steps, gate_at=GSHA):
    """steps: (sha, text to append) or (sha, callable(text) -> new text), in commit order."""
    commits, text = [], "# R-DEMO — a demo note\n"
    for sha, add in steps:
        text = add(text) if callable(add) else text + add
        commits.append(AR.Commit(sha=sha, message=f"commit {sha}", text=text))
    order = sorted({s for s, _ in steps} | {gate_at}, key=lambda s: int(s[:1], 16))
    pos = {s: i for i, s in enumerate(order)}
    gates = lambda p: AR.GateCommit(p, ((gate_at, (GATE,)),) if p == GATE else ())   # noqa: E731
    return AR.judge("research/R-DEMO.md", commits, gates, lambda a, b: pos[a] < pos[b])


P = f"## Step 4 — PRE-REGISTRATION\nGate: `{GATE}`.\n"
R = f"## Step 4 — RESULTS (pre-registration {PSHA}; gate `{GATE}`)\nGREEN.\n"


def _steps(h1, h2, h3):
    return [("1000000a", f"{h1}\nO1 breaks at X.\n"), ("2000000a", f"{h2}\n{QUOTE}"),
            ("3000000a", f"{h3}\nThe recommendation is O2.\n"), (PSHA, P), (RSHA, R)]


# ------------------------------------------------------------------ CL-922: an id before the step
def test_plant_row_id_before_step_is_read():
    """RED on the shipped reader: R-F85's headings name the step after the row id."""
    v = _judge(_steps("## 7. CL-741, step 1 of the four steps", "## 11. CL-741, step 2 of the four steps",
                      "## 13. CL-741, step 3, second part — the recommendation"))
    assert v.ready, v.findings


def test_twin_step_named_in_passing_is_not_a_step():
    assert AR.classify("What the full texts change against step 1", 2) is None
    assert AR.classify("5. CL-741 and what step 1 leaves", 2) is None
    assert AR.classify("1. Step 1 — break each option", 2) == AR.S1


# ------------------------------------------------------------------ CL-922: the rename cure
def _unreadable_then(rename):
    base = _steps("## Breaks, each option alone", "## Sources at each break", "## The refined set")
    return base + [("8000000a", rename)]


def _rename(text):
    return (text.replace("## Breaks, each option alone", "## Step 1 — breaks, each option alone")
                .replace("## Sources at each break", "## Step 2 — sources at each break")
                .replace("## The refined set", "## Step 3 — the refined set"))


def test_plant_heading_only_rename_after_results_cures():
    """RED on the shipped reader: the renamed headings were dated at the rename, after the results."""
    before = _judge(_unreadable_then(lambda t: t + "\nA dated note.\n")[:5])
    assert not before.ready and any("UNREADABLE" in f for f in before.findings)
    v = _judge(_unreadable_then(_rename))
    assert v.ready, v.findings
    assert "8000000a keeps" in v.facts["renamed"]        # the re-dating is shown, never silent


def test_twin_rename_with_body_change_is_not_inherited():
    """A rename that also rewrites the words under it is new words: they land at the rename."""
    def rewrite(t):
        return _rename(t).replace("O1 breaks at X.", "O1 breaks at X, and O3 at Z.")
    v = _judge(_unreadable_then(rewrite))
    assert not v.ready
    assert any("step 1" in f.lower() and "landed after" in f for f in v.findings), v.findings


def test_twin_rename_never_dates_a_step_before_its_words():
    """A section written AFTER the pre-registration, renamed to Step 1, keeps its own late landing."""
    steps = _steps("## Step 1 — breaks", "## Step 2 — sources", "## Step 3 — the refined set")
    steps.insert(4, ("6100000a", "## A late break\nO4 breaks at W.\n"))
    steps.append(("8000000a", lambda t: t.replace("## A late break", "## Step 1 — a late break")))
    v = _judge(steps, gate_at="6000000a")
    assert any(f.startswith("O4: step 1 landed between") for f in v.findings), v.findings


def test_twin_moved_heading_keeps_its_landing():
    """A heading moved unchanged is the same heading (as before): no re-dating, no finding."""
    steps = _steps("## Step 1 — breaks", "## Step 2 — sources", "## Step 3 — the refined set")
    steps.append(("8000000a", lambda t: t.replace("## Step 3 — the refined set\nThe recommendation is O2.\n", "")
                  + "## Step 3 — the refined set\nThe recommendation is O2.\n"))
    v = _judge(steps)
    assert v.ready, v.findings
    assert "renamed" not in v.facts


def test_o1_names_the_cure_that_works():
    v = _judge(_steps("## CL-1 breaks. STEP 1: each option", "## Step 2 — sources", "## Step 3 — refined"))
    f = next(f for f in v.findings if f.startswith("O1: no 'Step 1'"))
    assert "changes headings only" in f and "STEP 1: each option" in f


# ------------------------------------------------------------------ CL-923: results on the word alone
def test_plant_sources_heading_holding_result_is_not_results():
    """RED on the shipped reader: R-CL910 at 871ab5ee classed a sources heading as the results."""
    assert AR.classify("8. Sources for R-CL99-1 (the effect size, and what an underpowered result may do)", 2) is None
    assert AR.classify("Simulation (pre-registered)", 2) is None
    assert AR.classify("R-CL888 — results of the gate", 1) is None      # a title


def test_twin_results_word_outside_parentheses_is_read_as_shipped():
    """The reading the shipped reader made of every heading the corpus replay found it right on."""
    assert AR.classify("10. Simulation results (run after section 6 was committed)", 2) == AR.RESULTS
    assert AR.classify("The replay, as pre-registered (measured)", 2) == AR.PREREG
    assert AR.classify("What the results show", 2) == AR.RESULTS


def test_twin_results_heading_is_still_results():
    assert AR.classify("17. Results, as registered", 2) == AR.RESULTS
    assert AR.classify("Results against the pre-registration at 7dc858f4", 2) == AR.RESULTS
    assert AR.classify("Pre-registration (fixed before any code)", 2) == AR.PREREG
    assert AR.classify("15. CL-741, step 4 — the RESULT", 2) == AR.RESULTS
    assert AR.classify("Results", 3) is None                  # a measurement inside a step, as before


# ------------------------------------------------------------------ CL-923 / CL-938: level 1
def test_plant_level_one_step_headings_are_read():
    """RED on the shipped reader: '# STEP 2 —' was skipped without a word."""
    v = _judge([("1000000a", "# STEP 1 — breaks\nO1 breaks.\n"), ("2000000a", f"# STEP 2 — sources\n{QUOTE}"),
                ("3000000a", "# STEP 3 — refine\nThe recommendation is O2.\n"),
                (PSHA, f"# STEP 4 — PRE-REGISTRATION\nGate: `{GATE}`.\n"),
                (RSHA, f"# STEP 4 — RESULTS (pre-registration {PSHA}; `{GATE}`)\nGREEN.\n")])
    assert v.ready, v.findings


def test_twin_title_and_code_are_not_steps():
    assert AR.classify("R-CL888 — results of the gate", 1) is None
    text = "# R-X\n```python\n# Step 1: compute\nx = 1\n```\n## Step 2 — sources\n"
    assert AR.headings(text) == [(1, "R-X"), (2, "Step 2 — sources")]
    assert AR.section("## Step 2 — a\n```\n# not a heading\n```\nbody\n## next\n", "Step 2 — a") \
        == "```\n# not a heading\n```\nbody"


# ------------------------------------------------------------------ CL-938: the cause named
def test_plant_no_step_read_is_not_reported_as_step_4_not_reached():
    """RED on the shipped reader: one message covered 'nothing read' and 'not finished'."""
    v = _judge([("1000000a", "## Breaks. STEP 1: each option\nO1.\n")])
    f = v.findings[0]
    assert f.startswith("UNREADABLE: no heading opens any step"), f
    assert "STEP 1: each option" in f


def test_twin_in_progress_note_says_what_is_read():
    v = _judge([("1000000a", "## Step 1 — breaks\nO1.\n"), ("2000000a", f"## Step 2 — sources\n{QUOTE}")])
    f = v.findings[0]
    assert not v.ready and f.startswith("IN PROGRESS: read so far step 1 at 1000000a, step 2 at 2000000a")
    assert "NOT READ: step 3" in f


# ------------------------------------------------------------------ CL-923: the reading at step 1
def test_plant_reading_at_first_commit_names_the_unread_heading():
    lines = AR.reading("# R-X — the question. STEP 1: each option broken alone\n## Measured\n")
    assert any(ln.startswith("NOT READ as step 1") for ln in lines), lines


def test_twin_reading_quiet_without_steps_and_plain_when_read():
    assert AR.reading("# R-X\n## Route\n## What step 1 leaves\n") == []
    assert AR.reading("# R-X\n## 1. Step 1 — breaks\n") == ["step 1: read ('1. Step 1 — breaks')"]


def test_the_route_prints_the_reading_at_landing():
    """CL-923: the commit route prints the reading for a research note whose headings this commit
    changes (print-only: it adds no refusal)."""
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "tools" / "safe_commit.py").read_text(encoding="utf-8")
    at = src.index("lines = AR.reading(text)")
    block = src[src.rindex("F249 / CL-923", 0, at):src.index("print(f\"    {ln}\")", at)]
    assert "AR.headings(text) != AR.headings(heads.get(path)" in block
    assert 'any(ln.startswith("NOT READ") for ln in lines)' in block     # quiet when every step is read
    assert "p.reasons" not in block
