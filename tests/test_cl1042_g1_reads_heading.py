"""F249 / CL-1042: G1 reads the gate a pre-registration names in its HEADING, not only in its body.

The fault (measured 2026-12-03 by A13 under F26 / CL-810): research/R-CL810-order-race-residue.md's
pre-registration bd5adaff carries the heading '## 5. Step 4 — pre-registration of the R-F28-1 gate
(`scripts/mc_rf28_1_short_entry.py`)', and ask_readiness answered 'G1: the pre-registration (bd5adaff)
names no gate script', because `section()` returns the lines UNDER a heading and G1 read only those.
The results were already read with their heading (r_text); the pre-registration was not. No cure
existed: the body cannot be amended after the results without breaking the order, and a heading
rename cannot add what the heading already says.

RED plant: the gate is named in the pre-registration's heading only. GREEN twin: the same gate named
in its body. Both use CL-769's fixture world. Research note: research/R-CL1042-g1-heading.md.
"""
from __future__ import annotations

from adaptive_apex.governance import ask_readiness as AR
from tests.test_cl769_ask_readiness import GATE, PSHA, S1, S2, S3, _judge, _r

P_HEADING_ONLY = ("## Step 4 — pre-registration of the demo gate (`scripts/mc_demo.py`)\n"
                  "Seeds 1, 2. Criterion: GREEN when the plant reads RED.\n")
P_BODY = ("## Step 4 — pre-registration of the demo gate\n"
          "Gate: `scripts/mc_demo.py`. Seeds 1, 2. Criterion: GREEN when the plant reads RED.\n")


def _steps(p_text):
    return [("1000000a", S1), ("2000000a", S2), ("3000000a", S3), (PSHA, p_text), ("7000000a", _r(PSHA))]


def test_red_plant_gate_named_in_the_prereg_heading_only_is_read_cl1042():
    v = _judge(_steps(P_HEADING_ONLY), gate_at="6000000a")
    assert not any(f.startswith("G1:") for f in v.findings), v.findings
    assert v.ready, v.findings
    assert v.facts["gates"] == GATE


def test_green_twin_gate_named_in_the_prereg_body_is_read_cl1042():
    v = _judge(_steps(P_BODY), gate_at="6000000a")
    assert v.ready, v.findings
    assert v.facts["gates"] == GATE


def test_a_prereg_naming_no_gate_anywhere_still_reads_g1_cl1042():
    """The cure reads the heading; it does not stop G1 from firing on a pre-registration that names
    no gate in heading or body."""
    p = "## Step 4 — pre-registration\nSeeds 1, 2. Criterion: GREEN when the plant reads RED.\n"
    v = _judge(_steps(p), gate_at="6000000a")
    assert not v.ready
    assert any(f.startswith("G1:") and "names no gate script" in f for f in v.findings), v.findings


def test_the_heading_read_is_the_prereg_heading_not_a_later_one_cl1042():
    """Only the pre-registration's own heading is added: a gate named in a later heading (the results)
    is not the pre-registration naming it, and the gate-in-prereg check stays on the prereg's words."""
    text = "# R\n" + P_HEADING_ONLY + "## Step 4 — RESULTS\nGREEN.\n"
    head = "Step 4 — pre-registration of the demo gate (`scripts/mc_demo.py`)"
    assert AR._GATE.findall(AR.prereg_text(text, head)) == ["mc_demo.py"]
    assert "RESULTS" not in AR.prereg_text(text, head)
