"""F249 / CL-1060: G1 tells the gate UNDER TEST, pinned by blob in the pre-registration, from the test's own gate.

The fault (measured 2026-12-03 by A7 under F118 / CL-1021): research/R-CL1021-1-f12-s1-four-steps.md
pre-registered (ee11e772) a break-test of an EXISTING gate, `scripts/mc_f12_station.py`, pinned at blob
16ec6346, run by a wrapper `scripts/mc_r_cl1021_1_s1_break.py` committed ALONE (f745cede) after the
pre-registration and before the results (7ca39deb). G1 read every gate the pre-registration and the results
both name as a gate of the test, so it reported the wrapped gate "as run (6fcc8534) was not committed after
the pre-registration" and "the gate is committed alone", and the note had no cure short of not naming the
gate it tests.

RED plant: a wrapper committed alone, around a gate the pre-registration pins by blob and whose blob as run
is that blob: READY. GREEN twin: the same world with the gate named but NOT pinned: it stays NOT READY on
both G1 findings. Research note: research/R-CL1060-g1-wrapper-gate.md.
"""
from __future__ import annotations

from adaptive_apex.governance import ask_readiness as AR
from tests.test_cl769_ask_readiness import PSHA, S1, S2, S3

WRAP = "scripts/mc_wrap.py"
UNDER = "scripts/mc_under.py"
BLOB = "16ec6346f2b85645970f3ad6acd7f2cbd3005774"
OTHER_BLOB = "9a1b2c3d4e5f60718293a4b5c6d7e8f901234567"
UNDER_AT = "0000000c"          # before step 1, in a commit carrying other files (as 6fcc8534 did)
WRAP_AT = "6000000a"           # alone, after the pre-registration, before the results
R_SHA = "7000000a"


def _p(pin: bool) -> str:
    under = f"`{UNDER}` at blob `{BLOB}` (unchanged since)." if pin else f"`{UNDER}`, as committed."
    return ("## Step 4 — pre-registration of the break-test\n"
            f"**Gate.** `{WRAP}`, committed alone after this. It runs the gate under test.\n"
            f"- **The gate under test:** {under}\n"
            "Criteria: K1 clean GREEN; K2 the plant RED.\n")


def _r(cites: str = PSHA) -> str:
    return (f"## Step 4 — RESULTS (pre-registration {cites}; gate `{WRAP}`)\n"
            f"`{WRAP}` ran `{UNDER}` at the pinned blob. K1 and K2 hold.\n")


def _judge(p_text: str, blob_as_run: str = BLOB, wrap_at: str = WRAP_AT, under_at: str = UNDER_AT,
           with_reader: bool = True, r_text: str = None):
    steps = [("1000000a", S1), ("2000000a", S2), ("3000000a", S3), (PSHA, p_text), (R_SHA, r_text or _r())]
    commits, text = [], "# R-DEMO\n"
    for sha, add in steps:
        text += add
        commits.append(AR.Commit(sha=sha, message=f"commit {sha}", text=text))
    order = sorted({s for s, _ in steps} | {wrap_at, under_at}, key=lambda s: int(s[:1], 16))
    pos = {s: i for i, s in enumerate(order)}
    table = {WRAP: ((wrap_at, (WRAP,)),),
             UNDER: ((under_at, (UNDER, "research/R-OTHER.md", "tests/test_other.py")),)}

    def gates(path):
        return AR.GateCommit(path=path, commits=table.get(path, ()))

    def blob_at(path, sha):
        return {UNDER: blob_as_run, WRAP: "0" * 40}.get(path)

    kw = {"blob_at": blob_at} if with_reader else {}
    return AR.judge("research/R-DEMO.md", commits, gates,
                    lambda a, b: a in pos and b in pos and pos[a] < pos[b], **kw)


def _g1(v):
    return [f for f in v.findings if f.startswith("G1:")]


def test_red_plant_a_wrapper_around_a_pinned_gate_reads_ready_cl1060():
    v = _judge(_p(pin=True))
    assert v.ready, v.findings
    assert v.facts["gates"] == WRAP
    assert v.facts["under_test"] == f"{UNDER} @{BLOB[:8]}"


def test_green_twin_the_same_gate_unpinned_stays_not_ready_cl1060():
    v = _judge(_p(pin=False))
    assert not v.ready
    g1 = _g1(v)
    assert any(UNDER in f and "was not committed after the pre-registration" in f for f in g1), g1
    assert any(UNDER in f and "the gate is committed alone" in f for f in g1), g1
    assert "under_test" not in v.facts


def test_a_pin_the_gate_as_run_does_not_match_is_not_an_excuse_cl1060():
    """The gate was edited between the pin and the results: its blob as run is not the pinned one."""
    v = _judge(_p(pin=True), blob_as_run=OTHER_BLOB)
    assert not v.ready
    g1 = _g1(v)
    assert any(UNDER in f and "pinned at blob" in f and OTHER_BLOB[:8] in f for f in g1), g1
    assert any(UNDER in f and "was not committed after the pre-registration" in f for f in g1), g1


def test_a_pinned_gate_with_no_gate_of_the_tests_own_reads_g1_cl1060():
    """Pinning every gate named leaves the test with no gate committed alone after its pre-registration."""
    p = ("## Step 4 — pre-registration\n"
         f"- **The gate under test:** `{UNDER}` at blob `{BLOB}`, run directly.\n")
    r = f"## Step 4 — RESULTS (pre-registration {PSHA})\n`{UNDER}` at the pinned blob: GREEN.\n"
    v = _judge(p, r_text=r)
    assert not v.ready
    assert any("no gate of its own" in f for f in _g1(v)), v.findings


def test_the_wrapper_itself_is_still_held_to_the_order_cl1060():
    """The excuse is for the pinned gate only: a wrapper committed BEFORE the pre-registration is caught."""
    v = _judge(_p(pin=True), wrap_at="4000000a")
    assert not v.ready
    assert any(WRAP in f and "was not committed after the pre-registration" in f for f in _g1(v)), v.findings


def test_without_a_blob_reader_g1_reads_as_before_cl1060():
    """Fails closed: a caller that gives no blob reader gets no excuse."""
    v = _judge(_p(pin=True), with_reader=False)
    assert not v.ready
    assert any(UNDER in f and "the gate is committed alone" in f for f in _g1(v)), v.findings


def test_a_pin_is_read_only_from_the_pre_registration_cl1060():
    """A blob named for the gate outside the pre-registration (here: in the results) is not a pin."""
    r = _r() + f"Ran `{UNDER}` at blob `{BLOB}`.\n"
    v = _judge(_p(pin=False), r_text=r)
    assert not v.ready
    assert "under_test" not in v.facts


def test_a_pin_written_after_the_pre_registration_commit_is_not_read_cl1060():
    """The census case (R-CL910, 4e7372ee): a level-1 pre-registration heading's section runs on into the
    results, and the results name the gate's blob. The pin must stand in the pre-registration AS COMMITTED."""
    p = (f"# STEP 4 — PRE-REGISTRATION\n## What is run\nGate `{UNDER}`, committed alone after this.\n")
    r = (f"## Results (pre-registration {PSHA})\nGate `{UNDER}`, committed alone at {UNDER_AT} (blob {BLOB}).\n")
    v = _judge(p, r_text=r, under_at="6000000b")
    assert "under_test" not in v.facts, v.facts
    assert not any("no gate of its own" in f for f in v.findings), v.findings
    assert v.facts["gates"] == UNDER


def test_pins_reads_one_gate_per_line_only_cl1060():
    assert AR.pins(f"- `{UNDER}` at blob `{BLOB}`\n") == {UNDER: BLOB}
    # two gates on the line: which one the blob pins is ambiguous, so neither is pinned
    assert AR.pins(f"`{UNDER}` and `{WRAP}` at blob `{BLOB}`\n") == {}
    # a hex that does not follow the word blob is a commit, not a pin
    assert AR.pins(f"`{UNDER}` as of 6fcc8534\n") == {}
